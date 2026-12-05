"""Fetch: a Streamlit app for asking questions about your documents (formerly DocuQuery-RAG).

Run:  streamlit run app.py
"""
from __future__ import annotations

import threading
import time
from datetime import date

import pandas as pd
import streamlit as st

from src import icons, sky, ui
from src.config import active_model, has_llm_credentials, settings
from src.generator import Generator, LLMError
from src.ingest import SUPPORTED_EXTENSIONS, chunk_bytes, chunk_file, iter_data_files
from src.retriever import HybridRetriever

st.set_page_config(page_title="Fetch", page_icon="static/fetch-icon.png", layout="centered", initial_sidebar_state="collapsed")
ui.inject_css()
st.markdown(icons.css(), unsafe_allow_html=True)  # metallic Lucide icons on tabs/buttons
# Click-to-enter 3D blob intro. Shown on every page open; hidden once the blob is clicked.
ui.splash()
sky.render()  # animated cloud sky behind the glass window (src/sky.py)


# --------------------------------------------------------------------------- #
# Cached resources & session state
# --------------------------------------------------------------------------- #
@st.cache_resource(show_spinner="Warming up the search model (the very first start downloads about 90 MB)...")
def get_retriever() -> HybridRetriever:
    return HybridRetriever()


@st.cache_resource
def get_generator() -> Generator | None:
    return Generator() if has_llm_credentials() else None


@st.cache_resource(show_spinner="First run: indexing the sample documents...")
def ensure_sample_index() -> int:
    """Index ./data once per server start if the index is empty, so a fresh setup is demo-ready."""
    added = 0
    if retriever.count() == 0:
        for path in iter_data_files(settings.data_dir):
            try:
                added += retriever.add_chunks(chunk_file(path))
            except Exception as e:  # one bad sample file shouldn't block the app
                print(f"[fetch] skipped {path.name}: {e}")
    return added


retriever = get_retriever()
generator = get_generator()
ensure_sample_index()

ss = st.session_state
ss.setdefault("messages", [])     # chat display: {role, content, sources, meta}
ss.setdefault("query_log", [])    # per-query metrics


def answer_question(question: str, mode: str, top_k: int, on_text=None, on_step=None) -> dict:
    """Retrieve + generate for one question. Logs metrics; returns an assistant message dict.

    Shared by the Chat tab and the floating assistant bubble, so both write to the same history.
    """
    if retriever.count() == 0:
        return {"role": "assistant", "meta": "", "sources": [],
                "content": "There are no documents to search yet. Open the **Documents** tab and click "
                           "**Index sample data**, or upload your own files."}
    if on_step:
        on_step("Searching your documents…")
    result = retriever.search(question, top_k=top_k, mode=mode)
    log = {"question": question, "mode": mode, "retrieval_ms": result.latency_ms,
           **result.timings, "llm_ms": 0.0, "input_tokens": 0, "output_tokens": 0,
           "n_sources": len(result.chunks),
           "top_confidence": result.chunks[0].confidence if result.chunks else 0.0}

    if not result.chunks:
        content = ("I couldn't find anything about that in the indexed documents. "
                   "Try different words, or upload the document that covers it.")
        meta = f"retrieval {result.latency_ms:.0f} ms"
    elif generator is None:
        content = ("**Retrieval-only mode** (add a free `GEMINI_API_KEY` to `.env` to get generated answers). "
                   "Top matching passages are below.")
        meta = f"retrieval {result.latency_ms:.0f} ms"
    elif not take_daily_question():
        content = ("This demo has reached today's limit of written answers, so here are the matching "
                   "passages instead. Written answers come back tomorrow.")
        meta = f"retrieval {result.latency_ms:.0f} ms"
    else:
        prior = ss.messages
        if prior and prior[-1]["role"] == "user" and prior[-1]["content"] == question:
            prior = prior[:-1]  # the question itself is sent separately
        history = [{"role": m["role"], "content": m["content"]}
                   for m in prior if m["role"] in ("user", "assistant")]
        try:
            if on_step:
                on_step(f"Found {len(result.chunks)} relevant passages. Writing the answer…")
            ans = generator.answer(question, result.chunks, history=history, on_text=on_text)
            content = ans.text
            if ans.invalid_citations:
                content += f"\n\n⚠️ _Unverified citation(s): {ans.invalid_citations}_"
            log.update(llm_ms=ans.latency_ms, input_tokens=ans.input_tokens,
                       output_tokens=ans.output_tokens)
            meta = (f"retrieval {result.latency_ms:.0f} ms · generation {ans.latency_ms:.0f} ms · "
                    f"{ans.input_tokens:,} in / {ans.output_tokens:,} out tokens")
        except LLMError as e:
            content, meta = f"❌ {e}", ""
        except Exception as e:  # anything unexpected: keep the app usable and say what happened
            content, meta = ("Something went wrong while writing the answer. Please try again. "
                             f"(Details: {type(e).__name__})"), ""

    ss.query_log.append(log)
    return {"role": "assistant", "content": content, "meta": meta, "sources": result.chunks}


