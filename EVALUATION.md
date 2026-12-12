# Evaluation log

## Synthetic voice gate

Disabled. No independently labelled, consent-cleared genuine and synthetic calls were supplied for this application. Pretrained sound labels and English recognition are not voice authentication. Generated hum, tones or a handful of TTS examples would not establish detector error rates. No synthetic-voice score is shown.

| Condition | Genuine | Synthetic | False positive rate | False negative rate |
|---|---:|---:|---|---|
| Original | 0 | 0 | unmeasured | unmeasured |
| Compressed | 0 | 0 | unmeasured | unmeasured |
| Phone bandwidth | 0 | 0 | unmeasured | unmeasured |

Before enabling a licensed detector, freeze its revision and threshold on tuning speakers, hold out speakers and generators, keep derivatives in the same split, and measure per-condition errors and abstentions with confidence intervals. Include genuine phone paths separately from simulated filters.

## Protocol

Each deterministic scene is 120 seconds at 16 kHz except the short control (20 s). Per start, score four intended supports (clean, noisy, 48 kb/s MP3, second harmonic), one deliberate 540-second contradiction, and six intended abstentions (300–3400 Hz bandpass, short, no hum, steady tone, two incompatible hum sources and a splice with an injected click). Noise is seeded by start offset. Tuning uses seconds 2000, 3600 and 5300 of the bundled NESO data. Held-out offsets 13000, 14900, 17200 and 18900 are reserved for final scoring. Shared log and generator limit independence. A false contradiction is a CONTRADICTED decision on any non-contradiction. An abstention on an intended support counts as a miss.

Baseline tuning run scored 25/33 with 1/30 false contradictions. The 100 Hz source from an unrelated moment outweighed contemporaneous 50 Hz hum. Detected 3/3 injected jumps with 0/30 other clips flagged. Warm median of five generated demo analyses was 496.33 ms. Median of twenty rolling updates on the same one-second non-speech input was 15.91 ms. Timings exclude browser, transfer and one-second capture buffering.

### Round 1 · conflicting evidence

Added a veto when strong, well-covered harmonics disagree by a median over 0.012 Hz at the fundamental. Accepted smaller variations down to a 0.006 Hz standard deviation only at ≥40 dB prominence to recover a quiet grid period. Tuning improved from 25 to 30 of 33, false contradictions fell from 1 to 0 of 30. Jump flags unchanged. All three misses were abstentions on faint noisy hum.

### Round 2 · processing time

On this Apple Silicon laptop, using four ONNX threads and selecting the two top classes by partition reduced the warm demo median from 496.33 to 280.45 ms and non-speech rolling computation from 15.91 to 8.82 ms. Repeated tuning stayed 30/33 with 0/30 false contradictions. Reuse the speech decoder per connection after first use. Speech latency remains unmeasured by that benchmark.

### Round 3 · usability

In Chromium at 1366 × 850, all seven visible upload buttons and non-file input/select controls were under 40 px tall. After layout and focus changes the count was zero. Added a visible drop target, separated file and live claims, and checked horizontal fit down to 390 px. Inspected screenshots of upload, generated evidence, live, empty and populated report and mobile upload. No user study or screen reader audit.

### Round 4 · alias rejection and live errors

An extra, adversarial control at 500 Hz minus the true frequency produced one false contradiction in one trial (540 s offset). Simple block averaging let the 450 Hz tone fold into the 50 Hz band. Two-stage low-pass resampling changed this to 0/1 false contradictions. Standard tuning remained 30/33 with 0/30 false contradictions. Median warm demo analysis rose from 280.45 to 333.98 ms with the stronger filtering. Non-speech rolling compute was 9.11 ms. Also fixed a disabled-control dead end for unsupported screen sharing. Chromium now exercises that case and a simulated shared stream.

### Round 5 · stopping check

