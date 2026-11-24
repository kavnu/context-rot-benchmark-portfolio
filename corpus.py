"""corpus.py - builds the 'file system' (KB folders) and the gold question set. Fully deterministic (SEED)."""
import re, os, json, glob, random
from config import *

DOC_DIR = f"{DATA_DIR}/lab07_docs" 
KB_DIR = f"{DATA_DIR}/kb{SUFFIX}"

MODULES = ["fs", "os", "path", "net", "http", "stream", "events", "timers", "url", "util", "zlib", "dns"]
PREFIX = ["pulse", "ledger", "quartz", "ember", "tundra", "mosaic", "cobalt", "saffron", "lattice", "harbor",
          "vortex", "juniper", "nimbus", "orchid", "prism", "relay", "summit", "thistle", "umber", "willow",
          "zenith", "beacon", "cinder", "drift", "fathom"]
SUFFIX = ["Gate", "Flush", "Seal", "Probe", "Merge", "Snap", "Trim", "Weave", "Latch", "Sweep"]
ADJ = ["amber", "brisk", "cedar", "dusky", "ember", "frosted", "gilded", "hollow", "ivory", "jade"]
NOUN = ["anchor", "beacon", "compass", "drum", "engine", "falcon", "gear", "harp", "kettle", "lantern"]

ATTRS = {
    "retries": ("It retries at most {v} times before throwing `{err}`.",
                "How many times does `{mod}.{fn}()` retry before it throws?",
                "How many times does the {desc} helper of the `{mod}` module retry before it throws?"),
    "timeout": ("The default timeout is {v} milliseconds.",
                "What is the default timeout, in milliseconds, of `{mod}.{fn}()`?",
                "What is the default timeout, in milliseconds, of the {desc} helper of the `{mod}` module?"),
    "queue":   ("Its internal queue holds at most {v} entries.",
                "How many entries can the internal queue of `{mod}.{fn}()` hold?",
                "How many entries can the internal queue of the {desc} helper of the `{mod}` module hold?"),
    "buffer":  ("The default buffer size is {v} bytes.",
                "What is the default buffer size, in bytes, of `{mod}.{fn}()`?",
                "What is the default buffer size, in bytes, of the {desc} helper of the `{mod}` module?"),
    "depth":   ("The maximum nesting depth is {v}.",
                "What is the maximum nesting depth of `{mod}.{fn}()`?",
                "What is the maximum nesting depth of the {desc} helper of the `{mod}` module?"),
    "poll":    ("The default polling interval is {v} milliseconds.",
                "What is the default polling interval, in milliseconds, of `{mod}.{fn}()`?",
                "What is the default polling interval, in milliseconds, of the {desc} helper of the `{mod}` module?"),
}

OLD = {"retries": "retried at most {v} times", "timeout": "had a default timeout of {v} milliseconds",
       "queue": "had an internal queue of at most {v} entries", "buffer": "used a default buffer size of {v} bytes",
       "depth": "allowed a maximum nesting depth of {v}", "poll": "polled every {v} milliseconds by default"}
NEAR_TEXT = ("### `{mod}.{fn}Sync([options])`\n\nAdded in: v{ver}.{minor}.0\n\n"
             "`{mod}.{fn}Sync()` is the synchronous version of `{mod}.{fn}()`. {sent}")
CONTRA_TEXT = ("Migration note: before v{ver}.0, `{mod}.{fn}()` {old}. That older behaviour was replaced; "
               "the current value is given in the `{mod}.{fn}()` section.")


def clean(text):
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL).strip()


def load_docs():
    files = sorted(glob.glob(f"{DOC_DIR}/*.md"))
    assert files, f"no docs in {DOC_DIR}/: copy lab 7's Node.js .md files there, or run  python fetch_docs.py"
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

