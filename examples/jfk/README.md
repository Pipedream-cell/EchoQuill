# Historical recording test

EchoQuill transcribed an 11.00-second excerpt of John F. Kennedy's January 20, 1961 inaugural address. The clip comes from [whisper.cpp](https://github.com/ggml-org/whisper.cpp/blob/master/samples/jfk.wav). The reference is the corresponding sentence in the [U.S. National Archives transcript](https://www.archives.gov/milestone-documents/president-john-f-kennedys-inaugural-address#transcript).

**Result:** All 22 reference words matched in order after lowercasing and extracting alphabetic words. There were zero insertions, deletions, or substitutions (word error rate 0/22). Punctuation differed. This is a single short English speech excerpt with one speaker and no spoken figures.

**Brief:** Kennedy asks Americans to consider how they can serve their country. The source segment spans 0.00–10.36 seconds. [Raw ASR](source.json) · [Rendered brief](notes/汇报简报.md) · [Source log](notes/核对记录.md)

## Reproduce

Download the linked WAV as jfk.wav. Its SHA-256 is `59dfb9a4acb36fe2a2affc14bacbee2920ff435cb13cc314a08c13f66ba7860e`. From the repository root, with the multilingual base model cached locally, run:

```sh
python .agents/skills/echoquill/scripts/prepare.py jfk.wav runs/jfk/source.json --offline --language en
python .agents/skills/echoquill/scripts/render.py runs/jfk/source.json examples/jfk/draft.json runs/jfk/notes
```
