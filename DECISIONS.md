# Engineering decisions

- Python 3.12, FastAPI, vanilla browser modules and PyAV wheels keep setup independent of Node and a system FFmpeg. Bind to loopback.
- Store case state only in the current tab. Downloads belong to the user. No telemetry, remote inference or saved live recordings.
- Follow the stricter no-commit rule for recordings/. Generate the requested local example manifest from a tracked template outside that directory.
- Use checksum-pinned YAMNet with the local PocketSphinx US English recogniser on tagged speech only. Limit live recognition to four-second blocks. Automatic words can be wrong, especially for names, accents and codes.
- Disable synthetic voice detection pending a relevant labelled evaluation. Do not commit a placeholder classifier.
- Compare a claimed UTC time within ±1 hour against the available local NESO log. Compare both absolute drift and first differences. No external request reveals the claimed date.
- Optional aircraft context uses only a local index of adsb.lol positions for a supplied coordinate pair. No geocoding, unknown-location search, automatic multi-GB downloads or change to a verdict.
