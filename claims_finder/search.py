"""Vector, full-text and hybrid search over claims.

Each *_pipeline function only builds the aggregation pipeline, so you can print it
and explain it in an interview without running anything.
"""

from .config import TEXT_INDEX_NAME, VECTOR_INDEX_NAME
from .embeddings import embed_query, rerank

RESULT_FIELDS = {
    "_id": 1,
    "claim_type": 1,
    "status": 1,
    "location": 1,
    "reserve_amount": 1,
    "summary": 1,
    "search_text": 1,
}


def vector_filter(state=None, claim_type=None, min_amount=None) -> dict | None:
    """Pre-filter for $vectorSearch. Every field used here must be a 'filter' field in the index."""
    clauses = []
    if state:
        clauses.append({"location.state": {"$eq": state}})
    if claim_type:
        clauses.append({"claim_type": {"$eq": claim_type}})
    if min_amount is not None:
        clauses.append({"reserve_amount": {"$gte": min_amount}})
    if not clauses:
        return None
    return clauses[0] if len(clauses) == 1 else {"$and": clauses}


def vector_pipeline(query_vector, k=5, state=None, claim_type=None, min_amount=None) -> list:
    stage = {
        "index": VECTOR_INDEX_NAME,
        "path": "embedding",
        "queryVector": query_vector,
        # Approximate nearest neighbour: look at more candidates than we return.
        "numCandidates": max(k * 20, 100),
        "limit": k,
    }
    flt = vector_filter(state, claim_type, min_amount)
    if flt:
        stage["filter"] = flt
    return [
        {"$vectorSearch": stage},
        {"$project": {**RESULT_FIELDS, "score": {"$meta": "vectorSearchScore"}}},
    ]


def text_pipeline(query, k=5, state=None, claim_type=None, min_amount=None) -> list:
    filters = []
    if state:
        filters.append({"equals": {"path": "location.state", "value": state}})
    if claim_type:
        filters.append({"equals": {"path": "claim_type", "value": claim_type}})
    if min_amount is not None:
        filters.append({"range": {"path": "reserve_amount", "gte": min_amount}})
    compound = {"must": [{"text": {"query": query, "path": "search_text"}}]}
    if filters:
        compound["filter"] = filters
    return [
        {"$search": {"index": TEXT_INDEX_NAME, "compound": compound}},
        {"$limit": k},
        {"$project": {**RESULT_FIELDS, "score": {"$meta": "searchScore"}}},
    ]


def reciprocal_rank_fusion(result_lists: list[list[dict]], k: int = 60) -> list[dict]:
    """Merge ranked lists: score = sum of 1 / (k + rank). Simple and robust to score scales.

    Newer MongoDB versions can do this server-side with the $rankFusion stage; doing it here
    keeps the demo working on any cluster and makes the idea easy to explain.
    """
    scores: dict = {}
    docs: dict = {}
    for results in result_lists:
        for rank, doc in enumerate(results, start=1):
            scores[doc["_id"]] = scores.get(doc["_id"], 0.0) + 1.0 / (k + rank)
            docs[doc["_id"]] = doc
    merged = sorted(scores, key=scores.get, reverse=True)
    return [{**docs[_id], "score": round(scores[_id], 5)} for _id in merged]


def run_search(collection, query, mode="hybrid", k=5, state=None, claim_type=None,
               min_amount=None, use_rerank=False, show_pipeline=False) -> list[dict]:
    filters = dict(state=state, claim_type=claim_type, min_amount=min_amount)
    fetch_k = k * 3 if (use_rerank or mode == "hybrid") else k

    vector_hits, text_hits = [], []
    if mode in ("vector", "hybrid"):
        pipeline = vector_pipeline(embed_query(query), fetch_k, **filters)
        if show_pipeline:
            _print_pipeline("vector", pipeline)
        vector_hits = list(collection.aggregate(pipeline))
    if mode in ("text", "hybrid"):
        pipeline = text_pipeline(query, fetch_k, **filters)
        if show_pipeline:
            _print_pipeline("text", pipeline)
        text_hits = list(collection.aggregate(pipeline))

    if mode == "vector":
        results = vector_hits
    elif mode == "text":
        results = text_hits
    else:
        results = reciprocal_rank_fusion([vector_hits, text_hits])

    if use_rerank and results:
        order = rerank(query, [d["search_text"] for d in results], top_k=k)
        results = [{**results[i], "score": round(score, 4)} for i, score in order]

    return results[:k]


def _print_pipeline(label, pipeline):
    import json

    printable = json.loads(json.dumps(pipeline, default=str))
    for stage in printable:
        vs = stage.get("$vectorSearch")
        if vs:
            vs["queryVector"] = f"<{len(vs['queryVector'])} floats from Voyage>"
    print(f"\n--- {label} pipeline ---")
    print(json.dumps(printable, indent=2))
