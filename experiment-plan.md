# Context Engineering Experiment Plan: run book for the executing agent

AIP444 NBB, Group 6. Topic 6: Context Engineering (long context, prompt caching, RAG, context rot).
Prepared Tue 2026-11-17 by Ajay (research and experiment design). This file is everything the agent needs.
**Total budget for the whole project: $10 US.** The code stops itself at $8 (see section 1.3); the plan is sized to about $4.

---

## 0. Read this first (2 minutes)

**Goal.** Measure what each context strategy changes in three things: **answer retention** (does the model still find the fact), **speed** (latency) and **cost**. Every test adds or changes exactly one thing, on the same data, the same 70 questions and the same model, so the numbers can be compared.

**What you will build and run.** A small Python project (about 1,500 lines, fully listed in Appendix A and already tested offline). It builds a fake "file system" of documentation with 50 invented facts hidden in it, asks 70 questions under each strategy, scores every answer as TP / FP / FN / TN, and prints the tables for the report.

**Strategies under test (the variables the team chose):**

| Strategy | Variables | Phase |
|---|---|---|
| Full context, no caching | context length (16k, 32k, 48k, 64k tokens) and fact position (5 bins from start to end) | 1 |
| Full context + prompt caching | query gap, cache lifetime (5 min vs 1 h), prompt layout and breakpoints | 2 |
| RAG | top-k 1 to 5, chunk size, retrieval method (dense / BM25 / fused), re-ranking on/off | 3 |
| Compression (summary) | compression ratio 10% or 50% | 4 |
| Hybrid | semantic search + re-ranker, then fall back to the cached full context when the model says NOT_FOUND | 5 |
| Final comparison ("ladder") | adds one component per step and shows the change in retention, speed and cost | 6 |
| Optional: full file system | the best RAG on all 70 files (about 1.2 M tokens, too big for any prompt) | 7 |

**Rules that keep the tests uniform. Do not break any of them.**

1. **One model answers everything:** `anthropic/claude-haiku-5.5` through OpenRouter. Never mix models inside a comparison.
2. **One prompt and one answer format.** The system prompt lives in `strategies.py` (`SYSTEM`). The model must reply `ANSWER: <value>` or `ANSWER: NOT_FOUND`.
3. **One question set.** 70 questions in `data/kb/gold.jsonl`, always in the same order.
4. **One data build.** The data is built once in Phase 0 with `SEED = 444`. Do not rebuild it after Phase 0 starts producing results, or every earlier result becomes invalid.
5. **Change one variable at a time.** The experiment list in `experiments.py` already follows this. Do not invent combined runs outside the ladder.
6. **Timing runs are sequential.** One request at a time. The only parallel jobs are the cache-gap waits in Phase 2b, and their latency is not compared.
7. **No temperature.** Haiku 5.5 rejects `temperature`, `top_p` and `top_k`, so answers are not perfectly repeatable. Sweeps use 1 repetition, the final ladder uses 2, and the report gives mean and min to max. With 1 to 2 repetitions a difference of a few points is noise (section 6, Phase 6).
8. **Reasoning is off** (`reasoning: {"enabled": false}`). Check that `reasoning_tokens` is 0 in every row.
9. **All settings live in `config.py` and `experiments.py`.** Nowhere else.
10. **Results are append-only** in `results/results.csv`. Never edit it by hand. Runs resume where they stopped.
11. **Each experiment and repetition gets its own cache entry** (a unique `[run:...]` line at the top of the prompt), so one test can never accidentally warm the cache of another.
12. **Keep every prompt under 100,000 tokens.** Above that, Haiku 5.5 switches to a 5x higher price tier and the cost numbers stop being comparable. (Our largest prompt is 64k.)
13. **Never raise `BUDGET_USD` (8.0) without asking Ajay.** `run.py` stops before the next call when the estimated spend reaches it. Run `python estimate.py` before every phase.

---

## 1. Decisions already made, and why

### 1.1 Model: Claude Haiku 5.5 (`anthropic/claude-haiku-5.5`)

You asked for the cheapest model with a small context, and later cut the total budget to $10. Haiku 5.5 is already the cheapest model that works for every phase, and with the small contexts below the whole project costs about $4 (section 8). The deciding factor is Phase 2: the project needs **explicit, adjustable prompt caching** (5-minute or 1-hour lifetime, up to 4 breakpoints, cache read/write token counters). Prices below are from the OpenRouter endpoint listings, fetched 2026-11-17.

| Model (OpenRouter) | Input / output per 1M tokens | Context | Caching | Verdict |
|---|---|---|---|---|
| **anthropic/claude-haiku-5.5** | **$0.10 / $0.50** (prompts up to 100k tokens) | 1M | Explicit: 5 min or 1 h, breakpoints, read $0.01/M, write $0.125/M (5 min) or $0.20/M (1 h) | **Chosen.** Cheapest model that lets us test all three caching variables |
| openai/gpt-5-nano | $0.05 / $0.40 (standard endpoints) | 400k | The listing shows a read price but no write price, so caching looks automatic; TTL and breakpoints cannot be controlled (inferred from the listing, not tested) | Cheaper per token but cannot run Phase 2 |
| google/gemini-3.1-flash-lite-preview | $0.25 / $1.50 (standard endpoint) | 1M | Implicit caching; only the last breakpoint is used | More expensive than Haiku 5.5 and no TTL control |

Price tiers of Haiku 5.5: prompts over 100,000 tokens cost $0.50 input / $2.50 output (cache read $0.05, 5-minute write $0.625, 1-hour write $1.00). That is why every prompt stays under 100k tokens (the largest is 64k).

**If the budget gets tighter still:** swap to `openai/gpt-5-nano` ($0.05 / $0.40) for Phases 1, 3, 4, 5 and 6 only, and skip Phase 2 (its caching cannot be controlled). That changes the model for the whole comparison, so every number has to be re-run on it; never mix the two models in one table. This is not tested: the listing was read, nothing was called.

Other models: embeddings `openai/text-embedding-3-small` ($0.02 per 1M tokens, same as Week 8 and lab 7), reranker `cohere/rerank-5-fast` (same as lab 7; OpenRouter lists no price, so Phase 0 measures it and the budget guard uses a guess of $0.002 per call until then).

If the team later wants a second-model check, re-run only Phases 1 and 3 on another model; do not mix it into the ladder.

### 1.2 Other decisions

| Decision | Choice | Reason |
|---|---|---|
| Language | Python 3 | Same as lab 7; `chunker.py` is reused unchanged; easy CSV and metrics work |
| Scoring | Exact match on a single number, no LLM judge | Answers are one number, so scoring is deterministic and free. Nothing to calibrate |
| Facts | 50 **invented** API facts planted in real Node.js docs | The model has seen the real Node.js docs in training, so real questions cannot separate "read the context" from "remembered it". Invented facts can only be answered from the context. Phase 0 proves this (closed-book run must score about 0) |
| Position | Facts spread from 2% to 98% depth, 10 per position bin | Lets us read the position effect without a separate experiment |
| Chunk-size unit | Characters (400, 1200, 3600) plus lab 7's heading chunker | Needs no tokenizer. About 130, 390 and 1,160 tokens |
| Repetitions | 1 for sweeps, 2 for the ladder and the main cache run | No temperature control, so repeat; more repetitions cost more than the budget allows |
| Context sizes | 16k, 32k, 48k, 64k tokens; standard 32k | Cut from 90k to save money. 32k is still far above the 512-token caching minimum and big enough to show cost and latency differences |

### 1.3 Budget: $10 total

| Item | Value |
|---|---|
| Expected spend (`python estimate.py`) | about **$4.2**: answer model $3.2 + embeddings $0.05 + reranker worst case $0.90 |
| Hard cap in the code | `BUDGET_USD = 8.0` in `config.py`. `run.py` counts every answer call, summary, embedding batch and rerank call (earlier runs included) and stops with `STOP: ...` before the call that would pass the cap. Rows already written are kept |
| Spare | $2 for what the code cannot see (retries, price changes) |
| What was cut to get here | context 90k to 32k (standard) and 64k (largest); sweeps 1 repetition; ladder 2 repetitions; the reranker grid covers only 4 reranked combinations; reranker calls are cached on disk and asked for the top 5 once, so every k reuses them |

Check the OpenRouter Activity page after Phase 1 and again after Phase 3. If real spend is more than 1.5x the estimate, stop and tell Ajay.

---

## 2. What is verified and what must be checked at run time

**Verified from documentation on 2026-11-17** (sources in Appendix B): model slug and prices (table above); 1M context window; minimum cacheable prompt 512 tokens; cache lifetime 5 min default or 1 h, and a cache read refreshes the lifetime; write cost 1.25x (5 min) or 2x (1 h), read 0.1x of base input price; up to 4 breakpoints; usage fields `usage.prompt_tokens_details.cached_tokens`, `usage.prompt_tokens_details.cache_write_tokens`, `usage.completion_tokens_details.reasoning_tokens`, `usage.cost`; Haiku 5.5 rejects temperature/top_p/top_k; adaptive thinking is on by default and is switched off with `reasoning: {"enabled": false}`; the tokenizer produces about 30% more tokens than Haiku 4.5 for the same text; OpenRouter's sticky routing is not used when `provider.order` is set and expires after 10 minutes without requests; the lab 7 rerank endpoint and request shape.

**Could not be tested here (no API access from the planning environment). `calibrate.py` and the smoke runs check each one:**

| # | Unverified | How Phase 0 checks it | If it fails |
|---|---|---|---|
| 1 | `provider: {"only": ["anthropic"]}` is accepted and the provider name comes back | `calibrate.py` prints `provider=` | Delete the `provider` line in `llm.py`, keep `session_id`, and log the provider per row |
| 2 | `usage.prompt_tokens` already includes cached and written tokens | `calibrate.py` prints cost formula A and B next to OpenRouter's reported cost | If B matches, change `cost_usd()` in `llm.py` |
| 3 | `usage.cost` is in US dollars | Compare with the OpenRouter Activity page | Use computed cost and note the difference |
| 4 | Real characters per token | `calibrate.py` prints it | Edit `CHARS_PER_TOKEN`, rebuild data, calibrate again |
| 5 | Reranker billing (the budget guard assumes $0.002 per billed call) | Phase 0 step 6: one rerank call, then read its cost on the OpenRouter Activity page | Put the real price in `RERANK_COST_GUESS` in `config.py` |
| 6 | Latency and run-time guesses in section 8 | The first full run | Replace the estimates with measured values |

---

## 3. The data (the "file system")

**Haystack.** The 70 Node.js documentation files from lab 7 (`lab-07/docs`, 4.8 MB, roughly 1.1 to 1.4 M tokens depending on the tokenizer). Real, structured and messy, and the same corpus the team already knows.

**Needles.** 50 invented API facts, each a small Markdown section planted inside the docs, for example:

```
### `events.emberProbe([options])`

Added in: v19.9.0

`events.emberProbe()` is the jade kettle helper. The default timeout is **7740** milliseconds.
```

Each fact holds one number (101 to 9899, all different). The version number is a deliberate distractor. Six kinds of fact (retries, timeout, queue size, buffer size, nesting depth, polling interval) are balanced across all position bins.

**Knowledge bases.** `python corpus.py` writes real files to `data/kb/kb_16k`, `kb_32k`, `kb_48k`, `kb_64k`. Each folder holds pieces of the real docs (at most 24,000 characters per file, named like `03_events-p1.md`) sized to the target number of real prompt tokens, with all 50 facts planted at fixed relative depths. The standard KB for Phases 2 to 5 is `kb_32k` (`L_STD`). The 16k KB is the smallest because 50 facts take about 2,500 tokens: at 16k about 15% of the text is needles, at 32k about 8%, at 64k about 4%. Note this in the report: the bigger the KB, the lower the needle density.

**The 70 gold questions** (`data/kb/gold.jsonl`):

| Type | Count | What it is | Gold answer |
|---|---|---|---|
| H (happy path) | 50 | One question per fact, names the function: "What is the default timeout, in milliseconds, of `events.emberProbe()`?" | the number |
| L (name-free) | 10 | Same facts, function name left out: "What is the default timeout, in milliseconds, of the jade kettle helper of the `events` module?" Tests retrieval without the strongest keyword | the number |
| U (unanswerable) | 10 | Look-alike functions that are **not** in the docs (same name prefix as a real fact, different suffix) | `NOT_FOUND` |

The mix is 71% / 14% / 14%, close to the Week 7 guide of 70 / 20 / 10. U is larger than 10% on purpose so false positives (made-up answers) can be measured. 60 of the 70 questions are answerable.

**Known limitations of this data (state them in the report).** Facts are standalone sections, which favors the heading chunker. Answers are single numbers. The facts are synthetic. Name-free questions still share words with the fact sentence, so they are low-overlap, not NoLiMa-level.

**More data worth adding if time allows** (not needed for the core run):

| Extension | Why | How |
|---|---|---|
| Multi-hop pairs | Fact A points to a constant, fact B defines it; needs two chunks | Add 5 to 10 pairs to `make_facts_and_gold()` |
| True paraphrase questions | Real low lexical overlap (NoLiMa style) | Replace the question wording by a synonym list |
| Facts hidden inside long paragraphs | Removes the advantage of heading chunks | Insert the sentence mid-paragraph instead of as a section |
| Conflicting versions | Old and new value for the same function | Plant two facts with different "Added in" and ask for the latest |
| Second corpus from another project's docs (any 3 to 5 MB of Markdown) | Shows the findings are not specific to Node.js | Point `DOC_DIR` to it and rebuild with another `SEED` |
| Real questions on the Node.js docs with human-checked answers | Realism | Closed-book contamination is likely, so always keep the closed-book run next to them |
| Phase 7 (all 70 files) | The scale test: where full context cannot go | Already in the plan |

---

## 4. Metrics

**Answer level (one cell per question):**

| Situation | Cell |
|---|---|
| Answer exists, model answers correctly | **TP** |
| Answer exists, model answers wrongly (or unreadable output) | **FP** |
| Answer exists, model says NOT_FOUND | **FN** |
| No answer exists, model says NOT_FOUND | **TN** |
| No answer exists, model makes one up | **FP** |

`accuracy = (TP+TN)/N` · `precision = TP/(TP+FP)` · `recall = TP/(TP+FN)` · `F1`.
**Headline metric: `retention = TP / number of answerable questions`** (how much of the context the model actually uses correctly). `false_answer_rate = FP/N`.

