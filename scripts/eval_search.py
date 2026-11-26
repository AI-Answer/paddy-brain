# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2,<3", "fastembed", "numpy"]
# ///
"""Compare search methods on realistic questions.

Methods
  keyword      BM25 over all chunks (what mcp/server.py does today)
  embedding    local embedding model (bge-small) over all chunks, cosine similarity
  hybrid       both rankings merged with reciprocal rank fusion (RRF)
  hybrid+      hybrid on a cleaned index: raw student chat logs dropped, brain sections embedded in
               small pieces (score = best piece), brain results boosted

Usage: uv run --script scripts/eval_search.py [--k 5]        full method comparison
       uv run --script scripts/eval_search.py --shipped      quick check of the search the server ships
Writes build/eval/results.json (top-k per method per query) and build/eval/judge.md (deduplicated
snippets, method labels hidden, for blind relevance judging). Embeddings cached in build/.cache/.
"""
import hashlib, importlib.util, json, os, random, re, sys, time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = int(sys.argv[sys.argv.index("--k") + 1]) if "--k" in sys.argv else 5

spec = importlib.util.spec_from_file_location("srv", os.path.join(ROOT, "mcp", "server.py"))
srv = importlib.util.module_from_spec(spec); spec.loader.exec_module(srv)

# Realistic questions, worded the way a creator asks, not in Paddy's vocabulary.
# gold = topic files a good answer should come from (used for the automatic brain@k metric).
QUERIES = [
    ("people leave my video in the first minute", ["intros", "retention"]),
    ("feeling burned out and unmotivated about my channel", ["ai-and-workflow"]),
    ("my videos get impressions but nobody clicks", ["packaging", "titles", "thumbnails", "diagnosis"]),
    ("hook", ["intros"]),
    ("how do I come up with video ideas", ["ideas"]),
    ("what should I put on my thumbnail", ["thumbnails"]),
    ("should I make shorts", ["channel-strategy", "algorithm-and-audience"]),
    ("my channel views are dropping", ["diagnosis", "algorithm-and-audience"]),
    ("how often should I upload", ["channel-strategy"]),
    ("is it ok to copy another creator's thumbnail idea", ["thumbnails", "ideas"]),
    ("how do I know if a video idea is good before I make it", ["ideas", "packaging"]),
    ("my new video is doing worse than usual, should I change the thumbnail", ["testing", "diagnosis"]),
    ("how long should my videos be", ["channel-strategy", "retention"]),
    ("I want to change the topic of my channel", ["channel-strategy"]),
    ("how do I get brand deals", ["business"]),
    ("should I use ChatGPT to write my scripts", ["ai-and-workflow", "retention"]),
    ("how do I get people to watch until the end", ["retention"]),
    ("how do I write a better title", ["titles"]),
    ("do subscribers still matter", ["algorithm-and-audience"]),
    ("how do I figure out who my viewers are", ["algorithm-and-audience"]),
    ("the middle of my video feels boring", ["retention"]),
    ("should my face be in the thumbnail", ["thumbnails"]),
    ("how do I sell my course from my videos", ["business"]),
    ("a competitor's video went viral, can I make the same one", ["ideas"]),
]

# Held out: written after the topic files' "Use for" lines, to check routing without tuning to the test.
HELD_OUT = [
    ("nobody watches past the opening", ["intros"]),
    ("what do I do when a video tanks", ["diagnosis", "testing"]),
    ("ideas for my next upload", ["ideas"]),
    ("how to make thumbnails people click", ["thumbnails", "packaging"]),
    ("is my title too long", ["titles"]),
    ("how many times a week should I post", ["channel-strategy"]),
    ("how much money should I ask a sponsor for", ["business"]),
    ("my audience gets bored halfway through", ["retention"]),
    ("should I swap the thumbnail on an old video", ["testing"]),
    ("can AI help me make my videos", ["ai-and-workflow"]),
    ("how does the youtube algorithm work", ["algorithm-and-audience"]),
    ("my channel is stuck at the same views", ["channel-strategy", "diagnosis"]),
]


