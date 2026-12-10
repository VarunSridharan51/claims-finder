"""Step 4: three aggregation pipelines an analyst or adjuster lead would ask for."""
import _bootstrap  # noqa: F401
from bson import json_util

from claims_finder.config import get_collection

collection = get_collection()

print("1) Average payout on closed and subrogation claims, by state and claim type (top 8 by total paid)")
payouts = [
    {"$match": {"status": {"$in": ["closed", "subrogation"]}}},
    {"$group": {
        "_id": {"state": "$location.state", "claim_type": "$claim_type"},
        "claims": {"$sum": 1},
        "avg_paid": {"$avg": "$paid_amount"},
        "total_paid": {"$sum": "$paid_amount"},
    }},
    {"$sort": {"total_paid": -1}},
    {"$limit": 8},
]
for row in collection.aggregate(payouts):
    print(f"  {row['_id']['state']} {row['_id']['claim_type']:15} "
          f"claims={row['claims']:<3} avg=${row['avg_paid']:>10,.0f} total=${row['total_paid']:>11,.0f}")

print("\n2) One-query dashboard with $facet: status counts, line of business, busiest adjusters")
dashboard = [{"$facet": {
    "by_status": [{"$sortByCount": "$status"}],
    "by_line": [{"$sortByCount": "$line_of_business"}],
    "busiest_adjusters": [
        {"$match": {"status": "open"}},
        {"$group": {"_id": "$adjuster.name", "open_claims": {"$sum": 1}}},
        {"$sort": {"open_claims": -1}},
        {"$limit": 3},
    ],
}}]
print(json_util.dumps(next(collection.aggregate(dashboard)), indent=2))

print("\n3) Claims reported per month with a 3-month moving average ($setWindowFields)")
trend = [
    {"$group": {
        "_id": {"$dateTrunc": {"date": "$reported_date", "unit": "month"}},
        "claims": {"$sum": 1},
    }},
    {"$sort": {"_id": 1}},
    {"$setWindowFields": {
        "sortBy": {"_id": 1},
        "output": {"moving_avg_3m": {"$avg": "$claims", "window": {"documents": [-2, 0]}}},
    }},
]
for row in collection.aggregate(trend):
    print(f"  {row['_id']:%Y-%m}  claims={row['claims']:<3} 3-month avg={row['moving_avg_3m']:.1f}")