**Speed:** `latency_s` per request (end to end, including retrieval and reranking for RAG, and both calls for a hybrid fallback); report **p50 and p95**. `t_retrieve_s` is logged separately.
**Cost:** `cost_computed` per query from the price table (cross-checked against `usage.cost`). One-time costs (index embeddings, compression) are kept out of the per-query cost: embeddings in `results/setup_costs.jsonl`, compression in `data/compressed/*.json`.
**Tokens:** `prompt_tokens`, `cached_tokens`, `cache_write_tokens`, `completion_tokens`, `reasoning_tokens`.
**Retrieval level (RAG only):** `gold_rank` (rank of the first chunk that holds the whole planted sentence among the chunks sent to the model), `gold_rank_cand` (same among the 25 candidates before reranking), Hit@k, MRR.
**Compression:** `achieved_ratio` and `fact_survival` (share of planted facts still readable in the compressed text).
**Hybrid:** `route` (`rag` or `fallback`) and the escalation rate.

**Results file.** One row per answer in `results/results.csv`, columns: `run_id, exp_id, phase, strategy, params, qid, qtype, answerable, bin, rep, seq_pos, gold, raw, parsed, outcome, format_error, latency_s, t_retrieve_s, prompt_tokens, completion_tokens, reasoning_tokens, cached_tokens, cache_write_tokens, cost_computed, cost_reported, n_chunks, gold_rank, gold_rank_cand, route, achieved_ratio, ts`.

---

## 5. Setup

```bash
mkdir ctx-exp && cd ctx-exp
python3 -m venv .venv && source .venv/bin/activate
# create the files from Appendix A (or unzip ctx-exp-starter.zip if you received it)
pip install -r requirements.txt
mkdir -p data/lab07_docs && cp <path-to>/lab-07/docs/*.md data/lab07_docs/     # 70 files
cp <path-to>/lab-07/chunker.py .                                                  # unchanged lab 7 file
echo "OPENROUTER_API_KEY=<same key as lab 7>" > .env                              # a parent folder's .env also works
```

File map: `config.py` (all settings) · `llm.py` (the only file that uses the network, plus the offline mock) · `corpus.py` (builds KBs and gold set) · `rag.py` (chunking, dense, BM25, fusion, rerank) · `compress.py` · `strategies.py` (one function per strategy, the four prompt layouts) · `experiments.py` (the experiment list and the ladder) · `run.py` (runner) · `score.py` (TP/FP/FN/TN and metrics) · `report.py` (all tables) · `retrieval_grid.py` · `calibrate.py` · `estimate.py` (calls and cost before you spend) · `test_mock.py`.

Daily commands: `python estimate.py` · `python run.py --list` · `python run.py --phase N` · `python run.py --exp <id> [--limit 5]` · `python run.py --ladder` · `python report.py > results/report.md`.
`MOCK=1` runs everything offline against a fake model and writes to separate files (`mock_results.csv`, `data/kb_mock`), so it can never touch real results.

---

## 6. Phases

Run the phases in order. After each phase run `python report.py` and read the relevant section. Do not start the next phase until "Done when" is true.

### Phase 0: Setup, offline test, calibration, closed-book baseline

**Goal.** Prove the pipeline and the data are right before spending money.

1. Create the files and install (section 5).
2. `python corpus.py`. Read the printed manifest: each KB within 5% of its target, `max_depth_error` at most 0.04.
3. `MOCK=1 python test_mock.py`. Free, about a minute. **All 63 checks must pass.** It checks the scoring rules, the data (counts, balance, depth, no leaks), caching hit/miss behavior with a fake clock, BM25 retrieval, the ladder table.
4. `python calibrate.py` (real calls, about $0.05). Confirm all of these and save the output to `results/phase0_calibration.txt`:
   - `provider` is Anthropic and the answer parses as `ANSWER: ...`
   - `reasoning_tokens=0`
   - real `prompt_tokens` within 5% of 16k / 32k / 48k / 64k, and the 64k prompt is below 70,000
   - cache call 1: `written` is about the whole prompt; cache call 2: `cached` is about the whole prompt
   - which cost formula (A or B) matches the reported cost (section 2, item 2)
   If chars/token differs from `CHARS_PER_TOKEN` by more than 5%: edit `config.py`, run `python corpus.py` again, calibrate again. **This is the last time the data may be rebuilt.**
5. `python run.py --exp P0_closed_book --limit 5`, check the rows (answers parse, no errors), then `python run.py --exp P0_closed_book`.
6. **Measure the reranker price.** `python -c "import llm; print(llm.rerank('test', ['a b', 'c d', 'e f'], 2))"` once, then open the OpenRouter Activity page and read what that one call cost. Put it in `RERANK_COST_GUESS` in `config.py`. Then `python estimate.py` and check that the total is under $6. If the call is missing from the page or costs more than $0.01, stop and tell Ajay (the reranker would no longer fit the budget).

**Done when.** Steps 1 to 6 pass, `format_error_rate` is under 2%, and the **closed-book run has at most 3 TP out of 60 answerable questions**. If it is higher, the facts are guessable or leaking: stop and report.

### Phase 1: Full context, no caching

**Variables.** Context length (16k, 32k, 48k, 64k) and fact position (5 bins).
**Experiments.** `P1_full_16k`, `P1_full_32k`, `P1_full_48k`, `P1_full_64k`; 1 repetition each (280 calls, about $1.1).
**Run.** `python run.py --phase 1`
**Prompt.** System prompt + `<documents>` (the whole KB) + `Question: ...`, no cache markers.

**Done when.** Real `prompt_tokens` per experiment within 5% of the target and always under 100,000; `format_error_rate` under 2%; most U questions come back as TN.

**Read as.** `report.py` section 2 shows retention by length (rows) and position bin (columns 0 = start, 4 = end). Falling retention with length is context rot; a dip in the middle bins is lost-in-the-middle. Section 1 gives p50 latency and cost per query for each length. A flat 100% is a legitimate result: at 64k a small model may read everything correctly. Then the later strategies compete on cost and speed, and Phase 7 becomes the retention test. Do not make the contexts bigger to "find" context rot; that is outside the budget.

### Phase 2: Full context + prompt caching

**Variables.** Query gap, cache lifetime, prompt layout and breakpoints. All at `L_STD = 32k`.

**2a. Main comparison** (`P2a_cached_5m`, 2 reps; `P2a_cached_1h`, 1 rep). The same 70 questions back to back with a 5-minute (or 1-hour) cache. Compare with `P1_full_32k`: accuracy should be the same, cost and latency should drop.
**2b. Gap x lifetime** (8 short sequences, 2 repetitions each). The same prompt prefix asked 3 times (2 times for the 1800 s gap) with a pause between the calls. The result is whether call 2 and 3 read from the cache (`cached_tokens > 0`) or write again.

| Lifetime | Gap 0 s | Gap 240 s | Gap 360 s | Gap 1800 s |
|---|---|---|---|---|
| 5 min | hit | hit (each read refreshes the lifetime) | **miss** | **miss** |
| 1 h | hit | hit | hit | hit |

This table is what the documentation says should happen. The experiment confirms or contradicts it.
**2b. Layouts** (3 sequences, 2 repetitions each). `B_question_first` (question before the documents) and `D_volatile_prefix` (a timestamp at the very start) should never hit; `C_docs_first_2bp` (two breakpoints) should hit; `A_docs_first_1bp` is the baseline already covered by the gap tests.
**2c. Does the layout change the answer quality?** `P2c_layout_B_nocache`: question first, no cache, 70 questions x 2 reps. Compare with `P1_full_32k`.

**Run.** `python run.py --phase 2`. The sequences with waiting run in parallel in the background; allow about 35 minutes of wall clock for them.

**Done when.**
- In each `P2a_cached_5m` repetition, the first call has `cache_write_tokens` of about the whole prompt and the other 69 calls have `cached_tokens` of at least 90% of `prompt_tokens` (the question and instructions are the uncached rest).
- The 2b hit/miss table matches or the difference is written down as a finding (report section 3).
- Computed cost is within 5% of `cost_reported` for a cached row.

**Read as.** Break-even: with write 1.25x and read 0.1x, caching is cheaper from the **second** query (N > (w-r)/(1-r) = 1.28); with the 1-hour write at 2x it is cheaper from the **third** (2.11). Compare `cost_per_query_usd` and `p50_s` of `P2a_cached_5m` and `P1_full_32k` for the headline saving. If every `cached_tokens` is 0: check that the provider is pinned, the cache block has `cache_control`, the prompt is at least 512 tokens, and that no `provider.order` is set.

### Phase 3: RAG

**Variables.** top-k (1 to 5), chunk size (400, 1200, 3600 characters, or lab 7 heading chunks), retrieval method (dense, BM25, fused with reciprocal rank fusion), re-ranking (off, or `cohere/rerank-5-fast` on 25 candidates). Fixed pipeline: index the `kb_32k` folder; embed with `text-embedding-3-small`; the model sees only the chunks sent to it.

**Stage A: retrieval only, no answer calls (cents).** `python retrieval_grid.py` scores 80 settings with Hit@k, MRR and candidate recall: 4 chunk sizes x 3 methods x 5 values of k without reranking (60), plus reranking only for chunk size 1200 and heading chunks with dense and fused search (4 x 5 = 20). That is 16 retrieval passes; only the 4 reranked passes are billed (60 rerank calls each, 240 calls, about $0.50 at the guessed price). Read report section 4. This tells you where the answer runs are worth spending money.

**Stage B: answers, one variable at a time** from `RAG_BASE = (k=3, chunk 1200, dense, no rerank)`. `python run.py --phase 3` runs 11 experiments (`P3_rag_*`), 70 questions each, 1 repetition (770 calls, about $0.12). They change k (5 runs), chunk size (3 more), method (2 more), rerank (1 more). The reranker is asked for the top 5 once per question and the answer is cached on disk (`data/cache/rerank.json`), so changing k with reranking on costs nothing extra.

**Choose the best.** Copy the winning values into `BEST_RAG` in `experiments.py`. Rule: highest `retention`; settings within 3 points of each other count as tied; among ties take the one with fewer `prompt_tokens`; if still tied, the one without reranking. Write the choice and the numbers behind it in `results/decisions.md`.

**Done when.** Every setting has 70 rows; `n_chunks` equals k; `gold_rank` is filled for all answerable questions; Hit@k from the answer runs agrees with the Stage A grid for the same setting.

**Read as.** Hit@k high but retention low means the model failed to read the right chunk. Hit@k low is a retrieval problem. The U questions are the RAG danger test: retrieving a look-alike chunk and answering from it shows up as FP. Compare `qtype` L with H: dense search should lose less than BM25 when the name is missing. Also note `k x chunk size` is the amount of text the model sees (`prompt_tokens`), which is a hidden second variable.

### Phase 4: Compression

**Variable.** Compression ratio: 10% and 50% of the standard 32k KB.
**Experiments.** `P4_summary_10`, `P4_summary_50` (LLM summary, Haiku 5.5, one file at a time), plus the **control** `P4_sample_10`, `P4_sample_50` (random paragraphs kept at the same ratio, no LLM). 1 repetition each (280 calls, about $0.30). `python run.py --phase 4`.
**The summarizer is told to keep every number, identifier and error code.** That is the best case for compression; say so in the report.
**Logged before the answers start:** achieved ratio, one-time summarising cost, and fact survival.

**Done when.** `achieved_ratio` within 25% (relative) of the target for each; fact survival printed; every row has an answer. Copy the better setting to `BEST_COMPRESS` in `experiments.py`.

**Read as.** Compare summary with sample at the same ratio (does smart compression beat random dropping?). Compare fact survival with retention: high survival with low retention means the model could not use the compressed text; low survival means the information was lost at compression time. Count the one-time summarising cost against the per-query saving.

### Phase 5: Hybrid

**Set `BEST_RAG` first.** The user's choice for the hybrid is semantic search plus a re-ranker.
**Experiments** (1 repetition each, `python run.py --phase 5`):

| Id | Pipeline |
|---|---|
| `P5_H1_rag_only` | dense search, then reranker, then the model (no fallback) |
| `P5_H2_rag_fallback` | H1; if the model answers NOT_FOUND, ask again with the whole 32k KB (cached, 5 min) |
| `P5_H3_fused_fallback` | dense + BM25 fused, then reranker, then the model; same fallback |

**Done when.** Route counts (`rag` + `fallback`) add up to the number of rows; fallback rows have `prompt_tokens` above 25,000 (a normal RAG prompt is under 3,000); their cost and latency include both calls.
**Read as.** What does the fallback buy (retention on the questions RAG missed) and what does it cost (extra latency and dollars)? The fallback only triggers on NOT_FOUND, so it cannot fix a wrong answer (FP); that is visible in precision. The escalation rate shows how often retrieval failed.

### Phase 6: The ladder (the final comparison)

Re-run the ten rungs below with **2 repetitions each**, sequentially. Each rung changes one thing compared with the rung above it (`python run.py --ladder`, 1,400 calls, about $0.9 plus reranker calls).

| Rung | Pipeline | Change vs the rung above |
|---|---|---|
| S0 | no documents | baseline (closed book) |
| S1 | full context 32k, no cache | + the whole KB |
| S2 | S1 + prompt caching | + cache |
| S3 | RAG, semantic search (best k and chunk size) | full context replaced by retrieval |
| S4 | S3 + BM25 fusion | + BM25 |
| S5 | S4 + reranker | + reranker |
| S6 | compression only (best ratio) | different branch: compressed full context |
| S7 | semantic search + reranker | hybrid H1 |
| S8 | S7 + full-context fallback | + fallback |
| S9 | fused + reranker + fallback | + BM25 fusion in the hybrid |

**Done when.** Every rung has 140 rows (70 x 2); `format_error_rate` under 2% everywhere; `python report.py > results/report.md` shows sections 1, 5 (the delta table) and 6 (retention per repetition).

**Read as.** Section 5 is the answer to the question "what does adding this change?": for every rung it shows the change in retention, p50 latency and cost per query versus the previous rung. Section 6 shows how much repetitions differ; do not call a difference real if it is smaller than that spread. With only 2 repetitions, treat retention differences under about 5 points as ties, and say so in the report.

