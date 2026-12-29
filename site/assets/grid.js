// The cards grid's tiles, toolbar and Name order: DOM-free, so the build renders them in node to check the first screen it
// writes into index.html (build_site.py first_screen, check_first.mjs).
import { esc, norm } from "./text.js";
import { artList } from "./art.js";

export const KIND_LABEL = { creature: "Creature", item: "Item", field: "Field card", minion: "Minion", nme: "N.M.E. item", "aux item": "Auxiliary item",
  debuff: "Debuff", buff: "Buff", creatures: "Auxiliary creature", unknown: "Other" };
// the kinds that come into play only through other cards (Auxiliary/): Unused when no chain of mentions reaches one
// from a card played on its own (app.js init)
export const AUX_KINDS = ["buff", "debuff", "minion", "aux item", "creatures"];
const AUX_WORD = { buff: "status effect", debuff: "status effect", minion: "minion", "aux item": "auxiliary item", creatures: "auxiliary creature" };
export const unusedTip = c => (c._unusedBy?.length ? `Only Unused cards name this ${AUX_WORD[c.type] || "card"}: ${esc(c._unusedBy.join(", "))}`
  : `No other card names this ${AUX_WORD[c.type] || "card"}`);
// edits the pipeline bakes into the card image (build_site.py PSD_FIELDS): pending, refused, or baked but not re-parsed yet
export const FIELD_LABEL = { name: "Name", stars: "Stars", types: "Types", hp: "HP", def: "DEF", atk: "ATK", spd: "SPD", ability: "Ability", creatures: "Creatures", colors: "Text colours" };
export const PSD_TIP = "The card image is being regenerated with this edit";     // the one tip for a pending PSD field (edit.js too)
export const pendingList = c => (c.pending || []).map(f => FIELD_LABEL[f] || f).join(", ");
export const stars = n => (n ? "★".repeat(Math.min(n, 10)) : "");
// tile size: [--tile, the picture's css px (sizes)]; m: two columns on 320-381 px phones too (build_site's first screen reads these)
export const TILE_SIZES = { s: ["130px", 160], m: ["min(168px, calc(50% - 7px))", 200], l: ["230px", 270] };

/** a card picture's URL, 48 / 64 / 96 / 192 / 240 / 360 / 480 / 720 px wide (thumbs: cards.json's tags of their settings) */
export const thumb = (thumbs, c, w) => (c.img ? `thumbs/${c.img}-${w}-${thumbs[w]}.avif` : (w <= 360 && c.lpic) || c.pic || "");   // pic: a Morgue entry from Discord's webp, lpic its 360 px copy
/** <img> attributes for a card image shown about `css` px wide: the browser picks 192, 240 or 360 px by screen density, 64 and 96 too at 64 px or less, 48 at 32
 *  (not when a `coverH` px tall object-fit: cover box draws it wider than `css`: square cards in table rows) */
export const imgAttrs = (thumbs, c, css, coverH = 0) => { const u = w => thumb(thumbs, c, w);
  if (!c.img && c.pic) return `src="${esc(c.lpic || c.pic)}"${c.tw ? ` width="${c.tw}" height="${c.th}"` : ""}`;   // tiles and rows: 360 px, as the grid's
  const small = !coverH || (c.tw && c.th && c.tw * coverH <= c.th * css);
  return `src="${u(360)}" srcset="${small && css <= 32 ? `${u(48)} 48w, ` : ""}${css <= 64 ? `${small ? `${u(64)} 64w, ` : ""}${u(96)} 96w, ` : ""}${u(192)} 192w, ${u(240)} 240w, ${u(360)} 360w" sizes="${css}px"${c.tw ? ` width="${c.tw}" height="${c.th}"` : ""}`; };
/** A card picture in Compare's n columns (app.js renderCompare): 360 px up to the card view's 720, sizes = its column
 *  (style.css .compare: main's 16 px padding, 14 px gaps, the panel's 15 px a side; columns min(220px, half) at least) */
