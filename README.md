# context-rot-benchmark

What does each context strategy change in **answer retention**, **speed** and **cost**?

A reproducible, budget-capped benchmark of context-engineering strategies for LLMs: full context, prompt caching, RAG, compression and hybrid pipelines. Built for AIP444 (Seneca Polytechnic), Group 6, topic 6: Context Engineering (long context, prompt caching, RAG, context rot).

## Status

Planning is done. The full run book is in [`experiment-plan.md`](experiment-plan.md). The starter code is not in this repo yet; it is listed in Appendix A of the plan.

## How it works

- **Haystack:** the 70 Node.js documentation files from lab 7.
- **Needles:** 50 invented API facts planted at known positions (2% to 98% depth), so a correct answer can only come from the context, not from training data.
- **Questions:** 70 per run: 50 that name the function, 10 that leave the name out, and 10 look-alikes with no answer (the model must say `NOT_FOUND`).
- **Scoring:** exact match on a single number, sorted into TP / FP / FN / TN. Headline metric is `retention = TP / answerable questions`. Latency (p50 / p95) and cost per query are logged for every answer.
- **One change at a time:** same model, same prompt, same questions, same data build (`SEED = 444`).

## Strategies and variables

| Strategy | Variables |
|---|---|
| Full context, no caching | context length (16k to 64k tokens), fact position |
| Full context + prompt caching | query gap, cache lifetime (5 min vs 1 h), prompt layout and breakpoints |
| RAG | top-k 1 to 5, chunk size, retrieval method (dense / BM25 / fused), re-ranking |
| Compression | ratio 10% or 50% (LLM summary vs random-sample control) |
| Hybrid | semantic search + re-ranker, with fallback to cached full context |
| Ladder | adds one component per step and reports the change in retention, speed and cost |
| Optional | best RAG on the full 70-file corpus (about 1.2 M tokens) |

## Setup in short

- **Model:** `anthropic/claude-haiku-5.5` through OpenRouter (explicit, adjustable prompt caching).
- **Embeddings and reranker:** `openai/text-embedding-3-small` and `cohere/rerank-5-fast`.
- **Language:** Python 3.
- **Budget:** $10 total. The expected spend is about $4.20, and the runner stops itself at $8.
- **Offline test:** the whole pipeline can be tested for free with a mock model before any paid call.

The plan lists every phase, its "done when" check and how to read the results.

## Known limitations

- The facts are synthetic and each answer is a single number.
- Facts are standalone sections, which favors heading-based chunking.
- Haiku 5.5 has no temperature control, so runs are repeated (1 for sweeps, 2 for the ladder).
- Reranker price, real tokens per character and latency are measured in Phase 0, not assumed.

## Team

Ajay (research and experiment design), Prabhnoor (report), Kavan (demo), Vithursh (slides, video, evaluation research).
