const $ = (id) => document.getElementById(id);
const stamp = (t) =>
  Math.floor(t / 60) + ":" + (t % 60).toFixed(2).padStart(5, "0");
import {mel,hz,spectrum} from "./spectrum.js";
const colours = ["#2563c8","#b86108","#8a41b8","#ca3858","#007f7b","#8591a4","#3c7933"];
const lanes = [
  "Speech",
  "Traffic",
  "Aircraft",
  "Alarms",
  "Hum",
  "Unknown",
  "Other",
];
const laneFor = (e) =>
  e.lane ??
  (/speech|conversation|voice/i.test(e.label)
    ? 0
    : /car|vehicle|bus|train|traffic/i.test(e.label)
      ? 1
      : /aircraft|helicopter|airplane|jet engine/i.test(e.label)
        ? 2
        : /bell|siren|alarm/i.test(e.label)
          ? 3
          : /unknown/i.test(e.label)
            ? 5
            : 6);
export function decode(value) {
  if (value instanceof Uint8Array) return value;
  const raw = atob(value),
    bytes = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
  return bytes;
}
function source(player, blob) {
  player.pause();
  if (player.src) URL.revokeObjectURL(player.src);
  player.src = URL.createObjectURL(blob);
}
const limit = (n, min, max) => Math.max(min, Math.min(max, n));
function segmentWav(wav, from, to) {
  const bytes = wav.slice(
    44 + Math.floor(from * 16000) * 2,
    44 + Math.floor(to * 16000) * 2,
  );
  const header = wav.slice(0, 44),
    view = new DataView(header.buffer);
  view.setUint32(4, 36 + bytes.length, true);
  view.setUint32(40, bytes.length, true);
  return new Blob([header, bytes], { type: "audio/wav" });
}
function segments(data) {
  const events = [...data.events];
  for (const s of data.transcript)
    events.push({ ...s, label: "Transcript", lane: 0 });
  let hum;
  data.enf.trace.forEach((v, i) => {
    if (v == null) {
      hum = null;
      return;
    }
    if (!hum) {
      hum = { start: i, end: i + 4, label: "Hum", lane: 4 };
      events.push(hum);
    }
    hum.end = i + 4;
  });
  return events;
}
export function viewer(data, redraw) {
  const player = $("player"),
    preview = $("preview");
  const wav = decode(data.viewer.audio),
    pcm = new Int16Array(wav.buffer, 44);
  const bins = decode(data.viewer.bins),
    duration = pcm.length / 16000;
  delete data.viewer;
  source(player, new Blob([wav], { type: "audio/wav" }));
  preview.pause();
  if (preview.src) URL.revokeObjectURL(preview.src);
  preview.removeAttribute("src");
  preview.hidden = true;
  $("detail").hidden = true;
  $("zoom").value = 0;
  $("zoom").max = Math.max(0, Math.ceil(Math.log2(duration)));
  const events = segments(data);
  let left = 0,
    span = duration,
    selected = null,
    until = null,
    animation;
  const pos = (t) => (100 * (t - left)) / span;
  const canvas = $("spectrum"),
    width = canvas.width;
  const graphics = canvas.getContext("2d");
  const wave = $("wave").getContext("2d");
  const palette = Array.from({ length: 256 }, (_, i) => [
    Math.min(255, 14 + (i * i) / 230),
    Math.min(255, 25 + i * 0.98),
    Math.min(255, 56 + 1.4 * i - (i * i) / 250),
    255,
  ]);
  const levels=new Uint8Array(width*256);
  $("db").oninput=draw;
  function draw() {
    left = limit(left, 0, duration - span);
    $("pan").max = duration - span;
    $("pan").value = left;
    $("pan").disabled = span === duration;
    $("range").textContent = stamp(left) + " – " + stamp(left + span);
    $("zoomValue").textContent = (duration / span).toFixed(1) + "×";
    const pixels = graphics.createImageData(width, 256);
    wave.clearRect(0, 0, width, 100);
    const range = Number($("db").value);
    $("dbValue").value = range+" dB";
    const column = spectrum(pcm,bins,span);
    const paint = new Uint8Array(width).fill(5);
    for(const e of events) {
      if(e.label === "Silence" || laneFor(e)===5 || e.lane===4) continue;
      paint.fill(laneFor(e), Math.max(0,Math.floor(pos(e.start)*width/100)), Math.max(0,Math.ceil(pos(e.end)*width/100)));
    }
    for (let x = 0; x < width; x++) {
      const a = Math.floor((left + (span * x) / width) * 16000),
        b = Math.min(
          pcm.length,
          Math.ceil((left + (span * (x + 1)) / width) * 16000),
        );
      let min = 0,
        max = 0;
      for (let j = a; j < b; j++) {
        min = Math.min(min, pcm[j]);
        max = Math.max(max, pcm[j]);
      }
      wave.fillStyle=colours[paint[x]];
      wave.fillRect(
        x,
        50 - (49 * max) / 32768,
        1,
        Math.max(1, ((max - min) * 49) / 32768),
      );
      column(a,b,(f,v)=>{
        levels[f*width+x]=v;
        const intensity=Math.max(0,Math.round(255+255*(v-255)*20/(55*range)));
        pixels.data.set(palette[intensity],4*((255-f)*width+x));
      });
    }
    graphics.putImageData(pixels, 0, 0);
    const tracks = $("tracks");
    tracks.replaceChildren();
    lanes.forEach((name, i) => {
      const row = document.createElement("div");
      row.className = "lane";
      const title = document.createElement("b");
      title.textContent = name;
      title.style.color=colours[i];
      const strip = document.createElement("div");
      row.append(title, strip);
      tracks.append(row);
      for (const e of events) {
        if (laneFor(e) !== i || e.start >= left + span || e.end <= left)
          continue;
        const b = document.createElement("button");
        const name = e.correction || e.label;
        b.textContent = (e.end - e.start) / span > 0.12 ? name : "";
        b.title = name + " · " + stamp(e.start) + " – " + stamp(e.end);
        b.setAttribute("aria-label", b.title);
        b.style.left = Math.max(0, pos(e.start)) + "%";
        b.style.width =
          Math.min(100, pos(e.end)) - Math.max(0, pos(e.start)) + "%";
        b.style.backgroundColor=colours[i];
        b.onclick = () => play(e);
        if (e === selected) b.className = "chosen";
        strip.append(b);
      }
    });
    highlight();
    cursor();
  }
  function highlight() {
    const box = $("highlight");
    box.hidden =
      !selected || selected.end <= left || selected.start >= left + span;
    if (box.hidden) return;
    const a = Math.max(0, pos(selected.start)),
      b = Math.min(100, pos(selected.end));
    const [low, high] = selected.band;
    Object.assign(box.style, {
      left: a + "%",
      width: b - a + "%",
      top: 100 * (1 - mel(high)) + "%",
      height: Math.max(2, 100*(mel(high)-mel(low))) + "%",
    });
  }
  function band(e) {
    if (e.lane === 4)
      return [50 * data.enf.harmonic - 2, 50 * data.enf.harmonic + 2];
    const energy = new Float64Array(256);
    let sum = 0;
    for (
      let i = Math.floor(e.start / 0.016) * 256;
      i < Math.min(bins.length, Math.ceil(e.end / 0.016) * 256);
      i++
    ) {
      const v = bins[i] ? 10 ** ((bins[i] - 255) / 27.5) : 0;
      energy[i % 256] += v;
      sum += v;
    }
    function quantile(q) {
      let total = 0;
      for (let k = 0; k < 256; k++) {
        total += energy[k];
        if (total >= q * sum) return k;
      }
      return 255;
    }
    return sum
      ? [
          Math.floor(quantile(0.05) * 31.25),
          Math.ceil((quantile(0.95) + 1) * 31.25),
        ]
      : [0, 8000];
  }
  function cursor() {
    const percent = pos(player.currentTime);
    $("cursor").hidden = percent < 0 || percent > 100;
    $("cursor").style.left = percent + "%";
    if (until !== null && player.currentTime >= until) {
      player.pause();
      until = null;
    }
  }
  function tick() {
    cursor();
    if (!player.paused) animation = requestAnimationFrame(tick);
  }
  player.onplay = () => {
    preview.pause();
    cancelAnimationFrame(animation);
    tick();
  };
  player.ontimeupdate = cursor;
  preview.onplay = () => player.pause();
  async function play(e) {
    selected = e;
    e.band = band(e);
    if (e.start < left || e.start > left + span) left = e.start;
    $("detail").hidden = false;
    $("chosen").textContent =
      (e.correction || e.label) +
      (e.tier && !e.correction ? " · " + e.tier + " confidence" + (e.eligible ? " · both models agree" : "") : "") +
      " · " +
      stamp(e.start) +
      " – " +
      stamp(e.end) +
      " · " +
      e.band.join("–") +
      " Hz";
    $("alternatives").textContent = e.yamnet
      ? [
          e.label === "Unknown sound" && e.guess ? "Weak best guess · " + e.guess : e.state,
          e.alternatives?.length ? "Alternatives · " + e.alternatives.map((a) => a.label + " " + a.score.toFixed(2)).join(", ") : "",
          e.background ? "Background · " + e.background.label + " (" + e.background.tier + ")" : "",
          ...["yamnet", "panns"].map(
            (k) =>
              k.toUpperCase() +
              " · " +
              e[k].map((v) => v.label + " " + v.score.toFixed(2)).join(", "),
          ),
        ].filter(Boolean).join(" / ")
      : e.text || "Mains frequency band";
    $("correction").value = e.correction || "";
    $("correctForm").hidden = !e.yamnet;
    player.currentTime = e.start;
    until = e.end;
    draw();
    try {
      await player.play();
    } catch {
      $("chosen").textContent += " · Playback unavailable";
    }
  }
  $("correctForm").onsubmit = (ev) => {
    ev.preventDefault();
    const label = $("correction").value.trim();
    if (!selected || !label) return;
    selected.correction = label;
    const idx = data.events.indexOf(selected);
    if (idx >= 0)
      $("events").children[idx].textContent =
        stamp(selected.start) + " · " + label + " · Reviewer note";
    if (selected.id) {
      for (const row of data.verdicts) {
        if (row.supporting.includes(selected.id)) {
          row.supporting = [];
          row.status = "CAN'T TELL";
          row.confidence = "Insufficient";
          row.reason =
            "The tag was disputed during review. The correction is a note only.";
          row.model_reviewed = false;
        }
      }
      data.evidence[selected.id] += " Disputed by reviewer.";
    }
    $("chosen").textContent = "Listening note saved · " + label;
    redraw();
    draw();
  };
  $("zoom").oninput = () => {
    const anchor =
      player.currentTime >= left && player.currentTime <= left + span
        ? player.currentTime
        : left + span / 2;
    span = Math.min(
      duration,
      Math.max(1, duration / 2 ** Number($("zoom").value)),
    );
    left = anchor - span / 2;
    draw();
  };
  $("pan").oninput = () => {
    left = Number($("pan").value);
    draw();
  };
  for (const el of [$("wave"), canvas]) {
    el.onpointerdown = (ev) => {
      el.setPointerCapture(ev.pointerId);
      seek(ev);
    };
    el.onpointermove = (ev) => {
      if(el===canvas) {
        const rect=canvas.getBoundingClientRect();
        const x=limit((ev.clientX-rect.left)/rect.width,0,0.99999), y=limit(1-(ev.clientY-rect.top)/rect.height,0,0.99999);
        const v=levels[Math.floor(y*256)*width+Math.floor(x*width)];
        $("probe").value=stamp(left+x*span)+" · "+Math.round(hz(y))+" Hz · "+(v ? Math.round((v-255)*20/55) : "≤ −92")+" dBFS peak";
      }
      if (el.hasPointerCapture(ev.pointerId)) seek(ev);
    };
    function seek(ev) {
      const r = el.getBoundingClientRect();
      until = null;
      selected = null;
      $("detail").hidden = true;
      highlight();
      player.currentTime =
        left + span * limit((ev.clientX - r.left) / r.width, 0, 1);
      cursor();
    }
  }
  $("events").replaceChildren();
  for (const e of data.events) {
    const btn = document.createElement("button");
    btn.textContent = stamp(e.start) + " · " + e.label + " · " + e.state + (e.label==="Unknown sound" ? " · suggestions: "+[...new Set([e.yamnet[0].label,e.panns[0].label])].join(" / ") : "");
    btn.onclick = () => play(e);
    $("events").append(btn);
  }
  $("separate").onclick = async () => {
    player.pause();
    const start = selected?.start ?? player.currentTime,
      end = Math.min(start + 30, selected?.end ?? duration);
    $("separate").disabled = true;
    try {
      const mode = $("mode").value;
      const reply = await fetch("/listen/" + mode, {
        method: "POST",
        body: segmentWav(wav, start, end),
      });
      if (!reply.ok) throw Error();
      const blob = await reply.blob();
      if (player.src !== original) return;
      source(preview, blob);
      preview.hidden = false;
      $("listening").textContent =
        "Preview · " + mode + " · " + stamp(start) + " – " + stamp(end);
      await preview.play();
    } catch {
      $("listening").textContent = "Choose a longer section and retry.";
    } finally {
      $("separate").disabled = false;
    }
  };
  const original = player.src;
  $("listening").textContent = "";
  draw();
}