def shipped(k=5):
    """Score the search the server actually ships: right topic file in top k, and as the top result."""
    import time as _t
    ix = srv.Index()
    while ix.model is None and ix.semantic_error is None:
        _t.sleep(0.2)
    kinds = {"brain", "transcript", "chat", "page"}
    for name, qs in (("original 24", QUERIES), ("held-out 12", HELD_OUT)):
        top_k = top_1 = 0
        for q, gold in qs:
            res = ix.search(q, kinds, k)
            ok = [c[0].startswith(tuple(f"brain/topics/{g}#" for g in gold)) for c in res]
            top_k += any(ok); top_1 += bool(ok and ok[0])
        print(f"shipped search, {name}: right topic in top {k} {top_k}/{len(qs)}, as top result {top_1}/{len(qs)}")


RAW_LOG = re.compile(r"(?m)^(\d{2}:\d{2}:\d{2}\s|20\d\d-\d\d-\d\d \d\d:\d\d)")


def clean_chunks(chunks):
    out = []
    for cite, kind, title, text in chunks:
        if kind == "chat":
            m = RAW_LOG.search(text)
            if m:
                text = text[: m.start()].strip()
            if len(text.split()) < 8:
                continue
        out.append((cite, kind, title, text))
    return out


def brain_pieces(chunks, max_words=110):
    """Split brain sections into small pieces at list items / paragraphs. Returns [(parent_index, text)]."""
    pieces = []
    for i, (cite, kind, title, text) in enumerate(chunks):
        if kind != "brain":
            pieces.append((i, title + "\n" + text)); continue
        head = text.splitlines()[0]
        units = [u for u in re.split(r"\n(?=\s*(?:[-*] |\d+\. |\*\*|\n))", text) if u.strip()]
        buf = ""
        for u in units:
            if buf and len((buf + u).split()) > max_words:
                pieces.append((i, head + "\n" + buf)); buf = ""
            buf += "\n" + u
        if buf.strip():
            pieces.append((i, head + "\n" + buf))
    return pieces


class Embedder:
    def __init__(self):
        from fastembed import TextEmbedding
        self.model = TextEmbedding("BAAI/bge-small-en-v1.5")
        os.makedirs(os.path.join(ROOT, "build", ".cache"), exist_ok=True)
        self.path = os.path.join(ROOT, "build", ".cache", "emb-bge-small.npz")
        self.cache = dict(np.load(self.path)) if os.path.exists(self.path) else {}

    def docs(self, texts):
        keys = [hashlib.sha1(t.encode()).hexdigest() for t in texts]
        todo = [(k, t) for k, t in zip(keys, texts) if k not in self.cache]
        if todo:
            t0 = time.time()
            for (k, _), v in zip(todo, self.model.embed([t for _, t in todo], batch_size=32)):
                self.cache[k] = np.asarray(v, dtype=np.float32)
            np.savez(self.path, **self.cache)
            print(f"embedded {len(todo)} new texts in {time.time() - t0:.0f}s", flush=True)
        return np.stack([self.cache[k] for k in keys])

    def query(self, q):
        return np.asarray(list(self.model.query_embed([q]))[0], dtype=np.float32)


def bm25_rank(index, q, n):
    qt = srv.tokens(q); N = len(index.chunks); scores = np.zeros(N)
    for i in range(N):
        tf, L = index.tf[i], len(index.toks[i])
        for t in qt:
            if t in tf:
                idf = np.log(1 + (N - index.df[t] + 0.5) / (index.df[t] + 0.5))
                scores[i] += idf * tf[t] * 2.2 / (tf[t] + 1.2 * (0.25 + 0.75 * L / index.avg))
        if index.chunks[i][1] == "brain":
            scores[i] *= 1.3
    return [int(i) for i in np.argsort(-scores)[:n] if scores[i] > 0]


def rrf(rankings, n, weights=None, k=60):
    s = {}
    for r_i, ranking in enumerate(rankings):
        w = (weights or [1] * len(rankings))[r_i]
        for pos, idx in enumerate(ranking):
            s[idx] = s.get(idx, 0) + w / (k + pos + 1)
    return [i for i, _ in sorted(s.items(), key=lambda x: -x[1])[:n]]