@st.cache_resource
def _daily_counter() -> dict:
    return {"day": None, "used": 0, "lock": threading.Lock()}  # shared by every visitor of this server


def take_daily_question() -> bool:
    """Count one LLM answer against FETCH_DAILY_QUESTION_LIMIT; False once today's cap is used."""
    limit = settings.daily_question_limit
    if limit <= 0:
        return True
    c = _daily_counter()
    with c["lock"]:
        if c["day"] != date.today():
            c["day"], c["used"] = date.today(), 0
        if c["used"] >= limit:
            return False
        c["used"] += 1
        return True


# Search settings use the defaults (the settings sidebar was removed for a cleaner screen).
mode = "hybrid"
top_k = settings.top_k

# --------------------------------------------------------------------------- #
# Header: just the name, one line, and a status pill
# --------------------------------------------------------------------------- #
n_chunks = retriever.count()
ui.header(
    "Fetch",
    "Ask anything about your documents. Answers come only from your files, with sources.",
    status=f"{'Online' if generator else 'Retrieval-only'} · {n_chunks} chunks indexed",
    online=generator is not None,
)

tab_chat, tab_docs, tab_metrics = st.tabs(["Chat", "Documents", "Metrics"])

# --------------------------------------------------------------------------- #
# Documents tab
# --------------------------------------------------------------------------- #
with tab_docs:
    if settings.public_demo:
        # Everyone shares one index on a public server, so visitors can't upload or wipe it.
        ui.alert("This public demo searches the built-in sample documents of a fictional bank. "
                 "To use your own files, run Fetch on your computer (see the README).", "warn")
        files, index_uploads, index_samples, reset = None, False, False, False
    else:
        st.markdown("#### Upload & index")
        files = st.file_uploader(
            "PDF, Markdown, CSV, SQL or TXT",
            type=[e.lstrip(".") for e in SUPPORTED_EXTENSIONS],
            accept_multiple_files=True,
        )
        c1, c2, c3 = st.columns(3)
        index_uploads = c1.button("Index uploaded files", key="dq_btn_index_uploads", width="stretch", disabled=not files)
        index_samples = c2.button("Index sample data", key="dq_btn_index_samples", width="stretch")
        reset = c3.button("Reset index", key="dq_btn_reset", width="stretch")

    def run_indexing(named_payloads: list[tuple[str, bytes | None, object]]) -> None:
        bar = st.progress(0.0, text="Starting...")
        total_files = len(named_payloads)
        t0 = time.perf_counter()
        added, problems = 0, []
        for i, (name, data, path) in enumerate(named_payloads):
            bar.progress(i / total_files, text=f"Chunking {name}...")
            try:
                chunks = chunk_bytes(data, name) if data is not None else chunk_file(path)

                def cb(done, total, i=i, name=name):
                    frac = (i + done / max(total, 1)) / total_files
                    bar.progress(min(frac, 1.0), text=f"Embedding {name}: {done}/{total} chunks")

                if not chunks:
                    problems.append(f"{name}: no readable text found (a scanned PDF needs OCR first).")
                    continue
                added += retriever.add_chunks(chunks, progress=cb)
            except Exception as e:  # keep indexing the other files
                problems.append(str(e) if isinstance(e, ValueError) else f"{name}: couldn't index it ({type(e).__name__}).")
        bar.progress(1.0, text=f"Done: {added} chunks from {total_files} file(s) "
                               f"in {time.perf_counter() - t0:.1f}s")
        ss.index_notice = (added, total_files - len(problems), problems)

    if index_uploads and files:
        run_indexing([(f.name, f.getvalue(), None) for f in files])
        st.rerun()
    if index_samples:
        run_indexing([(p.name, None, p) for p in iter_data_files(settings.data_dir)])
        st.rerun()
    if reset:
        retriever.reset()
        st.rerun()

    if ss.get("index_notice"):
        n_added, n_ok, problems = ss.pop("index_notice")
        if n_ok:
            st.success(f"Indexed {n_ok} file(s), {n_added} chunks. They're ready to ask about in Chat.")
        for msg in problems:
            st.warning(msg)

    st.markdown("#### Indexed sources")
    sources = retriever.sources()
    if sources:
        ui.doc_cards(sources)
    else:
        ui.alert("Nothing indexed yet. Upload files or click 'Index sample data'.", "warn")

