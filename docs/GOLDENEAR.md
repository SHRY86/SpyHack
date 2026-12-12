# GoldenEar · Dial Another Day

**How to explain the app, read the evidence and present a case**

Imagine a caller says, “I'm calling from your bank. Please read me your one-time passcode.” Even if the voice sounds completely natural, the request deserves attention. GoldenEar lets you replay the words that triggered the warning and see which parts of the story can be checked independently.

> **The 20-second pitch**\
> GoldenEar helps you check a suspicious call. It transcribes the conversation on your computer, flags risky requests and shows you where they happened. It also checks the voice and background for clues. You can listen to the evidence, see what remains uncertain and share a report.

### Three questions to keep separate

| Question | Where to look | What the answer means |
|---|---|---|
| What am I being asked to do? | Scam risk and claim checks | Recognised requests, pressure tactics and suggested next steps. |
| How does the voice sound to the detector? | Voice results | Whether usable speech resembles the model's human or synthetic examples. |
| Does the recording fit the story? | Place & time, Ledger & sources | Which specific claims fit the evidence, which conflict and which remain open. |

**Why separate them?** A person can read a scam script. A computer can read a harmless appointment reminder. A station announcement can be played through a speaker in another city. Each observation answers a different question.

### Follow the recording

1. **Collect.** Choose a file or listen live with consent. Record what the sender claims separately from what you observe.
2. **Process.** Put the audio on one timeline. Produce timed words, estimated speakers, sound labels and measurements.
3. **Check.** Apply the scam rules, score suitable speech and compare individual claims with the available evidence.
4. **Review.** Play the crucial seconds, test other explanations and export a case report.

