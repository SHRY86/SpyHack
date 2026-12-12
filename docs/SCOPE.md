# Evidence policy

A sender can replay, edit or layer a real sound. A correct grid match can date a background source. GPS tags, dates, announcements and speech can be inaccurate or deliberately misleading. Verify any request independently before acting.

## What the grades describe

- Explicit sound claims require a matching AudioSet ID from YAMNet and PANNs. Their top scores must reach 0.70 and 0.45 respectively, with top-two margins of 0.12 and 0.08. These are development gates, not probabilities. Speech-derived sound claims are inferences at most. Disputed or weak classes cannot support a verdict.
- ENF checks use four-second windows and four harmonic bands. Strong timing requires at least 90 seconds, valid opening samples, at least 85% usable windows, compatible harmonics, varying frequency, weighted correlation of at least 0.92, a lead of at least 0.08 over alternatives more than 30 seconds away and under 0.02 Hz RMS error. Only the explicit UTC start gets a firm timing grade. Within ten seconds is SUPPORTED. More than 120 seconds away is CONTRADICTED. Other offsets abstain.
- Editable GPS within 15 km of the reference point can suggest LIKELY. Over 80 km can suggest UNLIKELY. These rough thresholds are uncalibrated. Present-place statements and arrival announcements can suggest areas without verifying themselves. Namesakes, advertisements, quotations and transcription errors remain possible.
- Weather grades concern hourly regional precipitation. A trace of rain at any time in the hour does not establish exactly what a caller heard. Conditions may differ at the claimed spot. An editable creation time alone cannot justify a weather inference.
- Identity always abstains. Pressure phrases, apparent discontinuities, metadata discrepancies and nearby aircraft prompt review only. Absence of any clue cannot establish deception.

## Privacy and trust

Keep the service on loopback and obtain consent. Native media decoding carries risk even with bounded inputs and an allowlist. Use an isolated environment for untrusted files. Browser extensions, local processes and recipients of exported reports may see sensitive data.

External AI is optional for uploaded files. The local adapter serialises only text and structured evidence in a user message. It has no tools. A strict schema requires exact quoted spans, recognised checks, known evidence IDs and predefined caveat choices. Local code verifies evidence direction and writes the explanation using templates. It rejects unapproved fields, unknown IDs and direct grade requests. No third-party output is executed. This limits the impact of prompt injection without ensuring correct interpretation. Inspect the original audio and transcript.

The public-data switch is independent. The client only contacts fixed services using typed parameters. It may use the explicit UTC time, a single ISO UTC mention or a timezone-aware creation tag. Coordinates can come from the entered place, a current-place phrase or a location tag. Grid caches reveal queried periods. Weather lookups round coordinates to two decimal places. AI opt-in may disclose more precise information contained in the submitted text.

The full spectrogram covers the analysis channel up to 8 kHz. Each frequency highlight represents the central energy range of the entire interval or the detected hum band. The experimental median-mask listening aid cannot isolate a person or reliably remove interfering sources.