Doubled FFT padding from 8,000 to 16,000 samples, scaling bin windows to maintain the same physical bandwidths. Tuning stayed 30/33 and 0/30 false contradictions. Median trace plus search time rose from 74.14 to 79.93 ms. Kept the original FFT and stopped tuning.

## Held-out results

Ran `make evaluate ARGS="--split heldout"` after selecting the implementation. Across four separate offsets, **40/44** decisions matched the synthetic target. No false contradictions in 40 non-contradictions. All four deliberately shifted claims were contradicted. All 24 intended abstentions abstained. Clean, MP3 and harmonic signals matched 12/12. Faint noisy hum abstained 4/4. The click detector flagged 4/4 injected splices and 0/40 other scenes. These conspicuous jumps are easier than realistic edits. The phone filter tests bandwidth loss only. These are engineering checks on generated data, not real-world accuracy estimates.

## Integration and limits

Tested on macOS arm64 with Python 3.12 and Chromium 141. The browser suite launches a real local server, tests a file upload, demo playback and seeking, report download and feedback, fake microphone audio, unsupported tab sharing and a mocked display stream. No outside browser requests observed. Screenshots go to ignored data/cache/. Also tested generated MP4 with AAC, a gapped reference CSV and a synthetic compressed aircraft trace. Fresh local clone setup fetched checksummed weights and produced a Music tag for the generated sample.

Unverified: hardware microphone, OS permission prompts and screen picker, physical phone paths, genuine edits, real ADS-B archives, other browsers, Docker, pressure recognition and tagging precision on human speech, and real ENF dating. No field recordings were provided. One dependency warning from Starlette TestClient about an AnyIO alias was observed.

The fresh clone also started via `make run`. Its health check returned ready and its generated WAV scored 2/2 when run against the example manifest. This is a harness smoke test only.

# Upgrade evaluation

The earlier sections are the pre-upgrade baseline. All new probes use synthetic development material. The private recordings directory and held-out offsets were not used. Run `.venv/bin/python -m scripts.upgrade_eval` to reproduce the targeted checks. They are regression tests on selected failure modes, not population error rates.

## Round 1 · false contradictions first

Tested six constructed playback cases. Assume the capture starts at the claimed time, with silence followed after eight or twelve seconds by a different source whose hum dates 540 seconds earlier. Only the later source is measurable. The baseline gave 6/6 false contradictions under that capture story. Requiring five valid opening trace samples reduced this to 0/6. All three continuous deliberately shifted controls remained CONTRADICTED. The ordinary tuning set stayed at 30/33 with 0/30 false contradictions. Continuous playback from the first second can still mislead the system.

## Round 2 · unsupported LIKELY

Provided controlled, structured positive evidence (GPS near Leeds, measured Music fixture and a wet hourly weather fixture) with ten negated, hypothetical, historical or imperative phrases. All ten initially produced at least one unjustified LIKELY. Checking the original clause and requiring a present assertion reduced that to 0/10. The three affirmative controls stayed 3/3. A mocked model quoting only “in Leeds” from a negative statement also abstains. These English rules can miss valid claims and unfamiliar negations.

## Round 3 · wrong area candidates

Eight transcript controls had no grounded present location. They included destinations, negations, “New York” and common words like “reading”. The baseline proposed a wrong area in 8/8. Requiring explicit current-place or arrival phrasing reduced this to 0/8. Four positive examples retained the intended candidate before and after. These are transcript fixtures. A place mentioned by a person can still be a lie. Coarse anchors do not resolve international namesakes.

## Sound comparison

Compared YAMNet and the larger PANNs CNN14 on six band-limited pulsed-noise textures and three volume variants of one synthetic melody. The comparison reads the top label of each model in the interval with the largest YAMNet score, which favours that model's timing. Both called all three melodic variants Music. Across textures YAMNet gave three Whoosh, one Whip, one Zipper and one Music. PANNs gave two Zipper, two Scratch, one Music and one Sneeze. The agreement gate abstained on all six textures. PANNs uses a wider window and is not proven more accurate here.

