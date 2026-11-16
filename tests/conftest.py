import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: minutes-long checks, run with CDAWN_SLOW=1 (brief B02 gate item 2's full matrix)")
