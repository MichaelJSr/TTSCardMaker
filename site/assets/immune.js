// The debuffs each card stops (immune:poison in search, the sidebar's Immune to): a creature by its types, as the debuff
// cards print them ("can't affect [fire]"), and any card whose ability says so, for itself or for what it equips or helps
// ("immune to Poison", "immune to 3 star and below debuffs"). DOM-free.
import { norm } from "./text.js";
import { statusNames, statusSpans } from "./textcolor.js";

const CREATURE = new Set(["creature", "minion", "creatures"]);
const CANT = /can(?:'|\u2019)?t affect\s+((?:\[[\w ]+\][\s,]*(?:(?:and|or)\s+)?)+)/gi;
const IMMUNE = /\bimmun(?:e|ity) to\b([^.\n]*)/gi;                        // to the sentence's end
const LEVEL = /(\d+)[\s-]*stars?( and below| or (?:below|lower))?\s+debuffs\b|\b(?:all|any)\s+debuffs\b/gi;
let NAMES = [];                                                         // the debuffs' names (setImmunities)

/** Give each card _immune: a Set of debuff names (none: no such field). Run after the cards are read or edited. */
export function setImmunities(cards, more = []) {
  const debuffs = cards.filter(c => c.type === "debuff" && !c.dup), byType = new Map();
  NAMES = statusNames(debuffs);
  for (const d of debuffs) for (const m of (d.ability || "").matchAll(CANT)) for (const [, t] of m[1].matchAll(/\[([\w ]+)\]/g))
    byType.set(norm(t), [...(byType.get(norm(t)) || []), d.name]);
  const canon = new Map(NAMES.map(n => [n.toLowerCase(), n]));
  for (const c of [...cards, ...more]) {
    const out = new Set(CREATURE.has(c.type) ? (c.types || []).flatMap(t => byType.get(norm(t)) || []) : []);
    for (const [, said] of (c.ability || "").matchAll(IMMUNE)) {
      for (const [a, b] of statusSpans(said, NAMES, true)) out.add(canon.get(said.slice(a, b).toLowerCase().replace(/\s+/g, " ")));
      for (const [, n, below] of said.matchAll(LEVEL)) for (const d of debuffs) if (!n || d.stars === +n || (below && d.stars < +n)) out.add(d.name);
    }
    if (out.size) c._immune = out; else delete c._immune;
  }
}
/** The debuffs a typed name means: that debuff, else those it starts ("froz"); "any": all. */
const meant = typed => { const v = norm(typed.replace(/^"(.*)"$/, "$1")), exact = NAMES.filter(n => norm(n) === v);
  return v === "any" ? NAMES : exact.length ? exact : NAMES.filter(n => norm(n).startsWith(v)); };
/** immune:typed as a test of a card (search.js). */
export const immuneTest = typed => { const names = meant(typed); return c => !!c._immune && names.some(n => c._immune.has(n)); };
