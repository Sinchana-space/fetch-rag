---
title: Fetch
emoji: 🌱
colorFrom: green
colorTo: blue
sdk: docker
app_port: 8501
pinned: false
short_description: Ask questions about financial docs and SQL schemas
---

# Fetch: Domain-Specific Document & Schema Intelligence Assistant

_Formerly DocuQuery-RAG. The folder and Python package keep the old name._

![Fetch home screen](docs/screenshots/home.jpg)

Ask plain-English questions about financial reports, data dictionaries and SQL schemas, and get answers that are grounded in your documents, with citations for every claim.

Fetch is a Retrieval-Augmented Generation (RAG) system built for documents where **exact identifiers matter**: column names like `loan_status_cd`, IDs like `ACC-0000000001`, rule codes like `DQ-012` and acronyms like `NPL`. Pure vector search often misses these. Fetch combines semantic search with keyword search, then lets an LLM answer only from what was retrieved.

Runs on a CPU-only laptop with 8 GB of RAM, and **costs nothing to run**: it uses Google Gemini's free tier by default (Claude is supported as an optional paid provider).

---

## Features

- **Hybrid retrieval:** ChromaDB vector search (`all-MiniLM-L6-v2`) and BM25 keyword search, merged with Reciprocal Rank Fusion (RRF).
- **Identifier-aware tokenizer:** `loan_status_cd` is indexed as the whole token *and* as `loan`, `status`, `cd`, so both exact and partial matches work.
- **Multi-format ingestion:** PDF (per page), Markdown (per heading), CSV (schema plus batches of `column: value` rows), SQL (per statement) and TXT, with recursive chunking (800 characters, 150 overlap) and metadata for filename, page and section.
- **Grounded generation with Gemini (free) or Claude:** XML-structured prompts, strict "answer only from the documents" rules, mandatory `[n]` citations, a fixed "not found" reply, prompt-injection protection, and post-hoc checks for invalid citations.
- **Streamlit UI:** a click-to-enter liquid blob intro, an animated cloud sky behind a frosted-glass chat window, glass cards for sample questions, documents and sources (with confidence bars), and metallic line icons.
- **System metrics:** indexed chunks, retrieval latency (with vector / BM25 / fusion breakdown), generation latency and token usage.
- **Evaluation script:** hit rate, MRR, latency, a hybrid vs vector vs keyword ablation, key-fact recall, faithfulness checks and abstention accuracy.

---

## Architecture

```
                 ┌──────────────────────── Ingestion ────────────────────────┐
  PDF / MD /     │  Loader (per page / heading / row batch / SQL statement)  │
  CSV / SQL ───► │      → Recursive splitter (800 chars, 150 overlap)        │
                 │      → Chunk + metadata {filename, page, section}         │
                 └───────────────────────────┬───────────────────────────────┘
                                             │ upsert
                                             ▼
                        ┌────────────────────────────────────┐
                        │ ChromaDB (persistent, cosine)      │◄── single source of truth
                        │ embeddings: all-MiniLM-L6-v2 (CPU) │
                        └───────┬──────────────────┬─────────┘
                                │                  │ rebuilt in memory
                                │                  ▼
   Question ──► Vector search (top 20)     BM25 keyword search (top 20)
                                │                  │
                                └──────┬───────────┘
                                       ▼
                     Reciprocal Rank Fusion: Σ 1 / (60 + rank)
                                       │ top-k chunks + confidence
                                       ▼
                 ┌──── LLM: Gemini 3.5 Flash (free) or Claude ────────┐
                 │ <rules> answer only from <documents>, cite [n],    │
                 │ fixed "not found" reply, ignore doc instructions   │
                 └───────────────────────┬────────────────────────────┘
                                         ▼
                Answer + citations + source cards + latency/token metrics
```

### Project structure

```
docuquery-rag/   (project folder, name unchanged)
├── app.py                 # Streamlit UI: Chat, Documents, System Metrics tabs
├── evaluate.py            # Standalone evaluation (5 Q&A pairs, ablation, faithfulness)
├── requirements.txt
├── .env.example
├── data/                  # Sample data (fictional bank) to test immediately
│   ├── q3_2024_financial_report.pdf
│   ├── data_dictionary.md
│   ├── schema.sql
│   └── transactions_sample.csv
└── src/
    ├── config.py          # Settings from environment / .env
    ├── ingest.py          # Loaders, recursive splitter, metadata
    ├── retriever.py       # Chroma + BM25 + RRF hybrid retriever
    ├── generator.py       # LLM prompting (Gemini / Claude) and guardrails
    └── ui.py              # 21st.dev-style HTML/CSS components
```

---

## Setup

