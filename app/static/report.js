export function report(data, feedback) {
  const { meta, events, verdicts, grid, enf, claims, transcript } = data;
  return [
    "CORROBORATE  /  " + data.id + (data.demo ? "  /  GENERATED DEMO" : ""),
    data.created,
    "\n01  Direction",
    ...Object.entries(claims)
      .filter(([, v]) => v)
      .map(([k, v]) => k + " · " + v),
    "Check the sender’s account against audible clues. Claimed times are UTC.",
    "\n02  Collection",
    ...Object.entries(meta).map(
      ([k, v]) =>
        (k === "sha256" ? "SHA-256" : k) + " · " + (v === "" ? "Unknown" : v),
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
        " · " +
        e.score +
        (e.correction
          ? " · Reviewer correction (not evidence) · " + e.correction
          : ""),
    ),
    events.length ? "" : "No clear tags.",
    "Automatic English speech · may be incomplete or wrong",
    ...transcript.map((t) => t.start + " s · " + t.text),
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
    ...verdicts.map(
      (v) =>
        v.status +
        " · " +
        v.claim +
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
    "Share privately. Matching clues cannot prove identity or authenticity. Missing clues do not establish deception. Edits and pressure may be missed. No synthetic-voice score.",
    "Call back on a known number. Ask a private question and never share codes.",
    "\n06  Feedback",
    feedback.trim() || "Pending independent verification.",
  ]
    .filter(Boolean)
    .join("\n");
}