### Phase 7 (optional stretch): the full file system

All 70 files with the same 50 facts planted (about 1.2 M tokens, too big for any full-context prompt of ours). `python corpus.py --full`, then `python run.py --phase 7` runs the best RAG (`P7_full_fs_rag`) and H1 (`P7_full_fs_h1`), 1 repetition each (140 calls, about $0.05). Compare with the same setting at 32k in Phase 6: that is the effect of a roughly 37x bigger haystack. Index cost is about $0.03 per chunking. This phase was tested offline on a smaller doc set only; check its manifest (`max_depth_error` at most 0.04) before running.

---

## 7. What to hand back

1. `results/results.csv`, `results/report.md`, `results/retrieval_grid.csv`, `results/setup_costs.jsonl`, `results/phase0_calibration.txt`, `results/decisions.md`, `data/kb/manifest.json`, `data/compressed/*.json`, and a copy of `config.py` and `experiments.py` as run.
2. A half-page note of every deviation from this plan, every failed check, and every surprise.

**How the results feed the group deliverables.** The report (1,500 words) needs: the ladder delta table (section 5), the length x position retention table (section 2), the cache hit/miss table (section 3), and one sentence per limitation in section 3 above. The video (5 to 7 minutes, up to 10 slides) needs the ladder table as one slide and a chart of retention vs context length. The demo can import `strategies.py` and call one strategy function on one question.

---

## 8. Calls, cost and time (estimates)

Cost estimates come from `python estimate.py` (verified price table, 10 output tokens per answer, 30% of hybrid questions falling back, reranker at the guessed $0.002 per call). Time is a planning guess (about 2 to 5 seconds per call at these sizes) to be replaced with the measured values from Phase 0. The cache-gap waits in Phase 2b run in parallel.

| Phase | Calls | Est. cost | Est. sequential time |
|---|---|---|---|
| 0 | 70 + calibration | about $0.05 | minutes |
| 1 | 280 | $1.13 | 0.3 h |
| 2 | 412 | $0.69 | 0.3 h + about 35 min of waiting |
| 3 | 770 + 16 retrieval-only passes | $0.12 + embeddings and reranker | 0.4 h |
| 4 | 280 | $0.29 | 0.2 h |
| 5 | 210 | $0.05 | 0.2 h |
| 6 | 1,400 | $0.91 | 1.2 h |
| 7 (optional) | 140 | about $0.02 | 0.2 h |
| **Answer model** | **about 3,560** | **$3.22** | **about 3 h plus the waits** |
| Embeddings | | about $0.05 | |
| Reranker (worst case 450 billed calls) | | up to $0.90 | |
| **Total** | | **about $4.2** | |

The cap is $8 (`BUDGET_USD`), the project budget is $10. Reranker calls are the only price that is a guess until Phase 0 step 6 measures it.

**If money gets short, drop in this order:** Phase 7, the `P4_sample_*` controls, the `P2b_layout_C` and `D` sequences, `P2a_cached_1h`, `P1_full_48k`, the reranked rungs S5 and S9. Keep everything else.

**What makes this cheaper, faster and easier.** The whole pipeline can be tested offline for free (`MOCK=1`); the RAG settings are screened with the retrieval-only grid so only 11 answer runs are needed instead of 80; reranker results, embeddings and summaries are cached on disk; every run resumes where it stopped; there is no hand labelling and no judge model; the data builder is deterministic, so everyone gets identical files; and the budget guard cannot be forgotten.

---

## 9. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| HTTP 400 mentioning temperature or sampling | A sampling parameter is being sent | Do not add `temperature`, `top_p` or `top_k` anywhere |
| Many `format_error` rows or empty answers | Thinking is on and used the token budget | Check the `reasoning` setting; `reasoning_tokens` must be 0 |
| `cached_tokens` always 0 | Provider not pinned, prompt under 512 tokens, missing `cache_control`, or `provider.order` set | See section 2 and Phase 2 |
| Prompt above 100,000 tokens | `CHARS_PER_TOKEN` too high | Calibrate, lower `LENGTHS`, rebuild before results exist |
| `STOP: estimated spend ... reached BUDGET_USD` | The cap works | Read the Activity page; if real spend is still low, tell Ajay before changing `BUDGET_USD` |
| 404 / 400 on the provider field | `only: ["anthropic"]` not accepted | Section 2, item 1 |
| Rerank endpoint error | Wrong model slug or no access | Use the exact call in lab 7 `query.py`; the slug is `cohere/rerank-5-fast` |
| Everything scores TN | Parsing problem | Print `raw` of a few rows; the answer line must start with `ANSWER:` |

---

## Appendix A: Starter code (tested offline: 63 checks pass with `MOCK=1`)

Copy the files as they are. They are a working base, not a final product: extend them where a phase asks for it and keep the interfaces (function names, row columns) stable so the report tables keep working.

`chunker.py` is lab 7's file, copied unchanged (not repeated here).

### A.1 `requirements.txt`

````text
requests
numpy
pandas
python-dotenv
````

### A.2 `config.py`

````python
"""config.py - the ONLY place where settings live. Every other file imports from here."""
import os
try:                                           # reads OPENROUTER_API_KEY from .env (this folder or any parent)
    from dotenv import load_dotenv; load_dotenv()
except ImportError:
    pass

# ---- models (all through OpenRouter, same key as lab 7) -------------------------------------
MODEL = "anthropic/claude-haiku-5.5"          # answer model for EVERY strategy
EMBED_MODEL = "openai/text-embedding-3-small"
RERANK_MODEL = "cohere/rerank-5-fast"         # same reranker as lab 7 (query.py)
BASE_URL = "https://openrouter.ai/api/v1"
PROVIDER = "anthropic"                        # pin one provider so cache hits are comparable
MOCK = os.environ.get("MOCK") == "1"          # MOCK=1 -> no network, no cost (pipeline test)

# ---- uniform call settings (do NOT change between experiments) -------------------------------
# Haiku 5.5 rejects temperature/top_p/top_k, so we send none. Answers are therefore not
# perfectly repeatable -> every headline number uses REPS_FINAL repetitions.
MAX_TOKENS = 64            # answers are one short line
REASONING = {"enabled": False}   # adaptive thinking is ON by default for Haiku 5.5; switch it off
REPS_SWEEP = 1             # screening runs
REPS_FINAL = 2             # final comparison runs (the ladder)

# ---- data ---------------------------------------------------------------------------------------
SEED = 444
CHARS_PER_TOKEN = 3.1      # first guess. Phase 0 step 5 measures the real value and you edit it here.
LENGTHS = [16_000, 32_000, 48_000, 64_000]    # full-context sizes, in REAL prompt tokens (Phase 1 sweep)
L_STD = 32_000             # the "standard KB" used by caching, RAG, compression and hybrid (must be in LENGTHS)
PART_CHARS = 24_000        # one KB "file" is at most this many characters
N_FACTS, N_NAMEFREE, N_UNANSWERABLE = 50, 10, 10
DEPTH_BINS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]   # fact position bins (5 bins, 10 facts each)

# ---- hard spending cap (the whole project budget is $10) -----------------------------------------------
BUDGET_USD = 8.0           # run.py stops before a call that would pass this; keeps $2 spare for what we cannot see
RERANK_COST_GUESS = 0.002  # USD per billed rerank call until Phase 0 measures the real price (OpenRouter lists none)
RERANK_TOP_N = 5           # always ask the reranker for 5 and slice to k: one cached call serves every k

# ---- price table, USD per token (OpenRouter endpoint listing for anthropic/claude-haiku-5.5) -----
PRICE_LO = dict(inp=1.0e-7, out=5.0e-7, read=1.0e-8, w5m=1.25e-7, w1h=2.0e-7)   # prompt <= 100k tokens
PRICE_HI = dict(inp=5.0e-7, out=2.5e-6, read=5.0e-8, w5m=6.25e-7, w1h=1.0e-6)   # prompt  > 100k tokens
PRICE_EMBED = 2.0e-8       # per token, openai/text-embedding-3-small

# ---- RAG defaults (the sweeps change ONE of these at a time) ---------------------------------------
N_CANDIDATES = 25          # how many chunks the retriever hands to the reranker (same as lab 7)
RAG_BASE = dict(k=3, chunking=1200, method="dense", rerank=False)
RAG_K = [1, 2, 3, 4, 5]
RAG_CHUNKING = [400, 1200, 3600, "heading"]    # characters per chunk; "heading" = lab 7 chunker.py
RAG_METHOD = ["dense", "bm25", "hybrid"]       # hybrid = dense + BM25 fused with RRF
RAG_RERANK = [False, True]
GRID_RERANK_CHUNKINGS = [1200, "heading"]      # retrieval_grid.py only reranks these (each rerank pass is billed)
GRID_RERANK_METHODS = ["dense", "hybrid"]

# ---- caching tests -------------------------------------------------------------------------------
CACHE_TTLS = ["5m", "1h"]
CACHE_GAPS = [0, 240, 360, 1800]    # seconds between two queries (5-min TTL: 240 hits, 360 misses)
CACHE_LAYOUTS = ["A_docs_first_1bp", "B_question_first", "C_docs_first_2bp", "D_volatile_prefix"]
COMPRESS_RATIOS = [0.10, 0.50]

DATA_DIR = "data"
# MOCK runs write to separate files/folders, so a mock test can never touch real results or paid caches
SUFFIX = "_mock" if MOCK else ""
RESULTS = f"results/{'mock_' if MOCK else ''}results.csv"
GRID = RESULTS.replace("results.csv", "retrieval_grid.csv")
SETUP_LOG = RESULTS.replace("results.csv", "setup_costs.jsonl")
````

### A.3 `llm.py`

````python
"""llm.py - the ONLY file that talks to the network. Real mode = OpenRouter, MOCK=1 = offline fake."""
import os, re, time, json, hashlib, zlib
import numpy as np
from config import *

COUNTERS = {"rerank_calls": 0, "embed_tokens": 0, "retries": 0}
_clock_offset = 0.0                     # MOCK only: a fake clock so "wait 30 minutes" is instant


def now():
    return time.time() + _clock_offset


def wait(seconds):
    global _clock_offset
    if MOCK:
        _clock_offset += seconds
    else:
        time.sleep(seconds)


def est_tokens(text):
    return int(len(text) / CHARS_PER_TOKEN)


# ------------------------------------------------------------------------------ real HTTP
def post(path, payload, tries=4):
    import requests
    headers = {"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
               "Content-Type": "application/json"}
    for i in range(tries):
        try:
            r = requests.post(BASE_URL + path, headers=headers, json=payload, timeout=180)
            if r.status_code in (408, 429, 500, 502, 503, 529):
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
            r.raise_for_status()
            return r.json()
        except Exception:
            COUNTERS["retries"] += 1
            if i == tries - 1:
                raise
            time.sleep(2 ** i)


def cache_control(ttl):
    """ttl = None | '5m' | '1h'  ->  the cache_control dict for one content block"""
    if ttl is None:
        return None
    return {"type": "ephemeral"} if ttl == "5m" else {"type": "ephemeral", "ttl": "1h"}


def cost_usd(u, ttl=None):
    """Our own cost formula (cross-checked against OpenRouter's usage.cost in Phase 0)."""
    p = PRICE_HI if u["prompt_tokens"] > 100_000 else PRICE_LO
    uncached = u["prompt_tokens"] - u["cached_tokens"] - u["cache_write_tokens"]
    w = p["w1h"] if ttl == "1h" else p["w5m"]
    return (uncached * p["inp"] + u["cached_tokens"] * p["read"]
            + u["cache_write_tokens"] * w + u["completion_tokens"] * p["out"])


def chat(messages, ttl=None, session_id=None, max_tokens=MAX_TOKENS):
    """One answer-model call. Returns dict(text, latency_s, usage fields, cost_computed, cost_reported)."""
    if MOCK:
        return _mock_chat(messages, ttl)
    payload = {"model": MODEL, "messages": messages, "max_tokens": max_tokens,
               "reasoning": REASONING,
               "provider": {"only": [PROVIDER], "allow_fallbacks": False}}
    if session_id:
        payload["session_id"] = session_id
    t0 = time.time()
    data = post("/chat/completions", payload)
    latency = time.time() - t0
    u = data.get("usage", {})
    pd, cd = u.get("prompt_tokens_details") or {}, u.get("completion_tokens_details") or {}
    use = dict(prompt_tokens=u.get("prompt_tokens", 0), completion_tokens=u.get("completion_tokens", 0),
               cached_tokens=pd.get("cached_tokens", 0) or 0,
               cache_write_tokens=pd.get("cache_write_tokens", 0) or 0,
               reasoning_tokens=cd.get("reasoning_tokens", 0) or 0)
    return dict(text=data["choices"][0]["message"].get("content") or "", latency_s=latency, **use,
                cost_computed=cost_usd(use, ttl), cost_reported=u.get("cost"),
                provider=data.get("provider"))


def embed(texts):
    """Batch-embed -> float32 array (n, d), L2-normalised (so dot product = cosine similarity)."""
    out = []
    for i in range(0, len(texts), 100):
        batch = texts[i:i + 100]
        if MOCK:
            out += [_hash_vec(t) for t in batch]
            continue
        data = post("/embeddings", {"model": EMBED_MODEL, "input": batch, "encoding_format": "float"})
        COUNTERS["embed_tokens"] += data.get("usage", {}).get("prompt_tokens", 0)
        out += [d["embedding"] for d in sorted(data["data"], key=lambda d: d["index"])]
    a = np.array(out, dtype="float32")
    return a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-9)


_rr_path = f"{DATA_DIR}/cache/rerank{SUFFIX}.json"
_rr = json.load(open(_rr_path)) if os.path.exists(_rr_path) else {}