export const compareAttrs = (thumbs, c, n) => { const u = w => thumb(thumbs, c, w), fr = `calc((100vw - ${18 + 14 * n}px) / ${n} - 30px)`;
  const sizes = n < 3 ? fr : `(max-width: 485px) calc(50vw - 53px), (max-width: ${234 * n + 17}px) 190px, ${fr}`;
  return `src="${u(360)}" srcset="${[360, 480, 720].map(w => `${u(w)} ${w}w`).join(", ")}" sizes="${sizes}"${c.tw ? ` width="${c.tw}" height="${c.th}"` : ""}`; };
const TILE_ART = 8 / 5;                      // a tile's picture box, height / width (style.css .tile .art); its corners 11 px round (.tile's 12 less its border)
/** A card whose art hangs out of its see-through edge (cards.json hang: the card's own box in the picture, [left, top,
 *  right, bottom] in fractions; build_site OVERHANG): style.css's --hw, --hm, --ha, --hc, the picture's width, margins,
 *  aspect ratio and clip that make the card fill its frame. tall: the frame's height / width (the picture cut off below
 *  it, as object-fit cuts every tile's), else the whole card shows. Percent margins are of the frame's width. The clip
 *  rounds the card's corners (radius: the frame's) where they are the picture's own, leaving the art that hangs out. */
export function hangVars(c, tall = 0, radius = 12) {
  const [l, t, r, b] = c.hang, w = r - l, k = c.th / c.tw / w, p = n => `${+(n * 100).toFixed(3)}%`;   // k: the picture's height per frame width
  const at = (x, y, dx = 0, dy = 0) => `calc(${p(x)} + ${+dx.toFixed(2)}px) calc(${p(y)} + ${+dy.toFixed(2)}px)`;
  // a corner's arc around (x, y) + (cx, cy) px, a quarter turn from q quarter turns (y down)
  const arc = (x, y, cx, cy, q) => Array.from({ length: 9 }, (_, i) => { const a = (q + i / 8) * Math.PI / 2;
    return at(x, y, cx + radius * Math.cos(a), cy + radius * Math.sin(a)); });
  const R = radius, top = t ? [] : [at(l, 0), ...arc(l, 0, R, R, 2), ...arc(r, 0, -R, R, 3), at(r, 0)];
  const bottom = tall || b < 1 ? [] : [at(r, 1), ...arc(r, 1, -R, -R, 0), ...arc(l, 1, R, -R, 1), at(l, 1)];
  return `--hw:${p(1 / w)};--hm:${p(-t * k)} 0 ${tall ? 0 : p(-(1 - b) * k)} ${p(-l / w)};--ha:${tall ? `${+(1 / w).toFixed(4)} / ${+(tall + t * k).toFixed(4)}` : `${c.tw} / ${c.th}`}` +
    `;--hc:polygon(0% 0%, ${[...top, "100% 0%", "100% 100%", ...bottom, "0% 100%"].join(", ")})`;
}
export const hangs = c => !!(c.hang && c.tw && c.th);
/** srcset of an icon drawn at px (≤34) CSS px: its 34 and 68 px copies (build_site ICON_SMALL), else the 96 px file. Under
 * 26 px it picks as the 26 px type toggles do on screens up to 2.4x (1x, 1.25x: 34; 1.5x-2.4x: 68), so a page takes one file */
export const iconSet = (ic, px) => { const f = n => esc(ic.file.replace(/\.webp$/, `.${n}.webp`));
  return ` srcset="${f(34)} 34w, ${f(68)} 68w, ${esc(ic.file)} 96w" sizes="${px < 26 ? "(max-resolution: 2.4dppx) 26px, (-webkit-max-device-pixel-ratio: 2.4) 26px, " : ""}${px}px"`; };
