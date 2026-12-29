import { compile, suggest, total, exactOf, exactFirst, SEARCH_HELP, straight, loose, seriesNote, setTerms, iconReadings, haystack, respell, spellCounts, holding } from "./search.js";
import { esc, norm, dateFmt, makeRenderer, diffWords, legendHtml, hasBadges, hasCosts, commitAfter, noted, setTagMeanings, setHeavy } from "./text.js";
import * as D from "./deck.js";
import * as details from "./details.js";
import { tipController, wireTips } from "./tip.js";
import * as changes from "./changes.js";
import { date, month, TZ, textAt, textChanged, historyHtml, stampOf, pictureNumber, sameAbility } from "./history.js";
import { compareView, MODE_KEY, MODES, modeOf, boxRatio, pctAt, slideKey, swipeAria } from "./compare.js";
import { deckPasses, SEALED } from "./login.js";
import * as fresh from "./fresh.js";
import * as G from "./grid.js";
import * as CF from "./myfilters.js";
import { KIND_LABEL, FIELD_LABEL, PSD_TIP, pendingList, stars, isDesc, AUX_KINDS, unusedTip } from "./grid.js";
import { artHtml } from "./art.js";
import { CARD_FLAGS, flagged, flagsHtml, hasFlag } from "./flags.js";
import { setImmunities } from "./immune.js";
import { termNamed } from "./terms.js";
import { statusNames, anchorInks, wordColors } from "./textcolor.js";

// pin <base> so share URLs (c/<id>/, d/) in the address bar don't move asset paths
const baseEl = document.querySelector("base");
if (baseEl) baseEl.setAttribute("href", new URL(baseEl.getAttribute("href"), location.href).href);
const ROOT = new URL("./", document.baseURI).href;
const local = u => (u.startsWith(ROOT) ? u.slice(ROOT.length) : u);   // a URL under the site root: relative
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const view = $("#view"), modal = $("#modal"), tip = $("#tooltip"), toastEl = $("#toast"), qInput = $("#q"), pageH1 = $("#page-h1"), srStatus = $("#sr-status");
function barSize() {   // style.css --bar; a buttons row above the search row (phones) scrolls away
  const bar = $("header.top"), acts = $(".top-actions", bar), q = $(".search", bar), root = document.documentElement.style;
  root.setProperty("--top-h", `${bar.offsetHeight}px`);
  root.setProperty("--top-skip", `${acts.offsetTop + acts.offsetHeight <= q.offsetTop ? q.offsetTop - acts.offsetTop : 0}px`);
}
new ResizeObserver(barSize).observe($("header.top"));
const store = (() => { try { return sessionStorage; } catch { return null; } })();   // storage blocked: the Details dropdown just forgets its state

const S = {
  data: null, cards: [], byId: new Map(), banned: new Map(), icons: {}, renderer: null,
  mentions: new Map(), mentionedBy: new Map(), list: [], decks: [], compare: [],
  renderedHash: null, listHash: "#/cards", shared: null, rev: 0,   // rev: bumped by derive()
  selected: new Set(),                                     // tiles picked in the cards grid (edit mode: drag them onto a series or author)
  distPage: {},                                            // the Stats distributions' page per stat (this session)
  season: "",                                              // the Stats SpongeBob chart's picked season (this session)
  seriesMode: "",                                          // the Stats series chart's Series / Subseries (this session)
  changelog: {},                                           // the Changes tabs' files by name (loadChangelog)
  cardBal: new Map(),                                      // a card's Balance row from its versions file (loadVersions): analytics.json's shape
  selecting: false,                                        // the Select toggle (phones): a tap on a tile selects it
  toTop: false,                                            // a Stats chart link was followed: the grid opens at its top
  notPick: new Set(),                                      // series, subseries, author: ≠ pressed with nothing picked yet
  fontUse: null,                                           // card id -> its fonts (data/cardfonts.json), once the Font filter loads it
  fontKept: [],                                            // the Font chips listed, in order: picked, excluded, or clicked off (this page only)
  morgue: [], morgueById: new Map(),                       // retired cards (cards.json morgue): the Morgue chip's list only
};
// The game's names (rulebook "04 Table": creature and item decks, field cards, N.M.E. items, the auxiliary decks)
const KINDS = [["creature", "Creatures"], ["item", "Items"], ["field", "Field cards"], ["minion", "Minions"], ["nme", "N.M.E. items"],
  ["aux item", "Auxiliary items"], ["status", "Status effects"], ["creatures", "Auxiliary creatures"]];
const KIND_PLURAL = { debuff: "Debuffs", buff: "Buffs", unknown: "Other" };   // kind= values the chips don't have (the Stats links)
const FLAGS = [["alias", "Aliases"], ["dup", "Duplicates"], ["unused", "Unused (no card in play names it)"],
  ["mentions", "Mentions another card"], ["mentioned", "Mentioned by another card"], ["edited", "Edited on the website"],
  ["unpublished", "Has unpublished edits"], ["banned", "Banned (constructed)"]];
const EDIT_FLAGS = new Set(["unpublished"]);              // listed in edit mode (or when in the address)
// the sidebar's Needs handling chips, flags= values too (flags.js): [value, chip, the active filter's words]
const HANDLING = [["flagged", "All", "Needs handling"], ...CARD_FLAGS.map(([k, l]) => [k, l, l])];
const flagName = f => FLAGS.find(x => x[0] === f)?.[1] ?? HANDLING.find(x => x[0] === f)?.[2];
const others = (ids, c) => { for (const id of ids || []) if (id !== c.id) return true; return false; };   // a card naming itself doesn't count
const STAT_COLORS = { hp: "#2fbf3a", def: "#3d63ff", atk: "#ff3b3b", spd: "#ffd21f" };   // the game's own stat colors
const sortOf = p => p.get("sort") || "name";

