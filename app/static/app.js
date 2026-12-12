import { report } from "./report.js";
import { capture } from "./live.js";
const $ = (id) => document.getElementById(id);
function charts(data) {
  waveform(data.wave, "wave");
  spectrum(data);
}
function waveform(peaks, id) {
  const w = $(id).getContext("2d");
  w.clearRect(0, 0, 800, 80);
  w.fillStyle = id === "monitor" ? "#83e7df" : "#2856d8";
  peaks.forEach((v, i) =>
    w.fillRect(i * 2, 40 - v * 39, 1.6, Math.max(1, 78 * v)),
  );
}
function spectrum(data) {
  const s = $("spectrum").getContext("2d");
  data.spectrum.forEach((col, i) =>
    col.forEach((v, j) => {
      s.fillStyle =
        "rgb(" +
        Math.round(14 + (v * v) / 290) +
        "," +
        (38 + Math.round(0.78 * v)) +
        "," +
        (53 + Math.round(0.48 * v)) +
        ")";
      s.fillRect(i, 127 - j, 1, 1);
    }),
  );
}

function render(data, file) {
  if ($("player").src) URL.revokeObjectURL($("player").src);
  $("player").src = URL.createObjectURL(file);
  $("results").hidden = false;
  fileReady = true;
  newCase(data);
  showClaims(data);
  $("areas").replaceChildren()
  line($("areas"),"h3","Possible areas")
  if(!data.areas.length)line($("areas"),"p","Not enough independent location clues.")
  for(const a of data.areas)line($("areas"),"p",a.area+" · "+a.ids.map(id=>data.evidence[id]).join(" / "))
  $("sources").replaceChildren()
  for(const [key,value] of Object.entries(data.sources))line($("sources"),"p",key+" · "+value)
  $("advice").replaceChildren();
  line(
    $("advice"),
    "h3",
    data.warnings.length
      ? "Check for pressure · " + data.warnings.join(", ")
      : "No pressure phrases flagged",
  );
  line(
    $("advice"),
    "p",
    "Call back on a known number and ask a question only the real person could answer. Never share a one-time code.",
  );
  line(
    $("advice"),
    "p",
    "Automatic English transcript · check against the audio. " +
      (data.transcript.map((t) => stamp(t.start) + " " + t.text).join(" / ") ||
        "No clear words recovered."),
  );
  charts(data);
  $("metadata").replaceChildren();
  line(
    $("metadata"),
    "p",
    data.review.join(" ") ||
      "No obvious jumps or date issues. Edits may still be present.",
  );
  for (const [k, v] of Object.entries(data.meta))
    line($("metadata"), "div", k + " · " + (v === "" ? "Unknown" : v));
  const hum = data.enf,
    ctx = $("trace").getContext("2d");
  $("quality").textContent = [
    hum.quality,
    hum.reason,
    hum.coverage
      ? hum.harmonic * 50 +
        " Hz band · " +
        hum.snr +
        " dB prominence · " +
        Math.round(hum.coverage * 100) +
        "% coverage"
      : "",
    data.grid?.reason,
  ]
    .filter(Boolean)
    .join(" · ");
  $("trace").hidden = !hum.trace.some((v) => v !== null);
  ctx.clearRect(0, 0, 800, 80);
  ctx.fillStyle = "#08796d";
  hum.trace.forEach((v, i) => {
    if (v !== null)
      ctx.fillRect(
        (i * 800) / hum.trace.length,
        40 - (v - 50) * 80,
        Math.max(2, 800 / hum.trace.length),
        3,
      );
  });
  timeline(data.events);
}
let demoFile;
$("file").onchange = () => {
  if (demoFile) for (const key of Object.keys(getClaims())) $(key).value = "";
  fileReady = false;
  demoFile = null;
  $("filename").textContent =
    $("file").files[0]?.name || "Drop audio or video here";
  $("formats").textContent = "WAV, MP3, M4A, MP4, WebM and more";
  $("results").hidden = true;
  $("status").textContent = "";
};
$("demo").onclick = async () => {
  const preparing = ["liveTab", "reportTab", "file", "analyse", "demo"];
  preparing.forEach((k) => ($(k).disabled = true));
  $("status").textContent = "Generating demo locally…";
  try {
    const response = await fetch("/demo.wav");
    if (!response.ok) throw Error("Demo unavailable. Check the local server.");
    demoFile = new File([await response.blob()], "Generated demo.wav", {
      type: "audio/wav",
    });
    $("file").value = "";
    $("filename").textContent = "Generated demo · 2 minutes";
    $("formats").textContent = "Simulated music, hum and caller notes";
    for (const [key, value] of Object.entries({
      who: "Bank agent",
      where: "Leeds",
      event: "Music",
      when: "2022-01-01T00:05",
      notes: "Transfer money right now. Do not tell anyone.",
    }))
      $(key).value = value;
    preparing.forEach((k) => ($(k).disabled = false));
    $("caseForm").requestSubmit();
  } catch (err) {
    $("status").textContent = err.message;
    preparing.forEach((k) => ($(k).disabled = false));
  }
};
$("caseForm").onsubmit = async (e) => {
  e.preventDefault();
  const file = demoFile || $("file").files[0];
  if (!file) {
    $("status").textContent = "Choose a recording first.";
    return;
  }
  const label = $("analyse").innerHTML;
  const locks = [
    "liveTab",
    "reportTab",
    "analyse",
    "ai","publicData",
    "demo",
    "file",
    ...Object.keys(getClaims()),
  ];
  locks.forEach((k) => ($(k).disabled = true));
  $("results").hidden = true;
  $("status").textContent = "Checking audio locally…";
  $("analyse").textContent = "Analysing…";
  try {
    const response = await fetch("/analyse", {
      method: "POST",
      body: file,
      headers: { "X-Claims": encodeURIComponent(JSON.stringify(getClaims())), "X-Public":$("publicData").checked&&!demoFile?"yes":"no","X-AI":$("ai").checked&&!demoFile?"yes":"no" },
    });
    const data = await response.json();
    if (!response.ok) throw Error(data.detail);
    data.demo = !!demoFile;
    $("resultTitle").textContent = demoFile
      ? "Generated demo · simulated audio and caller notes"
      : file.name;
    $("ai").checked=$("publicData").checked=false;
    render(data, file);
    $("status").textContent = "";
    $("resultTitle").tabIndex = -1;
    $("resultTitle").focus({ preventScroll: true });
    $("results").scrollIntoView({ block: "start" });
  } catch (err) {
    $("status").textContent = err.message;
  } finally {
    $("analyse").innerHTML = label;
    locks.forEach((k) => ($(k).disabled = false));
  }
};

