"""estimate.py - calls, cost and time BEFORE you spend anything.   python estimate.py
   Assumptions: 10 output tokens per answer, 30% of hybrid questions fall back to full context,
   latency ~0.7 s + 1 s per 40k uncached prompt tokens (a guess: the real run measures it)."""
import os
os.environ.setdefault("MOCK", "1")
import experiments
from config import *

NQ = N_FACTS + N_NAMEFREE + N_UNANSWERABLE  
OUT = 10
P = PRICE_LO


def call(prompt, cached=0, write=0):
    return (prompt - cached - write) * P["inp"] + cached * P["read"] + write * P["w5m"] + OUT * P["out"]


def secs(uncached_tokens):
    return 0.7 + uncached_tokens / 40_000


def plan(ex):
    """-> (calls, usd, seconds) for one experiment."""
    p, n = ex["params"], (ex.get("n") or NQ) * REPS
    L = p.get("L", L_STD)
    rag_tokens = p.get("k", 3) * (250 if p.get("chunking") == "heading" else p.get("chunking", 1200) / CHARS_PER_TOKEN) + 300
    if ex["strategy"] == "closed_book":
        return n, n * call(150), n * secs(150)
    if ex["strategy"] == "full" and "ttl" in p:
        return n, REPS * (call(L + 300, write=L) + (NQ - 1) * call(L + 300, cached=L)), REPS * secs(L) + (n - REPS) * secs(300)
    if ex["strategy"] == "full":
        return n, n * call(L + 300), n * secs(L + 300)
    if ex["strategy"] == "rag":
        return n, n * call(rag_tokens), n * (secs(rag_tokens) + 0.3)
    if ex["strategy"] == "hybrid":
        fb = 0.3 * n
        return n + int(fb), n * call(rag_tokens) + call(L + 300, write=L) + fb * call(L + 300, cached=L), \
            n * (secs(rag_tokens) + 0.3) + fb * secs(300)
    if ex["strategy"] == "compressed":
        one_time = call(L) + L * p["ratio"] * P["out"]
        return n, n * call(L * p["ratio"] + 300) + one_time, n * secs(L * p["ratio"]) + 60
    raise ValueError(ex["strategy"])


def main():
    tot_calls = tot_usd = tot_s = 0
    longest = 0
    print(f"{'experiment':<20}{'calls':>7}{'cost':>9}{'minutes':>9}")
    for ex in experiments.registry():
        c, u, s = plan(ex)
        tot_calls += c; tot_usd += u; tot_s += s; longest = max(longest, s)
        print(f"{ex['id']:<20}{c:>7}{u:>9.3f}{s / 60:>9.1f}")
    rerank = 70 * len(GRID_RERANK_CHUNKINGS) * len(GRID_RERANK_METHODS) + 70 * len(LENGTHS) if USE_RERANK else 0
    extra = 0.02 + rerank * RERANK_COST_GUESS               
    print(f"\nanswer model: {tot_calls} calls, ${tot_usd:.2f}")
    print(f"+ embeddings ~$0.02 + reranker (worst case {rerank} calls x ${RERANK_COST_GUESS}) ~${rerank * RERANK_COST_GUESS:.2f}")
    print(f"TOTAL expected ~${tot_usd + extra + 0.01:.2f} incl. calibration  (a --limit 5 smoke test first adds ~$0.05)   "
          f"hard cap BUDGET_USD=${BUDGET_USD}")
    print(f"time: ~{tot_s / 60:.0f} min one experiment at a time; ~{max(tot_s / WORKERS, longest) / 60 + 3:.0f} min with "
          f"WORKERS={WORKERS} (+ ~3 min setup: docs, calibration, RAG tuning, summaries)")


if __name__ == "__main__":
    main()
