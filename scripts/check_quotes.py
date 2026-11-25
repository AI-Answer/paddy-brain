"""Check that every quote in the brain (or an extraction file) is verbatim in the source it cites.

A quote is text in double quotes followed by a citation, e.g.  "idea sets your ceiling" (L02 00:46)
Usage: python3 scripts/check_quotes.py [paths...]   (default: brain/)
Exit code 1 if any quote is not found.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUOTE = re.compile(r'"([^"\n]{12,400})"\s*\((?:[^()]*?\b)?((?:L0\d|QA\d|GC\d|US\d|XL\d|ST\d|Y\d))\b[^()]*\)')
ITEM = re.compile(r'^### ((?:L0\d|QA\d|GC\d|US\d|XL\d|ST\d|Y\d))\b')
QLINE = re.compile(r'^Quote:\s*"(.+)"')


def norm(s):
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"\[\d{1,2}:\d{2}(?::\d{2})?\]", " ", s)  # timestamps inside paragraphs
    s = re.sub(r"\[music\]|>>", " ", s)
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


_cache = {}
def source_text(sid):
    if sid not in _cache:
        p = os.path.join(ROOT, "sources", "public", f"{sid}.md") if sid.startswith("Y") \
            else os.path.join(ROOT, "sources", "course", sid, "transcript.md")
        _cache[sid] = norm(open(p, encoding="utf-8").read()) if os.path.exists(p) else None
    return _cache[sid]


def quotes_in(path):
    cur = None
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        m = ITEM.match(line)
        if m: cur = m.group(1)
        q = QLINE.match(line)
        if q and cur:
            yield n, q.group(1).rstrip('"'), cur
            continue
        for m in QUOTE.finditer(line):
            yield n, m.group(1), m.group(2)


def main(paths):
    files = []
    for p in paths or [os.path.join(ROOT, "brain")]:
        if os.path.isdir(p):
            files += [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs if f.endswith(".md")]
        else:
            files.append(p)
    total = bad = 0
    for f in sorted(files):
        for n, q, sid in quotes_in(f):
            total += 1
            src = source_text(sid)
            if src is None or norm(q) not in src:
                bad += 1
                print(f"NOT FOUND {os.path.relpath(f, ROOT)}:{n} [{sid}] \"{q[:90]}\"")
    print(f"{total} quotes checked, {bad} not found")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
