"""Step 3: show what a compound index does to a query plan (the ESR rule).

Query: open claims in Illinois with a reserve over $10K, newest first.
  Equality: location.state, status   Sort: reported_date   Range: reserve_amount
So the index is {location.state: 1, status: 1, reported_date: -1, reserve_amount: 1}.
"""
import _bootstrap  # noqa: F401

from claims_finder.config import get_collection

INDEX_NAME = "state_status_reported_reserve"
QUERY = {"location.state": "IL", "status": "open", "reserve_amount": {"$gt": 10000}}
SORT = [("reported_date", -1)]


def stages(plan):
    """Flatten the winning plan into a list of stage names, e.g. ['FETCH', 'IXSCAN']."""
    out = [plan.get("stage")]
    if "inputStage" in plan:
        out += stages(plan["inputStage"])
    for child in plan.get("inputStages", []):
        out += stages(child)
    return [s for s in out if s]


def explain(collection, label):
    result = collection.find(QUERY).sort(SORT).explain()
    stats = result["executionStats"]
    winning = result["queryPlanner"]["winningPlan"]
    winning = winning.get("queryPlan", winning)  # newer servers nest it under queryPlan
    print(f"\n[{label}]")
    print(f"  plan stages:        {' <- '.join(stages(winning))}")
    print(f"  documents returned: {stats['nReturned']}")
    print(f"  documents examined: {stats['totalDocsExamined']}")
    print(f"  index keys examined:{stats['totalKeysExamined']:>5}")
    print(f"  time (ms):          {stats['executionTimeMillis']}")


collection = get_collection()
if INDEX_NAME in collection.index_information():
    collection.drop_index(INDEX_NAME)

explain(collection, "before: no index, so a collection scan plus an in-memory sort")
collection.create_index(
    [("location.state", 1), ("status", 1), ("reported_date", -1), ("reserve_amount", 1)],
    name=INDEX_NAME,
)
explain(collection, "after: compound index following Equality, Sort, Range")
print("\nWith only ~200 documents the time difference is tiny; the point is docs examined "
      "vs. returned, and no SORT stage. At millions of documents that is the difference.")
