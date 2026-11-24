"""experiments.py - the complete list of experiments (one strategy + one parameter set each).

The design answers the research question directly: every strategy is run at every context size, so the report can
show WHERE cached long context beats retrieval and WHETHER more context lowers answer quality.

  closed book                   1 experiment   (floor: what the model guesses with no documents)
  full context, prompt cache    x 3 sizes      (answer quality vs size and fact position = context rot)
  full context, no cache        x 3 sizes, UNCACHED_SAMPLE questions only: it sends the SAME prompt as the cached run,
                                so it is only needed to measure what an uncached call costs and how long it takes
  RAG (auto-tuned settings)     x 3 sizes
  hybrid (RAG, then cached full context if RAG says NOT_FOUND)  x 3 sizes
  compression (LLM summary)     10% and 50% of the L_STD knowledge base
"""
import json, os
from config import *

DEFAULT_RAG = dict(k=3, chunking=1200, method="hybrid", rerank=False)  


def best_rag():
    """The RAG settings chosen by run.py's retrieval grid (results/best_rag.json), else DEFAULT_RAG."""
    if os.path.exists(BEST_RAG_FILE):
        return json.load(open(BEST_RAG_FILE))["params"]
    return dict(DEFAULT_RAG)


def E(id, strategy, params, size=None, n=None):
    return dict(id=id, strategy=strategy, params=params, size=size, n=n) 


def registry():
    b = best_rag()
    ex = [E("closed_book", "closed_book", {})]
    for L in LENGTHS:
        t = f"{L // 1000}k"
        ex += [E(f"full_{t}", "full", dict(L=L), L, n=UNCACHED_SAMPLE),
               E(f"cached_{t}", "full", dict(L=L, ttl="5m"), L),
               E(f"rag_{t}", "rag", dict(b, L=L), L),
               E(f"hybrid_{t}", "hybrid", dict(b, L=L, fallback=True), L)]
    for r in COMPRESS_RATIOS:
        ex.append(E(f"compressed{int(r * 100)}_{L_STD // 1000}k", "compressed", dict(method="summary", ratio=r, L=L_STD), L_STD))
    return ex



LABEL = {"closed_book": "closed book", "full": "1 full context", "cached": "2 prompt caching", "rag": "3 RAG",
         "compressed": "4 compression", "hybrid": "5 hybrid"}


def family(exp_id):
    """'cached_48k' -> 'cached', 'compressed50_48k' -> 'compressed'."""
    head = exp_id.split("_")[0]
    return "compressed" if head.startswith("compressed") else ("closed_book" if exp_id == "closed_book" else head)
