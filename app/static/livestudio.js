// Live session memory: full-band scrolling spectrogram (whole session, zoom, scrub,
// replay) and a timestamped, filterable, exportable log. Everything stays in this tab.
import { clock } from "./verdict.js";

const N = 2048;
const ROWS = 256;
const rev = Uint16Array.from({ length: N }, (_, i) => parseInt(i.toString(2).padStart(11, "0").split("").reverse().join(""), 2));
const cosT = Float64Array.from({ length: N / 2 }, (_, i) => Math.cos((-2 * Math.PI * i) / N));
const sinT = Float64Array.from({ length: N / 2 }, (_, i) => Math.sin((-2 * Math.PI * i) / N));
const hann = Float64Array.from({ length: N }, (_, i) => 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (N - 1)));

function power(block) {
  const re = new Float64Array(N), im = new Float64Array(N);
  for (let i = 0; i < N; i++) re[rev[i]] = block[i] * hann[i];
  for (let size = 2; size <= N; size *= 2) {
    const half = size / 2, step = N / size;
    for (let i = 0; i < N; i += size)
      for (let j = 0; j < half; j++) {
        const k = i + j + half, w = j * step;
        const a = re[k] * cosT[w] - im[k] * sinT[w], b = re[k] * sinT[w] + im[k] * cosT[w];
        re[k] = re[i + j] - a; im[k] = im[i + j] - b;
        re[i + j] += a; im[i + j] += b;
      }
  }
  const out = new Float64Array(N / 2);
  for (let i = 0; i < N / 2; i++) out[i] = re[i] * re[i] + im[i] * im[i];
  return out;
}

const TYPES = ["alert", "transcript", "warning", "sound", "voice", "flight", "system"];
const AIRCRAFT = /aircraft|airplane|jet|propeller|helicopter/i;
const alt = (a) => (a.alt_baro === "ground" ? "on the ground" : a.alt_baro + " ft");

