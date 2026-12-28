// The terms index page (#/terms), its form and its file, site/Terms.json: {"terms": {name: {text | see, also, by}}}. see: a
// rulebook section, "chapter/section" as its link has it; without a text the term shows that section's words, so an edit of the
// rulebook reaches it. Loaded when the page or the form opens (app.js loadTerms, edit.js).
import { esc, plain, tagHtml } from "./text.js";
import { ALSO_MAX, TERM_MAX, TEXT_MAX, clipText, termKey } from "./terms.js";

export const ABOUT = "The terms index: words the website and TTS's Card details explain on hover. Edited on the website (Rulebook > Terms). text: the definition; or see: the rulebook section whose words it shows (chapter/section). also: other spellings. by: who added it.";
const byName = (a, b) => a.localeCompare(b, "en", { sensitivity: "base" });
export const anchorOf = name => `term-${termKey(name).replace(/[^a-z0-9]+/g, "-")}`;

/** A rulebook section's words ("damage-types/overkill"), up to its first rule or its end; "" when the book has none. RB: rulebook.js */
export function sectionText(see, chapters, RB) {
  const [cid, sec] = String(see || "").split("/"), c = chapters.find(x => x.id === cid);
  if (!c || !sec) return "";
  let found = null;
  const walk = bs => { for (const b of bs || []) { if (found) return; if (b.t === "section" && RB.slugify(RB.titleText(b.title)) === sec) found = b; else walk(b.children); } };
  walk(c.ast.blocks);
  if (!found) return "";
  const cut = found.children.findIndex(b => b.t === "hr");
  return clipText(RB.plainText({ blocks: cut < 0 ? found.children : found.children.slice(0, cut) }).replace(/\s*\(See:[^)]*\)/g, ""));
}

/** The page. o: {terms, staged (Set of names in the batch), cards (buffs and debuffs, once each), tags ({tag: meaning}), counts (Map name -> cards), q, kind,
 *  chapters, render(text, a term to leave plain), can (signed in), readOnly} */