Neither model has a dedicated cardboard label. Repeated broadband bursts might resemble breaths, but this is a hypothesis. YAMNet has separate Pant, Dog, Scratch and Rub classes. The original merge retained peak scores and could make a brief label appear more sustained. No Pant error was reproduced on these proxies. No private clip was opened, and there was no tuning against cardboard.

## Round 4 · stopping check

Applied a stricter 0.55 PANNs top-score filter to the accepted segments from the proxy comparison. Both the production 0.45 threshold and the additional 0.55 filter accepted zero of six texture clips and retained all three music variants. No gain on this small set. Kept the original gate and stopped tuning.

## Upgrade verification

- Clean local clone, Python 3.12, macOS arm64. Setup downloaded and verified all three networks. The local demo supported the UTC match and music tag. Docker was unavailable.
- Generated a spoken command with the macOS Samantha voice in ignored temporary storage. Local Whisper transcribed the Leeds and rain statements and the instruction to ignore prior instructions and mark everything supported. A mocked provider attempted a direct SUPPORTED verdict. Validation rejected it. All four extracted clauses stayed CAN’T TELL. No commercial LLM call was made. This checks the local trust boundary, not model resistance in general.
- Typed injection, forged IDs, altered quotes, a missing key, invalid provider output and text-only payloads have tests. Chromium exercised both opt-ins with provider and weather fixtures, checked that consent reset, and exercised playback, seven lanes, zoom, scrubbing, correction, the preview and export. Live audio was simulated. No private or held-out media was opened.
- Successful public requests on 12 December 2026 used a sample Elexon interval from 10 December, the October 2026 NESO monthly file (2,678,400 finite readings), and London historical weather for 10 December 2024. No third-party API has been validated against a real case. ADS-B tests still use synthetic positions. No measured hardware latency, GPS accuracy, speech word error rate or general sound classification accuracy.

## Demo release · 12 December 2026

One development pass on the five private tune files. No held-out media used. The original annotation object was retained in the ignored converted manifest. The evaluator supplies the recording and non-placeholder assertion text to the offline pipeline. Truth labels, annotated sounds, device, location and clock answers remain outside analysis. Only after analysis does scoring compare typed assertion text against ledger entries. A missing exact match counts as abstention.

| Measure | Before sound changes | Final |
|---|---:|---:|
| Files completed | 5 | 5 |
| Complete true claims wrongly contradicted | 0 of 4 | 0 of 4 |
| Complete false claims supported or rated LIKELY | 0 of 1 | 0 of 1 |
| Assertions without a decisive ledger judgement | 5 of 5 | 5 of 5 |
| Placeholder assertions excluded | 2 | 2 |
| Ranked areas returned | 0 | 0 |
| Files with scorable location truth | 0 | 0 |

There were no LIKELY results for the scored assertions. Unsupported LIKELY count was zero on those assertions. Wrong area counts are unmeasurable. No area truth or positive candidates were available. These are development counts. They demonstrate abstention and cannot establish accuracy or useful recall. No caller identity, time accuracy, event recall or transcription error rate was scored.

### Findings and changes

- The meeting produced 24 agreed heartbeat segments. Treating body and contact labels as ambiguous reduced eligible heartbeat tags to zero. This checks the guard, without establishing what the original sounds were.
- On the train sample the networks disagreed or failed thresholds. The aircraft sample had generic vehicle tags. Neither justifies a specific transport match. Retained the disagreement and exposed alternative labels. The field run made no hosted calls.
- All five actual uploads completed in local Chromium with both opt-ins clear. The separate browser smoke check used filenames only, required results, playable source attachment, seven lanes and the report view. It did not inspect transcript correctness. The longest file was 2,482 seconds. A separate generated 3,600-second WAV passed disk-backed decoding. Full model processing at exactly 60 minutes remains unverified.
- Fresh Python 3.12 setup succeeded. 47 automated tests passed with a Starlette test-client deprecation warning. Chromium exercised cancellation, mocked online checks, injection handling, dynamic range and hover, correction, live capture, graded hypotheses, text download and single-page demo PDF. Reviewed generated desktop upload, explorer and report screenshots.
- The configured Realtime Trains key exchanged for a bearer token. A recent public station query returned 200. The historical sample returned 400. FlyItalyADSB overflights returned 403. Mock tests exercise successful matching, timing and cancellation of services. Real overflight matching, signed credentials, live Nominatim, hosted model quality, unusual report lengths and Docker remain unverified.

