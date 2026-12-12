# Corroborate

Check a sender’s claims against a recording, explore the sounds and decide what needs independent verification. A clue can support a claim without establishing authenticity. If someone presses you to act, call back on a number you already trust.

## Start

Install Python 3.12 and Make. From the project root, run these commands in order.

```sh
make setup
make run
```

Open **127.0.0.1:5714** in a recent desktop browser and choose **Try generated demo**. Press Ctrl+C to stop. Initial setup downloads pinned Python packages and about 420 MB of checksum-verified local models. No separate FFmpeg or Node setup is needed. The demo works offline after installation. Tested on Apple Silicon macOS. Docker packaging is available but unverified.

For Docker use `docker build -t corroborate .` and `docker run --rm -p 127.0.0.1:5714:8765 corroborate`. Provide environment variables at runtime if needed. Keep the port private. The build context excludes local recordings, caches, credentials and model weights.

## Check a recording

1. **Upload** up to 1 GiB and 60 minutes of audio or video. WAV, MP3, M4A, MP4 and WebM are supported. Enter what the sender said, an exact UTC start if known, and optional identity, place and sound claims.
2. **Analyse recording** uses local English Whisper, two sound models and local evidence checks. Each claim gets a proposed check, evidence, limitations and a grade. Open **Source status** for skipped checks, unavailable data and key requirements.
3. **Audio explorer** plays the full decoded 16 kHz mono analysis track. Drag the waveform or spectrogram to seek. Zoom around the playhead and pan through the recording. Choose a segment to hear it and inspect its main frequency range and model alternatives. A reviewer correction is a listening note. It disputes the cited label and cannot establish a new verdict.
4. **Experimental listening aid** emphasises tonal or transient content for up to 30 seconds. Overlapping sources can bleed through. The preview never enters the case evidence.
5. **Case Report** lets you select a ledger entry, compare competing explanations against every clue, grade source reliability and information credibility separately, then print a one-page brief. F6 means unassessed. Changes are reviewer notes only. The complete text export includes private case details. Download the latest case before reloading or replacing it. File hashes cover the input bytes. Keep reports private.

**Live** uses a microphone or audio from a shared browser tab where supported. Confirm everyone’s consent first. A web page cannot tap a phone call. Put a speakerphone beside the laptop or choose a tab with audio enabled. Video is ignored. The browser is asked to disable echo cancellation, automatic gain and noise suppression. The server retains rolling four-second audio in memory and processes speech in four-second blocks. Live hashes cover acknowledged whole seconds of mono PCM. AI, public lookups and grid dating are off for live capture. Use Upload if sharing is unavailable.

Audio is uploaded to the local loopback server, decoded to temporary disk storage, then analysed in 48-second sections. The explorer receives the complete mono track and spectrogram in parts. Allow temporary disk and browser memory for longer cases. Progress is approximate. Cancel stops the browser immediately and the worker at its next checkpoint. Grid dating examines the opening ten minutes. Class colours follow the sound lanes. Zoom to twelve seconds or less for a higher resolution FFT.

## Optional connections

**No keys are needed for offline analysis.** The two upload checkboxes are separate and off by default. The demo always stays offline.

- **AI interpretation** sends typed claims, transcript and structured clues to the configured HTTPS provider for that analysis. Audio, playback previews and the original file are excluded. Text and clues can still reveal identities, places and dates. Only opt in if you have permission to share them.
- **Public records** enables automatic GB grid retrieval and Open-Meteo historical weather checks. These can reveal the reference date, hour and rounded coordinates. Grid files can be large. A known place, station or line from speech may go to Nominatim. FlyItalyADSB and Realtime Trains receive a time window and rounded point or station code if a sound qualifies. Grid references and public name lookups are cached locally.

For AI, use the [example configuration](.env.example) to populate `.env` and set `LLM_API_KEY` and `LLM_MODEL` for your provider. Optionally set `LLM_ENDPOINT` to the complete HTTPS Chat Completions endpoint. Choose a model supporting JSON mode and the store flag. The key stays server-side. Never paste a credential into the web form or commit it. A missing key, rejected response or network failure leaves the local checks usable. See [source access and terms](docs/SOURCES.md).

