"""Step 2: load data/claims.json into Atlas and add the search_text field."""
import _bootstrap  # noqa: F401
from bson import json_util

from claims_finder.config import DATA_FILE, DB_NAME, COLLECTION_NAME, get_collection
from claims_finder.embeddings import build_search_text

if not DATA_FILE.exists():
    raise SystemExit("data/claims.json not found. Run scripts/01_generate_data.py first.")

claims = json_util.loads(DATA_FILE.read_text())
for claim in claims:
    claim["search_text"] = build_search_text(claim)

collection = get_collection()
collection.delete_many({})  # demo data only: start clean on every load
result = collection.insert_many(claims)
print(f"Inserted {len(result.inserted_ids)} claims into {DB_NAME}.{COLLECTION_NAME}")

sample = collection.find_one({"line_of_business": "property"}, {"search_text": 0})
print("\nOne property claim (note the embedded notes array and dwelling sub-document):")
print(json_util.dumps(sample, indent=2))
