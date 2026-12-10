"""Voyage AI embeddings and reranking."""

import os
import sys
import time

from .config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, RERANK_MODEL

# Small batches keep each request well under the free tier's 10K tokens per minute.
BATCH_SIZE = int(os.getenv("VOYAGE_BATCH_SIZE", "25"))
RATE_LIMIT_WAIT_SECONDS = 65
MAX_RATE_LIMIT_RETRIES = 6


def _call_with_rate_limit_retry(fn, *args, **kwargs):
    """Voyage accounts without a payment method are limited to 3 requests and 10K tokens
    per minute. When we hit that, wait for the window to reset and try again."""
    import voyageai

    for attempt in range(MAX_RATE_LIMIT_RETRIES + 1):
        try:
            return fn(*args, **kwargs)
        except voyageai.error.RateLimitError:
            if attempt == MAX_RATE_LIMIT_RETRIES:
                raise
            print(f"  Voyage rate limit reached; waiting {RATE_LIMIT_WAIT_SECONDS}s and retrying...")
            time.sleep(RATE_LIMIT_WAIT_SECONDS)


def build_search_text(claim: dict) -> str:
    """The text we embed and full-text index: what an adjuster would search over."""
    loc = claim["location"]
    notes = " ".join(note["text"] for note in claim.get("notes", []))
    return (
        f"{claim['claim_type'].replace('_', ' ')} claim in {loc['city']}, {loc['state']}. "
        f"{claim['summary']} Adjuster notes: {notes}"
    )


def _client():
    try:
        import voyageai
    except ImportError:
        sys.exit("The voyageai package is missing. Run: pip install -r requirements.txt")
    if not os.getenv("VOYAGE_API_KEY"):
        sys.exit("VOYAGE_API_KEY is not set. Add your Voyage AI API key to .env.")
    return voyageai.Client()  # reads VOYAGE_API_KEY


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embed stored documents (input_type='document') in one request.
    Callers with many texts should pass batches of BATCH_SIZE (see scripts/05)."""
    vo = _client()
    result = _call_with_rate_limit_retry(
        vo.embed,
        texts,
        model=EMBEDDING_MODEL,
        input_type="document",
        output_dimension=EMBEDDING_DIMENSIONS,
    )
    return result.embeddings


def embed_query(text: str) -> list[float]:
    """Embed a search query (input_type='query' tunes the vector for retrieval)."""
    vo = _client()
    result = _call_with_rate_limit_retry(
        vo.embed,
        [text],
        model=EMBEDDING_MODEL,
        input_type="query",
        output_dimension=EMBEDDING_DIMENSIONS,
    )
    return result.embeddings[0]


def rerank(query: str, documents: list[str], top_k: int) -> list[tuple[int, float]]:
    """Return (original_index, relevance_score) pairs, best first."""
    vo = _client()
    result = _call_with_rate_limit_retry(
        vo.rerank, query, documents, model=RERANK_MODEL, top_k=top_k
    )
    return [(r.index, r.relevance_score) for r in result.results]
