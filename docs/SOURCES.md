# Sources, access and limits

Checked on 12 December 2026. Only the grid and weather clients made public data requests during integration testing. Test dates were fixed examples. Access and terms may change.

## Grid data

**Supported by National Energy SO Open Data.** The [NESO System Frequency portal](https://www.neso.energy/data-portal/system-frequency-data) documents one-second readings and GMT from January 2020. The [January 2022 CSV](https://api.neso.energy/dataset/cb1cc925-ecd8-4406-b021-3a3f368196e1/resource/43000c20-1208-4ca7-a419-712c7a1d375c/download/fnew-2022-1.csv) supplies the included six-hour excerpt under the [NESO Open Data Licence](https://www.neso.energy/data-portal/neso-open-licence). No key is needed. Historical lookup uses the [public catalogue](https://api.neso.energy/api/3/action/package_show?id=system-frequency-data) and verifies the download host, byte limit and timestamps. The October 2026 CSV was successfully fetched and parsed. Missing seconds remain missing. Monthly arrays are cached under the data cache directory.

**Contains BMRS data © Elexon Limited copyright and database right 2026.** The [Insights portal](https://developer.data.elexon.co.uk/) lists public keyless access. See [system frequency](https://bmrs.elexon.co.uk/api-documentation/endpoint/system/frequency), [API conditions](https://www.elexon.co.uk/bsc/data/balancing-mechanism-reporting-agent/copyright-licence-use-bmrs-api/) and [data licence](https://www.elexon.co.uk/bsc/data/balancing-mechanism-reporting-agent/copyright-licence-bmrs-data/). A direct request confirmed 15-second spacing. For dates less than 35 days old we compare observed instants with the measured trace. We do not invent intermediate measurements. Completed windows are cached by UTC hour. A failed recent lookup can fall back to the historical catalogue.

## Weather

[Open-Meteo historical weather](https://open-meteo.com/en/docs/historical-weather-api) provides hourly gridded reanalysis. The public tier is keyless for [qualifying non-commercial use](https://open-meteo.com/en/terms), subject to limits including 10,000 requests per day. Data attribution is required under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Review terms and obtain the appropriate plan before commercial use. The app compares rain, snow or dry claims with the hour ending after the claimed instant, including UTC midnight rollover. It allows five days for archive availability. The results show the source and basis. Null and missing measurements abstain.

## Aircraft

[adsb.lol historical archives](https://www.adsb.lol/docs/open-data/historical) are licensed under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See the [daily releases](https://github.com/adsblol/globe_history/releases). Public archive retrieval does not require an app key. The day files can be very large, so Corroborate guides the download and queries an index on your computer.

1. Use the UTC date in Source status. Choose a production archive for that day and, if necessary, adjacent days. Join the release parts and extract the traces according to the archive guide.
2. Run `.venv/bin/python -m scripts.import_adsb traces` with the extracted directory. This appends to the local SQLite index. Avoid duplicate imports.
3. Analyse the same file again with an explicit UTC start and claimed coordinates or a known place. If both models detect a qualifying aircraft sound, a point within 8 km horizontally and 45 seconds of the interval gives weak context. There is no test of altitude or audibility. Missing coverage is inconclusive. Only synthetic trace fixtures have been tested.

### Doppler assessment

[Provenance](https://github.com/jdak907/provenance) describes ridge tracking, fitting a moving propeller tone against tracks, candidate search and terrain checks. Its MIT code was not incorporated. A general Aircraft label supplies neither a reliable tone ridge nor aircraft identity. Before enabling location search, validate isolated rising-to-falling tonal passes, clock alignment, several plausible flights and negative controls with known observer positions. Use multiple independent passes where possible and measure wrong-area results and abstentions. Current location ranks use metadata and speech only. A bell adds context to an existing tram-area hypothesis without changing its rank.

## Rail and bus investigation

The [Rail Data Marketplace historical service product](https://raildata.org.uk/dashboard/dataProduct/P-2dfd6e84-c3e7-460f-8b3c-ac201d259f51/discussion) describes Darwin-based historic performance. A defensible comparison would require the applicable subscription, product licence and fair-use terms, a date, station pair and service window. No subscribed feed or credentials were tested.

[England’s Bus Open Data Service](https://www.gov.uk/guidance/find-and-use-bus-open-data) covers timetables, vehicle locations and fares. [BODS account settings](https://data.bus-data.dft.gov.uk/account/settings/) supply an API key after registration. Review [Open Government Licence terms](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) and the applicable feed notices. A live position cannot establish historic presence and a timetable shows a planned service. The app recognises transport claims, gives review guidance and explicitly marks both external transport checks as unqueried. It has no rail or bus secret fields.

## AI and model credits

The optional server adapter uses [Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create) with JSON mode, a bearer key and storage disabled. Review [provider data controls](https://developers.openai.com/api/docs/guides/your-data/) and [service terms](https://openai.com/policies/services-agreement/) before sharing information. Disabling storage does not guarantee zero retention. Other providers have separate terms. Calls may cost money. Only mocked responses were tested.

- [Whisper tiny.en for CTranslate2](https://huggingface.co/Systran/faster-whisper-tiny.en) via [faster-whisper](https://github.com/SYSTRAN/faster-whisper), MIT. English recognition is local.
- [Google YAMNet](https://github.com/tensorflow/models/tree/master/research/audioset/yamnet) using the [AudioMagic ONNX export](https://huggingface.co/audiomagic/yamnet-onnx), Apache 2.0.
- [PANNs CNN14](https://github.com/qiuqiangkong/audioset_tagging_cnn) using the [16 kHz ONNX export](https://huggingface.co/pranjal-pravesh/PANNs_CNN14_ONNX), labelled MIT by the exporter. Google AudioSet labels are [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- [Download revisions and SHA-256 checksums](../scripts/models.py) pin the inference assets. Weights are downloaded separately and excluded from Git.

## Transport, public names and credentials · 12 December 2026

- [FlyItalyADSB history](https://flyitalyadsb.com/data/api/docs/history/) and [schema](https://api.flyitalyadsb.com/openapi.json). X-Api-Key, overflights since 17 August 2026, Starter or higher, 10 searches/minute. We check one rounded 5 km circle, one agreed interval up to five minutes plus 60 seconds each side. Require sampled positions and a closest approach in the window. Coverage gaps, upload lag, audibility and clock offsets matter. Credit FlyItalyADSB and share adaptations of its data under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Public sample returned 403. Paid response matching tested with fixtures.
- [Realtime Trains specification](https://github.com/realtimetrains/api-specification/blob/main/specification/main.yml) and [terms](https://www.realtimetrains.co.uk/legal/). Bearer access on data.rtt.io, optional refresh exchange, token-specific quotas and history. A public recent station query returned 200, an older date returned 400. We compare actual arrival, departure or pass timestamps only, within two minutes of the first agreed train interval (up to five minutes). No schedules exported. Check your API agreement before commercial use or redistribution. Site terms do not grant general data redistribution rights.
- [Nominatim search](https://nominatim.org/release-docs/latest/api/Search/) and [policy](https://operations.osmfoundation.org/policies/nominatim/). Explicit public opt-in, first recognised public name only, fixed UK vocabulary, identifying user agent, local cache, single-process spacing above one second, switchable HTTPS endpoint. No autocomplete or bulk use. © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright). Names and lines can refer to destinations. No external map tiles. Map circles are index symbols.
- [C2PA SDK](https://pypi.org/project/c2pa-python/) and [verification settings](https://docs.rs/c2pa/latest/c2pa/settings/struct.Verify.html). Local embedded manifest only for selected containers. Remote fetch and OCSP off. Missing credentials are neutral. Validation cannot establish factual truth. Signed field examples unverified.

## GoldenEar additions · 12 December 2026

- **Pellav2 synthetic-voice detector.** Upstream `Sadanie/pellav2-audio-deepfake-detector`. At revision `b668eb4` the model card declared MIT (recorded by the `SpeechAntiSpoofingBenchmarks/Pellav2` re-host, which reproduces the MIT text, © 2026 Sadanie). On 12 December 2026 the current upstream repository (`38ddddef`, re-initialised) is gated and states a "Pella Community License" (free under $5M annual revenue). GoldenEar uses the MIT revision through the ungated ONNX export [`nakas/gpttrace-audio-pellav2-onnx@f42bb87`](https://huggingface.co/nakas/gpttrace-audio-pellav2-onnx) (MIT). If you rely on the current upstream release, review its licence. Preprocessing follows upstream `pellav2_infer.py`. No metrics are published by the author; the Speech Anti-Spoofing Arena lists third-party EERs.
- **Whisper small.en** for CTranslate2, [Systran/faster-whisper-small.en@d1d751a](https://huggingface.co/Systran/faster-whisper-small.en), MIT.
- **Speaker separation**: [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (Apache 2.0), pyannote segmentation 3.0 ONNX (MIT, licence file bundled), WeSpeaker ResNet34 VoxCeleb embedding.
- **Local AI**: [Ollama](https://ollama.com) with `qwen2.5:7b-instruct` (Apache 2.0). Runs on 127.0.0.1 only.
- **Feature libraries**: kaldi-native-fbank (Apache 2.0), pyloudnorm (MIT).
- **Official guidance** cited by findings is listed with quotes in [data/guidance.json](../data/guidance.json) and re-checked by `scripts/verify_sources.py`. Ofcom's current 7726 advice for calls is to copy the number and "share it in a text to 7726"; it does not mention a "Call" prefix, so GoldenEar uses Ofcom's wording.
- **AudioSet ontology** [audioset/ontology@d417d32](https://github.com/audioset/ontology), CC BY-SA 4.0, downloaded at setup and used for parent/child label relations.
- **CLAP** [laion/clap-htsat-unfused](https://huggingface.co/laion/clap-htsat-unfused) (Apache 2.0) via the ONNX export [Xenova/clap-htsat-unfused@c28f288](https://huggingface.co/Xenova/clap-htsat-unfused). Feature extraction reproduces ClapFeatureExtractor with `transformers.audio_utils` (Apache 2.0) without PyTorch.
- **Provenance** (https://github.com/jdak907/provenance), MIT, Copyright (c) 2026 Jeff Dumps. `straight_line_curve` in [app/doppler.py](../app/doppler.py) is adapted from `provenance_fx/physics.py`; the fit set-up follows `provenance_fx/measure.py`. The grid race and frame-mean flicker method follow its documented approach with our own code.
- **adsb.lol live API** `/v2/point/{lat}/{lon}/{radius}` (keyless tier, 500 requests a day per IP, ODbL 1.0). Optional during live capture only, location rounded to 0.01°, every 30 s. Historical daily dumps: [adsblol/globe_history](https://github.com/adsblol/globe_history) releases, importable with `scripts/import_adsb.py`.
- **Energy-Charts** `/v2/frequency` (Fraunhofer ISE, Freiburg; RG Continental Europe, 1 s from May 2022, max 3 days a request), CC BY 4.0, attribution energy-charts.info. Only used with the public-records opt-in.