/** "lo-d", "lo-l": the themes whose boxes an icon nearly vanishes on (build_site icon_low), outlined there (style.css) */
export const loCls = ic => (/^[dl]{1,2}$/.test(ic?.lo || "") ? [...ic.lo].map(k => `lo-${k}`).join(" ") : "");
export const iconImg = (icons, name, cls = "tok", px = 0) => { const ic = icons[norm(name)], lo = loCls(ic);
  return ic ? `<img class="${cls && lo ? `${cls} ${lo}` : cls || lo}" loading="lazy" src="${esc(ic.file)}"${px ? iconSet(ic, px) : ""} alt="${esc(name)}" data-tip="${esc(name.replace(/_/g, " "))}">` : ""; };

/** a card's types in the order its picture prints them (cards.json typesRow), while they are still the same ones */
export const typeIcons = c => { const types = c.types || [], set = l => [...l].sort().join();
  return c.typesRow && set(c.typesRow) === set(types) ? c.typesRow : types; };

// [key, label, dir it sets]; "created" = the creation date (first Discord post or first upload)
export const SORTS = [["name", "Name"], ["stars", "Stars"], ["total", "Total stats"], ["hp", "HP"], ["def", "DEF"], ["atk", "ATK"], ["spd", "SPD"],
  ["new", "Recently updated"], ["created", "Newest created", ""], ["created", "Oldest created", "asc"], ["series", "Series"], ["type", "Kind"], ["mentioned", "Most referenced"], ["psd", "PSD size"]];
export const isDesc = (sort, dir) => (dir ? dir === "desc" : ["stars", "total", "hp", "def", "atk", "spd", "new", "created", "mentioned", "psd"].includes(sort));
/** a file size: "812 KB", "34.7 MB" (1000s, as the Finder counts) */
export const fileSize = n => { const kb = Math.round(n / 1e3); return kb < 1000 ? `${Math.max(1, kb)} KB` : `${(n / 1e6).toFixed(1)} MB`; };
export const nameKey = c => c.name.toLowerCase().replace(/^[^\p{L}\p{N}]+/u, "");   // leading punctuation skipped: "[Thunderfury…]" under T
/** by name, as the Name sort: nameKey, ties by the name itself */
export const byName = (a, b) => { const x = nameKey(a), y = nameKey(b); return x < y ? -1 : x > y ? 1 : a.name.localeCompare(b.name); };
/** sort by key (or keys in turn), ties by name; a card without the value (null) goes last either way, those in name order */
export const byKey = (key, desc = false) => { const keys = [].concat(key), s = desc ? -1 : 1;
  return (a, b) => {
    for (const k of keys) { const x = k(a), y = k(b);
      if (x == null || y == null) return x == null && y == null ? byName(a, b) : x == null ? 1 : -1;
      if (x !== y) return x < y ? -s : s; }
    return s * byName(a, b);
  }; };

// an item-type icon's item type (AC card_models.AUX_ITEM_TYPES): an item counts at its subtype and each one it prints
export const ICON_ITEM_TYPES = { equip: "equip", "fragile equip": "equip", food: "heal", active: "active", attack: "attack",
  infliction: "infliction", deploy: "deploy", support: "support", counter: "counter", negation: "negation", field: "field" };
const ITEM_KINDS = new Set(["item", "aux item", "nme"]);
/** a card's item types: its subtype, then an item's other item-type icons (Salt: heal, infliction; AC item_types) */
export const itemTypes = c => { const out = c.subtype ? [c.subtype] : [];
  if (ITEM_KINDS.has(c.type)) for (const t of c.types || []) { const k = ICON_ITEM_TYPES[t]; if (k && !out.includes(k)) out.push(k); }
  return out; };

