# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2,<3", "fastembed", "numpy"]
# ///
"""Paddy Brain MCP server: retrieval over Paddy Galloway's course knowledge.

Run: uv run --script mcp/server.py   (stdio)
"""
import hashlib, math, os, re, sys, threading
from collections import Counter

from mcp.server.mcpserver import MCPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRAIN = os.path.join(ROOT, "brain")
SOURCES = os.path.join(ROOT, "sources")
CACHE = os.path.join(ROOT, "build", ".cache", "emb-bge-small.npz")
RAW_LOG = re.compile(r"(?m)^(\d{2}:\d{2}:\d{2}\s|20\d\d-\d\d-\d\d \d\d:\d\d)")  # start of a raw chat log

mcp = MCPServer(
    "paddy-brain",
    instructions=(
        "Knowledge base built from Paddy Galloway's YouTube course (Creator Accelerator, Cohort 11, 2026) "
        "and his public talks. Call start_here first, then read_brain for the topic files the map points to, "
        "then search / get_source to find and verify specifics. Cite ids and timestamps like (L04 48:25). "
        "Only state what the brain or sources support; say NOT IN BRAIN otherwise. Quotes must be verbatim."
    ),
)

STOP = set("a an the and or but of to in on for with is are was were be been it this that these those i you he she we they "
           "my your his our their me him us them do does did so if then than as at by from about into what how why when "
           "which who whom can could should would will just like really very there here not no yes have has had get got".split())


def tokens(text):
    out = []
    for w in re.findall(r"[a-z0-9']+", text.lower()):
        w = w.strip("'")
        if len(w) < 2 or w in STOP:
            continue
        for suf in ("ing", "ers", "er", "ed", "es", "s"):
            if len(w) > len(suf) + 3 and w.endswith(suf):
                w = w[: -len(suf)]
                break
        out.append(w)
    return out


def strip_front(text):
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)


