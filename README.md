# Paddy Brain

YouTube advice the way Paddy Galloway teaches it, for anyone who asks. A cited knowledge base built from the full Creator Accelerator course (Cohort 11, 2026: 7 lectures, 5 Q&As, 6 group coaching calls, 2 Ultimate Sessions, bonus looms and pages) plus 7 public talks, organised by the job (ideas, packaging, intros, retention, testing, strategy...) and served to Claude through an MCP server and a `/paddy` skill. No channel or setup needed to get advice; real channel data is an optional add-on.

**Private.** The course is paid material. Use it to give advice; never publish transcripts or long excerpts.

## Use it

In Claude Code, anywhere:

```
/paddy ask     how do I come up with video ideas?
/paddy ask     my videos get impressions but nobody clicks
/paddy package <video idea>          → 10+ titles, 3-5 thumbnail concepts
/paddy intro   <paste intro script>  → review and rewrite
/paddy diagnose <video stats>        → why it under- or over-performed, what next
/paddy ask     when should I switch a thumbnail?
```

Or just ask normally ("what would Paddy say about...", "review this title like Paddy"): the skill triggers on YouTube ideation, packaging, retention, testing and strategy work.

## How it is organised

```
brain/
  _hot.md            read first: his mental model, core rules, the order he works in, where the advice misfires
  map.md             question or task → topic file; every named framework → where it lives
  topics/            one file per job, each opening with "Do it now"
    algorithm-and-audience  channel-strategy  ideas  packaging  titles  thumbnails
    testing  intros  retention  diagnosis  business  ai-and-workflow
  checklists.md      fast reviews: idea, title, thumbnail, intro, retention plan, test, channel
  templates.md       the course's working docs: audience overview, outlier breakdown, one-pager, AI ideas prompt,
                     ideation sheet, thumbnail brief, retention skeleton, launch log
  voice.md           how he explains things
  glossary.md        caption fixes, team, course jargon
  SPEC.md            how the brain is built and cited
sources/
  catalog.md         every source with its id
  course/<ID>/       transcript (primary), chat (team answers), page (team posts), notes (AI summary, map only)
  public/Y1-Y7       public talks and interviews (2024-2025)
build/
  extract/B1-B12     per-source extractions the brain was synthesised from
  *_PROMPT.md        the prompts used, for rebuilding or adding sessions
mcp/server.py        MCP server (stdio). Knowledge: start_here, read_brain, search, get_source, list_sources.
                     YouTube data: channel_stats, find_outliers, youtube_search (mcp/yt_data.py).
                     search = hybrid: keywords (BM25) + meaning (local bge-small embeddings, no API key)
skill/SKILL.md       the /paddy skill
scripts/             import_sources.py, strip_chat_duplicates.py, check_quotes.py
```

Every claim is cited to a session and timestamp, like `(L04 48:25)` = Week 4 lecture at 48:25. Session ids: `L00-L06` lectures, `QA1-QA5` Q&A, `GC1-GC6` group coaching, `US1-US2` Ultimate Sessions, `XL` bonus looms, `XP` bonus pages, `Y1-Y7` public talks. Team members (Romain, Raph, Dom, Arnav) are labelled when the view is theirs, not Paddy's.

## Install

Requires [uv](https://docs.astral.sh/uv/).

```bash
git clone git@github.com:AI-Answer/paddy-brain.git ~/paddy-brain
claude mcp add paddy-brain -s user -- uv run --script ~/paddy-brain/mcp/server.py
ln -s ~/paddy-brain/skill ~/.claude/skills/paddy
```

Claude Desktop: add the same command to `claude_desktop_config.json` under `mcpServers`.

Codex (CLI or the ChatGPT app's Codex, any model such as GPT-6.2 Astra):

```bash
codex mcp add paddy-brain -- uv run --script ~/paddy-brain/mcp/server.py
ln -s ~/paddy-brain/skill ~/.codex/skills/paddy
```

Then ask in Codex ("use the paddy skill: ...") or call the tools directly. Inside the repo, Codex also reads `AGENTS.md`.

## Optional: YouTube data

Not needed for advice. When someone does give a channel, Paddy's workflows can run on its numbers: your channel's average views, your 2x outliers, competitors' 3x+ outliers from the last year, and whether an idea has already been made. Three tools fetch them:

- `channel_stats(channel, limit)`: recent uploads, median long-form views (videos under 7 days old excluded), each video's multiple, outliers flagged, Shorts separated.
- `find_outliers(channels, days=365, min_multiple=3)`: competitors' outliers ranked by multiple.
- `youtube_search(query)`: who made it, views, date.

With `YOUTUBE_API_KEY` set (environment or a `.env` in the repo root) they use the YouTube Data API: fast, free quota of 10,000 units a day, about 100 per search. Without a key they fall back to yt-dlp: no setup, about 15-30 s per 30-video channel. To get a key: Google Cloud console, enable "YouTube Data API v3", create an API key.

Every tool also runs without MCP: `uv run --script mcp/server.py call search '{"query": "how long should my intro be"}'`.

## Search

`search` merges two rankings: keyword (BM25), which is good at Paddy's own terms ("CCN", "sandwich method"), and meaning (a local embedding model, `bge-small`, 64 MB, runs on the machine, nothing leaves it), which is good at plain questions ("people leave my video in the first minute"). Brain topic files get a small boost. Embeddings are cached in `build/.cache/` (gitignored); a fresh clone builds them once in the background (about 6 minutes) and search is keyword-only until then. After edits only changed text is re-embedded. Measured on 24 realistic questions with a blind judge: see `build/eval/RESULTS.md`; rerun with `uv run --script scripts/eval_search.py`.

## Maintain

- New session or cohort: export it, run `scripts/import_sources.py`, extract with `build/EXTRACT_PROMPT.md`, then update the affected topic files with `build/SYNTH_PROMPT.md`.
- After any edit in `brain/`: `python3 scripts/check_quotes.py` must report 0 not found.
