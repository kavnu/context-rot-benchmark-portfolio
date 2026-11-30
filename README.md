# context-rot-benchmark

AIP444 (Seneca Polytechnic), section NBB, Group 6. Topic 6: Context Engineering (long context, prompt caching, RAG and context rot).

**Research question:** At what scale and query pattern does cached long context become more effective than retrieval, and when does additional context begin to reduce answer quality?

This repo has the code we ran and the results it produced (run on November 23, 2026, total cost about $0.88).

## What it does

It compares five ways of giving a model a set of documents, using Claude Haiku 5.5 through OpenRouter:

1. **Full context:** all the documents with every question
2. **Prompt caching:** all the documents, cached so repeat questions cost less
3. **RAG:** search the documents and send only the best piece
4. **Compression:** send a summary of the documents (10% or 50% target length)
5. **Hybrid:** try RAG first, and use cached full context only if RAG says `NOT_FOUND`

The documents are the real Node.js v22.11.0 docs (64 files, the same docs as lab 7). The code plants 50 made-up facts in them, so the model can't know the answers from training. It then writes 85 questions about those facts:

| Type | Count | What it tests |
|---|---:|---|
| Named | 30 | Uses the fact's exact name |
| Described | 20 | Describes the fact without its name |
| Contradiction | 10 | An old value of the same setting is planted elsewhere |
| Near-miss | 10 | A look-alike function with a different value sits next to it |
| Unanswerable | 15 | No answer exists, so the right reply is `NOT_FOUND` |

Every strategy runs at 16k, 48k and 96k tokens (compression at 48k only). Answers are scored automatically by exact match. Full context without caching is only asked 20 questions, because it sends the same prompt as the cached run.

## Results

Everything is in `results/`:

- `report.md`: all the tables (accuracy with 95% confidence intervals, significance tests, latency, cost, cache hit rate)
- `failures.md`: every wrong answer, grouped by type
- `results.csv`: every single answer (1,080 rows)
- `charts/`: the 5 charts used in our report and slides

Accuracy on the 70 answerable questions:

| Strategy | 16k | 48k | 96k |
|---|---|---|---|
| Prompt caching | 95.7% | 91.4% | 84.3% |
| RAG | 91.4% | 90.0% | 91.4% |
| Hybrid | 100% | 100% | 95.7% |
| Compression 10% / 50% | | 42.9% / 81.4% | |

## How to run it

You need Python 3 and your own OpenRouter API key. A full run costs about $1 and takes 10 to 15 minutes. `BUDGET_USD = 2.0` in `config.py` is a hard stop.

```bash
pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
                              # then paste your key into .env (never commit it)
python fetch_docs.py          # downloads the Node.js docs into data/
python test_mock.py           # free offline test, should end with ALL CHECKS PASSED
python estimate.py            # shows the cost before spending anything
python run.py --limit 5       # small test run
python run.py                 # full run -> results/
```

If it stops, run `python run.py` again and it carries on from where it stopped. A new run gives slightly different numbers, because Haiku 5.5 has no temperature setting.

## Files

| File | What it does |
|---|---|
| `run.py` | Runs everything in order with one command |
| `config.py` | Settings: model, prices, sizes, budget |
| `fetch_docs.py` | Downloads the Node.js docs |
| `corpus.py` | Builds the 16k/48k/96k documents, plants the facts, writes the questions |
| `chunker.py`, `rag.py` | Splits the docs into pieces and searches them (RAG) |
| `compress.py` | Makes the summaries for compression |
| `strategies.py` | One function per strategy |
| `experiments.py` | The list of 15 experiments |
| `llm.py` | Talks to OpenRouter |
| `score.py`, `report.py`, `charts.py` | Scoring, the report and the charts |
| `estimate.py` | Cost estimate |
| `test_mock.py` | Free offline test |
| `merge_results.py` | Merges results if the run is split between people |

## Limits

One model, one run, about 70 answerable questions per strategy, and only up to 96k tokens. The made-up facts have unique names, which makes keyword search easy. See our report for details.

## Team

Ajaypartap Singh Maan, Kavanraj Kaur, Prabhnoor Kaur, Vithursh Thananchayan. Ajay wrote the first version of the code. Kavanraj built on it and ran the experiment. AI use is listed in Appendix A of our report.
