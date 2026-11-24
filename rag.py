"""rag.py - chunking, dense search, BM25, reciprocal-rank fusion, reranking. One Index per (KB, chunking)."""
import re, os, math, time, pickle, hashlib
from collections import Counter
import numpy as np
import llm
from config import *
from chunker import chunk_markdown  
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
    if rerank:                                          
        order, rsecs = llm.rerank(query, [c["content"] for c in cands], top_n=max(RERANK_TOP_N, k))
        sent, secs = [cands[i] for i, _ in order][:k], secs + rsecs
    else:
        sent = cands[:k]
    return sent, cands, secs


def gold_rank(chunks, fact):
    """1-based rank of the first chunk holding the planted fact sentence (function name AND value), else None."""
    for r, c in enumerate(chunks, 1):
        if f"{fact['fn']}()` is the" in c["content"] and re.search(rf"\b{fact['value']}\b", c["content"]):
            return r
    return None
