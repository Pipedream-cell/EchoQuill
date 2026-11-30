# Temporal review and memory evaluation

Eight new authored cases (four true, four false) were kept separate from the earlier 18 candidates. The host was forced to approve every claim. The optional classifier ran locally. Each case passed through Markdown rendering, a fresh SQLite import, and the current-decisions and disputes queries. Disputed text remains visible in the document with an inline warning.

| Measure | Result |
|---|---:|
| Precision of trusted decisions | 3/3 |
| Recall of true decisions in trusted memory | 3/4 |
| Trusted F1 | 0.857 |
| Risk detection recall among false claims | 4/4 |
| False alarm rate among true claims | 1/4 |
| Unflagged publications among false claims | 0/4 |
| False decisions among trusted SQLite records | 0/3 |

The two later reversals were flagged even though only the initial statement was cited. The archive-copy case also triggered a warning and was excluded from trusted memory. This small synthetic regression set is an internal evaluation with forced approvals, separate from the historical host-generation benchmark. It does not estimate real meeting performance.

Run `python benchmarks/verification/temporal_review.py` with the pinned NLI model configured. [Inputs](temporal-holdout.json) · [Markdown and audit observations](temporal-observations.json)