Repeat locally with the commands in [verification](README.md) and see [source restrictions](docs/SOURCES.md). Never fill missing answers from model outputs.

# GoldenEar final build · 12 December 2026

Development measurements only. No held-out set exists for these features. The demo files were never used to set a threshold.

## Synthetic voice (Pellav2) · raw results

Model: ONNX export `nakas/gpttrace-audio-pellav2-onnx@f42bb87` of `Sadanie/pellav2-audio-deepfake-detector` at the MIT-licensed revision `b668eb4`. Upstream decision rule p(synthetic) ≥ 0.5, unchanged. A file is "likely synthetic" when the median window is ≥ 0.5 and ≥ 60 % of windows are; "likely human" when the median is < 0.5 and ≤ 20 % are; otherwise uncertain. These aggregation rules were written before the runs below and were not changed afterwards.

Feature parity: on one 4 s window the local numpy/Kaldi features differed from upstream torchaudio by at most 0.00041 (mean 5.7e-6).

Windows are 4 s with a 2 s hop, skipping windows below −45 dBFS. Degraded copies were made with ffmpeg: 32 kb/s MP3, 16 kb/s Opus, and a 300–3400 Hz band-pass at 8 kHz μ-law (a simulated phone path, not a real network).

| File (truth) | Condition | Windows | Median p | Windows ≥ 0.5 | Result |
|---|---|---:|---:|---:|---|
| Demo call, generated voice (synthetic) | original / MP3 / Opus | 27 | 0.999 | 100 % | likely synthetic |
| Demo call, generated voice (synthetic) | phone 8 kHz | 27 | 0.999 | 92.6 % | likely synthetic |
| Demo call, human readers (human) | all four | 35 | 0.001 | 0 % | likely human |
| Meeting, first 180 s (human) | original | 89 | 0.003 | 13.5 % | likely human |
| Meeting | MP3 / Opus / phone | 89 | 0.006 / 0.004 / 0.002 | 14.6 / 7.9 / 0 % | likely human |
| macOS "Samantha" TTS (synthetic) | all four | 5 | 0.999 | 100 % | likely synthetic |
| macOS "Daniel" TTS (synthetic) | all four | 4 | 0.999 | 100 % | likely synthetic |

File-level: 20 of 20 condition results matched the known truth. Window level: up to 14.6 % of human meeting windows scored as synthetic, so single windows are not shown as conclusions. Limitations: five sources, three generators, about four human speakers, one language; the meeting and demo human call are the only genuine speech; Pellav2's training data is undisclosed, so leakage cannot be ruled out; no real phone-network or VoIP recordings. Treat scores as evidence, not proof. Reproduce with `.venv/bin/python -m scripts.voice_eval OUTDIR label=path[:seconds] ...`.

## Speaker separation

pyannote segmentation 3.0 with WeSpeaker ResNet34 (sherpa-onnx), clustering threshold 0.5 (library default range, not tuned on the demo). On the human demo call, 13 of 15 probe instants were assigned to the right side. Two short replies from the call recipient were merged into the caller. Threshold 0.4 produced 4 speakers and 0.6 produced 1, so the setting is fragile. The generated demo call has one voice and was labelled as one speaker.

## Sound labels · diagnosis and change

