"""Normalize the course export (Drive folder dump) and the public interview transcripts into sources/.

Usage: python3 scripts/import_sources.py <raw_dir> <tree.json> <public_transcripts_dir>
"""
import json, os, re, sys

RAW, TREE, PUB = sys.argv[1:4]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "sources")

SESSIONS = [  # (id, drive folder, kind)
    ("ST1", "00 Start Here/Welcome in everyone!", "onboarding"),
    ("ST2", "00 Start Here/How to use this community", "onboarding"),
    ("ST3", "00 Start Here/Our cohort community rules", "onboarding"),
    *[(f"L{n:02d}", d, "lecture") for n, d in enumerate([
        "01 Lectures/Week 00 - Welcome Call",
        "01 Lectures/Week 01 - Understanding the Algorithm",
        "01 Lectures/Week 02 - A System for Outlier Ideas",
        "01 Lectures/Week 03 - Clickbait Theory Introduction",
        "01 Lectures/Week 04 - Advanced Packaging Techniques",
        "01 Lectures/Week 05 - The Art of Retention",
        "01 Lectures/Week 06 - Advanced Retention Techniques"])],
    *[(f"QA{n}", f"02 Q&A/Week 0{n} - Q&A", "q&a") for n in range(1, 6)],
    *[(f"GC{n}", f"03 Group Coaching/Week 0{n} - Group Coaching", "group coaching") for n in range(1, 7)],
    ("US1", "04 Ultimate Sessions/Ultimate Session 1", "ultimate session (channel diagnosis q&a)"),
    ("US2", "04 Ultimate Sessions/Ultimate Session 2", "ultimate session (channel diagnosis q&a)"),
    ("XL1", "05 Extra Learnings/Bonus Alumni Support Loom (ideation edition)", "bonus loom"),
    ("XL2", "05 Extra Learnings/Bonus Alumni Support Loom (Thumbnail Branding case-study)", "bonus loom"),
    ("XL3", "05 Extra Learnings/Bonus Ideation template (google sheet)", "bonus loom"),
    ("XL4", "05 Extra Learnings/Bonus Our Workflow for client thumbnail briefs + brief example!", "bonus loom"),
    ("XL5", "05 Extra Learnings/My Experience with https higgsfield.ai", "bonus loom"),
    ("XP1", "05 Extra Learnings/1of10 outlier software + VIDIQ for $1", "bonus page"),
    ("XP2", "05 Extra Learnings/How much to charge for sponsorships (a rough guide)", "bonus page"),
    ("XP3", "05 Extra Learnings/How to think about search on YouTube...", "bonus page"),
    ("XP4", "05 Extra Learnings/How to use 1of10 for ideation - Guides and walkthroughs", "bonus page"),
    ("XP5", "05 Extra Learnings/The ''sandwich'' YouTube Idea Strategy", "bonus page"),
    ("XP6", "05 Extra Learnings/Trending Thumbnail Formats (2026 Edition)", "bonus page"),
    *[(f"XS{n}", d, "executive summary") for n, d in enumerate([
        "05 Extra Learnings/Week 01 - Understand the Algorithm Executive Summary",
        "05 Extra Learnings/Week 02 - A System for Outlier Ideas",
        "05 Extra Learnings/Week 03 - Clickbait Theory",
        "05 Extra Learnings/Week 04 - Advanced Packaging",
        "05 Extra Learnings/Week 05 - The Art of Retention"], start=1)],
]

