"""llm.py - the ONLY file that talks to the network. Real mode = OpenRouter, MOCK=1 = offline fake."""
import os, re, time, json, hashlib, zlib, threading
import numpy as np
from config import *

COUNTERS = {"rerank_calls": 0, "embed_tokens": 0, "retries": 0}
_LOCK = threading.Lock()  
def est_tokens(text):
    return int(len(text) / chars_per_token())


class FatalAPIError(RuntimeError):
    """A request that will never succeed by retrying (bad key, no credits, bad model name...). Stops the run."""


_FATAL_HINT = {400: "bad request (check MODEL / payload in config.py)",
               401: "the API key is missing or wrong (check OPENROUTER_API_KEY in .env)",
               402: "this OpenRouter account is out of credits",
               403: "the key is not allowed to use this model / provider",
               404: "model or endpoint not found (check MODEL / EMBED_MODEL / RERANK_MODEL in config.py)"}


def _post_once(requests, url, headers, payload, deadline):
    """One POST with a HARD wall-clock limit. requests' own timeout only limits each silent gap, and OpenRouter
    sends keep-alive bytes while it waits, so a stuck call could otherwise hang for hours. The call runs in a
    background thread; if it is not back within `deadline` seconds we stop waiting and retry."""
    box = {}

    def work():
        try:
            box["r"] = requests.post(url, headers=headers, json=payload, timeout=(20, deadline))
        except Exception as e:
            box["e"] = e
    t = threading.Thread(target=work, daemon=True)
    t.start()
    t.join(deadline)
    if t.is_alive():
        raise TimeoutError(f"no complete answer after {deadline:.0f} s")
    if "e" in box:
        raise box["e"]
    return box["r"]


def post(path, payload, tries=4, deadline=120):
    """POST with retries for temporary errors only (timeouts, 429, 5xx). Other errors stop at once, so a wrong
    key or an empty account does not burn four retries per question. Each try gives up after `deadline` seconds."""
    import requests
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key or key.startswith("sk-or-..."):
        raise FatalAPIError("OPENROUTER_API_KEY is not set: copy .env.example to .env and paste your key")
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    for i in range(tries):
        try:
            r = _post_once(requests, BASE_URL + path, headers, payload, deadline)
            if r.status_code in _FATAL_HINT:
                raise FatalAPIError(f"HTTP {r.status_code} on {path}: {_FATAL_HINT[r.status_code]} | {r.text[:300]}")
            if r.status_code in (408, 429, 500, 502, 503, 504, 529):
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:200]}")
            r.raise_for_status()
            data = r.json()
            if isinstance(data, dict) and data.get("error"): 
                raise RuntimeError(f"API error on {path}: {str(data['error'])[:300]}")
            return data
        except FatalAPIError:
            raise
        except Exception as e:
            with _LOCK:
                COUNTERS["retries"] += 1
            print(f"   retry {i + 1}/{tries - 1} on {path}: {str(e)[:150]}" if i < tries - 1 else f"   giving up on {path}: {str(e)[:150]}")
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
    data = post("/chat/completions", payload, deadline=90 + max_tokens / 30) 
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
        with _LOCK:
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
    with _LOCK:
        if key in _rr:
            return [tuple(x) for x in _rr[key]["order"]], _rr[key]["secs"]
        COUNTERS["rerank_calls"] += 1 
    t0 = time.time()
    if MOCK:
        q = set(re.findall(r"[a-z0-9_]+", query.lower()))
        sc = [len(q & set(re.findall(r"[a-z0-9_]+", d.lower()))) for d in docs]
        order, secs = sorted(enumerate(sc), key=lambda x: -x[1])[:top_n], 0.05
    else:
        data = post("/rerank", {"model": RERANK_MODEL, "query": query, "documents": docs, "top_n": top_n})
        order, secs = [(r["index"], r["relevance_score"]) for r in data["results"]], time.time() - t0
    with _LOCK:
        _rr[key] = {"order": order, "secs": secs}
        os.makedirs(os.path.dirname(_rr_path), exist_ok=True)
        json.dump(_rr, open(_rr_path, "w"))
    return order, secs


def _hash_vec(text, dim=512):
    v = np.zeros(dim, dtype="float32")
    for tok in re.findall(r"[a-z0-9_]+", text.lower()):
        v[zlib.crc32(tok.encode()) % dim] += 1.0
    return v


_mock_cache = {} 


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
        if _mock_cache.get(key, 0) > time.time(): 
            cached, written = n, 0
        else:
            written = n - cached  
        _mock_cache[key] = time.time() + life
    m = re.search(r"Condense the document below to about (\d+)%.*?<document>\n(.*)\n</document>", full, re.S)
    if m:                                             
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
    """A perfect reader: finds the fact section the question is about, returns the number in its fact sentence."""
    m = re.search(r"`(\w+\.\w+)\(\)`", question)
    if m:
        sec = re.search(r"### `" + re.escape(m.group(1)) + r"\(.*?\n\n(.*?)(?:\n\n###|\n\n<|\Z)", context, re.S)
    else:
        d = re.search(r"the (\w+ \w+) helper", question)
        sec = re.search(r"is the " + re.escape(d.group(1)) + r" helper\.(.*?)(?:\n\n|\Z)", context, re.S) if d else None
    if not sec:
        return "NOT_FOUND"
    body = sec.group(0)
    body = body[body.find("helper.") + 7:] if "helper." in body else body
    n = re.search(r"\b(\d{3,4})\b", body)
    return n.group(1) if n else "NOT_FOUND"
