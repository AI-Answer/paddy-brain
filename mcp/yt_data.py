"""YouTube data for the Paddy workflows: channel averages, outliers, and "has this been made".

Two backends, same output:
- YouTube Data API when YOUTUBE_API_KEY is set (environment, or a .env in PADDY_ENV_FILE, the repo root or
  ~/dani/.env). Fast. Quota (10,000 units/day free): channel_stats ~3-5 units, find_outliers ~3-5 per channel,
  search ~101 per query.
- yt-dlp otherwise (must be on PATH). No key, slower: about 3 s per 5 videos, run 6 at a time.
"""
import json, os, re, shutil, statistics, subprocess, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

API = "https://www.googleapis.com/youtube/v3/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHORT_MAX_SECONDS = 180  # YouTube Shorts can run up to 3 minutes


class YTError(Exception):
    pass


def api_key():
    if os.environ.get("YOUTUBE_API_KEY", "").strip():
        return os.environ["YOUTUBE_API_KEY"].strip()
    for path in (os.environ.get("PADDY_ENV_FILE"), os.path.join(ROOT, ".env"), os.path.expanduser("~/dani/.env")):
        if path and os.path.exists(path):
            m = re.search(r"(?m)^[ \t]*(?:export[ \t]+)?YOUTUBE_API_KEY[ \t]*=[ \t]*['\"]?([^'\"\s#]+)", open(path).read())
            if m:
                return m.group(1)
    return None


def backend():
    if api_key():
        return "YouTube Data API"
    if shutil.which("yt-dlp"):
        return "yt-dlp (no API key; slower)"
    raise YTError("No YOUTUBE_API_KEY and no yt-dlp on PATH. Add a key to ~/dani/.env or install yt-dlp.")


BLOCKED = ("YouTube is rate-limiting this machine (HTTP 429 / 'confirm you're not a bot'), usually after many "
           "lookups. Wait about an hour, or set YOUTUBE_API_KEY (see README) so the tools use the official API.")
_blocked = False


def ytdlp(*args, timeout=120):
    global _blocked
    r = subprocess.run(["yt-dlp", "--no-update", "--no-warnings", *args], capture_output=True, text=True, timeout=timeout)
    if "429" in r.stderr or "not a bot" in r.stderr:
        _blocked = True
    return r.stdout


def call(endpoint, **params):
    params["key"] = api_key()
    url = API + endpoint + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:  # never echo the URL: it holds the key
        try:
            reason = json.load(e)["error"]["message"]
        except Exception:
            reason = e.reason
        raise YTError(f"YouTube API {endpoint} failed ({e.code}): {reason}") from None