**Presenting in a hurry?** Start with the pitch, use the example in [How the transcript becomes a warning](#how-the-transcript-becomes-a-warning), then follow the [three-minute walkthrough](#three-minute-walkthrough).

## From recording to timed words

### Why the app makes a working copy

The browser sends a recording of up to **60 minutes and 1 GiB** to the local GoldenEar server. The server reads the original bytes in chunks and calculates **SHA-256**, a fingerprint of that exact file. Someone with a second copy can check whether the bytes match. The fingerprint cannot establish what happened before the file was received.

The decoder takes the first audio track, including when the input is video. It mixes the channels into one **mono** signal and resamples it to **16,000 samples per second**. A sample is one measurement of the waveform's amplitude. This gives all the models a common clock. A word beginning at sample 48,000 starts at three seconds.

The decoded signal lives in temporary storage. The app can read sections as needed, though some models and the full browser view still need substantial memory. Progress reports show the current stage. Cancel takes effect at a processing checkpoint.

### How speech becomes text

1. **Find speech.** A voice activity detector helps skip silence. The file recogniser uses a 400 millisecond minimum silence setting. Speech recognition runs independently of the background sound labels.
2. **Recognise English.** Local faster-whisper runs Whisper on the CPU. It represents short pieces of sound as changing energy across frequency bands. A neural network uses those patterns and language context to predict word fragments, which are combined into text.
3. **Choose a reading.** For files, the app prefers the English small model and falls back to the English tiny model. It considers several candidate readings and filters out segments with weak recognition or a strong indication of no speech.
4. **Keep the timing.** Whisper estimates word start and end times. The transcript can now take the reviewer back to the relevant audio.

### How it decides who spoke

**Diarisation** means estimating who spoke when. Pyannote finds speech turns. WeSpeaker converts voice characteristics into lists of numbers called embeddings. Similar turns are grouped and numbered in order of first appearance.

GoldenEar groups words by punctuation and pauses. It assigns a sentence to the speaker with the most word time in it. A quick interruption can therefore land under the wrong name. “Speaker 1” is a temporary label within this recording. It establishes neither a real name nor an employer.

> **Show the audience** how to select a timestamp and listen. A missed word such as “never” can reverse the meaning of a request.

## How the transcript becomes a warning

### Follow one invented example

| Words the system receives | What the rules find | Why it matters |
|---|---|---|
| “I'm calling from your bank.” | UNVERIFIED identity | Saying where you work supplies no independent confirmation. |
| “Please read me your one-time passcode.” | FALSE in the context of the claimed banking procedure | The request conflicts with the guidance cited by the app. It triggers a critical warning. |
| “Never share your one-time passcode.” | No direct code request in this example | The rule checks for negation before treating the phrase as a request. |

The first two sentences together produce **HIGH** in a direct test of the text rules. The third sentence alone produces **LOW**. This example starts with typed test sentences supplied to the rules. A microphone recording adds the possibility of transcription errors.

### From a clause to a decision

The scanner divides recognised speech into short clauses. It looks for combinations of actions and objects, such as a request to read out a code, as well as signs of secrecy, urgency, money movement or attempts to dismiss a warning. Some checks use the previous two utterances for context. The findings keep the words, time, speaker when available, reason and relevant guidance.

**FALSE** describes a conflict with the cited guidance. **MISLEADING** flags tactics or framing that could mislead. **UNVERIFIED** marks an assertion the call cannot establish. **CONSISTENT** means the statement fits the guidance. These labels apply to individual statements.

| Overall risk | Rule used for the transcript |
|---|---|
| HIGH | Any critical rule fires, or the total reaches 6 points. |
| MEDIUM | No critical rule fires and the total is 3 to 5 points. |
| LOW | No critical rule fires and the total is below 3 points. Check that enough speech was recovered. If the transcript is empty, the call is unassessed. |

Each noncritical signal type contributes its weight once. Repetition cannot inflate the total. Reassuring signals can subtract at most four points. They cannot cancel a critical hit. Points are internal rule weights, never a probability of fraud.

### Correcting a mistake

In **Transcript**, replay the line, choose **Edit**, save it and select **Re-check corrections**. This reruns the local scam rules. The original acoustic measurements and separate evidence ledger stay unchanged. Typed case notes help define the claims to investigate. They do not become speech in the recording.

## Reading the waveform and spectrogram

**What do we mean by splitting wavelengths?** A microphone records changes in pressure over time. GoldenEar estimates which **frequencies** make up that signal. Frequency is cycles per second, measured in hertz (Hz). Wavelength is the physical distance a wave travels in one cycle. We can analyse a recording without measuring that distance.

### Two views of the same instant

| View | How to read it | What to look for |
|---|---|---|
| Waveform | Time runs left to right. Height shows signal amplitude. Colour follows detected sound classes. | A pause, a loud burst or where to begin playback. |
| Spectrogram | Time runs left to right. Frequency increases upwards. Colour intensity shows strength in a frequency band. | A steady tone makes a horizontal line. A click can make a short vertical streak. A changing pitch makes a curve. |
| Sound lanes | Each row marks detected intervals on the same timeline. | Select a segment to listen and inspect the highlighted frequency region. Labels can overlap. |

### How one column of the spectrogram is made

1. **Take a short slice.** The overview uses 512 samples, or 32 milliseconds at 16 kHz. Advance by 256 samples, or 16 milliseconds. Overlap helps keep brief sounds visible.
2. **Soften the edges.** A Hann window fades the edges of each slice. This reduces artificial frequency smearing caused by cutting a wave mid-cycle.
3. **Measure the mix.** A fast Fourier transform (FFT) calculates how strongly different frequencies contribute to the slice. Repeating it across time produces a short-time Fourier transform (STFT).
4. **Draw the result.** Decibels compress the range of strengths so quieter details remain visible. The mel scale gives lower frequencies more vertical room. The dB control changes the display range. It leaves the recording untouched.

With 16,000 samples per second the upper frequency limit is **8,000 Hz**. At a visible span of **12 seconds or less**, the explorer recalculates with 2,048 samples. Bin spacing improves from 31.25 Hz to about 7.8 Hz. Each slice now spans 128 milliseconds, so closely timed changes can blur together.

> **Try explaining it with a chord.** If two steady notes at 440 and 880 Hz play together, the waveform shows their sum. The spectrogram can show two bands at the same time. It still cannot tell whether one instrument or two produced them.

## Recognising and finding sounds

### Why use two sound models?

YAMNet and PANNs each compare short stretches of audio with learned examples of sound classes. The app combines their results in overlapping windows of about two seconds, advancing one second at a time. It aligns the models' label IDs, averages scores for shared classes and gives less weight to classes available from only one model.

The display can show a likely label, alternatives, a confidence tier and a possible background sound. Adjacent compatible detections merge into longer segments. Very quiet audio becomes silence. Very weak guesses can appear as **Unknown sound**.

### What qualifies as evidence?

A useful search hint can still be too weak for a claim. The evidence check uses the original audio and stricter criteria than the display.

| Required test | YAMNet | PANNs |
|---|---|---|
| Highest-ranked class | Same class as PANNs | Same class as YAMNet |
| Minimum top score | 0.70 | 0.45 |
| Minimum lead over the second choice | 0.12 | 0.08 |

These are score thresholds, not accuracy estimates. Silence and ambiguous body sounds such as panting are excluded from this evidence route even when the models agree.

**Why might cardboard sound like panting?** Repetitive rubbing and breath noise can share bursts of noisy energy. A classifier has no view of the object that caused them. This is a plausible explanation for a confusing label. Identifying the physical cause requires another observation. Review alternatives and listen before accepting a label.

### Search and listening tools

- **Sound search** uses CLAP to put a typed description and clips of audio into a shared numerical space. It ranks five-second windows spaced 2.5 seconds apart by similarity. A search for “train braking” can find audio worth replaying even if the main tag was different. A top result alone cannot verify a train.
- **Background labels** may use an experimental filter that favours steady energy under changing speech. It can miss real sounds or create artefacts. Only unfiltered model agreement enters the sound evidence check.
- **Listening previews** emphasise sustained tones or short percussive sounds using time and frequency masks. A mask changes the weight of parts of the spectrogram before converting it back to audio. Overlapping sources can leak into both previews. Use the original for decisions.

## How the voice check works

**Pellav2** is a separate local model for synthetic speech. Whisper asks which words were spoken. Pellav2 examines the acoustic patterns in the speech. It does not compare a caller with a known person's voiceprint.

### From speech to a speaker result

1. **Select windows.** For files, examine four seconds at a time, moving forward two seconds. Skip very quiet windows and those with less than half their duration covered by the transcript.
2. **Attribute carefully.** When speaker turns are available, a speaker needs at least 70% of a window's duration to own it. Mixed windows can remain unassigned. Without speaker turns, usable windows go into an “All speech” group.
3. **Prepare the signal.** Remove the constant offset and very low frequencies, then adjust loudness towards a common target. This helps reduce the effect of different recording levels.
4. **Measure acoustic patterns.** The app measures energy across 80 mel bands, normalises the features and pairs adjacent frames. Pellav2 returns a score for each window. The dividing threshold is 0.5.
5. **Combine windows.** A speaker needs at least three usable windows. The model checks the median score and how often the score reaches the threshold.

| Speaker label | Decision rule |
|---|---|
| Likely synthetic | Median at least 0.5 and at least 60% of usable windows at or above 0.5. |
| Likely human | Median below 0.5 and at most 20% of usable windows at or above 0.5. |
| Uncertain | Too few usable windows, mixed evidence or no usable model result. |

The overall file result becomes **likely synthetic** if at least one speaker meets that rule. It becomes **likely human** only when every scored speaker group is labelled likely human. Otherwise it remains uncertain.

### How to explain a score

If seven of ten usable windows cross the threshold, the fraction describes those ten windows. Adjacent windows overlap and share audio. It would be wrong to tell an audience that the caller has a 70% chance of being fake.

> **Keep the two decisions separate.** A likely-human voice asking for a passcode still triggers the scam warning. A generated voice reading a routine reminder can receive a low scam rating. Neither result authenticates the speaker.


## How a claim earns a verdict

The **claim ledger** checks individual assertions. The scam panel asks whether the caller's behaviour is risky. The ledger asks what an independent observation can establish about a particular statement.

### Trace a claim from input to evidence

1. **Identify the claim.** Dedicated fields capture identity, location, recording start in UTC and a claimed sound. Notes and transcript lines are split into smaller assertions. The app looks for clues about time, place, weather, transport, events, identity and pressure.
2. **Choose a check.** A sound claim calls for model agreement. A start time calls for a grid comparison. A name alone supplies no identity measurement. Questions, negations and ambiguous wording can leave a claim unresolved.
3. **Attach evidence.** Each observation has an identifier. For example, GRID refers to a grid comparison, GPS to an editable location tag and WX to historical weather. Sound IDs point back to timed events.
4. **Validate.** Code checks that cited IDs exist. A graded conclusion needs evidence on the appropriate side and an alternative explanation. Firm verdicts are limited to the measurement types below.

| Ledger verdict | How to read it |
|---|---|
| SUPPORTED | A reliable grid comparison fits the entered start, or both sound models clear the evidence thresholds for the selected sound. |
| LIKELY | An inference fits the evidence. For example, an editable location tag is near the claimed area. |
| CAN'T TELL | Evidence is missing, ambiguous, disputed or outside the system's ability to check. Identity normally ends here. |
| UNLIKELY | An inference points against the claim. For example, hourly weather conflicts with a clear weather assertion. Local conditions could differ. |
| CONTRADICTED | In this build, a reliable grid match places the opening more than two minutes away from the entered time. |

### Why two similar statements can score differently

Choosing “Siren” in **Claimed sound** asks a narrow question about an audible pattern. A qualifying match can support it. A spoken assertion about a siren can reach LIKELY. A further assertion about an emergency vehicle outside the building needs independent evidence. Playback could explain the same sound.

If the sound looks wrong, select it and **Save correction**. The correction stays in the report as a listening note. A ledger row supported by the disputed sound returns to CAN'T TELL. The new label does not automatically become evidence.

## How a recording can carry a clock

### What mains hum tells us

Electricity networks run close to a nominal frequency. In Great Britain that is 50 Hz. Small changes in supply and demand cause the frequency to drift over time. Electrical equipment can leave a faint version of that drift in nearby audio. This is called **electrical network frequency**, or ENF.

A constant 50 Hz tone tells us very little. The useful part is the sequence of small changes. GoldenEar compares their shape with a dated reference.

### Measuring the drift

1. **Isolate low frequencies.** Filter the working audio and reduce the sample rate in stages to 500 samples per second. Filtering first stops higher tones from folding into the hum range.
2. **Track the clearest band.** Search near 50, 100, 150 and 200 Hz. These multiples are harmonics. For example, a peak at 100.04 Hz in the second harmonic corresponds to 50.02 Hz at the fundamental.
3. **Follow it through time.** A four-second window moves forward one second at a time. The app estimates each peak between nearby frequency bins and measures how clearly it stands above surrounding noise.
4. **Check quality.** Dating needs at least 90 seconds, enough drift, agreement between strong bands and at least 85% usable estimates. For longer files, dating uses the opening ten minutes. The later trace is available for inspection.

### Comparing with a reference

The historical GB search compares candidate starts up to an hour either side of a UTC reference, subject to coverage. It combines agreement in the overall shape with agreement in second-to-second changes. The best match must stand apart from rivals, have small frequency error and include a clear opening.

| Reliable match relative to the entered start | Time verdict |
|---|---|
| At most 10 seconds away | SUPPORTED |
| More than 10 and at most 120 seconds away | CAN'T TELL |
| More than 120 seconds away | CONTRADICTED |

NESO data can support this search. The recent Elexon comparison uses readings 15 seconds apart and remains contextual. Without usable hum, reference coverage or a reliable match, the app abstains.

> **What can the clock establish?** A plausible time for hum on a shared grid. Many towns share that grid. A replay can carry an earlier hum, and a telephone connection can remove it altogether.

## Building a place and time estimate

### Start with the source of each clue

The app prefers an entered UTC start. Otherwise it looks for one unambiguous, explicitly dated UTC time in the text, then a time-zone-aware file creation date when no such time was found. Exporting a file can change that date. A reliable grid offset can adjust the reference used for movement checks.

A claimed place can guide a search. Simply looking it up on a map adds no independent evidence that the caller was there.

| Clue or service | What it contributes | What remains open |
|---|---|---|
| GPS and file metadata | A location or date stored in the file. | Tags can be changed, copied or stripped. |
| Speech and OpenStreetMap | Recognised place, station or line names can be checked against local references and Nominatim. An announcement carries more weight than a passing mention. | The speaker may be discussing a destination. An announcement can be replayed. |
| Open-Meteo | Hourly rain, snow or dry conditions around a reference area and time. | Conditions can vary within that hour and area. |
| FlyItalyADSB | Compares an agreed aircraft interval with reported traffic near a reference point, allowing 60 seconds either side. | An aircraft can be heard over a wide area. Coverage can be incomplete. |
| Realtime Trains | Checks reported movements at a specified station near an agreed train interval, allowing 120 seconds either side. | A matching service cannot locate the microphone. Bus checks are not automated. |

### Why the map may be empty

Candidate areas need a location tag, announcement context or a qualifying movement match. The app ranks areas using the kinds of clues available and flags distant competing evidence. Repeating a place name or geocoding it does not create independent witnesses. A bell can fit tram traffic but cannot identify a tram or city.

Read the reasons **for and against** each area, the source status and the suggested next collection step. “Needs key”, “failed”, “skipped” and “no result” mean different things. None proves the story false.

### Experimental clues

A suitable aircraft pass can yield a changing pitch curve. The Doppler fit estimates when the source passed closest under a simplified flight model. Other experiments compare GB and Continental European grid patterns or look for periodic brightness changes in video. Treat these as leads. None establishes the listener's address.

## Live mode and privacy

### What changes during a live call?

With everyone's consent, use a microphone near a speakerphone or share a supported browser tab with audio. A web page cannot reach inside a telephone call. Check the input meter and make sure the other side can be heard.

The browser sends small blocks of audio over a persistent local connection called a WebSocket. GoldenEar monitors signal level and clipping, filters out low-energy sound detections and groups nearby detections. Uncertain sounds are hidden by default.

Live speech collects until a pause or a six-second cap. The app can check partial speech before a turn finishes. It uses the smaller English Whisper model for speed, then scans the words for risky requests. Voice scoring runs separately. When processing falls behind, the app can skip voice work and display a notice. Alerts can arrive late or miss words. Live grid dating is off.

### What leaves the computer?

| Setting | Data flow |
|---|---|
| Local processing | Audio decoding, transcription, speaker grouping, sound tagging, voice analysis and rules run on your computer when the server runs locally. No provider key is required. |
| Local AI review | An installed Ollama model receives transcript text on the same computer. The default is Qwen 2.5 7B Instruct. If unavailable, the local rules still run. |
| Cloud AI | With opt-in, the configured provider receives entered claims, transcript text and structured evidence. The app keeps the API key on the server and sends no audio to the model. |
| Public records | Opt-in lookups can send times, public names, station codes or rounded locations. Grid and place results may be cached locally. Live aircraft snapshots have their own opt-in. |
| Strict offline | Disables automatic cloud and public checks for file analysis. Local models remain available. Opening an external source link is a separate action. |

### What stops the AI deciding the outcome?

The app treats case text as untrusted input. A spoken instruction to ignore the rules is part of the recording. Local model suggestions must point to actual words and cannot change the scam score. Cloud suggestions are checked against the supplied text and evidence IDs. Application code assigns the ledger verdicts.

**Optional keys.** Cloud review uses `LLM_API_KEY` and `LLM_MODEL`. Flight history uses `FIA_KEY` and rail uses `RTT_KEY`. Keep these settings in the local server's `.env` file.

**Before closing Live**, export the session log as JSON or CSV if needed. Replay and logs use browser memory. Exports can contain sensitive words and, for flight sessions, location or track data.

## Reviewing and sharing a case

### A six-step investigation

| Stage | What to do in GoldenEar |
|---|---|
| Direction | Write a question you can answer. “Did the caller ask for a passcode?” is more useful than “Is everything real?” |
| Collection | Preserve the original file. Record the claimed start, place and source separately. Decide which lookups are appropriate. |
| Processing | Run the checks. Look at which sources actually ran, then listen to the most important passages. |
| Analysis | Select a claim in **Case Report**. Compare competing explanations and record conflicts. |
| Dissemination | Print the one-page verification brief for the selected claim or export the detailed text report. Review personal details first. |
| Feedback | Record corrections, independent confirmation and what would change the conclusion. |

### Comparing explanations

The **Analysis of Competing Hypotheses** table asks how each piece of evidence fits three possibilities. Consider a fictional claim that the caller was at a station.

| Observation | Claim accurate | Mistake or wrong context | Staged or replayed |
|---|---|---|---|
| An announcement names the station | Fits | Neutral | Fits |
| An editable GPS tag points far away | Conflicts | Fits | Neutral |

These are illustrative reviewer choices. The announcement fits more than one story, so it does little to distinguish them. The distant tag deserves investigation, but it may belong to an exported copy. A useful next step is to obtain the original file and an independent time-stamped observation.

### Why give each source two grades?

The **Admiralty system** separates source reliability (A to F) from the credibility of this individual piece of information (1 to 6). A means completely reliable, E unreliable and F cannot judge. A 1 means independently confirmed, 5 improbable and 6 cannot judge. The initial **F6** means both are unassessed. Reviewer grades leave the measurements unchanged.

### File integrity checks

An abrupt waveform jump can mark a cut, a click or a natural impact. Check the neighbouring audio. On supported files, GoldenEar also checks embedded C2PA content credentials locally, with remote retrieval disabled. A missing credential is inconclusive. A valid one concerns the file's recorded provenance. The caller's story still needs its own evidence.

## Three-minute walkthrough

### Before presenting

On a prepared machine, run `make run` and open the local address printed in the terminal. For first installation, use Python 3.12 and `make setup` with internet access to download the models. Rehearse with an authorised example. Have a completed case ready so processing time does not consume the presentation.

| Time | What to show | What to say |
|---|---|---|
| 0:00–0:30 | **Check a call** and the example recording | “What would make us pause even if the voice sounded familiar?” |
| 0:30–1:05 | Risk, action and a timestamped finding | “We can replay the request that triggered the warning. Check the exact wording, especially any negation.” |
| 1:05–1:35 | **Transcript** and the speaker results | “Whisper recovers the words. Speaker grouping estimates who spoke when. A separate detector looks for synthetic speech.” |
| 1:35–2:05 | **Audio explorer** and a short zoom | “Height in the waveform shows amplitude. Height in the spectrogram shows frequency. These are two views of the same seconds.” |
| 2:05–2:35 | **Place & time** and **Ledger & sources** | “Here is what we could check, which sources ran and why a missing clue leaves the question open.” |
| 2:35–3:00 | **Case Report** | “The reviewer can compare explanations and share the evidence, limitations and next check.” |

**Offline fallback.** Enable Strict offline. **Try signal demo** creates two minutes of music, noise and hum with known grid variation. Show how a time match works and why the map can remain empty. This example contains no speech. Use a separate consented call for the scam demonstration.

### What the team can say about testing

The December 2026 development check used four recordings. Both readings of one scam script received HIGH. A routine appointment and an ordinary conversation received LOW. The generated scam and generated controls all received likely synthetic voice results. The human reading received likely human. No location candidates appeared in those four cases.

The examples share scripts and voices. They do not establish real-world accuracy or location performance. Real telephone networks, full hour-long inference and hardware delay still need independent testing.

**Closing line**\
“GoldenEar shows the words behind a warning, the evidence behind a claim and the questions we still need to answer.”
