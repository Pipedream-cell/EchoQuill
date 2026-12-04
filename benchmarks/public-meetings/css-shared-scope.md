# Local v1.56 candidate: shared CSS agenda identity

A supported CSS workflow claim now uses the same topic resolution for source proof and follow-up conflicts. The classifier audit, host rejection, actual contradictions, and unassessed inputs are still preserved. Unrelated topics require an explicit scribe issue marker, not just a separate paragraph. An explicit reference to the original issue or a formal decision for the same document still triggers review. Changes with an unidentified object are retained for review. No release or tag was applied.

| Same public text replay | Prior local candidate | Shared scope candidate |
| --- | ---: | ---: |
| CSS complete agenda context, true published | 1/5 | 4/5 |
| CSS complete agenda context, false published | 0/9 | 0/9 |
| CSS complete agenda context, critical-review claims | 11/14 | 8/14 |
| CSS isolated agenda sections, true published | 4/5 | 4/5 |
| Original stress replay, true/false published | 9/9 + 0/9 | 9/9 + 0/9 |
| Three additional complete CSS contexts with different return wording, true/false published | Not measured against the prior local candidate | 0/3 + 0/3 |

The rescued full-context claims concern issue 11798, CSS Display 4, and Web Animations 2. Issue 11926 remains withheld: there is no explicit closing marker in the selected source section. The additional complete CSS fixture intentionally leaves unfamiliar phrasing in scope; all three true claims were still withheld, so this change is not yet a general handback detector.

71 unit tests passed. Tests exercise other topics' changes, explicit cross-references, genuine revocations, a same-issue bot transition, unsupported document status, fabricated/quoted agenda markers, vague pronouns, and unchanged vetoes. Frozen benchmark labels and per-claim states are included. These are real public text replays with fixed upstream decisions, not audio or end-to-end accuracy measurements.

Reproduce from this checkout after preparing the original fixture and setting ECHOQUILL_NLI_MODEL:
```sh
git worktree add --detach ../eq154 v1.54
git worktree add --detach ../eq155 v1.55
python benchmarks/public-meetings/compare_real_meetings_v156.py ../eq154 ../eq155 . public-input.json css-scope.json --scope-extra
python -m unittest discover -s tests
```
