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


def build_messages(docs, question, ttl=None, nonce=""):
    """instructions | documents <cache breakpoint> | question. Stable part first, so the cache can hit.
    `nonce` gives every experiment its own cache entry (no experiment can ride on another's cache)."""
    cc = llm.cache_control(ttl)
    return [{"role": "system", "content": f"[run:{nonce}]\n" + SYSTEM},
            {"role": "user", "content": [blk(f"<documents>\n{docs}\n</documents>", cc), blk(f"Question: {question}")]}]


def row_from(res, q, **extra):
    keep = ("prompt_tokens", "completion_tokens", "reasoning_tokens", "cached_tokens", "cache_write_tokens",
            "cost_computed", "cost_reported")
    return dict(raw=res["text"], latency_s=round(res["latency_s"], 3), **{k: res[k] for k in keep}, **extra)

def closed_book(q, p, nonce):
    res = llm.chat([{"role": "system", "content": f"[run:{nonce}]\n" + SYSTEM},
                    {"role": "user", "content": f"Question: {q['question']}"}])
    return row_from(res, q)


def full(q, p, nonce):
    """p: L (tokens) | text (override, used by compression), ttl"""
    docs = p["text"] if "text" in p else kb_text(p.get("L", L_STD))
    res = llm.chat(build_messages(docs, q["question"], p.get("ttl"), nonce),
                   ttl=p.get("ttl"), session_id=nonce)
    return row_from(res, q)


def rag_answer(q, p, nonce):
    """p: k, chunking, method, rerank, L"""
    idx = rag.get_index(p.get("L", L_STD), p["chunking"])
    sent, cands, t_ret = rag.retrieve(idx, q["question"], p["method"], p["rerank"], p["k"])
    docs = "\n\n".join(f'<doc source="{c["id"]}">\n{c["content"]}\n</doc>' for c in sent)
    res = llm.chat(build_messages(docs, q["question"], None, nonce))
    f = fact_of(q)
    res["latency_s"] += t_ret
    return row_from(res, q, t_retrieve_s=round(t_ret, 3), n_chunks=len(sent),
                    gold_rank=rag.gold_rank(sent, f) if f else None,
                    gold_rank_cand=rag.gold_rank(cands, f) if f else None)


def compressed(q, p, nonce):
    """p: method ('summary'|'sample'), ratio, L"""
    text, info = compress.compress_kb(p["method"], p["ratio"], p.get("L", L_STD))
    return full(q, dict(text=text), nonce) | dict(achieved_ratio=info["achieved_ratio"])


def hybrid(q, p, nonce):
    """RAG first. If the model says NOT_FOUND, ask again with the whole KB of the same size (cached, 5m)."""
    a = rag_answer(q, p, nonce)
    if not p.get("fallback", True) or not a["raw"].strip().upper().endswith("NOT_FOUND"):
        return a | dict(route="rag")
    b = full(q, dict(L=p.get("L", L_STD), ttl="5m"), nonce + "-fb")
    out = dict(a)
    for k in ("latency_s", "prompt_tokens", "completion_tokens", "reasoning_tokens", "cached_tokens",
              "cache_write_tokens", "cost_computed"):
        out[k] = round(a[k] + b[k], 6)
    out["cost_reported"] = None
    return out | dict(raw=b["raw"], route="fallback", rag_raw=a["raw"])


STRATEGIES = dict(closed_book=closed_book, full=full, rag=rag_answer, compressed=compressed, hybrid=hybrid)
