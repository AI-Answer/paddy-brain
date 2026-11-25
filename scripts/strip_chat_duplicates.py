"""Chat exports end with a second (raw caption) copy of the session transcript. Cut it, keep summary + chat log.
Usage: python3 scripts/strip_chat_duplicates.py [--apply]"""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = os.path.join(ROOT, "sources", "course")
def n(s): return re.sub(r"[^a-z ]+", "", re.sub(r"\[[^\]]*\]", "", s.lower())).split()
for sess in sorted(os.listdir(C)):
    t = os.path.join(C, sess, "transcript.md")
    if not os.path.exists(t): continue
    body = re.sub(r"\A---\n.*?\n---\n", "", open(t).read(), flags=re.S)
    head = " ".join(n(" ".join(body.split()[:4000])))
    for f in sorted(os.listdir(os.path.join(C, sess))):
        if not f.startswith("chat"): continue
        p = os.path.join(C, sess, f); lines = open(p).read().split("\n")
        cut = None
        for i, line in enumerate(lines):
            w = " ".join(n(line)[:6])
            if (not line.startswith((" ", "\t")) and len(line.split()) >= 25 and len(w.split()) == 6 and w in head and i > len(lines) * 0.25) or line.startswith("[Opening dialogue is unavailable") or re.match(r"^\[\d{2}:\d{2}:\d{2}\]", line):
                cut = i; break
        if cut is None: continue
        prose = lambda l: not l.startswith((" ", "\t", "Q:", "A:")) and not re.match(r"^\d{2}:\d{2}:\d{2}", l) and len(l.split()) >= 12
        while cut > 0 and (not lines[cut - 1].strip() or prose(lines[cut - 1])):
            cut -= 1
        removed = len(" ".join(lines[cut:]).split())
        print(f"{sess}/{f}: cut at line {cut+1}/{len(lines)}, removing {removed} words: {lines[cut][:70]!r}")
        if "--apply" in sys.argv:
            keep = "\n".join(lines[:cut]).rstrip() + "\n"
            keep = re.sub(r"(?m)^words: \d+$", f"words: {len(re.sub(r'(?s)\A---.*?---', '', keep).split())}", keep, count=1)
            open(p, "w").write(keep)
