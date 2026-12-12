import {judgements} from "./case.js";
const quote = (value) => String(value).replace(/[\r\n\u2028\u2029]+/g, " ");
export function report(data, feedback) {
  const { meta, events, verdicts, grid, enf, claims, transcript } = data;
  return [
    "CORROBORATE  /  " + data.id + (data.demo ? "  /  GENERATED DEMO" : ""),
    data.created,
    "\n01  Direction",
    quote(data.question),
    ...Object.entries(claims)
      .filter(([, v]) => v)
      .map(([k, v]) => k + " · " + quote(v)),
    "Check the sender’s account against audible clues. Claimed times are UTC.",
    "\n02  Collection",
    "Plan · "+quote(data.plan),
    ...Object.entries(meta).map(
      ([k, v]) =>
        (k === "sha256" ? "SHA-256" : k) +
        " · " +
        (v === "" ? "Unknown" : quote(v)),
    ),
    "\n03  Processing",
    "Local Whisper, YAMNet and PANNs · seconds from start · uncalibrated scores",
    ...Object.entries(data.sources || {}).map(
      ([key, value]) => key + " · " + value,
    ),
    ...(data.areas || []).map(
      (a, i) =>
        "Possible area " + (i + 1) + " · " + a.area + " · " + a.ids.join(", "),
    ),
    data.areas?.length
      ? "Ranks reflect clues only. Place mentions and editable tags can mislead."
      : "Insufficient area evidence.",
    ...Object.entries(data.evidence || {}).map(
      ([id, value]) => id + " · " + value,
    ),
    ...events.map(
      (e) =>
        e.start +
        "–" +
        e.end +
        " s · " +
        e.label +
        " · " +
        (e.state || "") +
        (e.yamnet
          ? " · YAMNet " +
            e.yamnet[0].label +
            " " +
            e.score +
            " / PANNs " +
            e.panns[0].label +
            " " +
            e.panns[0].score
          : "") +
        (e.correction ? " · Listening note · " + quote(e.correction) : ""),
    ),
    events.length ? "" : "No clear tags.",
    "Automatic English speech · may be incomplete or wrong",
    ...transcript.map((t) => t.start + " s · " + (t.speaker || "Speaker") + " · " + quote(t.text) + (t.corrected !== undefined ? " · Correction · " + quote(t.corrected) : "")),
    transcript.length ? "" : "No recognised words.",
    ...data.review,
    enf
      ? "Mains hum · " +
        enf.quality +
        " · " +
        (enf.coverage
          ? enf.harmonic * 50 +
            " Hz band, " +
            enf.snr +
            " dB, " +
            Math.round(enf.coverage * 100) +
            "% coverage"
          : "No reliable tone")
      : "Live grid matching disabled.",
    grid?.reason,
    grid?.searched ? "Start range · " + grid.searched.join(" to ") : "",
    "\n04  Analysis",
    ...(data.scam ? [
      "Scam risk · "+data.scam.level+" · "+data.scam.action,
      ...data.scam.directives.map(d=>d.text),
      ...data.scam.claims.map(c=>c.start+" s · "+c.finding+" · "+quote(c.quote)+" · "+c.reason+" · "+c.sources.join(", ")),
      ...Object.entries(data.scam.sources).map(([k,v])=>k+" · "+v.publisher+" · "+v.checked+" · "+v.url),
      "Voice · "+(data.voice?.overall||"uncertain"),
      "Where and when · "+data.place_time.status,
    ] : []),
    ...judgements(data),
    ...verdicts.map(
      (v) =>
        v.status +
        " · " +
        quote(v.claim) +
        " · " +
        v.confidence +
        (v.confidence === "Inference" ? "" : " confidence") +
        (v.start === null ? "" : " · " + v.start + " s") +
        "\n" +
        v.reason +
        "\n" +
        v.check +
        " · " +
        v.source +
        (v.model_reviewed ? " · AI reviewed" : "") +
        "\nFor · " +
        (v.supporting.join(", ") || "None measured") +
        " / Against · " +
        (v.opposing.join(", ") || "None measured") +
        (v.alternatives.length
          ? "\nAlternatives · " + v.alternatives.join(" ")
          : ""),
    ),
    verdicts.length ? "" : "No claims submitted.",
    "Pressure cues in entered words or transcript · " +
      (data.warnings.join(", ") || "None flagged"),
    "\n05  Dissemination",
    "What would change this assessment · "+quote(data.plan),
    "Share privately. Matching clues cannot prove identity or authenticity. Missing clues do not establish deception. Edits and pressure may be missed. No synthetic-voice score.",
    "Call back on a known number. Ask a private question and never share codes.",
    "\n06  Feedback",
    feedback.trim() || "Pending independent verification.",
  ]
    .filter(Boolean)
    .join("\n");
}
