"""run.py - ONE command runs the whole experiment, and is safe to stop (Ctrl+C) and restart.

  python run.py                    setup (docs, calibration, corpus, RAG tuning) + all experiments + report + charts
  python run.py --limit 5          smoke test: only the first 5 questions of every experiment (~$0.15)
  python run.py --exp rag_48k      one experiment          python run.py --list     show all experiments
  MOCK=1 python run.py             the same, offline and free (fake model)

Results: results/results.csv (one row per answer), results/report.md, results/charts/*.png
"""
import os, sys, csv, glob, json, argparse, datetime, threading
from concurrent.futures import ThreadPoolExecutor
import llm, score, strategies, experiments, compress, rag, corpus
from config import *

RUN_ID = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
FIELDS = ["run_id", "exp_id", "strategy", "size", "params", "qid", "qtype", "answerable", "bin", "rep", "gold",
          "distractor", "raw", "parsed", "outcome", "picked_distractor", "format_error", "latency_s", "t_retrieve_s",
          "prompt_tokens", "completion_tokens", "reasoning_tokens", "cached_tokens", "cache_write_tokens",
          "cost_computed", "cost_reported", "n_chunks", "gold_rank", "gold_rank_cand", "route", "achieved_ratio", "ts"]

_BASE = _RUN = 0.0 
_LOCK = threading.RLock()

def spent_before():
    """Everything paid so far: answer calls in the CSV, compression, calibration, embeddings and reranking."""
    s = sum(float(r["cost_computed"] or 0) for r in csv.DictReader(open(RESULTS))) if os.path.exists(RESULTS) else 0.0
    for p in glob.glob(f"{DATA_DIR}/compressed{SUFFIX}/*.json"):
        s += json.load(open(p)).get("one_time_cost_usd", 0)
    if os.path.exists(SETUP_LOG):
        for line in open(SETUP_LOG):
            d = json.loads(line)
            s += d.get("embed_cost_usd", 0) + d.get("rerank_calls", 0) * RERANK_COST_GUESS + d.get("other_usd", 0)
    return s


def spent_now():
    return _BASE + _RUN + llm.COUNTERS["embed_tokens"] * PRICE_EMBED + llm.COUNTERS["rerank_calls"] * RERANK_COST_GUESS


def budget_check():
    with _LOCK:
        if spent_now() >= BUDGET_USD:
            raise SystemExit(f"STOP: estimated spend ${spent_now():.2f} reached BUDGET_USD=${BUDGET_USD}. "
                             f"Rows written so far are kept; raise BUDGET_USD in config.py to continue.")


def refresh_base():
    global _BASE, _RUN
    with _LOCK:
        _BASE, _RUN = spent_before(), 0.0


def log_setup(kind, other_usd=0.0):
    os.makedirs("results", exist_ok=True)
    with _LOCK, open(SETUP_LOG, "a") as fh:
        fh.write(json.dumps(dict(run_id=RUN_ID, kind=kind, **llm.COUNTERS, other_usd=round(other_usd, 6),
                                 embed_cost_usd=round(llm.COUNTERS["embed_tokens"] * PRICE_EMBED, 6))) + "\n")
        for k in llm.COUNTERS:                   
            llm.COUNTERS[k] = 0
    refresh_base()


def done_keys():
    with _LOCK:
        if not os.path.exists(RESULTS):
            return set()
        return {(r["exp_id"], r["qid"], r["rep"]) for r in csv.DictReader(open(RESULTS))}