def make_facts_and_gold():
    rnd = random.Random(SEED)
    raw_text = "\n".join(t for _, t in load_docs())
    combos = [p + s for p in PREFIX for s in SUFFIX]
    combos = [c for c in combos if c not in raw_text]  
    descs = [f"{a} {n}" for a in ADJ for n in NOUN if f"{a} {n} helper" not in raw_text]
    rnd.shuffle(combos); rnd.shuffle(descs)
    kinds = list(ATTRS)
    values = rnd.sample(range(101, 9900), N_FACTS) 
    facts = []
    for i in range(N_FACTS):
        kind = kinds[i % len(kinds)]
        facts.append(dict(id=f"F{i+1:02d}", mod=rnd.choice(MODULES), fn=combos[i], desc=descs[i], kind=kind,
                          value=str(values[i])))
    by_kind = sorted(facts, key=lambda f: kinds.index(f["kind"]))
    order = [None] * N_FACTS
    for j, f in enumerate(by_kind):
        order[(j % 5) * (N_FACTS // 5) + j // 5] = f 
    for rank, f in enumerate(order):
        f["depth"] = round(0.02 + 0.96 * rank / (N_FACTS - 1), 4)
        f["bin"] = next(b for b in range(5) if DEPTH_BINS[b] <= f["depth"] < DEPTH_BINS[b + 1] + (1e-9 if b == 4 else 0))
        sent, _, _ = ATTRS[f["kind"]]
        err = "ERR_" + re.sub(r"(?<!^)(?=[A-Z])", "_", f["fn"]).upper()
        f["text"] = (f"### `{f['mod']}.{f['fn']}([options])`\n\nAdded in: v{rnd.randint(18, 24)}.{rnd.randint(1, 9)}.0\n\n"
                     f"`{f['mod']}.{f['fn']}()` is the {f['desc']} helper. " + sent.format(v=f["value"], err=err))
    facts.sort(key=lambda f: f["depth"])

    contra_ids = {f["id"] for b in range(5) for f in [x for x in facts if x["bin"] == b][:N_CONTRA // 5]}
    taken = set(values)
    distractors = []
    for f in facts:
        if f["id"] not in contra_ids:
            continue
        old_v = next(v for v in rnd.sample(range(101, 9900), 50) if v not in taken)
        taken.add(old_v)
        f["old_value"] = str(old_v)
        ver = int(re.search(r"Added in: v(\d+)", f["text"]).group(1))
        d = (f["depth"] + 0.5) % 1.0
        distractors.append(dict(id="D" + f["id"], depth=round(min(max(d, 0.02), 0.98), 4),
                                text=CONTRA_TEXT.format(ver=ver, mod=f["mod"], fn=f["fn"], old=OLD[f["kind"]].format(v=old_v))))

    near_ids = {f["id"] for b in range(5) for f in [x for x in facts if x["bin"] == b and x["id"] not in contra_ids][:N_NEAR // 5]}
    for f in facts:
        if f["id"] not in near_ids:
            continue
        v = next(v for v in rnd.sample(range(101, 9900), 50) if v not in taken)
        taken.add(v)
        f["near_value"] = str(v)
        err = "ERR_" + re.sub(r"(?<!^)(?=[A-Z])", "_", f["fn"] + "Sync").upper()
        d = f["depth"] + 0.03 if f["depth"] + 0.03 <= 0.98 else f["depth"] - 0.03
        distractors.append(dict(id="N" + f["id"], depth=round(d, 4), text=NEAR_TEXT.format(
            mod=f["mod"], fn=f["fn"], ver=rnd.randint(18, 24), minor=rnd.randint(1, 9),
            sent=ATTRS[f["kind"]][0].format(v=v, err=err))))
    gold = []
    for f in facts:                 
        qt = "C" if f["id"] in contra_ids else ("N" if f["id"] in near_ids else "H")
        gold.append(dict(qtype=qt, fact_id=f["id"], question=ATTRS[f["kind"]][1].format(**f), gold=f["value"],
                         distractor=f.get("old_value") or f.get("near_value")))
    plain = [f for f in facts if f["id"] not in contra_ids | near_ids]
    for b in range(5):                                         
        pool = [f for f in plain if f["bin"] == b]
        for f in rnd.sample(pool, N_NAMEFREE // 5):
            gold.append(dict(qtype="L", fact_id=f["id"], question=ATTRS[f["kind"]][2].format(**f), gold=f["value"],
                             distractor=None))
    used = {f["fn"] for f in facts}
    free_desc = [d for d in descs[N_FACTS:]]
    for i in range(N_UNANSWERABLE):                        
        base = facts[(i * N_FACTS) // N_UNANSWERABLE]
        pre = next(p for p in PREFIX if base["fn"].startswith(p))
        fn = next(pre + s for s in SUFFIX if pre + s not in used and pre + s not in raw_text)
        used.add(fn)
        u = dict(mod=rnd.choice(MODULES), fn=fn, desc=free_desc[i])
        gold.append(dict(qtype="U", fact_id=None, question=ATTRS[base["kind"]][1].format(**u), gold="NOT_FOUND",
                         distractor=None, fn=fn))
    rnd.shuffle(gold)
    for n, g in enumerate(gold, 1):
        g["qid"] = f"{g['qtype']}{n:03d}"
        g["answerable"] = g["qtype"] != "U"
        f = next((x for x in facts if x["id"] == g["fact_id"]), None)
        g["bin"], g["depth_target"] = (f["bin"], f["depth"]) if f else (None, None)
        if f:
            g["fn"] = f["fn"]
    return facts, distractors, gold


def build_kb(target_tokens, facts, seed=SEED, cpt=None):
    """Returns [(filename, text)] in prompt order. Total size ~= target_tokens * chars_per_token.
    `facts` = everything to plant at its depth (the real facts AND the outdated contradiction sentences)."""
    cpt = cpt or chars_per_token()
    docs = load_docs()
    random.Random(seed).shuffle(docs)
    fact_chars = sum(len(f["text"]) + 2 for f in facts)
    if target_tokens is None:  
        budget = float("inf")
    else:
        budget = int(target_tokens * cpt) - fact_chars - 90 * (target_tokens // 6000 + 2)
    parts, used = [], 0
    for stem, text in docs:   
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
            if used + len(s) > budget: 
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


def build_all(cpt=None):
    cpt = cpt or chars_per_token()
    os.makedirs(KB_DIR, exist_ok=True)
    facts, distractors, gold = make_facts_and_gold()
    json.dump(facts, open(f"{KB_DIR}/facts.json", "w"), indent=1)
    with open(f"{KB_DIR}/gold.jsonl", "w") as fh:
        for g in gold:
            fh.write(json.dumps(g) + "\n")
    manifest = {"chars_per_token": cpt}
    for L in LENGTHS:
        files = build_kb(L, facts + distractors, cpt=cpt)
        d = f"{KB_DIR}/kb_{L // 1000}k"
        os.makedirs(d, exist_ok=True)
        for old in glob.glob(f"{d}/*.md"):
            os.remove(old)
        for name, text in files:
            open(f"{d}/{name}", "w", encoding="utf-8").write(text)
        ad = actual_depths(files, facts)
        manifest[f"kb_{L // 1000}k"] = dict(files=len(files), chars=len(render(files)),
                                            est_tokens=int(len(render(files)) / cpt),
                                            max_depth_error=round(max(abs(ad[f["id"]] - f["depth"]) for f in facts), 3))
    json.dump(manifest, open(f"{KB_DIR}/manifest.json", "w"), indent=1)
    return manifest


def corpus_ready():
    """True if the corpus exists and was built with the current chars-per-token value."""
    p = f"{KB_DIR}/manifest.json"
    return os.path.exists(p) and abs(json.load(open(p)).get("chars_per_token", 0) - chars_per_token()) < 1e-9


def load_gold():
    return [json.loads(l) for l in open(f"{KB_DIR}/gold.jsonl")]


def load_facts():
    return json.load(open(f"{KB_DIR}/facts.json"))


def load_kb(L=L_STD):
    d = f"{KB_DIR}/kb_{L}" if isinstance(L, str) else f"{KB_DIR}/kb_{L // 1000}k"
    files = [(os.path.basename(p), open(p, encoding="utf-8").read()) for p in sorted(glob.glob(f"{d}/*.md"))]
    assert files, f"{d}/ is empty: run  python corpus.py"
    return files


if __name__ == "__main__":
    import sys
    print(json.dumps(build_all(), indent=1))
