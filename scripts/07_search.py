"""Step 7: search claims by meaning, by keyword, or both, with filters on structured fields.

Examples:
  python scripts/07_search.py "ceiling stain after a storm"
  python scripts/07_search.py "ceiling stain after a storm" --mode vector --state IL
  python scripts/07_search.py "car stolen from garage" --min-amount 10000 --show-pipeline
  python scripts/07_search.py "pipe burst while away on vacation" --rerank
"""
import argparse

import _bootstrap  # noqa: F401

from claims_finder.config import get_collection
from claims_finder.search import run_search

parser = argparse.ArgumentParser()
parser.add_argument("query")
parser.add_argument("--mode", choices=["vector", "text", "hybrid"], default="hybrid")
parser.add_argument("--state", help="two-letter state, e.g. IL")
parser.add_argument("--type", dest="claim_type", help="e.g. water_damage, collision, fire")
parser.add_argument("--min-amount", type=float, help="minimum reserve amount in dollars")
parser.add_argument("-k", type=int, default=5)
parser.add_argument("--rerank", action="store_true", help="rerank results with Voyage rerank-2.5")
parser.add_argument("--show-pipeline", action="store_true", help="print the aggregation pipeline")
args = parser.parse_args()

results = run_search(
    get_collection(), args.query, mode=args.mode, k=args.k, state=args.state,
    claim_type=args.claim_type, min_amount=args.min_amount,
    use_rerank=args.rerank, show_pipeline=args.show_pipeline,
)

label = args.mode + (" + rerank" if args.rerank else "")
print(f"\nTop {len(results)} results for \"{args.query}\" ({label}):\n")
for i, doc in enumerate(results, 1):
    loc = doc["location"]
    print(f"{i}. {doc['_id']}  score={doc['score']:.4f}  {doc['claim_type']}  {doc['status']}  "
          f"{loc['city']}, {loc['state']}  reserve=${doc['reserve_amount']:,.0f}")
    print(f"   {doc['summary']}")
if not results:
    print("No matches. Try removing a filter, or check that step 6's indexes are ready.")