def main():
    emb = Embedder()
    base = srv.build_chunks()
    idx_base = srv.Index(); idx_base.chunks = base  # Index() already built from build_chunks()
    clean = clean_chunks(base)
    idx_clean = srv.Index.__new__(srv.Index)
    idx_clean.chunks = clean
    idx_clean.toks = [srv.tokens(c[2] + " " + c[3]) for c in clean]
    from collections import Counter
    idx_clean.df = Counter(t for ts in idx_clean.toks for t in set(ts))
    idx_clean.avg = sum(map(len, idx_clean.toks)) / len(idx_clean.toks)
    idx_clean.tf = [Counter(ts) for ts in idx_clean.toks]
    print(f"chunks: base {len(base)}, clean {len(clean)}", flush=True)

    E_base = emb.docs([c[2] + "\n" + c[3] for c in base])
    pieces = brain_pieces(clean)
    E_pieces = emb.docs([t for _, t in pieces])
    parent = np.array([p for p, _ in pieces])
    is_brain = np.array([c[1] == "brain" for c in clean])
    print(f"brain pieces + others: {len(pieces)}", flush=True)

    deep = 50
    results = {}
    timings = {}
    for q, gold in QUERIES:
        qv = emb.query(q)
        t0 = time.time(); r_kw = bm25_rank(idx_base, q, deep); timings.setdefault("keyword", []).append(time.time() - t0)
        t0 = time.time(); r_em = [int(i) for i in np.argsort(-(E_base @ qv))[:deep]]; timings.setdefault("embedding", []).append(time.time() - t0)
        r_hy = rrf([r_kw, r_em], K)
        # hybrid+: clean index, piece-level embedding (max per parent), brain boost
        t0 = time.time()
        ps = E_pieces @ qv
        best = np.full(len(clean), -1.0)
        np.maximum.at(best, parent, ps)
        r_em2 = [int(i) for i in np.argsort(-best)[:deep]]
        r_kw2 = bm25_rank(idx_clean, q, deep)
        fused = {}
        for ranking in (r_kw2, r_em2):
            for pos, i in enumerate(ranking):
                fused[i] = fused.get(i, 0) + (1.2 if is_brain[i] else 1.0) / (60 + pos + 1)
        r_hp = [i for i, _ in sorted(fused.items(), key=lambda x: -x[1])[:K]]
        timings.setdefault("hybrid+", []).append(time.time() - t0)
        results[q] = {
            "gold": gold,
            "keyword": [base[i] for i in r_kw[:K]],
            "embedding": [base[i] for i in r_em[:K]],
            "hybrid": [base[i] for i in r_hy],
            "hybrid+": [clean[i] for i in r_hp],
        }

    # automatic metric: is a gold topic file among the top k?
    methods = ["keyword", "embedding", "hybrid", "hybrid+"]
    print(f"\nbrain@{K}: share of questions where a correct topic file is in the top {K}")
    for m in methods:
        hits = sum(any(c[0].startswith(tuple(f"brain/topics/{g}#" for g in r["gold"])) for c in r[m]) for r in results.values())
        print(f"  {m:10s} {hits}/{len(results)}")
    print("\nmedian query time (ms, excluding the ~5 ms query embedding):")
    for m, ts in timings.items():
        print(f"  {m:10s} {1000 * sorted(ts)[len(ts) // 2]:.1f}")

    out = os.path.join(ROOT, "build", "eval"); os.makedirs(out, exist_ok=True)
    json.dump({q: {m: [[c[0], c[1]] for c in r[m]] if m != "gold" else r[m] for m in r} for q, r in results.items()},
              open(os.path.join(out, "results.json"), "w"), indent=1)
    # blind judging file: unique (query, result) pairs, shuffled, no method labels
    rng = random.Random(7)
    with open(os.path.join(out, "judge.md"), "w") as f:
        f.write("# Blind relevance judging\n\nFor each item: does this passage help answer the question, as Paddy teaches it? "
                "Score 2 = directly answers it, 1 = related / partly useful, 0 = not useful.\n\n")
        for qi, (q, r) in enumerate(results.items()):
            seen, items = set(), []
            for m in methods:
                for c in r[m]:
                    if c[0] not in seen:
                        seen.add(c[0]); items.append(c)
            rng.shuffle(items)
            f.write(f"## Q{qi + 1}: {q}\n\n")
            for c in items:
                text = re.sub(r"\s+", " ", c[3])[:900]
                f.write(f"### Q{qi + 1} | {c[0]}\n{text}\n\n")
    print(f"\nwrote {out}/results.json and judge.md")


if __name__ == "__main__":
    shipped() if "--shipped" in sys.argv else main()
