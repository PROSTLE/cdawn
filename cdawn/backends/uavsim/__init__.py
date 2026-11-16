"""Backend for the organisers' simulator (`uavsim`: Gazebo Harmonic + ArduPilot SITL), docs/10.

Runs inside the organisers' container (Python 3.10, pymavlink 2.4.50; versions in docs/10 §2).
Under the fair-play audit (tests/audit_rules.py): nothing here imports `cdawn.twin` or reads
simulator truth, and nothing ever commands RTL (S6).
"""
