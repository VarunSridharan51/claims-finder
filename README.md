# Claims Finder

A small insurance-claims search tool on **MongoDB Atlas**. An adjuster asks something like *"water damage in Illinois over $10K where the ceiling is stained"*. The tool finds matching claims by combining **semantic search, keyword search and filters on structured fields in one database**, then optionally has Claude summarize the matches with claim IDs cited.

All data is **synthetic**: generated names, policies and claims. None of it is real.

## What it shows

| MongoDB feature | Where |
|---|---|
| Document model: notes embedded as an array, polymorphic `vehicle` / `dwelling` sub-documents | `claims_finder/data.py`, step 2 |
| Compound index designed with the ESR (Equality, Sort, Range) rule, before/after `explain()` | step 3 |
| Aggregation pipeline: `$group`, `$facet`, `$sortByCount`, `$dateTrunc`, `$setWindowFields` | step 4 |
| **Voyage AI** embeddings (`voyage-3.5`) stored on the operational document | step 5 |
| **Atlas Vector Search** index with filter fields, plus an **Atlas Search** (Lucene) index | step 6 |
| `$vectorSearch` with pre-filters, `$search` with `compound` filters, hybrid fusion, Voyage reranking | step 7 |
| Retrieval-augmented answer with cited claim IDs (Claude) | step 8 |
| **Change streams** to re-embed a claim when its notes change | steps 9–10 |

## Setup

1. **Atlas cluster.** In Atlas, create a free cluster. Add a database user, add your IP under Network Access, then copy the Python connection string from **Connect → Drivers**.
2. **Voyage AI key.** Create one at [dash.voyageai.com](https://dash.voyageai.com).
3. **Install and configure:**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env    # then paste your connection string and Voyage key into .env
   ```

4. **Optional, for step 8:** sign in to the Claude API with `ant auth login`, or set `ANTHROPIC_API_KEY` in `.env`.

## Run it, step by step

```bash
python scripts/01_generate_data.py          # 200 synthetic claims -> data/claims.json
python scripts/02_load_data.py              # load into Atlas
python scripts/03_indexes_and_explain.py    # query plan before/after a compound index
python scripts/04_aggregations.py           # payouts by state, dashboard, monthly trend
python scripts/05_embed_claims.py           # Voyage embeddings on each claim
python scripts/06_create_search_indexes.py  # vector + full-text indexes (waits until ready)
```

Then search:

```bash
python scripts/07_search.py "ceiling stain after a storm"
python scripts/07_search.py "ceiling stain after a storm" --mode vector --state IL
python scripts/07_search.py "ceiling stain after a storm" --mode text
python scripts/07_search.py "car stolen from garage" --min-amount 10000 --show-pipeline
python scripts/07_search.py "pipe burst while away on vacation" --rerank
python scripts/08_ask.py "Which water damage claims mention mold, and what's the exposure?"
```

Try the same query with `--mode vector`, `--mode text` and the default `hybrid`. "Ceiling stain after a storm" finds roof leaks and water damage by **meaning**, even when the claim never uses those exact words. Keyword search is better for exact terms like a policy number.

**Keeping vectors in sync (stretch):** in one terminal run `python scripts/09_watch_and_reembed.py`. In another, run:

```bash
python scripts/10_add_note.py CLM-2026-00007 "Contractor found hidden mold behind the vanity."
```

The watcher re-embeds that claim within a second or two.

## Design notes

- **One document per claim.** The notes, the vehicle or dwelling, and the adjuster are read together, so they're stored together. No joins needed to show a claim.
- **The vector sits next to the data.** `$vectorSearch` filters on `location.state`, `claim_type`, `reserve_amount` and `status` *before* the similarity search. There's no second database to sync, secure or pay for.
- **Hybrid search** merges vector and keyword results with reciprocal rank fusion in Python (`claims_finder/search.py`). Newer MongoDB versions can do this on the server with `$rankFusion`.
- **Embedding sync.** Step 9 shows the sync work you'd own yourself. Atlas **automated embedding** can generate and update the vectors for you; whether it's available depends on your cluster tier.
- **Free-tier limits.** Free clusters cap the number of search indexes and some features. This demo uses two search indexes.

## Project layout

```
claims_finder/
  config.py       settings and the MongoDB connection
  data.py         synthetic claim generator
  embeddings.py   Voyage embed + rerank, and the text we embed
  search.py       vector / text / hybrid pipelines
scripts/          numbered steps, run in order
```