const STATS = ["hp", "def", "atk", "spd"];
// the Missing filter: [param value, label, title (no data-tip: a tap would leave it up), test]; lacking = absent, null, "" or []
export const MISSING = [
  ["series", "No series", "", c => !c.series],
  ["subseries", "No subseries", "", c => !c.subseries],
  ["types", "No types", "No type icons", c => !c.types?.length],
  ["ability", "No ability", "", c => !c.ability?.trim()],
  ["author", "No author", "No one credited", c => !c.author],
  ["stars", "No stars", "", c => !c.stars],
  ["stats", "No stats", "Creatures and minions missing HP, DEF, ATK or SPD", c => ["creature", "minion", "creatures"].includes(c.type) && STATS.some(k => c[k] == null)],
  ["itemtype", "No item type", "Items and auxiliary items without an item type", c => (c.type === "item" || c.type === "aux item") && !c.subtype],
  ["art", "No artwork source", "", c => !artList(c).length],
];

// exclusions (a right-click or long press in the sidebar): x<key> params drop the cards that match any of their values;
// test(card, value) per key, flags from app.js
const STATUS = new Set(["debuff", "buff"]);
export const X_TESTS = {
  kind: (c, v) => c.type === v || (v === "status" && STATUS.has(c.type)),
  stars: (c, v) => c.stars === +v,
  sub: (c, v) => itemTypes(c).includes(v),
  types: (c, v) => !!c.types?.includes(v),
  missing: (c, v) => !!MISSING.find(m => m[0] === v)?.[3](c),       // xmissing=series: has a series
  series: (c, v) => c.series === v,
  subseries: (c, v) => c.subseries === v,
  author: (c, v) => c.author === v,
  immune: (c, v) => !!c._immune?.has(v),
};
export const X_KEYS = [...Object.keys(X_TESTS), "flags"];
const csv = (p, k) => (p.get(k) ? p.get(k).split(",").filter(Boolean) : []);
export const ONE = new Set(["series", "subseries", "author"]);     // single-value selects: a comma is part of the name
/** a key's excluded values */
export const xvals = (p, k) => (ONE.has(k) ? (p.get(`x${k}`) ? [p.get(`x${k}`)] : []) : csv(p, `x${k}`));
/** list without the cards the x-params name; flags: {flag: test(card)} */
export function dropExcluded(list, p, flags = {}) {
  for (const k of X_KEYS) {
    const vs = xvals(p, k), t = k === "flags" ? (c, v) => !!flags[v]?.(c) : X_TESTS[k];
    if (vs.length) list = list.filter(c => !vs.some(v => t(c, v)));
  }
  return list;
}
/** a filter value's [include, exclude] lists after a click (neutral -> in -> neutral; excluded -> neutral) or an exclude
 *  (a right-click: in or neutral -> excluded -> neutral) */
export function flip(inc, exc, v, exclude = false) {
  if (exc.includes(v)) return [inc, exc.filter(x => x !== v)];
  if (exclude) return [inc.filter(x => x !== v), [...exc, v]];
  return [inc.includes(v) ? inc.filter(x => x !== v) : [...inc, v], exc];
}

/** env: { thumbs, icons, dupName(id), inDeck(id) }. A tile links to the card's page (a plain click opens the dialog:
 *  app.js; edit mode's markTiles drops the href). link: a plain link, no flag or deck button (the tiles index.html
 *  carries before the script runs); href false: no link (a picker's choice) */
