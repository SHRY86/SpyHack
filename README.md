# GoldenEar · Dial Another Day

Check a suspicious call, voice note or video on your computer. GoldenEar separates the risk of **what was requested** from evidence about **how a voice was produced** and **where or when it might have been recorded**. A real person can run a scam. A generated voice can read harmless text.

For a presentation, start with the [GoldenEar guide](docs/GOLDENEAR.md). It follows one example call through transcription, scam checks and audio analysis, then shows how to explain the evidence in three minutes.

## Run locally

Use Python 3.12, Make and a current desktop browser. The initial setup downloads pinned packages and roughly 3.3 GiB of checksum-verified local models. Leave extra space for dependencies, temporary decoding and the optional language model.

```sh
make setup
make run
```

Open **127.0.0.1:5174**. Stop with Ctrl+C. To change the port, use `make run PORT=5714`. Keep the server on loopback. The tested platform is Apple Silicon macOS. Docker remains unverified.

For the [three-minute demo](DEMO.md), choose the private generated call through **Browse files**. The **Try signal demo** button provides a separate, built-in music and grid example with no spoken content. No call recordings or private answers are required to install the app.

## Check a call

1. Choose an original recording, up to 60 minutes and 1 GiB. Enter any claims separately. The recording is streamed to the local server and decoded to temporary storage. Cancel takes effect between processing steps.
2. Turn on **Strict offline** to prevent automatic external checks. Choose **Analyse recording**. Large files can take several minutes and require browser memory for the complete audio view.
3. Read the risk and actions first. Jump from a finding to its timestamp and check the words yourself. FALSE requires conflict with cited guidance. MISLEADING covers pressure or misleading framing. UNVERIFIED covers claims such as identity. CONSISTENT describes agreement with guidance. A low result cannot establish safety, especially if little speech was recovered.
4. Review each speaker and the place and time evidence. Pellav2 scores four-second windows every two seconds. Mixed or short speech can leave a speaker uncertain. All scores are fallible.
5. Explore the tabs. Search, correct and re-check transcript lines, or export TXT and SRT. Corrections update scam checks, while the original acoustic measurements and separate claim ledger remain unchanged. Explore the waveform, mel spectrogram, labelled lanes and CLAP search. Sound labels and experimental listening previews cannot change the scam rating.
6. **Case Report** compares explanations, records independent Admiralty grades and feedback, and exports a one-page printable brief or a detailed text report. Review for private information before sharing.

The five-grade evidence ledger separately checks typed and spoken claims. SUPPORTED and CONTRADICTED require measurements. LIKELY and UNLIKELY are inferences. CAN'T TELL is appropriate when evidence is insufficient. The model cannot assign verdicts.

## Live

Get consent first. Choose a microphone near a speakerphone or share a browser tab with audio. GoldenEar cannot tap a telephone call. Speech alerts depend on recognition and processing delay. The browser keeps a replayable session and filterable event log in memory. Export JSON or CSV locally before reloading. Flight snapshots require a separate opt-in and public search point. The JSON export may include rounded coordinates and aircraft tracks.

## Models and privacy

No keys are needed for local analysis. Install Ollama separately to enable the default local review on a machine with enough memory. With the local service running, download its model once.

```sh
ollama pull qwen2.5:7b-instruct
```

The loopback Ollama service receives transcript text. Only installed local model tags are accepted. **What runs where** shows availability. **Ledger & sources** shows which checks actually ran. Local rules remain active if the model is absent, slow or invalid. Use the environment variables `GOLDENEAR_LLM` and `OLLAMA_URL` for a different installed model or loopback HTTP service.

- The optional cloud service receives transcript text, entered claims and structured clues for that analysis. It never receives audio. Keep `LLM_API_KEY`, `LLM_MODEL` and the optional HTTPS Chat Completions endpoint in the server environment. See [example settings](.env.example).
- With public lookups enabled, grid services receive reference dates or times. Open-Meteo receives a date and rounded point. Nominatim receives a recognised public name. Realtime Trains receives a station and time window with `RTT_KEY`. FlyItalyADSB receives a rounded point and time window with an entitled `FIA_KEY`. Voice analysis needs neither. Public grid and name results may be cached locally.
- Optional live snapshots query adsb.lol every 30 seconds with a rounded point and radius. Historical [archive instructions](docs/SOURCES.md) cover local imports. Following a source link manually opens an external website. Strict offline controls automatic application lookups.

## Limits and prior work

A place claimed by a caller cannot locate the microphone. Metadata is editable. Mains matching can suggest grid and time. It cannot determine a town. Long recordings use the opening ten minutes for dating. The [bundled GB reference](data/README.md) covers the start of 1 January 2022 UTC. Experimental methods include a GB versus Continental Europe comparison, aircraft Doppler fitting and video brightness flicker. None establishes authenticity.

GoldenEar uses a flight model adapted from Provenance under its [MIT licence](docs/PROVENANCE-LICENSE.txt). Provenance also searches flight tracks and terrain. GoldenEar focuses on tracing individual call findings back to words, guidance and measurements. See [methods, licences and source terms](docs/SOURCES.md), [official guidance](data/guidance.json), [evaluation](EVALUATION.md) and [recording checklist](docs/RECORDING.md).

## Development

```sh
make dev
make test
make e2e
make evaluate
```

The browser suite uses generated media, simulated capture and mocked providers. When the private calls are available, use `.venv/bin/python -m scripts.call_eval --local-ai` for post-analysis comparison and `.venv/bin/python -m scripts.browser_demo` for the local generated-call flow. The app never reads the reference script. The private manifest evaluator remains available with `make evaluate ARGS="--manifest recordings/manifest.json --split tune"`. Keep held-out files separate.

Never add case recordings, generated test media, transcripts, credentials, model weights or screenshots to commits. Older history may contain private inputs. Review repository access before distributing history.
