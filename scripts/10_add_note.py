"""Step 10 (stretch): append an adjuster note to a claim, to trigger step 9's change stream.

  python scripts/10_add_note.py CLM-2026-00007 "Contractor found hidden mold behind the vanity."
"""
import argparse
from datetime import datetime, timezone

import _bootstrap  # noqa: F401

from claims_finder.config import get_collection

parser = argparse.ArgumentParser()
parser.add_argument("claim_id")
parser.add_argument("text")
args = parser.parse_args()

result = get_collection().update_one(
    {"_id": args.claim_id},
    {"$push": {"notes": {"at": datetime.now(timezone.utc), "author": "adjuster", "text": args.text}}},
)
if result.matched_count == 0:
    raise SystemExit(f"No claim with id {args.claim_id}")
print(f"Added a note to {args.claim_id}.")
