// Landing result: scam risk, what to do now, false claims, voice, then place and time.
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};
export const clock = (t) =>
  Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
const ORDER = { FALSE: 0, MISLEADING: 1, UNVERIFIED: 2, CONSISTENT: 3 };

function link(sources, key) {
  const s = sources[key];
  if (!s) return el("span", "", key);
  const a = el("a", "", s.publisher.split(" (")[0]);
  a.href = s.url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  a.title = `${s.title} · checked ${s.checked}` + (s.quotes?.[0] ? ` · “${s.quotes[0]}”` : "");
  return a;
}

export function verdict(root, data, seek) {
  root.replaceChildren();
  const scam = data.scam;
  if (!scam) return;
  const sources = scam.sources || {};

  const risk = el("section", `risk risk-${scam.level.toLowerCase()}`);
  risk.setAttribute("aria-label", "Scam risk");
  risk.append(el("p", "kicker", "Scam risk"), el("h2", "level", scam.level), el("p", "action", scam.action));
  if (scam.signals.length) risk.append(el("p", "signals", scam.signals.join(" · ")));
  if (scam.summary) risk.append(el("p", "summary", (scam.summary.startsWith("Re-checked") ? "" : "Local AI: ") + scam.summary));
  root.append(risk);

  const todo = el("section", "panel todo");
  todo.append(el("h3", "", "What to do now"));
  const ol = el("ol");
  for (const d of scam.directives) {
    const li = el("li", "", d.text + " ");
    const cite = el("small", "cite");
    d.sources.forEach((k, i) => {
      if (i) cite.append(" · ");
      cite.append(link(sources, k));
    });
    li.append(cite);
    ol.append(li);
  }
  todo.append(ol);
  root.append(todo);

  const claims = el("section", "panel claimTable");
  claims.append(el("h3", "", "What the caller said, checked"));
  const rows = [...scam.claims].sort((a, b) => ORDER[a.finding] - ORDER[b.finding] || a.start - b.start);
  if (!rows.length) claims.append(el("p", "", "No checkable claims or pressure phrases were found in the transcript."));
  else {
    const wrap = el("div", "matrixWrap");
    const table = el("table");
    const head = el("tr");
    for (const h of ["Time", "Speaker", "Quote", "Finding", "Why", "Source"]) head.append(el("th", "", h));
    table.append(el("thead"));
    table.tHead.append(head);
    const body = el("tbody");
    for (const c of rows) {
      const tr = el("tr", "f-" + c.finding.toLowerCase());
      const t = el("td");
      const b = el("button", "stamp", clock(c.start));
      b.type = "button";
      b.title = "Play from here";
      b.onclick = () => seek(c.start);
      t.append(b);
      tr.append(t, el("td", "", c.speaker || "—"), el("td", "quote", "“" + c.quote.replace(/^“|”$/g, "") + "”"));
      const f = el("td");
      f.append(el("span", "badge b-" + c.finding.toLowerCase(), c.finding), el("small", "", " " + c.label));
      tr.append(f, el("td", "", c.reason + (c.origin === "model" ? " (suggested by local AI, checked by rules)" : "")));
      const s = el("td");
      if (!c.sources.length) s.append("Transcript");
      c.sources.forEach((k, i) => {
        if (i) s.append(" · ");
        s.append(link(sources, k));
      });
      tr.append(s);
      body.append(tr);
    }
    table.append(body);
    wrap.append(table);
    claims.append(wrap);
  }
  root.append(claims);

  const side = el("div", "columns verdictSide");
  const voice = data.voice || {};
  const v = el("section", "panel voiceCard");
  v.append(el("h3", "", "Voice"), el("p", "level small", (voice.overall || "uncertain").toUpperCase()));
  v.append(el("p", "", voice.reason || ""));
  const span = Math.max(1, data.meta?.seconds || 1, ...(voice.timeline || []).map((w) => w.end));
  for (const s of voice.speakers || []) {
    v.append(el("p", "spk", `${s.speaker}: ${s.label.toUpperCase()} · ${s.reason} · ${s.windows} windows, median p(synthetic) ${s.median}`));
    if (!s.windows) { v.lastChild.textContent = s.speaker + " · UNCERTAIN · No clear single-speaker windows"; continue; }
    const strip = el("div", "vstrip");
    strip.setAttribute("role", "group");
    strip.setAttribute("aria-label", `${s.speaker} synthetic-voice score over time`);
    for (const w of voice.timeline.filter((w) => w.speaker === s.speaker)) {
      const cell = el("button", "vcell");
      cell.type = "button";
      cell.style.left = (100 * w.start) / span + "%";
      cell.style.width = Math.max(0.6, (100 * (w.end - w.start)) / span / 2) + "%";
      cell.style.height = 12 + 26 * w.p_fake + "px";
      cell.classList.add(w.p_fake >= 0.5 ? "vfake" : "vreal");
      cell.title = `${clock(w.start)}–${clock(w.end)} · p(synthetic) ${w.p_fake}`;
      cell.setAttribute("aria-label", cell.title);
      cell.onclick = () => seek(w.start);
      strip.append(cell);
    }
    v.append(strip);
  }
  v.append(el("small", "", "A detector score is evidence, not proof. Real voices can score as synthetic and the reverse."));
  const pt = data.place_time || { status: "Not determined", candidates: [], notes: [] };
  const w = el("section", "panel whereCard");
  w.append(el("h3", "", "Where and when"), el("p", "level small", pt.status.toUpperCase()));
  for (const c of pt.candidates) w.append(el("p", "", `${c.kind}: ${c.value} · ${c.basis}`));
  for (const n of pt.notes) w.append(el("p", "", n));
  if (!pt.candidates.length && !pt.notes.length) w.append(el("p", "", "No converging place or time clues."));
  side.append(v, w);
  root.append(side);
}