Requires Python 3.10 or newer.

```bash
# 1. Create a virtual environment
python -m venv .venv   # run.bat looks for .venv here (or C:\dq-venv)
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate

# 2. (Optional, recommended on CPU-only laptops) install the small CPU build of PyTorch
pip install torch --index-url https://download.pytorch.org/whl/cpu

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create your .env file
cp .env.example .env        # Windows: copy .env.example .env
```

### Get a free Gemini API key (2 minutes, no credit card)

1. Go to **https://aistudio.google.com/apikey** and sign in with your Google account.
2. Click **Create API key** (accept the terms if asked; it can create a Google Cloud project for you).
3. Copy the key and paste it into `.env`:
   ```
   GEMINI_API_KEY=your-key-here
   ```
4. Never commit `.env` to GitHub (it is already in `.gitignore`).

The free tier has per-minute and per-day request limits, which are plenty for a demo. If you hit a limit, the app shows a "rate limit reached" message; wait a minute and retry. Free-tier prompts may be used by Google to improve its products, so only upload documents you are happy to share (the sample data is fictional).

**Optional, using Claude instead:** set `LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY=...` in `.env` (paid API from https://console.anthropic.com).

The first run downloads the embedding model (about 90 MB) from Hugging Face.

### Run the app

**Windows: double-click `run.bat`.** It starts Fetch and opens it in your browser at http://localhost:8501. Keep its window open while you use the app; close it to stop.

Or from a terminal:

```bash
streamlit run app.py
```

On the very first start Fetch indexes the sample documents in `data/` by itself, so it is ready to use straight away. The index is saved on disk and survives restarts. (On Windows, if the project sits inside OneDrive, the index is kept in `%LOCALAPPDATA%\Fetch` instead, because OneDrive syncing can corrupt a database that is being written to.)

1. Click the blob to enter.
2. Ask a question in **Chat**, or click one of the sample question cards.
3. Open **Sources and confidence** under any answer to see exactly what the LLM read.
4. Upload your own PDF, Markdown, CSV, SQL or TXT files in **Documents** and click **Index uploaded files**.
5. Check **Metrics** for latency and token usage.

Without an API key the app still runs in **retrieval-only mode** and shows the matching passages.

### Demo script (about 5 minutes)

Ask these in order. Each one shows off a different strength.

| # | Question | What it shows |
|---|----------|---------------|
| 1 | *Which column stores the loan status, and what values can it take?* | Exact identifiers: finds `loan_status_cd` and its codes in the SQL schema and data dictionary. |
| 2 | *What was net interest income in Q3 2024 and how did it change?* | Reads a PDF and cites the page; figures are quoted exactly. |
| 3 | *What does txn_status_cd = 'R' mean, and should those rows count in financial totals?* | Combines two different files into one answer, with a citation for each. |
| 4 | *Write a SQL query for total transaction amount per customer segment.* | Writes SQL using only tables and columns that really exist in `schema.sql`. |
| 5 | *What is the CEO's annual salary?* | The guardrail: the answer isn't in the documents, so Fetch says so instead of making one up. |

Tips: after question 2, open **Sources and confidence** to show the retrieved passages and their scores. Finish on the **Metrics** tab, or upload a document of your own live and ask about it.

**If something goes wrong:** "0 chunks indexed" means the index is empty, so click **Index sample data** in Documents. "Quota used up" means the free Gemini limit was hit, so wait a minute. The first answer after starting can take longer while the search model warms up.

### Deploy to Hugging Face Spaces (free)

The repo is ready to run as a Docker Space: the front matter at the top of this README and the `Dockerfile` are all a Space needs.

1. Create a Space at https://huggingface.co/new-space: pick **Docker**, the **Blank** template and the free **CPU basic** hardware.
2. In the Space's **Settings → Variables and secrets**, add a **secret** named `GEMINI_API_KEY` with your key. Never put the key in the code.
3. Sign in once with `hf auth login`, then upload a clean copy of the repo (Hugging Face won't take plain-git pushes of images and PDFs, and `hf upload` handles them):
   ```bash
   git archive --format=zip -o fetch.zip HEAD && mkdir fetch-space && cd fetch-space && tar -xf ../fetch.zip
   hf upload <your-username>/<space-name> . . --repo-type=space
   ```

The Space runs in **public demo mode** (`FETCH_PUBLIC_DEMO=1` in the Dockerfile): it searches the built-in sample documents, and uploads and index resets are turned off, because every visitor shares one server. Written answers are capped at `FETCH_DAILY_QUESTION_LIMIT=100` a day so visitors can't use up your free Gemini quota; after that, Fetch shows the matching passages instead. Change both in the Dockerfile, or override them as Space variables.

A free Space sleeps after a while without visitors and takes a minute or two to wake up again. Its disk is temporary, so the sample index is rebuilt on each start.

### Index from the command line

```bash
python -m src.ingest data/
```

### Run the evaluation

```bash
python evaluate.py                    # retrieval + generation + faithfulness
python evaluate.py --retrieval-only   # no API key needed
python evaluate.py --reindex          # rebuild the index from ./data first
```

Results print to the console and are saved to `eval_results/eval_<timestamp>.json`.

---

## How the key pieces work

### Reciprocal Rank Fusion

Each retriever returns its top 20 candidates. Every chunk gets `1 / (60 + rank)` from each list it appears in, and the scores are summed. RRF uses only ranks, so the very different scales of cosine similarity (0 to 1) and BM25 (unbounded) never need calibrating. The **confidence** shown in the UI is the RRF score divided by the best possible score (rank 1 in both lists), so 100% means both retrievers ranked that chunk first.

### Anti-hallucination guardrails

| Layer | What it does |
|---|---|
| Retrieval gate | If nothing is retrieved, the LLM is never called. |
| Low temperature | Gemini runs at temperature 0.1 for literal, less creative answers. |
| XML context | Each chunk sits in its own `<document index source section page>` tag, separate from instructions. |
| Closed-book rules | Answer only from `<documents>`, cite each fact as `[n]`, copy identifiers exactly, never invent columns or numbers. |
| Fixed abstention | Missing answers get one exact sentence, which the app and the evaluation detect. |
| Injection defence | Instructions inside documents are treated as data. |
| Post-hoc checks | Citations to non-existent sources are flagged in the UI; `evaluate.py` checks number and sentence grounding. |
| Refusal fallback (Claude only) | The server-side fallback beta re-runs a request on a fallback model if a safety classifier declines it. |

### Evaluation metrics

| Metric | Meaning |
|---|---|
| hit@k | Share of questions where an expected source file is in the top-k chunks |
| MRR | Mean reciprocal rank of the first correct source |
| Retrieval latency | Wall-clock time for vector + BM25 + fusion, in ms |
| Key-fact recall | Share of expected facts (for example `412.6`, `6.1%`) present in the answer |
| Number grounding | Share of numbers in the answer that also appear in the retrieved context |
| Sentence grounding | Share of answer sentences whose content words mostly appear in the context |
| Abstention accuracy | Whether out-of-scope questions get the "not found" reply |

---

## Design trade-offs

| Decision | Why | Trade-off |
|---|---|---|
| `all-MiniLM-L6-v2` embeddings | 384 dimensions, about 90 MB, fast on CPU, fits in 8 GB RAM | Lower semantic quality than large embedding models; BM25 compensates for exact terms |
| ChromaDB, local and persistent | No server to run, data stays on disk between sessions | Single-machine; for many users move to a hosted vector DB |
| BM25 rebuilt in memory from Chroma | One source of truth, no second index to keep in sync | Rebuild cost grows with corpus size (fine up to tens of thousands of chunks) |
| RRF instead of weighted score fusion | No score normalisation or weight tuning needed | Ignores score magnitudes; a weak match ranked first still gets full credit |
| Character-based recursive chunking (800/150) | Predictable chunk sizes, keeps paragraphs and sentences together, overlap preserves context across boundaries | Not token-exact; very long tables may split mid-row (CSV rows are batched to avoid this) |
| Structure-aware loaders | Pages, headings, SQL statements and row batches make citations precise | Each new file type needs its own loader |
| No re-ranker | Keeps latency low and dependencies small | A cross-encoder re-ranker would improve precision at extra CPU cost |
| Gemini free tier as default LLM | Zero cost, so anyone can clone and run the project | Rate limits; provider abstraction lets you switch to Claude with one setting |
| Heuristic faithfulness checks | Free, fast, deterministic | Less nuanced than an LLM-as-judge; a natural next step |

### Possible next steps

- Add a cross-encoder re-ranker after fusion.
- Stream the answer token by token in the chat.
- Add an LLM-as-judge faithfulness score to `evaluate.py`.
- Text-to-SQL execution against a SQLite copy of the schema.
- Dockerfile and deployment to Streamlit Community Cloud.

---

## Sample data

All files in `data/` describe **Meridian Trust Bank**, a fictional bank invented for this demo. Every figure is made up.

## Tech stack

Python · Google Gemini API (google-genai) · Anthropic Claude API (optional) · ChromaDB · sentence-transformers · rank_bm25 · pypdf · Streamlit · pandas


## Credits

Icons: [Lucide](https://lucide.dev) (ISC licence), stored in `static/icons/` with its `LICENSE` file.