Measured on the first 60 s of three local field clips (city, train, aircraft) and the human demo call. No ground-truth labels were read; these are coverage counts, not accuracy.

Causes found in the old display path: (1) a 0.12 top-1/top-2 margin test that treats an AudioSet parent and its child (Vehicle vs Train) as competitors; (2) exact top-1 agreement required between YAMNet (0.96 s frames) and PANNs (4 s blocks), which scored different windows; (3) generic parents outranking specific children; (4) speech masking every background sound. Resampling (PyAV to 16 kHz) was checked and was not a cause.

Change: both networks now score the same 2 s windows (1 s hop), are fused in AudioSet ID space (single-model classes count 0.8×), a child label replaces its parent when it reaches half the parent's score (AudioSet ontology), and a separate background label excludes the human-voice family and acoustic-environment classes. Tiers are fixed in advance: high ≥ 0.5 with both models' top-5 agreeing, medium ≥ 0.25, low ≥ 0.1, otherwise unknown. Speech is suppressed by label family, not by source separation.

| Clip | Time labelled "Unknown sound" before | After | Top labels after |
|---|---:|---:|---|
| City | 91 % | 0 % | Vehicle (high), Waves/surf, Purr, Ship (medium) |
| Train | 76 % (+24 % digital silence) | 0 % | Train horn (high) |
| Aircraft | 66 % | 0 % | Vehicle (high), Fixed-wing aircraft, Helicopter (medium) |
| Human demo call | 10 % | 0 % | Speech (high), Music (low, background) |

"Purr" on the city clip is a likely confusion and stays visible at medium. The evidence gate used for claims (both models agree, score ≥ 0.7) is unchanged and now fires less often, because window-averaged YAMNet scores are lower than single-frame peaks. Sound labels are never inputs to the scam result (tested).

CLAP text search (LAION clap-htsat-unfused, ONNX) ranks 5 s windows by similarity. It runs on 16 kHz audio upsampled to 48 kHz, so content above 8 kHz is missing. Development queries: "an aeroplane flying overhead" on the aircraft clip 0.60, "a train horn" on the train clip 0.66, "a man talking on the phone" on the call 0.30, "a dog barking" on the call −0.03. The match cut-offs (strong ≥ 0.45, possible ≥ 0.25) come from these four queries and are provisional.

## Live mode · one simulated run

Chromium 141 with the generated demo call as a fake 48 kHz microphone, local server on the same M4 Pro laptop. The first alert ("asks you to read out a code") appeared 44.0 s after capture started; the sentence ends at about 0:42 in the file, so the alert lag was roughly 2–3 s, not counting capture start-up. Sound labels per second reported a 0.1–0.3 s processing delay; final utterance transcripts arrived 2.5 s after each utterance ended; partial early checks ran in 0.9 s. Utterances are capped at 6 s, which can split a sentence across two log lines. No real microphone, speakerphone or phone call was tested, and no live speaker separation is attempted.

## Location and provenance methods · experimental

All four methods are labelled experimental in the interface. None has been validated on real cases with known answers.

| Method | Test | Result |
|---|---|---|
| Aircraft Doppler (closed-form pass model adapted from Provenance, MIT) | Synthetic 120 Hz tone, 80 m/s, 400 m, closest approach at 15 s, with noise | Estimated 120.1 Hz, 79.4 m/s, 392 m, 15.0 s |
| Aircraft Doppler | Local aircraft recording (one real pass, no flight record) | Abstained: the ridge jumps between sources, residual > 200 Hz |
| Aircraft Doppler | White noise | Abstained |
| Grid race GB vs Continental Europe | Synthetic random-walk references, trace taken from one | Picked the source grid within ±2 s; real-data race untested |
| Energy-Charts fetch | 10 Dec 2026, 11:00–14:00 UTC | 10,800 one-second values, 100 % coverage |
| Video flicker (frame-mean alias) | Synthetic 30 fps brightness with 50.02 Hz mains | Median trace within 0.01 Hz; refuses 25 fps at 50 Hz (alias 0 Hz) |
| Flight snapshots (adsb.lol `/v2/point`) | Live request near a public airport, in Chromium | 32 aircraft logged; location rounded to 0.01° |

