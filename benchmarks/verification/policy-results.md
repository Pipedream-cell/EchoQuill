| Policy | Frozen TP / FP / FN | Forced approvals TP / FP / FN |
|---|---:|---:|
| Host only | 8 / 0 / 1 | 9 / 9 / 0 |
| Whole segment, hard 0.80 | 3 / 0 / 6 | 3 / 2 / 6 |
| Whole segment, hard 0.50 | 3 / 0 / 6 | 4 / 2 / 5 |
| Focused sentence, hard 0.80 | 4 / 0 / 5 | 5 / 1 / 4 |
| Advisory only | 8 / 0 / 1 | 9 / 9 / 0 |
| Structured checks + advisory | 8 / 0 / 1 | 9 / 7 / 0 |

Both columns use the same 18 labeled candidates. Frozen replay reuses the v5.0 publication decisions. Forced approval admits every candidate before applying the policy. A flagged claim still counts as published. The new policy recovered five supported claims on frozen replay. Under forced approval it admitted seven unsupported claims, versus two under the old hard gate. These are development fixtures used to design the policy. Generalization to unseen meetings remains unmeasured.

Reproduce with the pinned verifier configured by running `python benchmarks/verification/policy_replay.py`. [Individual outcomes and excerpts](policy-replay.json)
