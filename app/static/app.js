import { viewer } from "./viewer.js";
import {matrix,brief} from "./case.js";
import { report } from "./report.js";
import { capture } from "./live.js";
import { verdict } from "./verdict.js";
import { transcript } from "./transcript.js";
import { soundSearch } from "./soundsearch.js";
import { studio } from "./livestudio.js";
const $ = (id) => document.getElementById(id);
function waveform(peaks, id) {
  const w = $(id).getContext("2d");
  w.clearRect(0, 0, 800, 80);
  w.fillStyle = id === "monitor" ? "#F6DB7A" : "#ECCE66";
  peaks.forEach((v, i) =>
    w.fillRect(i * 2, 40 - v * 39, 1.6, Math.max(1, 78 * v)),
  );
}
import {areaMap} from "./map.js";
import {firstTab} from "./workspace.js";
function render(data, file) {
  firstTab();
  viewer(data, () => showClaims(data));
  const seek = async (t) => {
    const p = $("player");
    p.currentTime = t;
    try {
      await p.play();
    } catch (error) {
      if (error.name !== "AbortError") $("status").textContent = "Playback unavailable. Try the audio controls.";
    }
  };
  const draw = () => {
    verdict($("verdict"), data, seek);
    transcript($("transcriptPanel"), data, seek, $("player"), (scam) => { data.scam = current.scam = scam; draw(); });
  };
  draw();
  soundSearch($("soundPanel"), data, seek);
  $("results").hidden = false;
  fileReady = true;
  newCase(data);
  showClaims(data);
  $("areas").replaceChildren();
  line($("areas"), "h3", "Place and time");
  for (const clue of data.constraints) line($("areas"),"p",clue);
  areaMap($("areas"),data);
  if (!data.areas.length)
    line($("areas"), "p", "Not enough evidence to rank locations. Add a UTC start and public place or station code, then look for a clear announcement.");
  if (data.areas.length)
    line(
      $("areas"),
      "small",
      "Numbers show ranked areas. Circles mark coarse centres and have no distance scale. A spoken location or editable tag may be misleading.",
    );
  data.areas.forEach((a, i) =>
    line(
      $("areas"),
      "p",
      i +
        1 +
        ". " +
        a.area +
        " · " +
        "For · "+a.ids.map((id) => id + " — " + data.evidence[id]).join(" / ")+
        " Against · "+(a.against.map(id=>id+" — "+data.evidence[id]).join(" / ")||"No competing location clue.")+
        " "+a.limits.join(" ")+" "+a.next,
    ),
  );
  $("sources").replaceChildren();
  for (const [key, value] of Object.entries(data.sources))
    line($("sources"), "p", key + " · " + value);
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
  ctx.fillStyle = "#ECCE66";
  hum.trace.forEach((v, i) => {
    if (v !== null)
      ctx.fillRect(
        (i * 800) / hum.trace.length,
        40 - (v - 50) * 80,
        Math.max(2, 800 / hum.trace.length),
        3,
      );
  });
}
let demoFile;
$("file").onchange = () => {
  $("ai").checked = $("publicData").checked = false;
  if (demoFile) for (const key of Object.keys(getClaims())) $(key).value = "";
  $("player").pause();
  $("preview").pause();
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
import {stream} from "./stream.js";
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
    "ai",
    "publicData", "localAI", "offline",
    "question", "plan",
    "demo",
    "file",
    ...Object.keys(getClaims()),
  ];
  locks.forEach((k) => ($(k).disabled = true));
  $("results").hidden = true;
  $("player").pause();
  $("preview").pause();
  $("status").textContent =
    ($("ai").checked || $("publicData").checked) && !demoFile
      ? "Analysing locally and checking selected sources…"
      : "Checking audio locally…";
  $("analyse").textContent = "Analysing…";
  const controller = new AbortController();
  $("working").hidden = false;
  $("progress").removeAttribute("value");
  $("working").scrollIntoView({block:"center"});
  $("cancel").onclick = () => controller.abort();
  try {
    const data = await stream({
      signal: controller.signal,
      method: "POST",
      body: file,
      headers: {
        "X-Viewer": "full",
        "X-Claims": encodeURIComponent(JSON.stringify(getClaims())),
        "X-Public": $("publicData").checked && !demoFile && !$("offline").checked ? "yes" : "no",
        "X-AI": $("ai").checked && !demoFile && !$("offline").checked ? "yes" : "no",
        "X-Local-AI": $("localAI").checked ? "yes" : "no",
        "X-Offline": $("offline").checked || demoFile ? "strict" : "off",
      },
    }, $("progress"), $("status"));
    data.demo = !!demoFile;
    $("resultTitle").textContent = demoFile
      ? "Generated demo · simulated audio and caller notes"
      : file.name;
    render(data, file);
    $("status").textContent = "";
    $("resultTitle").tabIndex = -1;
    $("resultTitle").focus({ preventScroll: true });
    $("results").scrollIntoView({ block: "start" });
  } catch (err) {
    controller.abort();
    $("status").textContent = err.name === "AbortError" ? "Cancelled. Choose a file or try again." :
      err instanceof TypeError && /fetch|network/i.test(err.message) ? "Lost contact with the local server. Start it again and retry." : err.message;
  } finally {
    $("working").hidden = true;
    $("ai").checked = $("publicData").checked = false;
    $("analyse").innerHTML = label;
    locks.forEach((k) => ($(k).disabled = false));
    $("offline").onchange();
  }
};

