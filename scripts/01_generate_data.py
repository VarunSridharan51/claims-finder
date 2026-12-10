"""Step 1: generate synthetic claims into data/claims.json (no database needed)."""
import argparse

import _bootstrap  # noqa: F401
from bson import json_util

from claims_finder.config import DATA_FILE
from claims_finder.data import generate_claims

parser = argparse.ArgumentParser()
parser.add_argument("--count", type=int, default=200)
parser.add_argument("--seed", type=int, default=42)
args = parser.parse_args()

claims = generate_claims(args.count, args.seed)
DATA_FILE.parent.mkdir(exist_ok=True)
DATA_FILE.write_text(json_util.dumps(claims, indent=2))

by_type = {}
for c in claims:
    by_type[c["claim_type"]] = by_type.get(c["claim_type"], 0) + 1
print(f"Wrote {len(claims)} synthetic claims to {DATA_FILE}")
for claim_type, n in sorted(by_type.items()):
    print(f"  {claim_type:15} {n}")
