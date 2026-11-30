# Benchmark results

One seeded run on six authored transcripts. [Protocol and environment](README.md)

## Candidate selection

| Arm | Correct / 18 | TP | FP | FN | F1 | Median s / case | Total tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| plain | 14/18 | 8 | 3 | 1 | 0.800 | 2.30 | 680 |
| v1.0 | 17/18 | 8 | 0 | 1 | 0.941 | 10.13 | 27214 |
| v5.0 | 17/18 | 8 | 0 | 1 | 0.941 | 10.51 | 39957 |
| v5.1 | 12/18 | 3 | 0 | 6 | 0.500 | 10.44 | 40016 |

## Short-answer extraction

| Arm | Exact before review / 6 | Exact published / 6 | Published / 6 | Median s / case |
|---|---:|---:|---:|---:|
| plain | 6/6 | 6/6 | 6/6 | 2.22 |
| v1.0 | 6/6 | 6/6 | 6/6 | 4.99 |
| v5.0 | 5/6 | 5/6 | 5/6 | 4.96 |
| v5.1 | 5/6 | 2/6 | 2/6 | 4.92 |

Forced approvals: withheld 7/9 unsupported claims. Retained 3/9 supported claims.

The base host made three false inclusions on candidate selection. The v1.0 and v5.0 host reviews removed all false inclusions but omitted one supported claim. With independent NLI, the v5.1 run withheld five additional supported claims. Its F1 fell from 0.941 to 0.500. No version gained an advantage on the six exact-answer questions.

## NLI stress test

Forced approvals supplied nine supported and nine unsupported claims to the publication gate. Under the 0.80 entailment threshold it blocked seven unsupported claims and retained three supported claims. It accepted two incorrect Mandarin claims about the final draft deadline and the rollout across both buildings. It also flagged the checked-in budget example for review when the transcript expressed an amount in ten-thousands and the notes expressed it in yuan. These errors led to keeping the gate opt-in for v5.1.

The median NLI gate time after the first stress-test claim was 14.1 ms per claim on CPU. The first claim took 1.43 s including model initialization. Whole-workflow times above also include host generation and review.

[Claim-level NLI results](stress.json)
