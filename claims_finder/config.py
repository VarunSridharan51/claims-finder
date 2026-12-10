"""Shared settings and the MongoDB connection."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_ROOT / "data" / "claims.json"

load_dotenv(PROJECT_ROOT / ".env")

DB_NAME = os.getenv("DB_NAME", "claims_finder")
COLLECTION_NAME = "claims"

# Voyage AI models (MongoDB acquired Voyage AI in 2025).
# voyage-3.5 returns 1024-dimension vectors by default.
EMBEDDING_MODEL = os.getenv("VOYAGE_EMBED_MODEL", "voyage-3.5")
EMBEDDING_DIMENSIONS = int(os.getenv("VOYAGE_EMBED_DIMENSIONS", "1024"))
RERANK_MODEL = os.getenv("VOYAGE_RERANK_MODEL", "rerank-2.5")

VECTOR_INDEX_NAME = "claims_vector_index"
TEXT_INDEX_NAME = "claims_text_index"

CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")


def get_collection():
    """Return the claims collection, or exit with a clear message if MONGODB_URI is missing."""
    uri = os.getenv("MONGODB_URI")
    if not uri:
        sys.exit(
            "MONGODB_URI is not set. Copy .env.example to .env and paste your Atlas "
            "connection string (Atlas UI -> Connect -> Drivers)."
        )
    client = MongoClient(uri, appname="claims-finder")
    return client[DB_NAME][COLLECTION_NAME]
