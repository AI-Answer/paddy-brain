# Brain spec

How the Paddy brain is built, so extraction, synthesis and future refreshes stay consistent.

## Sources and trust

`sources/catalog.md` lists every file. Trust order:

1. **transcript** (`sources/course/<ID>/transcript.md`, `sources/public/Y*.md`): what was said. Primary. Only these can be quoted.
2. **page** (`<ID>-page`): posts by the course team (links, prompts, guides).
3. **chat** (`<ID>-chat`): summarised answers to student questions, almost always by team members (Romain, Raph, Dom, Arnav, Brittany, Jordan), not Paddy. Cite as the team member's view.
4. **notes** (`<ID>-notes`): AI summaries of a session. A map to find things. Never cite as evidence or quote.

Course: Paddy Galloway's Creator Accelerator, Cohort 11 (2026). Session ids: `L00`-`L06` lectures (week 0-6), `QA1`-`QA5` Friday Q&A, `GC1`-`GC5` Wednesday group coaching, `US1`-`US2` Ultimate Sessions (live channel diagnosis), `XL1`-`XL5` bonus looms, `XP1`-`XP6` bonus pages, `XS1`-`XS5` executive summaries, `ST1`-`ST3` onboarding. `Y1`-`Y7` are public YouTube talks and interviews (2024-2025), used to confirm or contrast the course.

Transcripts have no speaker labels. Attribute by context: Paddy runs lectures and most Q&A; Romain co-hosts Q&A; team members (Dom, Arnav, Raph, Romain) run some looms and segments. When unsure, write `speaker: unclear`.

## Citations

- Transcript: `(L04 48:25)`. Public: `(Y1 01:12:05)`. Secondary: `(QA3-chat)`, `(XP6-page)`.
- Quotes: verbatim from a transcript, under 45 words, in double quotes, followed by the citation. `scripts/check_quotes.py` must pass.
- No quotation marks around paraphrase. A claim built from several sources says `(inferred from L02, GC2)`.

## Concept tags

Every extracted item gets one or more tags. Concept files in `brain/concepts/` follow these tags.

| tag | covers |
|---|---|
| `algorithm` | how recommendation works, CTR / AVD / satisfaction, "the algorithm is the audience", momentum, subscribers, search vs browse, traffic sources |
| `audience` | clusters, TAM, audience personality, avatar, core / casual / new viewers |
| `channel-strategy` | through line, niche, 80% overlap rule, phases (establish, experiment, double down), sandwich method, bridges, pivots, rebrands, second channels, upload cadence, quality level, video length, home run strategy, consistency |
| `ideation` | idea sets the ceiling, 0-100-10-1, idea sources (internal, external, original), outliers, criteria, one-pagers, repeat / staircase / twist, idea variables, ideation sheet, hypothesis log, 1of10 |
| `packaging` | clickbait theory, 3 stages of packaging, packaging workflow, the 15 principles, concept vs design, planning packaging before filming, packaging matching content |
| `titles` | title rules and frameworks (emotion / interest / uniqueness), wording, length, framing, title testing |
| `thumbnails` | thumbnail rules, three-question framework, viral formats, ethical stealing, briefs, photo shoots, faces and expressions, thumbnail branding, design details |
| `testing` | A/B tests, launch vs catalog switching, expected outcome, playbooks, reading test results |
| `intros` | intro formula, first 30-60 seconds, delivering on the promise, roadmap, intro examples |
| `retention` | retention principles, reading retention graphs, story structures, skeleton, retention devices, pacing, editing, scripting, length |
| `analytics` | diagnosing performance, expected outcomes, postmortems, performance curves, small samples, which metrics matter |
| `shorts` | Shorts algorithm and strategy, short-form to long-form |
| `business` | monetization, sponsorships and pricing, offers, CTAs and their placement, brand deals, dubbing, business channels, off-platform links |
| `ai-and-tools` | AI in scripting, thumbnails and ideation, staying human, tools (1of10, vidIQ, Higgsfield, ChatGPT prompts) |
| `workflow` | time allocation, team, production process, habits of successful creators, mindset, flops, consistency, burnout |
| `case-study` | a named channel or video used as an example (add the topic tag too) |

## Extraction item format

```
### <ID> <timestamp> | <tags> | <type> | speaker: <name>
Claim: one plain sentence, paraphrased.
Detail: steps, numbers, conditions, examples (optional, short).
Quote: "verbatim, under 45 words" (optional; only if it lands the point; exact text from the transcript)
```

`type` is one of: `framework` (a named or structured method), `rule` (a decision rule or principle), `position` (a stance on a common question), `tactic` (a concrete how-to), `number` (a figure, threshold or benchmark), `story` (case study or anecdote), `definition`, `warning` (a mistake to avoid or a limit of the advice), `prompt-or-template` (a reusable prompt, template or checklist).

## Brain files (built from extractions)

Organised by the job you are doing, not by source. Each topic file is one job, so there is no duplication between "frameworks", "concepts" and "playbooks". Keep it lean: what Paddy repeats and what changes a decision. Cut restatements, housekeeping and generic advice.

| file | content |
|---|---|
| `brain/_hot.md` | read first, every time (600-900 words): who Paddy is, his mental model in a few lines, the rules he decides by (with quotes), the order he works in, his diagnosis questions, where this lens misfires |
| `brain/map.md` | routing: question or task → topic file, plus every named framework → the file that holds it |
| `brain/topics/<topic>.md` | one per job (900-1800 words): **Do it now** (the step-by-step workflow as Paddy runs it), **Principles**, **Rules of thumb and numbers**, **Mistakes he calls out**, **Edge cases and team takes** (Romain, Raph, Dom, Arnav, labelled), **Examples** (case studies, one line each). Citations on every claim |
| `brain/checklists.md` | fast review lists: idea, title, thumbnail, intro, retention plan, test decision, channel diagnosis |
| `brain/voice.md` | how he explains: structure, phrases, analogies, short verbatim anchors |
| `brain/glossary.md` | caption errors, names and course jargon |

Topics: `algorithm-and-audience`, `channel-strategy`, `ideas`, `packaging`, `titles`, `thumbnails`, `testing`, `intros`, `retention`, `diagnosis`, `business`, `ai-and-workflow`. Shorts material goes in `channel-strategy` (and `algorithm-and-audience` for how the Shorts feed works).