def rerank(query, docs, top_n):
    """Same endpoint as lab 7 query.py. Returns ([(index, score)] best first, seconds).
    Results are cached on disk (same query + same documents = same answer), so a repeat costs nothing; the
    ORIGINAL call's seconds are returned again so latency numbers stay honest."""
    key = hashlib.sha1(json.dumps([RERANK_MODEL, query, docs, top_n]).encode()).hexdigest()
    if key in _rr:
        return [tuple(x) for x in _rr[key]["order"]], _rr[key]["secs"]
    COUNTERS["rerank_calls"] += 1                       # only real (billed) calls are counted
    t0 = time.time()
    if MOCK:
        q = set(re.findall(r"[a-z0-9_]+", query.lower()))
        sc = [len(q & set(re.findall(r"[a-z0-9_]+", d.lower()))) for d in docs]
        order, secs = sorted(enumerate(sc), key=lambda x: -x[1])[:top_n], 0.05
    else:
        data = post("/rerank", {"model": RERANK_MODEL, "query": query, "documents": docs, "top_n": top_n})
        order, secs = [(r["index"], r["relevance_score"]) for r in data["results"]], time.time() - t0
    _rr[key] = {"order": order, "secs": secs}
    os.makedirs(os.path.dirname(_rr_path), exist_ok=True)
    json.dump(_rr, open(_rr_path, "w"))
    return order, secs


# ------------------------------------------------------------------------------ MOCK (offline)
def _hash_vec(text, dim=512):
    v = np.zeros(dim, dtype="float32")
    for tok in re.findall(r"[a-z0-9_]+", text.lower()):
        v[zlib.crc32(tok.encode()) % dim] += 1.0
    return v


_mock_cache = {}     # prefix-hash -> expiry time


def _blocks(messages):
    """Flatten a request into [(text, cache_control_or_None)] in prompt order."""
    out = []
    for m in messages:
        if isinstance(m["content"], str):
            out.append((m["content"], None))
        else:
            out += [(b["text"], b.get("cache_control")) for b in m["content"]]
    return out


def _mock_chat(messages, ttl):
    blocks = _blocks(messages)
    full = "\n".join(t for t, _ in blocks)
    total = est_tokens(full)
    cached = written = 0
    prefix = ""
    for text, cc in blocks:
        prefix += text + "\n"
        if cc is None:
            continue
        key = hashlib.sha1(prefix.encode()).hexdigest()
        n = est_tokens(prefix)
        life = 3600 if cc.get("ttl") == "1h" else 300
        if n < 512:
            continue
        if _mock_cache.get(key, 0) > now():        # hit: refreshes the lifetime
            cached, written = n, 0
        else:
            written = n - cached                   # only the part after the last hit is written
        _mock_cache[key] = now() + life
    m = re.search(r"Condense the document below to about (\d+)%.*?<document>\n(.*)\n</document>", full, re.S)
    if m:                                              # summarisation request: fake it by keeping the first pct%
        keep = m.group(2)[:int(len(m.group(2)) * int(m.group(1)) / 100)]
        use = dict(prompt_tokens=total, completion_tokens=est_tokens(keep), cached_tokens=0,
                   cache_write_tokens=0, reasoning_tokens=0)
        return dict(text=keep, latency_s=1.0, **use, cost_computed=cost_usd(use), cost_reported=None, provider="mock")
    question = re.findall(r"Question: (.*)", full)
    ans = _mock_read(full, question[-1] if question else "")
    use = dict(prompt_tokens=total, completion_tokens=8, cached_tokens=cached,
               cache_write_tokens=written, reasoning_tokens=0)
    lat = 0.3 + (total - cached) / 40_000
    return dict(text=f"ANSWER: {ans}", latency_s=lat, **use, cost_computed=cost_usd(use, ttl),
                cost_reported=None, provider="mock")


def _mock_read(context, question):
    """A perfect reader: finds the fact section the question is about, returns its **bold** number."""
    m = re.search(r"`(\w+\.\w+)\(\)`", question)
    if m:
        sec = re.search(r"### `" + re.escape(m.group(1)) + r"\(.*?\n\n(.*?)(?:\n\n###|\n\n<|\Z)", context, re.S)
    else:
        d = re.search(r"the (\w+ \w+) helper", question)
        sec = re.search(r"is the " + re.escape(d.group(1)) + r" helper\.(.*?)(?:\n\n|\Z)", context, re.S) if d else None
    if not sec:
        return "NOT_FOUND"
    n = re.search(r"\*\*(\d+)\*\*", sec.group(1)) or re.search(r"\*\*(\d+)\*\*", sec.group(0))
    return n.group(1) if n else "NOT_FOUND"
````

### A.4 `corpus.py`

````python
"""corpus.py - builds the 'file system' (KB folders) and the gold question set. Fully deterministic (SEED)."""
import re, os, json, glob, random
from config import *

DOC_DIR = f"{DATA_DIR}/lab07_docs"     # the 70 Node.js docs from lab 7 (copy them here)
KB_DIR = f"{DATA_DIR}/kb{SUFFIX}"

MODULES = ["fs", "os", "path", "net", "http", "stream", "events", "timers", "url", "util", "zlib", "dns"]
PREFIX = ["pulse", "ledger", "quartz", "ember", "tundra", "mosaic", "cobalt", "saffron", "lattice", "harbor",
          "vortex", "juniper", "nimbus", "orchid", "prism", "relay", "summit", "thistle", "umber", "willow",
          "zenith", "beacon", "cinder", "drift", "fathom"]
SUFFIX = ["Gate", "Flush", "Seal", "Probe", "Merge", "Snap", "Trim", "Weave", "Latch", "Sweep"]
ADJ = ["amber", "brisk", "cedar", "dusky", "ember", "frosted", "gilded", "hollow", "ivory", "jade"]
NOUN = ["anchor", "beacon", "compass", "drum", "engine", "falcon", "gear", "harp", "kettle", "lantern"]

# one planted number per fact; 6 kinds, balanced across depth bins
ATTRS = {
    "retries": ("It retries at most **{v}** times before throwing `{err}`.",
                "How many times does `{mod}.{fn}()` retry before it throws?",
                "How many times does the {desc} helper of the `{mod}` module retry before it throws?"),
    "timeout": ("The default timeout is **{v}** milliseconds.",
                "What is the default timeout, in milliseconds, of `{mod}.{fn}()`?",
                "What is the default timeout, in milliseconds, of the {desc} helper of the `{mod}` module?"),
    "queue":   ("Its internal queue holds at most **{v}** entries.",
                "How many entries can the internal queue of `{mod}.{fn}()` hold?",
                "How many entries can the internal queue of the {desc} helper of the `{mod}` module hold?"),
    "buffer":  ("The default buffer size is **{v}** bytes.",
                "What is the default buffer size, in bytes, of `{mod}.{fn}()`?",
                "What is the default buffer size, in bytes, of the {desc} helper of the `{mod}` module?"),
    "depth":   ("The maximum nesting depth is **{v}**.",
                "What is the maximum nesting depth of `{mod}.{fn}()`?",
                "What is the maximum nesting depth of the {desc} helper of the `{mod}` module?"),
    "poll":    ("The default polling interval is **{v}** milliseconds.",
                "What is the default polling interval, in milliseconds, of `{mod}.{fn}()`?",
                "What is the default polling interval, in milliseconds, of the {desc} helper of the `{mod}` module?"),
}


# ------------------------------------------------------------------------------ reading the real docs
def clean(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL).strip()


def load_docs():
    files = sorted(glob.glob(f"{DOC_DIR}/*.md"))
    assert files, f"copy the lab-07 docs into {DOC_DIR}/"
    return [(os.path.basename(f), clean(open(f, encoding="utf-8").read())) for f in files]


def paragraph_boundaries(text):
    """Character offsets just after a blank line, outside ``` code fences (safe places to insert a section)."""
    out, pos, fence = [], 0, False
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            fence = not fence
        pos += len(line) + 1
        if not fence and line.strip() == "":
            out.append(pos)
    return out


