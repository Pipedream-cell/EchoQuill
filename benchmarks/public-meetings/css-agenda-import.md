# v1.56: structured agenda import and bounded handoff evidence

The structured import comparison uses the previous shared-scope candidate (00a5058) against v1.56 saved-HTML import. Each arm receives the same complete agenda text and fixed upstream approval. The current importer provides explicit structural ends for complete official-style scribe HTML: plain text does not receive those ends by inference. Later-meeting conflict checks still retain the entire ledger. The imported layout is not a guarantee that a downloaded document is authentic.

| Real complete CSS contexts | Before correct / false admitted | After correct / false admitted |
| --- | ---: | ---: |
| Existing five correct and nine false | 4/5 · 0/9 | 5/5 · 0/9 |
| Additional three broad claims and three false controls | 0/3 · 0/3 | 2/3 · 0/3 |
| Targeted “remaining discussion” wording for #12803 and two false controls | 0/1 · 0/2 | 1/1 · 0/2 |

- #11926: explicit HTML agenda end establishes the boundary. The overflowing model prompt is retried using a verbatim title/issue header and handback; the full later-meeting scan remains in force.
- #12437 and #12324: the normalized link and topic grammar plus narrowly recognized committed handback clauses are sufficient.
- #12803: the whole-issue phrasing stays withheld because the meeting had already decided a submatter. The bounded “remaining discussion” statement is supported instead.

These suites reuse the documented hard cases and are not independent release acceptance. No erroneous claims in any of the shown forced-approval replays entered formal notes. Regression replay retains 9/9 for earlier stress data, 8/9 for fixed archived upstream approvals, and 10/10 for the complete Fed set, with no false approvals. The earlier plain-text complete CSS fixture remains at 4/5; the fifth recovered result requires an explicit saved-HTML boundary. 78 unit tests passed, including negative phrasing, invalid/truncated HTML, a later rescission outside the cited agenda, and an unrecoverable model contradiction.

Reproduce using saved HTML in the comparator's css-source/ and css-extra/ subfolders, and set ECHOQUILL_NLI_MODEL to the existing pinned optional verifier:

```sh
git worktree add --detach ../prior-css 00a5058
python benchmarks/public-meetings/compare_css_agenda_import.py ../prior-css . local_html_parent results.json
python -m unittest discover -s tests
```

See [the release replay](v1.56.md) for the comparison with v1.54 and v1.55.
