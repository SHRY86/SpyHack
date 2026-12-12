# Engineering decisions

- Python 3.12, FastAPI, vanilla browser modules and PyAV wheels keep setup independent of Node and a system FFmpeg. Bind to loopback.
- Store case state only in the current tab. Downloads belong to the user. No telemetry, remote inference or saved live recordings.
- Follow the stricter no-commit rule for recordings/. Generate the requested local example manifest from a tracked template outside that directory.
- Use checksum-pinned YAMNet with the local PocketSphinx US English recogniser on tagged speech only. Limit live recognition to four-second blocks. Automatic words can be wrong, especially for names, accents and codes.
- Disable synthetic voice detection pending a relevant labelled evaluation. Do not commit a placeholder classifier.
- Compare a claimed UTC time within ±1 hour against the available local NESO log. Compare both absolute drift and first differences. No external request reveals the claimed date.
- Optional aircraft context uses only a local index of adsb.lol positions for a supplied coordinate pair. No geocoding, unknown-location search, automatic multi-GB downloads or change to a verdict.

## Upgrade

- Run Whisper tiny.en with local voice activity detection, independent of the event label. Use the CPU and offline weights in both modes.
- Compare PANNs CNN14 16 kHz and YAMNet by AudioSet ID, with separate score and margin gates. Retain alternatives under Unknown sound. A correction is a listening note only.
- Separate public-record consent from AI consent. Use Elexon for the last 35 days with exact sampling only. Sparse data cannot generate a categorical verdict. Fall back to a NESO month if needed, for GMT logs from 2020. Cache grid records only.
- Rank coarse areas offline. Editable tags and local announcements carry more weight than mentions. A bell is context only. No Doppler location claims without aligned validation flights.
- AI suggestions must be literal spans in the submitted text. Accept only predeclared checks, evidence references and caveat choices. The app derives the verdict and explanation locally and only marks an AI comparison as reviewed if its evidence matches. No model-generated free-form prose or network actions.
- The explorer uses every sample in the 16 kHz analysis channel and a 512-point Hann STFT at 256-sample hops. The highlight is the central 90% of the mixture energy, except for the measured hum band. Only the playback preview route runs median-mask harmonic/percussive separation. Its output never enters the current case.
- Explicit form values take priority over a single ISO UTC mention or current-place statement. A timezone-aware editable creation tag can seed a reference lookup but cannot alone produce a weather inference. The public-record client never receives the full phrase.
- Real manifest evaluation scores only annotated structured fields. New transcript claims are available for human review and have no assumed ground truth.

## GoldenEar release

- Keep critical safety decisions independent of AI suggestions, sound labels and voice scores. Use locally stored guidance and constrain model explanations to validated finding descriptions.
- Require local, installed Ollama models. Keep remote lookups opt-in. Do not expose local media through a demo download route. A user selects either example through the normal file chooser.
- A named place can be a search lead. A geocoder cannot independently confirm a speaker location. Use separate evidence IDs for experimental grid and flight fits.
- Separate live speech alerts from slower detector work. Keep the local event log and replay in memory. Filtered background estimates are listening and exploration aids.
- Use local vector artwork, a procedural wire grid and high-contrast panels. Keep the printable verification brief independent of the screen palette.
