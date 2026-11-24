"""charts.py - the figures for the report and slides, from results/results.csv -> results/charts/*.png
   (run.py calls this at the end; run it alone with:  python charts.py)"""
import os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import score, experiments
from config import *

STYLE = {"full": ("#2a78d6", "o"), "cached": ("#eb6834", "s"), "rag": ("#1baf7a", "^"),
         "compressed": ("#eda100", "D"), "hybrid": ("#e87ba4", "v")}
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3de"
OUT = "results/charts" + ("_mock" if MOCK else "")


def _style(ax, title, ylabel):
    ax.set_title(title, loc="left", fontsize=12, color=INK, pad=12)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.set_xlabel("context size (tokens)", color=MUTED)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def by_size(df, metric):
    rows = []
    for (fam, size, _), g in df[df["size"].notna()].groupby(["family", "size", "exp_id"]):
        m = score.metrics(g)
        rows.append(dict(family=fam, size=int(size), value=m[metric],
                         lo=m.get(metric + "_lo", float("nan")), hi=m.get(metric + "_hi", float("nan"))))
    return pd.DataFrame(rows)


def line_chart(df, metric, title, ylabel, fname, log=False, pct=False, skip=()):
    t = by_size(df[~df.family.isin(skip)], metric)
    if t.empty:
        return
    fig, ax = plt.subplots(figsize=(7.5, 5.0), dpi=200)
    ends = []                                            
    for fam, (color, marker) in STYLE.items():
        g = t[t.family == fam].sort_values("size")
        if g.empty:
            continue
        label = experiments.LABEL[fam] + (" (10% and 50%)" if fam == "compressed" else "")
        if g["lo"].notna().any():                        # 95% confidence interval
            ax.errorbar(g["size"] / 1000, g["value"], yerr=[(g["value"] - g["lo"]).clip(lower=0), (g["hi"] - g["value"]).clip(lower=0)], fmt="none",
                        ecolor=color, elinewidth=1.2, capsize=3, alpha=0.8)
        ax.plot(g["size"] / 1000, g["value"], color=color, marker=marker, markersize=8, linewidth=2,
                markeredgecolor="white", markeredgewidth=1.5, label=label,
                linestyle="none" if fam == "compressed" else "-")
        if fam != "compressed":
            ends.append((g.iloc[-1]["size"] / 1000, g.iloc[-1]["value"], experiments.LABEL[fam][2:]))
    if log:
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"${v:g}"))
    ylo, yhi = ax.get_ylim()
    groups = []                               
    for x, y, name in sorted(ends, key=lambda e: e[1]):
        pos = (np.log10(y) - np.log10(ylo)) / (np.log10(yhi) - np.log10(ylo)) if log and y > 0 else (y - ylo) / (yhi - ylo)
        if groups and abs(pos - groups[-1][3]) < 0.025:
            groups[-1][2].append(name)
        else:
            groups.append([x, y, [name], pos])
    h_pts = ax.get_window_extent().height * 72 / fig.dpi 
    last = -1e9
    for x, y, names, pos in groups:
        want = pos * h_pts
        at = max(want, last + 11)
        last = at
        ax.annotate(" = ".join(names) if len(names) > 1 else names[0], (x, y), xytext=(8, at - want),
                    textcoords="offset points", va="center", fontsize=8, color=INK)
    if pct:
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_xticks(sorted(t["size"].unique() / 1000))
    ax.set_xticklabels([f"{int(x)}k" for x in sorted(t["size"].unique() / 1000)])
    ax.set_xlim(left=0, right=max(t["size"]) / 1000 * 1.5)
    _style(ax, title, ylabel)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.45, -0.18))
    fig.tight_layout()
    fig.savefig(f"{OUT}/{fname}")
    plt.close(fig)