# --------------------------------------------------------------------------- #
# Chat tab
# --------------------------------------------------------------------------- #
with tab_chat:
    if ss.messages:
        with st.container(key="dq_clear", horizontal=True, horizontal_alignment="right"):
            if st.button("Clear chat", key="dq_clear_btn"):
                ss.messages = []
                st.rerun()
    if not ss.messages:
        st.markdown('<div class="dq-section-label">Try asking</div>', unsafe_allow_html=True)
        examples = [
            ("", "Which column stores the loan status, and what values can it take?"),
            ("", "What was net interest income in Q3 2024 and how did it change?"),
            ("", "Write a SQL query for total transaction amount per customer segment."),
        ]
        with st.container(key="dq_examples"):
            cols = st.columns(len(examples))
            for col, (icon, ex) in zip(cols, examples):
                if col.button(ex, width="stretch"):
                    ss.pending_question = ex

    for msg in ss.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("meta"):
                st.caption(msg["meta"])
            if msg.get("sources"):
                with st.expander(f"Sources and confidence ({len(msg['sources'])})"):
                    for i, c in enumerate(msg["sources"], start=1):
                        ui.source_card(i, c)

    question = st.chat_input("Ask about your documents...") or ss.pop("pending_question", None)
    if question:
        ss.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            live = st.empty()  # shows each step, then the answer as it streams in
            step = lambda msg: live.markdown(f'<div class="fx-typing"><span></span><span></span><span></span>{msg}</div>',  # noqa: E731
                                             unsafe_allow_html=True)
            reply = answer_question(question, mode, top_k,
                                    on_text=lambda t: live.markdown(t + " ▍"), on_step=step)
            live.markdown(reply["content"])
            if reply["meta"]:
                st.caption(reply["meta"])
            if reply["sources"]:
                with st.expander(f"Sources and confidence ({len(reply['sources'])})"):
                    for i, c in enumerate(reply["sources"], start=1):
                        ui.source_card(i, c)

        ss.messages.append(reply)

# --------------------------------------------------------------------------- #
# Metrics tab
# --------------------------------------------------------------------------- #
with tab_metrics:
    log = pd.DataFrame(ss.query_log)
    n_q = len(log)
    avg_ret = f"{log['retrieval_ms'].mean():.0f} ms" if n_q else "-"
    p95_ret = f"p95 {log['retrieval_ms'].quantile(.95):.0f} ms" if n_q else "no queries yet"
    tok_in = int(log["input_tokens"].sum()) if n_q else 0
    tok_out = int(log["output_tokens"].sum()) if n_q else 0
    avg_llm = f"{log['llm_ms'].mean():.0f} ms" if n_q and log["llm_ms"].sum() else "-"

    ui.metric_tiles([
        ("Indexed chunks", f"{retriever.count():,}", f"{len(retriever.sources())} source files"),
        ("Avg retrieval latency", avg_ret, p95_ret),
        ("Avg generation latency", avg_llm, active_model()),
        ("Tokens used", f"{tok_in + tok_out:,}", f"{tok_in:,} in · {tok_out:,} out"),
        ("Queries this session", str(n_q), f"chunk {settings.chunk_size} / overlap {settings.chunk_overlap}"),
    ])

    if n_q:
        st.markdown("#### Latency breakdown per query (ms)")
        st.bar_chart(log[["vector_ms", "bm25_ms", "fusion_ms"]].rename(
            columns={"vector_ms": "Vector", "bm25_ms": "BM25", "fusion_ms": "RRF fusion"}))
        st.markdown("#### Query log")
        st.dataframe(log, width="stretch", hide_index=True)
    else:
        ui.alert("Ask a question in the Chat tab to populate metrics.", "warn")