const stamp = (t) =>
  Math.floor(t / 60) +
  ":" +
  String(Math.floor(t % 60)).padStart(2, "0") +
  "." +
  (Math.floor(t * 10) % 10);
function timeline(events, playable = true) {
  $("events").replaceChildren();
  if (!events.length) $("events").textContent = "No clear sounds detected.";
  for (const event of events) {
    const b = document.createElement(playable ? "button" : "span");
    b.textContent =
      stamp(event.start) +
      " – " +
      stamp(event.end) +
      "  ·  " +
      event.label +
      "  " +
      event.score.toFixed(2);
    if (playable)
      b.onclick = async () => {
        $("player").currentTime = event.start;
        try {
          await $("player").play();
        } catch {
          $("status").textContent =
            "Playback unavailable in this browser. Try a WAV file.";
        }
      };
    $("events").append(b);
  }
}

const getClaims = () =>
  Object.fromEntries(
    ["who", "where", "when", "event", "notes"].map((key) => [
      key,
      $(key).value,
    ]),
  );
function line(parent, tag, text, cls = "") {
  const el = document.createElement(tag);
  el.textContent = text;
  el.className = cls;
  parent.append(el);
  return el;
}
function showClaims(data) {
  const root = $("verdicts");
  root.replaceChildren();
  if (!data.verdicts.length)
    line(root, "p", "No claims entered. Review the evidence below.");
  for (const v of data.verdicts) {
    const row = line(root, "article", "");
    line(row, "strong", v.status, v.status.toLowerCase());
    line(row,"b",v.claim)
    line(row,"small",v.check+" · "+v.source+(v.model_reviewed?" · AI reviewed":""))
    if(v.confidence==="Inference")line(row,"b","Inference")
    for(const [key,title] of [["supporting","For"],["opposing","Against"],["context","Context"]]){
      if(v[key]?.length||v.confidence==="Inference"&&key!=="context")
        line(row,"p",title+" · "+(v[key]?.map(id=>id+" — "+data.evidence[id]).join(" / ")||"None measured"))
    }
    if(v.alternatives?.length)line(row,"p","Alternatives · "+v.alternatives.join(" "))
    line(
      row,
      "p",
      v.reason +
        " · " +
        v.confidence +
        (v.start === null ? "" : " · " + stamp(v.start)),
    );
  }
}

