// Drafts: what the editors hold before it goes into the batch, kept per card id and field in localStorage, offered
// back when the card opens again. NOTES.md §21.
import { esc } from "./text.js";
import { artList, artLabel } from "./art.js";
import { CARD_FLAGS, namesOk, ownFlag } from "./flags.js";
import { readToggles, setToggles } from "./palette.js";

export const DRAFT_KEY = "edit-drafts";
export const DELAY = 400;                          // ms after the last key
const STATS = ["hp", "def", "atk", "spd"];
const CHECKS = new Set(["hidden", "allow_high_stats", "problems_ok"]);
// the offer's words for the form's keys (edit.js LABEL, plus the ban row's three inputs)
const NAMES = { name: "Name", type: "Kind", subtype: "Item type", series: "Series", subseries: "Subseries", stars: "Stars", types: "Types", hp: "HP",
  def: "DEF", atk: "ATK", spd: "SPD", ability: "Ability", note: "Note", art: "Artwork sources", aliases: "Aliases", dup_of: "Duplicate of", hidden: "Hidden",
  problems_ok: "Parser notes checked", allow_high_stats: "Stats over 20 OK", names_ok: "Names differ on purpose", author: "Author", banned: "Ban", "ban-group": "Ban", "ban-reason": "Ban",
  creatures: "Creatures", colors: "Text colours", rename: "Rename files",
  ...Object.fromEntries(CARD_FLAGS.flatMap(([k, l]) => [[`flag-${k}`, l], [`flag:${k}`, l]])) };   // its tick, its reason

const text = v => String(v ?? "").replace(/\r/g, "");
/** A field's value as the Edit dialog's input shows it for card c (edit.js formHtml): text for inputs, a boolean for a
 *  checkbox, the sorted type names, creature rows of text or null. dupKey: the original's key of a duplicate. */
export function rawOf(c, f, dupKey = "") {
  if (f === "types") return [...(c.types || [])].sort();
  if (f === "creatures") return c.creatures?.length > 1 ? c.creatures.map(x => STATS.map(k => text(x[k]))) : null;
  if (f === "aliases") return (c.webAliases || []).join(", ");
  if (f === "dup_of") return dupKey;
  if (f === "type") return text(c.type);
  if (CHECKS.has(f)) return !!c[f];
  if (f === "names_ok") return namesOk(c);             // edit.js's tick: the names as marked
  if (f === "rename") return !!c.renameFiles;           // edit.js renameRow
  if (f === "colors") return c.colors?.length ? JSON.stringify(c.colors) : "";   // the form's hidden #ef-colors (textcolor.js)
  if (f === "art") return artList(c);                   // the form's list
  if (/^art:\d+$/.test(f)) return text(artList(c)[+f.slice(4) - 1] ?? "");   // one line, inline (inline.js isArt)
  if (f.startsWith("flag-")) return ownFlag(c, f.slice(5));                  // the Edit dialog's tick
  if (f.startsWith("flag:")) return text(c.flags?.[f.slice(5)]);             // its reason (the Edit dialog's #ef-flag:<k>)
  return text(c[f]);
}
/** Two raw values alike: text compared trimmed and without \r (what the form and the inline editors save). */
export function sameRaw(a, b) {
  if (typeof a === "string" && typeof b === "string") return text(a).trim() === text(b).trim();
  return JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
}
/** The fields of `now` that differ from `start`: what was typed since the editor opened. */
export const changed = (now, start) => Object.fromEntries(Object.entries(now).filter(([f, v]) => !sameRaw(v, start[f])));
/** The draft's fields that `current` (the values the card shows now) doesn't hold yet: what Restore brings back. A field
 *  `current` doesn't know (the ban row on the card page) counts as one to bring back. */
export const restorable = (fields, current) => Object.fromEntries(Object.entries(fields || {}).filter(([f, v]) => !(f in current) || !sameRaw(v, current[f])));
/** The batch changed under an open form (another tab, a publish): the fields to fill, those not typed in here (now as at
 *  start) that fresh shows otherwise. box: {part:<layer id>: "name" | "ability"}. A field typed here keeps its Website only
 *  tick too; the ban row, a flag and its reason, and several creatures' stats go as one. */
