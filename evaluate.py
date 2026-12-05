
from __future__ import annotations

import argparse
import json
import re
import statistics
import time
from datetime import datetime
from pathlib import Path

from src.config import active_model, has_llm_credentials, settings
from src.ingest import chunk_file, iter_data_files
from src.retriever import HybridRetriever, RetrievedChunk

EVAL_SET = [
    {
        "question": "Which column stores whether a loan is non-performing, and what code is used?",
        "expected_sources": ["schema.sql", "data_dictionary.md"],
        "key_facts": ["loan_status_cd", "NPL"],
    },
    {
        "question": "What was net interest income in Q3 2024 and how much did it grow quarter over quarter?",
        "expected_sources": ["q3_2024_financial_report.pdf"],
        "key_facts": ["412.6", "6.1%"],
    },
    {
        "question": "What does txn_status_cd = 'R' mean and should those rows be included in financial totals?",
        "expected_sources": ["data_dictionary.md", "schema.sql"],
        "key_facts": ["revers", "P"],
    },
    {
        "question": "What is the rule DQ-012 and how severe is it?",
        "expected_sources": ["data_dictionary.md"],
        "key_facts": ["outstanding_amt", "principal_amt", "Critical"],
    },
    {
        "question": "What is the CEO's annual salary?",
        "expected_sources": [],
        "key_facts": [],
        "expect_not_found": True,
    },
]

STOPWORDS = set("""a an the and or of to in on for with by is are was were be been it its this that
these those as at from than then which who whom what when where why how not no yes can may also into
about over under up down out per vs via""".split())


def content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9_.%$-]+", text.lower()) if w not in STOPWORDS and len(w) > 2}


def numbers(text: str) -> set[str]:
    return {n.rstrip(".").replace(",", "") for n in re.findall(r"\d[\d,]*\.?\d*", text)}


def faithfulness(answer: str, chunks: list[RetrievedChunk]) -> dict:
    context = " ".join(c.text for c in chunks)
    ctx_words, ctx_nums = content_words(context), numbers(context)
    body = re.sub(r"\[\d+\]", "", answer)  # strip citation markers
    ans_nums = numbers(body)
    sentences = [s for s in re.split(r"(?<=[.!?])\s+|\n+", body) if len(content_words(s)) >= 3]
    grounded = [len(content_words(s) & ctx_words) / len(content_words(s)) >= 0.6 for s in sentences]
    return {
        "number_grounding": round(len(ans_nums & ctx_nums) / len(ans_nums), 3) if ans_nums else 1.0,
        "ungrounded_numbers": sorted(ans_nums - ctx_nums),
        "sentence_grounding": round(sum(grounded) / len(grounded), 3) if grounded else 1.0,
    }


def retrieval_metrics(chunks: list[RetrievedChunk], expected: list[str]) -> tuple[bool, float]:
    if not expected:
        return True, 1.0
    files = [c.metadata.get("filename") for c in chunks]
    ranks = [i for i, f in enumerate(files, start=1) if f in expected]
    return bool(ranks), (1.0 / ranks[0]) if ranks else 0.0