export function studio(root) {
  const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  };
  root.replaceChildren();
  const alert = el("div", "liveAlert");
  alert.setAttribute("role", "alert");
  alert.hidden = true;
  const status = el("div", "liveStatus");
  const risk = el("span", "tier t-low", "RISK —");
  const delay = el("output", "", "Delay —");
  const length = el("output", "", "0:00 in memory");
  status.append(risk, delay, length);

  const canvas = el("canvas", "liveSpec");
  canvas.width = 1200;
  canvas.height = 280;
  canvas.setAttribute("aria-label", "Session spectrogram. Drag to scrub.");
  const axis = el("div", "specAxis");
  const controls = el("div", "specControls");
  const zoom = el("input");
  zoom.type = "range";
  zoom.min = "5";
  zoom.max = "600";
  zoom.value = "30";
  zoom.setAttribute("aria-label", "Seconds shown");
  const zoomOut = el("output", "", "30 s");
  const follow = el("label", "check");
  const followBox = el("input");
  followBox.type = "checkbox";
  followBox.checked = true;
  follow.append(followBox, " Follow live");
  const play = el("button", "", "Replay from cursor");
  const stopPlay = el("button", "", "Stop replay");
  play.type = stopPlay.type = "button";
  controls.append(el("span", "", "Zoom"), zoom, zoomOut, follow, play, stopPlay);

  const logHead = el("div", "logHead");
  const filters = {};
  for (const t of TYPES) {
    const l = el("label", "check");
    const c = el("input");
    c.type = "checkbox";
    c.checked = true;
    c.onchange = () => renderLog();
    filters[t] = c;
    l.append(c, " " + t);
    logHead.append(l);
  }
  const query = el("input");
  query.type = "search";
  query.placeholder = "Filter log";
  query.oninput = () => renderLog();
  const exJSON = el("button", "", "Export JSON");
  const exCSV = el("button", "", "Export CSV");
  exJSON.type = exCSV.type = "button";
  logHead.append(query, exJSON, exCSV);
  const log = el("ol", "liveLog");
  log.setAttribute("aria-live", "polite");
  root.append(alert, status, canvas, axis, controls, el("h3", "", "Session log"), logHead, log);

  const cols = []; // Uint8Array(ROWS) per column
  let rate = 48000, colSeconds = N / 48000, edges = null;
  const pcm = []; // Int16Array seconds at 16 kHz for replay
  const entries = [];
  let cursor = 0, viewEnd = 0, dragging = false, source = null, ctx = null, frame = 0;

  function mapRows() {
    edges = new Uint16Array(ROWS + 1);
    const lo = Math.log(20), hi = Math.log(rate / 2);
    for (let r = 0; r <= ROWS; r++) edges[r] = Math.min(N / 2, Math.max(1, Math.round((Math.exp(lo + ((hi - lo) * r) / ROWS) * N) / rate)));
    axis.textContent = `20 Hz – ${(rate / 2000).toFixed(1)} kHz (log scale, full band of this capture at ${rate / 1000} kHz)`;
  }
  const seconds = () => cols.length * colSeconds;

  function draw() {
    frame = 0;
    const span = +zoom.value;
    const total = seconds();
    if (followBox.checked && !dragging) viewEnd = Math.max(span, total);
    const start = viewEnd - span;
    const g = canvas.getContext("2d");
    const img = g.createImageData(canvas.width, canvas.height);
    for (let x = 0; x < canvas.width; x++) {
      const c = cols[Math.floor((start + (span * x) / canvas.width) / colSeconds)];
      if (!c) continue;
      for (let y = 0; y < canvas.height; y++) {
        const v = c[Math.floor(((canvas.height - 1 - y) * ROWS) / canvas.height)];
        const o = 4 * (y * canvas.width + x);
        img.data[o] = Math.min(255, v * 1.15);
        img.data[o + 1] = Math.min(255, v * 0.86);
        img.data[o + 2] = Math.max(0, v * 0.35 - 20);
        img.data[o + 3] = 255;
      }
    }
    g.putImageData(img, 0, 0);
    const cx = ((cursor - start) / span) * canvas.width;
    g.fillStyle = "#F6DB7A";
    g.fillRect(cx - 1, 0, 2, canvas.height);
    g.font = "14px system-ui";
    g.fillText(clock(Math.max(0, start)), 6, 16);
    g.fillText(clock(viewEnd), canvas.width - 44, 16);
    length.textContent = `${clock(total)} in memory · ${Math.round(((pcm.length * 32000 + cols.length * ROWS) / 1e6) * 10) / 10} MB`;
  }
  const schedule = () => frame || (frame = requestAnimationFrame(draw));
  zoom.oninput = () => {
    zoomOut.textContent = zoom.value + " s";
    schedule();
  };
  const toTime = (e) => {
    const r = canvas.getBoundingClientRect();
    return Math.max(0, viewEnd - +zoom.value + (+zoom.value * (e.clientX - r.left)) / r.width);
  };
  canvas.onpointerdown = (e) => {
    dragging = true;
    followBox.checked = false;
    cursor = toTime(e);
    canvas.setPointerCapture(e.pointerId);
    schedule();
  };
  canvas.onpointermove = (e) => {
    if (!dragging) return;
    cursor = toTime(e);
    schedule();
  };
  canvas.onpointerup = () => (dragging = false);
  canvas.onwheel = (e) => {
    e.preventDefault();
    followBox.checked = false;
    viewEnd = Math.max(+zoom.value, Math.min(seconds(), viewEnd + (e.deltaY / 100) * (+zoom.value / 10)));
    schedule();
  };
  play.onclick = () => replay(cursor);
  stopPlay.onclick = () => source?.stop();

  function replay(from) {
    source?.stop();
    const first = Math.floor(from);
    if (first >= pcm.length) return;
    ctx = ctx || new AudioContext();
    const take = pcm.slice(first);
    const buffer = ctx.createBuffer(1, take.length * 16000, 16000);
    const data = buffer.getChannelData(0);
    take.forEach((s, i) => {
      for (let j = 0; j < 16000; j++) data[i * 16000 + j] = s[j] / 32768;
    });
    source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(ctx.destination);
    source.start(0, from - first);
  }

  function add(type, t, text, detail = "") {
    entries.push({ type, t, text, detail });
    if (TYPES.includes(type)) renderLog(entries.length - 1);
  }
  function row(e) {
    const li = el("li", "log-" + e.type);
    const b = el("button", "stamp", clock(e.t));
    b.type = "button";
    b.onclick = () => {
      cursor = e.t;
      followBox.checked = false;
      viewEnd = Math.min(seconds(), Math.max(+zoom.value, e.t + +zoom.value / 2));
      schedule();
    };
    li.append(b, el("span", "ltype", e.type), el("span", "", e.text + (e.detail ? " · " + e.detail : "")));
    return li;
  }
  function visible(e) {
    const q = query.value.trim().toLowerCase();
    return filters[e.type].checked && (!q || (e.text + " " + e.detail).toLowerCase().includes(q));
  }
  function renderLog(only) {
    if (only !== undefined) {
      if (visible(entries[only])) {
        const atBottom = log.scrollTop + log.clientHeight >= log.scrollHeight - 8;
        log.append(row(entries[only]));
        if (atBottom) log.scrollTop = log.scrollHeight;
      }
      return;
    }
    log.replaceChildren(...entries.filter(visible).map(row));
  }
  function download(name, body, type) {
    const a = el("a");
    a.href = URL.createObjectURL(new Blob([body], { type }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  exJSON.onclick = () => download("goldenear-live-log.json", JSON.stringify({ entries, flight_snapshots: snapshots }, null, 1), "application/json");
  exCSV.onclick = () =>
    download(
      "goldenear-live-log.csv",
      "seconds,type,text,detail\n" + entries.map((e) => [e.t.toFixed(2), e.type, e.text, e.detail].map((v) => `"${String(v).replace(/^(?=\s*[=+@-])/, "'").replace(/"/g, '""')}"`).join(",")).join("\n"),
      "text/csv",
    );

  let lastSounds = "";
  const snapshots = [];
  let lastFlightNote = -99;
  return {
    audio({ native, rate: r, pcm: second }) {
      if (second) {
        pcm.push(second);
        return;
      }
      if (!edges || r !== rate) {
        rate = r;
        colSeconds = N / rate;
        mapRows();
      }
      const p = power(native);
      const col = new Uint8Array(ROWS);
      for (let k = 0; k < ROWS; k++) {
        let m = 0;
        for (let i = edges[k]; i < Math.max(edges[k] + 1, edges[k + 1]); i++) m = Math.max(m, p[i]);
        col[k] = Math.max(0, Math.min(255, 255 + 25 * Math.log10(m / (N * N) + 1e-13)));
      }
      cols.push(col);
      schedule();
    },
    message(data) {
      if (data.type === "tick") {
        delay.textContent = `Delay: sounds ${data.delay.toFixed(2)} s` + (data.backlog ? ` · ${data.backlog} utterance(s) queued` : "");
        if (data.warning) add("warning", data.seconds, data.warning);
        const sounds = data.display.filter(s => s !== "Unknown sound" || document.getElementById("uncertain").checked).join(", ");
        if (AIRCRAFT.test(sounds) && snapshots.length && data.seconds - lastFlightNote > 30) {
          lastFlightNote = data.seconds;
          const snap = snapshots[snapshots.length - 1];
          const a = snap.aircraft[0];
          add("flight", data.seconds, "Aircraft sound while a snapshot shows " + (a ? `${a.flight || a.hex} at ${a.dst?.toFixed(1)} nm, ${alt(a)}` : "no aircraft nearby"), `snapshot ${Math.round(data.seconds - snap.at)} s old · weak context`);
        }
        if (sounds && sounds !== lastSounds) {
          const best = data.events.find((e) => data.display.includes(e.label));
          add("sound", data.seconds - 1, sounds, best ? `${best.tier || ""} confidence` : "");
        }
        lastSounds = sounds;
        return;
      }
      if (data.type === "notice") return add("system", data.start, data.text);
      if (data.type === "voice") {
        for (const w of data.voice) add("voice", w.start, "Synthetic score " + w.p_fake.toFixed(3), "Experimental · " + data.delay.toFixed(1)+" s delay");
        return;
      }
      if (data.type !== "speech" && data.type !== "partial") return;
      delay.textContent = data.type === "partial" ? `Delay: early check ${data.delay.toFixed(1)} s` : `Delay: speech ${data.delay.toFixed(1)} s after the utterance ended`;
      for (const s of data.transcript || []) add("transcript", s.start, s.text);
      for (const a of data.alerts) {
        add("alert", a.start, a.label.toUpperCase(), `“${a.quote}”`);
        alert.hidden = false;
        alert.replaceChildren(el("b", "", "STOP · " + a.label), el("span", "", " " + data.risk.action));
      }
      for (const w of data.voice || []) add("voice", w.start, `p(synthetic) ${w.p_fake.toFixed(2)}`, w.p_fake >= 0.5 ? "scored as synthetic" : "scored as human");
      risk.textContent = "RISK " + data.risk.level;
      risk.className = "tier " + { HIGH: "t-alert", MEDIUM: "t-medium", LOW: "t-low" }[data.risk.level];
    },
    flight(t, snap) {
      snapshots.push({ ...snap, at: t });
      const a = snap.aircraft[0];
      add("flight", t, `${snap.total} aircraft within ${snap.radius_nm} nm` + (a ? ` · nearest ${a.flight || a.hex} ${a.dst?.toFixed(1)} nm, ${alt(a)}` : ""), snap.attribution);
    },
    system(t, text) {
      add("system", t, text);
    },
    entries,
  };
}
