"""Step 9 (stretch): keep embeddings in sync with a change stream.

Leave this running in one terminal, then run scripts/10_add_note.py in another. When a note
is added, this rebuilds search_text and re-embeds that one claim within a second or two.

(With Atlas automated embedding, Atlas does this for you; this script shows the moving
parts you'd otherwise own.)
"""
import _bootstrap  # noqa: F401

from claims_finder.config import EMBEDDING_MODEL, get_collection
from claims_finder.embeddings import build_search_text, embed_documents

collection = get_collection()

# Only react to changes in notes or summary, not to our own embedding writes (no infinite loop).
pipeline = [{"$match": {
    "operationType": "update",
    "$or": [
        {"updateDescription.updatedFields.notes": {"$exists": True}},
        {"updateDescription.updatedFields.summary": {"$exists": True}},
    ],
}}]

print("Watching for note changes... (Ctrl+C to stop)")
try:
    with collection.watch(pipeline, full_document="updateLookup") as stream:
        for change in stream:
            claim = change["fullDocument"]
            text = build_search_text(claim)
            vector = embed_documents([text])[0]  # one text, one request
            collection.update_one(
                {"_id": claim["_id"]},
                {"$set": {"search_text": text, "embedding": vector, "embedding_model": EMBEDDING_MODEL}},
            )
            print(f"Re-embedded {claim['_id']} after a note change.")
except KeyboardInterrupt:
    print("\nStopped.")