def write_row(row):
    global _RUN
    with _LOCK:
        _RUN += float(row.get("cost_computed") or 0)
        os.makedirs(os.path.dirname(RESULTS), exist_ok=True)
        new = not os.path.exists(RESULTS)
        with open(RESULTS, "a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerow(row)


def finish(row, ex, q, rep):
    parsed = score.parse(row["raw"])
    row.update(run_id=RUN_ID, exp_id=ex["id"], strategy=ex["strategy"], size=ex["size"],
               params=json.dumps(ex["params"], sort_keys=True), qid=q["qid"], qtype=q["qtype"],
               answerable=q["answerable"], bin=q["bin"], rep=rep, gold=q["gold"], distractor=q.get("distractor"),
               parsed=parsed, outcome=score.classify(parsed, q["gold"], q["answerable"]),
               picked_distractor=bool(q.get("distractor")) and parsed == q.get("distractor"),
               format_error=parsed is None, ts=datetime.datetime.now().isoformat(timespec="seconds"))
    return row


def run_questions(ex, gold, limit=None):
    """Every question of one experiment, one call at a time (so caching works and latency is clean)."""
    fn, done = strategies.STRATEGIES[ex["strategy"]], done_keys()
    n = min(x for x in (limit, ex.get("n"), len(gold)) if x)
    todo = [(rep, q) for rep in range(1, REPS + 1) for q in gold[:n] if (ex["id"], q["qid"], str(rep)) not in done]
    if not todo:
        return
    print(f"-> {ex['id']}: {len(todo)} questions")
    reads = []
    for rep, q in todo:
        nonce = f"{RUN_ID}-{ex['id']}-r{rep}"
        budget_check()
        row = finish(fn(q, ex["params"], nonce), ex, q, rep)
        write_row(row)
        if ex["params"].get("ttl") and ex["strategy"] == "full":
            reads.append(int(row.get("cached_tokens") or 0))
            if len(reads) == 5 and not any(reads): 
                raise SystemExit(f"STOP: {ex['id']} got no cache hits in 5 calls, so caching is not working through "
                                 f"OpenRouter. Nothing else is wrong; tell Ajay/Kavan before re-running.")


def ensure_docs():
    if not glob.glob(f"{corpus.DOC_DIR}/*.md"):
        print("No docs yet: downloading the Node.js docs (python fetch_docs.py)")
        import fetch_docs
        fetch_docs.main()


def calibrate():
    """REAL mode, once (~$0.002): measure Haiku 5.5's real characters per token, so '48k' really means 48k tokens."""
    if MOCK or os.path.exists(CALIBRATION):
        return
    if not corpus.corpus_ready():
        corpus.build_all()
    text = corpus.render(corpus.load_kb(LENGTHS[0]))
    q = corpus.load_gold()[0]
    msgs = strategies.build_messages(text, q["question"], None, "calibrate")
    r = llm.chat(msgs)
    chars = len(msgs[0]["content"]) + sum(len(b["text"]) for b in msgs[1]["content"])
    cpt = round(chars / r["prompt_tokens"], 4)
    print(f"calibration: model={MODEL} provider={r['provider']} prompt_tokens={r['prompt_tokens']} -> {cpt} chars/token; "
          f"answer={r['text'].strip()!r}; our cost ${r['cost_computed']:.5f} vs OpenRouter's ${r['cost_reported']}")
    if r["cost_reported"] and abs(r["cost_computed"] / r["cost_reported"] - 1) > 0.15:
        print("WARNING: our cost formula is >15% off OpenRouter's reported cost. Check PRICE_LO in config.py.")
    json.dump(dict(chars_per_token=cpt, model=MODEL, provider=str(r["provider"]), cost_reported=r["cost_reported"],
                   date=RUN_ID), open(CALIBRATION, "w"), indent=1)
    log_setup("calibrate", r["cost_computed"])


def tune_rag():
    """Retrieval-only grid (no answer-model calls): chunking x method x rerank x k, scored by Hit@k on the H and L
    questions (the C questions stay unseen). The winner goes to results/best_rag.json."""
    if os.path.exists(BEST_RAG_FILE):
        return
    facts = {f["id"]: f for f in corpus.load_facts()}
    qs = [g for g in corpus.load_gold() if g["qtype"] in ("H", "L")]
    rows, rerank_ok = [], USE_RERANK
    for chunking in RAG_CHUNKING:
        idx = rag.get_index(L_STD, chunking)
        for method in RAG_METHOD:
            for rr in (False, True):
                if rr and (not rerank_ok or chunking not in GRID_RERANK_CHUNKINGS or method not in GRID_RERANK_METHODS):
                    continue
                ranks, ctx = [], {k: [] for k in RAG_K}
                try:
                    for g in qs:
                        sent, _, _ = rag.retrieve(idx, g["question"], method, rr, max(RAG_K))
                        ranks.append(rag.gold_rank(sent, facts[g["fact_id"]]))
                        for k in RAG_K:
                            ctx[k].append(sum(len(c["content"]) for c in sent[:k]))
                except llm.FatalAPIError as e:
                    print(f"   reranker not available ({str(e)[:120]}) -> continuing WITHOUT reranking")
                    rerank_ok = False
                    continue
                for k in RAG_K:
                    rows.append(dict(chunking=chunking, method=method, rerank=rr, k=k, n=len(qs),
                                     hit_at_k=round(sum(r is not None and r <= k for r in ranks) / len(ranks), 3),
                                     avg_context_chars=int(sum(ctx[k]) / len(ctx[k]))))
    os.makedirs("results", exist_ok=True)
    with open(GRID, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    top = max(r["hit_at_k"] for r in rows)
    best = min((r for r in rows if r["hit_at_k"] >= top - 0.02), key=lambda r: r["avg_context_chars"])
    params = dict(k=best["k"], chunking=best["chunking"], method=best["method"], rerank=best["rerank"])
    json.dump(dict(params=params, hit_at_k=best["hit_at_k"], top_hit_at_k=top), open(BEST_RAG_FILE, "w"), indent=1)
    print(f"RAG tuned on retrieval alone: {params}  Hit@k={best['hit_at_k']} (best seen {top})")
    log_setup("rag_grid")


def prebuild(todo):
    """Build indexes and summaries BEFORE the parallel part (they write shared caches)."""
    for ex in todo:
        p = ex["params"]
        if ex["strategy"] in ("rag", "hybrid"):
            rag.get_index(p["L"], p["chunking"])
        if ex["strategy"] == "compressed":
            _, info = compress.compress_kb(p["method"], p["ratio"], p["L"])
            print(f"   {ex['id']}: achieved ratio {info['achieved_ratio']}, facts kept "
                  f"{compress.fact_survival(compress.compress_kb(p['method'], p['ratio'], p['L'])[0], corpus.load_facts()):.0%}")
    log_setup("prebuild")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true"); ap.add_argument("--exp"); ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=WORKERS)
    ap.add_argument("--no-compress", action="store_true", help="skip the 2 compression experiments (and their summaries)")
    a = ap.parse_args()
    refresh_base()
    try:
        ensure_docs()
        calibrate()
        if not corpus.corpus_ready():
            print("building corpus:", json.dumps(corpus.build_all()))
        tune_rag()
        reg = experiments.registry()
        if a.list:
            for e in reg:
                print(f"{e['id']:<22} {e['strategy']:<12} {json.dumps(e['params'])}")
            return
        todo = [e for e in reg if (a.exp is None or e["id"] == a.exp) and not (a.no_compress and e["strategy"] == "compressed")]
        if not todo:
            sys.exit(f"unknown experiment {a.exp}; use --list")
        gold = corpus.load_gold()
        prebuild(todo)
        print(f"spent so far ~${spent_now():.2f} of ${BUDGET_USD}; running {len(todo)} experiments x "
              f"{min(len(gold), a.limit or len(gold))} questions with {a.workers} in parallel")
        with ThreadPoolExecutor(max_workers=a.workers) as pool:
            for f in [pool.submit(run_questions, ex, gold, a.limit) for ex in todo]:
                f.result() 
    except llm.FatalAPIError as e:
        sys.exit(f"STOPPED: {e}\nRows written so far are kept; fix the problem and run the same command again.")
    finally:
        if any(llm.COUNTERS.values()):
            log_setup("run")
        print(f"total spent ~${spent_before():.2f} of ${BUDGET_USD}")
    if os.path.exists(RESULTS):
        import report, charts
        with open(RESULTS.replace("results.csv", "report.md"), "w") as fh:
            fh.write(report.build())
        with open(RESULTS.replace("results.csv", "failures.md"), "w") as fh:
            fh.write(report.failures())
        charts.main()
        print("report ->", RESULTS.replace("results.csv", "report.md"), "| charts ->", charts.OUT)


if __name__ == "__main__":
    main()