const stamp = (t) =>
  Math.floor(t / 60) +
  ":" +
  String(Math.floor(t % 60)).padStart(2, "0") +
  "." +
  (Math.floor(t * 10) % 10);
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
    line(row, "b", v.claim);
    const origin = v.source.startsWith("T")
      ? "Transcript " + v.source.slice(1)
      : v.source === "notes"
        ? "Typed text"
        : "Entered claim";
    line(
      row,
      "small",
      v.check + " · " + origin + (v.model_reviewed ? " · AI reviewed" : ""),
    );
    if (v.confidence === "Inference") line(row, "b", "Inference");
    for (const [key, title] of [
      ["supporting", "For"],
      ["opposing", "Against"],
      ["context", "Context"],
    ]) {
      if (v[key]?.length || (v.confidence === "Inference" && key !== "context"))
        line(
          row,
          "p",
          title +
            " · " +
            (v[key]?.map((id) => id + " — " + data.evidence[id]).join(" / ") ||
              "None measured"),
        );
    }
    if (v.alternatives?.length)
      line(row, "p", "Alternatives · " + v.alternatives.join(" "));
    line(
      row,
      "p",
      v.reason +
        (v.confidence === "Inference"
          ? ""
          : " · " + v.confidence + " confidence") +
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
  if (id !== "upload") {
    $("player").pause();
    $("preview").pause();
  }
  if (id === "report") {
    if(current) matrix(current,refresh);
    refresh();
  }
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
  const session = studio($("studio"));
  session.system(0, "Capture started · audio stays in this tab and the local server's memory");
  stopCapture = await capture(
    $("source").value === "tab",
    claims,
    (data) => {
      session.message(data);
      if (data.type === "voice" || data.type === "notice") return;
      if (data.type === "speech" || data.type === "partial") {
        current?.transcript.push(...(data.transcript || []));
        if (current) current.warnings = [...new Set([...current.warnings, ...(data.warnings || [])])];
        if (data.alerts.length) $("liveWarnings").textContent = "STOP · " + data.alerts.map((a) => a.label).join(", ") + " · " + data.risk.action;
        return;
      }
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
      for (const event of data.events.filter((e) => e.end > data.seconds - 1 && data.display.includes(e.label) && ($('uncertain').checked || e.label !== 'Unknown sound'))) {
        const earlier = current.events.findLast((e) => e.label === event.label);
        if (earlier && earlier.end + 0.6 >= event.start) {
          earlier.end = event.end;
          earlier.score = Math.max(earlier.score, event.score);
        } else current.events.push(event);
      }
      current.warnings = [...new Set([...current.warnings, ...data.warnings])];
      current.verdicts = data.verdicts;
      current.areas = data.areas;
      current.evidence = data.evidence;
      current.sources = data.sources;
      waveform(data.wave, "monitor");
      if (data.warnings.length)
        $("liveWarnings").textContent =
          "Pause and verify · " + data.warnings.join(", ");
      $("updates").textContent = [
        stamp(data.seconds),
        data.warning,
        ...data.display.filter(label => $('uncertain').checked || label !== 'Unknown sound'),
      ]
        .filter(Boolean)
        .join(" · ");
    },
    (msg) => {
      clearInterval(flightTimer);
      session.system(current?.meta?.seconds || 0, msg);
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
    (audio) => session.audio(audio),
  );
  clearInterval(flightTimer);
  if (stopCapture && $("flights").checked && !$("offline").checked) {
    const lat = parseFloat($("flightLat").value), lon = parseFloat($("flightLon").value);
    if (Number.isFinite(lat) && Number.isFinite(lon)) {
      const poll = async () => {
        try {
          if (!$("flights").checked || $("offline").checked) return;
          const r = await fetch("/flights/snapshot", {
            method: "POST", headers: {"X-Consent":"adsb", "Content-Type":"application/json"},
            body: JSON.stringify({lat:+lat.toFixed(2), lon:+lon.toFixed(2), radius:+$("flightRadius").value || 10})
          });
          const body = await r.json();
          if (!r.ok) throw Error(body.detail);
          session.flight(current?.meta?.seconds || 0, body);
        } catch (err) {
          session.system(current?.meta?.seconds || 0, "Flight snapshot failed · " + err.message);
        }
      };
      poll();
      flightTimer = setInterval(poll, 30000);
    } else session.system(0, "Flight snapshots skipped · enter latitude and longitude");
  }
  if (stopCapture) {
    $("start").hidden = true;
    $("stop").hidden = false;
    $("updates").textContent = "Listening…";
  }
};
let flightTimer;
$("stop").onclick = () => {
  clearInterval(flightTimer);
  stopCapture?.();
};
window.addEventListener("pagehide", () => stopCapture?.());
let current,
  fileReady = false;
view("upload");

function newCase(data) {
  current = {
    ...data,
    focus:0,grades:{},matrix:{},
    question:$("question").value.trim() || "What can this recording establish?",
    plan:$("plan").value.trim() || "Get the original and verify time and place independently.",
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
$("print").onclick=()=>{brief(current,$("feedback").value);window.print();};
$("feedback").oninput = refresh;
$("download").onclick = () => {
  const a = document.createElement("a");
  a.download = "GoldenEar-" + current.id + ".txt";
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
      : "e.g. Leeds station or CRS LDS";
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

$("offline").onchange = () => {
  const strict = $("offline").checked;
  for (const k of ["ai", "publicData", "flights"]) {
    if (strict) $(k).checked = false;
    $(k).disabled = strict;
  }
};
fetch("/capabilities").then((r) => r.json()).then((c) => {
  const box = $("capList");
  box.replaceChildren();
  line(box, "h4", "On this computer");
  for (const [k, v] of Object.entries(c.local)) line(box, "p", k + " · " + v);
  line(box, "h4", "Only if you opt in · what each lookup sends");
  for (const [k, v] of Object.entries(c.online)) line(box, "p", k + " · " + v);
}).catch(() => { $("capList").textContent = "Could not read local capabilities."; });
