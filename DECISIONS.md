# Engineering decisions

- Python 3.12, FastAPI, vanilla browser modules and PyAV wheels keep setup independent of Node and a system FFmpeg. Bind to loopback.
- Store case state only in the current tab. Downloads belong to the user. No telemetry, remote inference or saved live recordings.
- Follow the stricter no-commit rule for recordings/. Generate the requested local example manifest from a tracked template outside that directory.
