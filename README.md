# Corroborate

Does a suspicious recording back up the sender’s story? Enter the claim, listen to the relevant moments and check what the audio can support. A familiar voice or a matching clue cannot authenticate a caller. For an urgent request, pause and call back on a number you trust.

## Start locally

Use **Python 3.12**, Make and a recent desktop browser. The first setup needs internet for Python wheels and checksum-verified YAMNet assets. PyAV wheels include the media codecs. No system FFmpeg or Node installation is required. From the repository root on macOS or Linux, run each command once in order.

```sh
make setup
make run
```

Open [Corroborate](http://127.0.0.1:8765/) and choose **Try generated demo**. After setup the demo and all core analysis work offline. Stop with Ctrl+C. If your Python 3.12 executable has another name, use `make setup PYTHON=/path/to/python`. A fresh local clone was tested on Apple Silicon macOS. First startup can take a little time to load native libraries.

For Docker, build with `docker build -t corroborate .`, then use `docker run --rm -p 127.0.0.1:8765:8765 corroborate`. Keep the port private. The Dockerfile excludes recordings, secrets, local caches and local models from its context. It downloads the model inside the build. Docker was unavailable during testing.

## Check a call or message

1. **Upload** a WAV, MP3, M4A, MP4, WebM or other supported recording. The limits are 64 MiB and 10 minutes. Enter optional identity, place, precise UTC recording start, a claimed audible event and any phrases you heard. A send date can differ from the recording date.
2. **Analyse recording**. Read each reason, play a timestamp and inspect the waveform, sampled spectrogram, hum trace and metadata. Browsers may lack native playback for some files the server can decode. Try WAV for playback. The first audio track is used.
3. **Live** accepts a microphone or browser-provided shared audio. Get consent first. Put a speakerphone beside the laptop or share a tab with audio enabled. The browser may require a screen picker. Video is ignored. The app requests disabled echo cancellation, noise suppression and automatic gain where supported. Web pages cannot tap phone calls. If the browser offers no shared audio, use the microphone or Upload.
4. **Case Report** contains the latest analysis. Direction records claims, collection records input details and a SHA-256 hash, processing lists evidence, analysis explains decisions, dissemination provides a private text download, and feedback records what you independently verified. Download before replacing the case or reloading.

Files go to the loopback FastAPI process. There is no cloud inference or database of cases. WebSockets send mono 16 kHz PCM in complete seconds. The server holds a rolling four seconds for sound recognition, checks speech every four seconds and discards audio as it goes. Live hashes cover the processed whole seconds acknowledged in the report. File hashes cover the original bytes. The latest case, transcript and notes stay in tab memory. Protect exported reports. See [scope and threat model](docs/SCOPE.md).

## Reading evidence

| Result | Meaning |
|---|---|
| SUPPORTED | A matching sound tag scored at least 0.70 or a distinctive GB grid match was within 10 seconds of the claim. Playback and editing remain possible. |
| CONTRADICTED | A distinctive GB grid match in the local search window differed by more than two minutes from a covered exact start claim. Check time zones, trimming and background playback before drawing conclusions. |
| CAN'T TELL | Insufficient, ambiguous or missing evidence. Identity and town remain unresolved even with a sound match. |

YAMNet scores are uncalibrated. The timeline shows up to two labels per frame scoring at least 0.35 and merges adjacent detections. Local PocketSphinx transcribes US English in speech-tagged sections. Check automatic words against the audio. Phrase rules flag urgency, secrecy, payment and code language in both notes and transcripts. Negation, accents and paraphrasing can fool them. Date discrepancies and isolated waveform jumps are review prompts. A clean result cannot rule out editing.

**Synthetic-voice detection is disabled.** No representative labelled speech evaluation is available. [Evaluation](EVALUATION.md) records the missing measurements, before and after tests, and the limitations of the synthetic experiments.

### GB grid reference

Supported by National Energy SO Open Data. The [included NESO excerpt](data/README.md) covers 1 January 2022 from 00:00 to 05:59:59 UTC. For another time, download the corresponding monthly [NESO System Frequency CSV](https://www.neso.energy/data-portal/system-frequency-data) with `dtm,f` columns in GMT and run the following from the project root.

```sh
.venv/bin/python scripts/import_grid.py /path/to/month.csv
```

The importer writes an ignored monthly array with gaps. The search uses the selected month, clipped to available data and ±1 hour around the claim. It cannot cross month boundaries. A complete reference covering the claim is required. Imported January 2022 data takes precedence over the excerpt.

The estimator filters and downsamples, tracks 50, 100, 150 and 200 Hz peaks with overlapping four-second Hann windows and rejects weak, nearly constant or conflicting traces. Matching requires at least 90 seconds, 85% usable windows, weighted correlation of at least 0.92, a lead of at least 0.08 over alternatives more than 30 seconds away, and RMS error under 0.02 Hz. These are experimental thresholds. A GB match cannot identify a town. Re-encoding and phone filters may remove hum, and live dating is disabled.

### Optional aircraft check

For an existing place and time claim, extract the relevant [adsb.lol daily traces](https://www.adsb.lol/docs/open-data/historical) locally. These archives can be large. Run `.venv/bin/python -m scripts.import_adsb /path/to/traces` once per set. Keep the resulting index private and respect [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The importer appends points. No archive is downloaded automatically.

Enter the claimed latitude and longitude separated by a comma in **Claimed location**, and a UTC start. With a strong aircraft tag, Recording details checks for an indexed point within 8 km horizontally and 45 seconds of the event. This is weak context only. It cannot establish audibility, change a verdict or find an unknown location. Tested on a synthetic trace only.

## Tests and field evaluation

```sh
make dev
make test
make e2e
make evaluate
make evaluate ARGS="--split heldout"
.venv/bin/python -m scripts.benchmark
```

Browser tests use Playwright Chromium with fake microphone input and mocked tab capture. Screenshots are ignored under `data/cache/`. On Linux, install Chromium system dependencies if Playwright requests them. The held-out engineering run met 40/44 synthetic expectations with four abstentions on faint hum and zero false contradictions. These data do not establish accuracy on real calls.

Setup creates `recordings/manifest.example.json` from the [tracked template](docs/manifest.example.json). Copy it to `recordings/manifest.json`. Use one entry per file, with expected decisions for each supplied claim. Keep each speaker/session and its derivatives in one split. The evaluator scores expected claim outcomes. Actual start, voice provenance, edits and source group are annotation fields for follow-up review. Run privately with the following command.

```sh
make evaluate ARGS="--manifest recordings/manifest.json --split heldout"
```

For field tests, collect consented originals, corresponding compressed and speakerphone copies, precise UTC starts, known background sounds and edit times. Include quiet battery-powered controls and ordinary conversations without pressure. Use invented names and dummy requests. Never supply real passwords or verification codes. Keep everything in `recordings/`, which is excluded from Git.

## Prior work and attribution

[Provenance](https://github.com/jdak907/provenance) focuses on what a recording can reveal about where and when it was made. Its documented capabilities are stronger for multi-grid comparison, longer-range dating, video flicker and aircraft Doppler location. Corroborate asks non-experts to supply a claim and walks them through evidence, caller-pressure cues, live monitoring and independent follow-up. The upload, simulated live and export flows have Chromium coverage. No head-to-head accuracy benchmark was run. This is an independent implementation with no Provenance code reused.

Setup installs [audiomagic’s ONNX export](https://huggingface.co/audiomagic/yamnet-onnx) of [Google YAMNet](https://github.com/tensorflow/models/tree/master/research/audioset/yamnet) under Apache 2.0 with the upstream licence. Google AudioSet labels are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Model revision and hashes are in [scripts/models.py](scripts/models.py). Speech uses the local English model bundled with [PocketSphinx](https://github.com/cmusphinx/pocketsphinx).

See the [three-minute demo](DEMO.md), [decisions](DECISIONS.md) and [current progress](PROGRESS.md).
