"""Step 5: create Voyage AI embeddings for every claim and store them on the claim document.

The vector lives next to the operational data, so one query can filter on state or amount
and search by meaning at the same time. No separate vector database to keep in sync.

Each batch is saved as soon as it's embedded, so if the run stops you can just run it again:
it only embeds claims that don't have a vector yet. On a Voyage account without a payment
method (3 requests / 10K tokens per minute) the 200 claims take about 3 minutes.
"""
import _bootstrap  # noqa: F401
from pymongo import UpdateOne

from claims_finder.config import EMBEDDING_MODEL, get_collection
from claims_finder.embeddings import BATCH_SIZE, embed_documents

collection = get_collection()
claims = list(collection.find({"embedding": {"$exists": False}}, {"search_text": 1}))
if not claims:
    raise SystemExit("Every claim already has an embedding. Nothing to do.")

total = len(claims)
print(f"Embedding {total} claims with {EMBEDDING_MODEL}, {BATCH_SIZE} per request...")
done = 0
for start in range(0, total, BATCH_SIZE):
    batch = claims[start : start + BATCH_SIZE]
    vectors = embed_documents([c["search_text"] for c in batch])
    collection.bulk_write([
        UpdateOne({"_id": c["_id"]}, {"$set": {"embedding": v, "embedding_model": EMBEDDING_MODEL}})
        for c, v in zip(batch, vectors)
    ])
    done += len(batch)
    print(f"  saved {done}/{total}")

print(f"Done. Each claim now has a {len(vectors[0])}-dimension embedding.")
