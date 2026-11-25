# Paddy Brain

Knowledge base from Paddy Galloway's YouTube course (Creator Accelerator, Cohort 11, 2026) plus seven public talks. Private: the course is paid material. Never publish transcripts or long excerpts.

- `brain/` is what gets read when giving advice. Layout and rules: `brain/SPEC.md`.
- `sources/` holds the raw material with stable ids (`sources/catalog.md`). Transcripts are primary; chat answers are team members, not Paddy; notes are AI summaries, never evidence.
- `build/extract/` holds per-source extractions the brain was synthesised from. `build/*_PROMPT.md` are the prompts used, for rebuilding or adding sessions.
- `mcp/server.py` serves the brain over MCP. `skill/SKILL.md` is the `/paddy` skill.
- After any edit in `brain/`, run `python3 scripts/check_quotes.py` and fix every NOT FOUND.
- Plain English, no em dashes, every claim cited like `(L04 48:25)`.
