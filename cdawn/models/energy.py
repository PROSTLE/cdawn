"""Rotary-wing power and battery model (model M7, ledger S45, S20, S18).

Power for straight level flight at speed V (Zeng, Xu & Zhang 2019, arXiv 1804.02238, eq. 64-66
with thrust-to-weight kappa ~ 1):

    P(V) = P0 (1 + 3 V^2 / U_tip^2)                         blade profile
         + Pi (sqrt(1 + V^4 / (4 v0^4)) - V^2 / (2 v0^2))^(1/2)   induced
         + 0.5 d0 rho s A V^3                                 parasite
    P0 = (delta / 8) rho s A Omega^3 R^3,  Pi = (1 + k) W^(3/2) / sqrt(2 rho A),
    v0 = sqrt(W / (2 rho A)),  U_tip = Omega R,  d0 = S_FP / (s A)

A is the total disc area of all rotors. Climb adds W*vz/eta (eta = climb_efficiency, A).
The organisers FIX endurance (T_MAX_BATTERY, S20/S22), so the battery capacity is defined as
P_hover * T_MAX: the model only distributes that fixed budget across flight regimes.

The battery is a flight-time budget (docs/03 C10, 07 D50): `power()` never returns less than hover
power, so an airborne second never costs less than a hovering second and `energy_j / hover` is at
most the seconds left. Regimes that cost more than hover (climb, a faulty battery) still cost more.
`level()` stays the pure aerodynamic curve; it chooses speeds, it is never used to budget energy.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

G0 = 9.80665


@dataclass(frozen=True)
class RotorPowerModel:
    P0: float
    Pi: float
    v0: float
    U_tip: float
    parasite_coeff: float      # 0.5 d0 rho s A
    weight_n: float
    climb_eff: float

    @classmethod
    def from_scenario(cls, sc) -> "RotorPowerModel":
        p = sc.section("vehicle.power")
        W = sc.num("vehicle.mass_kg") * G0
        rho, R, n = float(p["air_density"]), float(p["rotor_radius_m"]), int(p["rotors"])
        omega, s = float(p["omega_radps"]), float(p["solidity"])
        A = n * math.pi * R * R
        P0 = float(p["profile_drag_delta"]) / 8.0 * rho * s * A * omega ** 3 * R ** 3
        Pi = (1.0 + float(p["induced_k"])) * W ** 1.5 / math.sqrt(2.0 * rho * A)
        v0 = math.sqrt(W / (2.0 * rho * A))
        d0 = float(p["fuselage_flat_plate_m2"]) / (s * A)
        return cls(P0=P0, Pi=Pi, v0=v0, U_tip=omega * R, parasite_coeff=0.5 * d0 * rho * s * A,
                   weight_n=W, climb_eff=float(p["climb_efficiency"]))

    def level(self, v: float) -> float:
        v2 = v * v
        induced = self.Pi * math.sqrt(max(math.sqrt(1.0 + v2 * v2 / (4.0 * self.v0 ** 4))
                                          - v2 / (2.0 * self.v0 ** 2), 0.0))
        return self.P0 * (1.0 + 3.0 * v2 / self.U_tip ** 2) + induced + self.parasite_coeff * v ** 3

    @property
    def hover(self) -> float:
        return self.level(0.0)

    def power(self, v_h: float, v_z: float) -> float:
        """Budgeted power (W) at horizontal speed v_h and vertical speed v_z: the aerodynamic draw,
        floored at hover so the battery never outlasts T_MAX_BATTERY (C10, D50). Both the twin's
        drain and every autonomy estimate call this, so they cannot disagree."""
        p = self.level(v_h)
        if v_z > 0:
            p += self.weight_n * v_z / self.climb_eff
        else:  # descent recovers a little, never below 70 % of the level-flight power (A)
            p = max(0.7 * p, p + 0.3 * self.weight_n * v_z)
        return max(p, self.hover)

    def best_endurance_speed(self, v_max: float) -> float:
        vs = [v_max * i / 200.0 for i in range(201)]
        return min(vs, key=self.level)

    def best_range_speed(self, v_max: float) -> float:
        vs = [v_max * i / 200.0 for i in range(1, 201)]
        return min(vs, key=lambda v: self.level(v) / v)


@dataclass
class Battery:
    capacity_j: float
    energy_j: float
    drain_multiplier: float = 1.0      # >1 when a battery fault is injected

    @classmethod
    def full(cls, model: RotorPowerModel, t_max_s: float) -> "Battery":
        cap = model.hover * t_max_s
        return cls(capacity_j=cap, energy_j=cap)

    @property
    def fraction(self) -> float:
        return max(0.0, self.energy_j / self.capacity_j) if self.capacity_j > 0 else 0.0

    def drain(self, power_w: float, dt: float) -> float:
        used = power_w * dt * self.drain_multiplier
        self.energy_j = max(0.0, self.energy_j - used)
        return used

    def rescale_capacity(self, model: RotorPowerModel, t_max_s: float, floor_j: float = 0.0) -> float:
        """T_MAX_BATTERY changed live (S20, Q8). The budget is flight time, so what has been used
        stays used: energy left = new capacity - energy already drawn (07 D50). If that is less than
        `floor_j` (what an airborne drone needs to get home from where it is), it keeps
        min(what it had, floor_j), so it turns home at once instead of falling out of the sky.
        Returns the energy the new limit leaves (J, negative when the limit is already past)."""
        used = self.capacity_j - self.energy_j
        self.capacity_j = model.hover * t_max_s
        left = self.capacity_j - used
        self.energy_j = max(min(self.energy_j, floor_j), left, 0.0) if left < floor_j else left
        return left
