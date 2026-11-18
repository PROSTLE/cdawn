"""Link model (model M5).

* A link exists only if d <= R_COMM (live, clamped to the ceiling: S21, S22, C2) and terrain does
  not block the line of sight.
* Link SNR from log-distance path loss, anchored so the budget closes at R_COMM with
  `snr_at_range_edge_db` margin:  SNR(d) = SNR_edge + 10 n log10(R_COMM / d).
* Link BER for BPSK over AWGN: Q(sqrt(2 SNR)) = 0.5 erfc(sqrt(SNR)).
* Operator BER (slider, S25) and interference combine independently with the link BER.
* Packet error: PER = 1 - (1 - BER)^(8 L)  (independent uncoded bit errors, ledger S44 — grade A).
* Fragmentation and repetition from the link's own measurement (brief B04 step 3, W4.2, 07 D149): a radio counts its
  own acknowledged and failed attempts on each link (as a SiK radio's RADIO_STATUS or 802.11 rate control do) and
  turns that ratio into a bit-error estimate; `fragment_payload` picks the payload per fragment that carries the most
  bytes per second of air and processing time at that estimate, every fragment paying `header_bytes`;
  `attempts_for` gives the attempts a fragment needs for `hop_target` delivery per hop (repetition), capped.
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
    header_bytes: int = 12
    hop_target: float = 0.997
    max_attempts: int = 64

    @classmethod
    def from_scenario(cls, sc) -> "LinkModel":
        return cls(snr_edge_db=sc.num("comms.snr_at_range_edge_db"),
                   path_loss_exponent=sc.num("comms.path_loss_exponent"),
                   link_rate_bps=sc.num("comms.link_rate_bps"),
                   per_hop_processing_s=sc.num("comms.per_hop_processing_s"),
                   max_retries=int(sc.get("comms.max_retries")),
                   header_bytes=int(sc.get("comms.header_bytes")),
                   hop_target=sc.num("comms.report_hop_target"),
                   max_attempts=int(sc.get("comms.max_attempts_per_tick")))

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

    @staticmethod
    def ber_from_ratio(ok: float, tries: float, bits: float) -> float:
        """Bit-error estimate from a measured delivery ratio: `ok` of `tries` attempts got through, `bits` the bits
        sent per attempt on average. A ratio of 0 counts half an attempt through (the estimate stays finite)."""
        if tries <= 0 or bits <= 0:
            return 0.0
        s = min(max(ok, 0.5), tries) / tries
        return 1.0 - s ** (1.0 / bits)

    def fragment_payload(self, ber: float, payload: int) -> int:
        """Payload bytes per fragment that move the most payload per second at bit-error rate `ber`: each attempt
        costs its air time plus the per-attempt processing, succeeds with (1 - ber)^(8 (f + header)), and a packet
        of `payload` bytes that fits whole is not cut."""
        best, best_f = -1.0, payload
        f = payload
        while f >= 1:
            nb = f + self.header_bytes
            rate = f * (1.0 - self.per(ber, nb)) / self.tx_time_s(nb)
            if rate > best * (1.0 + 1e-9):
                best, best_f = rate, f
            f = min(f - 1, int(f * 0.85))
        return max(1, best_f)

    def attempts_for(self, per: float, base: int, n_frag: int = 1) -> int:
        """Attempts per fragment for a packet of `n_frag` fragments that must arrive: enough for `hop_target`
        delivery of the whole packet per hop at packet-error rate `per` (repetition), never fewer than `base`,
        never more than `max_attempts`."""
        if per <= 0.0:
            return base
        if per >= 1.0:
            return self.max_attempts
        target = self.hop_target ** (1.0 / max(n_frag, 1))
        k = math.ceil(math.log(1.0 - target) / math.log(per))
        return int(min(max(k, base), self.max_attempts))
