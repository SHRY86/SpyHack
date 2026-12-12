# GoldenEar progress

- 01 Setup and loopback health check. Next define evidence rules.

- 02 Evidence policy recorded. Next bounded decoding.

- 03 Raw upload, bounded audio decode and SHA-256. Next visual evidence.

- 04 Visual evidence and playback. Next tagger and seeking.

- 05 Verified YAMNet weights and clickable timestamps. Next claim rules.

- 06 Claim rules default to abstention. Next ENF extraction.

- 07 Track four hum bands. Short and weak signals abstain. Next GB matching.

- 08a NESO excerpt and local month importer. Next review prompts.

- 08b Added drift correlation to separate shared trends. Next review prompts.

- 09 Non-verdict edit and timestamp indicators. Next live capture.

- 10 Consented rolling capture and WS hash test. Hardware and screen picker unverified. Next pressure warnings.

- 11 PocketSphinx English speech and caller language checks. No measured real accuracy. Next document voice gate.

- 12 Voice detector disabled pending paired speech evaluation. Next case reporting.

- 13 Latest case, feedback and local text export. Next generated demo.

- 14 Generated chimes and NESO drift use the upload path. Next comparative evaluation and browser coverage.

- 15 Chromium E2E passed with fake microphone. Tuning had one false contradiction in 30 controls. Next compare concurrent harmonics.

- 16 Veto conflicting bands. Tuning 30/33 with 0 false contradictions. Next benchmark processing.

- 17 Warm demo 280 ms and non-speech rolling compute 8.82 ms. Next UI polish.

- 18 Reviewed Chromium desktop and mobile screenshots. Next optional historical aircraft check.

- 19 Optional local historical point checks. Synthetic trace tests only. Next packaging and held-out validation.

- Validation 20 tests plus Chromium, held-out 40/44 synthetic decisions and no false contradictions. Last FFT trial had no gain. Next document usage.

- Fresh setup, server and example manifest smoke passed. Docker CLI absent, image unverified. Next final documentation.

- 20 Demo and fallback checked on generated media. Next collect consented originals, phone copies and controls, then run the private manifest evaluation. See README and EVALUATION for limits.

- Upgrade 1. Pinned Whisper and PANNs, gated disputed tags. Next evidence-led interpretation.

- Upgrade 2. Elexon, NESO and Open-Meteo exercised with fixed dates. Next graded interpretation and source citations.

- Upgrade 3. AI adapter, deterministic grades and injection tests pass. Next full-resolution viewer.

- Upgrade 4. Zoom, seek, correction, report and preview passed in Chromium. Next targeted error rounds.

- Round 1. Later-source false contradictions 6/6 to 0/6. Next guard contextual inferences.

- Round 2. Unsupported LIKELY probes 10/10 to 0/10. Next separate destinations from current areas.

- Round 3. Wrong area candidates 8/8 to 0/8 on text controls. Next complete integration and documentation.

- Upgrade integration. Clean install and mocked provider E2E passed. No gain from a tighter sound threshold. Next final documentation and checks.

- Tagged MP4 extraction, time tag and inference verified. Writable reference cache configured in untested Docker image.

## Current handoff

The five-grade upgrade supersedes the earlier PocketSphinx, location and three-way notes. All hosted checks are optional and limited to file uploads. The browser never receives provider credentials. See docs/SOURCES.md and docs/RECORDING.md for access, caveats and development ground truth. Existing held-out recordings remain untouched. The next field step is a fresh consented development set. Do not infer real accuracy from the probes.

- Upgrade documented. Browser suite passed with mocked providers. Next validate on new field data. Hardware, Docker and a real hosted AI response are unverified.

- P1 • Converted the ignored example annotations losslessly to the ignored manifest. Five local files completed including 2482 s. Two placeholder claims and all area truth remain unscorable. Browser streams PCM and spectra, disk-backed decode up to 1 GiB / 60 min. Cancellation takes effect between model calls. Long grid comparison uses the first ten minutes. Local PORT defaults to 5714.

- P2 • One pass. Meeting had 24 agreed heartbeat tags. Body/contact ambiguity now forces abstention and low energy is gated. The train had model disagreement and the plane generic Vehicle labels. Kept those limitations visible without promoting them. Live display requires repeated labels. Added coloured peaks, mel/dB hover and close FFT. Desktop Chromium passed.

- P3 • Added local ranked map, conflicts, time constraints, collection advice, bounded public name lookup and embedded C2PA. Realtime Trains refresh exchange and recent public query succeeded, old date rejected. FlyItalyADSB returned 403 on a public sample. No private provider calls. Signed credentials, live geocoding, aircraft matches and private historical matches unverified. First agreed sound only, no Doppler solver or line-level positioning.

- P4 • Guided question and plan, ledger, editable per-claim competing explanations and independent source/information grades. Reviewer judgements stay local. Chromium exercised the B3 edit, text export and one-page demo PDF. AI still cannot assign verdicts or invent IDs.

- P5 • All five private development files completed in the evaluator and Chromium offline. Zero of four true assertions contradicted. All five scorable assertions abstained. Two incomplete. No candidates, no area truth. Fresh setup passed, 47 tests and Chromium including cancellation, grading and single-page print passed. Desktop screens reviewed. Full 60-minute decode tested separately. See EVALUATION.md for remaining access and field limits. Run make run on port 5714, then Try generated demo.

## GoldenEar final build (12 December 2026)