export function pageHtml(o) {
  const hit = words => { const t = termKey(words.join(" ")); return termKey(o.q).split(" ").every(w => t.includes(w)); };
  const terms = Object.entries(o.terms).sort((a, b) => byName(a[0], b[0])).map(([name, t]) => ({ kind: "terms", name, words: [name, ...(t.also || []), t.x || ""], html: termHtml(name, t, o) }));
  const statuses = o.cards.map(c => ({ kind: "statuses", name: c.name, words: [c.name, c.ability || ""],
    html: row(anchorOf(c.name), `<a class="card-ref" href="c/${encodeURIComponent(c.id)}/" data-card="${esc(c.id)}">${esc(c.name)}</a>`, o.render(c.ability || ""), [c.type === "buff" ? "Buff" : "Debuff"]) }));
  const tags = Object.entries(o.tags).map(([tag, says]) => ({ kind: "tags", name: tag, words: [tag, says], html: row(`term-tag-${tag.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`, tagHtml(tag), esc(says), []) }));
  const all = [...terms, ...statuses.sort((a, b) => byName(a.name, b.name)), ...tags].filter(x => hit(x.words)), kinds = [["terms", "Terms"], ["statuses", "Status effects"], ["tags", "Timing tags"]];
  const on = kinds.some(([k]) => k === o.kind) ? o.kind : "", shown = all.filter(x => !on || x.kind === on), n = k => all.filter(x => !k || x.kind === k).length;
  return `<div class="terms">
    <div class="terms-head"><input type="search" id="terms-q" placeholder="Search the terms…" value="${esc(o.q)}" aria-label="Search the terms">
      ${o.readOnly ? "" : `<button type="button" class="primary" data-action="term-edit" title="${o.can ? "Write a definition, or show a rulebook section's" : "Sign in to add a term"}">+ Add a term</button>`}
      <a class="ghost" href="#/rules">Rulebook</a></div>
    <p class="muted">Hover one of these on a card's page or in the rulebook, or in Card details in Tabletop Simulator, to read what it means.</p>
    <div class="chips">${[["", "All"], ...kinds].map(([k, l]) => `<button type="button" class="chip${k === on ? " on" : ""}" data-action="terms-kind" data-value="${k}" aria-pressed="${k === on}">${l}<span class="n" aria-hidden="true">${n(k)}</span></button>`).join("")}</div>
    ${kinds.map(([k, l]) => { const xs = shown.filter(x => x.kind === k); return xs.length ? `<h3>${l}</h3><dl class="term-list">${xs.map(x => x.html).join("")}</dl>` : ""; }).join("") || `<div class="empty">No term says that.</div>`}
  </div>`;
}
const row = (id, name, says, notes, tools = "") => `<div class="term-row" id="${esc(id)}"><dt>${name}</dt><dd><div>${says}</div>${notes.length || tools ? `<div class="muted term-notes">${notes.join(" · ")}${tools}</div>` : ""}</dd></div>`;
function termHtml(name, t, o) {
  const n = o.counts.get(name) || 0, where = t.see && o.chapters.find(c => c.id === t.see.split("/")[0])?.title;
  return row(anchorOf(name), `${esc(name)}${o.staged.has(name) ? ` <span class="fact staged">Unpublished</span>` : ""}`,
    t.x ? o.render(t.x, name) : `<span class="err">Its rulebook section is gone: edit it and pick another, or write the definition.</span>`,
    [t.also?.length ? `Also: ${t.also.map(esc).join(", ")}` : "", n ? `<a href="#/cards?term=${encodeURIComponent(name)}&nodup=1">${n} card${n === 1 ? "" : "s"}</a>` : "On no card",
      where ? `<a href="#/rules/${esc(t.see)}">Rulebook: ${esc(where)}</a>` : "", t.by ? `Added by ${esc(t.by)}` : ""].filter(Boolean),
    o.readOnly || !o.can ? "" : ` <button type="button" class="ghost" data-action="term-edit" data-term="${esc(name)}">Edit</button><button type="button" class="ghost" data-action="term-delete" data-term="${esc(name)}">Delete</button>`);
}

/** The form's markup for a term (name "": a new one). */
export function formHtml(name, t, { chapters, RB }) {
  const opt = (v, l) => `<option value="${esc(v)}"${v === (t.see || "") ? " selected" : ""}>${esc(l)}</option>`;
  return `<h3>${name ? `Edit ${esc(name)}` : "Add a term"}</h3>
    <form id="edit-form" class="term-form">
      <label for="tf-name">Term</label><input id="tf-name" class="wide" maxlength="${TERM_MAX}" autocomplete="off" value="${esc(name)}" placeholder="As cards print it: Overkill, PF">
      <label for="tf-text">What it means</label><textarea id="tf-text" class="wide" rows="4" maxlength="${TEXT_MAX}" spellcheck="true" data-tokens placeholder="Leave it empty to show the rulebook section's own words">${esc(t.text || "")}</textarea>
      <label for="tf-see">Rulebook section</label><select id="tf-see" class="wide">${opt("", "None")}${chapters.map(c => { const xs = RB.sectionsOf(c);
        return xs.length ? `<optgroup label="${esc(c.title)}">${xs.map(s => opt(`${c.id}/${s.anchor.slice(c.id.length + 2)}`, s.title)).join("")}</optgroup>` : ""; }).join("")}</select>
      <label for="tf-also">Other spellings, with commas between them</label><input id="tf-also" class="wide" autocomplete="off" value="${esc((t.also || []).join(", "))}" placeholder="overkills, overkilled">
      <div class="term-preview" id="tf-preview" aria-live="polite"></div>
      <div class="actions"><button type="submit" class="primary">Add to batch</button><button type="button" class="ghost" data-action="close">Cancel</button><span class="err" id="tf-error" role="alert"></span></div>
    </form>`;
}
/** What the form holds: {name, t: {text?, see?, also?}}. */
export function readForm(form) {
  const v = id => form.querySelector(`#${id}`).value, text = v("tf-text").replace(/[^\S\n]+/g, " ").trim(), see = v("tf-see");
  const name = v("tf-name").replace(/\s+/g, " ").trim(), also = [];
  for (const w of v("tf-also").split(",").map(s => s.replace(/\s+/g, " ").trim())) if (w && ![name, ...also].some(x => termKey(x) === termKey(w))) also.push(w);
  return { name, t: { ...(text ? { text } : {}), ...(see ? { see } : {}), ...(also.length ? { also } : {}) } };
}
/** Why {name, t} can't be a term ("" when it can). was: the edited term's old name; terms: the index; statuses: the status effects' names. */
export function errorOf({ name, t }, { was = "", terms, statuses }) {
  if (!/[\p{L}\p{N}]/u.test(name)) return "Give the term a name";
  if (name in {}) return `${name} can't be a term's name`;     // "constructor": an object's own word
  const words = [name, ...(t.also || [])], long = words.find(w => w.length > TERM_MAX);
  if (long) return `At most ${TERM_MAX} characters: ${long}`;
  if ((t.also || []).length > ALSO_MAX) return `At most ${ALSO_MAX} other spellings`;
  if (!t.text && !t.see) return "Write what it means, or pick a rulebook section";
  if ((t.text || "").length > TEXT_MAX) return `At most ${TEXT_MAX} characters`;
  for (const w of words) {
    const k = termKey(w), status = statuses.find(s => termKey(s) === k);
    if (status) return `${status} is a status effect: its card explains it`;
    const other = Object.entries(terms).find(([n, x]) => termKey(n) !== termKey(was) && [n, ...(x.also || [])].some(y => termKey(y) === k));
    if (other) return `${w} is in the index already (${other[0]})`;
  }
  return "";
}
/** The preview's HTML: the hover's words, or what is missing. */
export const previewHtml = ({ name, t }, { chapters, RB }) => { const x = t.text || sectionText(t.see, chapters, RB);
  return x ? `<b>${esc(name || "…")}</b>: ${esc(plain(x)).replace(/\n/g, "<br>")}` : `<span class="muted">The hover's words show here.</span>`; };

/** Terms.json with changes ({name: entry, or null: removed}), one term a line, A-Z; an unreadable file throws, never overwritten.
 *  base: the terms the page was built with; clash(name, their entry): someone else changed that one since. */
export function termsFile(text, changes, base = null, clash = null) {
  const data = text == null ? {} : JSON.parse(text), terms = { ...(data.terms || {}) }, kept = t => JSON.stringify(["text", "see", "also"].map(k => t?.[k] ?? null));
  for (const [name, t] of Object.entries(changes)) {
    if (clash && kept(terms[name]) !== kept(base?.[name]) && kept(terms[name]) !== kept(t)) clash(name, terms[name]);
    if (t) terms[name] = Object.fromEntries(["text", "see", "also", "by"].filter(k => t[k]).map(k => [k, t[k]])); else delete terms[name]; }
  const lines = Object.keys(terms).sort(byName).map(n => `    ${JSON.stringify(n)}: ${JSON.stringify(terms[n])}`);
  return `{\n  "about": ${JSON.stringify(ABOUT)},\n  "terms": {${lines.length ? `\n${lines.join(",\n")}\n  ` : ""}}\n}\n`;
}
