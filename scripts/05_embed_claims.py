"""Step 5: create Voyage AI embeddings for every claim and store them on the claim document.

The vector lives next to the operational data, so one query can filter on state or amount
and search by meaning at the same time. No separate vector database to keep in sync.
"""
import _bootstrap  # noqa: F401
from pymongo import UpdateOne

from claims_finder.config import EMBEDDING_MODEL, get_collection
from claims_finder.embeddings import embed_documents

collection = get_collection()
claims = list(collection.find({"embedding": {"$exists": False}}, {"search_text": 1}))
if not claims:
    raise SystemExit("Every claim already has an embedding. Nothing to do.")

print(f"Embedding {len(claims)} claims with {EMBEDDING_MODEL}...")
vectors = embed_documents([c["search_text"] for c in claims])

ops = [
    UpdateOne({"_id": c["_id"]}, {"$set": {"embedding": v, "embedding_model": EMBEDDING_MODEL}})
    for c, v in zip(claims, vectors)
]
result = collection.bulk_write(ops)
print(f"Stored {result.modified_count} embeddings ({len(vectors[0])} dimensions each).")
