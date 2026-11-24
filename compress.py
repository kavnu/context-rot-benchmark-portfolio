"""compress.py - shrink a KB to 10% / 50% of its length with an LLM summary (one call per KB file, paid once)."""
import os, json, random, re, hashlib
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
    files = load_kb(kb_L)
    kb_hash = hashlib.sha1("".join(t for _, t in files).encode()).hexdigest()[:12]
    if os.path.exists(path + ".txt"):
        info = json.load(open(path + ".json"))
        if info.get("kb_hash") in (None, kb_hash):
            return open(path + ".txt", encoding="utf-8").read(), info
        print(f"   {path}: the KB changed since this summary was made (corpus rebuilt?) -> summarising again")
        prev_cost = info.get("one_time_cost_usd", 0)
    else:
        prev_cost = 0.0
    out, cost = [], 0.0
    for i, (name, text) in enumerate(files, 1):
        if method == "summary":
            print(f"   summarising {name} to {int(ratio * 100)}% ({i}/{len(files)}), up to a few minutes each...", flush=True)
            r = llm.chat([{"role": "user", "content": PROMPT.format(pct=int(ratio * 100), text=text)}],
                         max_tokens=int(llm.est_tokens(text) * ratio * 1.6) + 100)
            out.append(f'<doc source="{name}">\n{r["text"].strip()}\n</doc>')
            cost += r["cost_computed"]
    comp = "\n\n".join(out)
    orig = sum(len(t) for _, t in files)
    info = dict(method=method, target_ratio=ratio, achieved_ratio=round(len(comp) / orig, 3),
                one_time_cost_usd=round(cost + prev_cost, 4), kb_hash=kb_hash) 
    open(path + ".txt", "w", encoding="utf-8").write(comp)
    json.dump(info, open(path + ".json", "w"))
    return comp, info


def fact_survival(comp_text, facts):
    """Share of planted facts still readable: the value appears within 300 characters after the function name."""
    ok = 0
    for f in facts:
        ok += any(f["value"] in comp_text[m.end():m.end() + 300] for m in re.finditer(re.escape(f["fn"]), comp_text))
    return ok / len(facts)