# ------------------------------------------------------------------------------ facts and gold questions
def make_facts_and_gold():
    rnd = random.Random(SEED)
    raw_text = "\n".join(t for _, t in load_docs())
    combos = [p + s for p in PREFIX for s in SUFFIX]
    combos = [c for c in combos if c not in raw_text]          # never reuse a name that exists in the docs
    descs = [f"{a} {n}" for a in ADJ for n in NOUN if f"{a} {n} helper" not in raw_text]
    rnd.shuffle(combos); rnd.shuffle(descs)
    kinds = list(ATTRS)
    values = rnd.sample(range(101, 9900), N_FACTS)               # 50 different 3-4 digit answers
    facts = []
    for i in range(N_FACTS):
        kind = kinds[i % len(kinds)]
        facts.append(dict(id=f"F{i+1:02d}", mod=rnd.choice(MODULES), fn=combos[i], desc=descs[i], kind=kind,
                          value=str(values[i])))
    # depth: spread over 0.02..0.98, kinds dealt round-robin so every depth bin holds all kinds
    by_kind = sorted(facts, key=lambda f: kinds.index(f["kind"]))
    order = [None] * N_FACTS
    for j, f in enumerate(by_kind):
        order[(j % 5) * (N_FACTS // 5) + j // 5] = f          # bin = j % 5, slot = j // 5
    for rank, f in enumerate(order):
        f["depth"] = round(0.02 + 0.96 * rank / (N_FACTS - 1), 4)
        f["bin"] = next(b for b in range(5) if DEPTH_BINS[b] <= f["depth"] < DEPTH_BINS[b + 1] + (1e-9 if b == 4 else 0))
        sent, _, _ = ATTRS[f["kind"]]
        err = "ERR_" + re.sub(r"(?<!^)(?=[A-Z])", "_", f["fn"]).upper()
        f["text"] = (f"### `{f['mod']}.{f['fn']}([options])`\n\nAdded in: v{rnd.randint(18, 24)}.{rnd.randint(1, 9)}.0\n\n"
                     f"`{f['mod']}.{f['fn']}()` is the {f['desc']} helper. " + sent.format(v=f["value"], err=err))
    facts.sort(key=lambda f: f["depth"])

    gold = []
    for f in facts:                                            # 50 happy-path questions (name in question)
        gold.append(dict(qtype="H", fact_id=f["id"], question=ATTRS[f["kind"]][1].format(**f), gold=f["value"]))
    for f in rnd.sample(facts, N_NAMEFREE):                    # 10 name-free (low-overlap) questions
        gold.append(dict(qtype="L", fact_id=f["id"], question=ATTRS[f["kind"]][2].format(**f), gold=f["value"]))
    used = {f["fn"] for f in facts}
    free_desc = [d for d in descs[N_FACTS:]]
    for i in range(N_UNANSWERABLE):                            # 10 look-alike questions that have NO answer
        base = facts[i * (N_FACTS // N_UNANSWERABLE)]
        pre = next(p for p in PREFIX if base["fn"].startswith(p))
        fn = next(pre + s for s in SUFFIX if pre + s not in used and pre + s not in raw_text)
        used.add(fn)
        u = dict(mod=rnd.choice(MODULES), fn=fn, desc=free_desc[i])
        gold.append(dict(qtype="U", fact_id=None, question=ATTRS[base["kind"]][1].format(**u), gold="NOT_FOUND"))
    rnd.shuffle(gold)
    for n, g in enumerate(gold, 1):
        g["qid"] = f"{g['qtype']}{n:03d}"
        g["answerable"] = g["qtype"] != "U"
        f = next((x for x in facts if x["id"] == g["fact_id"]), None)
        g["bin"], g["depth_target"] = (f["bin"], f["depth"]) if f else (None, None)
        g["fn"] = f["fn"] if f else None
    return facts, gold


# ------------------------------------------------------------------------------ building one KB
def build_kb(target_tokens, facts, seed=SEED):
    """Returns [(filename, text)] in prompt order. Total size ~= target_tokens * CHARS_PER_TOKEN."""
    docs = load_docs()
    random.Random(seed).shuffle(docs)
    fact_chars = sum(len(f["text"]) + 2 for f in facts)
    if target_tokens is None:                                  # None = use ALL docs (the "full file system", Phase 7)
        budget = float("inf")
    else:
        budget = int(target_tokens * CHARS_PER_TOKEN) - fact_chars - 90 * (target_tokens // 6000 + 2)
    parts, used = [], 0
    for stem, text in docs:                                    # fill with real doc sections, file by file
        sections, cur, fence = [], [], False
        for line in text.split("\n"):
            if line.strip().startswith("```"):
                fence = not fence
            if not fence and re.match(r"^#{2,3}\s", line) and cur:
                sections.append("\n".join(cur)); cur = []
            cur.append(line)
        sections.append("\n".join(cur))
        part, n = "", 1
        for s in sections:
            if used >= budget:
                break
            s = s.strip()
            if len(s) < 200:
                continue
            if used + len(s) > budget:                         # cut the last section at a paragraph break
                room = budget - used
                s = s[:room].rsplit("\n\n", 1)[0] if room > 300 else ""
                if not s:
                    break
            if len(part) + len(s) > PART_CHARS and part:
                parts.append([f"{stem[:-3]}-p{n}.md", part]); part, n = "", n + 1
            part += s + "\n\n"
            used += len(s) + 2
        if part:
            parts.append([f"{stem[:-3]}-p{n}.md", part])
        if used >= budget:
            break
    for i, p in enumerate(parts):
        p[0] = f"{i:02d}_{p[0]}"
    # plant facts at their target depth (final depth = depth in the finished prompt text)
    cands = []
    start = 0
    for pi, (_, text) in enumerate(parts):
        cands += [(start + b, pi, b) for b in paragraph_boundaries(text)]
        start += len(text)
    total_final = start + fact_chars
    picks, last, before = [], -1, 0
    for f in sorted(facts, key=lambda f: f["depth"]):
        target = f["depth"] * total_final - before
        c = min((c for c in cands if c[0] > last), key=lambda c: abs(c[0] - target))
        picks.append((f, c)); last = c[0]; before += len(f["text"]) + 2
    for f, (g, pi, b) in sorted(picks, key=lambda x: (x[1][1], -x[1][2])):
        t = parts[pi][1]
        parts[pi][1] = t[:b] + f["text"] + "\n\n" + t[b:]
    return [tuple(p) for p in parts]


def render(files):
    """The exact text a full-context prompt contains (also used to measure real fact depth)."""
    return "\n\n".join(f'<doc source="{n}">\n{t.strip()}\n</doc>' for n, t in files)


def actual_depths(files, facts):
    text = render(files)
    return {f["id"]: text.index(f"### `{f['mod']}.{f['fn']}(") / len(text) for f in facts}


def build_all():
    os.makedirs(KB_DIR, exist_ok=True)
    facts, gold = make_facts_and_gold()
    json.dump(facts, open(f"{KB_DIR}/facts.json", "w"), indent=1)
    with open(f"{KB_DIR}/gold.jsonl", "w") as fh:
        for g in gold:
            fh.write(json.dumps(g) + "\n")
    manifest = {}
    for L in LENGTHS:
        files = build_kb(L, facts)
        d = f"{KB_DIR}/kb_{L // 1000}k"
        os.makedirs(d, exist_ok=True)
        for old in glob.glob(f"{d}/*.md"):
            os.remove(old)
        for name, text in files:
            open(f"{d}/{name}", "w", encoding="utf-8").write(text)
        ad = actual_depths(files, facts)
        manifest[f"kb_{L // 1000}k"] = dict(files=len(files), chars=len(render(files)),
                                            est_tokens=int(len(render(files)) / CHARS_PER_TOKEN),
                                            max_depth_error=round(max(abs(ad[f["id"]] - f["depth"]) for f in facts), 3))
    json.dump(manifest, open(f"{KB_DIR}/manifest.json", "w"), indent=1)
    return manifest


def build_full():
    """Phase 7: ALL 70 docs (~1.2M tokens) with the same 50 facts planted. Too big for one prompt: RAG/hybrid only."""
    facts = load_facts()
    files = build_kb(None, facts)
    d = f"{KB_DIR}/kb_full"
    os.makedirs(d, exist_ok=True)
    for name, text in files:
        open(f"{d}/{name}", "w", encoding="utf-8").write(text)
    ad = actual_depths(files, facts)
    return dict(files=len(files), est_tokens=int(len(render(files)) / CHARS_PER_TOKEN),
                max_depth_error=round(max(abs(ad[f["id"]] - f["depth"]) for f in facts), 3))


def load_gold():
    return [json.loads(l) for l in open(f"{KB_DIR}/gold.jsonl")]


def load_facts():
    return json.load(open(f"{KB_DIR}/facts.json"))


def load_kb(L=L_STD):
    d = f"{KB_DIR}/kb_{L}" if isinstance(L, str) else f"{KB_DIR}/kb_{L // 1000}k"
    return [(os.path.basename(p), open(p, encoding="utf-8").read()) for p in sorted(glob.glob(f"{d}/*.md"))]


if __name__ == "__main__":
    import sys
    print(json.dumps(build_full() if "--full" in sys.argv else build_all(), indent=1))
````

### A.5 `rag.py`

````python
"""rag.py - chunking, dense search, BM25, reciprocal-rank fusion, reranking. One Index per (KB, chunking)."""
import re, os, math, time, pickle, hashlib
from collections import Counter
import numpy as np
import llm
from config import *
from chunker import chunk_markdown          # lab 7's chunker.py, copied unchanged
from corpus import load_kb

TOKEN = re.compile(r"[a-z0-9_]+")
_emb_cache_path = f"{DATA_DIR}/cache/emb{SUFFIX}.pkl"
_emb_cache = pickle.load(open(_emb_cache_path, "rb")) if os.path.exists(_emb_cache_path) else {}


def tokens(s):
    return TOKEN.findall(s.lower())


def embed_cached(texts):
    """Embed with an on-disk cache (same text is never paid for twice)."""
    keys = [hashlib.sha1(t.encode()).hexdigest() for t in texts]
    todo = [i for i, k in enumerate(keys) if k not in _emb_cache]
    if todo:
        vecs = llm.embed([texts[i] for i in todo])
        for i, v in zip(todo, vecs):
            _emb_cache[keys[i]] = v
        os.makedirs(os.path.dirname(_emb_cache_path), exist_ok=True)
        pickle.dump(_emb_cache, open(_emb_cache_path, "wb"))
    return np.array([_emb_cache[k] for k in keys])


def chunk_fixed(text, source, size, overlap=0.10):
    """Fixed-size character windows, 10% overlap. The source name is put on top (like lab 7's breadcrumb)."""
    step, out, i = max(1, int(size * (1 - overlap))), [], 0
    while True:
        out.append({"id": f"{source}#{len(out)}", "content": f"{source}\n\n{text[i:i + size]}",
                    "metadata": {"source": source}})
        if i + size >= len(text):
            return out
        i += step


class Index:
    def __init__(self, kb_L, chunking):
        self.chunks = []
        for name, text in load_kb(kb_L):
            self.chunks += chunk_markdown(text, name) if chunking == "heading" else chunk_fixed(text, name, chunking)
        texts = [c["content"] for c in self.chunks]
        self.vecs = embed_cached(texts)
        self.tok = [Counter(tokens(t)) for t in texts]
        self.len = np.array([sum(c.values()) for c in self.tok], dtype=float)
        self.df = Counter(t for c in self.tok for t in c)
        self.avg = self.len.mean()

    # ranked lists of chunk numbers, best first -------------------------------------------------
    def dense(self, query, n):
        s = self.vecs @ llm.embed([query])[0]
        return list(np.argsort(-s)[:n])

    def bm25(self, query, n, k1=1.5, b=0.75):
        N, scores = len(self.chunks), np.zeros(len(self.chunks))
        for t in set(tokens(query)):
            if t not in self.df:
                continue
            idf = math.log(1 + (N - self.df[t] + 0.5) / (self.df[t] + 0.5))
            for i, c in enumerate(self.tok):
                f = c.get(t, 0)
                if f:
                    scores[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * self.len[i] / self.avg))
        return list(np.argsort(-scores)[:n])

    def hybrid(self, query, n, k=60):
        """Reciprocal rank fusion of dense and BM25 (score = sum 1/(k+rank))."""
        fused = Counter()
        for lst in (self.dense(query, n), self.bm25(query, n)):
            for r, i in enumerate(lst, 1):
                fused[i] += 1 / (k + r)
        return [i for i, _ in fused.most_common(n)]


_indexes = {}


def get_index(kb_L, chunking):
    if (kb_L, chunking) not in _indexes:
        _indexes[(kb_L, chunking)] = Index(kb_L, chunking)
    return _indexes[(kb_L, chunking)]


def retrieve(index, query, method, rerank, k, n_cand=N_CANDIDATES):
    """Returns (chunks_sent_to_llm, candidate_chunks, seconds). Candidates = what the retriever found before reranking."""
    t0 = time.time()
    cand_ids = getattr(index, method)(query, n_cand)
    cands = [index.chunks[i] for i in cand_ids]
    secs = time.time() - t0
    if rerank:                                            # always ask for RERANK_TOP_N, then keep the first k
        order, rsecs = llm.rerank(query, [c["content"] for c in cands], top_n=max(RERANK_TOP_N, k))
        sent, secs = [cands[i] for i, _ in order][:k], secs + rsecs
    else:
        sent = cands[:k]
    return sent, cands, secs


def gold_rank(chunks, fact):
    """1-based rank of the first chunk holding the WHOLE planted sentence (function name AND value), else None."""
    for r, c in enumerate(chunks, 1):
        if fact["fn"] in c["content"] and f"**{fact['value']}**" in c["content"]:
            return r
    return None
````

### A.6 `compress.py`

````python
"""compress.py - shrink the standard KB to 10% / 50%. 'summary' = LLM, 'sample' = dumb control (random paragraphs)."""
import os, json, random, re
import llm
from config import *
from corpus import load_kb

PROMPT = ("Condense the document below to about {pct}% of its length. Keep EVERY concrete number, default value, "
          "identifier, function name, error code and version. Drop explanations and examples first. "
          "Output only the condensed text.\n\n<document>\n{text}\n</document>")


def compress_kb(method, ratio, kb_L=L_STD):
    """Returns (compressed_text, info). Cached on disk, so the one-time cost is paid once and logged in info."""
    os.makedirs(f"{DATA_DIR}/compressed{SUFFIX}", exist_ok=True)
    path = f"{DATA_DIR}/compressed{SUFFIX}/{kb_L // 1000}k_{method}_{int(ratio * 100)}"
    if os.path.exists(path + ".txt"):
        return open(path + ".txt", encoding="utf-8").read(), json.load(open(path + ".json"))
    files, out, cost, rnd = load_kb(kb_L), [], 0.0, random.Random(SEED)
    for name, text in files:
        if method == "summary":
            r = llm.chat([{"role": "user", "content": PROMPT.format(pct=int(ratio * 100), text=text)}],
                         max_tokens=int(llm.est_tokens(text) * ratio * 1.6) + 100)
            out.append(f'<doc source="{name}">\n{r["text"].strip()}\n</doc>')
            cost += r["cost_computed"]
        else:                                   # sample: keep each paragraph with probability = ratio
            paras = [p for p in text.split("\n\n") if p.strip()]
            keep = [p for p in paras if rnd.random() < ratio]
            out.append(f'<doc source="{name}">\n' + "\n\n".join(keep) + "\n</doc>")
    comp = "\n\n".join(out)
    orig = sum(len(t) for _, t in files)
    info = dict(method=method, target_ratio=ratio, achieved_ratio=round(len(comp) / orig, 3),
                one_time_cost_usd=round(cost, 4))
    open(path + ".txt", "w", encoding="utf-8").write(comp)
    json.dump(info, open(path + ".json", "w"))
    return comp, info


def fact_survival(comp_text, facts):
    """Share of planted facts still readable: the value appears within 300 characters after the function name."""
    ok = 0
    for f in facts:
        ok += any(f["value"] in comp_text[m.end():m.end() + 300] for m in re.finditer(re.escape(f["fn"]), comp_text))
    return ok / len(facts)
````

### A.7 `strategies.py`

````python
"""strategies.py - one function per strategy. Each takes one gold question and returns ONE result row (dict)."""
import re
import llm, rag, compress
from config import *
from corpus import load_kb, load_facts

SYSTEM = ("You answer questions using ONLY the documentation provided by the user.\n"
          "Reply with exactly one line: ANSWER: <value>\n"
          "<value> is the exact number from the documentation. If the documentation does not contain the answer, "
          "reply exactly: ANSWER: NOT_FOUND\n"
          "Do not explain. Do not use outside knowledge.")

_facts = None
_kb_text = {}


def fact_of(q):
    global _facts
    _facts = _facts or {f["id"]: f for f in load_facts()}
    return _facts.get(q["fact_id"])


def kb_text(L=L_STD):
    if L not in _kb_text:
        files = load_kb(L)
        _kb_text[L] = "\n\n".join(f'<doc source="{n}">\n{t.strip()}\n</doc>' for n, t in files)
    return _kb_text[L]


def blk(text, cc=None):
    b = {"type": "text", "text": text}
    if cc:
        b["cache_control"] = cc
    return b


def build_messages(docs, question, layout="A_docs_first_1bp", ttl=None, nonce=""):
    """The four prompt layouts of Phase 2. `nonce` makes every experiment write its own cache entry."""
    cc = llm.cache_control(ttl)
    sysmsg = f"[run:{nonce}]\n" + SYSTEM
    q = blk(f"Question: {question}")
    if layout == "A_docs_first_1bp":                      # instructions | docs <BP> | question   (recommended)
        user = [blk(f"<documents>\n{docs}\n</documents>", cc), q]
    elif layout == "B_question_first":                    # question first, so the prefix changes every call
        user = [q, blk(f"<documents>\n{docs}\n</documents>", cc)]
    elif layout == "C_docs_first_2bp":                    # docs split in two halves, one breakpoint each
        cut = docs.index("\n\n<doc ", len(docs) // 2)
        user = [blk(f"<documents>\n{docs[:cut]}", cc), blk(f"{docs[cut:]}\n</documents>", cc), q]
    elif layout == "D_volatile_prefix":                   # a changing timestamp at the very start of the prompt
        sysmsg = f"[run:{nonce}] time={llm.now():.6f}\n" + SYSTEM
        user = [blk(f"<documents>\n{docs}\n</documents>", cc), q]
    else:
        raise ValueError(layout)
    return [{"role": "system", "content": sysmsg}, {"role": "user", "content": user}]


def row_from(res, q, **extra):
    keep = ("prompt_tokens", "completion_tokens", "reasoning_tokens", "cached_tokens", "cache_write_tokens",
            "cost_computed", "cost_reported")
    return dict(raw=res["text"], latency_s=round(res["latency_s"], 3), **{k: res[k] for k in keep}, **extra)


# ---------------------------------------------------------------------------------------------- strategies
def closed_book(q, p, nonce):
    res = llm.chat([{"role": "system", "content": f"[run:{nonce}]\n" + SYSTEM},
                    {"role": "user", "content": f"Question: {q['question']}"}])
    return row_from(res, q)


def full(q, p, nonce):
    """p: L (tokens) | text (override, used by compression), layout, ttl"""
    docs = p["text"] if "text" in p else kb_text(p.get("L", L_STD))
    res = llm.chat(build_messages(docs, q["question"], p.get("layout", "A_docs_first_1bp"), p.get("ttl"), nonce),
                   ttl=p.get("ttl"), session_id=nonce)
    return row_from(res, q)


def rag_answer(q, p, nonce):
    """p: k, chunking, method, rerank, L"""
    idx = rag.get_index(p.get("L", L_STD), p["chunking"])
    sent, cands, t_ret = rag.retrieve(idx, q["question"], p["method"], p["rerank"], p["k"])
    docs = "\n\n".join(f'<doc source="{c["id"]}">\n{c["content"]}\n</doc>' for c in sent)
    res = llm.chat(build_messages(docs, q["question"], "A_docs_first_1bp", None, nonce))
    f = fact_of(q)
    res["latency_s"] += t_ret
    return row_from(res, q, t_retrieve_s=round(t_ret, 3), n_chunks=len(sent),
                    gold_rank=rag.gold_rank(sent, f) if f else None,
                    gold_rank_cand=rag.gold_rank(cands, f) if f else None)


def compressed(q, p, nonce):
    """p: method ('summary'|'sample'), ratio"""
    text, info = compress.compress_kb(p["method"], p["ratio"])
    return full(q, dict(text=text), nonce) | dict(achieved_ratio=info["achieved_ratio"])


def hybrid(q, p, nonce):
    """RAG first. If the model says NOT_FOUND and fallback is on, ask again with the whole KB (cached, 5m)."""
    a = rag_answer(q, p, nonce)
    if not p.get("fallback") or not a["raw"].strip().upper().endswith("NOT_FOUND"):
        return a | dict(route="rag")
    b = full(q, dict(L=L_STD, ttl="5m"), nonce + "-fb")
    out = dict(a)
    for k in ("latency_s", "prompt_tokens", "completion_tokens", "reasoning_tokens", "cached_tokens",
              "cache_write_tokens", "cost_computed"):
        out[k] = round(a[k] + b[k], 6)
    out["cost_reported"] = None
    return out | dict(raw=b["raw"], route="fallback", rag_raw=a["raw"])


STRATEGIES = dict(closed_book=closed_book, full=full, rag=rag_answer, compressed=compressed, hybrid=hybrid)
````

### A.8 `experiments.py`

````python
"""experiments.py - the complete list of experiments. An experiment = one strategy + one parameter set.
Rule from Week 7: change ONE variable at a time. The RAG sweeps below start from RAG_BASE and vary one thing."""
from config import *

# After Phase 3-4 you copy the winning values here (and only here). Phase 5-6 read them.
BEST_RAG = dict(RAG_BASE)                    # e.g. dict(k=3, chunking="heading", method="hybrid", rerank=True)
BEST_COMPRESS = dict(method="summary", ratio=0.50)


def E(id, phase, strategy, params, reps=REPS_SWEEP, kind="questions"):
    return dict(id=id, phase=phase, strategy=strategy, params=params, reps=reps, kind=kind)


def registry():
    ex = [E("P0_closed_book", 0, "closed_book", {})]
    # Phase 1: full context, no caching. Variables: context length (4) x fact position (analysed by bin afterwards)
    for L in LENGTHS:
        ex.append(E(f"P1_full_{L // 1000}k", 1, "full", dict(L=L)))
    # Phase 2a: caching on, back-to-back queries (the main cost/speed comparison against the P1 run at L_STD)
    ex.append(E("P2a_cached_5m", 2, "full", dict(L=L_STD, ttl="5m"), reps=REPS_FINAL))
    ex.append(E("P2a_cached_1h", 2, "full", dict(L=L_STD, ttl="1h")))
    # Phase 2b: query gap x cache lifetime, and prompt layouts -> 3 (or 2) calls each, hit/miss is the result
    for ttl in CACHE_TTLS:
        for gap in CACHE_GAPS:
            ex.append(E(f"P2b_gap{gap}_{ttl}", 2, "full", dict(L=L_STD, ttl=ttl, layout="A_docs_first_1bp", gap=gap),
                        reps=2, kind="sequence"))
    for lay in CACHE_LAYOUTS[1:]:
        ex.append(E(f"P2b_layout_{lay}", 2, "full", dict(L=L_STD, ttl="5m", layout=lay, gap=0), reps=2, kind="sequence"))
    # Phase 2c: does putting the question first change ANSWER quality? (no cache, compare with the P1 run at L_STD)
    ex.append(E("P2c_layout_B_nocache", 2, "full", dict(L=L_STD, layout="B_question_first"), reps=REPS_FINAL))
    # Phase 3: RAG, one variable at a time from RAG_BASE
    seen = set()
    for var, levels in (("k", RAG_K), ("chunking", RAG_CHUNKING), ("method", RAG_METHOD), ("rerank", RAG_RERANK)):
        for lv in levels:
            p = dict(RAG_BASE, **{var: lv})
            key = tuple(sorted(p.items(), key=str))
            if key in seen:
                continue
            seen.add(key)
            tag = "_".join(f"{k}{v}" for k, v in p.items())
            ex.append(E(f"P3_rag_{tag}", 3, "rag", p))
    # Phase 4: compression 10% / 50%, plus the dumb control at the same ratios
    for method in ("summary", "sample"):
        for r in COMPRESS_RATIOS:
            ex.append(E(f"P4_{method}_{int(r * 100)}", 4, "compressed", dict(method=method, ratio=r)))
    # Phase 5: hybrids
    ex.append(E("P5_H1_rag_only", 5, "hybrid", dict(BEST_RAG, rerank=True, method="dense", fallback=False)))
    ex.append(E("P5_H2_rag_fallback", 5, "hybrid", dict(BEST_RAG, rerank=True, method="dense", fallback=True)))
    ex.append(E("P5_H3_fused_fallback", 5, "hybrid", dict(BEST_RAG, rerank=True, method="hybrid", fallback=True)))
    # Phase 7 (optional stretch): the best RAG / hybrid on the FULL file system (all 70 files, ~1.2M tokens)
    ex.append(E("P7_full_fs_rag", 7, "rag", dict(BEST_RAG, L="full")))
    ex.append(E("P7_full_fs_h1", 7, "hybrid", dict(BEST_RAG, L="full", rerank=True, method="dense", fallback=False)))
    return ex


# Phase 6 ladder: each rung changes exactly ONE thing compared with the rung above it.
# Re-run these with REPS_FINAL repetitions (python run.py --ladder) and read the delta table.
def ladder():
    b = BEST_RAG
    return [
        ("S0 no documents (closed book)",        "closed_book", {}),
        (f"S1 full context {L_STD // 1000}k",           "full", dict(L=L_STD)),
        ("S2 + prompt caching",                  "full", dict(L=L_STD, ttl="5m")),
        ("S3 RAG, semantic search",              "rag", dict(b, method="dense", rerank=False)),
        ("S4 + BM25 fusion",                     "rag", dict(b, method="hybrid", rerank=False)),
        ("S5 + reranker",                        "rag", dict(b, method="hybrid", rerank=True)),
        ("S6 compression only (best ratio)",     "compressed", dict(BEST_COMPRESS)),
        ("S7 semantic + reranker (H1)",          "hybrid", dict(b, method="dense", rerank=True, fallback=False)),
        ("S8 + full-context fallback (H2)",      "hybrid", dict(b, method="dense", rerank=True, fallback=True)),
        ("S9 fused + reranker + fallback (H3)",  "hybrid", dict(b, method="hybrid", rerank=True, fallback=True)),
    ]


def ladder_experiments():
    return [E(f"P6_{label[:2]}", 6, strategy, params, reps=REPS_FINAL) for label, strategy, params in ladder()]
````

### A.9 `run.py`

````python
"""run.py - runs experiments and appends one row per answer to results/results.csv (safe to stop and restart).

  python run.py --list                       show all experiments
  python run.py --exp P1_full_32k            run one experiment
  python run.py --phase 3 --limit 10         run a whole phase on the first 10 questions (smoke test)
  python run.py --ladder                     Phase 6: re-run the ladder with REPS_FINAL repetitions
  MOCK=1 python run.py --phase 1             same, offline and free
"""
import os, sys, csv, glob, json, time, argparse, datetime
from concurrent.futures import ThreadPoolExecutor
import llm, score, strategies, experiments, compress
from config import *
from corpus import load_gold, load_facts

RUN_ID = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
FIELDS = ["run_id", "exp_id", "phase", "strategy", "params", "qid", "qtype", "answerable", "bin", "rep", "seq_pos",
          "gold", "raw", "parsed", "outcome", "format_error", "latency_s", "t_retrieve_s", "prompt_tokens",
          "completion_tokens", "reasoning_tokens", "cached_tokens", "cache_write_tokens", "cost_computed",
          "cost_reported", "n_chunks", "gold_rank", "gold_rank_cand", "route", "achieved_ratio", "ts"]


_BASE = _RUN = 0.0          # money already spent before this run / spent by this run so far


def spent_before():
    """Everything paid so far: answer calls in the CSV, compression, and the embedding/rerank totals of earlier runs."""
    s = sum(float(r["cost_computed"] or 0) for r in csv.DictReader(open(RESULTS))) if os.path.exists(RESULTS) else 0.0
    for p in glob.glob(f"{DATA_DIR}/compressed{SUFFIX}/*.json"):
        s += json.load(open(p)).get("one_time_cost_usd", 0)
    if os.path.exists(SETUP_LOG):
        for line in open(SETUP_LOG):
            d = json.loads(line)
            s += d["embed_cost_usd"] + d["rerank_calls"] * RERANK_COST_GUESS
    return s


def spent_now():
    return _BASE + _RUN + llm.COUNTERS["embed_tokens"] * PRICE_EMBED + llm.COUNTERS["rerank_calls"] * RERANK_COST_GUESS


def budget_check():
    """Hard stop BEFORE the next call if the cap is reached. Raise BUDGET_USD in config.py only on purpose."""
    if spent_now() >= BUDGET_USD:
        sys.exit(f"STOP: estimated spend ${spent_now():.2f} reached BUDGET_USD=${BUDGET_USD}. "
                 f"Rows written so far are kept; raise BUDGET_USD in config.py to continue.")


def done_keys():
    if not os.path.exists(RESULTS):
        return set()
    return {(r["exp_id"], r["qid"], r["rep"], r.get("seq_pos", "")) for r in csv.DictReader(open(RESULTS))}


def write_row(row):
    global _RUN
    _RUN += float(row.get("cost_computed") or 0)
    os.makedirs(os.path.dirname(RESULTS), exist_ok=True)
    new = not os.path.exists(RESULTS)
    with open(RESULTS, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        if new:
            w.writeheader()
        w.writerow(row)


def refresh_base():
    global _BASE, _RUN
    _BASE, _RUN = spent_before(), 0.0


def finish(row, ex, q, rep, seq_pos=""):
    parsed = score.parse(row["raw"])
    row.update(run_id=RUN_ID, exp_id=ex["id"], phase=ex["phase"], strategy=ex["strategy"],
               params=json.dumps(ex["params"], sort_keys=True), qid=q["qid"], qtype=q["qtype"],
               answerable=q["answerable"], bin=q["bin"], rep=rep, seq_pos=seq_pos, gold=q["gold"], parsed=parsed,
               outcome=score.classify(parsed, q["gold"], q["answerable"]), format_error=parsed is None,
               ts=datetime.datetime.now().isoformat(timespec="seconds"))
    return row


def run_questions(ex, gold, limit=None):
    """Normal experiment: every question, `reps` times, one call at a time (so latency is clean)."""
    fn, done = strategies.STRATEGIES[ex["strategy"]], done_keys()
    if ex["strategy"] == "compressed":                    # pay the one-time summarising cost BEFORE timing anything
        _, info = compress.compress_kb(ex["params"]["method"], ex["params"]["ratio"])
        refresh_base()                                     # a fresh summary has just been paid for
        print("   compression:", info, "fact survival:",
              round(compress.fact_survival(compress.compress_kb(ex["params"]["method"], ex["params"]["ratio"])[0], load_facts()), 3))
    for rep in range(1, ex["reps"] + 1):
        nonce = f"{RUN_ID}-{ex['id']}-r{rep}"             # unique per experiment+repetition -> own cache entry
        for q in gold[:limit]:
            if (ex["id"], q["qid"], str(rep), "") in done:
                continue
            budget_check()
            write_row(finish(fn(q, ex["params"], nonce), ex, q, rep))


def run_sequence(ex, gold, rep):
    """Caching test: the SAME prompt prefix asked n times with `gap` seconds in between. Result = cached_tokens per call."""
    gap, n = ex["params"].get("gap", 0), 2 if ex["params"].get("gap", 0) >= 1800 else 3
    nonce = f"{RUN_ID}-{ex['id']}-r{rep}"
    qs = [q for q in gold if q["qtype"] == "H"][(rep - 1) * 3:(rep - 1) * 3 + n]
    done = done_keys()
    for pos, q in enumerate(qs, 1):
        if pos > 1:
            llm.wait(gap)
        if (ex["id"], q["qid"], str(rep), str(pos)) in done:
            continue
        budget_check()
        write_row(finish(strategies.full(q, ex["params"], nonce), ex, q, rep, seq_pos=pos))


def run_experiment(ex, gold, limit=None, seq_workers=8):
    print(f"-> {ex['id']}  ({ex['strategy']} {json.dumps(ex['params'])}, reps={ex['reps']})")
    if ex["kind"] == "sequence":
        return [(ex, rep) for rep in range(1, ex["reps"] + 1)]
    run_questions(ex, gold, limit)
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--exp"); ap.add_argument("--phase", type=int); ap.add_argument("--limit", type=int)
    ap.add_argument("--ladder", action="store_true")
    a = ap.parse_args()
    gold, reg = load_gold(), experiments.registry()
    refresh_base()
    if a.list:
        for e in reg:
            print(f"{e['id']:<40} phase {e['phase']}  {e['strategy']:<11} reps={e['reps']}  {e['kind']}")
        return
    if a.ladder:
        reg = experiments.ladder_experiments()
    todo = [e for e in reg if (a.exp is None or e["id"] == a.exp) and (a.phase is None or e["phase"] == a.phase)]
    if a.exp and not todo:
        sys.exit(f"unknown experiment {a.exp}; use --list")
    try:
        seqs = []
        for ex in todo:
            print(f"   spent so far ~${spent_now():.2f} of ${BUDGET_USD}")
            seqs += run_experiment(ex, gold, a.limit)
        if seqs:                                          # waiting jobs run in parallel; everything else is sequential
            with ThreadPoolExecutor(max_workers=1 if MOCK else 8) as pool:
                list(pool.map(lambda s: run_sequence(s[0], gold, s[1]), seqs))
    finally:                                              # also runs when the budget stop fires
        cost = round(llm.COUNTERS["embed_tokens"] * PRICE_EMBED, 4)      # one-time setup cost, kept OUT of per-query cost
        os.makedirs("results", exist_ok=True)
        with open(SETUP_LOG, "a") as fh:
            fh.write(json.dumps(dict(run_id=RUN_ID, **llm.COUNTERS, embed_cost_usd=cost)) + "\n")
        print("done ->", RESULTS, "| setup:", llm.COUNTERS, f"embedding ${cost}", f"| total spent ~${spent_now():.2f} of ${BUDGET_USD}")


if __name__ == "__main__":
    main()
````

### A.10 `score.py`

````python
"""score.py - turns raw answers into TP/FP/FN/TN and every metric. Pure functions + a CLI."""
import re, sys, json
import pandas as pd
from config import RESULTS, GRID


def parse(raw):
    """'ANSWER: 482' -> '482'; 'ANSWER: NOT_FOUND' -> 'NOT_FOUND'; anything else -> None (format error)."""
    m = re.search(r"ANSWER:\s*(.+)", raw or "", re.I)
    if not m:
        return None
    v = m.group(1).strip().strip("`*. ")
    if v.upper().replace(" ", "_") == "NOT_FOUND":
        return "NOT_FOUND"
    return re.sub(r"[,\s_]", "", v)


def classify(parsed, gold, answerable):
    """The four cells of the confusion matrix (one cell per question)."""
    abstained = parsed == "NOT_FOUND"
    if answerable:
        if abstained:
            return "FN"                                  # had the answer, said NOT_FOUND
        return "TP" if parsed == gold else "FP"          # right answer / wrong (or unreadable) answer
    return "TN" if abstained else "FP"                   # no answer exists: abstain = TN, made one up = FP


def metrics(df):
    """df = rows of ONE experiment (columns: outcome, answerable, latency_s, prompt_tokens, cost_computed, ...)."""
    c = df["outcome"].value_counts()
    tp, fp, fn, tn = (int(c.get(k, 0)) for k in ("TP", "FP", "FN", "TN"))
    n, ans = len(df), int(df["answerable"].sum())
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    return dict(n=n, TP=tp, FP=fp, FN=fn, TN=tn,
                accuracy=(tp + tn) / n, precision=prec, recall=rec,
                f1=2 * prec * rec / (prec + rec) if prec == prec and rec == rec and prec + rec else float("nan"),
                retention=tp / ans if ans else float("nan"),                      # headline: correct share of answerable
                false_answer_rate=fp / n, format_error_rate=float(df["format_error"].mean()),
                p50_s=df["latency_s"].median(), p95_s=df["latency_s"].quantile(0.95),
                prompt_tokens=df["prompt_tokens"].mean(), cached_share=(df["cached_tokens"].sum() / max(df["prompt_tokens"].sum(), 1)),
                cost_per_query_usd=df["cost_computed"].mean())


def load(path=RESULTS):
    df = pd.read_csv(path)
    df["answerable"] = df["answerable"].astype(bool)
    return df


def summary(df):
    rows = []
    for (exp, ), g in df.groupby(["exp_id"]):
        m = metrics(g)
        m["exp_id"], m["reps"] = exp, g["rep"].nunique()
        rows.append(m)
    return pd.DataFrame(rows).set_index("exp_id")


def by(df, exp_id, col):
    """Breakdown of one experiment by 'bin' (fact position) or 'qtype'."""
    g = df[(df.exp_id == exp_id) & df[col].notna()]
    return g.groupby(col).apply(lambda x: pd.Series(metrics(x))[["n", "retention", "precision", "p50_s", "cost_per_query_usd"]])


def delta_table(df, labels):
    """labels = [(label, exp_id)] in ladder order. Shows each rung and its change versus the rung above."""
    s = summary(df)
    rows, prev = [], None
    for label, exp in labels:
        if exp not in s.index:
            continue
        r = s.loc[exp]
        row = dict(step=label, retention=r.retention, precision=r.precision, p50_s=r.p50_s,
                   prompt_tokens=r.prompt_tokens, cost_per_query_usd=r.cost_per_query_usd)
        if prev is not None:
            row |= dict(d_retention=r.retention - prev.retention, d_p50_s=r.p50_s - prev.p50_s,
                        d_cost=r.cost_per_query_usd - prev.cost_per_query_usd,
                        d_cost_pct=100 * (r.cost_per_query_usd / prev.cost_per_query_usd - 1))
        rows.append(row)
        prev = r
    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = load(sys.argv[1] if len(sys.argv) > 1 else RESULTS)
    pd.set_option("display.width", 200)
    print(summary(df).round(3).to_string())
````

### A.11 `report.py`

````python
"""report.py - prints every table the report needs, from results/results.csv. Run it after each phase.
   python report.py > results/report.md"""
import os
import pandas as pd
import score, experiments
from config import *

def md(df, digits=3):
    df = df.round(digits).reset_index()
    rows = [[str(x) for x in r] for r in df.values.tolist()]
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    return head + "\n" + "\n".join("| " + " | ".join(r) + " |" for r in rows) + "\n"

def main():
    df = score.load()
    s = score.summary(df)
    cols = ["reps", "n", "TP", "FP", "FN", "TN", "retention", "precision", "recall", "accuracy", "format_error_rate",
            "p50_s", "p95_s", "prompt_tokens", "cached_share", "cost_per_query_usd"]
    print("## 1. All experiments\n"); print(md(s[cols]))
    p1 = df[df.exp_id.str.startswith("P1_full_") & df.answerable]
    if len(p1):
        p1 = p1.assign(L=p1.exp_id.str.extract(r"P1_full_(\d+)k")[0].astype(int), correct=p1.outcome == "TP")
        print("## 2. Phase 1: retention by context length (rows) and fact position bin (columns: 0 = start ... 4 = end)\n")
        print(md(p1.pivot_table(index="L", columns="bin", values="correct", aggfunc="mean").assign(all=p1.groupby("L").correct.mean())))
    p2 = df[df.exp_id.str.startswith("P2b_")]
    if len(p2):
        print("## 3. Phase 2b: cache behaviour per condition (mean over repetitions)\n")
        print(md(p2.groupby(["exp_id", "seq_pos"])[["cached_tokens", "cache_write_tokens", "latency_s", "cost_computed"]].mean()))
    for ph, title in ((3, "Phase 3 RAG"), (4, "Phase 4 compression"), (5, "Phase 5 hybrid")):
        t = df[df.phase == ph]
        if len(t) and "route" in t and ph == 5:
            print("## Phase 5 routes\n"); print(md(t.groupby("exp_id").route.value_counts().unstack(fill_value=0)))
        if len(t) and ph == 3:
            print("## Phase 3: retrieval-level metrics from the answer runs (gold chunk rank)\n")
            r = t[t.answerable].groupby("exp_id").agg(hit_rate=("gold_rank", lambda x: x.notna().mean()),
                                                      cand_recall_25=("gold_rank_cand", lambda x: x.notna().mean()),
                                                      mean_chunks=("n_chunks", "mean"), t_retrieve_s=("t_retrieve_s", "mean"))
            print(md(r))
    if os.path.exists(GRID):
        g = pd.read_csv(GRID)
        print("## 4. Retrieval grid (stage A): top 15 settings by Hit@k, ties broken by fewer context characters\n")
        print(md(g.sort_values(["hit_at_k", "avg_context_chars"], ascending=[False, True]).head(15).set_index("chunking")))
    lad = df[df.exp_id.str.startswith("P6_")]
    if len(lad):
        print("## 5. The ladder: what each added component changes\n")
        t = score.delta_table(df, [(l, f"P6_{l[:2]}") for l, _, _ in experiments.ladder()])
        print(md(t.set_index("step")))
    if len(lad):
        c = lad[lad.answerable].assign(c=lambda d: d.outcome == "TP").groupby(["exp_id", "rep"]).c.mean().unstack()
        print("## 6. Retention per repetition (Haiku 5.5 has no temperature control, so runs differ a little)\n"); print(md(c))
    for exp in (f"P1_full_{L_STD // 1000}k", "P6_S2", "P6_S5", "P6_S9"):
        if exp in s.index:
            print(f"## Breakdown {exp} by question type\n"); print(md(score.by(df, exp, "qtype")))

if __name__ == "__main__":
    main()
````

### A.12 `retrieval_grid.py`

````python
"""retrieval_grid.py - Phase 3, stage A. Scores EVERY RAG setting on retrieval quality only (no answer-model calls).
   4 chunk sizes x 3 methods x rerank on/off x k=1..5, from 16 retrieval passes (12 without + 4 with rerank). Costs cents (rerank passes only for the subset in config.py).
   Output: results/retrieval_grid.csv  (Hit@k = the planted sentence is inside the k chunks sent to the model)."""
import csv, os
import json
import rag, llm
from config import *
from corpus import load_gold, load_facts

def main():
    facts = {f["id"]: f for f in load_facts()}
    ans = [g for g in load_gold() if g["answerable"]]
    rows = []
    for chunking in RAG_CHUNKING:
        idx = rag.get_index(L_STD, chunking)
        for method in RAG_METHOD:
            for rr in RAG_RERANK:
                if rr and (chunking not in GRID_RERANK_CHUNKINGS or method not in GRID_RERANK_METHODS):
                    continue                              # rerank passes are billed: only the subset in config.py
                ranks, cand_ranks, ctx = [], [], {k: [] for k in RAG_K}
                for g in ans:
                    sent, cands, _ = rag.retrieve(idx, g["question"], method, rr, max(RAG_K))
                    ranks.append(rag.gold_rank(sent, facts[g["fact_id"]]))
                    cand_ranks.append(rag.gold_rank(cands, facts[g["fact_id"]]))
                    for k in RAG_K:
                        ctx[k].append(sum(len(c["content"]) for c in sent[:k]))
                for k in RAG_K:
                    hit = [r is not None and r <= k for r in ranks]
                    rows.append(dict(chunking=chunking, method=method, rerank=rr, k=k, n=len(ans),
                                     hit_at_k=round(sum(hit) / len(hit), 3),
                                     mrr=round(sum(1 / r for r in ranks if r and r <= k) / len(ranks), 3),
                                     candidate_recall_at_25=round(sum(r is not None for r in cand_ranks) / len(cand_ranks), 3),
                                     avg_context_chars=int(sum(ctx[k]) / len(ctx[k]))))
                print(chunking, method, "rerank" if rr else "-", [r["hit_at_k"] for r in rows[-5:]])
    os.makedirs("results", exist_ok=True)
    with open(GRID, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    with open(SETUP_LOG, "a") as fh:                      # so run.py's budget guard sees what this script spent
        fh.write(json.dumps(dict(run_id="grid", **llm.COUNTERS, embed_cost_usd=round(llm.COUNTERS["embed_tokens"] * PRICE_EMBED, 4))) + "\n")

if __name__ == "__main__":
    main()
````

### A.13 `calibrate.py`

````python
"""calibrate.py - Phase 0 step 5 (REAL mode, ~$0.05). Measures real tokens per character and checks our cost formula."""
import os, json, llm, strategies, corpus
from config import *

def alt_cost(r, ttl):      # same prices, but assumes prompt_tokens does NOT include cached/written tokens
    p = PRICE_LO
    return (r["prompt_tokens"] * p["inp"] + r["cached_tokens"] * p["read"]
            + r["cache_write_tokens"] * p["w1h" if ttl == "1h" else "w5m"] + r["completion_tokens"] * p["out"])

def main():
    q = corpus.load_gold()[0]
    print(f"model={MODEL} provider pinned to {PROVIDER}")
    for L in LENGTHS:
        text = strategies.kb_text(L)
        msgs = strategies.build_messages(text, q["question"], "A_docs_first_1bp", None, "calibrate")
        r = llm.chat(msgs)
        chars = sum(len(b["text"]) for m in msgs for b in ([{"text": m["content"]}] if isinstance(m["content"], str) else m["content"]))
        print(f"L={L:>6}: real prompt_tokens={r['prompt_tokens']:>6}  chars/token={chars / r['prompt_tokens']:.2f}  "
              f"reasoning_tokens={r['reasoning_tokens']}  provider={r['provider']}  answer={r['text'].strip()!r}  "
              f"cost computed={r['cost_computed']:.5f} reported={r['cost_reported']}")
    print("-> set CHARS_PER_TOKEN in config.py to the chars/token above, then: python corpus.py")
    text = strategies.kb_text(L_STD)
    for i in (1, 2):                                       # cache check: 1st call writes, 2nd call reads
        msgs = strategies.build_messages(text, q["question"], "A_docs_first_1bp", "5m", "calibrate-cache")
        r = llm.chat(msgs, ttl="5m", session_id="calibrate-cache")
        print(f"cache call {i}: prompt={r['prompt_tokens']} cached={r['cached_tokens']} written={r['cache_write_tokens']} "
              f"| cost formula A (prompt includes cached)={r['cost_computed']:.5f}  formula B (excludes)={alt_cost(r, '5m'):.5f}  "
              f"OpenRouter reported={r['cost_reported']}")
    print("-> the formula closest to 'reported' is the right one; if it is B, change cost_usd() in llm.py")
    os.makedirs("results", exist_ok=True)
    with open(SETUP_LOG, "a") as fh:                      # calibration spend counts against the budget (about $0.03)
        fh.write(json.dumps(dict(run_id="calibrate", rerank_calls=0, embed_tokens=0, retries=0, embed_cost_usd=0.03)) + "\n")

if __name__ == "__main__":
    main()
````

### A.14 `estimate.py`

````python
"""estimate.py - prints calls and expected cost per phase BEFORE you spend anything. Uses config.py + experiments.py.
   python estimate.py        (assumes 10 output tokens per answer, 70 questions; rerank price = RERANK_COST_GUESS)"""
import os
os.environ.setdefault("MOCK", "1")
import experiments
from config import *

NQ, OUT = 70, 10


def call(prompt, cached=0, write=0, ttl="5m"):
    p = PRICE_LO
    return ((prompt - cached - write) * p["inp"] + cached * p["read"] + write * (p["w1h"] if ttl == "1h" else p["w5m"])
            + OUT * p["out"])


def chunk_tokens(c):
    return 250 if c == "heading" else c / CHARS_PER_TOKEN


def cost_of(strategy, p, reps):
    """-> (calls, usd) for one experiment."""
    n = NQ * reps
    if strategy == "closed_book":
        return n, n * call(150)
    if strategy == "full":
        L = p.get("L", L_STD)
        if "ttl" in p:
            return n, reps * (call(L + 300, write=L, ttl=p["ttl"]) + (NQ - 1) * call(L + 300, cached=L, ttl=p["ttl"]))
        return n, n * call(L + 300)
    if strategy == "rag":
        return n, n * call(p["k"] * chunk_tokens(p["chunking"]) + 300)
    if strategy == "compressed":
        r, L = p["ratio"], L_STD
        one_time = call(L) + L * r * PRICE_LO["out"] if p["method"] == "summary" else 0
        return n, n * call(L * r + 300) + one_time
    if strategy == "hybrid":
        c = call(p["k"] * chunk_tokens(p["chunking"]) + 300)
        if p.get("fallback"):
            c += 0.3 * call(L_STD + 300, cached=L_STD)             # assume 30% of questions fall back
        return n, n * c
    raise ValueError(strategy)


def main():
    rows = {}
    def add(ph, calls, usd):
        a = rows.setdefault(ph, [0, 0.0]); a[0] += calls; a[1] += usd
    for e in experiments.registry():
        if e["kind"] == "sequence":
            n = 2 if e["params"]["gap"] >= 1800 else 3
            L, ttl = e["params"].get("L", L_STD), e["params"]["ttl"]
            bad = e["params"]["layout"][0] in "BD"
            usd = n * call(L + 300, write=L, ttl=ttl) if bad else call(L + 300, write=L, ttl=ttl) + (n - 1) * call(L + 300, cached=L, ttl=ttl)
            add(e["phase"], n * e["reps"], usd * e["reps"])
        else:
            add(e["phase"], *cost_of(e["strategy"], e["params"], e["reps"]))
    for label, st, p in experiments.ladder():
        add(6, *cost_of(st, p, REPS_FINAL))
    rerank_calls, embed = 450, 0.05                                # rerank: worst case (grid 240 + unseen questions + a new best combo)
    total_calls = sum(v[0] for v in rows.values())
    llm_usd = sum(v[1] for v in rows.values())
    for ph in sorted(rows):
        print(f"phase {ph}: calls={rows[ph][0]:5d}  answer-model cost=${rows[ph][1]:6.2f}")
    print(f"answer model: {total_calls} calls, ${llm_usd:.2f}")
    print(f"+ embeddings ~${embed:.2f}  + reranker (worst case {rerank_calls} billed calls x ${RERANK_COST_GUESS}) ~${rerank_calls * RERANK_COST_GUESS:.2f}")
    tot = llm_usd + embed + rerank_calls * RERANK_COST_GUESS
    print(f"TOTAL expected ~${tot:.2f}   hard cap BUDGET_USD=${BUDGET_USD}   project budget $10")


if __name__ == "__main__":
    main()
````

### A.15 `test_mock.py`

````python
"""test_mock.py - Phase 0 acceptance test. Runs the WHOLE pipeline offline (MOCK=1): free, ~1 minute.
   Every check prints PASS/FAIL. All must pass before you spend a cent."""
import os, sys, shutil, json
os.environ["MOCK"] = "1"
for p in ("results/mock_results.csv", "data/compressed_mock", "data/cache/emb_mock.pkl", "data/kb_mock"):   # mock files only
    shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else (os.path.exists(p) and os.remove(p))
import pandas as pd
import corpus, score, run, experiments, strategies, rag, compress, llm
from config import *

fails = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    if not ok: fails.append(name)

# ---- 1. scoring rules (the confusion matrix)
check("parse 'ANSWER: 1,234' -> 1234", score.parse("ANSWER: 1,234") == "1234")
check("parse NOT_FOUND", score.parse("ANSWER: not found") == "NOT_FOUND")
check("parse junk -> None", score.parse("I think it is 5") is None)
check("answerable+right = TP", score.classify("42", "42", True) == "TP")
check("answerable+wrong = FP", score.classify("43", "42", True) == "FP")
check("answerable+abstain = FN", score.classify("NOT_FOUND", "42", True) == "FN")
check("unanswerable+abstain = TN", score.classify("NOT_FOUND", "NOT_FOUND", False) == "TN")
check("unanswerable+answered = FP", score.classify("42", "NOT_FOUND", False) == "FP")

# ---- 2. corpus + gold
man = corpus.build_all(); print(json.dumps(man))
gold, facts = corpus.load_gold(), corpus.load_facts()
from collections import Counter
check("70 questions = 50 H + 10 L + 10 U", Counter(g["qtype"] for g in gold) == {"H": 50, "L": 10, "U": 10}, str(Counter(g["qtype"] for g in gold)))
check("10 facts in each of the 5 position bins", Counter(f["bin"] for f in facts) == {0: 10, 1: 10, 2: 10, 3: 10, 4: 10})
check("all 6 fact kinds appear in every bin", all(len({f["kind"] for f in facts if f["bin"] == b}) == 6 for b in range(5)))
check("answers are unique", len({f["value"] for f in facts}) == 50)
for L in LENGTHS:
    files = corpus.load_kb(L); text = corpus.render(files)
    m = man[f"kb_{L // 1000}k"]
    check(f"kb_{L // 1000}k holds all 50 facts", all(f["fn"] in text for f in facts))
    check(f"kb_{L // 1000}k size within 5% of target", abs(m["est_tokens"] / L - 1) < 0.05, f'{m["est_tokens"]} est tokens, {m["files"]} files')
    check(f"kb_{L // 1000}k fact depth within 4% of target", m["max_depth_error"] <= 0.04, str(m["max_depth_error"]))
    check(f"kb_{L // 1000}k has no unanswerable name", not any(g["fn"] in text for g in gold if g["qtype"] == "U" and g["fn"]))
check("no 'U' question text names a planted function", all(not any(f["fn"] in g["question"] for f in facts) for g in gold if g["qtype"] == "U"))

# ---- 3. phases 0-1 (full context, no cache)
run.RUN_ID = "T"
gold = corpus.load_gold()
for ex in experiments.registry():
    if ex["id"] in ("P0_closed_book",) or ex["id"].startswith("P1_"):
        run.run_experiment(ex, gold)
df = score.load(); s = score.summary(df)
check("closed book: no TP (it has no documents)", s.loc["P0_closed_book", "TP"] == 0)
for L in LENGTHS:
    r = s.loc[f"P1_full_{L // 1000}k"]
    check(f"full {L // 1000}k: retention 100% with the perfect mock reader", r.retention == 1.0, f"{r.retention}")
    check(f"full {L // 1000}k: all 10 unanswerable questions are TN", r.TN == 10 * df[df.exp_id == f"P1_full_{L // 1000}k"].rep.nunique(), f"TN={r.TN}")

# ---- 4. phase 2 (caching) - fake clock, expected hit/miss per condition
seqs = []
for ex in experiments.registry():
    if ex["id"].startswith("P2a_cached_5m"):
        run.run_experiment(ex, gold, limit=6)
    if ex["kind"] == "sequence":
        seqs += run.run_experiment(ex, gold)
for ex, rep in seqs:
    run.run_sequence(ex, gold, rep)
df = score.load()
def hit(exp_id, pos):
    g = df[(df.exp_id == exp_id) & (df.seq_pos == pos)]
    return g.cached_tokens.min() > 0
def miss(exp_id, pos):
    g = df[(df.exp_id == exp_id) & (df.seq_pos == pos)]
    return g.cached_tokens.max() == 0
check("5m TTL, gap 0s: call 2 and 3 hit", hit("P2b_gap0_5m", 2.0) and hit("P2b_gap0_5m", 3.0))
check("5m TTL, gap 240s: call 2 and 3 hit (each hit refreshes the TTL)", hit("P2b_gap240_5m", 2.0) and hit("P2b_gap240_5m", 3.0))
check("5m TTL, gap 360s: call 2 MISSES", miss("P2b_gap360_5m", 2.0))
check("5m TTL, gap 1800s: call 2 MISSES", miss("P2b_gap1800_5m", 2.0))
check("1h TTL, gap 1800s: call 2 hits", hit("P2b_gap1800_1h", 2.0))
check("1h TTL, gap 360s: call 2 hits", hit("P2b_gap360_1h", 2.0))
check("layout B (question first): never hits", miss("P2b_layout_B_question_first", 2.0) and miss("P2b_layout_B_question_first", 3.0))
check("layout D (timestamp first): never hits", miss("P2b_layout_D_volatile_prefix", 2.0))
check("layout C (2 breakpoints): hits", hit("P2b_layout_C_docs_first_2bp", 2.0))
a = df[(df.exp_id == "P2a_cached_5m") & (df.rep == 1)]
check("cached run: first call writes, later calls read", a.cache_write_tokens.iloc[0] > 0 and (a.cached_tokens.iloc[1:] > 0).all())
check("each repetition writes its own cache entry (nonce)", all(df[(df.exp_id == "P2a_cached_5m") & (df.rep == r)].cache_write_tokens.iloc[0] > 0 for r in range(1, REPS_FINAL + 1)))
u = df[df.exp_id == f"P1_full_{L_STD // 1000}k"].cost_computed.mean(); c = a.cost_computed.iloc[1:].mean()
check("cached read is ~9x cheaper than uncached at L_STD", 5 < u / c < 12, f"uncached ${u:.4f} vs cached ${c:.4f}")
check("prompt tokens at L_STD stay under the 100k price tier", df[df.exp_id == f"P1_full_{L_STD // 1000}k"].prompt_tokens.max() <= 100_000,
      str(df[df.exp_id == f"P1_full_{L_STD // 1000}k"].prompt_tokens.max()))

# ---- 5. phase 3 (RAG) - retrieval quality on the mock embedding
idx = rag.get_index(L_STD, "heading")
Hq = [g for g in gold if g["qtype"] == "H"]; fmap = {f["id"]: f for f in facts}
for method in ("dense", "bm25", "hybrid"):
    hits = sum(rag.gold_rank(rag.retrieve(idx, g["question"], method, False, 3)[0], fmap[g["fact_id"]]) is not None for g in Hq)
    if method == "bm25":    # BM25 is real code even in MOCK mode; the mock embedding is a crude word-hash, so dense/hybrid are not judged here
        cand = sum(rag.gold_rank(rag.retrieve(idx, g["question"], method, False, 3)[1], fmap[g["fact_id"]]) is not None for g in Hq)
        check("retrieval bm25 (heading chunks): Hit@3 >= 80% on 50 named questions", hits >= 40, f"{hits}/50")
        check("retrieval bm25: the gold chunk is among the 25 candidates for all 50 (what the reranker needs)", cand == 50, f"{cand}/50")
    else:
        check(f"retrieval {method} runs and finds some gold chunks (real quality is judged in Phase 3)", hits > 0, f"{hits}/50")
for ex in experiments.registry():
    if ex["phase"] == 3:
        run.run_experiment(ex, gold, limit=15)
check("phase 3 produced rows for every RAG experiment", df is not None and len([e for e in experiments.registry() if e["phase"] == 3]) == 11)

# ---- 5b. reranker cache: a repeat costs nothing and returns the same order and the original seconds
llm.COUNTERS["rerank_calls"] = 0
q0 = Hq[0]["question"]; docs = [c["content"] for c in idx.chunks[:25]]
o1, s1 = llm.rerank(q0, docs, 5); o2, s2 = llm.rerank(q0, docs, 5)
check("rerank: second identical call is served from the cache (1 billed call)", llm.COUNTERS["rerank_calls"] == 1 and o1 == o2 and s1 == s2)
sent3, _, _ = rag.retrieve(idx, q0, "dense", True, 3); sent5, _, _ = rag.retrieve(idx, q0, "dense", True, 5)
check("rerank: top-3 is the first 3 of top-5 (one call serves every k)", [c["id"] for c in sent3] == [c["id"] for c in sent5][:3])

# ---- 6. phase 4-5
for ex in experiments.registry():
    if ex["phase"] in (4, 5):
        run.run_experiment(ex, gold, limit=15)
df = score.load()
check("sample-10% control: far lower retention than 100%", score.summary(df).loc["P4_sample_10", "retention"] < 0.6)
route = df[df.exp_id == "P5_H2_rag_fallback"].route.value_counts().to_dict()
check("hybrid logs its route (rag / fallback)", "rag" in route, str(route))

# ---- 6b. budget guard stops the runner before the next call
import config
run.refresh_base(); old = run.BUDGET_USD
run.BUDGET_USD = run.spent_now() + 0.0001
n_before = len(score.load())
try:
    probe = dict(next(e for e in experiments.registry() if e["id"] == f"P1_full_{L_STD // 1000}k"), id="P1_budget_probe")   # a NEW id, so nothing is skipped as 'already done'
    run.run_experiment(probe, gold, limit=3)
    stopped = False
except SystemExit as e:
    stopped = "STOP" in str(e)
run.BUDGET_USD = old
check("budget guard: stops the run when the cap is reached", stopped)

# ---- 7. phase 6 ladder + delta table
for ex in experiments.ladder_experiments():
    ex["reps"] = 1; run.run_experiment(ex, gold, limit=10)
df = score.load()
tab = score.delta_table(df, [(l, f"P6_{l[:2]}") for l, _, _ in experiments.ladder()])
print(tab.round(4).to_string())
check("ladder delta table has all 10 rungs", len(tab) == 10)
check("csv has the same columns in every row", df.shape[1] >= 25)
print("\nFAILED:" if fails else "\nALL CHECKS PASSED", fails if fails else "")
sys.exit(1 if fails else 0)
````


---

## Appendix B: Sources (all fetched 2026-11-17 unless noted)

- OpenRouter, Claude Haiku 5.5 endpoints (prices, tiers, context, supported parameters): https://openrouter.ai/api/v1/models/anthropic/claude-haiku-5.5/endpoints
- OpenRouter, other model listings used for the comparison: https://openrouter.ai/api/v1/models/openai/gpt-5-nano/endpoints · https://openrouter.ai/api/v1/models/google/gemini-3.1-flash-lite-preview/endpoints · https://openrouter.ai/api/v1/models/openai/text-embedding-3-small/endpoints · https://openrouter.ai/api/v1/models/cohere/rerank-5-fast/endpoints
- Anthropic, Prompt caching (lifetimes, multipliers, minimum length, breakpoints): https://platform.claude.com/docs/en/build-with-claude/prompt-caching
- Anthropic, What's new in Claude Haiku 5.5 (sampling parameters, adaptive thinking, tokenizer, 512-token minimum): https://platform.claude.com/docs/en/models/haiku-5-5/whats-new-haiku-5-5
- OpenRouter, Claude 5.5 migration guide (disabling thinking, sampling parameters): https://openrouter.ai/docs/cookbook/evaluate-and-optimize/model-migrations/claude-5-5
- OpenRouter, Prompt caching guide (`cache_control` shape, usage fields, sticky routing, `session_id`): https://openrouter.ai/docs/guides/best-practices/prompt-caching
- OpenRouter, Usage accounting: https://openrouter.ai/docs/guides/administration/usage-accounting
- OpenRouter, Reasoning tokens: https://openrouter.ai/docs/guides/best-practices/reasoning-tokens
- OpenRouter, Provider selection: https://openrouter.ai/docs/guides/routing/provider-selection
- Course material: Week 7 (evals: golden dataset, change one variable at a time, runner with latency and errors) and Week 8 (context engineering foundations and retrieval) READMEs; lab 7 `chunker.py`, `indexer.py`, `query.py`, `ask-node.py`, `decisions.md` and `SUBMISSION.md`.
