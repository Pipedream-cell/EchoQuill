# A 90-second earnings call

We ran EchoQuill on **00:00–01:30** of Monro's fiscal Q3 2020 earnings call, recording 4320211 in Rev's Earnings-21 dataset. This is a continuous excerpt with a handoff between speakers. [Source audio](https://github.com/revdotcom/speech-datasets/blob/c05ab6fd8b4b627d123c922a22a39e993dd37635/earnings21/media/4320211.mp3) · [Human reference](https://github.com/revdotcom/speech-datasets/blob/c05ab6fd8b4b627d123c922a22a39e993dd37635/earnings21/transcripts/nlp_references/4320211.nlp)

**Raw transcription:** faster-whisper 1.2.1, multilingual base, CPU int8, language en, offline. EchoQuill produced 24 segments. Against 235 reference words there were 12 word edits, a word error rate of **5.1%** before corrections. This score applies to this excerpt only.

**Scoring:** Compare the reference from the opening greeting through the first mention of the earnings release. Lowercase, expand the keypad symbols for star and zero, tokenize alphanumerics retaining internal apostrophes, and use word-level Levenshtein distance. URL formatting and spelled-out path separators can count as differences.

**Brief produced:** The company opened its fiscal Q3 2020 call and scheduled questions for later in the call. The presentation included forward-looking statements, and actual results could differ materially. The first 90 seconds contain no reported revenue or profit figures.

**Correction:** The raw transcript gave the surname as “Mahalin.” EchoQuill used the supplied human reference to record “Mulholland” in its correction log. The fiscal quarter and warning were preserved. The company name and spoken URL also caused recognition errors.

To repeat the test, decode the source MP3 to 16 kHz mono PCM, take its first 1,440,000 samples, then run the skill's prepare.py with --language en --offline. The WAV used in this run had SHA-256 `36ff9c48ab13071762742196fab80a32a5a7b656168191b04f71efe68034c955`.
