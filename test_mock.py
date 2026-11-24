"""test_mock.py - offline acceptance test (MOCK=1): free, a few seconds. Every check prints PASS/FAIL.
   All must pass before you spend a cent."""
import os, sys, shutil, subprocess
os.environ["MOCK"] = "1"
for p in ("results/mock_results.csv", "results/mock_setup_costs.jsonl", "results/mock_retrieval_grid.csv",
          "results/mock_best_rag.json", "results/mock_report.md", "results/mock_failures.md", "results/charts_mock", "data/compressed_mock",
          "data/cache/emb_mock.pkl", "data/cache/rerank_mock.json", "data/kb_mock"): 
    shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else (os.path.exists(p) and os.remove(p))
from collections import Counter
import pandas as pd
import corpus, score, experiments
from config import *

fails = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    if not ok: fails.append(name)

check("parse 'ANSWER: 1,234' -> 1234", score.parse("ANSWER: 1,234") == "1234")
check("parse NOT_FOUND", score.parse("ANSWER: not found") == "NOT_FOUND")
check("parse junk -> None", score.parse("I think it is 5") is None)
check("confusion matrix cells", [score.classify(*a) for a in (("42", "42", True), ("43", "42", True), ("NOT_FOUND", "42", True),
      ("NOT_FOUND", "NOT_FOUND", False), ("42", "NOT_FOUND", False))] == ["TP", "FP", "FN", "TN", "FP"])
t = pd.DataFrame(dict(outcome=["TP", "FP", "FP", "FN", "TN", "FP"], answerable=[True, True, False, True, False, True],
                      qtype=["H", "H", "U", "L", "U", "C"], picked_distractor=[False] * 5 + [True],
                      format_error=[False] * 6, latency_s=[1.0, 2, 3, 4, 5, 6], prompt_tokens=[100] * 6,
                      completion_tokens=[5] * 6, cached_tokens=[0, 0, 0, 50, 50, 0], cost_computed=[0.01] * 6))
m = score.metrics(t)
check("FP split: 2 wrong values, 1 made-up answer", (m["FP_wrong"], m["FP_halluc"]) == (2, 1))
check("precision 1/4, recall 1/2", abs(m["precision"] - 0.25) < 1e-9 and m["recall"] == 0.5)
check("false_positive_rate = 1/2, wrong_answer_rate = 2/4, contradiction_error_rate = 1/1",
      m["false_positive_rate"] == 0.5 and m["wrong_answer_rate"] == 0.5 and m["contradiction_error_rate"] == 1.0)
check("latency p50 3.5 s, cache hit rate 1/3, cost per correct $0.06",
      m["p50_s"] == 3.5 and abs(m["cache_hit_rate"] - 1 / 3) < 1e-9 and abs(m["cost_per_correct_usd"] - 0.06) < 1e-9)

# ---- 2. corpus + questions
man = corpus.build_all()
gold, facts = corpus.load_gold(), corpus.load_facts()
qt = Counter(g["qtype"] for g in gold)
check("85 questions = 30 H + 10 C + 10 N + 20 L + 15 U", qt == {"H": 30, "C": 10, "N": 10, "L": 20, "U": 15}, str(qt))
check("10 facts in each of the 5 position bins", Counter(f["bin"] for f in facts) == {b: 10 for b in range(5)})
check("contradictions: 2 per bin, outdated value differs from the real one",
      Counter(f["bin"] for f in facts if f.get("old_value")) == {b: 2 for b in range(5)}
      and all(f["old_value"] != f["value"] for f in facts if f.get("old_value")))
check("near-misses: 2 per bin, sibling value differs", Counter(f["bin"] for f in facts if f.get("near_value")) == {b: 2 for b in range(5)})
check("all 70 planted numbers are different", len({f["value"] for f in facts} | {f[k] for f in facts for k in ("old_value", "near_value") if f.get(k)}) == 70)
check("no number is in bold any more", "**" not in "".join(f["text"] for f in facts))
for L in LENGTHS:
    text = corpus.render(corpus.load_kb(L)); k = man[f"kb_{L // 1000}k"]
    check(f"kb_{L // 1000}k: all facts, 10 outdated values and 10 look-alike siblings are planted",
          all(f["fn"] in text for f in facts) and all(f" {f['old_value']} " in text for f in facts if f.get("old_value"))
          and all(f"`{f['mod']}.{f['fn']}Sync()` is the synchronous version" in text for f in facts if f.get("near_value")))
    check(f"kb_{L // 1000}k: size within 5% of target", abs(k["est_tokens"] / L - 1) < 0.05, f"{k['est_tokens']} tokens")
    check(f"kb_{L // 1000}k: fact depth within 4% of target", k["max_depth_error"] <= 0.04, str(k["max_depth_error"]))
    check(f"kb_{L // 1000}k: no unanswerable name appears", not any(g["fn"] in text for g in gold if g["qtype"] == "U"))
    far = []
    for f in facts:
        if f.get("old_value"):
            a, b = text.index(f"### `{f['mod']}.{f['fn']}("), text.index(f" {f['old_value']} ")
            far.append(abs(a - b) / len(text))
    check(f"kb_{L // 1000}k: outdated value sits far from the real one (>25% of the context)", min(far) > 0.25, f"min {min(far):.2f}")

