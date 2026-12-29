// The parts editor (AutoCroissant docs/Finished/session-2026-10-26/PARTS_EDITOR.md §3, §5): one text box per PSD layer the parser reads as a
// title or ability, from data/details/<id>.json's VERSION 2 `parts` (build_site details_parts). Edits
// publish per layer to Card Edits.json's `parts` (keyed by layer id, or +ability) with the derived name/ability. A card
// whose record has no parts edits as before. Pure: edit.js draws the boxes.
import { esc } from "./text.js";

export const PART = "part:";                       // an op's unset item and a draft's key: part:<layer id>
export const ADD = "+ability";                     // the key of an ability added to a card that has none
const arr = v => (Array.isArray(v) ? v : []);
/** A box's text as published: no \r, straight apostrophes (owner 10-25), blank ends gone. */
export const tidyText = t => String(t ?? "").replace(/\r/g, "").replace(/[‘’]/g, "'").trim();
/** Straight apostrophes in a text box as typed or pasted (owner 10-25), the caret kept; whether it changed. */
export function straighten(box) {
  if (!box || !/[‘’]/.test(box.value ?? "")) return false;
  const a = box.selectionStart, b = box.selectionEnd;
  box.value = box.value.replace(/[‘’]/g, "'");
  if (a != null) box.setSelectionRange(a, b);
  return true;
}
const sized = new WeakMap();                       // a fitted box -> {text, w, h: as last sized, own: the height dragged to}
let widths = null;                                 // a ResizeObserver, made on first use (node imports these helpers)
/** A text box as tall as its text at its own width, at most `most` px (60% of the window), then it scrolls; never under
 *  its rows or the height its editor dragged it to. Sized again when its width changes. */
export function fitBox(box, most = innerHeight * 0.6) {
  const was = sized.get(box) || { own: 0 }, text = box.value, w = box.offsetWidth;
  if (was.text === undefined && globalThis.ResizeObserver) {
    widths ??= new ResizeObserver(list => requestAnimationFrame(() => {
      for (const { target } of list) if (target.isConnected) fitBox(target); else widths.unobserve(target);
    }));
    widths.observe(box);
  }
  if (!w || (was.text === text && was.w === w)) { sized.set(box, { ...was, text, w }); return; }   // no width: hidden
  const own = was.h && box.style.height !== was.h ? box.offsetHeight : was.own, tops = [];
  for (let p = box; p; p = p.parentElement) if (p.scrollTop) tops.push([p, p.scrollTop]);
  Object.assign(box.style, { height: "auto", overflowY: "hidden" });   // hidden: no scroll bar narrows the lines
  const rows = box.offsetHeight, need = box.scrollHeight + rows - box.clientHeight;
  Object.assign(box.style, { height: `${Math.max(rows, own, Math.min(need, Math.round(most)))}px`, overflowY: "" });
  for (const [p, y] of tops) if (p.scrollTop !== y) p.scrollTop = y;   // the page stays where it was
  sized.set(box, { text, w, h: box.style.height, own });
  if (was.h && was.h !== box.style.height) box.dispatchEvent(new Event("scroll"));   // the token list and the colour chip follow
}

