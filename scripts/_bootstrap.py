"""Lets the numbered scripts import the claims_finder package when run as `python scripts/0X_....py`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
