"""Link model (model M5).

* A link exists only if d <= R_COMM (live, clamped to the ceiling: S21, S22, C2) and terrain does
  not block the line of sight.
* Link SNR from log-distance path loss, anchored so the budget closes at R_COMM with
  `snr_at_range_edge_db` margin:  SNR(d) = SNR_edge + 10 n log10(R_COMM / d).
* Link BER for BPSK over AWGN: Q(sqrt(2 SNR)) = 0.5 erfc(sqrt(SNR)).
* Operator BER (slider, S25) and interference combine independently with the link BER.
* Packet error: PER = 1 - (1 - BER)^(8 L)  (independent uncoded bit errors, ledger S44 — grade A).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from scipy import special


@dataclass(frozen=True)
class LinkModel:
    snr_edge_db: float
    path_loss_exponent: float
    link_rate_bps: float
    per_hop_processing_s: float
    max_retries: int

    @classmethod
    def from_scenario(cls, sc) -> "LinkModel":
        return cls(snr_edge_db=sc.num("comms.snr_at_range_edge_db"),
                   path_loss_exponent=sc.num("comms.path_loss_exponent"),
                   link_rate_bps=sc.num("comms.link_rate_bps"),
                   per_hop_processing_s=sc.num("comms.per_hop_processing_s"),
                   max_retries=int(sc.get("comms.max_retries")))

    def snr_db(self, d: float, r_comm: float) -> float:
        return self.snr_edge_db + 10.0 * self.path_loss_exponent * math.log10(r_comm / max(d, 0.5))

    def ber_link(self, d: float, r_comm: float) -> float:
        snr = 10.0 ** (self.snr_db(d, r_comm) / 10.0)
        return float(0.5 * special.erfc(math.sqrt(snr)))

    @staticmethod
    def combine_ber(*bers: float) -> float:
        ok = 1.0
        for b in bers:
            ok *= 1.0 - min(max(b, 0.0), 1.0)
        return 1.0 - ok

    @staticmethod
    def per(ber: float, nbytes: int) -> float:
        ber = min(max(ber, 0.0), 1.0)
        if ber >= 1.0:
            return 1.0
        return 1.0 - math.exp(8 * nbytes * math.log1p(-ber))

    def tx_time_s(self, nbytes: int) -> float:
        return 8 * nbytes / self.link_rate_bps + self.per_hop_processing_s
