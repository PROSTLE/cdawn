"""The digital twin. THE ONLY PACKAGE THAT HOLDS GROUND TRUTH.

Nothing under cdawn/autonomy, cdawn/comms or cdawn/backends/uavsim* may import from here
(tests/test_fairplay.py enforces it). The twin hands the autonomy observations through the
Backend interface, exactly as a real drone's sensors would (ledger S17).
"""
