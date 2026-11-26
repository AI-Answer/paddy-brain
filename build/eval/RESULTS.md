# Search evaluation (2026-11-26)

24 realistic questions worded the way a creator asks (`scripts/eval_search.py`). Two measures:
- **Passage usefulness**: every top-5 result scored blind (method hidden) by an LLM judge: 2 = directly answers, 1 = related, 0 = not useful. Average per result.
- **Topic file in top 5**: does a correct `brain/topics/` file appear in the top 5 (questions out of 24).

| Method | Usefulness | Topic file in top 5 |
|---|---|---|
| Keyword only (BM25, previous server) | 0.91 | 13/24 |
| Embeddings only (bge-small) | 1.12 | 7/24 |
| Hybrid, unclean index | 1.18 | 9/24 |
| Hybrid, clean index, no brain boost | 1.15 | 9/24 |
| **Hybrid, clean index, brain boost 1.3 keyword / 1.2 fusion (shipped)** | **1.10** | **17/24** |
| Hybrid, clean index, brain boost 1.3 / 1.5 | 1.00 | 18/24 |

Clean index = raw student chat logs dropped (team Q/A summaries kept), brain sections embedded in pieces of about 110 words.
The shipped setting trades a little passage usefulness for much better routing to the organised topic files, which is what the skill reads. Differences under about 0.05 are within noise for 24 questions.

Cost: +170 MB dependencies, 64 MB model, 4 MB cache; first build about 6 minutes once; queries 5-12 ms.
Raw data: `results.json`, `judge.md`, `judge2.md`, `scores.tsv`.