def position_heatmap(df):
    full = df[(df.family == "cached") & df.answerable] 
    if full.empty:
        return
    t = full.assign(c=full.outcome == "TP").pivot_table(index="size", columns="bin", values="c", aggfunc="mean")
    fig, ax = plt.subplots(figsize=(7.5, 3.2), dpi=200)
    im = ax.imshow(t.values, cmap="Blues", vmin=0, vmax=1, aspect="auto")
    ax.set_yticks(range(len(t.index)), [f"{int(i) // 1000}k" for i in t.index])
    ax.set_xticks(range(len(t.columns)), ["start", "", "middle", "", "end"][:len(t.columns)])
    for i in range(t.shape[0]):
        for j in range(t.shape[1]):
            v = t.values[i, j]
            ax.text(j, i, f"{v:.0%}", ha="center", va="center", fontsize=9, color="white" if v > 0.6 else INK)
    ax.set_title("Full context: correct answers by where the fact sits", loc="left", fontsize=12, color=INK, pad=12)
    ax.set_xlabel("position of the fact in the context", color=MUTED)
    ax.set_ylabel("context size", color=MUTED)
    ax.tick_params(colors=MUTED, length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.colorbar(im, ax=ax, format=matplotlib.ticker.PercentFormatter(1.0), shrink=0.8)
    fig.tight_layout()
    fig.savefig(f"{OUT}/4_position_heatmap.png")
    plt.close(fig)


def outcome_bars(df):
    std = df[(df["size"] == L_STD) | (df.exp_id == "closed_book")]
    if std.empty:
        return
    kinds = [("TP", "right answer", "#2a78d6"), ("TN", "correct NOT_FOUND", "#1baf7a"),
             ("FN", "missed (said NOT_FOUND)", "#eda100"), ("FP_wrong", "wrong value", "#eb6834"),
             ("FP_halluc", "made-up answer", "#6250d6")]
    order = [e for e in ["closed_book", f"full_{L_STD // 1000}k", f"cached_{L_STD // 1000}k", f"rag_{L_STD // 1000}k",
                         f"compressed10_{L_STD // 1000}k", f"compressed50_{L_STD // 1000}k", f"hybrid_{L_STD // 1000}k"]
             if e in set(std.exp_id)]
    m = {e: score.metrics(std[std.exp_id == e]) for e in order}
    fig, ax = plt.subplots(figsize=(7.5, 0.55 * len(order) + 1.6), dpi=200)
    for i, e in enumerate(order):
        left = 0
        for key, _, color in kinds:
            share = m[e][key] / m[e]["n"]
            ax.barh(i, share, left=left, color=color, edgecolor="white", linewidth=2, height=0.6)
            left += share
    nice = {"closed_book": "closed book", "full": "full context", "cached": "prompt caching", "rag": "RAG",
            "hybrid": "hybrid", "compressed10": "compression 10%", "compressed50": "compression 50%"}
    ax.set_yticks(range(len(order)), [nice.get(e.rsplit("_", 1)[0] if e != "closed_book" else e, e) for e in order])
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_title(f"What each strategy answered at {L_STD // 1000}k tokens", loc="left", fontsize=12, color=INK, pad=12)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=MUTED)
    ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in kinds], [l for _, l, _ in kinds],
              frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    fig.tight_layout()
    fig.savefig(f"{OUT}/5_outcomes_{L_STD // 1000}k.png")
    plt.close(fig)


def main(path=RESULTS):
    os.makedirs(OUT, exist_ok=True)
    df = score.load(path)
    df["family"] = df.exp_id.map(experiments.family)
    line_chart(df, "retention", "Correct answers as the context grows (bars: 95% confidence interval)",
               "correct share of answerable questions", "1_accuracy_vs_size.png", pct=True,
               skip=("full",))
    line_chart(df, "cost_per_query_usd", "Cost per question as the context grows", "USD per question (log scale)",
               "2_cost_vs_size.png", log=True)
    line_chart(df, "p50_s", "Latency as the context grows", "median seconds per question", "3_latency_vs_size.png")
    position_heatmap(df)
    outcome_bars(df)
    print("charts ->", OUT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else RESULTS)