export function following(start, now, fresh, box = {}) {
  const typed = Object.keys(now).filter(f => JSON.stringify(now[f]) !== JSON.stringify(start[f])), stats = [...STATS, "creatures"];
  const kept = new Set(typed.flatMap(f => (f.startsWith("ban") ? ["banned", "ban-group", "ban-reason"] : f.startsWith("flag") ? [`flag-${f.slice(5)}`, `flag:${f.slice(5)}`]
    : (now.creatures || fresh.creatures) && stats.includes(f) ? stats : [f, `site-${box[f] || f}`])));
  return Object.fromEntries(Object.entries(fresh).filter(([f, v]) => f in now && !kept.has(f) && !sameRaw(v, now[f])));
}
/** The offer's words for the fields: "Ability, HP" (each name once). */
export const fieldNames = fields => { const at = Object.keys(NAMES), rank = f => (at.includes(f) ? at.indexOf(f) : at.length);
  return [...new Set(Object.keys(fields).sort((a, b) => rank(a) - rank(b)).map(f => NAMES[f] || (f.startsWith("part:") ? "Text boxes" : /^art:\d+$/.test(f) ? artLabel(+f.slice(4)) : f)))].join(", "); };   // the form's order; part:<layer id>: a box of the parts editor
/** When, roughly: "just now", "5 min ago", "3 h ago", "2 days ago". */
export function ago(at, now = Date.now()) {
  const m = Math.max(0, Math.round((now - at) / 60000));
  return m < 1 ? "just now" : m < 60 ? `${m} min ago` : m < 48 * 60 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`;
}
/** The draft's fields whose card value moved since they were typed (base: the card's value then; current: now): a
 *  newer publish or batch edit that Restore would write over. */
export const movedSince = (d, current) => Object.keys(d?.fields || {}).filter(f => d.base && f in d.base && f in current && !sameRaw(d.base[f], current[f]));
/** The offer: Restore and Discard buttons (data-draft="restore" | "discard"), the fields and when; moved: fields the
 *  card changed since (movedSince). */
export const offerHtml = (fields, at, now = Date.now(), moved = []) => `<div class="draft-offer" role="group" aria-label="Unsaved edit">
  <span>Restore your unsaved edit? <span class="muted">${esc(fieldNames(fields))} · ${esc(ago(at, now))}</span>${moved.length ? ` <span class="draft-moved">${esc(fieldNames(Object.fromEntries(moved.map(f => [f, 1]))))} changed on the card since.</span>` : ""}</span>
  <span class="actions"><button type="button" class="primary" data-draft="restore">Restore</button><button type="button" class="ghost" data-draft="discard">Discard</button></span></div>`;

const clean = v => (typeof v === "string" || typeof v === "boolean" || v === null ? true
  : Array.isArray(v) && v.every(x => typeof x === "string" || (Array.isArray(x) && x.every(y => typeof y === "string"))));
/** The drafts in a Storage (localStorage): read on every call, so tabs and modules share them. clock: for the tests. */
export function draftStore(storage, key = DRAFT_KEY, clock = () => Date.now()) {
  const read = () => {
    let d; try { d = JSON.parse(storage?.getItem(key) ?? "null"); } catch { d = null; }
    if (!d || typeof d !== "object" || Array.isArray(d)) return {};
    const out = {};
    for (const [id, e] of Object.entries(d)) {
      const fields = e && typeof e.fields === "object" && !Array.isArray(e.fields) ? Object.fromEntries(Object.entries(e.fields).filter(([, v]) => clean(v))) : {};
      const base = e && typeof e.base === "object" && !Array.isArray(e.base) ? Object.fromEntries(Object.entries(e.base).filter(([f, v]) => f in fields && clean(v))) : {};
      if (Object.keys(fields).length) out[id] = { at: Number(e.at) || 0, fields, base };
    }
    return out;
  };
  const write = d => { try { if (Object.keys(d).length) storage.setItem(key, JSON.stringify(d)); else storage.removeItem(key); } catch { /* full or blocked: kept for this page only */ } };
  return {
    /** card id -> {at, fields, base}, or null */
    get: id => read()[id] || null,
    /** fields typed for card id; base: the card's values they were typed over (for movedSince). whole: they are the
     *  card's whole draft (the Edit dialog's), else they join it (one inline field). Nothing typed (whole, or an empty
     *  fields) drops what there was. */
    put(id, fields, whole = false, base = {}) {
      const d = read(), next = { ...(whole ? {} : d[id]?.fields), ...fields };
      if (Object.keys(fields).length || whole) {
        const b = { ...(whole ? {} : d[id]?.base), ...base };
        if (Object.keys(next).length) d[id] = { at: clock(), fields: next, base: Object.fromEntries(Object.entries(b).filter(([f]) => f in next)) }; else delete d[id];
        write(d);
      }
    },
    /** drop card id's draft, or only some of its fields */
    drop(id, fields = null) {
      const d = read(); if (!d[id]) return;
      if (fields) { for (const f of fields) { delete d[id].fields[f]; delete d[id].base?.[f]; } if (!Object.keys(d[id].fields).length) delete d[id]; } else delete d[id];
      write(d);
    },
    /** What card id's draft holds of keys now (null: all of it), to put back with back(): an editor that closes without
     *  saving leaves an older draft as it found it (a crash's draft is lost only by Discard, a save or a publish). */
    snap(id, keys = null) {
      const e = read()[id]; if (!e) return null;
      const pick = o => Object.fromEntries(Object.entries(o || {}).filter(([f]) => !keys || keys.includes(f)));
      return { at: e.at, fields: pick(e.fields), base: pick(e.base) };
    },
    /** Put keys (null: the whole draft) of card id back as snap held them: those it held come back, the others go. */
    back(id, snap, keys = null) {
      const d = read(), e = d[id] || { at: 0, fields: {}, base: {} };
      const fields = keys ? { ...e.fields } : {}, base = keys ? { ...e.base } : {};
      for (const f of keys || []) { delete fields[f]; delete base[f]; }
      Object.assign(fields, snap?.fields); Object.assign(base, snap?.base);
      if (Object.keys(fields).length) d[id] = { at: snap?.at || e.at || clock(), fields, base }; else delete d[id];
      write(d);
    },
  };
}
/** fn once DELAY ms after the last run(); flush() runs a pending one now, cancel() forgets it. */
export function later(fn) {
  let t = null;
  const fire = () => { t = null; fn(); };
  return { run() { clearTimeout(t); t = setTimeout(fire, DELAY); }, flush() { if (t !== null) { clearTimeout(t); fire(); } }, cancel() { clearTimeout(t); t = null; } };
}

// ---- the Edit dialog's inputs (#edit-form): every #ef-<field> input, select and textarea, the type toggles and the
// creature rows (null while the single stats show)
/** {field: raw value} of the form. */
export function readValues(form) {
  const out = {};
  for (const el of form.querySelectorAll("input[id^='ef-'], select[id^='ef-'], textarea[id^='ef-']")) {
    const f = el.id.slice(3);
    out[f] = el.type === "checkbox" ? el.checked : text(el.value);
  }
  const types = form.querySelector("#ef-types");
  if (types) out.types = readToggles(types);
  const art = form.querySelector("#ef-art");     // the sources typed, empty rows left out
  if (art) out.art = [...art.querySelectorAll("[data-art-src]")].map(i => text(i.value).replace(/\s+/g, " ").trim()).filter(Boolean);
  const box = form.querySelector("#ef-creatures-box");
  if (box) out.creatures = box.hidden ? null : [...form.querySelectorAll("#ef-creatures tr")].map(tr => [...tr.querySelectorAll("[data-ck]")].map(i => text(i.value)));
  return out;
}
/** Put fields into the form. creatures(rows): edit.js shows the creature table with those rows (null: the single stats);
 *  art(list): its source rows. */
export function fillValues(form, fields, { creatures = null, art = null } = {}) {
  for (const [f, v] of Object.entries(fields)) {
    if (f === "types") {
      const box = form.querySelector("#ef-types"); if (box) setToggles(box, Array.isArray(v) ? v : []);
    } else if (f === "creatures") creatures?.(v);
    else if (f === "art") art?.(Array.isArray(v) ? v : []);
    else {
      const el = form.querySelector(/^[\w-]+$/.test(f) ? `#ef-${f}` : `[id="ef-${String(f).replace(/["\\]/g, "\\$&")}"]`);     // part:<layer id> has a colon
      if (!el) continue;
      if (el.type === "checkbox") el.checked = !!v; else el.value = v ?? "";
    }
  }
}
