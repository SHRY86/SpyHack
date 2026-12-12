// Full transcript: timestamps, speakers, click-to-play, search, risk highlights,
// corrections (re-checked by the local rules) and TXT/SRT export.
import { clock } from "./verdict.js";

const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};
const RANK = { FALSE: 0, MISLEADING: 1, UNVERIFIED: 2, CONSISTENT: 3 };
const srtTime = (t) => {
  const ms = Math.round(t * 1000);
  const p = (n, w = 2) => String(n).padStart(w, "0");
  return `${p(Math.floor(ms / 3600000))}:${p(Math.floor(ms / 60000) % 60)}:${p(Math.floor(ms / 1000) % 60)},${p(ms % 1000, 3)}`;
};
const text = (s) => s.corrected ?? s.text;

export function toTXT(rows) {
  return rows.map((s) => `[${clock(s.start)}] ${s.speaker || "Speaker"}: ${text(s)}`).join("\n") + "\n";
}
export function toSRT(rows) {
  return rows
    .map((s, i) => `${i + 1}\n${srtTime(s.start)} --> ${srtTime(Math.max(s.end, s.start + 0.5))}\n${s.speaker ? s.speaker + ": " : ""}${text(s)}\n`)
    .join("\n");
}
function download(name, body, type) {
  const a = el("a");
  a.href = URL.createObjectURL(new Blob([body], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

export function transcript(root, data, seek, player, onRescore) {
  root.playback?.abort();
  root.playback = new AbortController();
  root.replaceChildren();
  const rows = data.transcript || [];
  const head = el("div", "transcriptHead");
  head.append(el("h3", "", "Transcript"));
  const search = el("input");
  search.type = "search";
  search.placeholder = "Search the transcript";
  search.setAttribute("aria-label", "Search the transcript");
  const count = el("output", "muted");
  const txt = el("button", "", "Export TXT");
  const srt = el("button", "", "Export SRT");
  const recheck = el("button", "", "Re-check corrections");
  recheck.hidden = true;
  for (const b of [txt, srt, recheck]) b.type = "button";
  head.append(search, count, txt, srt, recheck);
  root.append(head, el("p", "muted", "Local Whisper transcript. Speaker labels are estimates. Select a time to play or edit a line and re-check the scam findings. Other measurements stay unchanged."));
  if (!rows.length) {
    root.append(el("p", "", "No clear speech was recovered."));
    return;
  }
  const list = el("ol", "transcript");
  const items = [];
  const findings = (s) =>
    (data.scam?.claims || [])
      .filter((c) => c.start >= s.start - 0.05 && c.start <= s.end + 0.05)
      .sort((a, b) => RANK[a.finding] - RANK[b.finding]);
  rows.forEach((s, i) => {
    const li = el("li", "line");
    const top = findings(s)[0];
    if (top) li.classList.add("hl-" + top.finding.toLowerCase());
    const t = el("button", "stamp", clock(s.start));
    t.type = "button";
    t.title = "Play from " + clock(s.start);
    t.onclick = () => seek(s.start);
    const who = el("span", "speaker sp" + ((parseInt((s.speaker || "").replace(/\D/g, "")) || 0) % 4), s.speaker || "Speaker");
    const body = el("span", "words", text(s));
    const edit = el("button", "ghost", "Edit");
    edit.type = "button";
    edit.setAttribute("aria-label", "Correct line at " + clock(s.start));
    edit.onclick = () => {
      if (body.isContentEditable) {
        body.contentEditable = "false";
        edit.textContent = "Edit";
        const value = body.textContent.trim();
        if (value !== text(s)) {
          s.corrected = value;
          li.classList.add("edited");
          recheck.hidden = false;
        }
      } else {
        body.contentEditable = "plaintext-only";
        body.focus();
        edit.textContent = "Save";
      }
    };
    body.onkeydown = (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        edit.click();
      }
    };
    const tags = el("span", "tags");
    for (const f of [...new Set(findings(s).map((f) => f.finding))].slice(0, 2)) tags.append(el("span", "badge b-" + f.toLowerCase(), f));
    li.append(t, who, body, edit, tags);
    list.append(li);
    items.push({ li, s, i });
  });
  root.append(list);
  search.oninput = () => {
    const q = search.value.trim().toLowerCase();
    let n = 0;
    for (const { li, s } of items) {
      const hit = !q || text(s).toLowerCase().includes(q) || (s.speaker || "").toLowerCase().includes(q);
      li.hidden = !hit;
      n += hit && q ? 1 : 0;
    }
    count.textContent = q ? `${n} match${n === 1 ? "" : "es"}` : "";
  };
  txt.onclick = () => download("transcript.txt", toTXT(rows), "text/plain");
  srt.onclick = () => download("transcript.srt", toSRT(rows), "application/x-subrip");
  recheck.onclick = async () => {
    recheck.disabled = true;
    try {
      const r = await fetch("/rescore", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ transcript: rows.map((s) => ({ ...s, text: text(s) })) }),
      });
      if (!r.ok) throw Error("Re-check failed");
      const scam = await r.json();
      scam.summary = "Re-checked by the local rules after your corrections.";
      onRescore(scam);
    } catch {
      count.textContent = "Re-check failed. Your edits are still available to export.";
    } finally {
      recheck.disabled = false;
    }
  };
  if (player)
    player.addEventListener("timeupdate", () => {
      const now = player.currentTime;
      for (const { li, s } of items) li.classList.toggle("playing", now >= s.start && now < s.end + 0.3);
    }, {signal: root.playback.signal});
}