PUBLIC = [  # (id, video id, title, note)
    ("Y1", "Z2uoA3bhJT0", "2-Hour Youtube Masterclass From The World's Highest-Paid Strategist (Open Residency)", "Paddy, long-form talk"),
    ("Y2", "L9CO1FcRHCM", "The New Rules of YouTube (2025) (Colin and Samir)", "Paddy, interview"),
    ("Y3", "SYbQqMeq48o", "I Asked MrBeast's Ex-Strategist How to Hit 100k on YouTube (Greg Isenberg)", "Paddy, interview"),
    ("Y4", "HEiAiPGatwc", "Meet the Man Who Solved YouTube (Jay Clouse)", "Paddy, interview"),
    ("Y5", "UHhTKwclHCs", "Meet The Godfather of YouTube Strategy (Jay Clouse)", "Paddy, interview"),
    ("Y6", "AX3dEGjBg6w", "Meet MrBeast's Secret YouTube Consultant (Jon Youshaei)", "Paddy, interview, lower-quality captions"),
    ("Y7", "WYXEJ7rDSM0", "How Mark Rober Averages 37 Million Views Per Video (Paddy Galloway channel)", "channel narration, voice presumed Paddy's"),
]

tree = json.load(open(TREE))
url_of = {o["path"]: o["url"] for o in tree}

def kind_of(name):
    n = name.lower()
    if n.endswith(" - transcript"): return "transcript"
    if n.endswith(" - notes"): return "notes"
    if n == "course page": return "page"
    if "chat" in n or re.fullmatch(r"week \d - (q&a|lecture|group coaching)", n): return "chat"
    if "slides" in n: return None  # slide exports are images only
    return "other"

def clean(text):
    return text.replace("﻿", "").replace("\r\n", "\n").strip() + "\n"

catalog = []
for sid, folder, skind in SESSIONS:
    d = os.path.join(RAW, folder)
    if not os.path.isdir(d):
        print("missing", folder); continue
    title = folder.split("/", 1)[1]
    for fn in sorted(os.listdir(d)):
        name = fn[:-4]
        k = kind_of(name)
        if k is None: continue
        if k == "other": k = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        src = os.path.join(d, fn)
        body = clean(open(src, encoding="utf-8").read())
        words = len(body.split())
        dest_dir = os.path.join(OUT, "course", sid); os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, f"{k}.md")
        if os.path.exists(dest):  # e.g. two chat docs; keep both
            dest = os.path.join(dest_dir, f"{k}-2.md")
        cite = sid if k == "transcript" else f"{sid}-{os.path.basename(dest)[:-3]}"
        header = (f"---\nid: {cite}\nsession: {sid}\ntitle: \"{title}\"\nsession_type: {skind}\nfile_type: {k}\n"
                  f"origin: \"Paddy Galloway Creator Accelerator, Cohort 11 (2026)\"\ndrive: {url_of.get(folder + '/' + name, '')}\nwords: {words}\n---\n\n")
        open(dest, "w").write(header + body)
        catalog.append((cite, title, skind, k, words, os.path.relpath(dest, ROOT)))

os.makedirs(os.path.join(OUT, "public"), exist_ok=True)
for pid, vid, title, note in PUBLIC:
    body = clean(open(os.path.join(PUB, vid + ".txt"), encoding="utf-8").read())
    words = len(body.split())
    dest = os.path.join(OUT, "public", f"{pid}.md")
    open(dest, "w").write(f"---\nid: {pid}\ntitle: \"{title}\"\nsession_type: public video\nfile_type: transcript\n"
                          f"note: \"{note}\"\nurl: https://www.youtube.com/watch?v={vid}\nwords: {words}\n---\n\n" + body)
    catalog.append((pid, title, "public video", "transcript", words, os.path.relpath(dest, ROOT)))

with open(os.path.join(OUT, "catalog.md"), "w") as f:
    f.write("# Source catalog\n\nCite transcripts by id and timestamp, like (L02 05:04). Cite secondary files by their id, like (QA3-chat).\n\n"
            "Trust order: **transcript** (what was said, primary) > **page** (course team posts) > **chat** (team answers to student questions, summarised; usually not Paddy) > **notes** (AI summaries of a session, a map only, never cite as a quote).\n\n"
            "| id | session | session type | file | words | path |\n|---|---|---|---|---|---|\n")
    for c in catalog: f.write("| " + " | ".join(map(str, c)) + " |\n")
print(len(catalog), "files;", sum(c[4] for c in catalog), "words")
