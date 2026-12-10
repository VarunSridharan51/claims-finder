"""Step 8: retrieval-augmented answer. Find relevant claims, then have Claude summarize them
with claim IDs cited, so every statement can be traced back to a record.

  python scripts/08_ask.py "Which Illinois water claims mention mold, and what's the exposure?" --state IL
"""
import argparse

import _bootstrap  # noqa: F401
import anthropic

from claims_finder.config import CLAUDE_MODEL, get_collection
from claims_finder.search import run_search

SYSTEM = (
    "You help insurance claims adjusters review claims. Answer only from the claim records "
    "provided. Cite claim IDs in square brackets, like [CLM-2026-00012], after each statement. "
    "If the records don't answer the question, say so. Keep it under 200 words."
)

parser = argparse.ArgumentParser()
parser.add_argument("question")
parser.add_argument("--state")
parser.add_argument("--type", dest="claim_type")
parser.add_argument("--min-amount", type=float)
parser.add_argument("-k", type=int, default=6)
args = parser.parse_args()

claims = run_search(get_collection(), args.question, mode="hybrid", k=args.k, state=args.state,
                    claim_type=args.claim_type, min_amount=args.min_amount)
if not claims:
    raise SystemExit("No claims matched. Loosen the filters and try again.")

context = "\n\n".join(
    f"[{c['_id']}] status={c['status']} reserve=${c['reserve_amount']:,.0f}\n{c['search_text']}"
    for c in claims
)
print("Retrieved:", ", ".join(c["_id"] for c in claims))

client = anthropic.Anthropic()  # ANTHROPIC_API_KEY, or a profile from `ant auth login`
try:
    response = client.beta.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=16000,
        system=SYSTEM,
        output_config={"effort": "low"},  # a short summary doesn't need deep reasoning
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",  # if a request is declined, the API retries on a suitable model
        messages=[{"role": "user",
                   "content": f"Claim records:\n\n{context}\n\nQuestion: {args.question}"}],
    )
except anthropic.AuthenticationError:
    raise SystemExit("\nNo Anthropic credentials. Run `ant auth login` or set ANTHROPIC_API_KEY "
                     "in .env. The search above still worked without them.")
except anthropic.APIConnectionError:
    raise SystemExit("\nCouldn't reach the Anthropic API. Check your internet connection.")
except anthropic.APIStatusError as e:
    raise SystemExit(f"\nAnthropic API error ({e.status_code}): {e.message}")

if response.stop_reason == "refusal":
    raise SystemExit("\nThe model declined this request. Try rephrasing the question.")

print()
for block in response.content:
    if block.type == "text":
        print(block.text)