/** The record's parts when it has boxes ({title, ability}), else null (the editor works as before). */
export function partsOf(d) {
  const p = d?.parts;
  if (!p || typeof p !== "object" || Array.isArray(p)) return null;
  const out = { title: arr(p.title), ability: arr(p.ability) };
  return out.title.length || out.ability.length ? out : null;
}
/** The card's name from its title boxes: each line break read as a space (the name stays one line). */
export const joinTitle = texts => texts.map(t => String(t).split("\n").map(s => s.trim()).filter(Boolean).join(" ")).filter(Boolean).join(" ");
/** A one-line name typed over a title box with line breaks: each break stays where the text around it is unchanged. */
export function keepBreaks(was, now) {
  const lines = String(was ?? "").split("\n").map(s => s.trim()).filter(Boolean), old = lines.join(" "), n = String(now ?? "");
  if (lines.length < 2) return n;
  let pre = 0, suf = 0, at = -1;
  while (pre < old.length && pre < n.length && old[pre] === n[pre]) pre++;
  while (suf < Math.min(old.length, n.length) - pre && old[old.length - 1 - suf] === n[n.length - 1 - suf]) suf++;
  const out = [...n];
  for (const l of lines.slice(0, -1)) {
    at += l.length + 1;                            // the space that was a break
    const j = at < pre ? at : at >= old.length - suf ? at + n.length - old.length : -1;
    if (j >= 0 && out[j] === " ") out[j] = "\n";
  }
  return out.join("");
}
/** The ability from its boxes, in reading order (the parser's join, without its type and padding clean-up). */
export const joinAbility = texts => texts.map(t => String(t).trim()).filter(Boolean).join("\n");
const baseName = layer => String(layer || "").split("/").pop().replace(/ #\d{1,2}(,\d{1,2})*$/, "").trim();
/** A box's label: "Title"; "Title 1/2 · Text/Name", "2/2 · Text/Druid  (not named Name)"; "Ability 3/5". */
export function labelOf(kind, i, n, part) {
  if (kind === "ability") return n > 1 ? `Ability ${i + 1}/${n}` : "Ability";
  if (n === 1) return `Title${part.named === false ? `  (not named Name: ${part.layer})` : ""}`;
  return `${i ? "" : "Title "}${i + 1}/${n} · ${part.layer}${part.named === false ? "  (not named Name)" : ""}`;
}
/** The boxes of a dialog: [{key, kind (title | ability), field (name | ability), label, part, start (the box's text when
 *  it opens: a pending edit's, else the PSD's), deleted (a pending delete), state (pending | stale | null), edit (Card
 *  Edits.json's part edit), skipped (_psd.skipped's)}]. */
export function boxes(d) {
  const p = partsOf(d);
  if (!p) return [];
  const st = d.partState || {}, ed = d.partEdits || {}, sk = d.skipped || {}, out = [];
  const add = (kind, list) => list.forEach((part, i) => {
    const key = String(part.id), e = ed[key] || null, state = st[key] || null, pending = state === "pending" && e;
    out.push({ key, kind, field: kind === "title" ? "name" : "ability", label: labelOf(kind, i, list.length, part), part,
      start: pending && !e.delete ? e.text : part.text, deleted: !!(pending && e.delete), state, edit: e, skipped: sk[key] || null });
  });
  add("title", p.title); add("ability", p.ability);
  return out;
}
/** The part edits waiting for a layer that's gone from the PSD (partState gone): [{key, edit}]. */
export const goneEdits = d => Object.entries(d?.partState || {}).filter(([k, s]) => s === "gone" && d.partEdits?.[k]).map(([key]) => ({ key, edit: d.partEdits[key] }));
/** The pending added ability ({text, state}) or null. */
export const addedEdit = d => (d?.partEdits?.[ADD] ? { text: d.partEdits[ADD].text || "", state: d.partState?.[ADD] || null } : null);

/**
 * What the boxes publish, relative to Card Edits.json (the record's partEdits). form: {values: {key: text}, deleted: Set,
 * added: text | null (the + Add an ability box), drops: Set (gone or stale edits to remove)}.
 * -> {set: {key: part edit}, unset: [key], texts: {key: text | null (deleted)}, added, error, notes}. A box back at the
 * PSD's text drops its edit; an emptied ability box deletes its layer (the last one too: the card then has no ability,
 * flagged); a title box can't be emptied.
 */
export function readParts(d, list, { values = {}, deleted = new Set(), added = null, drops = new Set() } = {}) {
  const set = {}, unset = [], texts = {}, notes = [], psd = String(d?.psdBlob || "").slice(0, 8);
  let error = "";
  for (const b of list) {
    let typed = tidyText(b.key in values ? values[b.key] : b.start);
    if (typed === tidyText(b.start)) typed = b.start.trim();                // untouched: as it opened (its curly apostrophes too)
    const empty = typed === "" && b.part.text !== "";                         // an empty layer's box left empty: no edit
    let del = deleted.has(b.key) || (empty && b.kind === "ability");
    if (empty && !del) error = "A title box can't be empty: type the title, or delete the box";
    const now = del ? null : empty ? b.part.text : typed;
    texts[b.key] = now;
    const pub = b.state === "pending" && b.edit ? (b.edit.delete ? null : b.edit.text) : b.part.text;
    if (now === b.part.text) { if (b.edit && (b.state !== "stale" || drops.has(b.key))) unset.push(b.key); continue; }   // the PSD's text: no edit (a stale one stays until dropped: the bake skips it)
    if (now === pub && b.state === "pending" && !drops.has(b.key)) continue;   // as published
    set[b.key] = { field: b.field, ...(now == null ? { delete: true } : { text: now }), was: b.part.text, sha: b.part.sha, psd, layer: b.part.layer };
  }
  for (const k of ["title", "ability"]) {
    const all = list.filter(b => b.kind === k);
    if (all.length && all.every(b => texts[b.key] == null)) {
      if (k === "title") error = "The title can't be deleted: keep one title box";
      else if (!added) notes.push("every Ability layer is deleted: the card will have no ability");
    }
  }
  for (const k of drops) if (!list.some(b => b.key === k)) unset.push(k);     // gone layers' edits
  const was = addedEdit(d), add = added == null ? null : tidyText(added);
  if (add) { if (!(was && was.text === add && was.state === "pending")) set[ADD] = { field: "ability", text: add, was: null, sha: null, psd }; }
  else if (was) unset.push(ADD);
  return { set, unset: [...new Set(unset)], texts, added: add || null, error, notes };
}
/** The derived name and ability of a card from its boxes' texts (null: deleted) and an added ability. */
export function derived(list, texts, added = null) {
  const pick = kind => list.filter(b => b.kind === kind && texts[b.key] != null).map(b => texts[b.key]);
  const titles = pick("title");
  return { name: titles.length ? joinTitle(titles) : null, ability: joinAbility([...pick("ability"), ...(added ? [added] : [])]) || null };
}
/** A sibling picture's texts with the edited layers' texts (by layer id) put in. */
export const viewTexts = (list, texts) => Object.fromEntries(list.map(b => [b.key, b.key in texts ? texts[b.key] : b.deleted ? null : b.start]));

/** The part edits the file now holds that differ from what the editor staged over (base: key -> the entry's part then,
 *  or null): someone else edited those boxes meanwhile. A part gone from the file is none: it is baked. */
export function partConflicts(fileParts, base = {}) {
  return Object.entries(base).filter(([k, v]) => fileParts?.[k] != null && JSON.stringify(fileParts[k]) !== JSON.stringify(v ?? null)).map(([k]) => k);
}
/** Card Edits.json's `parts` with an op's applied: set per layer, unset by key; null when none is left. */
export function mergeParts(cur, set = {}, unset = []) {
  const out = { ...(cur && typeof cur === "object" && !Array.isArray(cur) ? cur : {}) };
  for (const k of unset) delete out[k];
  Object.assign(out, set);
  return Object.keys(out).length ? out : null;
}

// ---- notes
const STAR_FOLDER = /^((?:[^/]+\/)*)(\d+) Stars\/[^/]+$/i;      // a card in an "N Stars" folder (debuffs too)
const STARS_FROM_PSD = ["Auxiliary/Items", "Auxiliary/Minions", "Auxiliary/Creatures", "N.M.E"];   // AutoCroissant psd_parser
/** A stars edit on a card whose stars come from its folder moves it (owner 10-25): {to (the folder), created} or null
 *  (under 1: the bake refuses it; under: a count under 1 too, the website-only note's). */
export function starMove(path, stars, paths = [], under = false) {
  const p = String(path || ""), m = STARS_FROM_PSD.some(f => p.includes(f)) ? null : STAR_FOLDER.exec(p);
  if (!m || stars == null || (+stars < 1 && !under) || +m[2] === +stars) return null;
  const to = `${m[1]}${stars} Stars/`, low = to.toLowerCase();
  return { to, created: !paths.some(p => String(p || "").toLowerCase().startsWith(low)) };
}
/** Why a bake keeps the printed stars at n (header.stars' refusal, "*" every count; psd_details._star_header; under 1
 *  psd_edit's own, after a card with no stars' as _plan_stars), or null: it redraws them, or the record can't tell. */
export function starsKept(stars, n) {
  const r = stars && typeof stars === "object" && stars.refused && typeof stars.refused === "object" ? stars.refused[n] ?? stars.refused["*"] : null;
  if (n != null && +n < 1) return r && /parser reads no stars/.test(r) ? String(r) : "a card shows at least one";
  return r ? String(r) : null;
}
// the title drawn into the picture: no title layer, no text in the title region (of the Text group): a new title is
// website only (the bot's psd_edit.title_in_picture; TITLE_REGION is psd_parser.TITLE_REGION_RATIO); a Text/Name smart
// object's title bakes (psd_edit.placed_title: Gust of Wind's, under its Motion Blur)
const TITLE_REGION = 0.12;
/** Whether a details record's title is part of the picture (records with parts only). */
export function titleInPicture(rec) {
  const p = partsOf(rec), h = rec?.canvas?.h;
  if (!p || p.title.length || !h || arr(rec.smart_objects).some(s => /^Text\/Name(\s*#[\d,\s]+)?$/.test(s))) return false;
  const texts = arr(rec.text).filter(t => t && typeof t.layer === "string"), grouped = texts.some(t => t.layer.startsWith("Text/"));
  return !texts.some(t => t.visible && (t.text || "").trim() && Array.isArray(t.box) && t.box[1] < h * TITLE_REGION
    && (!grouped || t.layer.startsWith("Text/")) && !t.layer.includes(" FX: ") && t.layer.split("/").pop().trim().toLowerCase() !== "ability");
}
/** "Also printed by Text/Name copy (they follow)." and "The watermark images/Name follows the title." for a box's part. */
export function followHtml(part) {
  const f = arr(part.follow), copies = f.filter(x => x.how === "copy").map(x => x.layer), marks = f.filter(x => x.how === "watermark").map(x => x.layer);
  return [copies.length ? `Also printed by ${esc(copies.join(", "))} (${copies.length > 1 ? "they follow" : "it follows"}).` : "",
    marks.length ? `The watermark ${esc(marks.join(", "))} follows the title.` : ""].filter(Boolean).join(" ");
}
/** A box's variant line: "only in this picture" or "⚠ shared: changes every variant (A snack, Breakfast, Supper)". */
export function sharedHtml(part, picture) {
  if (!picture) return "";
  const shared = arr(part.shared);
  if (!shared.length) return `<span class="muted">only in this picture</span>`;
  const names = arr(picture.cards).filter(c => c.n === picture.n || shared.includes(c.name)).map(c => c.name);   // in picture order
  return `<span class="part-shared">⚠ shared: changes ${names.length === arr(picture.cards).length ? "every variant" : "these pictures"} (${esc(names.join(", "))})</span>`;
}
/** The FX layers that go with a deleted box's layer (the record's fx list: "Ability FX: Blazing"). */
export const fxOf = (rec, part) => arr(rec?.fx).filter(x => typeof x === "string" && x.split(" FX: ")[0].split("/").pop() === baseName(part.layer) && x.includes(" FX: "));
/** When, for a skipped edit's note, Pacific time like the rest of the site: "10-25 14:30". */
export const when = at => { const d = new Date(at); if (Number.isNaN(+d)) return "";
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).formatToParts(d).map(x => [x.type, x.value]));
  return `${p.month}-${p.day} ${p.hour}:${p.minute}`; };
/** The per-layer outcomes of a preview's result.json v2 ({key: baked | redundant | skipped | deleted | added}) in words. */
export function partsLine(parts) {
  const n = {};
  for (const how of Object.values(parts || {})) if (typeof how === "string") n[how] = (n[how] || 0) + 1;
  const words = { baked: "baked", redundant: "already so", deleted: "deleted", added: "added", skipped: "skipped (changed in Photoshop)" };
  return Object.entries(n).map(([how, k]) => `${k} box${k > 1 ? "es" : ""} ${words[how] || how}`).join(" · ");
}
