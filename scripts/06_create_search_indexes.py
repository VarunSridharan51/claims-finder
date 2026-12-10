"""Step 6: create the Vector Search index and the Atlas Search (full-text) index.

The free tier allows a small number of search indexes; this demo uses two.
"""
import time

import _bootstrap  # noqa: F401
from pymongo.operations import SearchIndexModel

from claims_finder.config import (
    EMBEDDING_DIMENSIONS, TEXT_INDEX_NAME, VECTOR_INDEX_NAME, get_collection,
)

VECTOR_DEFINITION = {
    "fields": [
        {"type": "vector", "path": "embedding",
         "numDimensions": EMBEDDING_DIMENSIONS, "similarity": "cosine"},
        # Filter fields: $vectorSearch can only pre-filter on fields listed here.
        {"type": "filter", "path": "location.state"},
        {"type": "filter", "path": "claim_type"},
        {"type": "filter", "path": "reserve_amount"},
        {"type": "filter", "path": "status"},
    ]
}

TEXT_DEFINITION = {
    "mappings": {
        "dynamic": False,
        "fields": {
            "search_text": {"type": "string", "analyzer": "lucene.english"},
            "claim_type": {"type": "token"},
            "location": {"type": "document", "fields": {"state": {"type": "token"}}},
            "reserve_amount": {"type": "number"},
        },
    }
}

INDEXES = [
    (VECTOR_INDEX_NAME, "vectorSearch", VECTOR_DEFINITION),
    (TEXT_INDEX_NAME, "search", TEXT_DEFINITION),
]

collection = get_collection()
existing = {ix["name"] for ix in collection.list_search_indexes()}

for name, index_type, definition in INDEXES:
    if name in existing:
        collection.update_search_index(name, definition)
        print(f"Updated {index_type} index '{name}'")
    else:
        collection.create_search_index(
            SearchIndexModel(definition=definition, name=name, type=index_type)
        )
        print(f"Created {index_type} index '{name}'")

print("\nWaiting for both indexes to become queryable (usually under a minute)...")
deadline = time.time() + 300
pending = {name for name, _, _ in INDEXES}
while pending and time.time() < deadline:
    for ix in collection.list_search_indexes():
        if ix["name"] in pending and ix.get("queryable"):
            print(f"  '{ix['name']}' is ready")
            pending.discard(ix["name"])
    if pending:
        time.sleep(5)

if pending:
    print(f"Still building: {', '.join(sorted(pending))}. Check Atlas -> Search & Vector Search.")
