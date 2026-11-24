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
            return "FN" 
        return "TP" if parsed == gold else "FP" 
    return "TN" if abstained else "FP"


def wilson(k, n, z=1.96):
    """95% confidence interval for a share k/n (Wilson score interval; behaves well near 0% and 100%)."""
    if not n:
        return float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def mcnemar(df, exp_a, exp_b):
    """Is strategy B really better or worse than A on the SAME questions? Exact McNemar test on 'answered correctly'
    (TP or TN). Returns (only_a_right, only_b_right, p_value). p < 0.05 = the difference is unlikely to be luck."""
    from math import comb
    ok = lambda e: df[df.exp_id == e].assign(ok=lambda d: d.outcome.isin(["TP", "TN"])).groupby(["qid", "rep"]).ok.first()
    a, b = ok(exp_a), ok(exp_b)
    both = a.index.intersection(b.index)
    a, b = a[both], b[both]
    only_a, only_b = int((a & ~b).sum()), int((~a & b).sum())
    n = only_a + only_b
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(only_a, only_b) + 1)) / 2 ** n) if n else 1.0
    return only_a, only_b, p


def _div(a, b):
    return a / b if b else float("nan")


def metrics(df):
    """df = rows of ONE experiment (columns: outcome, answerable, latency_s, prompt_tokens, cost_computed, ...).

    Two kinds of false positive are kept apart, because they mean different things in the report:
      FP_wrong   = the answer exists, the model gave a WRONG value (or an unreadable reply)
      FP_halluc  = the answer does NOT exist (U question), the model made one up instead of NOT_FOUND
    false_positive_rate = FP_halluc / (FP_halluc + TN)  -> share of unanswerable questions it answered anyway
    wrong_answer_rate   = FP_wrong / answerable         -> share of answerable questions answered wrongly
    """
    c = df["outcome"].value_counts()
    tp, fp, fn, tn = (int(c.get(k, 0)) for k in ("TP", "FP", "FN", "TN"))
    ans_mask = df["answerable"].astype(bool)
    fp_wrong = int(((df["outcome"] == "FP") & ans_mask).sum())
    fp_halluc = fp - fp_wrong
    n, ans = len(df), int(ans_mask.sum())
    unans = n - ans
    prec, rec = _div(tp, tp + fp), _div(tp, tp + fn)
    cost = df["cost_computed"].fillna(0)
    contra = df[df["qtype"] == "C"] if "qtype" in df else df.iloc[:0]
    picked = int(contra["picked_distractor"].astype(str).str.lower().eq("true").sum()) if len(contra) else 0
    near = df[df["qtype"] == "N"] if "qtype" in df else df.iloc[:0]
    near_picked = int(near["picked_distractor"].astype(str).str.lower().eq("true").sum()) if len(near) else 0
    return dict(n=n, TP=tp, FP=fp, FN=fn, TN=tn, FP_wrong=fp_wrong, FP_halluc=fp_halluc,
                accuracy=_div(tp + tn, n), precision=prec, recall=rec,
                f1=2 * prec * rec / (prec + rec) if prec == prec and rec == rec and prec + rec else float("nan"),
                retention=_div(tp, ans),                                         
                retention_lo=wilson(tp, ans)[0], retention_hi=wilson(tp, ans)[1], 
                false_positive_rate=_div(fp_halluc, unans),                     
                wrong_answer_rate=_div(fp_wrong, ans),
                missed_rate=_div(fn, ans),                               
                contradiction_error_rate=_div(picked, len(contra)),  
                near_miss_error_rate=_div(near_picked, len(near)), 
                false_answer_rate=_div(fp, n), format_error_rate=float(df["format_error"].astype(str).str.lower().eq("true").mean()),
                mean_s=df["latency_s"].mean(), p50_s=df["latency_s"].median(), p95_s=df["latency_s"].quantile(0.95),
                prompt_tokens=df["prompt_tokens"].mean(), completion_tokens=df["completion_tokens"].mean(),
                cached_share=(df["cached_tokens"].sum() / max(df["prompt_tokens"].sum(), 1)),
                cache_hit_rate=float((df["cached_tokens"].fillna(0) > 0).mean()), 
                cost_per_query_usd=cost.mean(), total_cost_usd=cost.sum(),
                cost_per_correct_usd=_div(cost.sum(), tp))


HEADLINE = ["n", "retention", "retention_lo", "retention_hi", "TP", "FP_wrong", "FP_halluc", "FN", "TN", "precision", "recall", "f1", "false_positive_rate",
            "wrong_answer_rate", "contradiction_error_rate", "near_miss_error_rate", "p50_s", "p95_s", "cache_hit_rate", "prompt_tokens",
            "cost_per_query_usd", "cost_per_correct_usd"]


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


if __name__ == "__main__":
    df = load(sys.argv[1] if len(sys.argv) > 1 else RESULTS)
    pd.set_option("display.width", 200)
    print(summary(df)[HEADLINE].round(3).to_string())