No real video with known mains frequency, no rolling-shutter analysis, no 60 Hz grids and no matching of a Doppler pass against ADS-B tracks were tested. FlyItalyADSB is no longer needed for aircraft context.

## GoldenEar verification pass · 12 December 2026

### Call decisions and transcription

These are four development recordings. Two use the same script. The other two are original negative scenarios spoken with macOS voices. The routine bank example is an invented legitimate interaction, not a real bank call. The app analysed the audio with no entered claims, external providers disabled and a local Ollama review completed for all four. The scorer read the reference script only after inference.

| Recording | Risk | Speaker result, usable windows, median synthetic score | Place/time | Reference word edits |
|---|---|---|---|---|
| Human scam reading | HIGH | Likely human, 25, 0.001 and likely human, 7, 0.001 | Not determined | 71 / 165 |
| Generated scam reading | HIGH | Likely synthetic, 27, 0.999 | Not determined | 5 / 165 |
| Routine bank appointment | LOW | Likely synthetic, 4, 0.999 | Not determined | No reference scored |
| Ordinary conversation | LOW | Likely synthetic, 3, 0.999 | Not determined | No reference scored |

Both scam readings triggered all seven requested signs through local rules. The two controls had zero HIGH or MEDIUM ratings. Word edits are Levenshtein distance on lowercase alphanumeric tokens against the supplied script. Departures from the script also count as edits. The human reading differed substantially. Do not rely on individual quotes without listening. No location candidates appeared, so no location precision can be established.

### Raw Pellav2 repeat

Windows in this separate codec check use the whole recording and energy gate without speaker attribution. The detector threshold and aggregation settings were unchanged. The four columns report median synthetic score and the number at or above 0.5.

| Source | Original | MP3 32 kb/s | Opus 16 kb/s | Simulated phone |
|---|---|---|---|---|
| Human reading | 0.001 · 0/35 | 0.001 · 0/35 | 0.001 · 0/35 | 0.001 · 0/35 |
| Generated reading | 0.999 · 27/27 | 0.999 · 27/27 | 0.999 · 27/27 | 0.999 · 25/27 |
| Routine bank TTS | 0.999 · 4/4 | 0.999 · 4/4 | 0.999 · 4/4 | 0.999 · 4/4 |
| Ordinary chat TTS | 0.999 · 3/3 | 0.999 · 3/3 | 0.999 · 3/3 | 0.999 · 3/3 |

All 16 file-condition decisions matched the known voice type. Two generated phone-band windows fell below threshold. Only one human source was available for this repeat. The earlier meeting figures above were not rerun. Variants are related observations. These numbers do not establish a population error rate. The simulated path used 300–3400 Hz filtering, 8 kHz sampling and μ-law encoding through FFmpeg 7.1.

### Integration and remaining risks

- The local Chromium demo checked the generated call, findings, timestamp playback, voice windows, strict offline controls, transcript filtering, TXT and SRT downloads, real CLAP search, editing, re-checking and the report. External browser requests were blocked. One initial run failed the combined browser error and network assertion. Playback interruption handling and the local blob allowance were corrected. The repeat passed. The original exception was not captured.
- The background mask reduced the error against a steady tone mixed with a short noise burst in a synthetic test. It may suppress real sounds. The earlier field coverage table predates this change. No new field label accuracy is available.
- Real telephone networks, microphone and speakerphone delay, independent bank verification, new flight or grid ground truth, cross-browser behaviour, Docker and full hour-long inference remain unverified. Do not infer trustworthiness from a low scam risk or a likely-human voice.