export function tileHtml(c, { small = false, eager = false, css = 190, constructed = false, link = false, href = true } = {}, env) {
  const inDeck = !link && env.inDeck(c.id), url = `c/${encodeURIComponent(c.id)}/`, label = `aria-label="${esc(c.name)}"`;
  const hang = c.img && hangs(c), cls = `tile${hang ? " hang" : ""}`;
  return `${link ? `<a class="${cls}" href="${url}" ${label}>` : href ? `<a class="${cls}" href="${url}" data-open="${c.id}" ${label}>` : `<article class="${cls}" data-open="${c.id}" tabindex="0" ${label}>`}
    ${c.img || c.pic ? `<img class="art${c.tw && c.tw === c.th ? " sq" : ""}" ${eager ? 'fetchpriority="high"' : 'loading="lazy"'} decoding="async" ${imgAttrs(env.thumbs, c, small ? 120 : css)}${hang ? ` style="${hangVars(c, TILE_ART, 11)}"` : ""} alt="">` : `<div class="art"></div>`}
    ${link || c.morgue ? "" : constructed && c._banned ? `<span class="flag banned" data-tip="Banned in constructed: ${esc(c._banned)}">Banned</span>`
      : c._staged ? `<span class="flag staged" data-tip="Changed in your unpublished batch">Unpublished</span>`
      : c.hidden ? `<span class="flag" data-tip="Hidden from the website">Hidden</span>`
      : c.refused ? `<span class="flag refused" data-tip="Image update refused: ${esc(c.refused)}">Image update refused</span>`
      : c.pending?.length ? `<span class="flag pending" data-tip="${PSD_TIP}: ${esc(pendingList(c))}">PSD pending</span>`
      : c.reparsePending ? `<span class="flag" data-tip="The PSD changed since the card data was built">Re-parse pending</span>`
      : !c.parsed ? `<span class="flag" data-tip="Not in the card data yet">New</span>`
      : c._unused ? `<span class="flag unused" data-tip="${unusedTip(c)}">Unused</span>`
      : c.dup ? `<span class="flag" data-tip="Duplicate of ${esc(env.dupName(c.dup) || "")}: the same card, counted once">Duplicate</span>` : ""}
    ${small || link || c.morgue ? "" : `<button type="button" class="add${inDeck ? " in" : ""}" data-action="deck-toggle" data-id="${c.id}">${inDeck ? "✓ In deck" : "+ Deck"}</button>`}
    <div class="meta"><div class="name">${esc(c.name)}</div>
    <div class="sub">${c.stars ? `<span class="stars">${stars(c.stars)}</span>` : ""}${small ? "" : `<span>${esc(KIND_LABEL[c.type] || c.type)}</span>`}${small ? "" : typeIcons(c).slice(0, 3).map(t => iconImg(env.icons, t, "", 16)).join("")}</div></div>${link || href ? "</a>" : "</article>"}`;
}

/** the grid's toolbar; sort: the shown sort, dir: the dir param, tail: edit mode's
 *  and Compare's controls, needs: the cards needing handling a phone's one tap shows (its Filters are closed) */
export function toolbarHtml({ count, waiting = false, active = 0, sort, dir = "", view, size, tail = "", needs = 0 }) {
  return `<div class="toolbar">
        <span class="result-count">${waiting ? "…" : `${count.toLocaleString()} card${count === 1 ? "" : "s"}`}</span>${needs ? `<a class="mobile-only needs-link" href="#/cards?flags=flagged">Needs handling (${needs})</a>` : ""}
        <button type="button" class="mobile-only" data-action="toggle-filters">Filters${active ? ` (${active})` : ""}</button>
        <label class="muted">Sort <select data-action="select-param" data-key="sort">${SORTS.map(([v, l, d]) =>
          `<option value="${v}"${d !== undefined ? ` data-dir="${d}"` : ""}${v === sort && (d === undefined || (d === "asc") !== isDesc(sort, dir)) ? " selected" : ""}>${l}</option>`).join("")}</select></label>
        <button type="button" class="ghost icon" data-action="flip-dir" title="Reverse order" aria-label="Reverse order">⇅</button>
        <span class="seg" role="group" aria-label="View">${[["grid", "Grid"], ["table", "Table"]].map(([v, l]) => `<button type="button" class="${v === view ? "on" : ""}" data-action="set-pref" data-key="view" data-value="${v}" aria-pressed="${v === view}">${l}</button>`).join("")}</span>
        ${view === "grid" ? `<span class="seg" role="group" aria-label="Tile size">${[["s", "S"], ["m", "M"], ["l", "L"]].map(([v, l]) => `<button type="button" class="${v === size ? "on" : ""}" data-action="set-pref" data-key="size" data-value="${v}" title="Tile size" aria-pressed="${v === size}">${l}</button>`).join("")}</span>` : ""}
        <button type="button" class="ghost" data-action="random-from-list" title="Random result">Random</button>
        ${tail}
      </div>`;
}
