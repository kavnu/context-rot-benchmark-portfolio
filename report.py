"""report.py - every table the report needs, from results/results.csv. run.py writes results/report.md for you.
   python report.py > results/report.md
   python report.py results/merged_results.csv > results/report.md     (after merge_results.py)"""
import os, sys, json
import pandas as pd
import score, experiments
from config import *

HELP = ("TP right answer · FN said NOT_FOUND although the answer was there · TN correctly said NOT_FOUND · "
        "FP_wrong gave a wrong value although the answer was there · FP_halluc answered a question that has no answer. "
        "false_positive_rate = FP_halluc / (FP_halluc + TN) · wrong_answer_rate = FP_wrong / answerable · "
        "contradiction_error_rate = share of C questions answered with the OUTDATED value · near_miss_error_rate = share of N "
        "questions answered with the look-alike sibling's value · retention = TP / answerable, with its 95% confidence "
        "interval (retention_lo to retention_hi).\n"
        f"full_* (no cache) rows use only the first {UNCACHED_SAMPLE} questions: they send the same prompt as cached_*, "
        "so they are there to measure the cost and latency of an uncached call.\n")


def _cell(x):
    if isinstance(x, float) and x == x and x.is_integer() and abs(x) >= 1:
        return str(int(x))
    return str(x)


def md(df, digits=3):
    df = df.round(digits).reset_index()
    if df.columns[0] == "index":
        df = df.rename(columns={"index": "strategy"})
    rows = [[_cell(x) for x in r] for r in df.values.tolist()]
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns)
    return head + "\n" + "\n".join("| " + " | ".join(r) + " |" for r in rows) + "\n"


def tagged(df):
    df = df.copy()
    df["family"] = df.exp_id.map(experiments.family)
    return df


