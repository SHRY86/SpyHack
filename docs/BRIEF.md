# Build "Corroborate": does this audio back up its own story?

You are the sole engineer on a hackathon project for a team of two. The repository is blank and ready. Build the complete, working project, then test, analyse and improve it without waiting for me. Make routine decisions yourself and record them in DECISIONS.md. Ask me only if you are blocked by something you cannot create or safely assume, and keep working on everything else meanwhile.

## Context
Main challenge: NCSC Problem Book CC4, "How do we make phishing a thing of the past?", specifically detecting deepfakes and deception in social engineering.
Side challenge 1: a tool that aids the stages of the intelligence process.
Side challenge 2: a tool that helps decide whether something is real and counters disinformation.
Users are non-experts who received a suspicious call, voice note or video.

## Core idea
The user enters what the sender claims (who they are, where they are, when, what is happening). The tool extracts evidence from the audio and marks each claim SUPPORTED, CONTRADICTED or CAN'T TELL, with the reason, timestamps and confidence.

Never output a bare "real" or "fake" verdict. Absence of a clue is not evidence of fakery, and a matching clue does not prove authenticity. Default to CAN'T TELL when evidence is weak.

## Features
1. File analysis: accept common audio and video formats. Show waveform, spectrogram, a clickable timeline of detected sounds (use a pretrained tagger such as YAMNet or PANNs), transcript if a local model is practical, edit/discontinuity indicators and file metadata.
2. Mains hum (ENF): detect 50 Hz hum and harmonics, extract the frequency trace, and match it against official GB grid frequency data from NESO or Elexon. Report signal quality and match strength, and abstain on short or weak signals. ENF can indicate grid and time, never a town.
3. Live mode: analyse the microphone, or browser tab/system audio where the browser supports sharing it, in rolling windows with updating warnings. Turn off echo cancellation, noise suppression and auto gain where possible. A web page cannot tap a phone call, so support speakerphone next to the laptop. Explain unsupported browsers clearly. Do not assume ENF survives call audio.
4. Caller checks: flag scam pressure patterns (urgency, secrecy, payment or code requests). Suggest verification steps: call back on a known number, ask a question only the real person could answer. Add a synthetic-voice detector using a licensed pretrained model, labelled experimental, only if you can evaluate it. Publish its measured error rates, including on compressed and phone-quality audio. If it performs poorly, leave it off by default.
5. Intelligence workflow: each analysis is a case that moves through direction, collection, processing, analysis, dissemination and feedback. Export a readable report with evidence, limitations and a SHA-256 hash of the input.
6. Last and optional: if aircraft sound is detected and a place and time are claimed, check public ADS-B data (adsb.lol first) for nearby aircraft. Treat this as weak corroboration only. Do not attempt to work out an unknown location.

## Prior work
https://github.com/jdak907/provenance (MIT) already does ENF matching and aircraft-Doppler location. Read it, then build our own separate project. If you reuse any code, keep its licence and credit it. Add an honest README comparison: its focus is what a recording reveals about where and when it was made; ours is helping a non-expert test a sender's claims, including live. Say where Provenance is stronger. Only claim advantages that are implemented and tested.

## Stack and design
- Python and FastAPI backend, a clean web frontend, WebSockets for live mode. Keep dependencies modest and pinned.
- One command to set up and one to run, on localhost. Add a Dockerfile.
- Process audio locally. Do not store live audio unless the user opts in. Show a consent notice before capture. Never commit recordings or secrets.
- The GUI must be clear to a first-time user: Upload, Live and Case Report views, plain language, good empty, loading and error states, usable on a laptop projector.
- Include a demo mode with generated or openly licensed samples, clearly labelled as demo data, that works without network access.

## Testing and improvement
- I will add real recordings later in recordings/ (gitignored). Provide recordings/manifest.example.json for ground truth, and an evaluation command.
- Until then, make synthetic test audio with known answers: injected hum from real grid data, noise, compression, phone-band filtering, splices and clips with no hum.
- Keep tuning data and held-out test data separate. Include negative controls.
- Unit, API and browser end-to-end tests. Run the app and inspect screenshots of every view.
- After the build, do at least three improvement rounds: test, find the weakest points (false CONTRADICTED results first), fix, re-run, log before/after numbers in EVALUATION.md. Stop when tests pass and a round yields no meaningful gain.
- Never fabricate results, hard-code answers for demo files, weaken tests to pass them, or present simulated accuracy as real-world accuracy. If something cannot be made to work, disable it and say why.

## Git
Write AGENTS.md (conventions) and PROGRESS.md (status and next step) and keep them current. Commit after each milestone, only when its tests pass, and push if a remote is configured. Never force-push or rewrite history. Use this sequence, adding fix commits as needed. Never make an empty or misleading commit to match the list.

1. chore: scaffold project, tooling and agent notes
2. docs: define threat model, scope and verdict rules
3. feat: add media upload and safe audio extraction
4. feat: render waveform and spectrogram
5. feat: tag sound events on an interactive timeline
6. feat: add claim entry and three-way verdict engine
7. feat: extract mains-frequency trace with quality checks
8. feat: match ENF against GB grid data
9. feat: flag discontinuities and metadata inconsistencies
10. feat: stream live microphone and shared audio analysis
11. feat: add caller pressure warnings and verification prompts
12. feat: evaluate experimental synthetic-voice indicator
13. feat: add intelligence case workflow and report export
14. feat: add offline demo mode
15. test: add synthetic evaluation set and end-to-end tests
16. fix: reduce false contradictions found in evaluation
17. perf: cut analysis time and live latency
18. style: polish interface and accessibility
19. feat: add optional ADS-B corroboration
20. docs: add setup, evaluation, limitations, comparison and demo script

## Done means
A fresh clone installs and runs from the README; upload, live and report flows work in a real browser; tests pass; EVALUATION.md states what was measured and what was not; and DEMO.md gives a 3-minute judging script with a fallback if live audio fails. Finish by telling me what works, what is unverified, and exactly what recordings you need from me.