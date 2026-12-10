"""Voyage AI embeddings and reranking."""

import os
import sys

from .config import EMBEDDING_DIMENSIONS, EMBEDDING_MODEL, RERANK_MODEL

BATCH_SIZE = 64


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
    """Embed stored documents (input_type='document'), in batches."""
    vo = _client()
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        result = vo.embed(
            batch,
            model=EMBEDDING_MODEL,
            input_type="document",
            output_dimension=EMBEDDING_DIMENSIONS,
        )
        vectors.extend(result.embeddings)
    return vectors


def embed_query(text: str) -> list[float]:
    """Embed a search query (input_type='query' tunes the vector for retrieval)."""
    vo = _client()
    result = vo.embed(
        [text],
        model=EMBEDDING_MODEL,
        input_type="query",
        output_dimension=EMBEDDING_DIMENSIONS,
    )
    return result.embeddings[0]


def rerank(query: str, documents: list[str], top_k: int) -> list[tuple[int, float]]:
    """Return (original_index, relevance_score) pairs, best first."""
    vo = _client()
    result = vo.rerank(query, documents, model=RERANK_MODEL, top_k=top_k)
    return [(r.index, r.relevance_score) for r in result.results]
