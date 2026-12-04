# Local candidate: CSS Working Group workflow checks

The new check handles two narrowly sourced facts: discussion explicitly sent back to an identified GitHub issue, and a formal resolution authorizing a new Working Draft. It requires the issue anchor and a recorded close/transition for the former, and a corroborated resolution naming the same document for the latter. The rule can resolve model abstention but not contradiction, an unassessed input, host rejection or an ASR/timeline conflict. It does not equate an approved draft with an already published draft or a Recommendation.

| Forced upstream approval replay | v1.55 correct/incorrect in body | Candidate correct/incorrect in body |
| --- | ---: | ---: |
| Original 18 claims (9 true, 9 false) | 7 / 0 | 9 / 0 |
| Four separate CSS agenda sections (5 true, 9 false) | 0 / 0 | 4 / 0 |

Both last misses from the original corpus passed. The independent return-to-issue claim for issue 11926 remained withheld: the section records the handback but lacks the explicit closing or next-topic marker required by this candidate. The held-out set consists of public scribe-formatted sections, not arbitrary complete meeting transcripts. These counts are not production accuracy estimates. The test suite has 65 passing tests, including wrong issue IDs, unsupported document names, a conditional handback, nested/fake resolutions, wrong publication-stage claims, and a later rescission.

The held-out labels were set before implementing the change. See the [frozen cases](css-workflow-holdout.json) and [per-claim results](css-workflow-candidate.json), which contain source URLs and digests. To reproduce, prepare the public input and model as described in the benchmark README, then run:

```sh
git worktree add --detach ../echoquill-v155 v1.55
python benchmarks/public-meetings/compare_css_workflow.py ../echoquill-v155 . public-input.json css-results.json
python -m unittest discover -s tests
```

This candidate was not deployed or tagged.