def seconds(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def channel_url(channel):
    c = channel.strip()
    if re.fullmatch(r"UC[\w-]{22}", c):
        return f"https://www.youtube.com/channel/{c}"
    if c.startswith("@"):
        return f"https://www.youtube.com/{c}"
    return c if c.startswith("http") else f"https://www.youtube.com/@{c}"


def resolve_channel(channel, limit=50):
    """Accepts @handle, a channel URL (/@handle, /channel/UC...), or a UC... id."""
    if not api_key():
        backend()
        url = re.sub(r"/(videos|shorts|streams|featured)/?$", "", channel_url(channel)) + "/videos"
        out = ytdlp("--flat-playlist", "--playlist-end", str(limit), "-J", url)
        try:
            d = json.loads(out or "null")
        except json.JSONDecodeError:
            d = None
        if not isinstance(d, dict) or not d.get("entries"):
            raise YTError(f"Channel not found or has no videos: {channel}")
        return {"id": d.get("channel_id") or d.get("id"), "title": d.get("channel") or d.get("title", channel),
                "subscribers": int(d.get("channel_follower_count") or 0),
                "uploads": [e["id"] for e in d.get("entries", []) if e.get("id")]}
    c = channel.strip()
    m = re.search(r"(UC[\w-]{22})", c)
    if m:
        params = {"id": m.group(1)}
    else:
        h = re.search(r"@([\w.\-]+)", c)
        params = {"forHandle": "@" + (h.group(1) if h else c.lstrip("@").split("/")[-1])}
    items = call("channels", part="snippet,statistics,contentDetails", **params).get("items", [])
    if not items:
        raise YTError(f"Channel not found: {channel}")
    it = items[0]
    return {
        "id": it["id"],
        "title": it["snippet"]["title"],
        "subscribers": int(it["statistics"].get("subscriberCount", 0)),
        "uploads": it["contentDetails"]["relatedPlaylists"]["uploads"],
    }


def _ytdlp_video(vid):
    line = ytdlp("--skip-download", "--print",
                 "%(id)s\t%(upload_date)s\t%(view_count)s\t%(duration)s\t%(channel)s\t%(channel_id)s\t%(title)s",
                 f"https://www.youtube.com/watch?v={vid}", timeout=60).strip().splitlines()
    if not line or line[-1].count("\t") < 6:
        return None
    i, d, v, du, ch, cid, t = line[-1].split("\t", 6)
    return {"id": i, "title": t, "channel": ch, "channel_id": cid,
            "published": f"{d[:4]}-{d[4:6]}-{d[6:]}" if len(d) == 8 and d.isdigit() else "?",
            "views": int(v) if v.isdigit() else 0, "seconds": int(float(du)) if du not in ("NA", "") else 0}


def videos(ids):
    if not api_key():
        with ThreadPoolExecutor(max_workers=6) as ex:
            got = [v for v in ex.map(_ytdlp_video, ids) if v]
        if ids and len(got) < len(ids) / 2:  # never pass partial data off as a channel's numbers
            raise YTError(BLOCKED if _blocked else f"Could only read {len(got)} of {len(ids)} videos; try again later.")
        return got
    out = []
    for i in range(0, len(ids), 50):
        for v in call("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i + 50])).get("items", []):
            out.append({
                "id": v["id"],
                "title": v["snippet"]["title"],
                "channel": v["snippet"]["channelTitle"],
                "channel_id": v["snippet"]["channelId"],
                "published": v["snippet"]["publishedAt"][:10],
                "views": int(v["statistics"].get("viewCount", 0)),
                "seconds": seconds(v["contentDetails"].get("duration")),
            })
    return out


def recent_uploads(ch, limit):
    if isinstance(ch["uploads"], list):  # yt-dlp backend already listed the ids
        return videos(ch["uploads"][:limit])
    ids, token = [], None
    while len(ids) < limit:
        p = {"part": "contentDetails", "playlistId": ch["uploads"], "maxResults": 50}
        if token:
            p["pageToken"] = token
        r = call("playlistItems", **p)
        ids += [x["contentDetails"]["videoId"] for x in r.get("items", [])]
        token = r.get("nextPageToken")
        if not token:
            break
    return videos(ids[:limit])


def search(query, limit, order):
    if not api_key():
        backend()
        prefix = "ytsearchdate" if order == "date" else "ytsearch"
        d = json.loads(ytdlp("--flat-playlist", "-J", f"{prefix}{limit}:{query}") or "{}")
        vs = videos([e["id"] for e in d.get("entries", []) if e.get("id")])
        if order == "viewCount":
            vs.sort(key=lambda v: -v["views"])
        return vs, {}
    r = call("search", part="snippet", type="video", q=query, maxResults=limit, order=order)
    vs = videos([x["id"]["videoId"] for x in r.get("items", [])])
    subs, ch_ids = {}, sorted({v["channel_id"] for v in vs})
    for i in range(0, len(ch_ids), 50):
        for c in call("channels", part="statistics", id=",".join(ch_ids[i:i + 50])).get("items", []):
            subs[c["id"]] = int(c["statistics"].get("subscriberCount", 0))
    return vs, subs


def summarize(vs, min_age_days=7):
    """Average views per long-form video, excluding uploads younger than min_age_days (still climbing)."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=min_age_days)).date().isoformat()
    longs = [v for v in vs if v["seconds"] > SHORT_MAX_SECONDS]
    settled = [v["views"] for v in longs if v["published"] <= cutoff] or [v["views"] for v in longs]
    if not settled:
        return {"long_count": 0, "median": 0, "mean": 0}
    return {"long_count": len(longs), "median": int(statistics.median(settled)), "mean": int(statistics.mean(settled))}


def fmt_views(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}K" if n >= 1e3 else str(n)


def duration(s):
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def small_channel_warning(ch):
    if ch.get("subscribers", 0) < 1000:
        return f" WARNING: only {ch.get('subscribers', 0)} subscribers. Check this is the channel you meant (handles are easy to get wrong)."
    return ""


def video_id(video):
    m = re.search(r"(?:v=|youtu\.be/|shorts/|live/|embed/)([\w-]{11})", video)
    if m:
        return m.group(1)
    if re.fullmatch(r"[\w-]{11}", video.strip()):
        return video.strip()
    raise YTError(f"Not a YouTube video URL or id: {video}")


def transcript(video, start="0:00", words=600):
    from youtube_transcript_api import YouTubeTranscriptApi
    vid = video_id(video)
    parts = [int(x) for x in start.split(":")] if start else [0]
    t0 = sum(v * 60 ** i for i, v in enumerate(reversed(parts)))
    try:
        snippets = YouTubeTranscriptApi().fetch(vid, languages=["en", "en-US", "en-GB", "es"]).snippets
    except Exception as e:
        if type(e).__name__ in ("IpBlocked", "RequestBlocked", "TooManyRequests"):
            raise YTError("YouTube is blocking caption requests from this machine right now (rate limit). Wait about "
                          "an hour; captions of other people's videos are not available through the API key.") from None
        raise
    out, n, line, line_t = [], 0, [], None
    for sn in snippets:
        if sn.start < t0:
            continue
        if line_t is None:
            line_t = sn.start
        line.append(sn.text.replace("\n", " "))
        n += len(sn.text.split())
        if sn.start - line_t >= 30 or n >= words:
            out.append(f"[{duration(int(line_t))}] " + " ".join(line))
            line, line_t = [], None
        if n >= words:
            break
    if line:
        out.append(f"[{duration(int(line_t))}] " + " ".join(line))
    if not out:
        raise YTError(f"No captions after {start} for {vid}.")
    return f"# Transcript youtu.be/{vid} from {start} (auto-captions; names and numbers may be garbled)\n" + "\n".join(out)
