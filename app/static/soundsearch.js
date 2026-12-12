// Browse every detected sound label and search the audio for a typed sound (CLAP).
import { clock } from "./verdict.js";

const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};
let classList;

export function soundSearch(root, data, seek) {
  root.replaceChildren();
  root.append(el("h3", "", "Sounds"));
  root.append(
    el("p", "muted", "Most likely label for each moment, from two AudioSet models with a confidence tier. Background estimates suppress speech using a spectral mask on longer files and exclude voice labels. Voices and other sounds may bleed through. Sound labels never change the scam result."),
  );
  const labels = data.sound_labels || [];
  const list = el("div", "labelList");
  if (!labels.length) list.append(el("p", "", "No sound labels above the weakest tier."));
  for (const l of labels) {
    const row = el("details", "labelRow");
    const sum = el("summary");
    sum.append(el("span", "tier t-" + l.tier, l.tier), " ", el("b", "", l.label), el("span", "muted", ` · best ${l.best.toFixed(2)} · ${l.seconds.toFixed(0)} s`));
    row.append(sum);
    const times = el("div", "times");
    if (l.alternatives?.length) row.append(el("p","muted","Alternatives · "+l.alternatives.map(a=>a.label+" "+a.score.toFixed(2)).join(" / ")));
    for (const t of l.times) {
      const b = el("button", "stamp", clock(t.start) + (t.role === "background" ? " bg" : ""));
      b.type = "button";
      b.title = `score ${t.score} · ${t.role}`;
      b.onclick = () => seek(t.start);
      times.append(b);
    }
    row.append(times);
    list.append(row);
  }
  root.append(list);

  const form = el("form", "soundForm");
  const input = el("input");
  input.type = "search";
  input.placeholder = "Search the audio for a sound, e.g. keyboard typing, siren, dog";
  input.setAttribute("aria-label", "Describe a sound to search for");
  input.setAttribute("list", "audiosetClasses");
  input.maxLength = 120;
  const go = el("button", "primary", "Search audio");
  const out = el("div", "searchOut");
  const dl = el("datalist");
  dl.id = "audiosetClasses";
  form.append(input, go, dl);
  root.append(el("h4", "", "Search the audio (CLAP, on this computer)"), form, out);
  if (!data.sound_search) {
    input.disabled = go.disabled = true;
    out.textContent = "Search is unavailable for this file (CLAP not installed).";
  }
  const fill = (rows) => {
    for (const c of rows) dl.append(Object.assign(document.createElement("option"), { value: c.name }));
  };
  if (classList) fill(classList);
  else
    fetch("/sounds/classes")
      .then((r) => r.json())
      .then((rows) => {
        classList = rows;
        fill(rows);
        root.querySelector(".classCount").textContent = `${rows.length} AudioSet classes available as suggestions.`;
      })
      .catch(() => {});
  root.append(el("small", "classCount muted", classList ? classList.length+" AudioSet classes available as suggestions." : ""));
  form.onsubmit = async (e) => {
    e.preventDefault();
    const query = input.value.trim();
    if (!query) return;
    go.disabled = true;
    out.textContent = "Searching…";
    try {
      const r = await fetch("/sounds/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sha256: data.meta.sha256, query }),
      });
      const body = await r.json();
      if (!r.ok) throw Error(body.detail || "Search failed");
      out.replaceChildren();
      const best = body.hits[0];
      out.append(
        el(
          "p",
          "",
          !best || best.match === "none"
            ? `No convincing match for “${query}”. Best similarity ${best ? best.similarity.toFixed(2) : "n/a"}.`
            : `Best matches for “${query}”. Similarity ranks moments; it is not a detection.`,
        ),
      );
      const ol = el("ol", "hits");
      for (const h of body.hits.filter((h) => h.match !== "none")) {
        const li = el("li");
        const b = el("button", "stamp", clock(h.start) + "–" + clock(h.end));
        b.type = "button";
        b.onclick = () => seek(h.start);
        li.append(b, el("span", "tier t-" + (h.match === "strong" ? "high" : "medium"), h.match), ` similarity ${h.similarity.toFixed(2)}`);
        ol.append(li);
      }
      out.append(ol);
    } catch (err) {
      out.textContent = err.message;
    } finally {
      go.disabled = !data.sound_search;
    }
  };
}