r = subprocess.run([sys.executable, "run.py"], capture_output=True, text=True, env=dict(os.environ, MOCK="1"))
print(r.stdout[-600:], r.stderr[-1500:])
check("MOCK=1 python run.py finishes", r.returncode == 0)
df = score.load(); s = score.summary(df)
n_exp = len(experiments.registry())
want = sum(e["n"] or 85 for e in experiments.registry())
check(f"all {n_exp} experiments written once (uncached full context: {UNCACHED_SAMPLE} questions each)",
      len(df) == want and not df.duplicated(["exp_id", "qid", "rep"]).any(), f"{len(df)} of {want}")
check("closed book: no right answers", s.loc["closed_book", "TP"] == 0)
for L in LENGTHS:
    t = f"{L // 1000}k"
    check(f"cached full context {t}: perfect mock reader gets every answer", s.loc[f"cached_{t}", "retention"] == 1.0)
    c = df[df.exp_id == f"cached_{t}"]
    check(f"cached {t}: first call writes the cache, later calls read it", s.loc[f"cached_{t}", "cache_hit_rate"] > 0.95)
    check(f"cached {t}: ~10x cheaper per question than uncached", 5 < s.loc[f"full_{t}", "cost_per_query_usd"] / s.loc[f"cached_{t}", "cost_per_query_usd"] < 12)
    check(f"{t}: prompts stay under the 100k price tier", df[df["size"] == L].prompt_tokens.max() <= 100_000, str(df[df["size"] == L].prompt_tokens.max()))
check("hybrid logs its route", set(df[df.exp_id.str.startswith("hybrid")].route) <= {"rag", "fallback"})
check("compression 10% loses more than 50%", s.loc[f"compressed10_{L_STD // 1000}k", "retention"] < s.loc[f"compressed50_{L_STD // 1000}k", "retention"])
check("RAG settings were tuned and saved", os.path.exists(BEST_RAG_FILE))
check("report, failures list and 5 charts written", os.path.exists("results/mock_report.md") and os.path.exists("results/mock_failures.md")
      and len(os.listdir("results/charts_mock")) == 5)
rep = open("results/mock_report.md").read()
check("report has the significance table and confidence intervals", "## 1b." in rep and "retention_lo" in rep)
check("near-miss sibling's value shows up in the C/N trap check", "N: picked sibling" in rep)
check("McNemar: identical runs -> p = 1; 10 vs 0 discordant -> p < 0.01",
      score.mcnemar(df, "cached_48k", "cached_48k")[2] == 1.0
      and score.mcnemar(pd.DataFrame(dict(exp_id=["a"] * 10 + ["b"] * 10, qid=list(range(10)) * 2, rep=[1] * 20,
                                          outcome=["TP"] * 10 + ["FN"] * 10)), "a", "b")[2] < 0.01)
check("Wilson CI of 50/50 is about 93%-100%", 0.92 < score.wilson(50, 50)[0] < 0.94 and score.wilson(50, 50)[1] == 1.0)

r2 = subprocess.run([sys.executable, "run.py"], capture_output=True, text=True, env=dict(os.environ, MOCK="1"))
check("resume: a second run writes no new rows", r2.returncode == 0 and len(score.load()) == len(df))

import run
run.refresh_base(); old = run.BUDGET_USD; run.BUDGET_USD = run.spent_now() + 0.0001
try:
    run.run_questions(dict(experiments.registry()[1], id="budget_probe"), corpus.load_gold(), limit=3); stopped = False
except SystemExit as e:
    stopped = "STOP" in str(e)
run.BUDGET_USD = old
check("budget guard stops the run when the cap is reached", stopped)

print("\nFAILED:" if fails else "\nALL CHECKS PASSED", fails if fails else "")
sys.exit(1 if fails else 0)