For transport, use `FIA_KEY` on a plan including overflights and `RTT_KEY` for the new Realtime Trains service. Set `RTT_TOKEN_TYPE=access` for a direct access token. Refresh is the default. Sources use fixed provider hosts. No API keys are required for grid, public name, local credential or non-commercial weather checks. Respect provider usage terms.

## Read the results

| Grade | Meaning |
|---|---|
| SUPPORTED | A specific sound claim passed both model gates, or a distinctive measured GB timing match was within ten seconds. |
| LIKELY | A stated inference has positive evidence and alternatives. |
| CAN'T TELL | Evidence is missing, ambiguous or inadequate. Speaker identity remains unresolved. |
| UNLIKELY | A stated inference has contrary evidence, such as a distant editable GPS tag. |
| CONTRADICTED | A distinctive measured NESO match differs by over two minutes from the explicitly entered, covered recording start. |

The model cannot set grades. Inferences show both evidence columns, including when one is empty, and alternatives. Model scores are uncalibrated. **Unknown sound** covers weak and disputed detections. A missing sound cannot refute a claim. No synthetic-voice detector is enabled. Read the [evidence policy](docs/SCOPE.md) before relying on a result.

## Places and time

The app ranks broad candidate areas from supported location tags and present-place phrases or announcements in the transcript. Its offline place list is limited. A bell may be compatible with a tram system, but cannot identify a city. Do not use the ranking as a person's location. A GB grid match cannot identify a town.

The [bundled reference](data/README.md) covers the first six hours of 1 January 2022 UTC. A complete reference and at least 90 seconds of usable audio are needed for grid dating. With public lookups enabled, recent dates use sparse Elexon readings for trend context only. Longer-term checks use one-second NESO monthly files from 2020 onwards. To import a trusted UTC monthly CSV manually, run `.venv/bin/python -m scripts.import_grid month.csv`. The date search is limited to one hour either side within the available month.

Enter a UTC start and a station such as **Leeds station** or **CRS LDS** for rail. Only a reported movement near a strong train tag contributes. Each source checks its first qualifying interval. The offline map uses coarse geographic centres, competing clues and city labels. Editable tags, an announcement or a scheduled journey alone cannot place a listener. Embedded C2PA checks run locally on supported containers without online revocation or remote manifests.

For aircraft, supply a recognised area or decimal latitude and longitude and a UTC start. Strong aircraft detections trigger a local archive check or date-specific retrieval guidance. Public opt-in also checks FlyItalyADSB when the date and plan qualify. See [ADS-B, weather and transport coverage](docs/SOURCES.md). The implementation uses nearby public positions as weak context. No aircraft Doppler position solver is enabled.

## Verify and evaluate

```sh
make dev
make test
make e2e
make evaluate
.venv/bin/python -m scripts.upgrade_eval
```

The last two commands use generated development cases. The browser suite uses Chromium with fake audio input and mocked external services. Read [evaluation results](EVALUATION.md) for the before and after numbers, limitations and unverified areas. The upgrades have no measured field accuracy.

Setup creates a local manifest example from the [tracked template](docs/manifest.example.json). Use the [recording checklist](docs/RECORDING.md), keep all media private and evaluate only the intended split. To score annotated structured fields in the development split, run `make evaluate ARGS="--manifest recordings/manifest.json --split tune"`. Transcript-only claims require manual ground truth. Reserve held-out recordings for a separately authorised evaluation after freezing the implementation.

For the private annotation format with a `recordings` array, `.venv/bin/python -m scripts.convert_manifest` creates a new ignored manifest and refuses to overwrite an existing one. Only non-placeholder assertion text enters analysis. Run `.venv/bin/python -m scripts.browser_field` to exercise the local tune files in Chromium after `make dev`. No external options are selected.

## Prior work and project notes

Provenance focuses on where and when media might have been recorded. Its documented strengths include multi-grid dating, video flicker, terrain-aware aircraft Doppler search and richer reference handling. Corroborate focuses on checking stated claims, caller pressure, live listening and independent follow-up. Chromium covers upload, simulated live and report workflows. No head-to-head accuracy benchmark was run and no Provenance code was reused.

See [sources and model credits](docs/SOURCES.md), the [judging script](DEMO.md), [design decisions](DECISIONS.md) and [progress](PROGRESS.md).