- F1 • Scam risk, claim-by-claim findings and directives from general transcript rules (app/scam.py). Official guidance stored with verbatim quotes in data/guidance.json and checked by scripts/verify_sources.py (HSBC, Ofcom x2 and Take Five matched; Stop Scams UK and Report Fraud return 403 to scripts). Ofcom's 7726 wording for calls is "copy or share it in a text to 7726", not "Call" plus the number. Both local demo calls: HIGH with all seven required signs. Invented genuine bank call and ordinary chat: LOW. Audio untracked from Git (history still contains the two earlier audio commits). Next: local Whisper upgrade, speaker separation, Ollama.
- F2 • Whisper small.en whole-file transcript with word timing, local speaker separation (pyannote segmentation 3.0 + WeSpeaker ResNet34 via sherpa-onnx, threshold 0.5) assigned per sentence, Ollama qwen2.5:7b-instruct for claim suggestions and a plain summary. Model suggestions must quote the transcript exactly and can never produce FALSE or HIGH alone. Transcript view: search, click-to-play, highlights, correction with rules re-check, TXT/SRT export. Strict offline switch and "What runs where" panel. Diarization on the human call: 13/15 probe lines on the right side; it merges two short replies into the caller. Next: Pellav2 voice evidence.
- F3 • Pellav2 ONNX voice evidence: 4 s windows, 2 s hop, silence and non-speech skipped, per-speaker verdicts and timeline. 20/20 file-condition results correct on 5 local sources incl. MP3, Opus and simulated phone; up to 14.6 % human windows flagged. Licence history recorded in docs/SOURCES.md. Next: sound labels.
- F4 • Fused YAMNet+PANNs display labels on shared 2 s windows with ontology-aware specific labels, fixed tiers, background labels without voices; label catalogue; CLAP text search on window embeddings held in memory; all 527 classes exposed. Unknown share on city/train/aircraft 91/76/66 % → 0 %. Evidence gate unchanged. Next: live mode.
- F5 • Live mode: native-rate capture, box-filtered 16 kHz to the server, whole-session full-band spectrogram (zoom, scrub, replay from memory), timestamped log with filters and JSON/CSV export, immediate alerts from partial transcripts, background worker for Whisper/voice so capture never waits, delay readout. Simulated run: alert ~2–3 s after the request. Next: flight snapshots and Provenance-inspired methods.
- F6 • Experimental: adsb.lol flight snapshots in live mode (opt-in, rounded point), aircraft Doppler fit (Provenance MIT code credited), GB vs Continental Europe grid race with ±24 h for approximate times (Energy-Charts), frame-mean video flicker. Ranked where/when candidates list measurements before text clues. Synthetic tests pass; the real aircraft clip abstains. Next: GoldenEar interface.

- GoldenEar P1 verification • Recovered two local inputs from earlier history into ignored files only. Neither is staged. Checked HSBC, Stop Scams UK, Ofcom, Take Five and Report Fraud. The separate Report Fraud page confirms the Call prefix for 7726. Replaced unconditional banking advice on ordinary conversation.

- GoldenEar P2 verification • Disallowed cloud Ollama tags, HTTP proxies and remote endpoints. Suggestions use vetted descriptions. Risk and directives derive from rule hits only. Fixed corrections surviving into reports and transcript listener cleanup. Added injection and offline tests.

- GoldenEar P3 verification • Pinned export and upstream licences distinguished. Empty transcripts now skip scoring, unscorable speakers remain visible. Added reproducible local codec and post-analysis word checks. All 80 tests passed with installed models. Raw development runs tracked separately in EVALUATION.md.

- GoldenEar P4 • Added experimental time-frequency masking before background labelling during speech on longer files. Original model inputs alone reach the evidence gate. Preserved confidence caps, displayed alternatives and removed the 30-minute indexing cutoff with cancellable batches.

- GoldenEar P5 • Split speech alerts from voice inference, bounded the detector queue with visible skip notices, added direct payment warnings and protected CSV cells. Live scoring requires detected speech. Hardware latency remains unverified.

- GoldenEar P6 • Checked adsb.lol API, ODbL archive and Provenance. Send rounded snapshot inputs by local POST. Geocoding a bare place claim cannot place the microphone. Added traceable fit IDs and explicit grid coverage failures. No new field location validation.

- GoldenEar P7 • Dial Another Day interface complete. Original SVG mark, facets and waveform, procedural grid, accessible tabs and reduced motion. Chromium checked the private demo offline and generated workspace, live log exports and replay. Fresh Python 3.12 setup passed. Run make run at 127.0.0.1:5174. Use Browse files for the private generated call. See EVALUATION.md for counts and limitations. Earlier Git history contains audio and was not rewritten.

- Presentation update • Light surfaces, charcoal type, ochre controls, grayscale charts and responsive spacing. Chromium upload, results, explorer, live and report flow passed on synthetic media. Analysis unchanged. The local Makefile port edit remains with its author.

- UI restoration • Restored the dark, black-and-gold GoldenEar interface from 8f28420. This supersedes the light presentation theme. Analysis is unchanged.

- Presentation documentation • Added the GoldenEar guide with a worked call, audio and evidence methods, limitations and a three-minute walkthrough. Linked it from the README. A 12-page PDF is available locally in the ignored cache.

- Presentation script • Added a timed two-person pitch in docs/PITCH.md with a short playback cue, 65 seconds for questions and a closing line. Timing is estimated from the script, not a live rehearsal.