def main() -> None:
    ap = argparse.ArgumentParser(description="Evaluate Fetch")
    ap.add_argument("--retrieval-only", action="store_true", help="skip Claude generation")
    ap.add_argument("--top-k", type=int, default=settings.top_k)
    ap.add_argument("--reindex", action="store_true", help="re-index ./data before evaluating")
    args = ap.parse_args()

    retriever = HybridRetriever()
    if args.reindex or retriever.count() == 0:
        print("Indexing sample data...")
        for f in iter_data_files(settings.data_dir):
            print(f"  {f.name}: {retriever.add_chunks(chunk_file(f))} chunks")
    retriever.search("warm up", top_k=1)  # load model + BM25 before timing

    generator = None
    if not args.retrieval_only:
        if has_llm_credentials():
            from src.generator import Generator
            generator = Generator()
        else:
            print("No LLM API key set (GEMINI_API_KEY): running retrieval-only.\n")

    # ---------------- Retrieval ablation ----------------
    ablation = {}
    for mode in ("hybrid", "vector", "keyword"):
        hits, mrrs, lats = [], [], []
        for item in EVAL_SET:
            if not item["expected_sources"]:
                continue
            r = retriever.search(item["question"], top_k=args.top_k, mode=mode)
            hit, rr = retrieval_metrics(r.chunks, item["expected_sources"])
            hits.append(hit); mrrs.append(rr); lats.append(r.latency_ms)
        ablation[mode] = {"hit_rate": round(sum(hits) / len(hits), 3),
                          "mrr": round(statistics.mean(mrrs), 3),
                          "avg_latency_ms": round(statistics.mean(lats), 2)}

    # ---------------- Per-question eval ----------------
    rows = []
    for n, item in enumerate(EVAL_SET, start=1):
        r = retriever.search(item["question"], top_k=args.top_k)
        hit, rr = retrieval_metrics(r.chunks, item["expected_sources"])
        row = {"id": n, "question": item["question"], "retrieval_ms": r.latency_ms,
               "hit": hit, "reciprocal_rank": round(rr, 3),
               "top_sources": [c.citation for c in r.chunks]}
        if generator:
            ans = generator.answer(item["question"], r.chunks)
            facts = item["key_facts"]
            recall = (sum(f.lower() in ans.text.lower() for f in facts) / len(facts)) if facts else None
            row.update(
                answer=ans.text, generation_ms=ans.latency_ms,
                input_tokens=ans.input_tokens, output_tokens=ans.output_tokens,
                key_fact_recall=recall, citations=ans.citations,
                invalid_citations=ans.invalid_citations, not_found=ans.not_found,
                abstention_correct=(ans.not_found == bool(item.get("expect_not_found"))),
                **faithfulness(ans.text, r.chunks),
            )
        rows.append(row)

    # ---------------- Report ----------------
    print("\n=== Retrieval ablation (answerable questions) ===")
    print(f"{'mode':<10}{'hit@k':>8}{'MRR':>8}{'latency ms':>12}")
    for mode, m in ablation.items():
        print(f"{mode:<10}{m['hit_rate']:>8.2f}{m['mrr']:>8.2f}{m['avg_latency_ms']:>12.1f}")

    print("\n=== Per-question results (hybrid) ===")
    for row in rows:
        print(f"\n[{row['id']}] {row['question']}")
        print(f"    retrieval {row['retrieval_ms']:.1f} ms | hit={row['hit']} | RR={row['reciprocal_rank']}")
        print(f"    sources: {', '.join(row['top_sources'][:3])}")
        if generator:
            print(f"    generation {row['generation_ms']:.0f} ms | tokens {row['input_tokens']} in / {row['output_tokens']} out")
            print(f"    key-fact recall={row['key_fact_recall']} | number grounding={row['number_grounding']} "
                  f"| sentence grounding={row['sentence_grounding']} | abstention ok={row['abstention_correct']}")
            if row["ungrounded_numbers"]:
                print(f"    ⚠ numbers not found in context: {row['ungrounded_numbers']}")
            print("    answer: " + row["answer"].replace("\n", " ")[:220] + ("..." if len(row["answer"]) > 220 else ""))

    summary = {"avg_retrieval_ms": round(statistics.mean(r["retrieval_ms"] for r in rows), 2),
               "hybrid_hit_rate": ablation["hybrid"]["hit_rate"], "hybrid_mrr": ablation["hybrid"]["mrr"]}
    if generator:
        recalls = [r["key_fact_recall"] for r in rows if r["key_fact_recall"] is not None]
        summary.update(
            avg_key_fact_recall=round(statistics.mean(recalls), 3),
            avg_number_grounding=round(statistics.mean(r["number_grounding"] for r in rows), 3),
            avg_sentence_grounding=round(statistics.mean(r["sentence_grounding"] for r in rows), 3),
            abstention_accuracy=round(statistics.mean(r["abstention_correct"] for r in rows), 3),
            total_tokens=sum(r["input_tokens"] + r["output_tokens"] for r in rows),
        )
    print("\n=== Summary ===")
    for k, v in summary.items():
        print(f"  {k}: {v}")

    out_dir = Path("eval_results"); out_dir.mkdir(exist_ok=True)
    out = out_dir / f"eval_{datetime.now():%Y%m%d_%H%M%S}.json"
    out.write_text(json.dumps({"timestamp": time.time(), "model": active_model() if generator else None,
                               "top_k": args.top_k, "summary": summary, "ablation": ablation,
                               "results": rows}, indent=2))
    print(f"\nSaved detailed log to {out}")


if __name__ == "__main__":
    main()
