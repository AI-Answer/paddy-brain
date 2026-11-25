---
name: paddy
description: Use Paddy Galloway's YouTube course knowledge (Creator Accelerator 2026 + his public talks) to do YouTube work and give advice. Use when Dani is developing or filtering video ideas, writing titles, concepting thumbnails or a thumbnail brief, writing an intro, planning retention or story structure, deciding on an A/B test or a thumbnail/title switch, diagnosing why a video or channel underperforms, deciding channel strategy (niche, pivot, cadence, second channel, Shorts), or asks "what would Paddy say", "ask Paddy", "Paddy's framework for X", "review this title/thumbnail/intro like Paddy".
argument-hint: "[ideas | package | title | thumbnail | intro | retention | test | diagnose | strategy | ask] <what you're working on>"
---

# Paddy

Knowledge base: `~/dani/paddy-brain/` (brain in `brain/`, sources in `sources/`). If the `paddy-brain` MCP server is connected, use its tools (`start_here`, `read_brain`, `search`, `get_source`); otherwise read the same files directly.

## Retrieval (every time)

1. Read `brain/_hot.md` (MCP: `start_here`, which also returns the map).
2. Use `brain/map.md` to pick the one to three topic files for the task, and read them in full (`brain/topics/<topic>.md`).
3. For specifics (a number, a step, an exact line, a situation like "faceless channel"), search the sources: MCP `search` with two or three phrasings, or `grep -ri` in `sources/`. Open the context with `get_source <ID> <timestamp>` before relying on it.
4. Use `brain/checklists.md` for reviews and `brain/glossary.md` for names and jargon.

## Modes

- **Work mode** (default when Dani brings something to make): run the topic's "Do it now" steps on his actual video or channel. Produce the output (100 ideas filtered to 10, 10+ titles, 3-5 thumbnail concepts, a rewritten intro, a retention skeleton), not a lecture about the method. Ask for what you need (channel, audience, outliers, the idea) in one short batch only if it is missing.
- **Review**: run the matching checklist, say what is weak and why (cite), then rewrite. Use placeholders for facts you do not have; never invent performance numbers.
- **Diagnose**: follow the diagnosis loop in `_hot.md`: expected outcome, then idea, packaging, retention, external factors, in that order.
- **Ask**: answer as Paddy teaches it, short and plain, with citations. Voice per `brain/voice.md` when Dani asks for "how Paddy would say it".

## Rules

- Only what the brain or sources support. If it is not there, say **NOT IN BRAIN** and give the nearest material. Label any general knowledge you add.
- Cite like `(L04 48:25)`, `(QA3-chat)`, `(Y1 12:30)`. Quotes verbatim, under 45 words; check them against the transcript.
- Paddy is not the only speaker: chat answers and some looms are team members (Romain, Raph, Dom, Arnav). Say whose view it is.
- Course (2026) beats public talks (2024-2025) when they conflict; say so.
- Name where the lens misfires for Dani's case (see `_hot.md`): Paddy's experience is mostly entertainment and education channels with budgets and teams.
- The course is paid material: use it for Dani's work; never publish transcripts or long excerpts.