const urlPath = p => p.split("/").map(encodeURIComponent).join("/");
const BUILD = document.querySelector('meta[name="build"]')?.content || "";
const V = /^[0-9a-f]+$/.test(BUILD) ? `?v=${BUILD}` : "";            // cards.json's (index.html preloads it), else a file without its own
// the other data files' own stamps (build_site data_stamps): a deploy keeps the unchanged ones cached
const DATA_V = (() => { try { return JSON.parse(document.querySelector('meta[name="data"]')?.content || "{}"); } catch { return {}; } })();
const dataUrl = name => { const v = DATA_V[/^(details|versions)\//.exec(name)?.[0] || name]; return `data/${name}${/^[0-9a-f]+$/.test(v || "") ? `?v=${v}` : V}`; };
const img = (c, w) => G.thumb(S.data.thumbs, c, w);   // card images: 48 / 64 / 96 / 192 / 240 / 360 / 480 / 720 px wide (tag: their settings)
const thumbUrl = c => img(c, 360);
/** <img> attributes for a card image shown about `css` px wide: the browser picks 192, 240 or 360 px by screen density, 64 and 96 too at 64 px or less, 48 at 32 (coverH: grid.js; rows: style.css table.data .thumb 30x42) */
const imgAttrs = (c, css, coverH) => G.imgAttrs(S.data.thumbs, c, css, coverH);
const fullUrl = c => (c.png ? S.data.raw + urlPath(c.png) : "");
const DAY = dateFmt({ year: "numeric", month: "short", day: "numeric", timeZone: "UTC" });
const day = d => (d ? DAY(new Date(`${d}T12:00:00Z`)) : "");
const CREATED_TIP = { discord: "First posted on Discord", git: "First uploaded to the card repo", hand: "Creation date set by hand",
  "old repo": "Its first version in the old card repo, before this one", photo: "Made before 2020: a photo of the physical card shows it",
  "first repo": "Its first version in the first card repo (2022-23), before the old one",
  changelog: "Named in a balance-change list or update changelog on Discord, before its first picture",
  review: "Its creation date as given on the card timelines' review page" };
const createdText = c => (c.createdBefore ? `before ${c.createdBefore}` : day(c.created));
const createdTip = c => (CREATED_TIP[c.createdFrom] || "Created") + (c.createdWas ? ` (the card timelines moved it from ${day(c.createdWas)})` : "");
const isStatus = c => c.type === "debuff" || c.type === "buff";
const LOST_TIP = { joke: "A joke card", played: "Played, then lost before the card repo", idea: "An idea, never played" };     // cards.json morgue lost (build_site history_morgue)
const cap = s => (s ? s[0].toUpperCase() + s.slice(1) : "");             // item types read "Support", as in the rulebook
const kindOf = c => (isStatus(c) ? "status" : c.type);
const cardOf = id => S.byId.get(id) || S.morgueById.get(id);              // a Morgue card opens too, never in a live list
const shareUrl = id => `${ROOT}c/${encodeURIComponent(id)}/`;
const userUrl = login => `${ROOT}u/${encodeURIComponent(login)}/`;
const deckUrl = d => `${ROOT}d/#/deck/${D.encode(d)}`;
const iconFor = name => S.icons[norm(name)];
const iconImg = (name, cls = "tok", px = 0) => G.iconImg(S.icons, name, cls, px);
const psdBadges = c => [
  c.refused ? `<span class="fact refused" data-tip="The last try to regenerate the card image was refused; change the edit or the PSD">Image update refused: ${esc(c.refused)}</span>`
    : c.pending?.length ? `<span class="fact pending" data-tip="${PSD_TIP}">PSD pending: ${esc(pendingList(c))}</span>` : "",
  c.siteOnly?.length ? `<span class="fact" data-tip="${esc(`Website only: ${c.siteOnly.map(f => FIELD_LABEL[f] || f).join(", ")}. The card image keeps its printed value`)}">Website only</span>` : "",
  c.reparsePending ? `<span class="fact" data-tip="The PSD changed since the card data was built; the next card sync reads it">Re-parse pending</span>` : "",
  c.baked && !c.refused ? `<span class="fact" data-tip="The bot regenerated the card image from the edit; its notes say what it drew best-effort">Image baked: ${esc(c.baked)}</span>` : "",
  c.partFlags ? `<span class="fact${c.partFlags.skipped ? " refused" : ""}" data-tip="The last bake, per text layer: a layer changed in Photoshop since the edit is skipped (redo it in Edit)">Text boxes: ${esc(Object.entries(c.partFlags).map(([k, n]) => `${n} ${k}`).join(", "))}</span>` : "",
  c.moved ? `<span class="fact" data-tip="A stars edit moved the card into its stars folder">moved to ${esc(c.moved.replace(/\/$/, "").split("/").pop())}</span>` : "",
].join("");
/** card text (an ability, a note) as the site draws it: icons, badges, links and the palette's words (textcolor.js wordColors) */
const cardText = (t, terms = true) => S.renderer.render(t, { colors: wordColors(t, S.palette), terms });
// beside PSD chips and parser notes: opens the card with Details open
const detailsLink = c => (c.details ? `<a class="fact details-link" href="#/card/${c.id}?details" data-tip="Open the card with its PSD details">Details</a>` : "");   // a plain link: Ctrl-click opens a tab
const psdChips = c => { const b = psdBadges(c); return b && b + detailsLink(c); };

// ---- boot ------------------------------------------------------------------------------------------
async function getJson(name, init) {
  const r = await fetch(dataUrl(name), init);
  if (!r.ok) throw Object.assign(new Error(`${name}: HTTP ${r.status}`), { http: r.status });
  return r.json();
}
/** cards.json's cards: build_site columns() back to rows, keys in the file's order; rows as they are */
function rowsOf(d) {
  if (Array.isArray(d)) return d;
  const rows = Array.from({ length: d.n }, () => ({}));
  for (const [k, vs] of Object.entries(d.cols)) vs.forEach((v, i) => { if (v !== null) rows[i][k] = v; });
  return rows;
}
/** a failed load in plain words: offline (then: what happens next), else only an HTTP error's status (a failed import's
 *  TypeError is also a deploy's removed chunk, so not "no connection") */
const failText = (what, e, then = " It will try again when you're back online.") =>
  (navigator.onLine === false ? `Couldn't load ${what}: no connection.${then}` : `Couldn't load ${what}${e?.http ? ` (${e.message})` : ""}.`);
const failBox = (what, e) => `<div class="empty load-error">${esc(failText(what, e))} <a href="javascript:location.reload()">Reload</a></div>`;
// loaded on demand: the rulebook (data/rules.json: its chapters' text and its pictures' sizes; rulebook.js draws them), and
// older versions of card text
let historyP = null, RB = null, bookP = null;
const loadBook = () => (bookP ||= Promise.all([getJson("rules.json"), (early("rulebook.js"), import("./rulebook.js")), sheet("rulebook")]).then(([d, m]) => {
  RB = m; S.book = { images: d.images, built: d.chapters, cover: d.cover || [] };
  bookChapters();
}).catch(e => { bookP = null; throw e; }));
const loadHistory = () => (historyP ||= getJson("history.json").then(h => {
  for (const c of S.cards) if (h[c.id]) { c.history = h[c.id]; delete c.historyShas; }   // over a versions file's (the same rows)
  S.history = h;
}).catch(e => { historyP = null; throw e; }));
const COPIES = "https://raw.githubusercontent.com";       // the older versions' copies' host (versionCopy)
const preconnect = href => document.querySelector(`link[rel="preconnect"][href="${href}"]`)
  || document.head.append(Object.assign(document.createElement("link"), { rel: "preconnect", href }));
// Image versions: data/versions/<id>.json, one card's part of the versions (build_site version_files), merged into
// S.versions (its commits' indexes moved past those in); with it the copies' host is connected, so a pick skips TLS setup.
// It also holds the card's texts (c.history, its own shas) and Balance row (S.cardBal: analytics.json's shape cut to the
// card), so its dialog needs neither history.json nor analytics.json (build_site card_sections)
const versionsP = new Map(), versionsDone = new Set();
const versionsIn = c => versionsDone.has(c.id);
const loadVersions = c => versionsP.get(c.id) || versionsP.set(c.id, (preconnect(COPIES), getJson(`versions/${encodeURIComponent(c.id)}.json`)).then(d => {
  const A = S.versions ||= { repo: d.repo, visible: d.visible, hb: d.hb, commits: [], cards: {}, minor: {}, early: {} };
  const off = A.commits.length;
  A.commits.push(...d.commits);
  for (const [id, rows] of Object.entries(d.cards || {})) A.cards[id] = rows.map(([ci, ...rest]) => [ci + off, ...rest]);
  Object.assign(A.minor, d.minor); Object.assign(A.early, d.early); versionsDone.add(c.id);
  if (d.texts && !c.history) { c.history = d.texts; c.historyShas = d.shas || []; }
  if (d.bal) S.cardBal.set(c.id, { cards: { [c.id]: d.bal.card }, cohorts: d.bal.cohorts, minCohort: d.bal.minCohort, commits: d.bal.commits });
}).catch(e => { versionsP.delete(c.id); throw e; })).get(c.id);
// loaded on first use (esbuild chunks; without esbuild, the modules): charts.js (stats.js, balance.js, insights.js) for the Stats
// page and the grid filters its charts link to; balance.js alone for the cards' Balance blocks; profile.js for the People tab
// and person pages.
// early(): a module's chunks all at once (index.html's meta chunks, build_site.py bundle), so the first open is one round trip
const CHUNKS = (() => { try { return JSON.parse(document.querySelector('meta[name="chunks"]')?.content || "{}"); } catch { return {}; } })();
const early = name => { for (const href of CHUNKS[name] || []) if (!document.querySelector(`link[href="${href}"]`)) document.head.append(Object.assign(document.createElement("link"), { rel: "modulepreload", href })); };
// the rulebook's and the editor's styles: sheets of their own (build_site split_css), each in before what draws with it
// (loadBook, loadEditor); none listed (an unsplit build): style.css holds them
const SHEETS = (() => { try { return JSON.parse(document.querySelector('meta[name="sheets"]')?.content || "{}"); } catch { return {}; } })();
const sheetP = {};
const sheet = name => (sheetP[name] ||= !SHEETS[name] ? Promise.resolve() : new Promise((ok, fail) => {
  const l = Object.assign(document.createElement("link"), { rel: "stylesheet", href: SHEETS[name] });
  l.onload = ok;
  l.onerror = () => { l.remove(); delete sheetP[name]; fail(new Error(`${name}.css`)); };   // a later load tries again
  document.head.append(l);
}));
let St = null, chartsP = null, Pf = null, profileP = null, Bal = null, balP = null;
const loadCharts = () => (chartsP ||= (early("charts.js"), import("./charts.js")).then(m => { St = m; Bal = m.balance; }).catch(e => { chartsP = null; throw e; }));
const loadBalance = () => (Bal ? Promise.resolve() : balP ||= (early("balance.js"), import("./balance.js")).then(m => { Bal = m; }).catch(e => { balP = null; throw e; }));   // or charts.js's
const loadProfile = () => (profileP ||= (early("profile.js"), import("./profile.js")).then(m => { Pf = m; }).catch(e => { profileP = null; throw e; }));
// balance analytics (data/analytics.json, with balance.js: S.analytics set means Bal is in): the Stats page's Balance section,
// the cards' Balance blocks and the grid's bal, cohort, month and change filters. low: analyticsSoon's prefetch (low
// priority; aheadDrop cancels it until a real use takes it over)
let analyticsP = null, ahead = null, soon = false, soonFor = null;
const loadAnalytics = (low = false) => {
  if (!low) ahead = null;
  if (analyticsP) return analyticsP;
  if (low) ahead = new AbortController();
  const p = analyticsP = Promise.all([getJson("analytics.json", low ? { priority: "low", signal: ahead.signal } : undefined), loadBalance()])
    .then(([d]) => { S.analytics = d; ahead = null; }).catch(e => { if (analyticsP === p) analyticsP = null; throw e; });
  return p;
};
// Stats right after a card's Balance (the dialog reads its own file): analytics.json once that dialog's pictures near the
// screen (and a compare's) are in and the page is idle; cancelled when another card or page opens first, or when a
// version's pictures start loading in the dialog (aheadHold: then it waits for them), so it never slows them
function analyticsSoon(id) {
  if (soon || S.analytics || analyticsP || navigator.connection?.saveData) return;
  soon = true; soonFor = id;
  const here = () => !modal.hidden && parseHash().arg === id;
  const shown = () => new Promise(res => {                // pictures on screen or in the compare still loading (a strip's clipped ones are not)
    const ims = $$("img", modal), io = new IntersectionObserver(es => { io.disconnect(); res(es.filter(e => !e.target.complete && (e.isIntersecting || e.target.closest("#ver-compare") && e.target.loading !== "lazy")).map(e => e.target)); }, { root: modal });
    if (!ims.length) res([]); else for (const i of ims) io.observe(i);
  });
  const loaded = i => new Promise(r => { i.addEventListener("load", r, { once: true }); i.addEventListener("error", r, { once: true }); });
  const tick = (idle = false) => shown().then(wait => {   // idle: looked again once idle, so a picture asked for meanwhile goes first
    if (!here() || S.analytics) { soon = false; return; }
    if (wait.length) { Promise.race([Promise.all(wait.map(loaded)), new Promise(r => setTimeout(r, 1000))]).then(() => tick()); return; }
    if (!idle) { (window.requestIdleCallback || (f => setTimeout(f, 0)))(() => tick(true), { timeout: 2000 }); return; }
    loadAnalytics(true).catch(e => { if (e?.name !== "AbortError") soon = false; });   // a cancel resets soon itself
  });
  tick();
}
const aheadDrop = () => { if (!ahead) return; ahead.abort(); ahead = null; analyticsP = null; soon = false; };
const aheadHold = id => { if (ahead && soonFor === id && $$("#ver-compare img", modal).some(i => !i.complete && i.loading !== "lazy")) { aheadDrop(); analyticsSoon(id); } };
// the Changes page's Changelog, Archive and Database edits tabs, each its own file (NEEDS; build_site changelog_files), with
// their renderers (changelog.js, loaded on first use beside the file): S.changelog[file] set means CL is in
const changelogP = {};
let CL = null;
const loadChangelog = file => (changelogP[file] ||= Promise.all([getJson(file), (early("changelog.js"), import("./changelog.js"))])
  .then(([d, m]) => { CL = m; m.useNames(id => S.byId.get(id)?.name); S.changelog[file] = d; }).catch(e => { delete changelogP[file]; throw e; }));
let usersP = null, contribP = null;                     // profiles (data/users.json) and contributions (data/contributions.json): the People tab and person pages
const loadUsers = () => (usersP ||= getJson("users.json").then(d => { S.users = d.users || []; S.userBy = new Map(S.users.map(p => [p.login.toLowerCase(), p])); return S.userBy; }).catch(e => { usersP = null; throw e; }));
const loadContrib = () => (contribP ||= Promise.all([getJson("contributions.json"), loadProfile()]).then(([d]) => { S.contrib = d; S.titles = Pf.titlesOf(d.people || []); }).catch(e => { contribP = null; throw e; }));
// published decks (data/decks.json, with decks.js: loaded on first use): the deck browser, deck pages and the person pages'
// Decks panel. A failed decks.json leaves an empty set with the reason (the browser says so; person pages just show no
// decks) instead of breaking the page; a failed decks.js rejects (S.decksData set means decks.js is in).
let decksP = null, decks = null;
const loadDecks = () => (decksP ||= Promise.all([getJson("decks.json").catch(e => ({ failed: e })), (early("decks.js"), import("./decks.js"))]).then(([d, m]) => {
  decks = m;
  if (d.failed) throw d.failed;
  S.decksData = decks.normalizeData(d, S.byId);
}).catch(e => { decksP = null; if (!decks) throw e; S.decksData = { generated: "", decks: [], private: [], error: failText("the published decks", e) }; }));
// the deck builder's card picker (pick.js): asked for when the deck builder draws
let pickP = null, Pick = null;
let termsP = null, Tp = null;
const loadTerms = () => (termsP ||= Promise.all([loadBook(), (early("termspage.js"), import("./termspage.js"))]).then(([, m]) => { Tp = m; }).catch(e => { termsP = null; throw e; }));
const loadPick = () => (pickP ||= (early("pick.js"), import("./pick.js")).then(m => { Pick = m; }).catch(e => { pickP = null; throw e; }));
// the Details dropdown on a card page: data/details/<id>.json, fetched on first open and kept for the session
const detailsP = new Map();
const loadDetails = c => detailsP.get(c.id) || detailsP.set(c.id, getJson(`details/${encodeURIComponent(c.id)}.json`).catch(e => { detailsP.delete(c.id); throw e; })).get(c.id);
// the Font filter: each card's fonts as its Details panel lists them (data/cardfonts.json: a name table, index lists per
// card id), loaded on the filter's first use or for a font= / xfont= link
let fontsP = null;
const loadFonts = () => (fontsP ||= getJson("cardfonts.json").then(d => { const names = d.fonts || [];
  S.fontUse = new Map(Object.entries(d.cards || {}).map(([id, ix]) => [id, ix.map(i => names[i]).filter(Boolean)])); }).catch(e => { fontsP = null; throw e; }));
const fontsOf = c => S.fontUse?.get(c.id) || [];
const needsFonts = p => p.has("font") || p.has("xfont");
// the name list under a data-suggest field (tokens.js): the Font box for everyone, the editor's name fields in edit mode
const tokenApi = { vocab: () => [], icon: (t, o) => S.renderer?.icon(t, o) ?? null,
  names: el => (el.dataset.suggest === "font" ? fontEntries() : editor.names?.(el.dataset.suggest, el) || []) };
let tokensMod = null, tokensP = null;
const useTokens = m => { if (!tokensMod) { tokensMod = m; m.install(tokenApi); } return m; };   // once: the editor imports the same module
const loadTokens = () => (tokensP ||= (early("tokens.js"), import("./tokens.js")).then(useTokens).catch(e => { tokensP = null; throw e; }));
// the Font box's suggestions: the fonts used by the cards the other filters leave (the Font filter's own picks and
// exclusions set aside); picked and excluded ones marked (picking an excluded one moves it back in)
function fontEntries() {
  if (!S.fontUse) return [];
  const n = new Map(), p = parseHash().params, on = new Set(vals(p, "font")), off = new Set(vals(p, "xfont"));
  for (const c of filterCards(without(p, "font", "xfont"))) for (const f of new Set(fontsOf(c))) n.set(f, (n.get(f) || 0) + 1);
  return [...n].map(([value, k]) => ({ value, n: k, note: `${k} card${k === 1 ? "" : "s"}${on.has(value) ? ", picked" : off.has(value) ? ", excluded" : ""}` }));
}
function whenLoaded(promise, what, rerender) {
  promise.then(rerender, e => { view.innerHTML = failBox(what, e); });
}

async function init() {
  try {
    S.data = await getJson("cards.json");
  } catch (e) {
    modal.hidden = true;                                  // a card page's picture (build_site card_frame)
    view.innerHTML = failBox("card data", e);
    return;
  }
  S.all = S.data.cards = rowsOf(S.data.cards); S.icons = S.data.icons;
  S.statuses = statusNames(S.all);                        // status words keep the chart's colour on the card image (textcolor.js)
  S.palette = S.data.palette;                             // the site's word colours (textcolor.js wordColors)
  S.statusFills = Object.fromEntries(Object.entries(S.palette?.statuses || {}).map(([n, c]) => [n.toLowerCase(), c]));   // as the bake prints them (the mock-up's): the chart's, else the swatch
  setTagMeanings(S.data.tagMeanings);                     // the Timing Tags chapter's meanings: every badge's tooltip
  setHeavy(S.data.heavy);                                 // commits too big for GitHub's page: commit links go to the card's history
  for (const c of S.all) S.byId.set(c.id, c);
  S.morgue = S.data.morgue;
  for (const c of S.morgue) S.morgueById.set(c.id, c);
  for (const [old, id] of Object.entries(S.data.moved || {})) if (!S.byId.has(old) && S.byId.has(id)) S.byId.set(old, S.byId.get(id));   // a renamed card's old id: links, picks, share codes
  if (editorP) await editorP.catch(() => {});
  if (editor !== IDLE) { addEditFields(); editor.init(); previews.init(); }  // applies staged edits, then derive()
  else derive(true);
  S.ready = true;
  S.decks = D.loadDecks().map(d => D.canon(d, S.byId));
  updateDeckCount();
  updatePeopleCount();
  window.addEventListener("hashchange", route);
  window.addEventListener("popstate", route);
  addEventListener("storage", e => { if (e.key !== "decks" && e.key !== "activeDeck") return; S.decks = D.loadDecks().map(d => D.canon(d, S.byId)); updateDeckCount(); refresh(); });   // another tab's hands: never saved over, never shown stale
  renderAccount();
  const typed = qInput.value;                            // typed before the scripts ran (route() clears an unfocused box)
  const at = takeAt();                                   // a reload: the reader's place
  S.placing = !!at && !at.m;                             // until settle() ends: every Stats chart drawn (renderStatsView)
  if (at?.list && parseHash().name === "card") S.listHash = at.list;   // the list under its card dialog
  readPage();                                            // tint()'s colour, while only the shell is drawn
  route();
  if (typed.trim() && typed !== (parseHash().params.get("q") || "")) { qInput.value = typed; runSearch(); }
  restoreAt(at);
}

// everything computed from the cards; re-run after an edit. boot: the cards as cards.json has them (its mentions hold)
function derive(boot = false) {
  S.rev++;
  for (const c of S.all) { c.parsed = c.parsed !== false; delete c._banned; delete c._unused; delete c._unusedBy; delete c._hay; delete c._sq; }   // _hay, _sq: search.js haystack, made again from edited text
  S.cards = S.all.filter(c => !c.hidden || S.showHidden);
  setImmunities(S.cards, S.morgue);
  // stats can pass 10 (Sonic's speed is 20)
  S.statMax = Object.fromEntries(["hp", "def", "atk", "spd"].map(k => [k, Math.max(10, ...S.cards.map(c => c[k] ?? 0))]));
  S.banned = new Map();
  for (const g of S.data.banlist.groups) for (const e of g.entries) {
    if (!e.id) continue;
    S.banned.set(e.id, e.reason || "banned");
    const c = S.byId.get(e.id); if (c) c._banned = e.reason || "banned";
  }
  for (const c of S.all) if (c.dup && S.banned.has(c.dup) && !S.banned.has(c.id)) { S.banned.set(c.id, S.banned.get(c.dup)); c._banned = S.banned.get(c.dup); }   // a duplicate picture: its card's ban
  S.terms ||= S.data.terms || {};                        // with the batch's: edit.js preview
  setTerms(S.terms);
  S.renderer = makeRenderer({ cards: S.cards, icons: S.icons, variants: S.data.iconVariants, terms: S.terms });
  S.mentions = new Map(); S.mentionedBy = new Map();
  const built = boot && !S.showHidden && S.data.mentions?.length === S.all.length && S.data.mentions;   // build_site mention_lists
  const at = built && new Map(S.all.map((c, i) => [c, i]));
  for (const c of S.cards) {
    const m = built ? new Set((built[at.get(c)] || []).map(i => S.all[i].id)) : S.renderer.mentions(c.ability);
    S.mentions.set(c.id, m);
    if (c.dup) continue;                                   // a duplicate counts once
    for (const id of m) { if (!S.mentionedBy.has(id)) S.mentionedBy.set(id, new Set()); S.mentionedBy.get(id).add(c.id); }
  }
  // Unused: an Auxiliary card no chain of mentions reaches from a card played on its own (creatures, items, field cards,
  // N.M.E. items): named by no other card, or only by Unused ones (Z.O.M.G. -> Rainbow Bloon -> Black Bloon)
  const reached = new Set(), todo = S.cards.filter(c => !c.dup && !AUX_KINDS.includes(c.type)).map(c => c.id);
  while (todo.length) for (const id of S.mentions.get(todo.pop()) || []) if (!reached.has(id)) { reached.add(id); todo.push(id); }
  for (const c of S.cards) if (AUX_KINDS.includes(c.type) && !c.dup && !reached.has(c.id)) {
    c._unused = true;
    c._unusedBy = [...(S.mentionedBy.get(c.id) || [])].filter(id => id !== c.id).map(id => S.byId.get(id)?.name).filter(Boolean);
  }
}
const currentCard = () => (parseHash().name === "card" && !modal.hidden ? parseHash().arg : "");
const goCard = id => { if (parseHash().name === "card" && parseHash().arg === id) openCard(id); else location.hash = `#/card/${id}`; };
const goUser = login => { const r = parseHash(); if (r.name === "u" && !r.edit && r.arg.toLowerCase() === login.toLowerCase()) { closeModal(); renderView(r, hashOf(r)); } else location.hash = `#/u/${encodeURIComponent(login)}`; };
const goEdit = login => { const r = parseHash(); if (r.name === "u" && r.edit && r.arg.toLowerCase() === login.toLowerCase()) renderView(r, hashOf(r)); else location.hash = `#/u/${encodeURIComponent(login)}/edit`; };
function rerender() {
  const onCard = parseHash().name === "card", base = onCard ? S.listHash : location.hash || hashOf(parseHash());
  if (S.renderedHash || !$(".detail", modal)) renderView(parseHash(base), base);   // a card from a link: the grid once its dialog is gone
  if (onCard && $(".detail", modal)) openCard(parseHash().arg);       // dialogs stay open
}
// ---- edit mode, loaded on first use (editing.js): a sign-in, an Edit button, or at boot when this browser keeps a sign-in, a
// staged or just-published edit, Show hidden or a card preview (edit.js K, login.js SEALED, preview.js KEY). Until then
// `editor` is IDLE: nobody signed in, nothing staged.
const IDLE = { me: null, leave() {}, deckOf: () => null, pendingDecks: () => new Map(), profileOf: () => null,
  pendingProfiles: () => new Map() };
let editor = IDLE, previews = null, inline = null, tray = null, editorP = null;
const editing = () => !!editor.me;                      // edit mode = signed in: the card dialog and the grid edit in place
const kept = k => { try { return localStorage.getItem(k) || sessionStorage.getItem(k) || ""; } catch { return ""; } };
const pref = k => { try { return localStorage.getItem(k); } catch { return null; } };   // storage blocked: the defaults
const holds = s => { try { const v = JSON.parse(s); return !!v && Object.values(v).some(x => x && (typeof x !== "object" || Object.keys(x).length)); } catch { return !!s; } };
const wantsEditor = () => !!(kept(SEALED) || kept("edit-sent") || kept("edit-show-hidden")) || holds(kept("edit-stage")) || holds(kept("card-previews"));
function loadEditor(say = false) {                       // say: "Loading…" while it comes (a click)
  if (appReadOnly()) return Promise.reject(new Error("read-only"));
  const note = "Loading the editor…";
  if (!editorP && say) toast(note);
  return (editorP ||= Promise.all([(early("editing.js"), import("./editing.js")), getJson("editing.json"), sheet("editing")]).then(([M, f]) => {
    editFields = { cards: f, on: null };
    if (S.ready) addEditFields();
    const ed = startEditor(M);
    if (S.ready) { ed.init(); previews.init(); }          // else init() does
    if (toastEl.textContent === note) toastEl.hidden = true;
    return ed;
  }).catch(e => { editorP = null; toast(editorFailed(e)); throw e; }));
}
const editorFailed = e => failText("the editor", e, "") + (navigator.onLine === false ? "" : " Reload the page to try again.");
const withEditor = fn => loadEditor(true).then(fn, () => {});
// signed out, nothing kept (no editor at boot): Sign in and Edit show the sign-in form at once from its own chunk
// (signin.js) while the editor loads behind it; edit.js openHub then takes the form over as typed. Until then the mode
// buttons work here; a submit or Forgot password waits for the editor ("Loading…"; a failed load says so there).
const SIGNIN_NOTE = { "edit-hub": () => "", "edit-card": el => { const c = S.byId.get(el?.dataset?.id || currentCard()); return c ? `Sign in to edit ${c.name}.` : null; },
  "term-edit": el => (el?.dataset?.term ? `Sign in to edit ${el.dataset.term}.` : "Sign in to add a term.") };
let signinP = null, signin = null;                       // signin: the press waiting for the editor {name, el, dlg, held, on}
const isUp = d => !!d?.isConnected && !modal.hidden;
function signInFirst(name, el) {
  if (!S.ready || wantsEditor() || typeof SIGNIN_NOTE[name]?.(el) !== "string") return false;
  if (signin && (!signin.dlg || isUp(signin.dlg))) { if (!signin.dlg) Object.assign(signin, { name, el }); return true; }   // on its way
  const w = signin = { name, el, dlg: null, held: null, on: false };
  (signinP ||= (early("signin.js"), Promise.all([import("./signin.js"), sheet("editing").catch(() => {})]))).then(([M]) => {
    if (signin !== w || editor !== IDLE) return;         // the editor came first: openHub draws it
    const last = pref("edit-last-login") || "";          // as edit.js hubHtml
    showDialog(M.signInHtml({ note: SIGNIN_NOTE[w.name](w.el) ?? "", mode: last || S.data.passwords ? "password" : "token", last, repo: S.data.repo, logins: S.data.files.logins }));
    M.earlyForm(w.dlg = $(".dialog", modal), (status, run) => hold(w, status, run));
  }, () => { signinP = null; });                         // openHub draws it when the editor comes
  waitEditor(w);                                         // after: the form's requests go first
  return true;
}
function hold(w, status, run) {                          // pressed before edit.js wired the form: run once it has
  w.held = run;
  const s = $(status, w.dlg); if (s) s.textContent = "Loading…";
  if (!w.on) waitEditor(w);                              // after a failed load: once more
}
function waitEditor(w) {
  w.on = true;
  loadEditor().then(() => {
    w.on = false; if (signin === w) signin = null;
    if (w.dlg && !isUp(w.dlg)) return;                   // closed meanwhile: stays closed
    actions[w.name]?.(w.el);                             // edit.js openHub takes the form over
    if (isUp(w.dlg) && !w.dlg.hasAttribute("data-signin-early")) w.held?.();
  }, e => {
    w.on = false; w.held = null;
    if (isUp(w.dlg)) for (const s of $$("#signin-status, #signin-pw-status", w.dlg)) s.textContent = editorFailed(e);
    else if (signin === w) signin = null;
  });
}
// the fields only edit mode reads (data/editing.json, build_site EDITOR_FIELDS): onto the cards once, before any edit
let editFields = null;
function addEditFields() {
  if (!editFields || editFields.on === S.all) return;
  for (const [id, f] of Object.entries(editFields.cards || {})) { const c = S.byId.get(id); if (c) Object.assign(c, f); }
  editFields.on = S.all;
  anchorInks(S.all);                                      // the card's own colours (the mock-up's) follow an edit from the built text
}
function startEditor(M) {
  const ed = M.createEditor({
    S, KIND_LABEL, PSD_TIP, derive, rerender, goCard, currentCard, toast: m => toast(m), modal,
    closeModal: () => closeModal(), showDialog: h => showDialog(h),
    statBars: c => statBars(c), imageOf: (c, w) => img(c, w),   // the Edit dialog's viewer (edit.js: 720)
    iconFor: n => iconFor(n), render: (t, o) => S.renderer.render(t, o),
    users: () => loadUsers(), goUser, goEdit, onAuth: () => { renderAccount(); if (!editor.me) S.selected.clear(); previews.onAuth(); },
    // the profile page editor (#/u/<login>/edit) renders into the view and reuses the tiles, the kinds and the saved hands
    view, route: () => parseHash(), tile: (c, o) => tileHtml(c, { small: true, ...o }), kinds: KINDS, kindOf, savedDecks: () => S.decks,
    decks: () => loadDecks().then(() => deckList()),         // the published decks (with the pending ones): the publish dialog's "replaces"
    formOpened: x => previews.mountForm(x),                  // the Edit dialog's image previews
    previewCount: () => previews?.finished() ?? 0, trashPreviews: () => previews?.trashAll() ?? 0,   // the hub's Trash all previews
    loadDetails: c => loadDetails(c),                        // the parts editor's boxes (details/<id>.json)
    loadTerms: () => loadTerms(), book: () => ({ chapters: S.book.chapters, RB }),   // the term form's rulebook sections
    setParams: u => setParams(u),                            // Rename everywhere: a filter on the old name follows it
  });
  editor = ed;
  // image previews in edit mode (preview.js): the mock-up and the rendered dry-run bake, badges on the grid's tiles
  previews = M.createPreviews({ S, editor: ed, img, toast: m => toast(m), loadDetails: c => loadDetails(c), getJson: n => getJson(n),
    badges: () => { if (editing()) previews.mountTiles(view); } });
  // edit mode = signed in: the card dialog and the cards grid edit in place (inline.js), the form stays as "All fields"
  inline = M.inline; tray = M.tray;
  inline.install({ editor: ed, modal, selected: S.selected, goCard: id => goCard(id), rerender: () => rerender(), toast: m => toast(m) });
  tray.install({ view, editor: ed, selected: S.selected, drop: (ids, t) => inline.dropOn(ids, t), toast: m => toast(m), cards: () => S.all });   // the pinned boxes
  let vocab = null, vocabRev = -1;                         // the token picker's icons, the most used first (after each derive())
  const vocabOf = () => { if (vocabRev !== S.rev) { vocab = M.tokens.vocabulary(S.icons, S.all.map(c => c.ability)); vocabRev = S.rev; } return vocab; };
  tokenApi.vocab = () => (S.all ? vocabOf() : []);         // "[" or "(" in card text: suggestions; a name field: the known names (tokenApi)
  useTokens(M.tokens);
  M.palette.useSearch(M.palette.pickerSearch(M.tokens.suggest, () => (S.all ? vocabOf() : [])));    // the type palette ranks as the picker
  inline.extend({ hideTip, icons: () => S.icons, closePicker: M.tokens.dismiss });   // editors hide the tooltip and the list; the type palette's icons
  Object.assign(actions, ed.actions, tray.actions);
  renderAccount();
  return ed;
}
let selectAnchor = null;                                 // the last tile toggled: Shift-click selects from it
function toggleSelect(id, range) {
  if (range && selectAnchor) for (const x of inline.rangeIds(S.list.map(c => c.id), selectAnchor, id)) S.selected.add(x);
  else S.selected.has(id) ? S.selected.delete(id) : S.selected.add(id);
  selectAnchor = id;
  inline.reflect(view, S.selected);
}
// top right: "Sign in", or the login; both open the editor hub
function renderAccount() {
  const b = $("#account"), me = editor.me;
  if (!b) return;                                        // the desktop app (appReadOnly) has none
  b.textContent = me ? me.login : "Sign in";
  b.title = me ? `${me.login}: edit cards, your profile, sign out` : "Sign in to edit cards and make a profile";
}

// ---- routing ---------------------------------------------------------------------------------------
const STATIC_PAGES = { c: "card", u: "u" };                  // share pages without a hash: c/<id>/, u/<login>/, decks/<owner>/<slug>/
function parseHash(hash = location.hash) {
  const h = hash.replace(/^#\/?/, "");
  if (!h && location.href.startsWith(ROOT)) {
    const rest = location.href.slice(ROOT.length), m = rest.match(/^([cu])\/([^/?#]+)/);
    if (m) return { name: STATIC_PAGES[m[1]], arg: decodeURIComponent(m[2]), params: new URLSearchParams(m[1] === "u" ? location.search : "") };   // u/<login>/?stars=<kind>
    const k = rest.match(/^decks\/([^/?#]+)\/([^/?#]+)/);
    if (k) return { name: "decks", arg: `${decodeURIComponent(k[1])}/${decodeURIComponent(k[2])}`, params: new URLSearchParams() };
  }
  const [path, query = ""] = h.split("?");
  const parts = path.split("/").filter(Boolean).map(decodeURIComponent);
  if (parts[0] === "u" && parts.length === 3 && parts[2] === "edit") return { name: "u", arg: parts[1], edit: true, params: new URLSearchParams(query) };   // the profile editor
  return { name: parts[0] || "cards", arg: parts.slice(1).join("/"), params: new URLSearchParams(query) };
}
const hashOf = r => `#/${r.name}${r.arg ? `/${r.arg.split("/").map(encodeURIComponent).join("/")}` : ""}${r.edit ? "/edit" : ""}${r.name === "u" && !r.edit ? personQuery(r.params) : ""}`;     // the route's hash when the address bar has none
const personQuery = p => (p?.get("stars") ? `?stars=${encodeURIComponent(p.get("stars"))}` : "");   // a person page's view state: the Star levels' kind
// a published public deck (its share page exists): the entry, else null
const staticDeck = arg => { const [o, ...rest] = String(arg || "").split("/"), s = rest.join("/"); const d = S.decksData?.decks.find(x => x.slug === s && x.owner.toLowerCase() === o.toLowerCase()); return d && !editor.deckOf(o, s) ? d : null; };
// address bar shows the shareable URL: c/<id>/ for cards, u/<login>/ for profiles, decks/<owner>/<slug>/ for published decks, d/#/deck/… for shared hands;
// the profile editor stays a hash route
function syncUrl(r, dlg = null) {
  const sd = r.name === "decks" && r.arg ? staticDeck(r.arg) : null;
  const want = r.name === "card" ? shareUrl(r.arg) : r.name === "u" && r.arg && !r.edit ? userUrl(r.arg) + personQuery(r.params) : sd ? deckPageUrl(sd.owner, sd.slug)
    : r.name === "decks" && r.arg && !location.hash ? location.href                  // a deck's static path before decks.json is loaded (or a private, staged or missing deck): stay, never the bare root
    : `${ROOT}${r.name === "deck" && r.arg ? "d/" : ""}${location.hash}`;
  if (location.href !== want || !history.state?.drawn || dlg) history.replaceState({ ...history.state, ...dlg, drawn: true }, "", want);   // drawn: Back or Forward to it restores its scroll; dlg: a card's entry (one call: Safari allows 100 per 10 s)
}
let popped = null;                                       // a hash navigation fires popstate, then hashchange: route once
const DOC = Math.random().toString(36).slice(2);         // this page load: the card entries it pushed (a reload starts afresh)
const NAV = window.navigation;                           // none (an older browser): close counts the entries back
let dlgFrom = null, dlgBack = 0, backing = false;        // the card entry's view (its history key, 1 without NAV; -1: none), entries back to it; close's Back under way
function route(e) {
  backing = false;
  if (e?.type === "hashchange") { const dup = e.newURL === popped; popped = null; if (dup) return; }
  else if (e?.type === "popstate") popped = location.href;
  S.restoring = e?.type === "popstate" && !!history.state?.drawn;   // Back or Forward: the browser restores the scroll after this, so no chunks
  queueMicrotask(() => { S.restoring = false; });
  const r = parseHash(), fresh = !history.state?.drawn;
  if (r.name === "card" && S.data?.moved?.[r.arg] && S.byId.has(r.arg)) r.arg = S.byId.get(r.arg).id;   // a renamed card: its new page
  syncUrl(r, r.name === "card" && fresh && S.renderedHash && dlgFrom !== -1 ? { from: dlgFrom || (NAV ? NAV.entries()[NAV.currentEntry?.index - 1]?.key : 1), back: dlgBack + 1, doc: DOC } : null);   // opened over a view: close goes Back to it
  dlgFrom = r.name !== "card" ? null : history.state?.doc === DOC && history.state.from || -1;   // -1: a card close can't go Back from (a link, a reload)
  dlgBack = dlgFrom && dlgFrom !== -1 ? history.state.back || 0 : 0;
  hideTip();
  if (r.name === "card") {
    if (!S.renderedHash && !cardOf(r.arg)) renderView(parseHash(S.listHash), S.listHash);   // a dead link: the grid, then the toast
    else if (!S.renderedHash) {                          // from a link: the grid (and its pictures) when the dialog closes
      if (!S.byId.has(r.arg)) S.listHash = "#/cards?morgue=1";                       // a Morgue card's: the Morgue's
      S.list = listOf(parseHash(S.listHash).params); view.replaceChildren();
      markTab("cards"); if (pageH1) pageH1.textContent = pageName({ name: "cards" });
    }
    if (r.arg !== soonFor) aheadDrop();                // another card: its loads first
    openCard(r.arg, r.params.has("details"));
    return;
  }
  const hash = location.hash || hashOf(r);
  if (hash === S.renderedHash && !modal.hidden && viewSig() === S.viewSig && !$(".loading, .load-error", view)) { closeModal(); setTitle(r); turnPlace.closed(); return; }   // nothing changed (and nothing still loading or failed): the view under it stays
  const was = S.renderedHash ? parseHash(S.renderedHash) : null, q = p => p.get("q") || "";
  if (r.name === "rules" && r.arg !== "print" && was?.name === "rules" && was.arg !== "print" && q(was.params) === q(r.params) && viewSig() === S.viewSig
    && view.firstElementChild?.matches(".rules") && !$(".loading", view) && (!r.arg || S.book.chapters.some(c => c.id === r.arg.split("/")[0]))) {
    closeModal(); setTitle(r);   // another chapter of the book drawn: scroll, no redraw (an old numbered id: renderRules)
    view.classList.add("rb-all");                        // every chapter drawn first, so the scroll lands (style.css)
    const [ch, sec] = r.arg.split("/");
    if (ch && !q(r.params) && rulesAt !== location.hash) document.getElementById(sec ? `${ch}--${sec}` : ch)?.scrollIntoView();   // Back/Forward too: a contents link's smooth scroll may still run
    rulesAt = S.renderedHash = S.listHash = hash;
    return;
  }
  if (!S.restoring && was && was.name !== r.name) S.toTop = true;   // another section opens at its top
  if (r.name !== "stats") aheadDrop();
  closeModal();
  renderView(r, hash);
  if (listAt) { const g = listAt; listAt = null; if (hash === g.list) settle(g); }   // a reloaded card dialog's first close (Back too): the list's place
}
// the control the keyboard has focus on (not a mouse's or a tap's) keeps it when its page is drawn again: its new copy has the
// same tag and data-* (a tip's text aside); a chip gone from the active filters' row: the first one left
function keepFocus() {
  const at = document.activeElement, { action } = at?.dataset || {};
  if (!action || !modal.hidden || !view.contains(at) || !at.matches(":focus-visible")) return null;
  const id = el => el.tagName + JSON.stringify({ ...el.dataset, tip: "" }), was = id(at), chip = at.closest(".active-filters");
  return () => { if (document.activeElement === document.body)
    ($$(`[data-action="${action}"]`, view).find(el => id(el) === was) || (chip && $(".active-filters .chip", view)))?.focus({ preventScroll: true }); };
}
function renderView(r, hash) {
  if (sealing) inertNow();                               // a pending seal's inert now: a drawn view's focus lands (focus back still after the paint)
  const refocus = parseHash(S.renderedHash || "").name === r.name ? keepFocus() : null;   // another section: none
  S.renderedHash = hash; S.listHash = hash;
  if (r.name !== "cards") { S.selected.clear(); S.selecting = false; if (srStatus) srStatus.textContent = ""; }   // a count again later: spoken again
  if (!(r.name === "u" && r.edit)) editor.leave();
  markTab({ compare: "cards", u: "users", decks: "deck", terms: "rules" }[r.name] || r.name);
  if (r.name !== "cards" && qInput.value && document.activeElement !== qInput) qInput.value = "";
  const views = { cards: renderCards, rules: renderRules, deck: renderDeck, stats: renderStatsView, changes: renderChanges, compare: renderCompare, users: renderUsers, u: renderUser, decks: renderDecks, terms: renderTerms };
  if (S.toTop) { S.toTop = false; scrollTo(0, 0); }       // before the view draws: it draws for the top
  (views[r.name] || renderCards)(r);
  refocus?.();
  setTitle(r); tint();
  S.viewSig = viewSig();
  turnPlace.soon();
}
// the section's tab: marked, and aria-current on it alone; a new one out of the phone's scrolled strip: centred in it
// (scrollLeft: the page never moves)
let markedTab = "";
const markTab = tab => {
  $$(".tabs a").forEach(a => { const on = a.dataset.tab === tab; a.classList.toggle("active", on); if (on) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
  if (tab === markedTab) return;
  markedTab = tab;
  requestAnimationFrame(() => {                          // after the view draws: one layout
    const a = $(".tabs a.active"), nav = a?.parentElement;
    if (!a || nav.scrollWidth <= nav.clientWidth) return;
    const n = nav.getBoundingClientRect(), r = a.getBoundingClientRect();
    if (r.left < n.left || r.right > n.right) nav.scrollLeft += r.left - n.left - (n.width - r.width) / 2;
  });
};
function pageName(r) {
  const titles = { cards: "Cards", rules: "Rulebook", deck: "Deck builder", stats: "Stats", changes: "Changes", compare: "Compare", users: "People", u: r.edit ? "Edit profile" : r.arg || "People",
    decks: r.arg ? S.deckTitle || "Deck" : "Published decks", terms: "Terms" };
  return titles[r.name] || "Cards";
}
const titleOf = r => `${pageName(r)} · Impossibility Simulator`;
function setTitle(r) { S.title = document.title = titleOf(r); if (pageH1) pageH1.textContent = pageName(r); }   // the page's h1 (screen readers)
// the browser bar's colour: the page's (a card page keeps its card's until the view first draws). --page is read once
// per theme, before a view draws (read after one, it restyles the whole view at once)
let tinted = "";
const pageColor = {};
const readPage = () => { const t = document.documentElement.dataset.theme; pageColor[t] ??= getComputedStyle(document.documentElement).getPropertyValue("--page").trim(); return pageColor[t]; };
function tint() {
  const t = document.documentElement.dataset.theme;
  if (t === tinted) return;
  tinted = t;
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", readPage());
}
// what a card dialog can change under it (edits, hands, the comparison, sign-in, the theme): a dialog closes without a redraw while this holds
function viewSig() { return `${S.rev}|${S.compare.join(",")}|${JSON.stringify(S.decks)}|${editor.me?.login || ""}|${document.documentElement.dataset.theme}`; }
function setParams(updates) {
  const r = parseHash();
  const p = r.params;
  for (const [k, v] of Object.entries(updates)) {
    if (MULTI.has(k)) { p.delete(k); for (const x of [].concat(v ?? [])) if (x) p.append(k, x); continue; }   // cf=a&cf=b: one param each
    (v === "" || v == null || (Array.isArray(v) && !v.length)) ? p.delete(k) : p.set(k, Array.isArray(v) ? v.join(",") : v);
  }
  const hash = `#/${r.name === "card" ? "cards" : r.name}${r.arg ? "/" + r.arg : ""}${p.toString() ? "?" + p : ""}`;
  const was = r.name === "cards" && S.list;
  history.replaceState(history.state, "", hash); renderView(parseHash(), hash); toResults(was);
}
// another list (search, filters, sort) drawn while scrolled into the old one: its top under the bar (the scroll had clamped)
function toResults(was) {
  if (!was || (was.length === S.list.length && was.every((c, i) => c === S.list[i]))) return;
  const top = $(".browse > section", view)?.getBoundingClientRect().top, bar = Math.max(0, $("header.top")?.getBoundingClientRect().bottom || 0);   // unpinned (short windows): 0
  if (top < bar) scrollBy(0, top - bar);
}

// ---- cards (browse) --------------------------------------------------------------------------------
const csv = (p, k) => (p.get(k) ? p.get(k).split(",").filter(Boolean) : []);
const MULTI = new Set([...CF.MULTI, "font", "xfont"]);                   // repeated params, one value each (names may hold commas)
const vals = (p, k) => (MULTI.has(k) ? CF.vals(p, k) : csv(p, k));       // cf, xcf, font, xfont
const without = (p, ...ks) => { const q = new URLSearchParams(p); for (const k of ks) q.delete(k); return q; };
function rangeOf(p, k) { const v = p.get(k); if (!v) return null; const [lo, hi] = v.split("-").map(Number); return [isNaN(lo) ? 0 : lo, isNaN(hi) ? 99 : hi]; }
// edited on the website: an editor's fields (changes.fieldEditors), never a _by AutoCroissant entry (the 2026-10-22
// migration's, the moved stat exclusions) nor the migration's fields in an editor's entry (botEdited)
const webEdited = c => changes.fieldEditors(c).length > 0;
function filterCards(p, { facets = true } = {}) {
  const from = p.get("morgue") ? S.morgue : S.cards, pred = compile(p.get("q") || "", from);   // the Morgue: its cards alone
  let list = pred ? from.filter(pred) : from.slice();
  if (!facets) return list;
  const kinds = csv(p, "kind"), st = csv(p, "stars").map(Number), subs = csv(p, "sub"), types = csv(p, "types"), flags = csv(p, "flags");
  const series = p.get("series"), subseries = p.get("subseries"), author = p.get("author");
  if (kinds.length) list = list.filter(c => kinds.includes(kindOf(c)) || kinds.includes(c.type));      // debuff, buff: a Stats link
  if (st.length) list = list.filter(c => st.includes(c.stars));
  if (subs.length) list = list.filter(c => G.itemTypes(c).some(s => subs.includes(s)));
  if (types.length) list = list.filter(c => types.every(t => (c.types || []).includes(t)));
  if (series) list = list.filter(c => c.series === series);
  if (subseries) list = list.filter(c => c.subseries === subseries);
  if (author) list = list.filter(c => c.author === author);
  for (const d of csv(p, "immune")) list = list.filter(c => G.X_TESTS.immune(c, d));   // all of them
  for (const k of ["hp", "def", "atk", "spd"]) { const r = rangeOf(p, k); if (r) list = list.filter(c => (c.creatures?.length ? c.creatures : [c]).some(x => x[k] != null && x[k] >= r[0] && x[k] <= r[1])); }   // any creature
  const flagFns = { alias: c => !!(c.aliases && c.aliases.length),
    dup: c => !!(c.dup || c.dups), unused: c => !!c._unused, edited: c => !!(webEdited(c) || c._staged || c._sent), unpublished: c => !!c._staged,
    mentions: c => others(S.mentions.get(c.id), c), mentioned: c => others(S.mentionedBy.get(c.id), c),
    banned: c => !!c._banned, flagged, ...Object.fromEntries(CARD_FLAGS.map(([k]) => [k, c => hasFlag(c, k)])) };
  for (const f of flags) if (flagFns[f]) list = list.filter(flagFns[f]);
  const missing = G.MISSING.filter(([k]) => csv(p, "missing").includes(k));   // cards missing all of them
  if (missing.length) list = list.filter(c => missing.every(x => x[3](c)));
  list = G.dropExcluded(list, p, flagFns);                                     // xkind=…, xtypes=…: the sidebar's exclusions
  list = CF.apply(list, p, from);                                              // cf=…, xcf=…: My filters
  const fin = vals(p, "font"), fout = vals(p, "xfont");                        // font=…: any of them; xfont=…: none (renderCards loads the data)
  if (fin.length || fout.length) list = !S.fontUse ? [] : list.filter(c => { const f = fontsOf(c); return (!fin.length || f.some(x => fin.includes(x))) && !f.some(x => fout.includes(x)); });
  for (const [k, , test] of LINKED) { const v = p.get(k); if (v) list = list.filter(test(v)); }
  const month = p.get("month"), change = p.get("change");
  if (month || change) list = S.analytics ? list.filter(c => Bal.changedAs(S.analytics, c, month, change)) : [];   // renderCards loads it
  return list;
}
// filters the Stats charts link to (stats.js cardsHref), shown as chips: [param, chip label(v), test(v)]; bal, cohort,
// month and change read analytics.json (renderCards loads it)
const LINKED = [
  ["legal", () => "Legal in constructed", () => c => !c._banned && c.parsed !== false],
  ["shape", v => (v === "tied" ? "Tied highest stats" : `Highest stat ${v.toUpperCase()}`), v => c => !!St && St.stats.shapeOf(c) === v],
  ["cd", v => `(${v.replace("+", "")})${v.endsWith("+") ? "+" : ""}`, v => c => !!St && St.stats.cooldownCols(c).some(x => x.key === v)],
  ["tag", v => `(${v})`, v => c => !!St && St.stats.tagsOf(c).includes(v)],
  ["mentions", v => `Naming ${S.byId.get(v)?.name || v}`, v => c => !!S.mentionedBy.get(v)?.has(c.id)],
  ["fresh", v => `Text from ${v}`, v => c => !!St && St.insights.freshYear(c) === v],
  ["bal", v => `${v === "top" ? "Top" : "Bottom"} 10% for its star level`, v => c => !!S.analytics && Bal.flagged(S.analytics, c, v)],
  ["cohort", v => (v === "any" ? "With all four stats" : Bal ? `${cap(Bal.cohortName(v))} with all four stats` : v), v => c => !!S.analytics && Bal.inCohort(S.analytics, c, v)],
  ["term", v => `Printing “${v}”`, v => c => S.renderer.termsIn(c.ability).has(v)],                 // the Terms page's counts
  ["nodup", () => "Duplicates hidden", () => c => !c.dup],        // Stats counts a duplicate once
];
const needsAnalytics = p => ["bal", "cohort", "month", "change"].some(k => p.get(k));
const needsCharts = p => ["shape", "cd", "tag", "fresh"].some(k => p.get(k));   // charts.js: the other Stats links
// a search no card meets (with the other filters), its misspelled words swapped for the cards' (search.js respell; ties: on
// the most cards, duplicates aside): { q, n: the cards it shows, href }, or null (the bot's respelled)
const spellOf = new WeakMap();
function respelled(p) {
  const from = p.get("morgue") ? S.morgue : S.cards;
  if (!spellOf.has(from)) spellOf.set(from, spellCounts(from.filter(c => !c.dup).map(haystack)));
  const q = respell(straight(p.get("q") || ""), spellOf.get(from), holding(from));
  const to = new URLSearchParams(p);
  if (q) to.set("q", q);
  const n = q ? filterCards(to).length : 0;
  return n ? { q, n, href: `#/cards?${to}` } : null;
}
const listOf = p => exactFirst(sortCards(filterCards(p), sortOf(p), p.get("dir") || ""), p.get("q"));   // the cards the grid shows, in order (search.js exactFirst)
function sortCards(list, sort = "name", dir = "") {
  const own = k => c => c[k] ?? null, low = v => v?.toLowerCase() || null;   // null: the card lacks it (last either way, G.byKey)
  const key = {
    name: G.nameKey, stars: c => c.stars || null, total: c => (["hp", "def", "atk", "spd"].every(k => c[k] == null) ? null : total(c)), hp: own("hp"), def: own("def"),
    atk: own("atk"), spd: own("spd"), new: own("ts"), series: [c => low(c.series), c => low(c.subseries)], type: c => (c.type && c.type !== "unknown" ? kindOf(c) : null),
    mentioned: c => (S.mentionedBy.get(c.id) || new Set()).size,
  }[sort] || G.nameKey;
  const desc = isDesc(sort, dir);
  if (sort === "created") {                                // no date last, by name; one day by first upload, then name
    const s = desc ? -1 : 1, cmp = (x, y) => (x < y ? -1 : x > y ? 1 : 0);
    return list.sort((a, b) => (!a.created - !b.created) || (a.created ? s * cmp(a.created, b.created) || s * ((a.fs || 0) - (b.fs || 0)) : 0)
      || G.byName(a, b));
  }
  if (sort === "psd") {                                    // no size last; ties (one PSD's pictures) by name either way
    const s = desc ? -1 : 1;
    return list.sort((a, b) => (!a.psdSize - !b.psdSize) || s * ((a.psdSize || 0) - (b.psdSize || 0)) || G.byName(a, b));
  }
  return list.sort(G.byKey(key, desc));
}
// xs: the excluded values (red, struck through, the count = the cards they remove: removes(key, v)); del: a ✕ after each;
// room: the search's own counts, whose digits a count keeps its room for (a press elsewhere never re-wraps the chips)
function chipList(key, options, selected, counts, xs = [], removes = null, del = null, room = null) {
  return `<div class="chips">${options.map(([v, label]) => { const x = xs.includes(String(v)), n = x ? removes(key, String(v)) : counts?.get(String(v)) || 0, on = !x && selected.includes(String(v));
    const d = room && !x ? String(room.get(String(v)) || 0).length : 0;
    return `${del ? `<span class="chip-wrap">` : ""}<button type="button" class="chip${x ? " x" : on ? " on" : ""}" data-action="toggle-param" data-key="${key}" data-value="${esc(v)}" aria-pressed="${on}"${x ? ` aria-label="${esc(label)}: excluded, removes ${n}"` : counts ? ` aria-label="${esc(label)}, ${n} card${n === 1 ? "" : "s"}"` : ""}>${esc(label)}${counts ? `<span class="n" aria-hidden="true"${d > 1 ? ` style="--d:${d}"` : ""}>${x ? `−${n}` : n}</span>` : ""}</button>${del ? `${del(v, label)}</span>` : ""}`; }).join("")}</div>`;
}
// the Font chips: chipList's, each with a ✕ that forgets it (a click turns it off and on, like Kind)
const fontChips = (sel, counts, xs, removes, room) => chipList("font", S.fontKept.map(f => [f, f]), sel, counts, xs, removes,
  v => `<button type="button" class="ghost font-del" data-action="font-forget" data-value="${esc(v)}" title="Remove this font" aria-label="Remove the font ${esc(v)}">✕</button>`, room);
const XABLE = new Set(["kind", "stars", "sub", "types", "flags", "missing", "cf", "font", "immune"]);   // a right-click (long press) excludes
const NOT_KEYS = ["series", "subseries", "author"];                              // a select with a ≠ toggle
/** a sidebar control a right-click or long press on `t` excludes with, or null */
const xTarget = t => { const el = t?.closest?.('[data-action="toggle-param"]') || t?.closest?.("label.check")?.querySelector('[data-action="toggle-param"]');
  return el && XABLE.has(el.dataset.key) && el.closest(".browse .filters") ? el : null; };
const tileEnv = { get thumbs() { return S.data.thumbs; }, get icons() { return S.icons; }, dupName: id => S.byId.get(id)?.name, inDeck: id => deckHas(id) };
const tileHtml = (c, o) => G.tileHtml(c, o, tileEnv);
function renderCards(r) {
  const p = r.params, win = { y: scrollY, w: innerWidth, h: innerHeight, all: S.restoring };   // before the view goes: read after, they lay out the short page (the scroll clamps)
  if (document.activeElement !== qInput) qInput.value = p.get("q") || "";
  const base = filterCards(p, { facets: false });
  const list = listOf(p);
  S.list = list;
  if (S.selected.size) { const ids = new Set(list.map(c => c.id)); for (const id of S.selected) if (!ids.has(id)) S.selected.delete(id); }   // a drag carries only shown cards
  const changed = needsAnalytics(p) && !S.analytics, fontWait = needsFonts(p) && !S.fontUse;
  const waiting = changed || fontWait || (needsCharts(p) && !St);   // a Stats link's filters, a font link: the grid again once analytics.json (charts.js, cardfonts.json) is in
  // a chip's number is what pressing it gives: the cards the other filters leave (Kind, Stars, Item type, Font: any of the
  // picks, so their own are set aside); which chips show and their order: the search alone. Loading: the search alone
  const others = k => (waiting ? base : k && p.has(k) ? filterCards(without(p, k)) : list);
  const count = (arr, f) => { const m = new Map(); for (const c of arr) for (const k of new Set([].concat(f(c)))) if (k != null) m.set(String(k), (m.get(String(k)) || 0) + 1); return m; };   // a card once ('girl, girl')
  const kindSeen = count(base, kindOf), kindCounts = count(others("kind"), kindOf);
  const starOf = c => c.stars, subOf = G.itemTypes, starCounts = count(others("stars"), starOf), subCounts = count(others("sub"), subOf);
  const typeSeen = count(base, c => c.types || []), typeCounts = count(others(), c => c.types || []);
  const xs = k => G.xvals(p, k), removed = new Map();
  const removes = (k, v) => { const id = `${k}\u0001${v}`; if (!removed.has(id)) { const q = new URLSearchParams(p); q.set(`x${k}`, xs(k).filter(x => x !== v).join(","));
    removed.set(id, Math.max(0, filterCards(q).length - list.length)); } return removed.get(id); };   // without it, less with it
  const needsOf = c => HANDLING.map(([k]) => k).filter(k => (k === "flagged" ? flagged(c) : hasFlag(c, k)));
  const needSeen = count(base, needsOf), needCounts = count(others(), needsOf);
  const needOpts = HANDLING.filter(([k]) => needSeen.get(k) || csv(p, "flags").includes(k) || xs("flags").includes(k));
  const immSeen = count(base, c => [...(c._immune || [])]), immCounts = count(others(), c => [...(c._immune || [])]);   // the Immune to filter
  const immOn = [...csv(p, "immune"), ...xs("immune")], immOpts = [...immSeen.keys()].filter(d => !immOn.includes(d)).sort();
  const miss = csv(p, "missing"), xmiss = xs("missing"), missCounts = new Map(G.MISSING.map(([k, , , test]) => [k, list.filter(test).length]));   // what ticking it would show
  const series = [...new Set(S.cards.map(c => c.series).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  const pickOf = k => p.get(k) || p.get(`x${k}`) || "";                        // the select shows an excluded value too
  const subseries = [...new Set(S.cards.filter(c => c.subseries && (!p.get("series") || c.series === p.get("series"))).map(c => c.subseries))]   // each name once (a picked series: its own)
    .sort((a, b) => a.localeCompare(b));
  const subPicked = pickOf("subseries") && !subseries.includes(pickOf("subseries"));
  const notSel = (k, html) => { const x = !p.get(k) && (!!p.get(`x${k}`) || S.notPick.has(k));   // ≠: the select excludes
    return `<div class="sel-row${x ? " x" : ""}">${html}<button type="button" class="not" data-action="not-param" data-key="${k}" aria-pressed="${x}" title="Exclude this ${k}" aria-label="Exclude this ${k}">≠</button></div>`; };
  const authors = [...new Set(S.cards.map(c => c.author).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  const starOpts = [...new Set(S.cards.map(c => c.stars).filter(Boolean))].sort((a, b) => a - b).map(s => [s, `${s}★`]);
  const subOpts = [...new Set(S.cards.flatMap(G.itemTypes))].sort().map(s => [s, s[0].toUpperCase() + s.slice(1)]);
  const typeOpts = [...typeSeen.keys()].sort((a, b) => (typeSeen.get(b) || 0) - (typeSeen.get(a) || 0));
  const missOpts = G.MISSING.filter(([k]) => missCounts.get(k) || miss.includes(k) || xmiss.includes(k));      // none to show: hidden
  const mine = CF.saved(), cfIn = CF.vals(p, "cf"), cfOut = CF.vals(p, "xcf");                         // My filters (myfilters.js)
  const cfRemoves = v => { const q = new URLSearchParams(p); q.delete("xcf"); for (const x of cfOut) if (x !== v) q.append("xcf", x); return Math.max(0, filterCards(q).length - list.length); };
  const cfSave = v => (mine.includes(v) ? "" : `<button type="button" class="chip cf-save" data-action="cf-save" data-value="${esc(v)}" title="Save to My filters">Save</button>`);   // from a link
  const fontIn = vals(p, "font"), fontOut = vals(p, "xfont"), fontCounts = S.fontUse ? count(others("font"), fontsOf) : null;   // the Font filter
  const fontSeen = S.fontUse ? count(base, fontsOf) : null;
  for (const f of [...fontIn, ...fontOut]) if (!S.fontKept.includes(f)) S.fontKept.push(f);   // a font off stays listed (owner 10-26), not in the address
  const fontRemoves = (k, v) => { const q = new URLSearchParams(p); q.delete("xfont"); for (const x of fontOut) if (x !== v) q.append("xfont", x); return Math.max(0, filterCards(q).length - list.length); };
  const view_ = p.get("view") || pref("view") || "grid", size = p.get("size") || pref("size") || "m";
  const handling = csv(p, "flags").some(f => HANDLING.some(([k]) => k === f));   // Needs handling: a list with each card's flags
  const morgue = !!p.get("morgue"), edits = editing() && !morgue;      // the Morgue's cards: nothing to edit or drag
  const morgueN = !S.morgue.length ? 0 : morgue ? others().length : filterCards(new URLSearchParams([...without(p, "morgue"), ["morgue", "1"]]), { facets: !waiting }).length;
  const active = [];
  if (p.get("q")) active.push(["q", `“${p.get("q")}”`, undefined, false, `<button type="button" class="chip cf-save" id="save-filter" data-action="save-filter" title="Save this search to My filters">Save as filter</button>`]);   // not in the bar: typing never moves the box
  if (morgue) active.push(["morgue", "The Morgue"]);
  for (const v of cfIn) active.push(["cf", v, v, false, cfSave(v)]);
  for (const v of cfOut) active.push(["xcf", `not ${v}`, v, true, cfSave(v)]);
  for (const k of csv(p, "kind")) active.push(["kind", (KINDS.find(x => x[0] === k) || [k, KIND_PLURAL[k] || k])[1], k]);
  for (const s of csv(p, "stars")) active.push(["stars", `${s}★`, s]);
  for (const s of csv(p, "sub")) active.push(["sub", cap(s), s]);
  for (const t of csv(p, "types")) active.push(["types", t.replace(/_/g, " "), t]);
  if (p.get("series")) active.push(["series", p.get("series")]);
  if (p.get("subseries")) active.push(["subseries", p.get("subseries")]);
  if (p.get("author")) active.push(["author", `by ${p.get("author")}`]);
  for (const d of csv(p, "immune")) active.push(["immune", `Immune to ${d}`, d]);
  for (const v of fontIn) active.push(["font", v, v]);
  for (const v of fontOut) active.push(["xfont", `not ${v}`, v, true]);
  for (const k of ["hp", "def", "atk", "spd"]) if (p.get(k)) active.push([k, `${k.toUpperCase()} ${p.get(k)}`]);
  for (const f of csv(p, "flags")) { const l = flagName(f); if (l) active.push(["flags", l, f]); }   // an old flag: ignored
  for (const [k, l] of G.MISSING) if (miss.includes(k)) active.push(["missing", l, k]);
  const xLabel = { kind: k => (KINDS.find(x => x[0] === k) || [k, KIND_PLURAL[k] || k])[1], stars: s => `${s}★`, sub: cap, types: t => t.replace(/_/g, " "),
    flags: flagName, missing: k => G.MISSING.find(x => x[0] === k)?.[1], series: v => v, subseries: v => v, author: v => `by ${v}`, immune: d => `immune to ${d}` };
  for (const k of G.X_KEYS) for (const v of xs(k)) { const l = xLabel[k](v); if (l) active.push([`x${k}`, `not ${l}`, G.ONE.has(k) ? undefined : v, true]); }   // an old flag: ignored
  if (p.get("month")) active.push(["month", `Changed ${Bal ? Bal.monthName(p.get("month")) : p.get("month")}`]);
  if (p.get("change")) active.push(["change", Bal?.CHANGE_LABEL[p.get("change")] || p.get("change")]);
  for (const [k, label] of LINKED) if (p.get(k)) active.push([k, label(p.get(k))]);
  const rangeSel = (k, which) => { const r_ = rangeOf(p, k); const cur = r_ ? Math.min(r_[which], S.statMax[k]) : (which ? S.statMax[k] : 0);
    return `<select data-action="range" data-key="${k}" data-which="${which}" aria-label="${k} ${which ? "max" : "min"}">${Array.from({ length: S.statMax[k] + 1 }, (_, i) => `<option${i === cur ? " selected" : ""}>${i}</option>`).join("")}</select>`; };
  const suggestions = !list.length && p.get("q") ? suggest(p.get("q"), S.cards) : [];
  const fix = !waiting && !list.length && p.get("q") ? respelled(p) : null;   // "peircing": piercing's cards
  const notes = compile(p.get("q") || "", morgue ? S.morgue : S.cards)?.notes || [];   // a term found as series' words
  if (waiting) (changed ? loadAnalytics() : fontWait ? loadFonts() : loadCharts()).then(() => { if (parseHash(S.renderedHash || "").name === "cards") rerender(); },
    () => { const el = $(".browse .loading", view); if (el) el.textContent = changed ? "Couldn't load the recorded changes." : "Couldn't load the filter."; });

  const browse = `<div class="browse">
    <aside class="filters${S.filtersOpen ? " open" : ""}" aria-label="Filters">
      <button type="button" class="skip-cards" data-action="to-cards">Skip to cards</button>
      ${mine.length ? `<h3>My filters</h3>${mine.map(v => { const x = cfOut.includes(v), f = CF.pred(v, morgue ? S.morgue : S.cards), n = x ? cfRemoves(v) : f ? list.filter(f).length : list.length;
        return `<div class="cf-row"><label class="check${x ? " x" : ""}"><input type="checkbox" data-action="toggle-param" data-key="cf" data-value="${esc(v)}"${!x && cfIn.includes(v) ? " checked" : ""}${x ? ` aria-label="${esc(v)}: excluded"` : ""}> <span class="cf-q">${esc(v)}</span><span class="n">${x ? `−${n}` : n}</span></label><button type="button" class="ghost cf-del" data-action="cf-delete" data-value="${esc(v)}" title="Remove this filter" aria-label="Remove the filter ${esc(v)}">✕</button></div>`; }).join("")}` : ""}
      <h3>Kind</h3>${chipList("kind", KINDS.filter(([k]) => kindSeen.get(k)), csv(p, "kind"), kindCounts, xs("kind"), removes, null, kindSeen)}
      ${S.morgue.length || morgue ? `<h3>Retired</h3>${chipList("morgue", [["1", "The Morgue"]], csv(p, "morgue"), new Map([["1", morgueN]]))}` : ""}
      <h3>Stars</h3>${chipList("stars", starOpts, csv(p, "stars"), starCounts, xs("stars"), removes, null, count(base, starOf))}
      ${subOpts.length ? `<h3>Item type</h3>${chipList("sub", subOpts, csv(p, "sub"), subCounts, xs("sub"), removes, null, count(base, subOf))}` : ""}
      ${typeOpts.length ? `<h3>Types</h3><div class="icon-toggles">${typeOpts.map(t => { const ic = iconFor(t), x = xs("types").includes(t), on = !x && csv(p, "types").includes(t), name = t.replace(/_/g, " ");
        return `<button type="button" class="icon-toggle${on ? " on" : ""}${x ? " x" : ""}" data-action="toggle-param" data-key="types" data-value="${esc(t)}" data-tip="${esc(x ? `not ${name} (removes ${removes("types", t)})` : `${name} (${typeCounts.get(t) || 0})`)}" aria-pressed="${on}"${x ? ` aria-label="${esc(name)}: excluded"` : ""}>${ic ? `<img${G.loCls(ic) ? ` class="${G.loCls(ic)}"` : ""} loading="lazy" src="${esc(ic.file)}"${G.iconSet(ic, 26)} alt="${esc(t)}">` : esc(t.slice(0, 2))}</button>`; }).join("")}</div>` : ""}
      <h3>Series</h3>${notSel("series", `<select data-action="select-param" data-key="series" aria-label="Series"><option value="">All series</option>${series.map(s => `<option${s === pickOf("series") ? " selected" : ""}>${esc(s)}</option>`).join("")}</select>`)}
      ${subseries.length || pickOf("subseries") ? `<h3>Subseries</h3>${notSel("subseries", `<select data-action="select-param" data-key="subseries" aria-label="Subseries"><option value="">All subseries</option>${subPicked ? `<option selected>${esc(pickOf("subseries"))}</option>` : ""}${subseries.map(s => `<option${s === pickOf("subseries") ? " selected" : ""}>${esc(s)}</option>`).join("")}</select>`)}` : ""}
      <h3>Stats</h3>${["hp", "def", "atk", "spd"].map(k => `<div class="range-row"><span class="muted">${k.toUpperCase()}</span>${rangeSel(k, 0)}${rangeSel(k, 1)}</div>`).join("")}
      <h3>Author</h3>${notSel("author", `<select data-action="select-param" data-key="author" aria-label="Author"><option value="">Anyone</option>${authors.map(a => `<option${a === pickOf("author") ? " selected" : ""}>${esc(a)}</option>`).join("")}</select>`)}
      ${immOpts.length || immOn.length ? `<h3>Immune to</h3><select data-action="add-param" data-key="immune" aria-label="Immune to a debuff" title="Immune by type or ability, or gives that immunity"><option value="">Pick a debuff…</option>${immOpts.map(d => `<option value="${esc(d)}">${esc(d)} (${immCounts.get(d) || 0})</option>`).join("")}</select>
        ${immOn.length ? chipList("immune", immOn.map(d => [d, d]), csv(p, "immune"), immCounts, xs("immune"), removes, null, immSeen) : ""}` : ""}
      <h3>Font</h3><input type="text" class="font-box" data-suggest="font" autocomplete="off" spellcheck="false" placeholder="Type a font…" title="Cards using any picked font" aria-label="Font: cards using any picked font">
      ${S.fontKept.length ? `${fontChips(fontIn, fontCounts, fontOut, fontRemoves, fontSeen)}${fontIn.length > 1 ? `<p class="muted font-any">Cards with any of them.</p>` : ""}` : ""}
      <h3>Flags</h3>${FLAGS.filter(([f]) => !EDIT_FLAGS.has(f) || editing() || csv(p, "flags").includes(f) || xs("flags").includes(f))
        .map(([f, l]) => { const x = xs("flags").includes(f);
          return `<label class="check${x ? " x" : ""}"><input type="checkbox" data-action="toggle-param" data-key="flags" data-value="${f}"${!x && csv(p, "flags").includes(f) ? " checked" : ""}${x ? ` aria-label="${l}: excluded"` : ""}> ${l}${x ? `<span class="n">−${removes("flags", f)}</span>` : ""}</label>`; }).join("")}
      ${missOpts.length ? `<h3>Missing</h3>${missOpts.map(([k, l, tip]) => { const x = xmiss.includes(k);
        return `<label class="check${x ? " x" : ""}"${tip ? ` title="${esc(tip)}"` : ""}><input type="checkbox" data-action="toggle-param" data-key="missing" data-value="${k}"${!x && miss.includes(k) ? " checked" : ""}${x ? ` aria-label="${l}: excluded"` : ""}> ${l}<span class="n">${x ? `−${removes("missing", k)}` : missCounts.get(k)}</span></label>`; }).join("")}` : ""}
      ${needOpts.length ? `<h3>Needs handling</h3>${chipList("flags", needOpts, csv(p, "flags"), needCounts, xs("flags"), removes, null, needSeen)}` : ""}
      <p class="muted x-hint">Right-click or long-press a filter to exclude it.</p>
      <p><button type="button" class="ghost" data-action="clear-filters">Clear all filters</button></p>
    </aside>
    <section>
      ${edits && view_ === "grid" ? tray.html(S.selecting) : ""}
      ${G.toolbarHtml({ count: list.length, waiting, active: active.length, sort: sortOf(p), dir: p.get("dir"), view: view_, size,
        needs: csv(p, "flags").includes("flagged") ? 0 : S.cards.filter(flagged).length, tail: `${edits && view_ === "grid" ? `<button type="button" class="ghost" data-action="tray-add"${tray.pinned() ? " hidden" : ""}>Pin a box</button>
          <button type="button" class="ghost" data-action="select-mode" aria-pressed="${S.selecting}">${S.selecting ? "Done" : "Select"}</button>` : ""}
        ${S.compare.length ? `<a href="#/compare/${S.compare.join(",")}">Compare (${S.compare.length})</a>` : ""}` })}
      ${active.length ? `<div class="active-filters">${active.map(([k, l, v, x, more = ""]) => `<button type="button" class="chip${x ? " x" : ""}" data-action="remove-param" data-key="${k}"${v !== undefined ? ` data-value="${esc(v)}"` : ""}>${esc(l)} ✕</button>${more}`).join("")}</div>` : ""}
      ${notes.length ? `<p class="muted search-note">${notes.map(n => esc(seriesNote(n))).join(". ")}.</p>` : ""}
      <div id="deck-hits">${deckHits(p.get("q") || "")}</div>
      ${waiting ? `<p class="loading">${changed ? "Loading the recorded changes…" : "Loading…"}</p>` : !list.length ? `<div class="empty">No cards match.${fix ? ` Did you mean <a href="${esc(fix.href)}">${esc(fix.q)}</a> (${fix.n} card${fix.n === 1 ? "" : "s"})?` : ""}${suggestions.length ? ` ${fix ? "Or one of these cards:" : "Did you mean"} ${suggestions.map(c => `<a href="#/card/${c.id}">${esc(c.name)}</a>`).join(", ")}?` : ""}</div>`
        : handling ? needsHtml(list)
        : view_ === "table" ? tableHtml(list, p, win) : `<div class="grid" style="--tile:${(G.TILE_SIZES[size] || G.TILE_SIZES.m)[0]}"></div>`}
    </section></div>`;
  const filters = $(".browse .filters", view), filtersTop = filters?.scrollTop || 0;   // a click there redraws it: keep its place
  const grid = keepGrid(browse) || (view.innerHTML = browse, $(GRID, view));
  if (filtersTop && $(".browse .filters", view) !== filters) $(".browse .filters", view).scrollTop = filtersTop;
  if (grid) fillGrid(grid, list, { css: (G.TILE_SIZES[size] || G.TILE_SIZES.m)[1], win });
  else if (list.length && view_ === "table" && !handling) fillTable($(".browse table.data tbody", view));
  if (edits) inline.mountGrid(view, p);
  if (edits) previews.mountTiles(view);
}
// The grid stays in the page while the view stays a grid: Safari draws a picture again when its <img> leaves the page or
// comes back (the whole grid flashed at each redraw, e.g. the one entering edit mode after a kept sign-in). The filters
// are patched in place (morph: their icons stay), the rest of the browse is swapped in around the grid, and fillGrid
// reconciles the tiles. null: no grid before or now (the caller draws the view).
const GRID = ".browse > section > .grid";
function keepGrid(browse) {
  const old = $(":scope > .browse", view), oldGrid = old && $(":scope > section > .grid", old), oldAside = old && $(":scope > aside.filters", old);
  if (!oldGrid || !oldAside) return null;
  const tpl = document.createElement("template");
  tpl.innerHTML = browse;
  const fresh = tpl.content.firstElementChild, grid = $(":scope > section > .grid", fresh), aside = $(":scope > aside.filters", fresh);
  if (!grid || !aside) return null;
  for (const n of [...view.childNodes]) if (n !== old) n.remove();
  morph(oldAside, aside);
  const section = grid.parentElement, oldSection = oldGrid.parentElement;
  for (const n of [...oldSection.childNodes]) if (n !== oldGrid) n.remove();
  let before = true;
  for (const n of [...section.childNodes]) if (n === grid) before = false; else if (before) oldSection.insertBefore(n, oldGrid); else oldSection.append(n);
  for (const [a, b] of [[old, fresh], [oldSection, section], [oldGrid, grid]]) sameAttrs(a, b);
  return oldGrid;
}
const sameAttrs = (el, to) => {
  for (const { name } of [...el.attributes]) if (!to.hasAttribute(name)) el.removeAttribute(name);
  for (const { name, value } of to.attributes) if (el.getAttribute(name) !== value) el.setAttribute(name, value);
};
// el made like to (its fresh copy), keeping el's nodes where the tags match; form controls as the markup says
function morph(el, to) {
  if (el.nodeName !== to.nodeName) { el.replaceWith(to); return; }
  if (el.nodeType !== 1) { if (el.nodeValue !== to.nodeValue) el.nodeValue = to.nodeValue; return; }
  sameAttrs(el, to);
  const pick = el.tagName === "SELECT" ? Math.max(0, [...to.options].findIndex(o => o.hasAttribute("selected"))) : -1;
  const a = [...el.childNodes], b = [...to.childNodes];
  b.forEach((n, i) => (i < a.length ? morph(a[i], n) : el.append(n)));
  for (const n of a.slice(b.length)) n.remove();
  if (pick >= 0) el.selectedIndex = pick;
  else if (el.tagName === "INPUT") el.checked = to.hasAttribute("checked");
}
// the grid's tiles by card id {html, el, ed, css}: html is the tile's markup without eager (its place doesn't change it),
// ed: last placed in edit mode, css: its picture's width for the tile size (another size sets sizes in place). A render
// reuses a tile while its markup is unchanged, so its picture stays loaded; entering edit mode too (its marks, draggable,
// data-selected and preview badges, are set after every render), leaving it makes the tiles anew. Code that changes a
// tile in place updates its markup here (refresh).
const gridTiles = new Map();
const GRID_FIRST = 96, GRID_CHUNK = 120, GRID_EAGER = 8;
let gridJob = 0;
// the grid's first tile, drawn: its height is the undrawn tiles' (--tile-h), so the page is about its true height.
// Content box (the border box grew it each frame); on #view (keepGrid resets the grid's style); a new width forgets it.
let tileW = innerWidth;
const tileSizer = new ResizeObserver(([e]) => {
  if (!e.target.firstElementChild?.checkVisibility?.({ contentVisibilityAuto: true })) return;   // skipped: its placeholder
  const h = e.contentBoxSize[0].blockSize;
  if (h) view.style.setProperty("--tile-h", `${h}px`);
});
addEventListener("resize", () => { if (innerWidth !== tileW) { tileW = innerWidth; view.style.removeProperty("--tile-h"); } });
// The grid's children become the list's tiles in place: a tile still shown keeps its element, and its place unless the
// order changed around it (the longest run already in the list's order stays, the others move); gone tiles leave first,
// new ones go in. The tiles that cover the window are placed now, the rest in later tasks (a newer render stops them;
// until then the old ones stay below), with the edit-mode marks.
function fillGrid(grid, list, { css, win }) {
  const ed = editing(), job = ++gridJob;
  adoptFirst(grid, css);
  const at = new Map(list.map((c, i) => [c.id, i])), shown = new Map();   // card id -> its tile in the grid now
  for (const el of [...grid.children]) { const id = el.dataset.open; if (!at.has(id) || shown.has(id)) el.remove(); else shown.set(id, el); }
  const now = [...shown.values()], stay = new Set([...longestRun(now.map(el => at.get(el.dataset.open)))].map(i => now[i]));
  let last = null;                                         // the last tile placed
  const put = (from, to, mark = false) => {
    to = Math.min(to, list.length);
    const els = [], made = [];
    for (let i = from; i < to; i++) {
      const c = list[i], html = tileHtml(c, { css }), t = gridTiles.get(c.id);
      if (t && t.css !== css && t.html.replace(`sizes="${t.css}px"`, `sizes="${css}px"`) === html) {   // another tile size: its picture's sizes only
        t.el.querySelector("img.art")?.setAttribute("sizes", `${css}px`); t.html = html; t.css = css;
      }
      if (t && t.html === html && (ed || !t.ed)) { t.ed = ed; els.push(t.el); } else { els.push(null); made.push([i, html]); }
    }
    if (made.length) {
      const tpl = document.createElement("template");
      tpl.innerHTML = made.map(([i, html]) => (i < GRID_EAGER ? tileHtml(list[i], { css, eager: true }) : html)).join("");
      const fresh = [...tpl.content.children];
      made.forEach(([i, html], k) => { els[i - from] = fresh[k]; gridTiles.set(list[i].id, { html, el: fresh[k], ed, css }); });
    }
    const add = els.filter(el => el.parentNode !== grid);   // new, or back from an earlier render
    if (mark && add.length) { const frag = document.createDocumentFragment(); frag.append(...add); inline.markTiles(frag, S.selected); previews.mountTiles(frag); }
    let next = last ? last.nextSibling : grid.firstChild;
    els.forEach((el, k) => {
      const old = shown.get(list[from + k].id);
      if (old && old !== el) { if (old === next) next = next.nextSibling; old.remove(); }   // made anew: its markup changed
      while (next && next !== el && !stay.has(next)) next = next.nextSibling;             // one that moves: placed in its turn
      if (next === el) next = el.nextSibling; else grid.insertBefore(el, next);
      last = el;
    });
    if (to === list.length) while (last?.nextSibling) last.nextSibling.remove();
  };
  // tiles are 200 px tall or more and 144 px wide or more (with the gap): enough to keep the scroll position
  const first = win.all ? list.length : Math.max(GRID_FIRST, (Math.floor(win.w / 144) + 1) * Math.ceil((win.y + 2 * win.h) / 200));
  put(0, first);
  tileSizer.disconnect(); if (grid.firstElementChild) tileSizer.observe(grid.firstElementChild);
  if (first >= list.length) return;
  let k = first;
  const step = () => {
    if (job !== gridJob || !grid.isConnected) return;
    put(k, k += GRID_CHUNK, ed);
    if (k < list.length) setTimeout(step);
  };
  setTimeout(step);
}
// the positions in seq of a longest increasing run (patience sorting)
function longestRun(seq) {
  const tails = [], prev = new Array(seq.length);
  seq.forEach((v, i) => {
    let lo = 0, hi = tails.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (seq[tails[m]] < v) lo = m + 1; else hi = m; }
    prev[i] = lo ? tails[lo - 1] : -1;
    tails[lo] = i;
  });
  const run = new Set();
  for (let i = tails.length ? tails[tails.length - 1] : -1; i >= 0; i = prev[i]) run.add(i);
  return run;
}
// index.html's first screen (build_site first_screen): link tiles whose pictures are already in. The first render makes
// each one that is its card's tile as the site draws it now the grid's tile in place: the flag, deck button and data-open
// added (every tile links to its card's page: owner 10-26; edit mode's markTiles drops the href). Any other (a staged
// edit, say) fillGrid replaces.
function adoptFirst(grid, css) {
  for (const a of grid.querySelectorAll(":scope > a.tile:not([data-open])")) {
    const c = S.byId.get(decodeURIComponent((a.getAttribute("href") || "").slice(2, -1))), t = document.createElement("template");
    if (!c) continue;
    t.innerHTML = tileHtml(c, { link: true, eager: !!$("img.art", a)?.hasAttribute("fetchpriority"), css });
    if (!t.content.firstElementChild?.isEqualNode(a)) continue;
    const html = tileHtml(c, { css }), meta = $(".meta", a);
    t.innerHTML = html;
    for (const el of [...t.content.firstElementChild.children]) if (!el.matches(".art, .meta")) a.insertBefore(el, meta);
    a.dataset.open = c.id;
    gridTiles.set(c.id, { html, el: a, ed: false, css });
  }
}
function tableHtml(list, p, win) {
  const cols = [["name", "Card"], ["type", "Kind"], ["series", "Series"], ["stars", "★"], ["hp", "HP"], ["def", "DEF"], ["atk", "ATK"], ["spd", "SPD"], ["total", "Total"], ["", "Types"], ["", "Author"],
    ["created", "Created"], ["new", "Updated"], ["psd", "PSD"]];
  const sort = sortOf(p), desc = isDesc(sort, p.get("dir"));
  const first = win.all ? list.length : Math.max(TABLE_FIRST, Math.ceil((win.y + 2 * win.h) / 30));    // rows are 30 px or taller: the scroll position stays
  const rest = list.slice(first);
  tableRest = rest.map(rowHtml);
  return `<div class="scroll-x"><table class="data"><thead><tr><th></th>${cols.map(([k, l]) => `<th class="${["stars", "hp", "def", "atk", "spd", "total", "psd"].includes(k) ? "num" : ""}"${k ? ` data-action="sort-by" data-key="${k}"` : ""}${k && k === sort ? ` aria-sort="${desc ? "descending" : "ascending"}">${l}<span aria-hidden="true">${desc ? " ▾" : " ▴"}</span>` : `>${l}`}</th>`).join("")}</tr></thead><tbody>
    ${list.slice(0, first).map(rowHtml).join("")}</tbody>${tableRest.length ? `<tbody class="sizer" aria-hidden="true" style="visibility:collapse">${sizerRows(rest, tableRest)}</tbody>` : ""}</table></div>`;
}
// hidden rows from the rest that hold the columns at their final widths while the rest comes in: per column the rows with
// the widest lines and the widest word, measured in the table's fonts (rows with PSD chips always); removed with the last rows
let measure = null, sized = new WeakMap(), sizedRev = -1;   // sized: a card's [line, word] per column, until derive() runs
function sizerRows(rest, rows) {
  if (sizedRev !== S.rev) { sized = new WeakMap(); sizedRev = S.rev; }
  if (!measure) {
    const ctx = document.createElement("canvas").getContext("2d"), family = getComputedStyle(document.body).fontFamily, seen = new Map();
    let px = 0;
    measure = (t, size) => { const k = size + t; let w = seen.get(k); if (w === undefined) { if (px !== size) ctx.font = `${px = size}px ${family}`; seen.set(k, w = ctx.measureText(t).width); } return w; };
  }
  const text = (...lines) => { let line = 0, word = 0; for (const [t, size = 13.5] of lines) { if (!t) continue; line = Math.max(line, measure(t, size));
    for (const x of t.split(/\s+|(?<=-)(?=\p{L})/u)) if (x) word = Math.max(word, measure(x, size)); } return [line, word]; };
  const len = v => { const n = String(v ?? "").length; return [n, n]; };
  const cols = c => [[0, 0], text([c.name]), text([kindText(c)]),
    text([c.series], [c.subseries, 12]), len(c.stars), len(c.hp), len(c.def), len(c.atk), len(c.spd), len(c.hp != null ? total(c) : ""),
    [(c.types || []).filter(iconFor).length, 0], text([c.author]), text([createdText(c)]), text([date(c.ts)]), text([psdSize(c)])];
  const top = [], pick = new Set();
  rest.forEach((c, i) => {
    if (psdChips(c)) pick.add(i);
    let cs = sized.get(c);
    if (!cs) sized.set(c, cs = cols(c));
    cs.forEach(([line, word], j) => {
      const b = top[j] ||= [[], []];
      for (const [arr, v, n] of [[b[0], line, 3], [b[1], word, 2]]) {
        if (!v || (arr.length === n && v <= arr[n - 1][0])) continue;
        arr.push([v, i]); arr.sort((x, y) => y[0] - x[0]); arr.length = Math.min(arr.length, n);
      }
    });
  });
  for (const b of top) for (const [, i] of [...b[0], ...b[1]]) pick.add(i);
  return [...pick].sort((x, y) => x - y).map(i => rows[i].replace(/^<tr class="row" data-open="[^"]*">/, "<tr>")
    .replace(/<img class="thumb"[^>]*>/, "")).join("");
}
// the table's first rows go in with the page, the rest in later tasks (a newer render or another page stops them)
const TABLE_FIRST = 100, TABLE_CHUNK = 150;
let tableRest = [], tableJob = 0;
function fillTable(tbody) {
  fitTable(tbody.parentElement);
  const rest = tableRest, job = ++tableJob; tableRest = [];
  let k = 0;
  const step = () => {
    if (job !== tableJob || !tbody.isConnected) return;
    tbody.insertAdjacentHTML("beforeend", rest.slice(k, k += TABLE_CHUNK).join(""));
    if (k < rest.length) setTimeout(step); else tbody.parentElement.querySelector("tbody.sizer")?.remove();
  };
  if (rest.length) setTimeout(step);
}
// a table wider than its column (long names, fonts) scrolls in its box, its header row unpinned (.outgrown). The column's
// width from the toolbar (.outgrown moves the box's height: an observer loop); a function of its own keeps no rows' markup
function fitTable(t) {
  const sx = t.parentElement, fit = new ResizeObserver(() => t.isConnected
    ? sx.classList.toggle("outgrown", t.getBoundingClientRect().width - sx.getBoundingClientRect().width > 0.5) : fit.disconnect());
  fit.observe(t); fit.observe($(".toolbar", sx.parentElement));
}
// the Needs handling view: a list to scan, each card's flags beside it (labels; each flag's issue behind a mark, owner 11-11)
const needsHtml = list => `<ul class="needs-list">${list.map(c => `<li data-open="${c.id}">${c.img ? `<img class="thumb" loading="lazy" decoding="async" ${imgAttrs(c, 64)} alt="">` : ""}
  <div><a class="row-name" href="c/${encodeURIComponent(c.id)}/" data-open="${c.id}">${esc(c.name)}</a>${flagsHtml(c)}</div></li>`).join("")}</ul>`;
const psdSize = c => (c.psdSize ? G.fileSize(c.psdSize) : "");
const kindText = c => [KIND_LABEL[c.type] || c.type, ...G.itemTypes(c).map(cap)].join(" · ");   // "Item · Heal · Infliction"
const rowHtml = c => `<tr class="row" data-open="${c.id}"><td>${c.img || c.pic ? `<img class="thumb" loading="lazy" decoding="async" ${imgAttrs(c, 30, 42)} alt="">` : ""}</td><td><a class="row-name" href="c/${encodeURIComponent(c.id)}/" data-open="${c.id}">${esc(c.name)}</a>${psdChips(c)}</td>
      <td>${esc(kindText(c))}</td><td>${esc(c.series || "")}${c.subseries ? `<div class="muted" style="font-size:12px">${esc(c.subseries)}</div>` : ""}</td><td class="num">${c.stars ?? ""}</td>
      ${["hp", "def", "atk", "spd"].map(k => `<td class="num">${c[k] ?? ""}</td>`).join("")}<td class="num">${c.hp != null ? total(c) : ""}</td>
      <td>${G.typeIcons(c).map(t => iconImg(t, "tok", 18)).join("")}</td><td>${esc(c.author || "")}</td><td${c.created ? ` title="${esc(createdTip(c))}"` : ""}>${createdText(c)}</td><td>${date(c.ts)}</td><td class="num size">${psdSize(c)}</td></tr>`;

// ---- card detail -----------------------------------------------------------------------------------
function statBars(c) {
  if (c.creatures?.length > 1) return c.creatures.map((x, i) => `<div class="creature-label">Creature ${i + 1}</div>${bars(x)}`).join("");
  return bars(c);
}
function bars(c) {
  const rows = [["hp", "HP"], ["def", "DEF"], ["atk", "ATK"], ["spd", "SPD"]].filter(([k]) => c[k] != null);
  if (!rows.length) return "";
  return `<div class="statbars">${rows.map(([k, l]) => `<span class="lbl">${l}</span><div class="segs" style="--c:${STAT_COLORS[k]}" role="img" aria-label="${l} ${c[k]}">${Array.from({ length: 10 * Math.max(1, Math.ceil(c[k] / 10)) }, (_, i) => `<i class="${i < c[k] ? "on" : ""}"></i>`).join("")}</div><span class="num">${c[k]}</span>`).join("")}
    <span class="lbl">Total</span><span class="muted">${rows.length === 4 ? "HP + DEF + ATK + SPD" : ""}</span><span class="num"><b>${total(c)}</b></span></div>`;
}
function similar(c, n = 8) {
  if (c.hp == null) return [];
  const v = x => [x.hp ?? 0, x.def ?? 0, x.atk ?? 0, x.spd ?? 0];
  const a = v(c);
  return S.cards.filter(x => x.id !== c.id && x.hp != null && x.type === c.type)
    .map(x => [v(x).reduce((s, y, i) => s + (y - a[i]) ** 2, 0) + Math.abs((x.stars || 0) - (c.stars || 0)) * 2, x])
    .sort((p, q) => p[0] - q[0]).slice(0, n).map(([, x]) => x);
}
function dupsOf(c) {      // the other cards printed from the same PSD
  const original = c.dup ? S.byId.get(c.dup) : c;
  return original ? [original, ...(original.dups || []).map(x => S.byId.get(x))].filter(x => x && x.id !== c.id) : [];
}
function strip(title, cards, tip = "") {
  return cards.length ? `<h3><span class="muted">${cards.length}</span> ${noted(title, tip)}</h3><div class="strip">${cards.slice(0, 24).map(x => tileHtml(x, { small: true })).join("")}</div>` : "";
}
function openCard(id, showDetails = false) {
  const c = cardOf(id);
  const was = $(".psd-details", modal);                  // a re-render keeps it open
  showDetails ||= !modal.hidden && !!was?.open && was.dataset.id === id;
  const wasB = $(".badge-help", modal), keepBadges = !modal.hidden && !!wasB?.open && wasB.dataset.id === id, verOpen = versionsOpen(id);
  if (!c) { closeModal(); document.title = S.title || document.title; toast("That card doesn't exist (anymore)."); history.replaceState(null, "", S.listHash); return; }
  const pool = S.list.length && S.list.some(x => x.id === id) ? S.list : c.morgue ? S.morgue : S.cards;
  const i = pool.findIndex(x => x.id === id), prev = pool[(i - 1 + pool.length) % pool.length], next = pool[(i + 1) % pool.length];
  const inDeck = deckHas(c.id), hang = c.png && G.hangs(c);       // hang: the art hangs out of the frame (grid.js hangVars)
  const first = c.png && placeholderOf(c);                       // null: no src until laid out (below)
  const mentions = [...(S.mentions.get(c.id) || [])].map(x => S.byId.get(x)).filter(Boolean);
  const mentionedBy = [...(S.mentionedBy.get(c.id) || [])].map(x => S.byId.get(x)).filter(Boolean);
  const scope = c.morgue ? "morgue=1&" : "";                     // a Morgue card's facts link within the Morgue
  const inSub = x => x.subseries === c.subseries;                // any series
  const sameSub = c.subseries ? S.cards.filter(x => inSub(x) && x.id !== c.id) : [];
  const sameSeries = c.series ? S.cards.filter(x => x.series === c.series && x.id !== c.id && !(c.subseries && inSub(x))) : [];
  // the series strip without the card's subseries is named for what it holds (Bench, subseries Hollow Knight: "More
  // from Hollow Knight: Silksong", not a second "More from Hollow Knight")
  const otherSubs = [...new Set(sameSeries.map(x => x.subseries || ""))];
  const seriesTitle = !c.subseries ? `More from ${c.series || ""}` : otherSubs.length === 1 && otherSubs[0] ? `More from ${otherSubs[0]}`
    : `More from ${c.series || ""}, outside ${c.subseries}`;
  const seriesTip = c.subseries ? `Cards of the series ${c.series} in another subseries${otherSubs.includes("") ? " or none" : ""}` : "";
  modal.innerHTML = `<div class="dialog" role="dialog" aria-modal="true" tabindex="-1" aria-label="${esc(c.name)}">
    <button type="button" class="ghost icon close" data-action="close" aria-label="Close (Esc)">✕</button>
    <div class="detail">
      <div class="image-wrap"><div class="iv"><div class="iv-stage${hang ? " hang" : ""}"${hang ? ` style="${G.hangVars(c)}"` : ""}><div class="iv-orig">${c.png ? `<a href="${esc(fullUrl(c))}" target="_blank" rel="noopener" title="Full-size image"><img id="detail-img"${first === null ? "" : ` src="${first || esc(fullUrl(c))}"`} alt="${esc(c.name)}"${c.tw ? ` width="${c.tw}" height="${c.th}"` : ""} style="aspect-ratio:${c.tw && c.th ? `${c.tw}/${c.th}` : "2/3"}"></a>` : c.pic ? `<img id="detail-img" src="${esc(morgueFirst(c))}" alt="${esc(c.name)}"${c.tw ? ` width="${c.tw}" height="${c.th}"` : ""} style="aspect-ratio:${c.tw && c.th ? `${c.tw}/${c.th}` : "2/3"}">` : `<div class="empty">No image</div>`}</div></div></div>
        ${c.morgue ? "" : `<div class="actions card-actions">
          <button type="button" class="${inDeck ? "" : "primary"}" data-action="deck-toggle" data-id="${c.id}">${inDeck ? "Remove from deck" : "Add to deck"} <span class="kbd">d</span></button>
          <button type="button" data-action="compare-add" data-id="${c.id}">${S.compare.includes(c.id) ? "In comparison" : "Compare"} <span class="kbd">x</span></button>
          ${appReadOnly() ? "" : `<button type="button" data-action="edit-card" data-id="${c.id}">${editing() ? "All fields" : "Edit"} <span class="kbd">e</span></button>`}
        </div>`}
        ${c.psd || c.png ? `<div class="actions card-app" data-id="${esc(c.id)}" data-file-psd="${esc(c.psd || "")}" data-file-png="${esc(c.png || "")}"></div>` : ""}
        <div class="actions" style="justify-content:space-between">
          <a class="fact" data-nav="prev" href="#/card/${prev.id}" title="Previous (←)">← ${esc(prev.name)}</a>
          <a class="fact" data-nav="next" href="#/card/${next.id}" title="Next (→)">${esc(next.name)} →</a></div>
        <div id="versions-slot">${versionsHtml(c, verOpen)}</div></div>
      <div>
        <h2>${esc(c.name)}</h2>
        <div class="facts">
          ${c.morgue ? `<a class="fact" href="#/cards?morgue=1" data-tip="${esc(c.lost ? `${LOST_TIP[c.lost] || LOST_TIP.joke}: from Discord, never in the card repo` : `Retired: in MDW/The Morgue${c.retired ? ` since ${date(c.retired)}` : ""}, out of play`)}">The Morgue</a>` : ""}
          ${c.lost ? `<span class="fact" data-tip="${c.firstOld ? "Its first record in the old repo" : "Its first post on Discord"}">${c.lost === "played" ? (c.inGit ? "Played, lost before this repo" : "Played, lost before git") : c.lost === "idea" ? "Idea, never played" : "Joke card"}${c.first ? (c.firstOld ? ` · in the old repo ${day(c.first)}` : ` · first posted ${day(c.first)}`) : ""}${c.firstCh ? ` in #${esc(c.firstCh)}` : ""}${(c.also || []).map(([d, ch]) => ` · also posted ${day(d)}${ch ? ` in #${esc(ch)}` : ""}`).join("")}</span>` : ""}
          ${c.live && S.byId.has(c.live) ? `<a class="fact" href="#/card/${esc(c.live)}" data-tip="The same picture is this card's oldest version">Live card: ${esc(S.byId.get(c.live).name)}</a>` : ""}
          ${c.morgue && c.type === "unknown" ? "" : `<a class="fact" href="#/cards?${scope}kind=${encodeURIComponent(kindOf(c))}">${esc(KIND_LABEL[c.type] || c.type)}</a>`}
          ${G.itemTypes(c).map(t => `<a class="fact" href="#/cards?sub=${encodeURIComponent(t)}">${esc(cap(t))}</a>`).join("")}
          ${c.stars ? `<a class="fact" href="#/cards?${scope}stars=${c.stars}"><span class="stars">${stars(c.stars)}</span> ${c.stars}-star</a>` : ""}
          ${c.series ? `<a class="fact" href="#/cards?series=${encodeURIComponent(c.series)}">${esc(c.series)}</a>` : ""}
          ${c.subseries ? `<a class="fact" href="#/cards?subseries=${encodeURIComponent(c.subseries)}" data-tip="Subseries">${esc(c.subseries)}</a>` : ""}
          ${c.author ? `<a class="fact" href="#/cards?${scope}author=${encodeURIComponent(c.author)}">by ${esc(c.author)}</a>` : ""}
          ${c.created ? `<span class="fact" data-tip="${esc(createdTip(c))}">created ${createdText(c)}</span>` : ""}
          ${c.ts ? `<span class="fact" data-tip="Its last change of stats, stars, types, name, ability wording or a visible picture change (Pacific time); maintenance passes don't count">updated ${date(c.ts)}</span>` : ""}
          ${c.psdSize ? `<a class="fact" href="#/cards?sort=psd" data-tip="All cards by PSD size">PSD ${psdSize(c)}</a>` : ""}
          ${!c.parsed && !c.morgue ? `<span class="fact">Image only: not parsed yet</span>` : ""}
          ${c._unused ? `<span class="fact unused" data-tip="${unusedTip(c)}">Unused</span>` : ""}
          ${c.dup ? `<a class="fact" href="#/card/${c.dup}" data-tip="The same card, counted once">Duplicate of ${esc(S.byId.get(c.dup)?.name || "")}</a>` : ""}
          ${c._staged ? `<span class="fact staged">Unpublished edit</span>` : c._sent ? `<span class="fact" data-tip="Published; the site is rebuilding">Publishing…</span>` : webEdited(c) ? `<span class="fact" data-tip="${esc(changes.editedTip(c))}">Edited</span>` : ""}
          ${psdBadges(c)}
          ${c.hidden ? `<span class="fact">Hidden</span>` : ""}
        </div>
        ${c.types && c.types.length ? `<div class="ctypes">${G.typeIcons(c).map(t => `<a href="#/cards?types=${encodeURIComponent(t)}">${iconImg(t, "", 34)}</a>`).join("")}</div>` : ""}
        ${statBars(c)}
        ${c.ability ? `<div class="ability">${cardText(c.ability)}</div>` : c.parsed ? `<p class="muted">No ability text.</p>` : ""}
        ${c.note ? `<div class="note"><b>Note</b> ${cardText(c.note)}</div>` : ""}
        ${artHtml(c)}
        ${hasBadges(c.ability) || hasBadges(c.note) || hasCosts(c.ability) || hasCosts(c.note) ? `<details class="badge-help" data-id="${esc(c.id)}"${keepBadges ? " open" : ""}><summary>Badges</summary>${legendHtml(hasCosts(c.ability) || hasCosts(c.note))}</details>` : ""}
        ${c.aliases?.length ? `<p class="muted">Also known as: ${c.aliases.map(esc).join(", ")}</p>` : ""}
        ${c.problems && c.problems.length ? `<p class="muted">Parser notes: ${c.problems.map(esc).join(" · ")}</p>` : ""}
        <div class="related">
          ${strip("Duplicates", dupsOf(c))}${strip("Mentions", mentions, "Cards its ability text names")}${strip("Mentioned by", mentionedBy, "Cards whose ability text names this card")}${strip("Similar stats", similar(c), "The 8 cards of the same kind nearest in HP, DEF, ATK and SPD, star level weighed in")}${strip(`More from ${c.subseries || ""}`, sameSub, c.subseries && c.subseries === c.series ? `The subseries ${c.subseries}` : "")}${strip(seriesTitle, sameSeries, seriesTip)}
          <div id="decks-slot">${usingDecks(c)}</div>
          <div id="card-balance">${balanceHtml(c)}</div>
          <div id="card-changes">${balanceHtml(c, "changes")}</div>
          <div id="history-slot">${historyOf(c)}</div>
          ${c.details ? (st => details.detailsHtml(st, showDetails || !!st.details, c.id))(details.readState(store)) : ""}
        </div>
      </div>
    </div></div>`;
  for (const b of $$(".detail > div > .ability :is(.badge, .ring)[data-tip]", modal)) b.tabIndex = 0;   // Tab shows their meanings (tip.js)
  modal.hidden = false;
  document.body.style.overflow = "hidden";
  modal.scrollTop = 0;
  document.title = `${c.name} · Impossibility Simulator`;
  const shown = $("#detail-img"), drawn = shown?.getBoundingClientRect().width * devicePixelRatio;
  const big = c.img && img(c, drawn > 0 && drawn <= 480 ? 480 : 720);   // sharper image once loaded: 480 px if drawn at most 480 device px (1x desktops)
  if (first === null && c.png) shown.src = big === img(c, 480) ? big : thumbUrl(c);   // none loaded: 1x its 480 at once, else the 360 first
  const from = shown?.getAttribute("src"), sharp = big || !c.png && c.pic;   // a Morgue entry from Discord: its webp
  if (sharp && from !== sharp && from !== img(c, 720)) {
    const im = new Image(); im.onload = () => { const el = $("#detail-img"); if (el && el.alt === c.name) el.src = sharp; }; im.src = sharp;
  }
  const fillBalance = () => { if (parseHash().arg !== c.id) return; for (const [sel, part] of [["#card-balance"], ["#card-changes", "changes"]]) { const slot = $(sel, modal); if (slot) slot.innerHTML = balanceHtml(c, part); } };
  const fillHistory = () => { const slot = $("#history-slot"); if (slot && parseHash().arg === c.id) slot.innerHTML = historyOf(c); };
  const o = balanceOf(c), theirs = o !== c && o.iv;     // a duplicate's Changes links: its original's paths (pngAt(o))
  const fillVersions = () => {
    if (theirs && !versionsIn(o)) loadVersions(o).then(() => { if (S.data.heavy.length && S.analytics) fillBalance(); }, () => {});
    if (c.iv || c.ive) loadVersions(c).then(() => { const slot = $("#versions-slot"); if (slot && parseHash().arg === c.id) slot.innerHTML = versionsHtml(c, versionsOpen(c.id));
      if (c.hv && !c.history) loadHistory().catch(() => {});   // the compare's texts, before the first pick
      if (S.data.heavy.length) { if (c.history) fillHistory(); if (S.analytics) fillBalance(); } }, () => {});   // heavy commits' links: the PNG's path then
  };
  const heavyPaths = () => { if (S.data.heavy.length && (c.iv && !versionsIn(c) || theirs && !versionsIn(o))) fillVersions(); };
  const noBalance = () => { const slot = $("#card-balance", modal); if (slot && parseHash().arg === c.id) slot.innerHTML = `<h3>Balance</h3><p class="muted">Couldn't load the balance data.</p>`; };
  const allCards = () => {                               // history.json, analytics.json once their slots are within a screen (phones: far down)
    if (c.hv && !c.history) nearby.on(["#card-changes", "#history-slot"], () => loadHistory().then(() => { fillHistory(); fillBalance(); heavyPaths(); }, () => {}));
    else if (c.dup && hasBalance(c) && balanceOf(c).hv && !balanceOf(c).history) nearby.on(["#card-changes"], () => loadHistory().then(() => { fillBalance(); heavyPaths(); }, () => {}));   // its original's texts
    else if (c.history || balanceOf(c).history) nearby.on(["#card-changes", "#history-slot"], heavyPaths);   // its texts in already
    else if (hasBalance(c)) nearby.on(["#card-changes"], heavyPaths);                                      // stats changes only
    if (hasBalance(c) && !S.analytics) nearby.on(["#card-balance", "#card-changes"], () => loadAnalytics().then(fillBalance, noBalance));
  };
  nearby.disconnect();
  // a card with a versions file (not a duplicate): its texts and Balance row come with it, balance.js once its slots are
  // near; a file that failed or lacks them: the all-cards files, as before
  const viaFile = (c.iv || c.ive) && !c.dup && !S.history;
  if (!viaFile) allCards();
  else loadVersions(c).then(() => {
    if (parseHash().arg !== c.id) return;
    if (c.hv && !c.history || hasBalance(c) && !S.analytics && !S.cardBal.has(c.id)) { allCards(); return; }
    if (hasBalance(c) && !S.analytics) nearby.on(["#card-balance", "#card-changes"], () => analyticsSoon(c.id));   // for Stats next
    nearby.on(["#card-changes", "#history-slot"], () => { fillHistory(); heavyPaths(); });
    if (hasBalance(c) && (Bal || S.analytics)) fillBalance();                   // balance.js in already: at once
    else if (hasBalance(c)) nearby.on(["#card-balance", "#card-changes", "#history-slot"], () => loadBalance().then(fillBalance, noBalance));   // History too: its fill moves them up
  }, () => { if (parseHash().arg === c.id) allCards(); });
  if ((c.iv || c.ive) && !versionsIn(c)) { const box = $(".ver-box", modal);   // its versions file now (~1 KB), the list once the box is open (closed on a phone)
    loadVersions(c).catch(() => {});
    if (!box || box.open) fillVersions(); else box.addEventListener("toggle", fillVersions, { once: true }); }
  const dd = $(".psd-details", modal);
  if (dd) details.mount(dd, { card: c, load: () => loadDetails(c), storage: store, extras: { badges: psdBadges(c), labels: FIELD_LABEL } });
  if (editing() && !c.morgue) inline.mountCard(modal, c);
  if (editing() && !c.morgue) previews.mountCard(modal, c);
  appHook(c);
}
// the desktop card app's hook: its buttons go in .card-app (empty, so hidden, in a browser)
function appHook(c) {
  const slot = $(".card-app", modal);
  if (slot) document.dispatchEvent(new CustomEvent("card-dialog", { detail: { id: c.id, psd: c.psd || null, png: c.png || null, slot } }));
}
// the desktop card app is read-only (it sets window.cardApp before this runs): no Sign in, Edit or editor there
function appReadOnly() { return !!globalThis.cardApp?.readOnly; }

// the card dialog's loads that wait until their slot is within a screen of the view (the dialog scrolls: root modal)
const nearby = (() => {
  let io = null; const todo = new Map();                // slot -> the loads waiting on it
  return {
    disconnect: () => { io?.disconnect(); io = null; todo.clear(); },
    on(sels, load) {
      const els = sels.map(sel => $(sel, modal)).filter(Boolean);
      if (!els.length) { load(); return; }
      io ||= new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) for (let f; (f = todo.get(e.target)?.[0]);) f(); }, { root: modal, rootMargin: "100% 0px" });
      const go = () => { for (const el of els) { const fs = todo.get(el)?.filter(f => f !== go); if (fs?.length) todo.set(el, fs); else { io?.unobserve(el); todo.delete(el); } } load(); };   // the first slot near: once
      for (const el of els) { todo.set(el, [...todo.get(el) || [], go]); io.observe(el); }
    },
  };
})();
/** The card dialog's first picture: the grid tile's when it has loaded (240 or 360 px, no new download), the one a card
 *  page shows (build_site card_frame: 480 or 720 px, as its srcset picked) or preloads (720 px), any other loaded one
 *  of 192 px or more (a strip's, a Changes row's: sized by URL), else null (openCard picks one once laid out) */
function placeholderOf(c) {
  if (!c.img) return c.pic || "";
  const t = view.querySelector(`.grid .tile[data-open="${CSS.escape(c.id)}"] img.art`);
  if (t?.complete && t.naturalWidth && t.currentSrc) return local(t.currentSrc);
  const shown = $("#detail-img")?.currentSrc;
  if (shown && local(shown).startsWith(`thumbs/${c.img}-`)) return local(shown);
  if (document.querySelector(`link[rel="preload"][as="image"][href="${img(c, 720)}"]`)) return img(c, 720);
  const mine = new Set(Object.keys(S.data.thumbs).filter(w => w >= 192).map(w => img(c, w)));
  for (const i of document.images) if (i.complete && i.naturalWidth && mine.has(local(i.currentSrc))) return local(i.currentSrc);
  return null;
}
/** A Morgue entry from Discord's dialog picture: its list copy when a tile, row or tip has it loaded (no download; openCard
 *  swaps the webp in once loaded), else the webp */
const morgueFirst = c => (c.lpic && [...document.images].some(i => i.complete && i.naturalWidth && i.getAttribute("src") === c.lpic) ? c.lpic : c.pic);
// ---- image versions: every commit that changed the card's PNG (from git history), shown next to the current card; then
// its versions before this repo (versions early, build_site history_rows: the old repo, the first repo's among them,
// Discord), never with a link or Revert
const EARLY_BADGE = { discord: "Discord", "old repo": "old repo" };
const earlyBadge = v => (v.repo === "first" ? "first repo" : EARLY_BADGE[v.early] || "");    // versions early r: the first repo's files
const versionList = c => {
  if (!versionsIn(c)) return [];
  const rows = S.versions.cards[c.id] || [];
  const minor = new Set(S.versions.minor[c.id] || []);        // build_site: a picture change under the share that shows, no data change
  return rows.map(([ci, path], i) => { const [sha, ts, author, subject] = S.versions.commits[ci]; return { sha, ts, author, subject, path: path || c.png, minor: minor.has(i) }; })
    .concat((S.versions.early?.[c.id] || []).map(r => ({ early: r.k, repo: r.r, ts: r.ts, channel: r.ch, author: r.a, subject: r.s, file: r.fl, as: r.as,
      img: r.img && (S.versions.hb || "") + r.img, w: r.w, h: r.h, fields: r.f || {}, minor: !!r.minor })));   // hb: the history branch's commit (build_site history_host)
};
const versionWhen = v => (v.ts ? date(v.ts) : "Undated");
const versionMsg = v => [v.subject, v.file && `file ${v.file}`, v.as && `as ${v.as}`].filter(Boolean).join(" · ");
const versionUrl = v => `https://raw.githubusercontent.com/${S.versions.repo}/${v.sha}/${urlPath(v.path)}`;
// an older version's 360 px copy on the plates branch (build_site version_images, not in the site); one not made yet: its PNG
const versionCopy = (c, v) => `${COPIES}/${S.versions.repo}/plates/v/${c.id}/${v.sha.slice(0, 10)}-${S.data.thumbs.v}.avif`;
modal.addEventListener("error", e => {
  const t = e.target, cmp = t.closest?.(".ver-cmp");
  if (t.dataset?.png) { t.src = t.dataset.png; delete t.dataset.png; return; }
  if (t.dataset?.early !== undefined) {                    // a timeline picture that didn't load: said so, its row stays
    const box = Object.assign(document.createElement("div"), { className: "empty", textContent: "Picture missing" });
    (t.closest("a") || t).replaceWith(box);
  }
  if (cmp && t.tagName === "IMG") cmp.classList.add("ver-lack");   // the compare view: 2-up only (compare.js LACK)
}, true);
/** Under the card's picture: open beside the text, closed in one column (style.css .detail), where the card's text comes
 *  after it; a redraw of the same card keeps it as it was. */
function versionsOpen(id) {
  const was = $(".ver-box", modal);
  return !modal.hidden && was?.dataset.id === id ? was.open : !matchMedia("(max-width: 820px)").matches;
}
function versionsHtml(c, open) {
  if ((c.iv || 0) + (c.ive || 0) < 2) return "";          // one version: nothing to compare (as versionList's < 2 below)
  const box = (n, body) => `<details class="ver-box" data-id="${esc(c.id)}"${open ? " open" : ""}><summary>Image versions <span class="muted">${n}</span></summary>${body}</details>`;
  if (!versionsIn(c)) return box((c.iv || 0) - (c.ivm || 0) + (c.ive || 0) - (c.ivme || 0), `<p class="muted">Loading…</p>`);
  const vs = versionList(c);
  if (vs.length < 2) return "";
  const base = verBase?.id === c.id ? verBase.i : -1;
  const item = (v, i) => `<div class="ver-row${i === base ? " ver-base" : ""}"><button type="button" class="ver-item${v.early ? " ver-early" : ""}" data-action="version-pick" data-i="${i}" aria-pressed="false">
        <span class="when">${versionWhen(v)}${i === 0 ? ` <span class="fact">current</span>` : ""}${v.early ? ` <span class="fact ver-src">${earlyBadge(v)}</span>` : ""}${i === base ? ` <span class="fact ver-base-tag">base</span>` : ""}</span><span class="who">${esc(v.author || (v.channel ? `#${v.channel}` : ""))}</span><span class="msg">${esc(versionMsg(v))}</span></button>${pinButton(v, i, i === base)}</div>`;
  const rows = vs.map((v, i) => [v, i]), major = rows.filter(([v]) => !v.minor), minor = rows.filter(([v]) => v.minor);
  const share = Math.round(S.versions.visible * 100);
  // minor changes (owner 11-09): folded, never dropped (versions visible: AutoCroissant png_changes.VISIBLE)
  const folded = minor.length ? `<details class="ver-minor"><summary data-tip="${esc(`Changes to under ${share}% of the card's pixels, with no change to its data`)}">${minor.length} minor change${minor.length > 1 ? "s" : ""}</summary><div class="ver-list" role="group" aria-label="Minor image versions, newest first">${minor.map(([v, i]) => item(v, i)).join("")}</div></details>` : "";
  return box(major.length, `
    <div class="versions">
      <div class="ver-list" role="group" aria-label="Image versions, newest first">${major.map(([v, i]) => item(v, i)).join("")}</div>${folded}
      <div class="ver-compare" id="ver-compare" aria-live="polite"><p class="muted">${base >= 0 && vs[base] ? `Base: ${esc(versionWhen(vs[base]))}. Pick a version to compare with it (↑ ↓).` : "Pick a version to compare (↑ ↓). Pin one (right-click, long-press or its pin) to compare others with it."}</p></div>
    </div>`);
}
// the current picture beside a version: the dialog's own 480 px one (1x screens) when it shows it, else 720 px
const curImg = c => (local($("#detail-img")?.currentSrc || "") === img(c, 480) ? img(c, 480) : img(c, 720));
function showVersion(c, i) { drawVersion(c, i); aheadHold(c.id); }   // the Stats prefetch waits for its pictures
function drawVersion(c, i) {
  const vs = versionList(c), v = vs[i], box = $("#ver-compare");
  if (!v || !box) return;
  $$(".ver-item", modal).forEach(b => b.setAttribute("aria-pressed", String(+b.dataset.i === i)));
  if (verBase?.id === c.id && vs[verBase.i] && verBase.i !== i) { box.innerHTML = compareHtml(c, vs, verBase.i, i); return; }
  if (v.early || vs[0].early) { box.innerHTML = earlyVersion(c, vs, i); return; }
  // text at that time, when the bot's text history lines up with the commit (the latest text at or before it; the
  // current one from when it started, not from the last PSD commit)
  const then = textAt(c, v.ts);
  const link = w => commitAfter(S.versions.repo, w.sha, `Commit for the ${date(w.ts)} image version`, w.path);
  const caption = `${date(v.ts)}${v.author ? ` · ${esc(v.author)}` : ""}${link(v)}<br><span class="muted">${esc(v.subject || "")}</span>`;
  if (i === 0) { box.innerHTML = `<figure><img src="${curImg(c)}" alt="${esc(c.name)}, current version"><figcaption>${caption}<br>Current version</figcaption></figure>`; return; }
  const revert = editing() ? `<br><button type="button" class="ver-revert" data-action="card-revert" data-id="${esc(c.id)}" data-sha="${esc(v.sha)}" data-ts="${v.ts}" data-path="${esc(v.path)}">Revert to this version</button>` : "";
  const size = c.tw ? [c.tw, c.th] : null;               // the box: the card's shape (its copies' sizes aren't its own)
  box.innerHTML = nowPair({ pic: `<a href="${esc(versionUrl(v))}" target="_blank" rel="noopener"><img src="${esc(versionCopy(c, v))}" data-png="${esc(versionUrl(v))}" alt="${esc(c.name)}, version from ${date(v.ts)}" draggable="false"></a>`,
    cap: caption + revert, when: date(v.ts), size }, { pic: `<img src="${curImg(c)}" alt="${esc(c.name)}, current version" draggable="false">`,
    cap: `Current<br><span class="muted">${date(vs[0].ts)}${link(vs[0])}</span>`, size },
  then && !sameAbility(then, c.ability) ? `<div class="ver-text"><div class="muted">Text then (changes highlighted)</div><div>${diffWords(then, c.ability)}</div></div>` : "");
}
/** An old version beside today's card (no pin) in the compare view too (owner 11-17 ~23:50 (1)), old the picked one;
 *  extra: what goes under it ("Text then") */
const nowPair = (old, cur, extra) => `${compareView(cmpMode ?? pref(MODE_KEY), old, { ...cur, when: "current" }, boxRatio([old.size, cur.size]), cmpAt)}${extra}`;
/** A version from before this repo (or a Morgue entry's): its picture beside the current one, with its date, source,
 *  author and commit subject (old repo, first repo) or channel (Discord), never a link or Revert; "Text then": the
 *  ability read off it when that read is sure */
function earlyVersion(c, vs, i) {
  const v = vs[i], cur = vs[0];
  const caption = w => `${versionWhen(w)}${w.early ? ` · ${earlyBadge(w)}` : ""}${w.author ? ` · ${esc(w.author)}` : ""}${w.channel ? ` · #${esc(w.channel)}` : ""}`
    + (w.sha ? commitAfter(S.versions.repo, w.sha, `Commit for the ${date(w.ts)} image version`, w.path) : "") + (versionMsg(w) ? `<br><span class="muted">${esc(versionMsg(w))}</span>` : "");
  const src = w => (w.early ? w.img : img(c, 720));
  const pic = (w, alt, lazy = true) => (src(w) ? `<img src="${esc(src(w))}"${w.early ? " data-early" : ""} alt="${esc(alt)}"${lazy ? ` loading="lazy"` : ` draggable="false"`}${w.w ? ` width="${w.w}" height="${w.h}"` : ""}>`
    : `<div class="empty">No picture</div>`);
  if (i === 0) return `<figure>${pic(v, `${c.name}, current version`)}<figcaption>${caption(v)}<br>Current version</figcaption></figure>`;
  const then = v.fields?.ability;
  const side = w => ({ none: !src(w), size: w.early ? (w.w ? [w.w, w.h] : null) : c.tw ? [c.tw, c.th] : null, own: w.early && w.w ? [w.w, w.h] : null });
  return nowPair({ ...side(v), pic: v.img ? `<a href="${esc(v.img)}" target="_blank" rel="noopener">${pic(v, `${c.name}, version from ${v.ts ? date(v.ts) : ""}`, false)}</a>` : pic(v, "", false),
    cap: caption(v), when: versionWhen(v) }, { ...side(cur), pic: pic(cur, `${c.name}, current version`, false),
    cap: `Current<br><span class="muted">${cur.early ? caption(cur) : `${date(cur.ts)}${commitAfter(S.versions.repo, cur.sha, `Commit for the ${date(cur.ts)} image version`, cur.path)}`}</span>` },
  then && c.ability && !sameAbility(then, c.ability) ? `<div class="ver-text"><div class="muted">Text then (changes highlighted)</div><div>${diffWords(then, c.ability)}</div></div>`
    : then === "" && c.ability && !sameAbility(then, c.ability) ? `<div class="ver-text muted">No ability then</div>` : "");
}
// ---- compare two versions (owner 11-17 (5)): a pinned base (right-click, long-press or the pin on its row; again to
// unpin, or pick it) is what every version picked is compared with, instead of the current card: both pictures side by
// side, the older left, and what changed between them (stars, stats, types, name, the ability's words) from what each
// version has: an early row's sure fields, this repo's versions the card data (the current card, its text then
// (textAt), its recorded changes rolled back); a field one side doesn't have is said so, never guessed
let verBase = null, arrowing = false;                    // {id, i}: the pinned version of the open card; an arrow's pick
const pinButton = (v, i, on) => `<button type="button" class="ver-pin" data-action="version-pin" data-i="${i}" aria-pressed="${on}" aria-label="${on ? "Unpin" : "Pin"} the ${esc(versionWhen(v))} version${on ? "" : " as the base to compare with"}" data-tip="${on ? "Unpin: compare with the current card again" : "Pin: compare other versions with this one"}"><svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M10.6 1.2 14.8 5.4 13.4 6.8 12.7 6.1 9.9 8.9 10.3 12 9.2 13.1 6.4 10.3 2.4 14.3 1.7 13.6 5.7 9.6 2.9 6.8 4 5.7 7.1 6.1 9.9 3.3 9.2 2.6Z"/></svg></button>`;
function pinVersion(c, i) {
  const was = verBase?.id === c.id ? verBase.i : -1, picked = $(".ver-item[aria-pressed='true']", modal);
  const again = () => { const p = $(".ver-item[aria-pressed='true']", modal); if (p && parseHash().arg === c.id) showVersion(c, +p.dataset.i); };
  if (was !== i) {                                       // what an older version here had: the recorded changes, its text then
    if (!S.analytics && !versionsIn(balanceOf(c))) loadAnalytics().then(again, () => {});   // else its versions file's row (fieldsAt)
    if (c.hv && !c.history) loadHistory().then(again, () => {});
  }
  verBase = was === i ? null : { id: c.id, i };
  const vs = versionList(c), base = verBase ? i : -1;     // marked in place: the minor list, the scroll, the focus stay
  for (const row of $$(".ver-row", modal)) {
    const item = $(".ver-item", row), pin = $(".ver-pin", row), k = +item.dataset.i, on = k === base;
    row.classList.toggle("ver-base", on);
    $(".ver-base-tag", item)?.remove();
    if (on) $(".when", item).insertAdjacentHTML("beforeend", ` <span class="fact ver-base-tag">base</span>`);
    const fresh = new DOMParser().parseFromString(pinButton(vs[k], k, on), "text/html").body.firstChild;
    for (const name of ["aria-pressed", "aria-label", "data-tip"]) pin.setAttribute(name, fresh.getAttribute(name));
  }
  const now = picked ? +picked.dataset.i : -1;
  if (now >= 0 && (!verBase || now !== i)) showVersion(c, now);
  else if (now < 0 && $("#ver-compare")) $("#ver-compare").innerHTML = `<p class="muted">${verBase ? `Base: ${esc(versionWhen(vs[i]))}. Pick a version to compare with it (↑ ↓).` : "Pick a version to compare (↑ ↓). Pin one (right-click, long-press or its pin) to compare others with it."}</p>`;
  srStatus.textContent = verBase ? `Pinned the ${versionWhen(versionList(c)[i])} version: picked versions are compared with it.` : "Unpinned: picked versions are compared with the current card.";
}
const ITEM_KINDS = new Set(["equip", "fragile equip", "fragile_equip", "active", "heal", "food", "support", "attack", "infliction", "counter", "negation", "deploy", "offense", "protective", "nme"]);   // an item's kinds: no timeline reads them (AutoCroissant discord_chain ITEM_KINDS)
const STAT_KEYS = ["hp", "def", "atk", "spd"];
const lineOf = x => (x && STAT_KEYS.every(k => Number.isInteger(x[k])) ? STAT_KEYS.map(k => x[k]) : null);
/** A version's fields for the comparison: {name, stars, types, stats [4], ability}, undefined where it has none known */
function fieldsAt(c, vs, i) {
  const v = vs[i], item = ["item", "aux item", "nme"].includes(c.type);
  const kinds = t => (item ? (t || []).filter(x => !ITEM_KINDS.has(String(x).toLowerCase())) : t);
  if (v.early) {
    const f = v.fields || {};
    return { name: f.name, stars: f.stars, types: f.types && kinds(f.types), stats: lineOf(f.stats) || undefined, ability: f.ability };
  }
  const now = { name: c.name, stars: c.stars, types: kinds(c.types || []), stats: c.hp != null ? STAT_KEYS.map(k => c[k] ?? 0) : null, ability: c.ability || "" };
  if (i === 0) return now;
  // an older version here: its text then; stars, stats and types rolled back through the card's recorded changes after it
  const out = { name: undefined, stars: now.stars, types: now.types && [...now.types], stats: now.stats && [...now.stats], ability: textAt(c, v.ts) ?? undefined };
  const bo = balanceOf(c), A = S.analytics || S.cardBal.get(bo.id) || (versionsIn(bo) ? { cards: {} } : null);   // its versions file's row
  const rows = (A?.cards?.[bo.id]?.changes || []).filter(r => !r.early && r.ts > v.ts + 3600);
  if (!A) { out.stars = out.types = out.stats = undefined; return out; }
  for (const r of rows) {                                // newest first: each undone
    if (r.approx && Math.abs(r.ts - v.ts) < 86400) { if (r.stats) out.stats = undefined; if (r.stars) out.stars = undefined; if (r.types) out.types = undefined; continue; }
    if (r.stats && out.stats !== undefined) out.stats = r.stats[0] ? [...r.stats[0]] : null;
    if (r.stars && out.stars !== undefined) out.stars = r.stars[0];
    if (r.types && out.types) { const t = [...out.types]; for (const x of r.types.add || []) { const k = t.indexOf(x); if (k >= 0) t.splice(k, 1); } out.types = kinds(t.concat(r.types.drop || [])); }
    if (r.lines || r.kind) out.stats = undefined;       // a creature count or kind changed: its stats aren't one line
  }
  return out;
}
const typeList = t => (t.length ? t.map(x => esc(String(x).replace(/_/g, " "))).join(", ") : "none");
/** What changed from version a (older) to b, field by field */
function changesHtml(c, vs, a, b) {
  const x = fieldsAt(c, vs, a), y = fieldsAt(c, vs, b), wa = esc(versionWhen(vs[a])), wb = esc(versionWhen(vs[b]));
  const unknown = (p, q) => (p === undefined && q === undefined ? "not known for either version" : `not known for the ${p === undefined ? wa : wb} version`);
  const rows = [];
  const row = (label, html) => rows.push(`<li><span class="ver-ch-k">${label}</span> ${html}</li>`);
  if (x.name !== undefined || y.name !== undefined) row("Name", x.name === undefined || y.name === undefined ? unknown(x.name, y.name) : norm(x.name) === norm(y.name) ? `same (${esc(y.name)})` : `${esc(x.name)} → <b>${esc(y.name)}</b>`);
  row("Stars", x.stars === undefined || y.stars === undefined ? unknown(x.stars, y.stars) : x.stars === y.stars ? `same (${y.stars ?? "none"})` : `${x.stars ?? "none"} → <b>${y.stars ?? "none"}</b>`);
  if (c.hp != null || x.stats || y.stats) row("Stats", x.stats === undefined || y.stats === undefined ? unknown(x.stats, y.stats) : !x.stats || !y.stats ? `${x.stats ? x.stats.join("/") : "none"} → <b>${y.stats ? y.stats.join("/") : "none"}</b>`
    : x.stats.every((n, k) => n === y.stats[k]) ? `same (${y.stats.join("/")})` : STAT_KEYS.map((k, n) => (x.stats[n] === y.stats[n] ? "" : `${k.toUpperCase()} ${x.stats[n]} → <b class="${y.stats[n] > x.stats[n] ? "diff-up" : "diff-down"}">${y.stats[n]}</b>`)).filter(Boolean).join(", "));
  if (x.types === undefined || y.types === undefined) row("Types", unknown(x.types, y.types));
  else {
    const add = y.types.filter(t => !x.types.includes(t)), drop = x.types.filter(t => !y.types.includes(t));
    row("Types", !add.length && !drop.length ? `same (${typeList(y.types)})` : [add.length ? `+${typeList(add)}` : "", drop.length ? `−${typeList(drop)}` : ""].filter(Boolean).join(" "));
  }
  const known = x.ability !== undefined && y.ability !== undefined, same = known && sameAbility(x.ability, y.ability);   // a minion label beside a blank: no change
  row("Ability", !known ? unknown(x.ability, y.ability) : same ? "same" : !y.ability ? "removed" : !x.ability ? "added" : "changed (changes highlighted)");
  const text = known && !same && y.ability ? `<div class="ver-text"><div>${diffWords(x.ability, y.ability)}</div></div>` : "";
  return `<div class="ver-changes"><div class="muted">Changes from the ${wa} version to the ${wb} version</div><ul class="ver-ch">${rows.join("")}</ul>${text}</div>`;
}
/** Two versions in the compare view (compare.js: 2-up, Swipe, Onion skin, Difference; the older left, the list being
 *  newest first: the higher index), and their changes */
let cmpAt = { swipe: 50, onion: 50 }, cmpMode = null;  // the divider, the opacity and the mode picked here (storage blocked too), kept from one pick to the next
function compareHtml(c, vs, base, i) {
  const [a, b] = base > i ? [base, i] : [i, base];
  const side = k => {
    const w = vs[k], tags = `${k === base ? ` <span class="fact ver-base-tag">base</span>` : ""}${k === 0 ? ` <span class="fact">current</span>` : ""}`;
    const cap = `${esc(versionWhen(w))}${w.early ? ` · ${earlyBadge(w)}` : ""}${w.author ? ` · ${esc(w.author)}` : ""}${w.channel ? ` · #${esc(w.channel)}` : ""}${tags}`
      + (w.sha ? commitAfter(S.versions.repo, w.sha, `Commit for the ${date(w.ts)} image version`, w.path) : "");
    const alt = `${c.name}, ${k === 0 ? "current version" : `version ${versionWhen(w)}`}`;
    const pic = w.early ? (w.img ? `<a href="${esc(w.img)}" target="_blank" rel="noopener"><img src="${esc(w.img)}" data-early alt="${esc(alt)}" draggable="false"${w.w ? ` width="${w.w}" height="${w.h}"` : ""}></a>` : `<div class="empty">No picture</div>`)
      : k === 0 ? `<img src="${curImg(c)}" alt="${esc(alt)}" draggable="false">`
      : `<a href="${esc(versionUrl(w))}" target="_blank" rel="noopener"><img src="${esc(versionCopy(c, w))}" data-png="${esc(versionUrl(w))}" alt="${esc(alt)}" draggable="false"></a>`;
    return { pic, cap, when: versionWhen(w), base: k === base, size: w.early ? (w.w ? [w.w, w.h] : null) : c.tw ? [c.tw, c.th] : null,
      own: w.early && w.w ? [w.w, w.h] : null, none: !!w.early && !w.img };   // own: a timeline picture's size (this repo's: copies)
  };
  const [x, y] = [side(a), side(b)];
  return `${compareView(cmpMode ?? pref(MODE_KEY), x, y, boxRatio([x.size, y.size]), cmpAt)}${changesHtml(c, vs, a, b)}`;
}
const cmpSwipe = (box, x) => {                          // the divider at x (0-100)
  cmpAt.swipe = x; box.style.setProperty("--x", `${x}%`);
  const sw = $(".ver-swipe", box);
  if (sw) for (const [k, v] of Object.entries(swipeAria(x, sw.dataset.a, sw.dataset.b))) sw.setAttribute(k, v);
};
modal.addEventListener("input", e => {
  const r = e.target; if (!r.matches?.(".ver-onion")) return;
  const box = r.closest(".ver-cmp"), v = +r.value;
  cmpAt.onion = v; box.style.setProperty("--op", String(v / 100)); const out = $("output", r.parentElement); if (out) out.textContent = `${v}%`;
});
// the divider: a mouse press moves it there and drags; a finger drags it only once it goes sideways (up or down the page
// scrolls, touch-action pan-y) or a tap puts it there
let swiping = null;                                      // {id, pics, x, y, on}: the pointer on the Swipe box
const swipeTo = (pics, clientX) => { const r = pics.getBoundingClientRect(); cmpSwipe(pics.closest(".ver-cmp"), pctAt(clientX, r.left, r.width)); };
modal.addEventListener("pointerdown", e => {
  const pics = e.target.closest?.(".ver-cmp[data-mode='swipe']:not(.ver-lack) .ver-pics");
  if (!pics || (e.pointerType === "mouse" && e.button !== 0)) return;
  swiping = { id: e.pointerId, pics, x: e.clientX, y: e.clientY, on: e.pointerType === "mouse" };
  if (!swiping.on) return;
  e.preventDefault(); pics.setPointerCapture(e.pointerId); swipeTo(pics, e.clientX);
  $(".ver-swipe", pics)?.focus({ preventScroll: true });
});
modal.addEventListener("pointermove", e => {
  const s = swiping; if (s?.id !== e.pointerId) return;
  if (!s.on) {
    const dx = Math.abs(e.clientX - s.x), dy = Math.abs(e.clientY - s.y);
    if (dy > 4 && dy >= dx) { swiping = null; return; }  // a scroll
    if (dx < 6) return;
    s.on = true; $(".ver-swipe", s.pics)?.focus({ preventScroll: true });
  }
  swipeTo(s.pics, e.clientX);
});
modal.addEventListener("pointerup", e => {
  const s = swiping; if (s?.id !== e.pointerId) return;
  if (!s.on && Math.abs(e.clientX - s.x) < 6 && Math.abs(e.clientY - s.y) < 6) { swipeTo(s.pics, e.clientX); $(".ver-swipe", s.pics)?.focus({ preventScroll: true }); }   // a tap
  swiping = null;
});
for (const end of ["pointercancel", "lostpointercapture"]) modal.addEventListener(end, e => { if (swiping?.id === e.pointerId) swiping = null; });
// ---- revert (editors): a History or Image versions "Revert to this version", the card's files as they were at that
// version's commit (edit.js revertCard). A picture-only duplicate's texts are its original's PSD's: no Revert there
const canRevert = c => editing() && (!c.dup || !!c.variantOf || pictureNumber(c.psd, c.png) !== null);
/** c's PNG path at commit ref (time ts): its image version there or the newest before it (renames followed), else today's */
const pngAt = (c, ref, ts) => { const vs = versionList(c).filter(v => v.sha); return (vs.find(v => v.sha.startsWith(ref)) || vs.find(v => v.ts <= ts) || vs[vs.length - 1])?.path || c.png; };
const historyOf = c => historyHtml(c, S.data.repo, c.historyShas || S.history?._shas, canRevert(c), (ref, ts) => pngAt(c, ref, ts));
// ---- balance: the card's standing among its star level and its recorded changes (balance.js)
const balanceOf = c => (c.dup ? S.byId.get(c.dup) || c : c);         // a duplicate shows its original's
const hasBalance = c => !!balanceOf(c).balance;
function balanceHtml(c, part = "balance") {          // part: "balance" (the line) or "changes" (the recorded changes)
  if (!hasBalance(c)) return "";
  const o = balanceOf(c), A = S.analytics || (Bal && S.cardBal.get(o.id));   // all cards', else its versions file's
  if (!A) return part === "balance" ? `<h3>Balance</h3><p class="muted">Loading…</p>` : "";
  const texts = o.hv && !o.history ? null : (o.history || []).map(v => v.ability).concat(o.ability || "");
  return (part === "balance" ? Bal.balanceBlock : Bal.changesBlock)(c, A, { texts, repo: S.data.repo, pathAt: (ref, ts) => pngAt(o, ref, ts) });
}
function closeModal() {
  if (modal.hidden) return;
  verBase = null;
  nearby.disconnect();
  modal.hidden = true; modal.innerHTML = ""; document.body.style.overflow = ""; shut();
  document.title = "Impossibility Simulator · Card Browser";
}

// ---- rulebook --------------------------------------------------------------------------------------
// site/rulebook's chapters, drawn by rulebook.js. A chapter just published from the rulebook editor (rulebook-edit.js)
// shows its sent text until the build has it (RB_SENT, for an hour); its new pictures come from the commit meanwhile.
const RB_SENT = "rulebook-sent";
function bookChapters() {
  let sent = null;
  try { sent = JSON.parse(localStorage.getItem(RB_SENT) || "null"); } catch { /* none */ }
  const same = sent && sent.chapters.length === S.book.built.length && sent.chapters.every((c, i) => c.file === S.book.built[i].file && c.source === S.book.built[i].source);
  if (sent && (same || Date.now() - sent.at > 3600e3)) { localStorage.removeItem(RB_SENT); sent = null; }   // built, or stale
  S.book.sent = sent;
  S.book.chapters = (sent ? sent.chapters : S.book.built).map(c => ({ ...c, ast: RB.parse(c.source) }));
  for (const c of S.book.chapters) c.text = bookFold(`${c.title}\n${RB.plainText(c.ast)}`);
  return S.book.chapters;
}
let cardNames = null;                                    // ![[Card]] and [[Card]]: printed title or file name, any case
const cardByName = name => {
  if (!cardNames) { cardNames = new Map(); for (const c of S.all) for (const k of [c.name, c.key]) if (k && !cardNames.has(norm(k))) cardNames.set(norm(k), c); }
  return cardNames.get(norm(name)) || null;
};
/** a rulebook picture's file by name, with or without its extension ("kirby-sleepy" for a mascot) */
const bookFile = f => (S.book.images[f] || S.book.sent?.images?.includes(f) ? f
  : Object.keys(S.book.images).find(k => k.replace(/\.\w+$/, "") === f.replace(/\.\w+$/, "")) || S.book.sent?.images?.find(k => k.replace(/\.\w+$/, "") === f) || f);
function bookCtx(extra = {}) {
  const imgs = S.book.images, sent = S.book.sent;
  return {
    render: t => S.renderer.render(t, { links: false, terms: !!extra.terms }), icon: t => S.renderer.icon(t), card: cardByName, cardImg: c => img(c, 360),
    imgUrl: f => { const k = bookFile(f); return imgs[k] ? `${RB.IMG_DIR}${encodeURIComponent(k)}?v=${imgs[k][2]}`
      : sent?.images?.includes(k) ? `https://raw.githubusercontent.com/${S.data.repo}/${sent.sha}/site/rulebook/img/${encodeURIComponent(k)}` : RB.IMG_DIR + encodeURIComponent(k); },
    size: f => imgs[bookFile(f)]?.slice(0, 2) || null, shape: f => imgs[bookFile(f)]?.[3] || null, chapters: S.book.chapters, ...extra,
  };
}
// a chapter's HTML in the book view, kept while what it draws from is the same (a search draws the book on each key)
const chapterMemo = new WeakMap();
function chapterHtml(c, ctx) {
  const key = [ctx.chapters, ctx.editable, ctx.terms, S.renderer, S.book.sent, S.book.images], had = chapterMemo.get(c);
  if (had?.key.every((v, i) => v === key[i])) return had.html;
  const html = RB.chapterHtml(c, ctx);
  chapterMemo.set(c, { key, html });
  return html;
}
// the built cover's smaller copies (build_site cover_copies), for its 260 px in the book view
const coverSet = ctx => { const k = bookFile("cover"), im = S.book.images[k];
  return im && S.book.cover.length ? ` srcset="${S.book.cover.map(([w, f]) => `${RB.IMG_DIR}${encodeURIComponent(f)} ${w}w`).join(", ")}, ${esc(ctx.imgUrl(k))} ${im[0]}w" sizes="260px"` : ""; };
const pdfUrl = () => `https://github.com/${S.data.repo}/blob/${S.data.branch}/TTS/Rulebook/Rulebook.pdf`;   // AutoCroissant rulebook_pages
let rulesAt = "", spy = null;                            // the rulebook hash last scrolled to: a re-render stays put
function renderRules(r) {
  if (!S.book) {
    view.innerHTML = `<div class="loading">Loading the rulebook…</div>`;
    whenLoaded(loadBook(), "the rulebook", () => { if (parseHash().name === "rules") renderRules(parseHash()); });
    return;
  }
  if (r.arg === "print") { renderSheets(); return; }
  const page = bookPage(r.params.get("q") || "", S.book.chapters);
  if (page && ![qInput, $("#rules-q")].includes(document.activeElement)) {   // an old page's link: its chapter (typed: a search)
    const h = `#/rules/${page.id}`; rulesAt = ""; history.replaceState(history.state, "", h); renderView(parseHash(), h); return;
  }
  const typed = bookFold((r.params.get("q") || "").trim()), chapters = S.book.chapters, x = typed && bookTag(typed, chapters);
  const d = !x && typed && bookDuration(typed, (r.params.get("q") || "").trim(), chapters);   // "2t1 stuffed": [x]t[y] or stuffed
  const a = !x && !d && typed && bookAbbr(typed, chapters);   // "os": as a word, not in "most"
  let q = d ? (d.found ? [d.row, d.rest] : d.row) : !x ? a || typed : x.printed ? [x.tag.toLowerCase(), x.row] : x.row;   // "(1gcd)": it or (XGCD); "(2pg)": (XPG)
  if (document.activeElement !== qInput) qInput.value = "";
  let hit = q && bookRe(q), shown = q ? chapters.filter(c => bookHit(hit, c.text)) : chapters;
  const ctx = bookCtx({ editable: editing(), terms: !q }), banned = S.data.banlist, can = editing(), top = scrollY === 0 && !S.restoring;   // before the view goes (see renderCards)
  const bans = !q || banHit(q, hit, banned), label = c => `${Number(c.num) ? `${Number(c.num)}. ` : ""}${esc(c.title)}`;   // the ban list: in the results too
  const found = [shown.length || !bans ? `${shown.length} chapter${shown.length === 1 ? "" : "s"}` : "", q && bans ? "the Constructed ban list" : ""].filter(Boolean).join(" and ");
  const mention = `${found[0].toUpperCase()}${found.slice(1)} mention${shown.length + (q && bans ? 1 : 0) === 1 ? "s" : ""}`;
  const term = q ? bookTerm(r.params.get("q"), chapters) : "";
  const apart = q && !x && !d && !term && !shown.length && !bans ? bookApart(typed, chapters) : null;   // "cooldown negated": the lines with both words
  const fix = q && !x && !d && !shown.length && !bans && !apart ? bookRespell(typed, chapters, banned) : null;   // "defence": defense's chapters
  if (apart) { q = apart.words; hit = bookRe(q); shown = apart.chapters; }
  view.innerHTML = `<div class="rules${q ? " rb-searching" : ""}">
    <nav class="toc" aria-label="Rulebook chapters"><input type="search" id="rules-q" placeholder="Search the rulebook…" value="${esc(r.params.get("q") || "")}" style="width:100%;margin-bottom:8px;padding:7px 10px;border-radius:8px;border:1px solid var(--border-strong);background:var(--surface)">
      ${chapters.map(c => `<a href="#/rules/${c.id}" data-scroll="${c.id}" data-toc="${c.id}">${label(c)}</a><div data-subs="${c.id}" hidden>${RB.sectionsOf(c).map(x => `<a class="sub" href="#/rules/${c.id}/${x.anchor.slice(c.id.length + 2)}" data-scroll="${x.anchor}">${esc(x.title)}</a>`).join("")}</div>`).join("")}
      <a href="#/rules" data-scroll="banlist" data-toc="banlist">Constructed ban list</a>
      <a href="#/terms">Terms index</a>
      <div class="toc-tools"><a class="ghost" href="${esc(pdfUrl())}" target="_blank" rel="noopener" title="The rulebook as a PDF (the Tabletop Simulator save's)">PDF</a><a class="ghost" href="#/rules/print" title="The PDF's pages, as the next save update prints them">TTS pages</a><a class="ghost" href="game.txt" target="_blank" rel="noopener" title="Every card and rulebook chapter as one text file">game.txt</a>
        ${appReadOnly() ? "" : `<button type="button" class="ghost" data-action="rb-new" title="${can ? "Write a new chapter" : "Sign in to write a chapter"}">New chapter</button>`}</div></nav>
    <div class="rb rb-book">
      ${q ? `${term}<p class="muted">${apart ? `No rulebook line has “${esc(r.params.get("q"))}” together; ${apart.n} line${apart.n === 1 ? "" : "s"} of ${shown.length} rulebook chapter${shown.length === 1 ? "" : "s"} ${apart.n === 1 ? "has" : "have"} all its words.` : d ? `“${esc(d.word)}” is not printed in the rulebook; its rule [X]T[Y] (${esc(d.says)})${d.found ? ` and “${esc(d.said)}” are` : " is"} in ${found}${d.said && !d.found ? ` (no chapter mentions “${esc(d.said)}”)` : ""}.` : !x ? `${mention} “${esc(r.params.get("q"))}”${a ? ` (${esc(a.meaning)})` : ""}.` : x.printed ? `${mention} “${esc(x.tag)}” (its row ${esc(x.row.toUpperCase())}, with ${esc(x.says)}).` : `“${esc(x.tag)}” is not printed in the rulebook; its row ${esc(x.row.toUpperCase())}, with ${esc(x.says)}, is in ${found}.`}</p>` : `<img class="rb-cover" src="${esc(ctx.imgUrl("cover"))}"${coverSet(ctx)} alt="Impossibility Simulator" width="260" height="462">`}
      ${S.book.sent ? `<p class="muted">Your published rulebook edit shows here until the site rebuilds (about a minute).</p>` : ""}
      ${shown.map(c => `<article class="rb-chapter" id="${c.id}"><div class="rb-tools">${appReadOnly() ? "" : `<button type="button" class="ghost" data-action="rb-edit" data-id="${c.id}" title="${can ? "Edit this chapter" : "Sign in to edit this chapter"}">Edit</button>`}<button type="button" class="ghost" data-action="rb-history" data-path="site/rulebook/${esc(c.file)}" data-title="${esc(c.title)}" title="Every change to this chapter, as a diff">History</button></div>${chapterHtml(c, ctx)}</article>`).join("")
        || (bans ? "" : `<div class="empty">No rulebook chapter mentions that.${fix ? ` Did you mean <a href="#/rules?q=${encodeURIComponent(fix.q)}">${esc(fix.q)}</a> (${fix.n} chapter${fix.n === 1 ? "" : "s"})?` : ""}</div>`)}
      ${bans ? `<article class="rb-chapter rb-extra" id="banlist"><div class="rb-tools">${appReadOnly() ? "" : `<button type="button" class="ghost" data-action="rb-bans" title="${editor.me?.admin ? "Edit the ban list" : "Admins edit the ban list (sign in)"}">Edit</button>`}<button type="button" class="ghost" data-action="rb-history" data-path="${esc(S.data.files.banlist)}" data-title="Constructed ban list" title="Every change to the ban list, as a diff">History</button></div><header class="rb-head"><h2>Constructed ban list</h2></header>
        <div class="rb-panel rb-solo">${banned.notes.map(n => `<p>${esc(n)}</p>`).join("")}</div>
        ${banned.groups.map(g => `<section class="rb-sec"><h3 class="rb-tab">${esc(g.title)}</h3><div class="rb-panel"><div class="rb-bans">${g.entries.map(e => { const c = e.id && S.byId.get(e.id);
          return `<div class="rb-ban">${c ? `<a class="rb-card" href="#/card/${esc(c.id)}" data-card="${esc(c.id)}" title="${esc(c.name)}"><img src="${esc(img(c, 240))}" alt="${esc(c.name)}" loading="lazy" decoding="async"></a>` : ""}
            <b>${c ? `<a class="card-ref" href="c/${encodeURIComponent(c.id)}/" data-card="${esc(c.id)}">${esc(e.name)}</a>` : esc(e.name)}</b>${e.reason ? `<i>${esc(e.reason)}</i>` : ""}</div>`; }).join("")}</div></div></section>`).join("")}</article>` : ""}
    </div></div>`;
  if (q) {                                               // only the blocks that hold it, highlighted
    for (const ch of $$(".rb-chapter", view)) {
      if (ch.id === "banlist" && banName(q)) continue;      // its name: all of it
      const els = $$(":scope > :not(.rb-head):not(.rb-tools)", ch), miss = els.filter(el => !(apart ? bookLines(el).some(apart.holds) : bookHit(hit, bookWords(el))));
      if (miss.length < els.length) for (const el of miss) el.classList.add("rb-hit-none");   // none holds it (its title): all of it
    }
    highlight($$(".rb-chapter", view), q);
    for (const b of $$(".rb-chapter .badge[data-tip]", view)) if (hit.test(badgeWords(b)) && !hit.test(bookFold(b.textContent))) b.classList.add("rb-hit");
    for (const i of $$(".rb-chapter img.tok[alt]", view)) { const w = `[${bookFold(i.alt)}]`; if (!hit.test(w) && bookHit(hit, w)) i.classList.add("rb-hit"); }   // "buff stack": [buffstack]
  }
  // chapters below the first screen drawn once near (style.css) or two at a time while the page is idle; every chapter at
  // once while Back/Forward or a reload restores a place or a redraw starts mid-book (rb-all), so the place lands as before
  view.classList.toggle("rb-all", !top || !!S.placing);
  const book = $(".rb-book", view), idle = window.requestIdleCallback || (f => setTimeout(f, 50));
  const more = () => { if (!book.isConnected) return; const rest = $$(":scope > .rb-chapter:not(.drawn)", book);
    for (const c of rest.slice(0, 2)) c.classList.add("drawn");
    if (rest.length > 2) idle(more, { timeout: 400 }); };
  setTimeout(() => idle(more, { timeout: 400 }), 300);
  // no scroll anchoring (WebKit): a jump past chapters not drawn yet (a scrollbar drag, find in page) draws them at once
  // and keeps the chapter on screen in place by hand
  const keep = () => { const all = book.isConnected && !view.classList.contains("rb-all") ? $$(":scope > .rb-chapter", book) : [];
    const rest = all.filter(c => !c.classList.contains("drawn"));
    if (!rest.length || getComputedStyle(document.documentElement).overflowAnchor === "auto") { removeEventListener("scroll", keep); return; }
    const above = rest.filter(c => c.getBoundingClientRect().top < innerHeight);
    if (!above.length) return;
    const at = all.find(c => c.getBoundingClientRect().bottom > innerHeight / 2) || above[above.length - 1], y = at.getBoundingClientRect().top;
    for (const c of above) c.classList.add("drawn");
    scrollBy(0, at.getBoundingClientRect().top - y); };
  addEventListener("scroll", keep, { passive: true });
  watchToc();
  const [ch, sec] = (r.arg || "").split("/");
  const to = ch && !q && rulesAt !== location.hash ? document.getElementById(sec ? `${ch}--${sec}` : ch) : null;
  if (to) for (const c of $$(":scope > .rb-chapter", book)) { c.classList.add("drawn"); if (c.contains(to)) break; }   // a deep link: nothing above it changes size later
  if (to) settleAt(to);                                  // #/rules/<chapter>[/<section>]
  rulesAt = location.hash;
  const input = $("#rules-q");
  searchBox(input, debounce(() => { setParams({ q: input.value }); const i2 = $("#rules-q"); i2.focus(); i2.setSelectionRange(i2.value.length, i2.value.length); }, 200));
}
// ---- the terms index (#/terms, terms.js, termspage.js) ----
function renderTerms(r) {
  if (!Tp) {
    view.innerHTML = `<div class="loading">Loading the terms…</div>`;
    whenLoaded(loadTerms(), "the terms", () => { if (parseHash().name === "terms") renderTerms(parseHash()); });
    return;
  }
  const counts = new Map(), box = $("#terms-q"), at = document.activeElement === box ? box.selectionStart : -1;
  for (const c of S.cards) if (!c.dup) for (const t of S.renderer.termsIn(c.ability)) counts.set(t, (counts.get(t) || 0) + 1);
  view.innerHTML = Tp.pageHtml({ terms: S.terms, staged: editor.stagedTerms?.() || new Set(), counts, tags: S.data.tagMeanings || {}, q: r.params.get("q") || "", kind: r.params.get("kind") || "",
    cards: S.cards.filter(c => (c.type === "buff" || c.type === "debuff") && !c.dup), chapters: S.book.chapters, render: cardText, can: editing(), readOnly: appReadOnly() });
  const input = $("#terms-q");
  if (at >= 0) { input.focus(); input.setSelectionRange(at, at); }
  searchBox(input, debounce(() => setParams({ q: input.value }), 150));
  if (r.arg && !S.restoring) document.getElementById(Tp.anchorOf(r.arg))?.scrollIntoView({ block: "center" });   // #/terms/Overkill
}
// a deep link's place, again once the book's web fonts are in (they swap in later and move it); not once the reader moves
function settleAt(el) {
  if (el && !document.documentElement.style.getPropertyValue("--top-h")) barSize();   // a page load's jump: the observer's first call comes later
  el?.scrollIntoView();
  if (!el || document.fonts.status === "loaded") return;
  const at = location.hash, moves = ["wheel", "touchstart", "keydown", "pointerdown"];
  let moved = false; const stop = () => { moved = true; };
  for (const t of moves) addEventListener(t, stop, { passive: true, once: true });
  document.fonts.ready.then(() => { for (const t of moves) removeEventListener(t, stop); if (!moved && location.hash === at && el.isConnected) el.scrollIntoView(); });
}
// a link's jump aimed again once it stops (a phone's contents above fold and unfold meanwhile); not once the reader moves
function reaim(el) {
  const at = location.hash, moves = ["wheel", "touchstart", "keydown", "pointerdown"];
  let last = NaN, still = 0, done = false;
  const end = aim => {
    if (done) return; done = true;
    for (const t of moves) removeEventListener(t, off); removeEventListener("scrollend", on);
    if (aim && location.hash === at && el.isConnected) el.scrollIntoView();
  }, off = () => end(false), on = () => end(true);
  for (const t of moves) addEventListener(t, off, { passive: true });
  addEventListener("scrollend", on);                     // else (and no scroll at all): scrollY still for 3 x 100 ms
  const tick = () => { if (done) return; if (scrollY === last) still++; else { last = scrollY; still = 0; } if (still >= 3) end(true); else setTimeout(tick, 100); };
  setTimeout(tick, 100);
}
// the contents follow the reading: the chapter in view is marked and shows its sections
function watchToc() {
  spy?.disconnect();
  const seen = new Map();
  spy = new IntersectionObserver(es => {
    for (const e of es) seen.set(e.target.id, e.isIntersecting ? e.intersectionRect.height : 0);
    const best = [...seen].sort((a, b) => b[1] - a[1])[0];
    if (!best?.[1]) return;
    for (const a of $$(".toc [data-toc]", view)) a.classList.toggle("on", a.dataset.toc === best[0]);
    for (const d of $$(".toc [data-subs]", view)) d.hidden = d.dataset.subs !== best[0];
  }, { rootMargin: "-80px 0px -40% 0px", threshold: [0, .1, .3, .6, 1] });
  for (const el of $$(".rb-chapter", view)) spy.observe(el);
}
// #/rules/print: the TTS pages (rulebook.js paginate), all of them small. #rb-sheet-list holds the pages and every
// chapter, {.web} ones too: the TTS export (AutoCroissant commands/rulebook_pages.py) checks those against main's before
// it screenshots the pages
async function renderSheets() {
  view.innerHTML = `<p class="muted">The rulebook's pages as the Tabletop Simulator save's PDF shows them (1080×1920; the next save update prints them). <a href="${esc(pdfUrl())}" target="_blank" rel="noopener">The PDF</a> · <a href="#/rules">Back to the rulebook</a></p><div class="rb-measure"></div>`;
  const host = $(".rb-measure", view), chapters = RB.printed(S.book.chapters), ctx = bookCtx({ eager: true, chapters });
  const warm = document.createElement("div");             // every picture loaded first: the pages measure them
  warm.className = "rb"; warm.style.cssText = "position:absolute;left:-20000px;top:0;width:1080px";
  warm.innerHTML = chapters.map(c => RB.chapterHtml(c, ctx)).join("");
  document.body.append(warm);
  await Promise.all([...warm.querySelectorAll("img")].map(i => i.decode().catch(() => {})));
  await RB.fontsIn();                                     // the pages' fonts before any measure
  warm.remove();
  if (parseHash().name !== "rules" || parseHash().arg !== "print") return;
  const cover = { cover: ctx.imgUrl("cover") };           // the PDF's first page
  let sheets = RB.paginate(host, chapters, ctx, cover);   // measured at full size, then shown small
  await Promise.all([...host.querySelectorAll("img")].map(i => i.decode().catch(() => {})));
  if ([...host.querySelectorAll(".rb-body")].some(b => b.scrollHeight > b.clientHeight + 1)) sheets = RB.paginate(host, chapters, ctx, cover);   // a picture late: cut again
  host.className = "rb-sheets";
  const list = Object.assign(document.createElement("script"), { type: "application/json", id: "rb-sheet-list" });
  list.textContent = JSON.stringify({ sheets: sheets.map(x => ({ name: x.name, num: x.num })), chapters: S.book.chapters.map(c => [c.file, c.source]) });
  view.append(list);
  document.body.dataset.sheets = String(sheets.length);    // the export waits for this
}
// the rulebook's words as searched: any case, any spaces as one (the bot's \s+), a phone's curly quotes plain
const bookFold = s => straight(s.toLowerCase().replace(/\s+/g, " "));
// the ban list's own names (the bot's BAN_NAMES): all of it, as its title
const banName = q => typeof q === "string" && /^(constructed)?banlist$/.test(q.replace(/[^a-z0-9]/g, ""));
// the ban list in a search: one of its names, or its title, notes, groups, cards or reasons hold the text
const banHit = (q, hit, b) => banName(q)
  || hit.test(bookFold(["Constructed ban list", ...b.notes, ...b.groups.flatMap(g => [g.title, ...g.entries.flatMap(e => [e.name, e.reason || ""])])].join("\n")));
// a folded search's regex (search.js loose: nme finds N.M.E., cant can't, multi hit multi-hit), any spaces between the
// words; an array: any; a bookAbbr: its regex
const bookRe = (q, flags) => new RegExp([].concat(q).map(t => t.re || loose(t, "\\s+", true)).join("|"), flags);
// a folded text holds it: as printed, or with its joined icons as words ([defensive_minion] defensive minion, [buffstack]
// buff stack: iconReadings), as the bot's _book_at
const bookHit = (hit, s) => hit.test(s) || iconReadings(s, true).some(r => hit.test(r));
// a numbered timing tag's X row, and whether the printed book (no {.web} chapter) prints the tag whole ("(2pg)" never;
// "2pg" is not (2PGT)'s), as the bot's x_row and TTS xTag
function bookTag(q, chapters) {
  const m = /^\(?(?:(-?\d+)\/)?(\d+)(cd|gcd|u|pg|pt|pgt)\)?$/.exec(q), tag = m && q.replace(/^\(|\)$/g, "");
  const row = m && `(${m[1] ? "y/" : ""}x${m[3]})`;
  if (!m || !chapters.some(c => bookRe(row).test(c.text))) return null;
  const printed = RB.printed(chapters).some(c => new RegExp(`(?<![\\w/-])${tag}(?![a-z])`).test(c.text));
  return { tag: `(${tag.toUpperCase()})`, row, says: m[1] ? `Y = ${m[1]} and X = ${m[2]}` : `X = ${m[2]}`, printed };
}
// a status duration as cards print it ("2t1") that the printed book never prints as a whole word ("5t1" it does; the 2t
// in e2t is no word): the Status Effects rule [X]T[Y] instead, the other words (as typed: raw) a phrase beside it, as the
// bot's duration_rule and TTS listPages
function bookDuration(q, raw, chapters) {
  const words = q.split(" "), book = RB.printed(chapters), row = "[x]t[y]";
  const at = words.flatMap((w, i) => /^\d+t\d*$/.test(w) && !book.some(c => new RegExp(`(?<![a-z0-9])${w}(?![a-z0-9])`).test(c.text)) ? [i] : []);
  if (!at.length || !chapters.some(c => bookRe(row).test(c.text))) return null;
  const [x, y] = words[at[0]].split("t"), n = (k, s) => `${k} ${s}${Number(k) === 1 ? "" : "s"}`;
  const rest = words.filter((_, i) => !at.includes(i)).join(" "), said = raw.split(/\s+/).filter((_, i) => !at.includes(i)).join(" ");
  return { word: words[at[0]].toUpperCase(), row, says: `X = ${n(x, "turn")}${y ? `, Y = ${n(y, "stack")}` : ""}`, rest, said,
    found: !!rest && chapters.some(c => bookHit(bookRe(rest), c.text)) };
}
// a search no chapter mentions, its misspelled words swapped for the printed book's (search.js respell; ties: the most
// printed; a word the ban list holds stays): { q, n: its chapters }, or null (the bot's book_respelled)
const bookSpell = new WeakMap();
function bookRespell(q, chapters, banned) {
  if (!bookSpell.has(chapters)) bookSpell.set(chapters, spellCounts(RB.printed(chapters).map(c => c.text), false));
  const held = w => { const h = bookRe(w); return chapters.some(c => bookHit(h, c.text)) || !!banned && banHit("", h, banned); };
  const fixed = respell(q, bookSpell.get(chapters), held), hit = fixed && bookRe(fixed);
  const n = fixed ? chapters.filter(c => bookHit(hit, c.text)).length : 0;
  return n ? { q: fixed, n } : null;
}
// a folded line without its list's own markers: the one it starts with ("- ", "2. ", "1) ", "a. ", "2./3. "), and the numbers
// counting on from it ("8. health 9. defense"), as the bot's _unnumbered
function unnumbered(line) {
  for (let own = /^(?:-|(?:\d+\.\/)*(\d+|[a-z])[.)])\s/.exec(line); own; own = /\d/.test(own[1]) && new RegExp(`(?<=\\s)(${Number(own[1]) + 1})[.)]\\s`).exec(line))
    line = line.slice(0, own.index) + line.slice(own.index + own[0].length);
  return line;
}
// a search nothing holds: the lines with all its words in any order (small ones aside), each where a word starts, an
// abbreviation as bookAbbr (sp, never "spent"), one of 1 or 2 letters whole, a number whole and never the list's own; section titles are no lines: { words: for bookRe and highlight, holds: a folded line has
// them, n: the lines, chapters }, or null for fewer than 2 words or no line (the bot's rulebook_words_apart)
const SMALL_WORDS = new Set(("a an the of to in on is are be do does can how what when who which many much i my it its you "
  + "your and or with for if there").split(" "));
function bookApart(q, chapters) {
  const words = [...new Set(q.split(" "))].filter(w => !SMALL_WORDS.has(w))
    .map(w => bookAbbr(w, chapters) || (/^[a-z]{1,2}$/.test(w) ? { re: `(?<![a-z])${w}(?![a-z])` } : { re: `(?<![a-z${/^\d/.test(w) ? "\\d." : ""}])(?:${loose(w, "\\s+", true)})${/\d$/.test(w) ? "(?!\\.?\\d)" : ""}` }));
  if (words.length < 2) return null;
  const each = words.map(w => bookRe(w)), holds = line => { const l = unnumbered(line); return each.every(re => bookHit(re, l)); };
  const lines = chapters.map(c => RB.plainText(c.ast, false).split("\n").filter(l => holds(bookFold(l))).length);
  const n = lines.reduce((a, b) => a + b, 0);
  return n ? { words, holds, n, chapters: chapters.filter((_, i) => lines[i]) } : null;
}
// an abbreviation the Abbreviations chapter defines ("SP = Star Points.", "(OS) = On summon."), typed alone (folded): its
// meaning, and a regex for it whole or its meaning's word it starts ("def": defense), no letter beside; none: null (as
// before), as the bot's book_abbreviation
function bookAbbr(q, chapters) {
  const c = chapters.find(c => (c.title || "").toLowerCase().replace(/[^a-z0-9]/g, "") === "abbreviations");
  for (const [, abbr, meaning] of c ? RB.plainText(c.ast).matchAll(/(?:^|(?<=\. ))\(?([A-Z]+(?:\/[A-Z]+)*)\)?\s*=\s*([^.\n]+)/gm) : []) {
    const low = abbr.toLowerCase();
    if (abbr.length < 2 || low !== q) continue;
    const words = [low, ...meaning.toLowerCase().split(/[^a-z]+/).filter(w => w.startsWith(low) && w !== low)];
    return { meaning: meaning.trim(), re: `(?<![a-z])(?:${words.join("|")})(?![a-z])` };
  }
  return null;
}
// a search that is a term of the terms index or one of its spellings: its words, and where they are from (the bot's _term)
function bookTerm(q, chapters) {
  const name = termNamed(q, S.terms), t = name && S.terms[name], c = t?.see && chapters.find(c => c.id === t.see.split("/")[0]);
  return t ? `<div class="rb-panel"><p><b>${esc(name)}</b>:${/^- /.test(t.x) ? "<br>" : " "}${S.renderer.render(t.x, { links: false })}</p>
    <p>${c ? `<a href="#/rules/${esc(t.see)}">Rulebook: ${esc(c.title)}</a> · ` : ""}<a href="#/terms/${encodeURIComponent(name)}">Terms index</a></p></div>` : "";
}
// an old Photoshop page's name ("11 Abilities4", "08 Global Turn": the bot's 10-25 changelog links): the chapter of that
// number and title (spaces and a first "The" aside), a page number after it
function bookPage(q, chapters) {
  const m = /^(\d\d) (\S.*)$/.exec(q.trim()), f = s => s.replace(/^the\s+/i, "").replace(/\s+/g, "").toLowerCase();
  return m && chapters.find(c => { const t = f(c.title), n = f(m[2]);
    return t && Number(c.num) === Number(m[1]) && n.startsWith(t) && /^\d*$/.test(n.slice(t.length)); }) || null;
}
// a block's words as the chapter list reads them (plainText): badges as typed, icons as [name], card pictures by name,
// each heading, line or cell apart (plainText's lines: "life steal" "dmg dealt", not "stealdmg"); bookLines: its lines,
// a table's row one
const BOOK_BLOCK = /^(?:P|DIV|H[1-6]|LI|UL|OL|TABLE|TR|TD|TH|SECTION|HEADER|ASIDE|FIGURE|FIGCAPTION|BLOCKQUOTE)$/;
const bookWords = el => bookFold(bookText(el)), bookLines = el => bookText(el).split("\n").map(bookFold);
function bookText(el) {
  let s = "";
  const walk = n => { for (let c = n.firstChild; c; c = c.nextSibling) {
    if (c.nodeType === 3) s += c.nodeValue;
    else if (c.nodeType !== 1) continue;
    else if (c.matches(".badge[data-tip]")) s += badgeWords(c);
    else if (c.tagName === "IMG") s += !c.alt ? "" : c.matches(".tok, .tokv") ? `[${c.alt}]` : c.closest(".rb-card") ? c.alt : "";
    else if (c.tagName === "BR") s += "\n";
    else if (BOOK_BLOCK.test(c.tagName)) { const gap = /^T[DH]$/.test(c.tagName) ? " " : "\n"; s += gap; walk(c); s += gap; }
    else walk(c);
  } };
  walk(el);
  return s;
}
// "(OD)" (a timing tag's tip starts with it), "(2 points)" (a cost's: "2 points: ...")
const badgeWords = b => { const t = b.dataset.tip, m = b.classList.contains("cost") ? /^[^:]+(?=:)/.exec(t) : /^\([^)]*\)/.exec(t);
  return bookFold(m ? (m[0][0] === "(" ? m[0] : `(${m[0]})`) : b.textContent); };
function highlight(els, q) {
  const re = bookRe(q, "gi");
  for (const el of els) {
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const nodes = []; while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      const text = node.nodeValue, hits = [...straight(text).matchAll(re)];   // q is straight; same length
      if (!hits.length) continue;
      const frag = document.createDocumentFragment();
      let last = 0;
      for (const h of hits) {
        frag.append(text.slice(last, h.index));
        const m = document.createElement("mark"); m.textContent = text.slice(h.index, h.index + h[0].length); frag.append(m);
        last = h.index + h[0].length;
      }
      frag.append(text.slice(last)); node.replaceWith(frag);
    }
  }
}

// ---- deck builder ----------------------------------------------------------------------------------
const deck = () => D.activeDeck(S.decks);
const deckHas = id => { const d = deck(); return !!d && (d.cards.includes(id) || d.field === id); };
function updateDeckCount() { const d = deck(); const n = d ? d.cards.length + (d.field ? 1 : 0) : 0; $("#deck-count").textContent = n ? String(n) : ""; }
function toggleDeck(id) {
  const c = S.byId.get(id), d = deck();
  if (!c || !d) return;
  if (deckHas(id)) { D.removeCard(d, id); toast(`Removed ${c.name} from “${d.name}”`); }
  else { const err = D.addCard(d, c, S.byId); if (err) { toast(err); return; } toast(`Added ${c.name} to “${d.name}”${c._banned ? " (banned in constructed!)" : ""}`); }
  D.saveDecks(S.decks); updateDeckCount(); refresh(id);
}
function renderDeck(r) {
  S.shared = r.arg ? D.decode(r.arg) : null;
  if (r.arg && !S.shared) { toast("That hand's share link is broken or cut short, so here is your own hand"); S.renderedHash = S.listHash = "#/deck"; history.replaceState(history.state, "", `${ROOT}#/deck`); }   // never the shared hand
  else if (S.shared) D.canon(S.shared, S.byId);
  const d = S.shared || deck();
  const readOnly = !!S.shared;
  if (!readOnly) loadPick().catch(() => {});             // the picker, before a "+" asks for it
  const v = D.validate(d, S.byId, S.banned);
  const slot = (c, label, tier) => c
    ? `<div class="slot filled${v.badCards.has(c.id) ? " bad" : ""}" data-open="${c.id}" title="${esc(c.name)}">${c.img ? `<img loading="lazy" decoding="async" ${imgAttrs(c, 130)} alt="${esc(c.name)}">` : ""}<a class="slot-name" href="c/${encodeURIComponent(c.id)}/" data-open="${c.id}">${esc(c.name)}</a>${readOnly ? "" : `<button type="button" class="x" data-action="deck-remove" data-id="${c.id}" aria-label="Remove ${esc(c.name)}">✕</button>`}</div>`
    : `<button type="button" class="slot" data-action="pick" data-tier="${tier}" ${readOnly ? "disabled" : ""}>+ ${esc(label)}</button>`;
  const cards = d.cards.map(id => S.byId.get(id)).filter(Boolean);
  const groups = D.HAND.map(g => `<div class="tier-title"><span>${g.label}</span><span class="muted">${cards.filter(c => c.type === g.kind).length} / ${g.tiers.reduce((s, [, n]) => s + n, 0)}</span></div>
    ${g.tiers.map(([st, n]) => { const have = cards.filter(c => c.type === g.kind && c.stars === st);
      return `<div class="muted" style="margin:8px 0 4px">${st}★ <span class="stars">${stars(st)}</span> · ${have.length}/${n}</div><div class="slots">${Array.from({ length: Math.max(n, have.length) }, (_, i) => slot(have[i], `${st}★ ${g.kind}`, `${g.kind}:${st}`)).join("")}</div>`; }).join("")}`).join("");
  const stray = cards.filter(c => !D.groupOf(c) || !D.need(c.type, c.stars));
  const field = S.byId.get(d.field);
  const counts = { banned: cards.filter(c => S.banned.has(c.id)).length };
  view.innerHTML = `<div class="deck">
    <section>
      ${readOnly ? `<div class="panel"><b>Shared hand: ${esc(d.name)}</b> · ${noted(`${v.count}/${v.slots} cards`, D.CHECK_TIP)} <button type="button" class="primary" data-action="save-shared">Save a copy to my decks</button></div>` : ""}
      <div class="panel"><h3>${readOnly ? "" : `<input id="deck-name" value="${esc(d.name)}" aria-label="Deck name" style="font:inherit;font-weight:700;background:transparent;border:0;color:inherit;width:100%">`}</h3>
        <p class="muted">7 creatures and 10 items, one of each, none banned, plus an optional field card (≤${D.FIELD_MAX_STARS}★) for the shop.</p>
        ${groups}
        <div class="tier-title"><span>Field card (optional)</span><span class="muted">${field ? 1 : 0} / 1</span></div>
        <div class="slots">${slot(field, `field card (≤${D.FIELD_MAX_STARS}★)`, "field")}</div>
        ${stray.length ? `<div class="tier-title"><span>Not allowed in a hand</span></div><div class="slots">${stray.map(c => slot(c)).join("")}</div>` : ""}
      </div>
    </section>
    <aside>
      <div class="panel"><h3>${v.complete ? "✅ Legal hand" : `Checks · ${noted(`${v.count}/${v.slots} cards`, D.CHECK_TIP)}`}</h3><ul class="checks">${v.checks.map(c => `<li class="${c.ok ? "ok" : "err"}">${c.ok ? "✓" : "✗"} ${esc(c.text)}</li>`).join("")}</ul>
        ${cards.length ? `<p class="muted">${noted("Average total stats", "Mean HP + DEF + ATK + SPD of the hand's cards with stats; field card left out")}: ${(cards.filter(c => c.hp != null).reduce((s, c) => s + total(c), 0) / Math.max(1, cards.filter(c => c.hp != null).length)).toFixed(1)} · banned: ${counts.banned}</p>` : ""}</div>
      ${readOnly ? "" : `<div class="panel"><h3>Build</h3><div class="actions">
        <button type="button" data-action="deck-random" title="Fill the rest of the hand with random legal cards">Fill randomly</button>
        <button type="button" class="danger" data-action="deck-clear">Clear</button></div></div>`}
      <div class="panel"><h3>Share & export</h3><div class="actions">
        <button type="button" data-action="deck-share">Copy share link</button>
        <button type="button" data-action="deck-discord" title="Card names as links, ready to paste">Copy for Discord</button>
        <button type="button" data-action="deck-copy-text">Copy as text</button>
        <button type="button" data-action="deck-tts" title="Tabletop Simulator saved object">Download for TTS</button>
        <button type="button" data-action="deck-print">Print proxies</button></div>
        <p class="muted">TTS: save the .json to Tabletop Simulator/Saves/Saved Objects, then load it from Objects → Saved Objects. The Tabletop Simulator folder is in Documents/My Games on Windows, ~/Library on a Mac (Finder: Go → Go to Folder) and ~/.local/share on Linux.</p></div>
      ${readOnly ? "" : `<div class="panel"><h3>Import</h3><textarea id="deck-import" placeholder="One card name per line (“Field: name” for the field card)"></textarea>
        <div class="actions"><button type="button" data-action="deck-import">Import as new deck</button></div></div>
      <div class="panel"><h3>My decks</h3><div class="deck-list">${S.decks.map(x => { const n = x.cards.length + (x.field ? 1 : 0);
        return `<div class="deck-row"><button type="button" class="${x.id === d.id ? "on" : ""}" data-action="deck-select" data-id="${x.id}" aria-pressed="${x.id === d.id}">${esc(x.name)} <span class="muted">${n}</span></button>
          ${appReadOnly() ? "" : `<button type="button" class="ghost" data-action="deck-publish" data-id="${x.id}"${n ? "" : " disabled"} title="${editing() ? "Publish this hand as a deck, public or private" : "Sign in to publish this hand"}">${editing() ? "Publish…" : "Sign in to publish"}</button>`}</div>`; }).join("")}</div>
        <div class="actions"><button type="button" data-action="deck-new">New</button><button type="button" data-action="deck-dup">Duplicate</button>
        <button type="button" class="danger" data-action="deck-delete" ${S.decks.length < 2 ? "disabled" : ""}>Delete</button></div></div>`}
      <p class="muted">Published decks${publishedCount()} · <a href="#/decks">Browse</a></p>
    </aside></div>`;
  // the name changes in place: a redraw, or a row that grows a line, would move the button being pressed
  const nameInput = $("#deck-name"), row = $(".deck-row .on", view), typed = () => nameInput.value.trim() || "Untitled hand";
  nameInput?.addEventListener("input", () => { row.firstChild.data = `${typed()} `; });
  nameInput?.addEventListener("change", () => {          // by id: another tab's hand change reloads S.decks
    const h = S.decks.find(x => x.id === d.id);
    if (h) { h.name = typed(); D.saveDecks(S.decks); }
    if (h !== d) { renderDeck(parseHash()); return; }    // the other tab's hands: not on the page yet (refresh)
    nameInput.value = h.name; nameInput.blur();          // Enter: out of the box (a phone's keyboard closes)
  });
}
function openPicker(tier) {                              // the shared picker (pick.js) on one tier, in a dialog
  const [kind, st] = tier.split(":");
  const fits = c => (kind === "field" ? c.type === "field" && (c.stars || 0) <= D.FIELD_MAX_STARS : c.type === kind && c.stars === Number(st));
  modal.innerHTML = `<div class="dialog" role="dialog" aria-modal="true" aria-label="Pick a card"><button type="button" class="ghost icon close" data-action="close" aria-label="Close">✕</button>
    <h3>${kind === "field" ? `Pick a field card (≤${D.FIELD_MAX_STARS}★)` : `Pick a ${st}★ ${kind}`}</h3>
    <p class="muted">Banned cards are marked: they make the hand illegal.</p><div id="picker-body"></div></div>`;
  modal.hidden = false; document.body.style.overflow = "hidden";
  const body = $("#picker-body");
  const mount = () => Pick.mount(body, { cards: () => S.cards, filter: c => fits(c) && c.parsed && !deckHas(c.id), kinds: KINDS, kindOf,
    tile: (c, o) => tileHtml(c, { small: true, constructed: true, ...o }),
    onChoose: id => { const err = D.addCard(deck(), S.byId.get(id), S.byId); if (err) toast(err); else { D.saveDecks(S.decks); updateDeckCount(); closeModal(); renderDeck(parseHash()); } } });
  if (Pick) { mount(); return; }
  body.innerHTML = `<div class="loading">Loading…</div>`;
  loadPick().then(() => { if (body.isConnected) mount(); }, e => { if (body.isConnected) body.innerHTML = failBox("the card picker", e); });
}

// ---- stats / changes / compare -------------------------------------------------------------------
let statsJob = 0, statsNarrow = false, statsW = innerWidth;   // narrow: the charts drawn for a phone's panel (stats.js narrowOf)
const statsCtx = () => ({ cards: S.cards, banned: S.banned, icons: S.icons, mentions: S.mentions, byId: S.byId, distPage: S.distPage, season: S.season, seriesMode: S.seriesMode, narrow: statsNarrow });
function renderStatsView(r) {
  if (!St) {                                             // the first open: charts.js
    if (!S.analytics) loadAnalytics().catch(() => {});   // and analytics.json beside it (renderStatsView fills with it)
    view.innerHTML = `<div class="loading">Loading…</div>`;
    whenLoaded(loadCharts(), "the Stats page", () => { const h = parseHash(); if (h.name === "stats") renderView(h, location.hash || hashOf(h)); });
    return;
  }
  const top = scrollY === 0 && !S.restoring, vh = innerHeight;           // before the view goes (see renderCards)
  statsNarrow = St.stats.narrowOf(view);
  St.stats.renderStats(view, statsCtx(), r.params);
  view.classList.toggle("charts-all", !top || !!S.placing);   // Back/Forward, a reload's place, a redraw mid-page: every chart drawn (style.css)
  const onStats = () => parseHash(S.renderedHash).name === "stats";   // a card dialog over Stats: fill it anyway
  const fill = (A = S.analytics) => {                    // Balance needs analytics.json; History goes in with it
    const now = parseHash(S.renderedHash);
    if (now.name !== "stats") return;
    const put = (id, html) => { const slot = $(`#${id}`, view); if (slot) slot.innerHTML = html; };
    if (A) put("stats-balance", Bal.statsHtml(A, statsCtx(), now.params));
    put("stats-history", St.insights.historyHtml(statsCtx(), now.params));
    if (started) drawRest();
  };
  const job = ++statsJob, slot = $("#stats-balance", view);
  // the charts below the first screen drawn two at a time while the page is idle, so a fling down finds them drawn
  const idle = window.requestIdleCallback || (f => setTimeout(f, 50));
  let drawing = false, started = false;
  const more = () => { if (job !== statsJob) return; const rest = $$(".charts > section.chart:not(.drawn)", view);
    for (const s of rest.slice(0, 2)) s.classList.add("drawn");
    if (rest.length > 2) idle(more, { timeout: 400 }); else drawing = false; };
  const drawRest = () => { started = true; if (!drawing) { drawing = true; idle(more, { timeout: 400 }); } };
  setTimeout(drawRest, 300);
  // below the first screen, at the top of the page: after it has painted (also when analytics.json lands before that paint)
  const fillSoon = () => { if (top && slot && slot.getBoundingClientRect().top > vh) requestAnimationFrame(() => setTimeout(() => { if (job === statsJob) fill(); }));
    else fill(); };
  if (S.analytics) fillSoon();
  else {
    $("#stats-balance", view).innerHTML = `<p class="loading">Loading the balance section…</p>`;
    loadAnalytics().then(() => fillSoon(), e => { const slot = $("#stats-balance", view); if (slot && onStats()) slot.innerHTML = `<p class="muted load-error">${esc(failText("the balance section", e))}</p>`; fill(null); });
  }
}
// The reader's place across a width change (a turned phone, a resized window): what sits just under the bar in #view (a
// tile, a row, a paragraph, a Stats chart), noted as the page scrolls, put back at the same spot. Short windows unpin
// the bar (style.css), so a phone's own turn anchored on the bar: every page went to its top. A turn holds the element
// until the reader moves, so turning back lands on it too. After the grid's --tile-h reset; before the Stats redraw
// (next: it keeps the place this puts back).
const turnPlace = (() => {
  const PLACE = ".grid > .tile, tr, section.chart, li, p, h2, h3, h4, figure";
  let w = innerWidth, at = null, raf = 0, held = false, until = 0, tries = 0, under = false;   // under: turned under a card dialog
  const zoomed = () => (window.visualViewport?.scale ?? 1) > 1.01;   // pinched in: the browser's
  const pinned = e => { for (; e && e !== view; e = e.parentElement) if (/^(sticky|fixed)$/.test(getComputedStyle(e).position)) return true; return false; };
  const off = () => { const r = at.el.getBoundingClientRect(); return r.top + at.f * r.height - at.y; };   // from its noted spot
  const soon = () => { raf ||= requestAnimationFrame(note); };
  function note() {
    raf = 0;
    if (innerWidth !== w || zoomed()) return;           // a turn not handled yet
    if (held && at?.el.isConnected) {
      const d = off();
      if (performance.now() < until) { if (Math.abs(d) >= 1) scrollBy(0, d); soon(); return; }   // 1 s: kept there while what's above redraws
      if (Math.abs(d) < innerHeight / 2) return;        // then held until the reader moves
    }
    held = false;
    if (scrollY < 1) { at = null; return; }
    const y0 = Math.max(0, $("header.top").getBoundingClientRect().bottom) + 8;
    let tall = null, guess = false;
    for (const dy of [0, 48, 96]) for (const [fx, dx] of [[0.3, 0], [0.5, 0], [0.5, 16], [0.7, 0]]) {   // below pinned rows (a table's head), past a grid's gaps
      const y = y0 + dy, hit = document.elementFromPoint(innerWidth * fx + dx, y);
      if (!hit || hit === view || !view.contains(hit) || pinned(hit)) continue;
      if (getComputedStyle(hit).contentVisibility === "auto" && hit.firstElementChild?.checkVisibility?.({ contentVisibilityAuto: true }) === false) { guess = true; continue; }   // not drawn yet: its size a guess
      let el = hit.closest(PLACE);
      if (!el || !view.contains(el)) for (el = hit; el.parentElement !== view && getComputedStyle(el).display.startsWith("inline");) el = el.parentElement;
      const r = el.getBoundingClientRect(), p = { el, y, f: r.height ? (y - r.top) / r.height : 0 };
      if (r.height <= innerHeight) { at = p; tries = 0; return; }
      tall ||= p;                                        // a grid's gap, a long section: only if nothing smaller
    }
    if (guess && ++tries < 5) { soon(); return; }       // drawn by the next frame
    tries = 0;
    if (tall) at = tall;
  }
  addEventListener("scroll", soon, { passive: true });
  for (const k of ["wheel", "touchstart", "keydown", "pointerdown"]) addEventListener(k, () => { held = false; }, { capture: true, passive: true });
  addEventListener("resize", () => {
    if (innerWidth === w) return;
    w = innerWidth;
    if (!at?.el.isConnected || zoomed()) return;
    const d = off();
    if (Math.abs(d) >= 1) scrollBy(0, d);
    held = true; until = performance.now() + 1000; under ||= !modal.hidden; soon();
  });
  return {
    soon: () => { held = false; under = false; soon(); },   // a view drawn: its place
    closed: () => { if (under) { under = false; held = true; until = performance.now() + 1000; soon(); } },   // Back's scroll: from before the turn
  };
})();
// a turned phone (across 600 px): each chart drawn again in place for the new width; open tables and the place stay
addEventListener("resize", () => {
  if (!St || innerWidth === statsW) return;
  statsW = innerWidth;
  if (parseHash(S.renderedHash).name !== "stats" || St.stats.narrowOf(view) === statsNarrow) return;
  statsNarrow = !statsNarrow; hideTip();
  const p = parseHash(S.renderedHash).params, box = document.createElement("div"), ctx = statsCtx();
  St.stats.renderStats(box, ctx, p);
  if (S.analytics && $("#stats-balance .charts", view)) $("#stats-balance", box).innerHTML = Bal.statsHtml(S.analytics, ctx, p);
  if ($("#stats-history .charts", view)) $("#stats-history", box).innerHTML = St.insights.historyHtml(ctx, p);
  const at = $$("section.chart", view).find(s => s.getBoundingClientRect().bottom > 0), top = at?.getBoundingClientRect().top;
  for (const s of $$("section.chart[id]", box)) { const old = $(`#${s.id} > .view-chart`, view); if (old) old.innerHTML = $(".view-chart", s).innerHTML; }
  if (at) scrollBy(0, at.getBoundingClientRect().top - top);
});
function distPage(panel, step) {          // a stat distribution's pager: the next or previous page of values (stats.js)
  if (!panel?.dataset.pages) return;
  const pages = panel.dataset.pages.split(",").map(Number), to = pages[pages.indexOf(+panel.dataset.cur) + step];
  if (to == null) return;
  panel.dataset.cur = to; S.distPage[panel.dataset.stat] = to;
  for (const pg of $$(".dist-page", panel)) pg.hidden = +pg.dataset.page !== to;
  const [lo, hi] = to ? [10 * to + 1, 10 * to + 10] : [0, 10];
  $(".dist-range", panel).textContent = `${lo}–${hi}`;
  const had = document.activeElement, btns = $$(".dist-pager button", panel);
  btns.forEach(b => (b.disabled = pages[pages.indexOf(to) + +b.dataset.step] == null));
  if (had?.disabled && btns.includes(had)) (btns.find(b => !b.disabled) || panel).focus();   // a disabled button drops focus: keep it in the panel
}
// the Changes page's category tabs, a row across its top: [hash key, label]; #/changes is the first, #/changes/<key> the others
// (a link to one survives a refresh), and each shows its own sections only
const CHANGE_TABS = [["", "Recently updated"], ["changelog", "Changelog"], ["archive", "Archive"], ["edits", "Database edits"],
  ["parser", "Parser notes"]];
const NEEDS = { "": "recent", changelog: "changelog.json", archive: "archive.json", edits: "edits.json" };   // the data a tab loads first
// a minor fold's lines, drawn on its first open (changelog.js foldHtml; capture: toggle doesn't bubble); the Changelog's
// come from changelog-minor.json, loaded then (a failed load: the next open tries again)
const MINOR = "changelog-minor.json";
// a tab's first screen at once (build_site changelog_heads: its newest pushes, the whole file's counts), its whole file
// loading beside it; then the rest of the blocks appended while the page is idle (no long task; nothing shown moves).
// A filter (?kind=, ?via=) or a place to restore (Back/Forward, a reload) waits for the whole file, as before
const HEADS = { "changelog.json": "changelog-head.json", "edits.json": "edits-head.json" };
let headView = null, restHost = null;                    // the tab drawn from its head: {file, H, host, page}; its rest's
function appendRest(hv, C) {                             // also under a card dialog opened meanwhile
  const edits = hv.file === "edits.json", none = new URLSearchParams(), from = CL.headDrawn(hv.H, C, edits);
  if (from === null) { hv.page(edits ? CL.editsHtml(C, none) : CL.changelogHtml(C, none)); return; }   // not its first blocks: drawn whole
  restHost = hv.host;
  appendParts(hv.host, edits ? CL.editsParts(C, none, from) : CL.changelogParts(C, none, from));
}
// parts (changelog.js changelogParts / editsParts) appended to host in 8 ms slices while the page is idle (without
// requestIdleCallback, Safari: a slice per task; the whole list ends ~5% after a draw at once)
function appendParts(host, parts) {
  const idle = window.requestIdleCallback || (f => setTimeout(f, 0));
  const more = () => {
    if (!host.isConnected) return;
    const end = performance.now() + 8;
    let html = "", p;
    do { p = parts.next(); if (!p.done) html += p.value; } while (!p.done && performance.now() < end);
    if (html) host.insertAdjacentHTML("beforeend", html);
    if (!p.done) idle(more, { timeout: 400 });
  };
  idle(more, { timeout: 400 });
}
// the whole file in already (a fast or cached network, a second visit): its first blocks at once, the rest as above
function firstParts(parts) {
  const end = performance.now() + 8;
  let html = "", n = 0, p;
  do { p = parts.next(); if (!p.done) html += p.value; } while (!p.done && (++n < 9 || performance.now() < end));
  return html;
}
document.addEventListener("toggle", e => { const ul = e.target.open && e.target.matches?.(".cl-minor") && $("ul[data-fold]", e.target);
  if (!ul || !CL || (ul.childElementCount && !$(".load-error", ul))) return;
  const n = +ul.dataset.fold, draw = () => { if (ul.isConnected) ul.innerHTML = CL.foldHtml(n, S.changelog[MINOR]); };
  if (S.changelog[MINOR] || !CL.foldNeeds(n)) return draw();
  ul.innerHTML = `<li class="muted">Loading…</li>`;
  loadChangelog(MINOR).then(draw, err => { if (ul.isConnected) ul.innerHTML = `<li class="load-error">${esc(failText("the minor changes", err, ""))} <a href="javascript:location.reload()">Reload</a></li>`; });
}, true);
function renderChanges(r = parseHash(), held = null) {   // held: the tab a loading page focused, for the loaded redraw
  const tab = CHANGE_TABS.some(([k]) => k && k === r.arg) ? r.arg : "";
  const nav = `<nav class="change-tabs" aria-label="Kinds of changes">${CHANGE_TABS.map(([k, l]) => `<a href="#/changes${k ? `/${k}` : ""}"${k === tab ? ' class="on" aria-current="page"' : ""}>${esc(l)}</a>`).join("")}</nav>`;
  const page = body => {
    const el = document.activeElement;   // a tab had focus from the keyboard (or still has it from the loading page): the chosen one keeps it
    const kept = (held && el === held) || changes.keepsTabFocus(el);
    view.innerHTML = `<div style="max-width:980px;margin:auto">${nav}${body}</div>`;
    held = kept ? $(".change-tabs a.on", view) : null;
    held?.focus();
  };
  const here = () => { const now = parseHash(); return now.name === "changes" && (now.arg || "") === (r.arg || "") ? now : null; };
  const again = () => { const now = here(); if (now) renderChanges(now, held); };
  const file = NEEDS[tab] !== "recent" && NEEDS[tab], C = file && S.changelog[file];
  if (file && !C) {
    const head = !S.restoring && !S.placing && ![...r.params.keys()].length ? HEADS[file] : null, H = head && S.changelog[head];
    if (H) {
      page(file === "edits.json" ? CL.editsHtml(H, r.params) : CL.changelogHtml(H, r.params));
      headView = { file, H, host: view.firstElementChild, page };
    } else page(`<div class="loading">Loading the changelog…</div>`);
    if (head && !H) loadChangelog(head).then(() => { if (!S.changelog[file]) again(); }, () => {});
    loadChangelog(file).then(() => { const hv = headView;   // the whole file: the rest below the head's blocks, else drawn
      if (hv?.file === file && hv.host.isConnected) { headView = null; appendRest(hv, S.changelog[file]); }
      else if (!restHost?.isConnected) again(); },
    e => { if (here()) page(failBox("the changelog", e)); });
    return;
  }
  if (NEEDS[tab] === "recent" && !S.recent) S.recent = new Map(Object.entries(S.data.recent || {}));   // in cards.json (build_site recent_texts): at once
  const updated = `<p class="muted">Site updated ${new Date(S.data.generated).toLocaleString(undefined, { timeZone: TZ, dateStyle: "medium", timeStyle: "short" })} (Pacific), the last build that changed it, from <a href="https://github.com/${esc(S.data.botRepo)}" target="_blank" rel="noopener">${esc(S.data.botRepo)}</a> and <a href="https://github.com/${esc(S.data.repo)}" target="_blank" rel="noopener">${esc(S.data.repo)}</a>.</p>`;
  if (tab === "changelog" || tab === "edits") {
    const parts = tab === "edits" ? CL.editsParts(C, r.params) : CL.changelogParts(C, r.params);
    if (S.restoring || S.placing || [...r.params.keys()].length) { page([...parts].join("")); return; }   // a filter or a place: whole, as before
    page(firstParts(parts));
    restHost = view.firstElementChild; appendParts(restHost, parts);
    return;
  }
  if (tab === "archive") { page(CL.archiveHtml(C.archived, C.repo, r.params)); return; }
  if (tab === "parser") { page(parserNotesHtml() + updated); return; }
  const item = (c, diff = true) => {          // diff: the text change since the last earlier text (history.json's once loaded)
    const last = !diff ? null : c.history?.length ? c.history[c.history.length - 1].ability : S.recent?.get(c.id);
    return `<div class="item">${c.img ? `<img loading="lazy" decoding="async" ${imgAttrs(c, 64)} alt="" data-open="${c.id}">` : "<div></div>"}<div>
      <a href="#/card/${c.id}"><b>${esc(c.name)}</b></a> <span class="muted">${esc(KIND_LABEL[c.type] || c.type)}${c.stars ? ` · ${c.stars}★` : ""}${c.ts ? ` · ${date(c.ts)}` : ""}${c.author ? ` · ${esc(c.author)}` : ""}</span>
      ${last != null && c.ability ? `<div class="ability" style="margin-top:4px;font-size:14px">${diffWords(last, c.ability)}</div>` : ""}</div></div>`;
  };
  const recent = S.cards.filter(c => c.ts).sort((a, b) => b.ts - a.ts).slice(0, 60);
  if (!S.history && recent.some(c => c.hv && c.ability && textChanged(c) && !S.recent.has(c.id))) loadHistory().then(again, () => {});   // a hidden card shown (edit mode)
  page(`<section class="panel"><h3>Recently updated</h3><p class="muted">Text changes highlighted (none when the update kept the text).</p><div class="feed">${recent.map(c => item(c, textChanged(c))).join("")}</div></section>${updated}`);
}
/** The Parser notes tab: the cards the bot hasn't parsed yet, and the parser's notes */
function parserNotesHtml() {
  const unparsed = S.cards.filter(c => !c.parsed), problems = S.cards.filter(c => c.problems && c.problems.length);
  if (!unparsed.length && !problems.length) return `<section class="panel"><h3>Parser notes</h3><p class="empty">Every card is parsed, with no parser notes.</p></section>`;
  return `${unparsed.length ? `<section class="panel"><h3>Not in the card data yet <span class="muted">${unparsed.length}</span></h3><p class="muted">The next card sync adds them.</p>
      <div class="grid" style="--tile:120px">${unparsed.map(c => tileHtml(c, { small: true })).join("")}</div></section>` : ""}
    ${problems.length ? `<section class="panel"><h3>Parser notes <span class="muted">${problems.length}</span></h3><ul>${problems.map(c => `<li><a href="#/card/${c.id}">${esc(c.name)}</a> <span class="muted">${c.problems.map(esc).join(" · ")}</span>${detailsLink(c)}</li>`).join("")}</ul></section>` : ""}`;
}
// the cards #/compare shows: the link's, else the visitor's list
const compareIds = (arg = parseHash().arg) => (arg || S.compare.join(",")).split(",").filter(id => S.byId.has(id)).slice(0, 5);
function renderCompare(r) {
  const ids = compareIds(r.arg);
  if (!ids.length) { view.innerHTML = `<div class="empty">Nothing to compare: press “Compare” (x) on a card.</div>`; return; }
  const cs = ids.map(id => S.byId.get(id)), first = cs[0];
  const delta = (c, k) => { if (c === first || c[k] == null || first[k] == null) return ""; const d = c[k] - first[k]; return d ? ` <span class="${d > 0 ? "diff-up" : "diff-down"}">${d > 0 ? "+" : ""}${d}</span>` : ""; };
  view.innerHTML = `<div class="toolbar"><span class="result-count">Comparing ${cs.length} card${cs.length === 1 ? "" : "s"}</span><button type="button" data-action="share-compare">Copy link</button><button type="button" class="ghost" data-action="compare-clear">Clear</button></div>
    <div class="compare" style="--n:${cs.length}">${cs.map(c => `<div class="col panel">${c.img ? `<img decoding="async" ${G.compareAttrs(S.data.thumbs, c, cs.length)} alt="" data-open="${c.id}">` : ""}
      <h3><a href="#/card/${c.id}">${esc(c.name)}</a></h3><p class="muted">${esc(KIND_LABEL[c.type] || c.type)} ${c.stars ? `· ${c.stars}★` : ""} ${c.series ? `· ${esc(c.series)}` : ""} ${c.subseries ? `· ${esc(c.subseries)}` : ""}</p>
      ${["hp", "def", "atk", "spd"].map(k => c[k] != null ? `<div>${k.toUpperCase()} <b>${c[k]}</b>${delta(c, k)}</div>` : "").join("")}
      ${c.hp != null ? `<div>Total <b>${total(c)}</b>${c === first || first.hp == null ? "" : (d => d ? ` <span class="${d > 0 ? "diff-up" : "diff-down"}">${d > 0 ? "+" : ""}${d}</span>` : "")(total(c) - total(first))}</div>` : ""}
      ${c.ability ? `<div class="ability" style="margin-top:8px">${cardText(c.ability)}</div>` : ""}
      <p><button type="button" class="ghost" data-action="compare-remove" data-id="${c.id}">Remove</button></p></div>`).join("")}</div>`;
}

// ---- published decks (data/decks.json; staged or just-published ones from the editor): #/decks and #/decks/<owner>/<slug>
const publishedCount = () => { const n = S.data.decks; return n && typeof n === "object" ? ` (${+n.public || 0})` : ""; };   // cards.json "decks": the public count without a fetch (the browser lists no private deck)
const deckCtx = () => ({ byId: S.byId, img, validate: d => D.validate(d, S.byId, S.banned) });
const deckPageUrl = (owner, slug) => `${ROOT}decks/${encodeURIComponent(owner)}/${encodeURIComponent(slug)}/`;
const passes = deckPasses();                              // remembered passphrases, sealed with a key that can't leave IndexedDB
const opened = new Map();                                 // "<owner>/<slug>:<ciphertext head>" -> the decrypted payload, for the session
/** Every deck the pages show: the published ones, less those removed in the batch, plus the staged and just-published files. */
function deckList() {
  const pending = editor.pendingDecks(), out = [];
  for (const d of S.decksData ? [...S.decksData.decks, ...S.decksData.private] : []) if (!pending.has(decks.keyOf(d.owner, d.slug))) out.push(d);
  for (const [key, { file, state }] of pending) { const e = file && decks.entryOf(file, key.split("/")[1], S.byId, state); if (e) out.push(e); }
  return out;
}
/** One deck by owner (any case) and slug: an entry, {removed, state} for one leaving with the batch, or null. */
function deckAt(owner, slug) {
  const p = editor.deckOf(owner, slug);
  if (p && !p.file) return { removed: true, state: p.state, owner, slug };
  if (p) return decks.entryOf(p.file, slug, S.byId, p.state);
  return deckList().find(d => d.slug === slug && d.owner.toLowerCase() === owner.toLowerCase()) || null;
}
const hasDecks = () => (+S.data.decks?.public || 0) > 0 || editor.pendingDecks().size > 0;   // else no fetch
const publicDecks = () => deckList().filter(d => !d.private);
/** Cards tab: the published decks a search finds, filled in once decks.json is loaded (the drawn view's search: a
 *  card dialog may be over it). */
function deckHits(q) {
  if (!q.trim() || !hasDecks()) return "";
  if (S.decksData) return decks.searchHitsHtml(publicDecks(), q, deckCtx());
  loadDecks().then(() => { const el = $("#deck-hits"), h = parseHash(S.renderedHash || ""); if (el && h.name === "cards" && (h.params.get("q") || "") === q) el.innerHTML = deckHits(q); }, () => {});
  return "";
}
/** Card page: the public decks holding the card. */
function usingDecks(c) {
  if (!hasDecks()) return "";
  if (S.decksData) return decks.usingHtml(publicDecks(), c.id, deckCtx());
  loadDecks().then(() => { const slot = $("#decks-slot"); if (slot && !modal.hidden && parseHash().arg === c.id) slot.innerHTML = usingDecks(c); }, () => {});
  return "";
}
function decksReady() {
  if (S.decksData) return true;
  view.innerHTML = `<div class="loading">Loading decks…</div>`;
  whenLoaded(loadDecks(), "decks", () => { const h = parseHash(); if (h.name === "decks") renderView(h, location.hash || hashOf(h)); });   // through renderView, so the title follows
  return false;
}
function renderDecks(r) {
  S.deckTitle = ""; S.deckView = null;
  if (r.arg) { renderDeckPage(r); return; }
  if (!decksReady()) return;
  const p = r.params, f = { q: p.get("q") || "", owner: p.get("owner") || "", card: p.get("card") || "", sort: p.get("sort") || "newest", complete: p.get("complete") === "1" };
  view.innerHTML = decks.browserHtml(deckList(), f, { ...deckCtx(), error: S.decksData.error, readOnly: appReadOnly() });
  const input = $("#decks-q");
  searchBox(input, debounce(() => { setParams({ q: input.value }); const i2 = $("#decks-q"); if (i2) { i2.focus(); i2.setSelectionRange(i2.value.length, i2.value.length); } }, 200));
}
function renderDeckPage(r) {
  const [owner, ...rest] = r.arg.split("/"), slug = rest.join("/");
  if (!slug) { location.replace(`#/decks?owner=${encodeURIComponent(owner)}`); return; }       // #/decks/<owner>: that owner's decks
  if (!decksReady()) return;
  const d = deckAt(owner, slug);
  if (!d) { view.innerHTML = decks.missingHtml(); return; }
  if (d.removed) { view.innerHTML = decks.removedHtml(d); return; }
  const me = editor.me, here = () => { const h = parseHash(); return h.name === "decks" && h.arg === r.arg; };
  const ctx = { ...deckCtx(), canEdit: !!me && (me.admin || me.login.toLowerCase() === d.owner.toLowerCase()), hands: S.decks.map(x => ({ id: x.id, name: x.name, n: x.cards.length + (x.field ? 1 : 0) })) };
  const show = full => { S.deckTitle = full.name; S.deckView = full; view.innerHTML = decks.deckPageHtml(full, ctx); };
  if (!d.private) {
    if (!d.state) { S.renderedHash = S.listHash = decks.deckHash(d.owner, d.slug); syncUrl({ name: "decks", arg: `${d.owner}/${d.slug}` }); }   // the share page's URL, the file's spelling
    show(d); return;
  }
  S.deckTitle = "Private deck";
  const deckKey = decks.keyOf(d.owner, d.slug), cacheKey = `${deckKey}:${String(d.data).slice(0, 24)}`, stored = passes.has(deckKey);
  if (opened.has(cacheKey)) { const pl = opened.get(cacheKey); show({ ...d, ...pl, n: decks.countOf(pl), remembered: stored }); return; }
  const subtle = globalThis.crypto?.subtle, passCtx = { canEdit: ctx.canEdit, hands: ctx.hands, noRemember: appReadOnly() };   // the Owner panel sits under the form too: no passphrase needed to unpublish or replace
  if (!subtle) { view.innerHTML = decks.passFormHtml(d, { ...passCtx, noCrypto: true }); return; }
  const form = () => {
    view.innerHTML = decks.passFormHtml(d, passCtx);
    $("#deck-pass").addEventListener("submit", e => { e.preventDefault(); const pass = $("#deck-pass-in").value; if (!pass) return;
      $("#deck-pass button").disabled = true; $("#deck-pass-err").textContent = "Opening…"; tryOpen(pass, !!$("#deck-pass-remember")?.checked, false); });
    $("#deck-pass-in").focus();
  };
  const tryOpen = async (pass, remember, auto) => {
    try { opened.set(cacheKey, await decks.decrypt(subtle, pass, d.owner, d.slug, d)); }
    catch (err) {
      if (auto) passes.forget(deckKey);
      if (!here()) return;
      if (auto) form();                                                                 // the auto-open showed no form yet
      else { $("#deck-pass button").disabled = false; $("#deck-pass-in").select(); }   // keep what was typed and the Remember tick
      $("#deck-pass-err").textContent = auto ? "The remembered passphrase no longer opens this deck" : err.message;
      return;
    }
    if (remember) await passes.save(deckKey, pass).catch(() => toast("This browser can't remember it safely: not remembered"));
    if (here()) rerender();
  };
  if (stored) {
    view.innerHTML = `<div class="loading">Opening the deck…</div>`;
    passes.load(deckKey).then(pass => (pass == null ? here() && form() : tryOpen(pass, false, true)));   // unreadable here: forgotten, the form
    return;
  }
  form();
}
// the deck page's Share, Discord, text, TTS and print act on the deck shown (S.deckView); the deck builder's on the hand
const ttsDownload = d => { D.download(`${d.name.replace(/[^\w\- ]+/g, "") || "hand"}.json`, JSON.stringify(D.ttsSave(d, S.byId, S.data.raw, S.data.pins), null, 2)); toast("Downloaded Tabletop Simulator saved object"); };
const printDeck = d => { if (!D.printSheet(d, S.byId, S.data.raw, S.data.thumbs, ROOT)) toast("Allow pop-ups to print proxies"); };

// ---- people: profiles (data/users.json; staged or just-published ones from the editor) + contributions (data/contributions.json)
function usersReady(name, again) {
  if (S.users && S.contrib && S.decksData) return true;   // S.contrib: with profile.js
  view.innerHTML = `<div class="loading">Loading people…</div>`;
  whenLoaded(Promise.all([loadUsers(), loadContrib(), loadDecks()]), "people", () => { if (parseHash().name === name) again(parseHash()); });
  return false;
}
function renderUser(r) {
  if (!r.arg) { location.replace("#/users"); return; }                                  // #/u alone is the list
  if (r.edit && appReadOnly()) { location.replace(`#/u/${encodeURIComponent(r.arg)}`); return; }
  if (r.edit) {                                                                         // #/u/<login>/edit: the profile editor
    if (editor === IDLE) { view.innerHTML = `<div class="loading">Loading the editor…</div>`; whenLoaded(loadEditor(), "the editor", () => { const h = parseHash(); if (h.name === "u" && h.edit) renderView(h, location.hash || hashOf(h)); }); }
    else editor.profilePage(r.arg);
    return;
  }
  if (!usersReady("u", renderUser)) return;
  const me = editor.me, people = S.contrib.people || [];
  let pending = editor.profileOf(r.arg), published = S.userBy.get(r.arg.toLowerCase()) || null;
  let person = Pf.findPerson(r.arg, people);
  if (!pending && !published && person) {                                               // a credited name: the profile one of its logins made, if any
    const row = Pf.mergeUsers(S.users, editor.pendingProfiles()).find(u => Pf.personOf(u.profile, [person]));
    if (row) { pending = editor.profileOf(row.profile.login); published = S.userBy.get(row.profile.login.toLowerCase()) || null; }
  }
  const profile = pending ? pending.profile : published;
  if (!person && profile) person = Pf.personOf(profile, people);
  const login = pending?.profile?.login || published?.login || person?.key || r.arg;    // the file's spelling: u/<login>/ exists only for it
  if (login !== r.arg) { const to = { name: "u", arg: login, params: r.params }; S.renderedHash = S.listHash = hashOf(to); syncUrl(to); r.arg = login; setTitle(r); }
  const own = !!me && (me.login.toLowerCase() === login.toLowerCase() || !!person?.logins.some(l => l.toLowerCase() === me.login.toLowerCase()));
  const owners = new Set([login, person?.github, ...(person?.logins || [])].filter(Boolean).map(s => s.toLowerCase())), theirs = deckList().filter(d => owners.has(d.owner.toLowerCase()));
  view.innerHTML = Pf.personHtml({ login, profile, person, state: pending?.state || "", removed: !!pending && !pending.profile,
    own, canEdit: own || !!me?.admin, byId: S.byId, cards: S.cards, tile: c => tileHtml(c, { small: true }),
    repo: S.data.repo, titles: S.titles, date, month, kinds: KINDS, kindOf,
    people, site: S.contrib.site || {}, mentions: S.mentions, starKind: r.params.get("stars") || "", mentionedBy: S.mentionedBy, banned: S.banned,
    decks: { public: decks.sortDecks(theirs.filter(d => !d.private)), private: decks.sortDecks(theirs.filter(d => d.private)) }, deckTile: d => decks.deckTileHtml(d, deckCtx()) });
  if (r.params.get("stars") && !$(".p-stars", view)?.dataset.kind) personStars({ name: "u", arg: login, params: r.params }, "");   // an unknown kind: all, out of the address
}
/** The Star levels' kind in the address (u/<login>/?stars=<kind>), without a redraw; the address only while it shows the person. */
function personStars(r, kind) {
  const params = new URLSearchParams(r.params);
  if (kind) params.set("stars", kind); else params.delete("stars");
  const to = { ...r, params };
  S.renderedHash = S.listHash = hashOf(to);
  if (parseHash().name === "u") syncUrl(to);
}
function renderUsers() {
  if (!usersReady("users", renderUsers)) return;
  const me = editor.me, rows = Pf.peopleRows(S.contrib.people || [], Pf.mergeUsers(S.users, editor.pendingProfiles()));
  view.innerHTML = Pf.peopleHtml(rows, { me, hasOwn: !!me && rows.some(r => r.profile && r.profile.login.toLowerCase() === me.login.toLowerCase()),
    since: S.contrib.since, titles: S.titles, date, decks: deckList(), readOnly: appReadOnly() });
  updatePeopleCount(rows.length);
}
// the People tab's counter: the build's count until the table has been made here (pending profiles included)
function updatePeopleCount(n = S.data.peopleCount) { $("#people-count").textContent = n ? String(n) : ""; }
/** Who u/<name>/ is: the profile (pending or published) and the person, as the person page resolves them. */
function personAt(name) {
  const pending = editor.profileOf(name), profile = pending ? pending.profile : S.userBy?.get(name.toLowerCase()) || null, people = S.contrib?.people || [];
  return { profile, state: pending?.state || "", person: Pf.findPerson(name, people) || (profile && Pf.personOf(profile, people)) };
}
function openUserShare(name) {
  const { profile, state } = personAt(name), fav = S.byId.get(profile?.favourite || "");
  showDialog(Pf.shareDialogHtml({ name, url: userUrl(name), text: S.contrib?.previews?.[name] || "", state, native: !!navigator.share,
    image: fav?.img ? img(fav, 360) : "og.jpg", color: fav?.color }));
  $("#share-url").addEventListener("focus", e => e.target.select());
}
const userShare = name => ({ name, url: userUrl(name), person: personAt(name).person, titles: S.titles || new Map(), cards: S.cards, kindOf });
const userDiscord = name => Pf.personDiscord(userShare(name));
const userText = name => Pf.personText(userShare(name));          // no motto or other profile text

// ---- sharing ---------------------------------------------------------------------------------------
const md = s => String(s).replace(/([\\*_~`|[\]])/g, "\\$1");
const mdLink = c => `[${md(c.name)}](<${shareUrl(c.id)}>)`;          // <…> stops Discord's preview
function deckDiscord(d) {
  const v = D.validate(d, S.byId, S.banned), cards = d.cards.map(id => S.byId.get(id)).filter(Boolean), field = S.byId.get(d.field);
  const build = link => [`**${md(d.name)}** · ${v.count}/${v.slots} cards · ${v.complete ? "✅ legal" : "not legal yet"}`,
    ...D.HAND.map(g => { const cs = cards.filter(c => c.type === g.kind).sort((a, b) => a.stars - b.stars); return cs.length ? `**${g.label}:** ${cs.map(link).join(", ")}` : ""; }),
    field ? `**Field:** ${link(field)}` : "", `[Open the hand](<${deckUrl(d)}>)`].filter(Boolean).join("\n");
  const plain = new Set(), link = c => (plain.has(c.id) ? md(c.name) : mdLink(c));
  let text = build(link);
  const cost = c => mdLink(c).length - md(c.name).length;              // Discord's limit: the longest links go plain first, as few as fit
  for (const c of [...cards, field].filter(Boolean).sort((a, b) => cost(b) - cost(a))) { if (text.length <= 2000) break; plain.add(c.id); text = build(link); }
  return text;
}

// ---- interactions ----------------------------------------------------------------------------------
// card id's deck marks, or every card's (another tab's hand): its tile's button, kept tiles too, changed in place with
// the tile's markup; then the open card's button in place (its scroll and an Edit form stay) or the hand again (another
// tab's hand: not while its name is typed or its Import box holds text)
function refresh(id) {
  for (const [k, t] of id ? [[id, gridTiles.get(id)]] : gridTiles) {
    const b = t && $(".add", t.el), c = S.byId.get(k), inDeck = deckHas(k);
    if (!b || !c || b.classList.contains("in") === inDeck) continue;
    b.classList.toggle("in", inDeck); b.textContent = inDeck ? "✓ In deck" : "+ Deck"; t.html = tileHtml(c, { css: t.css });
  }
  const h = parseHash(), b = !modal.hidden && h.name === "card" && $(".card-actions [data-action=deck-toggle]", modal);
  if (b) { const inDeck = deckHas(b.dataset.id); b.classList.toggle("primary", !inDeck); b.firstChild.data = inDeck ? "Remove from deck " : "Add to deck "; }
  else if (h.name === "deck" && (id || !$("input:focus, textarea:focus", view) && !$("#deck-import")?.value)) renderDeck(h);
}
function toast(msg) { toastEl.textContent = msg; toastEl.hidden = false; clearTimeout(toast.t); toast.t = setTimeout(() => (toastEl.hidden = true), 2600); }
/** a toast with an Undo button, up a little longer */
function toastUndo(msg, undo) {
  toast(msg); clearTimeout(toast.t); toast.t = setTimeout(() => (toastEl.hidden = true), 6000);
  const b = Object.assign(document.createElement("button"), { type: "button", className: "toast-undo", textContent: "Undo" });
  b.addEventListener("click", () => { toastEl.hidden = true; undo(); }, { once: true }); toastEl.append(" ", b);
}
function debounce(fn, ms) { let t = 0; const d = (...a) => { clearTimeout(t); t = setTimeout(() => { t = 0; fn(...a); }, ms); }; d.flush = () => { if (t) { clearTimeout(t); t = 0; fn(); } }; d.cancel = () => { clearTimeout(t); t = 0; }; return d; }
// a page's own search box (no form): typing searches; Enter searches now (its redraw focuses the new box) and a phone's
// Search key then closes its keyboard, as the header's
function searchBox(box, run) {
  box.addEventListener("input", run);
  box.addEventListener("keydown", e => { if (e.key !== "Enter" || e.isComposing || e.keyCode === 229) return;   // 229: an IME's commit (Safari)
    run.flush(); const at = document.activeElement; if (at?.id === box.id && matchMedia("(pointer: coarse)").matches) at.blur(); });
}
async function copy(text, what) { try { await navigator.clipboard.writeText(text); toast(`Copied ${what}`); } catch { prompt("Copy:", text); } }
// every dialog: focus moves into it, and back to what had it when it closes (a phone's text box excepted: no keyboard pops up)
let opener = null;
modal.addEventListener("focusin", e => { if (e.relatedTarget && !modal.contains(e.relatedTarget)) opener = e.relatedTarget; });   // from outside; kept through the dialog's redraws
// the page under an open dialog takes no focus (its backdrop already takes the clicks): Tab stays in the dialog.
// #view's inert waits until the dialog has painted, or a key, a tap or a focus under it (restyling all of it slowed
// each open and close); screen readers skip it at once (aria-hidden: no restyle)
let sealing = false, back = null;   // back: who gets focus once a closed dialog's view is live again
function inertNow() { const open = !modal.hidden; if (view.inert !== open) view.inert = open; return open; }
function seal() {
  sealing = false; const o = back, at = document.activeElement, open = inertNow(); back = null;
  if (open || !o || (at && at !== document.body)) return;
  const b = o.isConnected ? o : (o.dataset?.open && $(`[data-open="${CSS.escape(o.dataset.open)}"]`, view)) || null;   // a redrawn grid: the card's new tile
  if (b && !(b.matches("input, textarea") && matchMedia("(pointer: coarse)").matches)) b.focus({ preventScroll: true });
}
function shut() { const open = !modal.hidden;
  for (const el of [$(".skip"), $("header.top")]) if (el) el.inert = open;   // #toast, #tooltip stay out
  view.ariaHidden = open ? "true" : null;
  if (!sealing) { sealing = true; requestAnimationFrame(() => setTimeout(() => sealing && seal())); } }   // after the paint
shut();                                                   // a card page opens with its dialog up
for (const t of ["keydown", "pointerdown"]) document.addEventListener(t, () => sealing && seal(), true);   // a key (Tab, Cmd+A, Cmd+F...) or a tap: before the browser acts
document.addEventListener("pointermove", () => { if (sealing && modal.hidden) seal(); }, true);   // closed: live before a press (an inert view lets it through)
view.addEventListener("focusin", e => { if (!modal.hidden) { seal(); e.target.blur(); $(".dialog", modal)?.focus({ preventScroll: true }); } });   // e.g. a screen reader's move
new MutationObserver(() => {
  const d = $(".dialog", modal), at = document.activeElement;
  if (!modal.hidden) { back = null; if (d && !modal.contains(at)) { if (!d.hasAttribute("tabindex")) d.tabIndex = -1; d.focus({ preventScroll: true }); } shut(); return; }   // after: the opener is known
  back = !at || at === document.body ? opener : null; opener = null; shut();
}).observe(modal, { attributes: true, attributeFilter: ["hidden"], childList: true });   // childList: one dialog swapped for another
function showDialog(html) { modal.innerHTML = `<div class="dialog small" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><button type="button" class="ghost icon close" data-action="close" aria-label="Close">✕</button>${html}</div>`;
  const h = $(".dialog > :is(h2, h3)", modal); if (h) h.id = "dialog-title";   // its heading names it (screen readers)
  modal.hidden = false; }

// the rulebook editor (rulebook-edit.js): a chapter's text beside its page, published as one commit
let rbEditP = null;
function openBookEditor(id, line = null) {
  if (!editing()) { act("edit-hub"); return; }
  withEditor(ed => (rbEditP ||= (early("rulebook-edit.js"), import("./rulebook-edit.js")).catch(e => { rbEditP = null; throw e; })).then(m => m.open({
    id, line, RB, book: S.book, ctx: bookCtx, editor: ed, branch: S.data.branch, modal, toast, closeModal,
    cards: () => S.all.filter(c => !c.hidden).map(c => c.name),
    published: sent => { localStorage.setItem(RB_SENT, JSON.stringify(sent)); bookChapters(); rerender(); },
  })).catch(e => toast(`Couldn't open the rulebook editor (${e.message})`)));
}
// the rulebook History's Revert (rulebook.js openHistory): editors revert a chapter, admins the ban list; that version's
// text as one commit, shown at once as their editors' Publish does (RB_SENT; the ban list in S.data)
const bookDate = d => new Date(d).toLocaleString(undefined, { timeZone: TZ, dateStyle: "medium", timeStyle: "short" });
function bookRevert(path, title) {
  const ban = path === S.data.files.banlist;
  if (!editing() || (ban && !editor.me.admin)) return null;
  return async (c, text) => {
    const when = c.commit.committer?.date || c.commit.author?.date, what = ban ? "the constructed ban list" : `the chapter “${title}”`;
    if (!confirm(`Revert ${what} to its version of ${bookDate(when)} (commit ${c.sha.slice(0, 8)})?\n\nIts current text is replaced by that version's. The later versions stay in its history.`)) return false;
    try {
      const sha = await editor.commit({ [path]: () => text }, `${ban ? "Website edit: constructed ban list" : `Rulebook: ${title}`} reverted to ${stampOf(Date.parse(when) / 1000)}`);
      if (!sha) { toast("Nothing to revert: the current text is that version's"); return false; }
      if (ban) S.data.banlist = banList(text);
      else {
        const file = path.slice(path.lastIndexOf("/") + 1);
        localStorage.setItem(RB_SENT, JSON.stringify({ at: Date.now(), sha, images: S.book.sent?.images || [],
          chapters: S.book.chapters.map(({ ast: _a, text: _t, ...x }) => (x.file === file ? { ...x, source: text, title: RB.parse(text).title.trim() || x.title } : x)) }));
        bookChapters();
      }
      rerender();
      toast("Reverted: the site rebuilds in about a minute");
      return true;
    } catch (e) { toast(`Couldn't revert (${e.message})`); return false; }
  };
}
// the ban list's text as build_site.py parse_banlist reads it: notes, then "Group:" lines, each card "Name - reason"
function banList(text) {
  const out = { notes: [], groups: [] }, find = n => cardByName(n) || cardByName(n.replace(/\(.*?\)/g, ""));
  for (const line of text.split("\n").map(l => l.trim()).filter(Boolean)) {
    const g = out.groups[out.groups.length - 1];
    if (line.endsWith(":")) out.groups.push({ title: line.replace(/:+$/, ""), entries: [] });
    else if (!g) out.notes.push(line);
    else { const [name, ...why] = line.split(" - "); g.entries.push({ name: name.trim(), reason: why.join(" - ").trim(), id: find(name.trim())?.id || null }); }
  }
  return out;
}
// the series chart's views (chart and table) for mode m: stats.js data-show
const showMode = (box, m) => { for (const v of $$("[data-show]", box)) v.hidden = v.dataset.show !== m; };
const actions = {
  "rb-edit": el => openBookEditor(el.dataset.id, el.dataset.line != null ? +el.dataset.line : null),
  "terms-kind": el => setParams({ kind: el.dataset.value }),
  "rb-new": () => openBookEditor(""),
  "rb-history": el => RB.openHistory({ repo: S.data.repo, branch: S.data.branch, path: el.dataset.path, title: el.dataset.title, modal,
    closeModal, dateText: bookDate, revert: bookRevert(el.dataset.path, el.dataset.title) }),
  "rb-bans": () => {                                     // the constructed ban list's editor (admins; rulebook-edit.js openBans)
    if (!editing()) { act("edit-hub"); return; }
    withEditor(ed => {
      if (!ed.me?.admin) { toast("Only admins edit the ban list"); return; }
      (rbEditP ||= (early("rulebook-edit.js"), import("./rulebook-edit.js")).catch(e => { rbEditP = null; throw e; })).then(m => m.openBans({
        banlist: S.data.banlist, path: S.data.files.banlist, editor: ed, modal, toast, closeModal, cards: () => S.all.filter(c => !c.hidden),
        published: list => { S.data.banlist = list; rerender(); },
      })).catch(e => toast(`Couldn't open the ban list editor (${e.message})`));
    });
  },
  "close": () => {
    if ($("#edit-form", modal)) { actions["edit-cancel"](); return; }
    if ($('.bans[data-dirty="1"]', modal)) { $("[data-bans=close]", modal).click(); return; }   // the ban list editor asks
    if (parseHash().name !== "card") { closeModal(); return; }
    if (backing) return;                                 // a twice-pressed Esc: once
    const s = history.state;
    if (!NAV && s?.doc === DOC && s.back > 0 && s.back < history.length) {   // no Navigation API: as many entries back
      const go = backing = {}; history.go(-s.back);
      setTimeout(() => { if (backing === go) { backing = false; location.hash = S.listHash; } }, 1000);   // still here (cut from the history): as before
      return;
    }
    const to = s?.doc === DOC && NAV?.entries().find(x => x.key === s.from);   // Back to the view it was opened from, while the history still has it
    if (!to) { location.hash = S.listHash; return; }
    const here = NAV.currentEntry.key; backing = true;
    NAV.traverseTo(to.key).committed.catch(() => { backing = false; if (NAV.currentEntry?.key === here) location.hash = S.listHash; });   // refused: still here, so as before
  },
  "toggle-param": (el, exclude = false) => { const p = parseHash().params, k = el.dataset.key, cur = vals(p, k), v = el.dataset.value;
    if (!XABLE.has(k) || !el.closest(".browse .filters")) { setParams({ [k]: cur.includes(v) ? cur.filter(x => x !== v) : [...cur, v] }); return; }
    const [inc, exc] = G.flip(cur, vals(p, `x${k}`), v, exclude); setParams({ [k]: inc, [`x${k}`]: exc }); },
  "add-param": el => { const k = el.dataset.key, cur = csv(parseHash().params, k); if (el.value) setParams({ [k]: [...cur, el.value] }); },   // a select that adds to a list
  "select-param": el => { const k = el.dataset.key, o = el.selectedOptions?.[0]?.dataset || {};      // a sort: its direction (default unless the option says)
    const p = parseHash().params;
    if (NOT_KEYS.includes(k) && el.closest(".browse .filters") && !p.get(k) && (p.get(`x${k}`) || S.notPick.has(k))) {   // ≠ on: the pick is excluded
      S.notPick.add(k); setParams({ [`x${k}`]: el.value }); return; }
    setParams({ [k]: el.value, ...(k === "sort" ? { dir: o.dir ?? "" } : {}) }); },
  "not-param": el => { const k = el.dataset.key, p = parseHash().params, inc = p.get(k) || "", exc = p.get(`x${k}`) || "";   // ≠: the select's value in or out
    if (!inc && !exc) { S.notPick[S.notPick.has(k) ? "delete" : "add"](k); rerender(); return; }
    if (inc) S.notPick.add(k); else S.notPick.delete(k);
    setParams({ [k]: exc, [`x${k}`]: inc }); },
  "font-forget": el => { const v = el.dataset.value, p = parseHash().params; S.fontKept = S.fontKept.filter(f => f !== v);
    if (vals(p, "font").includes(v) || vals(p, "xfont").includes(v)) setParams({ font: vals(p, "font").filter(f => f !== v), xfont: vals(p, "xfont").filter(f => f !== v) }); else rerender(); },
  "remove-param": el => { const p = parseHash().params; if (el.dataset.key === "font" || el.dataset.key === "xfont") S.fontKept = S.fontKept.filter(f => f !== el.dataset.value);   // the bar's ✕: gone, as before
    if (el.dataset.value !== undefined) setParams({ [el.dataset.key]: vals(p, el.dataset.key).filter(x => x !== el.dataset.value) }); else setParams({ [el.dataset.key]: "" }); if (el.dataset.key === "q") qInput.value = ""; },
  "clear-filters": () => { const was = S.list; qInput.value = ""; S.notPick.clear(); S.fontKept = []; const fb = $(".browse .font-box", view); if (fb) fb.value = ""; history.replaceState(history.state, "", "#/cards"); renderView(parseHash(), "#/cards"); toResults(was); },
  "range": el => { const p = parseHash().params, k = el.dataset.key, cur = rangeOf(p, k) || [0, S.statMax[k]]; cur[+el.dataset.which] = Number(el.value);
    setParams({ [k]: cur[0] === 0 && cur[1] >= S.statMax[k] ? "" : `${Math.min(...cur)}-${Math.max(...cur)}` }); },
  "flip-dir": () => { const p = parseHash().params; setParams({ dir: isDesc(sortOf(p), p.get("dir")) ? "asc" : "desc" }); },
  "sort-by": el => { const p = parseHash().params, k = el.dataset.key, desc = sortOf(p) === k ? !isDesc(k, p.get("dir")) : isDesc(k, "");   // again: the other way
    setParams({ sort: k, dir: desc === isDesc(k, "") ? "" : desc ? "desc" : "asc" }); },
  "set-pref": el => {
    if (el.dataset.key === "view" && el.dataset.value === "table") { S.selected.clear(); S.selecting = false; }   // the table shows no selection
    try { localStorage.setItem(el.dataset.key, el.dataset.value); } catch { /* storage blocked: the address keeps it */ } setParams({ [el.dataset.key]: el.dataset.value });
  },
  "random-from-list": () => { const l = S.list.length ? S.list : S.cards; location.hash = `#/card/${l[Math.floor(Math.random() * l.length)].id}`; },
  "deck-toggle": el => toggleDeck(el.dataset.id),
  "deck-remove": el => { D.removeCard(deck(), el.dataset.id); D.saveDecks(S.decks); updateDeckCount(); renderDeck(parseHash()); },
  "pick": el => openPicker(el.dataset.tier),
  "deck-random": () => { D.randomFill(deck(), S.cards, S.banned); D.saveDecks(S.decks); updateDeckCount(); renderDeck(parseHash()); },
  "deck-clear": () => { if (!confirm("Remove every card from this deck?")) return; const d = deck(); d.cards = []; d.field = null; D.saveDecks(S.decks); updateDeckCount(); renderDeck(parseHash()); },
  "deck-share": () => copy(deckUrl(S.shared || deck()), "share link"),
  "deck-discord": () => copy(deckDiscord(S.shared || deck()), "hand for Discord"),
  "deck-copy-text": () => copy(D.toText(S.shared || deck(), S.byId), "deck list"),
  "deck-tts": () => ttsDownload(S.shared || deck()),
  "deck-print": () => printDeck(S.shared || deck()),
  // published decks: the deck page's buttons act on the deck shown; Publish… (or Sign in to publish) on the deck builder's saved hands
  "deck-publish": el => withEditor(ed => ed.publishDeck(el.dataset.id)),
  "deck-save-copy": () => { const d = S.deckView; if (!d) return; D.newDeck(S.decks, d.name, d.cards.filter(id => S.byId.has(id)), S.byId.has(d.field) ? d.field : null); updateDeckCount(); toast(`Saved “${d.name}” to your decks`); },
  "deck-page-share": () => { if (S.deckView) copy(deckUrl(S.deckView), "share link"); },
  "deck-page-discord": () => { if (S.deckView) copy(deckDiscord(S.deckView), "hand for Discord"); },
  "deck-page-text": () => { if (S.deckView) copy(D.toText(S.deckView, S.byId), "deck list"); },
  "deck-page-tts": () => { if (S.deckView) ttsDownload(S.deckView); },
  "deck-page-print": () => { if (S.deckView) printDeck(S.deckView); },
  "deck-forget": () => { const d = S.deckView; if (!d) return; passes.forget(decks.keyOf(d.owner, d.slug)); toast("Passphrase forgotten"); rerender(); },
  "deck-import": () => { const { deck: d, unknown } = D.fromText($("#deck-import").value, S.cards); D.newDeck(S.decks, d.name, d.cards, d.field); updateDeckCount(); renderDeck(parseHash()); toast(unknown.length ? `Imported; not found: ${unknown.join(", ")}` : "Imported"); },
  "deck-select": el => { D.setActive(S.decks.find(x => x.id === el.dataset.id)); updateDeckCount(); location.hash = "#/deck"; renderDeck(parseHash()); },
  "deck-new": () => { D.newDeck(S.decks, `Hand ${S.decks.length + 1}`); updateDeckCount(); renderDeck(parseHash()); },
  "deck-dup": () => { const d = deck(); D.newDeck(S.decks, `${d.name} (copy)`, d.cards.slice(), d.field); updateDeckCount(); renderDeck(parseHash()); },
  "deck-delete": () => { const d = deck(); if (S.decks.length < 2 || !confirm(`Delete “${d.name}”?`)) return; S.decks = S.decks.filter(x => x !== d); D.saveDecks(S.decks); D.setActive(S.decks[0]); updateDeckCount(); renderDeck(parseHash()); },
  "save-shared": () => { const s = S.shared; D.newDeck(S.decks, s.name, s.cards.filter(id => S.byId.has(id)), s.field); updateDeckCount(); location.hash = "#/deck"; toast("Saved to your decks"); },
  "copy-user-link": el => copy(userUrl(el.dataset.login), "link: paste it in Discord"),
  "share-user": el => openUserShare(el.dataset.login),
  "person-stars": el => { const box = el.closest(".p-stars"); if (!box || !Pf) return; Pf.showStars(box, el.dataset.kind, S.cards, kindOf); personStars(parseHash(), el.dataset.kind); },
  "share-user-discord": el => copy(userDiscord(el.dataset.login), "person for Discord"),
  "share-user-text": el => copy(userText(el.dataset.login), "person as text"),
  "share-user-native": el => { const name = el.dataset.login; navigator.share({ title: name, text: Pf.personText({ ...userShare(name), name: "" }), url: userUrl(name) }).catch(() => {}); },
  "compare-add": el => { const id = el.dataset.id; if (!S.compare.includes(id)) S.compare = [...S.compare, id].slice(-5); toast(`Comparing ${S.compare.length} card${S.compare.length > 1 ? "s" : ""} (Compare is in the toolbar)`); openCard(id); },
  "compare-remove": el => { S.compare = compareIds().filter(x => x !== el.dataset.id); location.hash = `#/compare/${S.compare.join(",")}`; },
  "compare-clear": () => { S.compare = []; location.hash = "#/cards"; },
  "share-compare": () => copy(new URL(`#/compare/${parseHash().arg || S.compare.join(",")}`, document.baseURI).href, "comparison link"),
  "toggle-table": el => { const box = $(`#chart-${el.dataset.target}`), t = $(".view-table", box), on = el.getAttribute("aria-pressed") !== "true"; el.setAttribute("aria-pressed", on);
    if (on && !t.hasChildNodes()) {             // drawn on the first press (chartkit.js chartTable), in the series mode pressed since
      t.innerHTML = (Bal || Pf).chartTable(el.dataset.target);
      const m = $("[data-action=series-mode][aria-pressed=true]", box)?.dataset.mode; if (m) showMode(box, m);
    }
    el.textContent = on ? "Chart" : "Table"; $(".view-chart", box).hidden = on; t.hidden = !on; },
  "stats-filter": el => setParams({ [el.dataset.key]: el.value }),
  "dist-page": el => distPage(el.closest(".dist-panel"), +el.dataset.step),
  "series-mode": el => { const box = el.closest(".chart"), m = S.seriesMode = el.dataset.mode;    // stats.js series chart
    for (const b of $$("[data-action=series-mode]", box)) { const on = b.dataset.mode === m; b.classList.toggle("on", on); b.setAttribute("aria-pressed", String(on)); }
    showMode(box, m); },
  season: el => { const box = el.closest(".chart"), s = S.season = el.dataset.season;     // its episodes (stats.js seasonsCard)
    for (const a of $$("a.season", box)) { const on = a.dataset.season === s; a.classList.toggle("on", on); a.setAttribute("aria-pressed", on); }
    for (const p of $$(".ep-panel", box)) p.hidden = p.dataset.season !== s; },
  "card-revert": el => { const c = S.byId.get(el.dataset.id), ts = +el.dataset.ts, ref = el.dataset.sha;
    if (!c || !editing()) return;
    el.disabled = true;
    (c.iv ? loadVersions(c).catch(() => {}) : Promise.resolve()).then(() => editor.revertCard(c, { ref, ts, then: el.dataset.path || pngAt(c, ref, ts) }))
      .catch(e => toast(`Couldn't revert (${e.message})`)).finally(() => { el.disabled = false; }); },
  "flag-issue": el => { const box = document.getElementById(el.getAttribute("aria-controls") || ""); if (!box) return;   // Needs handling: a flag's issue (flags.js)
    box.hidden = !box.hidden; el.setAttribute("aria-expanded", String(!box.hidden)); hideTip(); },
  "version-pin": el => { const c = cardOf(parseHash().arg); if (c) pinVersion(c, +el.dataset.i); },
  "ver-mode": el => {                                    // the compare view's mode (compare.js): CSS lays it out, kept for next time
    const box = el.closest(".ver-cmp"), mode = modeOf(el.dataset.mode); if (!box) return;
    box.dataset.mode = cmpMode = mode;
    $$(".ver-mode", box).forEach(b => b.setAttribute("aria-pressed", String(b.dataset.mode === mode)));
    $$(".ver-hint", box).forEach(h => { h.hidden = h.dataset.for !== mode; });
    const sw = $(".ver-swipe", box); if (sw) { sw.hidden = mode !== "swipe"; sw.tabIndex = mode === "swipe" ? 0 : -1; }
    try { localStorage.setItem(MODE_KEY, mode); } catch { /* storage blocked: this page only */ }
    srStatus.textContent = `Compare view: ${MODES.find(([k]) => k === mode)[1]}`;
  },
  "version-pick": el => { const id = parseHash().arg, c = cardOf(id); if (c) { if (!arrowing && verBase?.id === c.id && verBase.i === +el.dataset.i) pinVersion(c, verBase.i); showVersion(c, +el.dataset.i); if (c.hv && !c.history) loadHistory().then(() => showVersion(c, +el.dataset.i), () => {}); } },
  "to-cards": () => { const sec = $(".browse > section", view), to = sec && $(".grid > .tile, .row-name, .empty a", sec);   // past the filters: the first card
    if (to) to.focus(); else if (sec) { sec.tabIndex = -1; sec.focus(); } },
  "toggle-filters": () => { S.filtersOpen = !S.filtersOpen; $(".filters")?.classList.toggle("open", S.filtersOpen); },
  "select-mode": () => { S.selecting = !S.selecting; if (!S.selecting) S.selected.clear(); rerender(); },
  // My filters: a link's search saved; ✕ forgets one (and drops it from the address), Undo puts both back
  "cf-save": el => { const v = el.dataset.value, had = CF.add(v); toast(had ? `Already in My filters as “${had}”` : `Saved “${v}” to My filters`); rerender(); },
  "cf-delete": el => { const v = el.dataset.value, p = parseHash().params, was = { cf: vals(p, "cf").includes(v), xcf: vals(p, "xcf").includes(v) }, at = CF.remove(v);
    if (was.cf || was.xcf) setParams({ cf: vals(p, "cf").filter(x => x !== v), xcf: vals(p, "xcf").filter(x => x !== v) }); else rerender();
    toastUndo(`Removed “${v}” from My filters`, () => { CF.add(v, at); const r = parseHash();
      if (r.name === "cards" && (was.cf || was.xcf)) { const q = r.params, k = was.cf ? "cf" : "xcf"; setParams({ [k]: [...vals(q, k).filter(x => x !== v), v] }); }
      else if (r.name === "cards" || r.name === "card") rerender(); }); },
};                                                       // + edit mode's (createEditor)
/** An action by name; one only edit mode has (edit.js, tray.js) loads it first. */
function act(name, el) {
  if (actions[name]) actions[name](el);
  else if (editor === IDLE && !appReadOnly() && !signInFirst(name, el)) withEditor(() => actions[name]?.(el));
}
document.addEventListener("click", e => {
  if (e.target.closest("a.details-link")) return;     // the browser follows it
  const a = e.target.closest("[data-action]");
  if (a && a.tagName !== "SELECT" && !(a.tagName === "INPUT" && a.type === "checkbox")) { e.preventDefault(); e.stopPropagation(); act(a.dataset.action, a); return; }
  const open = e.target.closest("[data-open], .chart [data-card]");
  if (open && editing() && (e.shiftKey || e.ctrlKey || e.metaKey || S.selecting) && open.closest(".browse .grid") && !S.morgueById.has(open.dataset.open)) { e.preventDefault(); toggleSelect(open.dataset.open, e.shiftKey); return; }
  if (open?.matches("a[href]") && (e.metaKey || e.ctrlKey || e.shiftKey || e.button)) return;   // a tile's link: the browser opens its page
  if (open) { e.preventDefault(); location.hash = `#/card/${open.dataset.open || open.dataset.card}`; return; }
  const go = e.target.closest(".chart a.go");             // a Stats chart's cards: the grid from its top
  if (go && !(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) { e.preventDefault(); S.toTop = true; location.hash = go.getAttribute("href"); return; }
  const ref = e.target.closest("a.card-ref");
  if (ref) { if (e.metaKey || e.ctrlKey || e.shiftKey || e.button) return; e.preventDefault(); location.hash = `#/card/${ref.dataset.card}`; return; }   // a modifier: the browser opens its page
  const scroll = e.target.closest("[data-scroll]");
  if (scroll) {                                          // a rulebook page's link: its #/rules/<id> in the address bar too
    e.preventDefault(); const el = document.getElementById(scroll.dataset.scroll);
    if (scroll.closest(".stats-jump")) view.classList.add("charts-all");   // Stats: every chart drawn first, so the jump lands (style.css)
    if (scroll.closest(".rules")) view.classList.add("rb-all");             // the rulebook's chapters too
    el?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    const to = scroll.getAttribute("href");
    if (to?.startsWith("#/rules/") && to !== location.hash) { rulesAt = to; history.pushState(null, "", to); syncUrl(parseHash()); S.renderedHash = S.listHash = to; }
    if (el) reaim(el);
    return;
  }
  const hashLink = e.target.closest('a[href^="#/"]');     // under <base>, on c/<id>/ the browser would load the site root afresh (a card's arrows lost the filters)
  if (hashLink && !hashLink.target && !(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button)) { e.preventDefault(); location.hash = hashLink.getAttribute("href"); return; }
  if (e.target === modal) actions.close();
});
document.addEventListener("change", e => {
  const a = e.target.closest("[data-action]");
  if (a && (a.tagName === "SELECT" || a.type === "checkbox")) act(a.dataset.action, a);
});
$(".skip")?.addEventListener("click", e => { e.preventDefault(); view.focus({ preventScroll: true }); });   // not #view: a route (or, under <base>, the site root)

// search box
const speak = () => { const n = $(".result-count", view)?.textContent; if (srStatus && n && n !== "…" && n !== srStatus.textContent) srStatus.textContent = n; };   // the count: #sr-status
const runSearch = debounce(() => {
  const name = parseHash().name;
  if (name === "rules") { setParams({ q: qInput.value }); return; }
  if (name !== "cards") { addEventListener("hashchange", speak, { once: true }); location.hash = `#/cards?q=${encodeURIComponent(qInput.value)}`; return; }   // after route()'s listener: the count is drawn
  setParams({ q: qInput.value });
  speak();
}, 160);
qInput.addEventListener("input", runSearch);
actions["save-filter"] = () => {   // the search box's text as a filter in My filters (#save-filter: Cards, beside the search's chip)
  const q = qInput.value.trim(); if (!q) return;
  const had = CF.add(q); qInput.value = "";
  toast(had ? `Already in My filters as “${had}”` : `Saved “${q}” to My filters`);
  setParams({ q: "" });
};
$("#search-form").addEventListener("submit", e => { e.preventDefault(); if (S.ready && ["cards", "rules"].includes(parseHash().name)) runSearch.flush();   // a pending search first: on Cards, S.list is then its list
  const ex = exactOf(qInput.value, S.cards), l = ex.length === 1 ? ex : parseHash().name === "cards" ? S.list : []; if (l.length === 1) { runSearch.cancel(); location.hash = `#/card/${l[0].id}`; }   // elsewhere the pending search would close it
  if (matchMedia("(pointer: coarse)").matches) qInput.blur(); });   // one exact name, else (on Cards) one result; a phone's Search key closes its keyboard
$("#search-help").addEventListener("click", () => showDialog(`<h3>Search syntax</h3><p class="muted">The bot's /query_ability syntax, plus names and aliases.</p>
  <table class="help-table">${SEARCH_HELP.map(([q, d]) => `<tr><td><code>${esc(q)}</code></td><td>${esc(d)}</td></tr>`).join("")}</table>`));
$("#random").addEventListener("click", () => actions["random-from-list"]());
$("#theme").addEventListener("click", () => { const t = document.documentElement.dataset.theme === "light" ? "dark" : "light"; document.documentElement.dataset.theme = t; try { localStorage.setItem("theme", t); } catch { /* this page only */ } if (parseHash().name === "stats") renderView(parseHash(), location.hash); tint(); });
let charKeys = pref("keys") !== "off";   // the single-key shortcuts (WCAG 2.1.4); storage blocked: this page only
const keyTips = [["#q", "placeholder"], ["#random", "title"], ["#keys", "title"]].map(([s, at]) => [$(s), at, $(s).getAttribute(at)]);   // "(press /)", "(r)", "(?)"
const keysHints = () => { document.documentElement.classList.toggle("no-keys", !charKeys);   // their hints on buttons too
  for (const [el, at, text] of keyTips) el.setAttribute(at, charKeys ? text : text.replace(/\s*\((?:press )?.\)$/, "")); };
keysHints();
const showKeys = () => showDialog(`<h3>Keyboard shortcuts</h3><label class="check"><input type="checkbox" data-action="char-keys"${charKeys ? " checked" : ""}> Single-key shortcuts (/ ? r d c x ${appReadOnly() ? "" : "e "}1–6)</label>
  <p class="muted keys-off"${charKeys ? " hidden" : ""}>Off: of these, only Esc and the arrows work.</p><table class="help-table">${[["/", "Search"], ["Esc", "Close / clear"], ["← →", "Previous / next card (Changes tabs: next tab; a stat distribution: more values)"], ["d", "Add to / remove from deck"],
  ["c", "Copy card link"], ["x", "Add to comparison"], ...(appReadOnly() ? [] : [["e", editing() ? "Edit the card (all fields)" : "Edit the card"]]), ["↑ ↓", "Move through image versions"], ["r", "Random card"], ["1–6", "Cards · Rulebook · Deck · Stats · Changes · People"],
  ...(editing() ? [["1–9", "With cards selected: drop them on that pinned box (the first nine)"]] : []), ["?", "This help"]].map(([k, d]) => `<tr><td><span class="kbd">${k}</span></td><td>${d}</td></tr>`).join("")}</table>`);
$("#keys").addEventListener("click", showKeys);
actions["char-keys"] = el => { charKeys = el.checked; try { localStorage.setItem("keys", charKeys ? "on" : "off"); } catch { /* storage blocked: this page only */ }
  keysHints(); const n = $(".keys-off", modal); if (n) n.hidden = charKeys; };
$("#account").addEventListener("click", () => act("edit-hub"));
if (appReadOnly()) $("#account").remove();               // the desktop app: no Sign in

// Esc in a dialog's field with typed text leaves the field first (a search clears, the rest keep their text)
const typedIn = new WeakSet();
document.addEventListener("input", e => typedIn.add(e.target), true);
function escField(e, el) {
  if (modal.hidden || !typedIn.has(el) || !el.value || !modal.contains(el) || !/^(text|search|password|email|url|tel|number|textarea)$/.test(el.type)) return false;
  if (el.type !== "search") el.blur();
  else { e.preventDefault(); el.value = ""; el.dispatchEvent(new Event("input", { bubbles: true })); }   // not every browser clears it
  return true;
}

document.addEventListener("keydown", e => {
  const item = document.activeElement?.closest?.(".ver-item");
  if (item && (e.key === "ArrowDown" || e.key === "ArrowUp")) {   // move through the version list (minor ones when open)
    e.preventDefault();
    const all = $$(".ver-item", modal).filter(b => !b.closest(".ver-minor:not([open])")), next = all[all.indexOf(item) + (e.key === "ArrowDown" ? 1 : -1)];
    if (next) { next.focus(); arrowing = true; try { next.click(); } finally { arrowing = false; } }   // passing the compare base keeps it
    return;
  }
  const sw = document.activeElement?.closest?.(".ver-swipe");
  if (sw && !e.metaKey && !e.ctrlKey && !e.altKey) {     // the compare view's divider: its keys, never the card arrows
    const to = slideKey(cmpAt.swipe, e.key, e.shiftKey);
    if (to !== null) { e.preventDefault(); cmpSwipe(sw.closest(".ver-cmp"), to); return; }
  }
  const ctab = document.activeElement?.closest?.(".change-tabs a");
  if (ctab && ["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key) && !e.metaKey && !e.ctrlKey && !e.altKey) {   // the Changes tabs: arrows choose the next
    e.preventDefault();
    const all = $$(".change-tabs a"), i = all.indexOf(ctab);
    const to = all[e.key === "Home" ? 0 : e.key === "End" ? all.length - 1 : (i + (e.key === "ArrowRight" ? 1 : all.length - 1)) % all.length];
    if (to && to !== ctab) location.hash = to.getAttribute("href");
    return;
  }
  const dist = document.activeElement?.closest?.(".dist-panel[tabindex]");
  if (dist && (e.key === "ArrowLeft" || e.key === "ArrowRight") && !e.metaKey && !e.ctrlKey && !e.altKey) { e.preventDefault(); distPage(dist, e.key === "ArrowRight" ? 1 : -1); return; }
  const ae = document.activeElement, typing = /INPUT|TEXTAREA|SELECT/.test(ae?.tagName) || !!ae?.isContentEditable || !!ae?.closest?.(".segs[data-inline], .star-pick, .type-palette");   // the inline controls are inputs; stat rows and stars take the arrows
  if (e.key === "Escape") { if (escField(e, ae)) return; if (!modal.hidden) actions.close(); else if (typing) ae.blur(); else if (S.selected.size || S.selecting) { S.selected.clear(); if (S.selecting) { S.selecting = false; rerender(); } else inline?.reflect(view, S.selected); } return; }
  if (typing || e.metaKey || e.ctrlKey || e.altKey) return;
  if (!charKeys && e.key.length === 1) return;                                      // turned off: Esc, arrows and Enter stay
  if (e.key === "Enter" && ae?.dataset?.open && (modal.hidden || modal.contains(ae)) && !$("#edit-form", modal)) { location.hash = `#/card/${ae.dataset.open}`; return; }   // as a click: the profile editor's tiles too
  if ($("#edit-form")) return;                                                         // no single-key shortcuts while a form (card dialog, profile editor) is up
  if (modal.hidden && editing() && S.selected.size && parseHash().name === "cards" && $(".tray", view) && tray.dropKey(e.key)) { e.preventDefault(); return; }   // 1-9: onto a pinned box on screen
  const inCard = S.ready && !modal.hidden && parseHash().name === "card", id = parseHash().arg;   // not the picture shown before cards.json
  if (e.key === "/") { e.preventDefault(); $("header.top").inert = false; qInput.focus(); qInput.select(); }   // over a dialog too: typing searches
  else if (e.key === "?") showKeys();
  else if (e.key === "r") actions["random-from-list"]();
  else if (/^[1-6]$/.test(e.key) && modal.hidden) location.hash = ["#/cards", "#/rules", "#/deck", "#/stats", "#/changes", "#/users"][+e.key - 1];
  else if (inCard && (e.key === "ArrowLeft" || e.key === "ArrowRight")) { const link = $(`[data-nav="${e.key === "ArrowLeft" ? "prev" : "next"}"]`, modal); if (link) location.hash = link.getAttribute("href"); }
  else if (inCard && e.key === "d") toggleDeck(id);
  else if (inCard && e.key === "c") copy(shareUrl(id), "link: paste it in Discord");
  else if (inCard && e.key === "x" && S.byId.has(id)) actions["compare-add"]({ dataset: { id } });
  else if (inCard && e.key === "e" && S.byId.has(id)) { e.preventDefault(); act("edit-card", { dataset: { id } }); }
});

// tooltips: [data-tip] text, [data-v]+[data-l] chart values, card links show a preview; when they go: tip.js
function fillTip(t) {
  if (t.dataset.v !== undefined) {
    const v = document.createElement("div"); v.className = "v"; v.textContent = t.dataset.v;
    const l = document.createElement("div"); l.textContent = t.dataset.l || ""; tip.replaceChildren(v, l);
    if (t.closest(".chart a.go")) { const h = document.createElement("div"); h.className = "muted"; h.textContent = "Show these cards"; tip.append(h); }   // a Stats link
  } else if (t.matches("a.card-ref, .chart [data-card]")) {
    const c = S.byId.get(t.dataset.card);
    if (!c) return false;
    tip.replaceChildren();
    if (c.img || c.pic) { const im = document.createElement("img"); im.style.aspectRatio = `auto ${c.tw && c.th ? `${c.tw}/${c.th}` : "2/3"}`; im.src = thumbUrl(c); im.alt = ""; tip.append(im); }   // sized before it loads: place() flips it right
    const n = document.createElement("div"); n.className = "v"; n.textContent = c.name; tip.append(n);
  } else tip.textContent = t.dataset.tip;
}
const tips = tipController({ fill: fillTip, show: () => { tip.hidden = false; }, hide: () => { tip.hidden = true; }, id: tip.id });
function hideTip() { tips.hide(); }
// the Font box: its data and list load on first focus (then the list opens as if typed); a pick or Enter (the best
// suggestion when no row is chosen) adds the font, the box empties and keeps the focus
const addFont = (el, v) => { el.value = ""; const p = parseHash().params; if (vals(p, "font").includes(v)) { toast("Already picked"); return; }
  setParams({ font: [...vals(p, "font").filter(x => x !== v), v], xfont: vals(p, "xfont").filter(x => x !== v) }); };
document.addEventListener("focusin", e => { const el = e.target; if (!el.matches?.(".font-box") || (S.fontUse && tokensMod)) return;
  Promise.all([loadFonts(), loadTokens()]).then(() => { if (document.activeElement === el) el.dispatchEvent(new Event("input", { bubbles: true })); }, () => toast("Couldn't load the fonts"));
});
document.addEventListener("suggest-pick", e => { if (e.target.matches?.(".font-box")) addFont(e.target, e.detail.value); });
document.addEventListener("keydown", e => { const el = e.target; if (e.key !== "Enter" || !el.matches?.(".font-box") || e.isComposing || !tokensMod) return;
  e.preventDefault(); const typed = norm(el.value); if (!typed) return;
  const best = tokensMod.suggestNames(el.value, fontEntries())[0];   // the same name first, a picked one too (addFont says so)
  if (best) addFont(el, best.value);
  else toast(S.cards.some(c => fontsOf(c).some(f => norm(f) === typed)) ? "No card in this search uses that font" : "No card uses a font by that name"); });
// exclusions: a right-click on a sidebar filter (a long press on touch: wireTips; the menu a touch brings up is only suppressed)
let touchAt = -1e9;
document.addEventListener("pointerdown", e => { if (e.pointerType === "touch") touchAt = performance.now(); }, true);
document.addEventListener("contextmenu", e => { const el = xTarget(e.target); if (!el) return; e.preventDefault(); if (performance.now() - touchAt > 1500) actions["toggle-param"](el, true); });
// an Image versions row: a right-click pins it as the compare base (a long press on touch: wireTips below)
const verRow = t => (t?.closest?.(".ver-item") && modal.contains(t) ? t.closest(".ver-item") : null);
document.addEventListener("contextmenu", e => { const el = verRow(e.target); if (!el) return; e.preventDefault(); if (performance.now() - touchAt > 1500) actions["version-pin"](el); });
wireTips(document, tips, (cx, cy, box) => {             // box: a focused element's, the tooltip under it (else over it)
  const r = tip.getBoundingClientRect();
  let x = cx + 14, y = cy + 16;
  if (box) { x = Math.max(8, Math.min(box.left, innerWidth - 8 - r.width)); y = box.bottom + 6; if (y + r.height > innerHeight - 8) y = Math.max(8, box.top - r.height - 6); }
  else if (x + r.width > innerWidth - 8) x = Math.max(8, cx - r.width - 14);
  if (!box && y + r.height > innerHeight - 8) y = cy - r.height - 14;
  tip.style.left = `${x}px`; tip.style.top = `${y}px`;
}, { match: t => xTarget(t) || verRow(t), run: el => (el.matches(".ver-item") ? actions["version-pin"](el) : actions["toggle-param"](el, true)) });

// The reader's place across a reload (a deploy's, fresh.js, or their own): sessionStorage "at" = the address, scrollY and
// the tile or rulebook section at the window's top with its offset; restoreAt puts it back once the view is drawn. With a
// card dialog open: also its scrollTop (m) and the list under it (list), whose place waits for the dialog's first close.
let atKept = -1e9, listAt = null;                        // atKept: fresh.js saved it just before its reload, pagehide keeps that one
function saveAt() {
  const onCard = parseHash().name === "card" && !modal.hidden, waiting = onCard && !S.renderedHash && listAt;   // nothing drawn under the dialog yet: the place still waiting
  let pick = null;                                       // the deepest one across the top, else the first below it
  if (!waiting) for (const e of view.querySelectorAll("[data-open], .rb-chapter[id], .rb-chapter [id*='--'], .cl-push[data-at]")) {   // a Changes panel: its sizes are guesses until drawn
    const b = e.getBoundingClientRect();
    if (b.bottom <= 0 || !b.height) continue;
    if (pick && !pick.contains(e)) break;
    pick = e;
  }
  const at = !pick ? "" : pick.dataset.open ? `[data-open="${CSS.escape(pick.dataset.open)}"]` : pick.dataset.at ? `[data-at="${CSS.escape(pick.dataset.at)}"]` : `#${CSS.escape(pick.id)}`;
  const el = at ? $(at, view) : null;                    // the one restoreAt finds: a table row, not its name link
  const a = waiting || { y: Math.round(scrollY), at, off: el ? el.getBoundingClientRect().top : 0 };
  try { store?.setItem("at", JSON.stringify({ ...a, u: location.href, ...(onCard && { m: Math.round(modal.scrollTop), list: S.listHash }) })); } catch {}
}
const keepAt = () => { saveAt(); atKept = performance.now(); };
addEventListener("pagehide", () => { if (performance.now() - atKept > 2000) saveAt(); });
function takeAt() {                                      // before route(): a card dialog's list is drawn from it
  let a = null;
  try { a = JSON.parse(store?.getItem("at") || "null"); store?.removeItem("at"); } catch {}
  return a?.u === location.href && performance.getEntriesByType("navigation")[0]?.type === "reload" ? a : null;
}
function restoreAt(a) {
  if (!a) return;
  if (parseHash().name !== "card" || modal.hidden) { settle(a); return; }
  if (a.m) settle(a, true);
  listAt = { y: a.y, at: a.at, off: a.off, list: S.listHash };   // route(): on the dialog's first close
}
// dialog: the card dialog's scrollTop, again while its slots fill (balance, history); else the window's place
function settle(a, dialog = false) {
  const STOP = ["wheel", "touchstart", "keydown", "pointerdown"], t0 = performance.now();
  let done = false, ready = 0, drawn = 0, ok = 0, tall = 0;
  const stop = () => { done = true; S.placing = false; for (const k of STOP) removeEventListener(k, stop, true); };
  for (const k of STOP) addEventListener(k, stop, { capture: true, passive: true });   // the reader moved: theirs
  const tick = () => {
    if (done) return;
    const now = performance.now();
    if (dialog) {                                        // drawn already: 1 s after it last grew (8 s at most)
      if (modal.hidden || now - t0 > 8000) { stop(); return; }
      if (modal.scrollHeight !== tall) { tall = modal.scrollHeight; drawn = now; }
      if (Math.abs(modal.scrollTop - a.m) >= 1) modal.scrollTop = a.m;
      if (now - drawn < 1000) requestAnimationFrame(tick); else stop();
      return;
    }
    const el = a.at ? $(a.at, view) : null;
    if (el?.matches(".cl-push")) el.style.contentVisibility = "visible";   // its real height: the place is inside it
    if (!drawn) {                                        // the view drawn and the anchor in it (else, after 1.5 s, scrollY)
      if (!ready && view.firstElementChild && !$(".loading", view)) ready = now;
      if (!ready || (a.at && !el && now - ready < 1500)) { if (now - t0 < 8000) requestAnimationFrame(tick); else stop(); return; }
      drawn = now;
    }
    const off = el ? el.getBoundingClientRect().top - a.off : scrollY - a.y;
    if (Math.abs(off) < 1) { if (++ok >= 2) { stop(); return; } }   // two frames in place: the rows have settled
    else { ok = 0; if (el) scrollBy(0, off); else scrollTo(0, a.y); }
    if (now - drawn < 1000) requestAnimationFrame(tick); else stop();
  };
  requestAnimationFrame(tick);
}

try { for (const k of Object.keys(localStorage)) if (k === "edit-token" || k.startsWith("deckPass:")) localStorage.removeItem(k); } catch {}   // plain-text secrets of before 2026-10-23
if (wantsEditor()) loadEditor().catch(() => {});          // at once, beside cards.json
{ const r = parseHash(); if (r.name === "rules") loadBook().catch(() => {}); else if (r.name === "stats") loadAnalytics().catch(() => {}); }   // a link to them too (neither loader reads S.cards)
init().finally(() => fresh.watch(keepAt));              // a new deploy reloads the page (fresh.js), keeping the place
// back online: failed pictures load again (srcset or src set anew; i.src = i.src would make the src absolute), the grid's
// kept tiles too (another section shown), and a section that couldn't load tries again (the card data: init again)
addEventListener("online", () => {
  const kept = [...gridTiles.values()].filter(t => !t.el.isConnected).flatMap(t => [...t.el.querySelectorAll("img")]);
  for (const i of [...document.images, ...kept]) if (i.complete && !i.naturalWidth && (i.getAttribute("src") || i.srcset)) {
    const set = i.getAttribute("srcset");
    if (set) { i.removeAttribute("srcset"); i.setAttribute("srcset", set); } else i.setAttribute("src", i.getAttribute("src"));
  }
  if (S.decksData?.error) S.decksData = null;            // loaded again on next use
  if (!$(".load-error", view)) return;
  if (!S.ready) { view.innerHTML = `<div class="loading">Loading cards…</div>`; init(); }
  else if (modal.hidden) route();                       // under a card dialog: when it closes (route)
});
