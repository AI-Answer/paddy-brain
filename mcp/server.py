# /// script
# requires-python = ">=3.10"
# dependencies = ["mcp>=2,<3", "fastembed", "numpy", "youtube-transcript-api>=1.2"]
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
        "then search / get_source to find and verify specifics. Answer the person's question for their situation. "
        "Optional, only when someone gives a channel and wants numbers: channel_stats / find_outliers / "
        "video_transcript / youtube_search. Cite ids and timestamps like (L04 48:25). "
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


# ---------- YouTube data: the numbers Paddy's workflows run on ----------

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yt_data as yt  # noqa: E402


@mcp.tool()
def channel_stats(channel: str, limit: int = 30) -> str:
    """A channel's recent uploads with views and each video's multiple of the channel average, the way Paddy
    benchmarks (ideas step 2, diagnosis). channel: @handle, channel URL or UC... id. limit: recent uploads to
    read (max 200). Long-form and Shorts are separated; the average is the median of long-form videos older
    than 7 days. Videos at 2x+ are flagged as internal outliers."""
    try:
        n = max(5, min(limit, 200))
        ch = yt.resolve_channel(channel, n)
        vs = yt.recent_uploads(ch, n)
    except Exception as e:
        return str(e) if isinstance(e, yt.YTError) else f"Lookup failed ({type(e).__name__}). Check the channel handle."
    st = yt.summarize(vs)
    med = st["median"] or 1
    longs = [v for v in vs if v["seconds"] > yt.SHORT_MAX_SECONDS]
    shorts = [v for v in vs if v["seconds"] <= yt.SHORT_MAX_SECONDS]
    out = [f"# {ch['title']} ({yt.fmt_views(ch['subscribers'])} subscribers)" + yt.small_channel_warning(ch),
           f"Last {len(vs)} uploads: {len(longs)} long-form, {len(shorts)} Shorts.",
           f"Long-form average views: median {yt.fmt_views(st['median'])}, mean {yt.fmt_views(st['mean'])} "
           "(median is the benchmark; one viral video inflates the mean).",
           "Internal outlier = 2x+ the average (L02 30:58). Views are lifetime, so the newest videos are still climbing.",
           f"Data: {yt.backend()}.",
           "", "| date | views | x avg | length | title |", "|---|---|---|---|---|"]
    for v in longs:
        x = v["views"] / med
        flag = " **outlier**" if x >= 2 else ""
        out.append(f"| {v['published']} | {yt.fmt_views(v['views'])} | {x:.1f}x{flag} | {yt.duration(v['seconds'])} | "
                   f"{v['title']} (youtu.be/{v['id']}) |")
    if shorts:
        sm = int(sorted(x["views"] for x in shorts)[len(shorts) // 2])
        out += ["", f"Shorts: {len(shorts)}, median {yt.fmt_views(sm)} views (separate audience; not in the long-form average)."]
    return "\n".join(out)


@mcp.tool()
def find_outliers(channels: list[str], days: int = 365, min_multiple: float = 3.0, per_channel: int = 50) -> str:
    """External outliers, the way Paddy researches ideas (ideas step 3): for each competitor or adjacent
    channel, long-form videos from the last `days` days at `min_multiple`x+ that channel's average views
    (Paddy's bar: 3x+ within 365 days, Y1 42:10). Smaller channels' outliers are often the strongest signal
    (L02 42:17). channels: list of @handles, URLs or UC... ids (up to 15)."""
    since = (yt.datetime.now(yt.timezone.utc) - yt.timedelta(days=days)).date().isoformat()
    rows, notes = [], []
    for c in channels[:15]:
        try:
            n = max(10, min(per_channel, 200))
            ch = yt.resolve_channel(c, n)
            vs = yt.recent_uploads(ch, n)
        except Exception as e:  # one bad channel must not sink the scan
            notes.append(f"- {c}: {e if isinstance(e, yt.YTError) else 'lookup failed (' + type(e).__name__ + ')'}")
            continue
        st = yt.summarize(vs)
        med = st["median"] or 1
        hits = [v for v in vs if v["seconds"] > yt.SHORT_MAX_SECONDS and v["published"] >= since and v["views"] / med >= min_multiple]
        dated = sorted(v["published"] for v in vs if v["published"] != "?")
        window = f"back to {dated[0]}" if dated else "dates unknown"
        short_window = " (does not reach the full window: raise per_channel)" if dated and dated[0] > since and len(vs) >= n else ""
        notes.append(f"- {ch['title']}: {yt.fmt_views(ch['subscribers'])} subs, median {yt.fmt_views(st['median'])}, "
                     f"{len(hits)} outliers in the last {len(vs)} uploads ({window}){short_window}{yt.small_channel_warning(ch)}")
        rows += [(v["views"] / med, v, ch) for v in hits]
    rows.sort(key=lambda r: -r[0])
    out = [f"# Outliers: {min_multiple:g}x+ the channel's median long-form views, uploads since {since}",
           "Each channel is scanned for its last `per_channel` uploads; the window per channel is shown below.", "", *notes, "",
           "| x median | views | channel median | date | channel | title |", "|---|---|---|---|---|---|"]
    for x, v, ch in rows:
        out.append(f"| {x:.1f}x | {yt.fmt_views(v['views'])} | {yt.fmt_views(int(v['views'] / x))} | {v['published']} | "
                   f"{ch['title']} | {v['title']} (youtu.be/{v['id']}) |")
    if not rows:
        out.append("| - | - | - | - | - | none found |")
    out += ["", "Next (ideas.md step 4): explain each outlier by topic, format, emotion, packaging, story (open the top ones with "
            "video_transcript for the real hook and structure); then repeat / staircase / twist. "
            "Adapt, never copy another channel's outlier directly (L02 42:17)."]
    return "\n".join(out)


@mcp.tool()
def video_transcript(video: str, start: str = "0:00", words: int = 600) -> str:
    """Read what a video actually says, from its captions: the intro by default (for an outlier breakdown's hook
    and structure, ideas step 4, or an intro review), or any part from `start` (e.g. '5:30'). video: URL or id.
    words: how much to return (max 3000). Fails if the video has no captions."""
    try:
        return yt.transcript(video, start, max(100, min(words, 3000)))
    except Exception as e:
        return str(e) if isinstance(e, yt.YTError) else f"No transcript ({type(e).__name__}). The video may have no captions."


@mcp.tool()
def youtube_search(query: str, limit: int = 10, order: str = "relevance") -> str:
    """Search YouTube for an idea or title to check whether it has been made and how it did (ideas step 5:
    made and flopped with no clear reason = negative data, L02 50:04; ethical stealing research: search key
    terms sorted by most popular, L04 37:31). order: 'relevance' or 'viewCount'. With an API key it costs ~100
    quota units; without one it uses yt-dlp."""
    try:
        vs, subs = yt.search(query, max(1, min(limit, 25)), "viewCount" if order == "viewCount" else "relevance")
    except yt.YTError as e:
        return str(e)
    out = [f"# YouTube search: {query} ({order}; data: {yt.backend()})", "",
           "| views | channel (subs) | date | length | title |", "|---|---|---|---|---|"]
    for v in vs:
        sub = f" ({yt.fmt_views(subs[v['channel_id']])})" if v["channel_id"] in subs else ""
        out.append(f"| {yt.fmt_views(v['views'])} | {v['channel']}{sub} | "
                   f"{v['published']} | {yt.duration(v['seconds'])} | {v['title']} (youtu.be/{v['id']}) |")
    out += ["", "Views next to subscriber count is a rough signal only; for a real multiple run channel_stats on the channel."]
    return "\n".join(out)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "call":  # CLI: server.py call <tool> '<json args>'
        import json
        fn = {f.__name__: f for f in (start_here, read_brain, search, get_source, list_sources,
                                      channel_stats, find_outliers, video_transcript, youtube_search)}[sys.argv[2]]
        args = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        if fn is search:
            ix = index()
            while ix.model is None and ix.semantic_error is None:
                threading.Event().wait(0.2)
        print(fn(**args))
    else:
        index()  # build the keyword index and start loading embeddings before the first query
        mcp.run()