const claimState = {};
let stopCapture;
function view(id) {
  if (id !== "report" && !$(id + "Claims").contains($("claims"))) {
    claimState[$("claims").parentElement.id] = getClaims();
    $(id + "Claims").append($("claims"));
    for (const k of Object.keys(getClaims()))
      $(k).value = claimState[id + "Claims"]?.[k] || "";
  }
  window.scrollTo(0, 0);
  if (id !== "upload") $("player").pause();
  if (id === "report") refresh();
  for (const name of ["upload", "live", "report"]) {
    $(name).hidden = name !== id;
    $(name + "Tab").setAttribute("aria-pressed", name === id);
  }
  $("status").textContent = "";
  $("results").hidden =
    id !== "upload" ||
    !$("player").src ||
    current?.meta?.source?.startsWith("Live") ||
    !fileReady;
}
$("reportTab").onclick = () => view("report");
$("uploadTab").onclick = () => view("upload");
$("liveTab").onclick = () => view("live");
$("consent").onchange = () => ($("start").disabled = !$("consent").checked);
$("start").onclick = async () => {
  for (const key of [
    "uploadTab",
    "reportTab",
    "source",
    "consent",
    "start",
    ...Object.keys(getClaims()),
  ])
    $(key).disabled = true;
  $("updates").textContent = "Waiting for permission…";
  $("liveWarnings").textContent = "";
  $("details").open = false;
  const claims = getClaims();
  stopCapture = await capture(
    $("source").value === "tab",
    claims,
    (data) => {
      if (data.seconds === 1)
        newCase({
          claims,
          events: [],
          transcript: [],
          warnings: [],
          review: [],
        });
      current.meta = {
        source:
          "Live " +
          $("source").value +
          " · mono PCM16 LE 16 kHz, completed seconds only",
        seconds: data.seconds,
        sha256: data.sha256,
      };
      for (const event of data.events.filter((e) => e.end > data.seconds - 1)) {
        const earlier = current.events.findLast((e) => e.label === event.label);
        if (earlier && earlier.end >= event.start) {
          earlier.end = event.end;
          earlier.score = Math.max(earlier.score, event.score);
        } else current.events.push(event);
      }
      current.transcript.push(...data.transcript);
      current.warnings = [...new Set([...current.warnings, ...data.warnings])];
      current.verdicts = data.verdicts;
      current.areas=data.areas
      current.evidence=data.evidence
      current.sources=data.sources
      waveform(data.wave, "monitor");
      if (data.warnings.length)
        $("liveWarnings").textContent =
          "Pause and verify · " + data.warnings.join(", ");
      $("updates").textContent = [
        stamp(data.seconds),
        data.warning,
        ...data.events.map((e) => e.label),
      ]
        .filter(Boolean)
        .join(" · ");
    },
    (msg) => {
      $("updates").textContent = msg;
      for (const key of [
        "uploadTab",
        "reportTab",
        "source",
        "consent",
        ...Object.keys(getClaims()),
      ])
        $(key).disabled = false;
      $("consent").checked = false;
      $("start").hidden = false;
      $("stop").hidden = true;
    },
  );
  if (stopCapture) {
    $("start").hidden = true;
    $("stop").hidden = false;
    $("updates").textContent = "Listening…";
  }
};
$("stop").onclick = () => stopCapture?.();
window.addEventListener("pagehide", () => stopCapture?.());
let current,
  fileReady = false;
view("upload");

function newCase(data) {
  current = {
    ...data,
    id: crypto.randomUUID().slice(0, 8),
    created: new Date().toISOString(),
  };
  $("feedback").value = "";
}
function refresh() {
  $("empty").hidden = !!current;
  $("case").hidden = !current;
  if (current) {
    const summary = $("summary");
    summary.replaceChildren();
    for (const section of report(current, $("feedback").value).split(
      /\n\n(?=0[1-6]  )/,
    )) {
      const [title, ...info] = section.split("\n");
      line(summary, "h3", title);
      line(summary, "div", info.join("\n"));
    }
  }
}
$("feedback").oninput = refresh;
$("download").onclick = () => {
  const a = document.createElement("a");
  a.download = "Corroborate-" + current.id + ".txt";
  a.href = URL.createObjectURL(
    new Blob([report(current, $("feedback").value)], { type: "text/plain" }),
  );
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
};
$("event").onchange = () => {
  $("where").placeholder =
    $("event").value === "Aircraft"
      ? "Latitude, longitude"
      : "e.g. Leeds station";
};
$("goUpload").onclick = () => view("upload");
$("openReport").onclick = () => view("report");
const drop = $("drop");
drop.ondragover = (e) => {
  e.preventDefault();
  drop.classList.add("over");
};
drop.ondragleave = () => drop.classList.remove("over");
drop.ondrop = (e) => {
  e.preventDefault();
  drop.classList.remove("over");
  if ($("file").disabled) return;
  if (e.dataTransfer.files.length !== 1) {
    $("status").textContent = "Choose one recording at a time.";
    return;
  }
  $("file").files = e.dataTransfer.files;
  $("file").onchange();
};
