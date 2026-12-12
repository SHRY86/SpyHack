# GoldenEar · Dial Another Day

**Two presenters · three minutes including questions**

*Before the timer starts, open the [two completed demo cases](../DEMO.md) in separate tabs with Strict offline enabled. Start on the generated call. Check that both results match the lines below. Keep private details off screen. Read only the quoted lines.*

### 0:00–0:25 · Presenter 1

> Someone calls claiming to be from your bank. They ask you to read out a one-time passcode. Would you trust that request if you knew the voice was human?
>
> That’s the question behind GoldenEar.

### 0:25–0:55 · Presenter 2

*Point to HIGH and the passcode finding in Claim checks.*

> Whisper transcribes the call on this computer. GoldenEar checks the words for risky requests. Here, the request for a passcode triggered a high-risk warning.
>
> Let’s click the timestamp and listen.

*Play up to five seconds of the request. Stop before any code or personal details. If playback is unavailable, point to the highlighted words.*

### 0:55–1:20 · Presenter 1

*Show the voice result, then switch to the human recording.*

> We tested two readings of the same script. GoldenEar flagged the generated voice as likely synthetic.
>
> Here’s the version read by two people. Both scored as likely human. The scam risk stayed high.

### 1:20–1:45 · Presenter 2

> That’s why we check the voice and the request separately. A real person can still run a scam.
>
> GoldenEar also tells us what it couldn’t establish. For both calls, the place and time remain unknown.
>
> What questions do you have?

### 1:45–2:50 · Audience questions

*Answer only what you’re asked. Leave time for the question itself. If nobody asks, go straight to the closing line.*

**How accurate is it?**

> In four development examples, both scam readings scored high and the two other examples scored low. That’s too small a sample to estimate real-world accuracy.

**What if the transcript is wrong?**

> You can replay the line, correct the words and rerun the scam checks. A single missed word like “never” can change the meaning.

**Does the audio leave the computer?**

> In this offline demo, everything runs locally. Optional cloud review sends text and structured evidence only if you opt in. It never receives the audio.

**How do you analyse background sounds?**

> We split the audio into short slices and measure the frequencies in each one. Two sound models then check what they hear. If they disagree, that label can’t support a claim.

### By 2:50 · Presenter 1

> A familiar voice can still make a dangerous request. Thank you.

# GoldenEar — Technical Stack

### Core architecture
- **Frontend:** HTML5, CSS3, vanilla JavaScript, Canvas API, Web Audio API.
- **Backend:** Python 3.12, FastAPI, Uvicorn.
- **Real-time streaming:** WebSockets, AudioWorklet.
- **Audio processing:** PyAV/FFmpeg, NumPy, SciPy.
- **Model inference:** ONNX Runtime, CTranslate2, Sherpa-ONNX.
- **Deployment:** Local-first, Docker support.

### AI and machine learning models

| Model | Purpose |
|---|---|
| Whisper Small.en | File transcription |
| Whisper Tiny.en | Live transcription and fallback |
| Silero VAD v6 | Speech activity detection |
| Pyannote Segmentation 3.0 | Speaker turn detection |
| WeSpeaker ResNet34 | Speaker embeddings and clustering |
| YAMNet | Environmental sound classification |
| PANNs CNN14 16k | Independent sound classification |
| CLAP HTSAT Unfused | Natural-language audio search |
| Pellav2 | Synthetic voice detection |
| Qwen 2.5 7B Instruct | Optional local transcript analysis through Ollama |
| Configurable cloud LLM | Optional claim extraction and evidence interpretation |

### Audio sampling and signal processing

| Parameter | Implementation |
|---|---|
| Analysis sampling rate | 16 kHz mono |
| PCM resolution | 16-bit, converted to float32 |
| File frequency range | 0–8 kHz |
| Live spectrogram | Native device sampling rate |
| Resampling | FFmpeg and polyphase filtering |
| Frequency decomposition | FFT and STFT |
| Window function | Hann |
| Spectrogram | 512-point FFT, 256-sample hop |
| Zoomed spectrogram | 2,048-point FFT |
| Frequency visualisation | Mel scale and logarithmic dB |
| Sound classification | 2-second windows, 1-second hop |
| Synthetic voice detection | 4-second windows, 2-second hop |
| CLAP search | 5-second windows, 2.5-second hop |
| Live transmission | 1-second PCM packets |
| Voice features | 80-band mel filterbank |
| Source separation | Experimental time-frequency masking |

### Analysis techniques

- **Transcription:** INT8 quantisation, beam search, word-level timestamps.
- **Speaker diarisation:** Neural embeddings and clustering.
- **Scam detection:** Regular expressions, contextual rules, negation detection and weighted scoring.
- **Sound classification:** Dual-model ensemble, confidence thresholds and disagreement filtering.
- **Semantic search:** Audio-text embeddings and cosine similarity.
- **ENF analysis:** 50, 100, 150 and 200 Hz harmonic tracking, peak interpolation and weighted correlation.
- **Aircraft analysis:** Experimental Doppler frequency tracking and curve fitting.
- **Video analysis:** Experimental brightness flicker detection.
- **Evidence verification:** Deterministic verdict rules, validated evidence IDs, SHA-256 hashing and C2PA credentials.

### External data integrations

- **NESO / Elexon:** Electricity grid frequency.
- **Open-Meteo:** Historical weather.
- **OpenStreetMap / Nominatim:** Geocoding.
- **FlyItalyADSB / adsb.lol:** Aircraft movements.
- **Realtime Trains:** Railway movements.

### Testing and security

- **Testing:** Pytest, Playwright, Ruff.
- **Privacy:** Local audio processing, opt-in cloud text analysis.
- **Security:** Server-side API keys, structured model outputs and evidence validation.

**One-sentence technical summary:**  
“GoldenEar combines local machine learning, digital signal processing, natural language processing and open-source intelligence to independently assess scam behaviour, synthetic speech and the physical evidence within a recording.”
