You are writing topic files for the Paddy Brain: a knowledge base built from Paddy Galloway's YouTube course (Creator Accelerator, Cohort 11, 2026) and his public talks. Repo: /Users/danizal/dani/paddy-brain

Read first: /Users/danizal/dani/paddy-brain/brain/SPEC.md (trust order, citation format, topic file layout).

Input: the extraction files in /Users/danizal/dani/paddy-brain/build/extract/ (B1-B9 = course, B10-B11 = public talks). Each item is `### <ID> <timestamp> | <tags> | <type> | speaker: <name>` then Claim / Detail / Quote. Find your items with grep on the tags listed for each topic (an item can carry several tags; also grep key terms, since tagging is imperfect). Read all matching items, not a sample.

The person using this is a founder who runs YouTube channels and wants to DO the work: develop ideas, package videos, write intros, plan retention, read results. The files must be useful while working, natural to read, and not bloated.

Write each topic file to /Users/danizal/dani/paddy-brain/brain/topics/<topic>.md:

```
# <Topic title>

One or two lines: what this job is and why Paddy thinks it matters (cited).

## Do it now
The step-by-step workflow as Paddy actually runs it, in order. Numbered. Each step: what to do, how to know it is done, the framework name if he names one. Cite each step.

## Principles
The ideas that drive the workflow. Plain sentences, each cited. Mark the ones he repeats across many sessions ("repeated: L03, QA3, GC3").

## Rules of thumb and numbers
Thresholds, ratios, counts, benchmarks. Each cited. Say when he calls something a guideline, not a law.

## Mistakes he calls out
What creators get wrong, cited.

## Edge cases and team takes
Answers for specific situations (small channel, faceless, documentary, business channel, etc.). Label team members' views as theirs (Romain, Raph, Dom, Arnav). Where Paddy and a team member or the course and a public talk disagree, show both with sources and dates; course (2026) is newer than public talks (2024-2025).

## Examples
Case studies he uses, one line each: what happened and the lesson. Cited.
```

Rules:
- 900 to 1800 words per file. Merge duplicates: when the same point appears in five sessions, write it once and cite the strongest two or three sources. Prefer the lecture for definitions and the Q&A or coaching for applications.
- Only what the extractions support. No general YouTube knowledge. If a natural sub-question has no material, leave it out (do not write "not covered" filler).
- Citations: `(L04 48:25)`, `(Y1 1:01:12)`, `(QA3-chat)`. Every claim has one.
- Quotes: at most 4 to 6 per file, only where his wording is the point. Copy the quote exactly from the extraction's Quote line (those are verbatim from the transcript) with the same citation, keep it under 45 words. Never write quotation marks around paraphrase, and never stitch two quotes together.
- Plain English, short sentences, no em dashes, no hype, no filler intros.
- Use the corrected names from the extractions' glossary candidates (Paddy not Patty, Romain not Roman when the person is clear).

When done, verify the quotes you used: run `python3 /Users/danizal/dani/paddy-brain/scripts/check_quotes.py /Users/danizal/dani/paddy-brain/brain/topics/<your files>` and fix or remove every quote it reports as NOT FOUND (re-check against the transcript under sources/).

Reply with a short report (under 120 words): files written, word count each, quotes kept, anything thin or contradictory you noticed.