def front(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return dict(re.findall(r"^(\w+): ?\"?(.*?)\"?$", m.group(1), re.M)) if m else {}


def build_chunks():
    chunks = []  # (cite, kind, title, text)
    for d, _, fs in os.walk(BRAIN):
        for f in sorted(fs):
            if not f.endswith(".md") or f == "SPEC.md":
                continue
            rel = os.path.relpath(os.path.join(d, f), BRAIN)[:-3]
            text = open(os.path.join(d, f), encoding="utf-8").read()
            parts = re.split(r"(?m)^(?=#{2,3} )", text)
            for p in parts:
                if not p.strip():
                    continue
                head = p.splitlines()[0].lstrip("# ").strip()
                chunks.append((f"brain/{rel}#{head}", "brain", head, p.strip()))
    for d, _, fs in os.walk(SOURCES):
        for f in sorted(fs):
            if not f.endswith(".md") or f == "catalog.md" or f == "notes.md":
                continue
            raw = open(os.path.join(d, f), encoding="utf-8").read()
            meta, body = front(raw), strip_front(raw)
            sid, title, ftype = meta.get("id", f), meta.get("title", ""), meta.get("file_type", "")
            if ftype == "transcript":
                buf, ts, n = [], None, 0
                for para in body.split("\n"):
                    if not para.strip():
                        continue
                    m = re.match(r"\[(\d{1,2}:\d{2}(?::\d{2})?)\]", para)
                    if ts is None and m:
                        ts = m.group(1)
                    buf.append(para)
                    n += len(para.split())
                    if n >= 220:
                        chunks.append((f"{sid} {ts or ''}".strip(), "transcript", title, "\n".join(buf)))
                        buf, ts, n = [], None, 0
                if buf:
                    chunks.append((f"{sid} {ts or ''}".strip(), "transcript", title, "\n".join(buf)))
            else:
                kind = "chat" if ftype == "chat" else "page"
                if kind == "chat":  # keep the team's Q/A summary, drop the raw student chat log
                    m = RAW_LOG.search(body)
                    body = body[: m.start()] if m else body
                blocks = re.split(r"(?m)^(?=Q: )", body) if "\nQ: " in body else body.split("\n\n")
                for b in blocks:
                    if len(b.split()) >= 8:
                        chunks.append((sid, kind, title, b.strip()))
    return chunks


def pieces(chunks, max_words=110):
    """Embedding units: brain sections split at list items / paragraphs (a long section would be truncated by
    the model), other chunks whole. Returns [(chunk_index, text)]."""
    out = []
    for i, (_, kind, title, text) in enumerate(chunks):
        if kind != "brain":
            out.append((i, title + "\n" + text))
            continue
        head, buf = text.splitlines()[0], ""
        for u in re.split(r"\n(?=\s*(?:[-*] |\d+\. |\*\*|\n))", text):
            if buf and len((buf + u).split()) > max_words:
                out.append((i, head + "\n" + buf))
                buf = ""
            buf += "\n" + u
        if buf.strip():
            out.append((i, head + "\n" + buf))
    return out


class Index:
    """Hybrid search: BM25 keywords + local embeddings (bge-small), merged with reciprocal rank fusion.
    Embeddings load in a background thread; until they are ready, search is keyword-only."""

    def __init__(self):
        self.chunks = build_chunks()
        self.toks = [tokens(c[2] + " " + c[3]) for c in self.chunks]
        self.df = Counter(t for ts in self.toks for t in set(ts))
        self.avg = sum(map(len, self.toks)) / max(1, len(self.toks))
        self.tf = [Counter(ts) for ts in self.toks]
        self.model = self.vectors = self.parent = None
        self.semantic_error = None
        threading.Thread(target=self._load_semantic, daemon=True).start()

    def _load_semantic(self):
        try:
            import numpy as np
            from fastembed import TextEmbedding
            model = TextEmbedding("BAAI/bge-small-en-v1.5")
            units = pieces(self.chunks)
            keys = [hashlib.sha1(t.encode()).hexdigest() for _, t in units]
            cache = dict(np.load(CACHE)) if os.path.exists(CACHE) else {}
            todo = [(k, t) for k, (_, t) in zip(keys, units) if k not in cache]
            if todo:  # only new or edited text is embedded; a full build takes a few minutes
                print(f"paddy-brain: embedding {len(todo)} chunks", file=sys.stderr, flush=True)
                for (k, _), v in zip(todo, model.embed([t for _, t in todo], batch_size=32)):
                    cache[k] = np.asarray(v, dtype=np.float32)
                os.makedirs(os.path.dirname(CACHE), exist_ok=True)
                np.savez(CACHE, **cache)
            self.vectors = np.stack([cache[k] for k in keys])
            self.parent = np.array([i for i, _ in units])
            self.model = model
        except Exception as e:  # keyword search keeps working
            self.semantic_error = f"{type(e).__name__}: {e}"

    def _keyword(self, q, ok):
        N, scored = len(self.chunks), []
        for i in ok:
            tf, L, s = self.tf[i], len(self.toks[i]), 0.0
            for t in q:
                if t in tf:
                    idf = math.log(1 + (N - self.df[t] + 0.5) / (self.df[t] + 0.5))
                    s += idf * tf[t] * 2.2 / (tf[t] + 1.2 * (0.25 + 0.75 * L / self.avg))
            if self.chunks[i][1] == "brain":
                s *= 1.3
            if s > 0:
                scored.append((s, i))
        return [i for _, i in sorted(scored, reverse=True)[:50]]

    def _semantic(self, query, ok):
        import numpy as np
        qv = np.asarray(next(iter(self.model.query_embed([query]))), dtype=np.float32)
        best = np.full(len(self.chunks), -1.0)
        np.maximum.at(best, self.parent, self.vectors @ qv)  # a chunk scores as its best piece
        okset = set(ok)
        return [int(i) for i in np.argsort(-best) if int(i) in okset][:50]

    def search(self, query, kinds, limit):
        ok = [i for i, c in enumerate(self.chunks) if c[1] in kinds]
        rankings = [self._keyword(tokens(query), ok)]
        if self.model is not None:
            rankings.append(self._semantic(query, ok))
        fused = {}
        for ranking in rankings:
            for pos, i in enumerate(ranking):
                weight = 1.2 if self.chunks[i][1] == "brain" else 1.0  # synthesized knowledge first (tuned, build/eval/RESULTS.md)
                fused[i] = fused.get(i, 0) + weight / (60 + pos + 1)
        top = sorted(fused, key=lambda i: -fused[i])[:limit]
        return [self.chunks[i] for i in top]

    def mode(self):
        if self.model is not None:
            return "hybrid (keyword + meaning)"
        return "keyword only (" + (self.semantic_error or "semantic index still loading") + ")"


_index = None
def index():
    global _index
    if _index is None:
        _index = Index()
    return _index


def read(path):
    return open(path, encoding="utf-8").read() if os.path.exists(path) else None


@mcp.tool()
def start_here() -> str:
    """Read this first in any Paddy consult: the hot sheet (worldview, core rules, frameworks, diagnosis loop,
    where the advice misfires) and the map that routes a question to the right topic file."""
    return (read(os.path.join(BRAIN, "_hot.md")) or "") + "\n\n---\n\n" + (read(os.path.join(BRAIN, "map.md")) or "")


@mcp.tool()
def read_brain(file: str) -> str:
    """Read one brain file. Examples: 'topics/titles', 'topics/ideas', 'topics/retention', 'map',
    'checklists', 'voice', 'glossary'. Call with 'list' to see all files."""
    files = sorted(os.path.relpath(os.path.join(d, f), BRAIN)[:-3]
                   for d, _, fs in os.walk(BRAIN) for f in fs if f.endswith(".md"))
    if file in ("list", "", "*"):
        return "\n".join(files)
    name = file.strip().removesuffix(".md").removeprefix("brain/")
    if name not in files:
        cand = [f for f in files if f.endswith("/" + name) or f == name]
        if not cand:
            return f"No brain file '{file}'. Files:\n" + "\n".join(files)
        name = cand[0]
    return read(os.path.join(BRAIN, name + ".md"))


@mcp.tool()
def search(query: str, scope: str = "all", limit: int = 8) -> str:
    """Hybrid search (keywords + meaning). Plain questions work ("people leave my video in the first minute"),
    and so do Paddy's own terms ("CCN", "sandwich method"). scope: 'brain' (synthesized topic files),
    'sources' (transcripts, team chat answers, course pages) or 'all'. Returns cited snippets; open the full
    context with get_source or read_brain."""
    kinds = {"brain": {"brain"}, "sources": {"transcript", "chat", "page"}}.get(scope, {"brain", "transcript", "chat", "page"})
    hits = index().search(query, kinds, max(1, min(limit, 25)))
    if not hits:
        return "No matches. Try other words, or read_brain('map')."
    if index().model is None:
        hits_note = f"(search mode: {index().mode()})\n\n"
    else:
        hits_note = ""
    out = []
    for cite, kind, title, text in hits:
        snippet = text if len(text) < 1400 else text[:1400] + " ..."
        out.append(f"## [{cite}] ({kind}; {title})\n{snippet}")
    return hits_note + "\n\n".join(out)


@mcp.tool()
def get_source(source_id: str, at: str = "", words: int = 700) -> str:
    """Read a source around a timestamp to verify a claim or quote. source_id like 'L04', 'QA3', 'Y1'
    (transcripts) or 'QA3-chat', 'XP2-page'. at: timestamp like '48:25' (optional; start of file if empty)."""
    sid = source_id.strip()
    if re.fullmatch(r"Y\d", sid):
        path = os.path.join(SOURCES, "public", sid + ".md")
    else:
        sess, _, kind = sid.partition("-")
        path = os.path.join(SOURCES, "course", sess, (kind or "transcript") + ".md")
    raw = read(path)
    if raw is None:
        return f"No source '{source_id}'. See sources/catalog.md via list_sources."
    meta, body = front(raw), strip_front(raw)
    paras = [p for p in body.split("\n") if p.strip()]
    start = 0
    if at:
        def secs(t):
            parts = [int(x) for x in t.split(":")]
            return sum(v * 60 ** i for i, v in enumerate(reversed(parts)))
        target = secs(at)
        for i, p in enumerate(paras):
            m = re.match(r"\[(\d{1,2}:\d{2}(?::\d{2})?)\]", p)
            if m and secs(m.group(1)) <= target:
                start = i
        start = max(0, start - 1)
    out, n = [], 0
    for p in paras[start:]:
        out.append(p)
        n += len(p.split())
        if n >= max(100, min(words, 4000)):
            break
    head = f"# {meta.get('id', sid)}: {meta.get('title', '')} ({meta.get('session_type', '')}, {meta.get('file_type', '')})\n"
    return head + "\n".join(out)


@mcp.tool()
def list_sources() -> str:
    """The source catalog: every session id, its type, and what it covers."""
    return read(os.path.join(SOURCES, "catalog.md"))


if __name__ == "__main__":
    index()  # build the keyword index and start loading embeddings before the first query
    mcp.run()
