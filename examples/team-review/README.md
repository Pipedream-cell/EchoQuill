# Two-voice recording check

This fictional meeting uses two synthesized voices. The English speaker proposes opening both buildings. The Mandarin speaker interrupts to say the proposal has not been approved. The English speaker then approves Building 1 only and assigns the checklist to Alex for Friday. The Mandarin speaker says the budget is unconfirmed. The English speaker asks whether it was 15,000 or 50,000 and defers to Finance.

The tracks for the first interruption overlap by 0.65 seconds. We transcribed the WAV locally with the multilingual base model and English selected as the primary language. The transcript captured the final scope, owner, deadline, and two possible amounts. It missed the first Mandarin interruption and partly mistranscribed the second. The surviving English statements support the minutes. The source log preserves the raw transcript, including its errors.

[Listen](team-review.wav) · [Inspect raw ASR](asr.json) · [Try the subtitles](meeting.srt) · [Read the English minutes](notes/minutes.en.md)

The English minutes use the checked editorial draft with English headings. To replay the standard renderer from the repository root, choose a new output folder:

```sh
python -X utf8 .agents/skills/echoquill/scripts/render.py examples/team-review/asr.json examples/team-review/draft.json runs/team-review --audio examples/team-review/team-review.wav
```
