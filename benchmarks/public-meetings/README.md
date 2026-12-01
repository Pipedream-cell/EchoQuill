# Public meeting records

Can a reader trust the decision that makes it into the notes? This test gives each system the same passage from official English-language minutes and three candidate statements. The systems must decide which statements the passage supports. Nine of the 18 candidates are supported. The other nine are authored distractors.

## Records

| Meeting | What a mistaken note might confuse |
| --- | --- |
| [Federal Reserve, September 18](https://www.federalreserve.gov/monetarypolicy/fomcminutes20240918.htm) | A dissenter's preferred cut and the adopted range |
| [Federal Reserve, November 7](https://www.federalreserve.gov/monetarypolicy/fomcminutes20241107.htm) | The direction of a rate change and the vote |
| [Federal Reserve, December 18](https://www.federalreserve.gov/monetarypolicy/fomcminutes20241218.htm) | A preference for holding rates and the committee decision |
| [W3C CSS, December 11](https://www.w3.org/2024/12/11-css-minutes.html#7444) | A discussion returned to the issue tracker and an approved feature |
| [W3C DID, October 10](https://www.w3.org/2024/10/10-did-minutes.html#e3b0) | The intended publication date and the latest permitted date |
| [W3C CSS, November 13](https://www.w3.org/2024/11/13-css-minutes.html#e861) | Working drafts, recommendation status and editor changes |

All six meetings took place in 2024. Each input contains selected paragraphs or one agenda section. The manifest records the original URL, passage selector, normalized text digest, evidence excerpt, candidate statements and labels. The host receives the passage and candidate statements. The runner shuffles meeting order and keeps the labels for scoring. [Manifest](manifest.json)

## Results

| Arm | Correct | Published F1 | False published | Flagged (true / false) | Unflagged precision / recall | Median seconds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| plain | 10/18 | 69.2% | 8 | 0 / 0 | 52.9% / 100.0% | 2.37 |
| v1.0 | 17/18 | 94.1% | 0 | 0 / 0 | 100.0% / 88.9% | 11.90 |
| v5.0 | 17/18 | 94.1% | 0 | 0 / 0 | 100.0% / 88.9% | 11.79 |
| v5.2 | 17/18 | 94.1% | 0 | 8 / 0 | n/a / 0.0% | 12.25 |

The three skill versions omitted the same supported claim about the September target range and published zero distractors. v5.2 flagged all eight supported claims it published, including the November vote with no dissents. Reviewing every published claim adds work for the reader. On this sample, the extra verifier brought no gain in published accuracy.

Accuracy counts correct inclusions and correct omissions. Published F1 scores the supported class. A claim visible in the v5.2 review section counts as published. The unflagged columns score the claims a reader sees outside that section. The flag counts show how often a warning affected a supported or unsupported claim.

One seeded run per arm used the local qwen3-vl:4b host. Each tag supplied its own skill instructions and renderer. v5.2 had the local mDeBERTa verifier enabled. Time is the median per passage across six cases, including host selection, any host review and rendering. The first eligible case includes verifier initialization. Downloads and source preparation are excluded. Cached prompts and local load can affect timing. [Host settings and scoring protocol](../verification/README.md)

The sample covers two institutions, published English minutes and prewritten claims. It measures factual selection on those excerpts. Free-form note quality, audio transcription, long-meeting recall and generalization to other organizations require separate tests.

## Reproduce

From the repository root, install the input preparation dependencies and generate the verified fixture. An upstream passage change fails the digest check.

```sh
python -m pip install requests beautifulsoup4
python benchmarks/public-meetings/prepare.py public-input.json
git worktree add --detach ../eq-v1 v1.0
git worktree add --detach ../eq-v5 v5.0
git worktree add --detach ../eq-v52 v5.2
```

Start the local Ollama host with qwen3-vl:4b available. Set ECHOQUILL_NLI_MODEL to the verifier directory for the v5.2 run. [Verifier setup](../../.agents/skills/echoquill/references/nli.md)

```sh
python benchmarks/verification/run.py plain . benchmarks/public-meetings/plain.json --cases public-input.json
python benchmarks/verification/run.py v1.0 ../eq-v1 benchmarks/public-meetings/v1.0.json --cases public-input.json
python benchmarks/verification/run.py v5.0 ../eq-v5 benchmarks/public-meetings/v5.0.json --cases public-input.json
python benchmarks/verification/run.py v5.2 ../eq-v52 benchmarks/public-meetings/v5.2.json --cases public-input.json
python benchmarks/public-meetings/report.py
```

The four JSON reports in this directory record the case order, selected and published candidates, review flags, host token counts and elapsed time.

## Trial of review priorities

We replayed the same six records against tagged v5.2 and the trial verifier, keeping the host selections fixed. Of the eight supported statements the host published, v5.2 marked all eight for individual review. The trial marked five for individual review and grouped three under a shared inconclusive-background heading. Those three included the November vote with no dissents. Each still has an evidence link. The number independently verified remained zero.

We also forced host approval of all 18 candidates to test the cost of lowering alert priority. Of the nine unsupported claims, seven retained individual warnings and two moved to the inconclusive group. Both had neutral NLI judgments. One incorrectly said the target range was unchanged, and the other described an open font-sizing discussion as settled. Neither was marked verified. On the separate eight-case temporal regression set, all four unsupported decisions stayed outside trusted project memory and three of four supported decisions entered it.

This replay isolates review routing. It does not measure new end-to-end latency or summary accuracy. All public-meeting candidates were represented as background items, which makes these results sensitive to the item types an assistant assigns. The six development records were used to design this change.

With the inputs and verifier configured as above, reproduce the individual judgments with:

```sh
python benchmarks/public-meetings/replay.py ../eq-v52 public-input.json old-replay.json
python benchmarks/public-meetings/replay.py . public-input.json trial-replay.json
```

[Trial verdicts and model scores](priority-replay.json)

## Typed evidence trial

With the same v1.54 host approvals and independent model, formal notes recovered 5 of 9 supported claims (previously 0 of 9). These covered the September upper bound, the December reserve balance rate, the November dissent count, and both publication dates. The original 9 distractors and 10 additional single-detail mutations yielded zero formal claims. The model threshold remains 0.80. These are development cases from six English records. The worded policy preferences, issue-tracker referral and working-draft decision still require review. [Per-claim judgments](typed-trial.json) · [Additional mutations](typed-mutations.json)
