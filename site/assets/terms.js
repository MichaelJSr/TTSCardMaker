// The terms index (site/Terms.json, edited on #/terms): a term's definition shows on hover wherever card text or the
// rulebook prints it, and in TTS's Card details (build_site term_index, term_spans: this in Python). DOM-free.
export const TERM_MAX = 40, TEXT_MAX = 600, ALSO_MAX = 8;   // build_site's too
export const termKey = s => String(s || "").toLowerCase().replace(/[\s-]+/g, " ").trim();   // "Multi-hit": multi hit
const CAPS = /^[^a-z]*[A-Z][^a-z]*$/;                    // SP, CDMG: found in capitals only
const forms = w => (!CAPS.test(w) && /[a-rt-z]$/i.test(w) ? [w, `${w}s`] : [w]);
const ESC = s => s.replace(/[.*+?^${}()|[\]\\\/]/g, "\\$&");

/** What finds terms ({name: {x: definition, also: [spellings]}}) in a text, null for none: a word or spelling in any case (one in
 *  capitals as it is), whole words, an s after it too, spaces and hyphens alike, the longest first. */
export function termIndex(terms) {
  const of = new Map();
  for (const [name, t] of Object.entries(terms || {})) if (t?.x) for (const w of [name, ...(t.also || [])]) for (const f of forms(w))
    if (termKey(f) && !of.has(termKey(f))) of.set(termKey(f), { name, caps: CAPS.test(w) ? w : "" });
  if (!of.size) return null;
  const words = [...of.keys()].sort((a, b) => b.length - a.length || (a < b ? -1 : 1)).map(k => k.split(" ").map(ESC).join("(?:[^\\S\\n]+|-)"));
  return { of, re: new RegExp(`(?<![A-Za-z0-9_'\u2019])(?:${words.join("|")})(?![A-Za-z0-9_])`, "gi") };
}
/** The term text is, all of it: its name or a spelling as termIndex takes them, capitals or not, either apostrophe; "" for
 *  none (the bot's term_words). */
export function termNamed(text, terms) {
  const key = s => termKey(s).replace(/[‘’]/g, "'"), k = key(text);
  return (k && Object.entries(terms || {}).find(([name, t]) => t?.x && [name, ...(t.also || [])].some(w => forms(w).some(f => key(f) === k)))?.[0]) || "";
}
/** [[start, end, term's name]] in text, in order. */
export function termSpans(text, index) {
  const out = [];
  if (index) for (const m of String(text ?? "").matchAll(index.re)) {
    const t = index.of.get(termKey(m[0]));
    if (t && (!t.caps || t.caps === m[0])) out.push([m.index, m.index + m[0].length, t.name]);
  }
  return out;
}
/** A definition at most TEXT_MAX long, cut after a sentence (build_site clip_text). */
export function clipText(text) {
  if (text.length <= TEXT_MAX) return text;
  const at = Math.max(...[". ", ".\n"].map(s => text.lastIndexOf(s, TEXT_MAX - 2)));
  return at > 0 ? text.slice(0, at + 1) : text.slice(0, TEXT_MAX);
}