def build(path=RESULTS):
    df = tagged(score.load(path))
    s = score.summary(df)
    out = []
    p = lambda *x: out.append("\n".join(map(str, x)) + "\n")

    p("# Results: five context strategies on Claude Haiku 5.5\n")
    if os.path.exists(BEST_RAG_FILE):
        b = json.load(open(BEST_RAG_FILE))
        p(f"RAG settings chosen by the retrieval grid (H and L questions, retrieval only): `{json.dumps(b['params'])}`, Hit@k {b['hit_at_k']}.")
    if os.path.exists(CALIBRATION):
        p(f"Calibration: {json.load(open(CALIBRATION))['chars_per_token']} characters per token.")

    std = f"{L_STD // 1000}k"
    rows = [e for e in ["closed_book", f"full_{std}", f"cached_{std}", f"rag_{std}", f"compressed10_{std}",
                        f"compressed50_{std}", f"hybrid_{std}"] if e in s.index]
    if rows:
        p(f"## 1. Head to head at {std} tokens\n", HELP, md(s.loc[rows, score.HEADLINE], 4))

    pairs = []
    ref = f"cached_{std}"
    for e in rows:
        if e != ref and e in s.index and ref in s.index and not e.startswith("full_"):
            pairs.append((f"{e} vs {ref}", e, ref))
    for L in LENGTHS:
        t = f"{L // 1000}k"
        for fam in ("rag", "hybrid"):
            if t != std and f"{fam}_{t}" in s.index and f"cached_{t}" in s.index:
                pairs.append((f"{fam}_{t} vs cached_{t}", f"{fam}_{t}", f"cached_{t}"))
    sizes = [f"cached_{L // 1000}k" for L in LENGTHS if f"cached_{L // 1000}k" in s.index]
    if len(sizes) > 1:
        pairs.append((f"{sizes[-1]} vs {sizes[0]} (does more context hurt?)", sizes[-1], sizes[0]))
    if pairs:
        tab = []
        for label, a, b in pairs:
            only_a, only_b, pv = score.mcnemar(df, a, b)
            tab.append(dict(comparison=label, only_first_right=only_a, only_second_right=only_b,
                            p_value=round(pv, 4), verdict="real difference" if pv < 0.05 else "could be luck"))
        t = pd.DataFrame(tab)
        p("## 1b. Are the differences real? (exact McNemar test on the same questions; p < 0.05 = unlikely to be luck)\n",
          "Compares which questions each side got right (TP or TN). Questions both got right or both got wrong carry no information.\n",
          md(t.set_index("comparison")))

    sized = df[df["size"].notna() & (df.family != "compressed")]
    if len(sized):
        p("## 2. Scale: each strategy at each context size\n")
        for metric, label in (("retention", "correct share of answerable questions"), ("f1", "F1"),
                              ("false_positive_rate", "made-up answers on unanswerable questions"),
                              ("p50_s", "median latency, seconds"), ("cost_per_query_usd", "cost per question, USD")):
            src = sized[sized.family != "full"] if metric in ("retention", "f1", "false_positive_rate") else sized
            t = src.groupby(["family", "size"]).apply(lambda g: score.metrics(g)[metric], include_groups=False).unstack()
            t.columns = [f"{int(c) // 1000}k" for c in t.columns]
            t = t.reindex([f for f in ("full", "cached", "rag", "hybrid") if f in t.index])
            p(f"### {label}\n", md(t.rename(index=experiments.LABEL), 4))

    full = df[(df.family == "cached") & df.answerable]
    if len(full):
        t = full.assign(correct=full.outcome == "TP").pivot_table(index="size", columns="bin", values="correct", aggfunc="mean")
        t.index = [f"{int(i) // 1000}k" for i in t.index]
        t.columns = [f"bin {int(c)}" for c in t.columns]
        p("## 3. Full context (cached run, every question): correct share by fact position (bin 0 = start of the context, bin 4 = end)\n",
          f"Each cell is about {len(full) // max(len(t.index) * len(t.columns), 1)} questions, so one question moves a cell by several points.\n",
          md(t))

    if rows:
        p(f"## 4. By question type at {std}\n",
          "H named · C named, with an outdated value elsewhere in the context · N named, with a look-alike sibling helper "
          "(fnSync) right next to it · L described, not named · U no answer exists.\n")
        rows4 = [e for e in [f"cached_{std}", f"rag_{std}", f"compressed10_{std}", f"compressed50_{std}", f"hybrid_{std}", "closed_book"] if e in s.index]
        parts = []
        for e in rows4:
            g = df[df.exp_id == e]
            r = {qt: (g[g.qtype == qt].outcome == "TP").mean() for qt in ("H", "C", "N", "L")}
            r["U: said NOT_FOUND"] = (g[g.qtype == "U"].outcome == "TN").mean()
            mm = score.metrics(g)
            r["C: picked outdated"], r["N: picked sibling"] = mm["contradiction_error_rate"], mm["near_miss_error_rate"]
            parts.append(pd.Series(r, name=e))
        p(md(pd.DataFrame(parts)))

    hy = df[df.family == "hybrid"]
    if len(hy) and "route" in hy:
        p("## 5. Hybrid: how often it fell back to full context\n",
          md(hy.groupby("exp_id").route.value_counts(normalize=True).unstack(fill_value=0)))

    if os.path.exists(GRID):
        g = pd.read_csv(GRID)
        p("## 6. RAG tuning (retrieval only, no answer calls): top 10 settings by Hit@k, then fewer characters\n",
          md(g.sort_values(["hit_at_k", "avg_context_chars"], ascending=[False, True]).head(10).set_index("chunking")))

    cols = ["reps", "n", "TP", "FP_wrong", "FP_halluc", "FN", "TN", "precision", "recall", "f1", "accuracy",
            "false_positive_rate", "wrong_answer_rate", "missed_rate", "contradiction_error_rate", "format_error_rate",
            "mean_s", "p50_s", "p95_s", "prompt_tokens", "cached_share", "cache_hit_rate",
            "cost_per_query_usd", "total_cost_usd", "cost_per_correct_usd"]
    p("## 7. Every experiment, every metric\n", md(s[cols], 4))
    return "\n".join(out)


def failures(path=RESULTS):
    """Every wrong, missed or made-up answer, grouped by experiment, with the question text (results/failures.md)."""
    import corpus
    df = score.load(path)
    q = {g["qid"]: g for g in corpus.load_gold()}
    bad = df[df.outcome.isin(["FP", "FN"]) & (df.exp_id != "closed_book")].copy() 
    kind = lambda r: ("picked the trap value" if str(r.picked_distractor).lower() == "true" else
                      "made-up answer" if r.outcome == "FP" and not r.answerable else
                      "unreadable reply" if str(r.format_error).lower() == "true" else
                      "wrong value" if r.outcome == "FP" else "missed (said NOT_FOUND)")
    bad["kind"] = bad.apply(kind, axis=1) if len(bad) else []
    out = ["# Failure notes\n", "Every answer that was wrong, missed or made up. Trap = the outdated value (C questions) "
           "or the look-alike sibling's value (N questions).\n", "## Count by experiment and kind\n"]
    if bad.empty:
        return "\n".join(out + ["No failures.\n"])
    out.append(md(bad.groupby(["exp_id", "kind"]).size().unstack(fill_value=0)))
    for e, g in bad.groupby("exp_id"):
        out.append(f"## {e} ({len(g)} failures)\n")
        t = pd.DataFrame(dict(qid=g.qid, type=g.qtype, position_bin=g["bin"].map(lambda b: "" if b != b else int(b)), kind=g.kind,
                              question=g.qid.map(lambda x: q.get(x, {}).get("question", "")),
                              expected=g.gold, got=g.raw.astype(str).str.replace("|", "/").str.slice(0, 60))).set_index("qid")
        out.append(md(t))
    return "\n".join(out)


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else RESULTS))
