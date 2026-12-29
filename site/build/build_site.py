"""Build the static card browser into site/dist.

Run by .github/workflows/site.yml on every push to main, after each Card sync commit, daily, and on demand. Also runs locally: `python site/build/build_site.py`, then serve site/dist.

Where the data comes from:
  * Card text, stats, authors and history: the card sync's db/ on this repo's branch data (stats.json, old_stats.json;
    the same data the Discord bot answers from), in CARD_DATA_DIR (site.yml checks the branch out; locally:
    `git worktree add /tmp/carddata origin/data`, then CARD_DATA_DIR=/tmp/carddata/db). PSDs are never parsed here.
    The records are read into stand-ins of the bot's classes (load_card_data); a field the site reads that the cards
    lack, or one it doesn't know, is a warning. The PSDs' structure (fonts, text layers, effects, stat rows, layer
    tree) comes from its psd_details.json, keyed by PSD blob sha; a card with a record gets
    data/details/<id>.json for its Details dropdown, and its name's and ability's colours on the card (card_inks:
    cards.json `ink`). Aliases come from site/Card Edits.json.
  * Images: card PNGs in this repo, turned into three AVIF sizes (240 px and 360 px for the grid at 1x/2x, 720 px
    for the card view; AVIF only, no WebP copies), plus 48, 64, 96, 192 and 480 px made from the 720 one (SMALL_SIZES:
    table rows, 64 px lists, strips and deck slots; the card view at 1x). They are cached by git blob hash and encode
    settings (thumb_tag, in the file names) in site/.cache/img, so after the first run only new or changed cards (or
    a width whose settings changed) are downloaded and encoded (an early build makes them during its Data wait:
    early_images, site.yml Images start); images no card uses any more are pruned. With
    IMAGE_BUDGET (seconds; site.yml sets it), images not made by then are left for the next run: the build fails
    (nothing deployed) and site.yml saves the cache (it does after any failed build), so a full re-encode spans runs.
    Each image's size and accent color are kept in site/.cache/images.json by blob, icons in site/.cache/icons, deck
    page montages in site/.og-cache; dist/ gets hardlinks (else copies).
  * Icons: Types/ and Types/Stars/ as 96 px WebP plus 68 and 34 px copies (fire.<stamp>.68.webp, .34.webp: grid.js
    iconSet's srcset for icons drawn at ≤34 px); icon names and aliases from MDW/Fonts/stoogedings-src/stoogedings.json. Each icon the
    font has also gets its token variants' pictures ([fire:tint], :sticker, :glow, :darkglow; dist/icons/fire.<stamp>.glow.webp),
    drawn by the font build's own icon_art (build_stoogedings.py, which needs its requirements.txt: without them,
    a warning and no variant pictures), cached by blob in site/.cache/icons; cards.json iconVariants holds how far each
    reaches past the icon (text.js sizes them).
  * The rulebook: site/rulebook, one text file per chapter (NN-slug.md, written on the website or by hand; syntax at
    the top of site/assets/rulebook.js), its pictures in img/ and its web fonts in fonts/ (dist/rulebook gets both); the Photoshop
    pages (MDW/Old Rules/Rulebook since 2026-10-30) are not read. Banned cards from site/Constructed Ban List.txt.
  * Authors: site/Card Authors.txt ([people] git name = shown name, [cards] Card Name = person) wins over the bot's
    author, the same rule the card data build applies.
  * Corrections: site/Card Edits.json (the website's Edit button); the bot applies it too.
  * Profiles: site/profiles/<login>.json, made on the website by signed-in editors (own profile; admins any) and
    published with the edit batch. Validated here (bad files skipped, bad fields dropped, never a failed build).
  * Decks: site/decks/<owner>/<slug>.json, hands published from the deck builder by signed-in editors (own decks; admins
    any) with the edit batch. A public deck is resolved against the visible cards (unknown ones dropped with a warning);
    a private one is AES-GCM ciphertext made in the browser and passes through as it is. Bad files skipped, never a failed build.
  * Passwords: site/logins/<login>.json, a signed-in editor's GitHub token encrypted in the browser with their password
    (login.js). Shapes checked (bad files skipped with a warning, never a failed build), copied to data/logins/<login>.json
    (lowercase name), the password sign-in's fallback when GitHub's API can't be reached (names differing only in case:
    neither copied); data.passwords = how many.
  * Image versions and contributions: one pass over the git history (commit metadata only, no file contents; commits
    dated by committer time, as the bot dates versions) lists
    every commit that changed each card PNG, following folder moves (exact renames, and a move that changed the image
    when one PNG of that file name was deleted; not the bot's lossless recompressions, named in its Recompressed
    trailers), gives each card its first upload (fs: created's fallback), and counts
    per person the commits that added or changed a card (PSD or PNG) and the publish batches (commits to Card
    Edits.json). Needs full history: a shallow clone stops the build. Each older version gets a 360 px copy
    on the plates branch, not in the site (version_images: v/<card id>/<commit sha[:10]>-<tag>.avif; site.yml's versions
    job makes those missing with --versions, their PNG blobs fetched in batches, VERSION_BUDGET a run).
  * Creation dates: site/Card Creation Dates.json, each card's first Discord post; a card's created is the earlier of that
    and fs (a hand-set date wins): the Cards tab's created sort, the card page's "created" fact, the person pages' newest
    cards and activity chart. Bad entries skipped.
  * Card timelines before this repo (HISTORY_DIR: the history branch's checkout, site.yml's, or the local preview's; unset: the
    site goes without them, as before): each card's versions from the old pre-wipe repo (the first repo's among them),
    and Discord after its own in Image versions (versions early; webps from raw.githubusercontent.com at the
    history branch's commit, versions hb: history_host; a folder that is no checkout: copied to dist/history/),
    their changes and changelog facts under Recorded changes and in the balance charts (analytics.py early), the
    Morgue's entries from Discord (cards.json morgue, lost: joke, played or idea; lpic: its list copy), the MDW Morgue cards'
    Discord pictures (after their PNG's newest version here, the current one: history_mdw) and the Created dates they move earlier
    (never later, never over a hand entry). load_history; bad files are skipped, never a failed build.
  * Changelog: the card sync's events (CARD_DATA_DIR's changelog/YYYY-MM.jsonl and manifest.json), the edit batches
    (one more `git log` over Card Edits.json and Card Authors.txt, their versions read in one batch) and the archived
    cards (old_stats tags).
PSDs in the repo that the bot hasn't parsed yet are still listed, image only; a PNG whose Card Edits dup_of names its
original is a duplicate (the card data's duplicate_of). MDW/The Morgue's retired cards (a PSD with its PNG) are
cards.json morgue, picture only, never a live card (morgue_cards).

Output (site/dist): data/cards.json (everything the first screen needs; its cards as columns), data/rules.json (the rulebook's chapters and its pictures' sizes), data/history.json, data/users.json,
data/contributions.json, data/decks.json, data/analytics.json, data/changelog.json, data/archive.json and data/edits.json (loaded when the rulebook, a card's text or image history, the
changes feed, the People tab, the published decks, the Stats page or a card's Balance block, or the Changelog, Archive or Database edits tab are opened; analytics.py makes analytics.json), data/changelog-minor.json (a Changelog push's minor changes, when their fold opens), data/changelog-head.json and data/edits-head.json (those two tabs' first screens), data/details/<id>.json (a card's Details dropdown),
data/tts.json (the TTS save's card details: TTS/Global.lua fetches it on load),
data/cardfonts.json (the grid's Font filter: each card's Details fonts, loaded on the filter's first use),
data/editing.json (the card fields only edit mode reads, EDITOR_FIELDS: loaded with the editor),
data/logins/<login>.json (the password sign-in's fallback copy), data/fonts.json (the edit mock-up's web fonts: PSD font name ->
its MDW/Fonts file and the typed characters it can't draw, both cached by blob in site/.cache/fonts.json; a WOFF2 copy in fonts/, cached in site/.cache/woff2), images, icons,
assets (with esbuild: one bundle, assets/app.js, and its source map; else the modules one by one) and one share page per card, per person and per public deck (its preview image a montage of its cards).
index.html carries the plain grid's first tiles (first_screen, drawn by grid.js in node). Asset and data URLs carry a version (?v=...) so a deploy never mixes old scripts with new data: each asset's from its
content and its imports' (the bundle's from its code and map), each data file's from its content without the build time (cards.json: all the data's); build.txt digests the whole site (which build is live),
then the page's stamp (<meta name="page">), which open pages poll for (fresh.js).
game.txt: every visible card and rulebook chapter and the ban list as plain text (game_text), linked from the Rulebook.

The build fails (exit 1, nothing deployed) when the bot's card data can't be downloaded or looks truncated, or when
many images fail; it degrades gracefully (logs and continues) for missing history/aliases or a few bad images.
"""
import base64
import colorsys
import graphlib
import hashlib
import html
import importlib.util
import io
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from difflib import SequenceMatcher
from urllib.parse import quote
from urllib.request import Request, urlopen

from PIL import Image, features

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))     # for loads by file path (the bot's bench scripts)
import analytics  # noqa: E402

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(SITE)
DIST = os.path.join(SITE, "dist")
CACHE = os.path.join(SITE, ".cache")
OG_CACHE = os.path.join(SITE, ".og-cache")   # deck page montages: their own CI cache, so outside CACHE
VCACHE = os.path.join(SITE, ".vcache")       # older versions' copies the versions job makes (the cache before 11-16 seeds it)
CARD_REPO = os.environ.get("CARD_REPO", "MichaelJSr/TTSCardMaker")
BOT_REPO = os.environ.get("BOT_REPO", "bobberlington/AutoCroissant")
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
RAW = f"https://raw.githubusercontent.com/{CARD_REPO}/main/"
CARD_BACKS = ("MDW/Assets/cardback.png", "MDW/Assets/cardback_item.png")    # deck.js ttsSave's backs
DETAILS_JSON = "psd_details.json"            # the PSD structure records {version, cards: {blob sha: record}} (AutoCroissant card_db.DETAILS_JSON)
CHECKS_JSON = "card_checks.json"             # the automatic flags {cards: {blob sha: {hand, bars, name, room, look}}, cleared: {PSD path: flags' psd}} (AutoCroissant card_checks)
PSD_TREE = os.environ.get("PSD_TREE", "")     # the trees API's reply at the build's commit (site.yml): the PSDs' sizes
IMAGE_SIZES = {240: 58, 360: 52, 720: 50}    # width -> AVIF quality. 240/360: grid at 1x/2x; 720: card view (NOTES §28)
AVIF = {"subsampling": "4:4:4", "speed": 6, "max_threads": 1}   # 4:4:4 keeps red text red; one thread each, cards in parallel
AVIF_SPEED = {240: 4, 360: 4}                # the grid's sizes: slower, fewer bytes for the same quality
THUMB_VERSION = "1"                          # bump to re-encode every card image (a resize change); quality, AVIF and AVIF_SPEED rename by themselves
SMALL_SIZES = {48: (720, 60), 64: (720, 60), 96: (720, 60), 192: (720, 60), 480: (720, 50)}   # width -> (made from that cached width, quality): table rows, lists, strips; card view at 1x
CARD_VIEW_SIZES = "(max-width: 820px) calc(100vw - 78px), 430px"   # the card view's picture (style.css .detail, .modal, .dialog)
VERSION_WIDTH, VERSION_QUALITY = 360, 55    # older image versions' copies (app.js versionCopy, cards.json thumbs.v): the grid's old 360 settings
VERSION_BUDGET = float(os.environ.get("VERSION_BUDGET", "900"))  # s the versions job spends making them, newest first; the rest: later runs
VERSION_LIST = os.environ.get("VERSION_LIST", "")   # some not on PLATES: every older version's "<PNG blob> <file>", newest first (site.yml versions job)
VERSION_PLATES = os.environ.get("VERSION_PLATES", "")   # PLATES' v/ files, one a line (site.yml Setup start); none: all missing
VERSION_BATCH = 50                            # PNG blobs a git fetch
PLATES = "plates"                             # AutoCroissant card_plates' branch; also v/<card id>/<sha[:10]>-<tag>.avif (app.js versionCopy)
PLATES_REF = "refs/plates/head"               # where --versions fetches its head
TRIES = 5                                     # --versions' pushes (card_plates.TRIES)


def avif(w):
    """A width's AVIF save options."""
    return {**AVIF, "speed": AVIF_SPEED.get(w, AVIF["speed"])}


def settings_tag(w, q, opts):
    opts = {k: v for k, v in opts.items() if k != "max_threads"}
    return hashlib.sha256(f"{THUMB_VERSION}:{w}:{q}:{json.dumps(opts, sort_keys=True)}".encode()).hexdigest()[:6]


def thumb_tag(w):
    """6 hex digits of a width's encode settings, in its file names: new settings, new files (and URLs)."""
    q = IMAGE_SIZES[w] if w in IMAGE_SIZES else (SMALL_SIZES[w], thumb_tag(SMALL_SIZES[w][0]))   # a small one: its source's too
    return settings_tag(w, q, avif(w))


def version_tag():
    """The older versions' copies' tag (cards.json thumbs.v)."""
    return settings_tag(VERSION_WIDTH, VERSION_QUALITY, AVIF)


def thumb_tags():
    """{width: thumb_tag} of every width made (IMAGE_SIZES, then SMALL_SIZES)."""
    return {w: thumb_tag(w) for w in (*IMAGE_SIZES, *SMALL_SIZES)}


IMAGE_BUDGET = float(os.environ.get("IMAGE_BUDGET") or 0)      # seconds for making images (0: no limit): the rest waits for the next run
IMAGE_WIDTH = 360                            # the size whose dimensions go into cards.json (aspect ratio)
ICON_SIZE = 96
ICON_SMALL = (68, 34)                        # <name>.<stamp>.<px>.webp, grid.js iconSet: icons drawn at ≤34 px
ICON_VERSION = f"1-{ICON_SIZE}"              # in the cached icons' names: bump the 1 when build_icons' crop or WebP settings change
# token variants drawn as images, as the font draws them ([fire:tint] ... [fire:darkglow]); [fire:no] is style.css .tok-no
VARIANT_IMAGES = ("tint", "sticker", "glow", "darkglow")
VARIANT_VERSION = "1"                        # in the cached variant images' names: bump when variant_art or its WebP settings change
FONT_BUILD = "MDW/Fonts/stoogedings-src/build_stoogedings.py"   # its icon_art draws them (needs its requirements.txt)
IMAGE_META = "images.json"                   # in CACHE: each card image's size and accent color, by PNG blob sha
IMAGE_META_VERSION = f"3:{IMAGE_WIDTH}"       # bump the 3 when accent_color or the resize changes
# cards whose art spills past the card into the PNG's see-through edge (by name): the card fills its frame on the website
# and the art hangs out of it (card_body; cards.json hang)
OVERHANG = ("Sumo Panda",)
OG_DECK_CARDS = 6                            # cards in a deck page's link-preview montage
CREATOR_CARDS = ("Croissant", "Michael", "Bobberlington", "The Forbidden One", "Kyle", "Tyler", "Z!!!!!")   # the site's preview fan (owner 2026-10-25; alternating warm and dark, Z!!!!! shown whole), by file key; Kyle is hdckighfkvhvgmk's
OG_DECK_VERSION = "1"                        # bump when the montage's layout changes (its cache key)
SITE_NAME = "Impossibility Simulator"
MIN_CARDS = 100                              # fewer cards than this in stats.json means broken data
# the game's names for each card_type (rulebook: creature/item decks, field cards, N.M.E. items, auxiliary decks)
KIND_LABEL = {"creature": "Creature", "item": "Item", "field": "Field card", "minion": "Minion", "nme": "N.M.E. item",
              "aux item": "Auxiliary item", "creatures": "Auxiliary creature", "debuff": "Debuff", "buff": "Buff"}
KIND_PLURAL = {"creature": "creatures", "item": "items", "field": "field cards", "minion": "minions", "nme": "N.M.E. items",
               "aux item": "auxiliary items", "status": "status effects", "creatures": "auxiliary creatures"}   # app.js KINDS
# an item-type icon's item type (grid.js ICON_ITEM_TYPES, AC card_models.AUX_ITEM_TYPES)
ICON_ITEM_TYPES = {"equip": "equip", "fragile equip": "equip", "food": "heal", "active": "active", "attack": "attack",
                   "infliction": "infliction", "deploy": "deploy", "support": "support", "counter": "counter",
                   "negation": "negation", "field": "field"}
CARD_FOLDERS = ("Creatures/", "Items/", "Field/", "N.M.E/", "Auxiliary/")
# the hand-kept website files, directly under site/ (in MDW/ until 2026-10-20); read by the build and the bot, never published
AUTHORS_PATH = "site/Card Authors.txt"
BANLIST_PATH = "site/Constructed Ban List.txt"
EDITS_PATH = "site/Card Edits.json"
CREATED_PATH = "site/Card Creation Dates.json"  # when each card was made (global_config.CREATED_PATH)
CREATED_FROM = ("discord", "git", "hand")       # its first Discord post, first git upload, or set by hand (card_edits.CardDates.FROM)
BOT_FIELDS = "_bot"                           # an entry's fields that are not its _by editor's (the 2026-10-22 migration's)
TERMS_PATH = "site/Terms.json"
ADMINS_PATH = "site/Website Admins.txt"
PROFILES_DIR = "site/profiles"                # <login>.json per person who made a profile on the website
DECKS_DIR = "site/decks"                      # <owner>/<slug>.json per hand published from the deck builder
LOGINS_DIR = "site/logins"                    # <login>.json: a token sealed with its owner's password (password sign-in)
# Card Edits.json fields; same list in edit.js and the bot's CardEdits (subseries: database only, never from the folder)
EDIT_FIELDS = {"name": str, "type": str, "subtype": str, "series": str, "subseries": str, "stars": int, "types": list,
               "hp": int, "def": int, "atk": int, "spd": int, "ability": str, "note": str, "art": list,
               "aliases": list, "dup_of": str, "hidden": bool, "problems_ok": bool, "allow_high_stats": bool, "creatures": list,
               "flags": dict, "colors": list, "names_ok": list}
EDIT_NULLABLE = {"subtype", "series", "subseries", "stars", "hp", "def", "atk", "spd", "art"}      # may be null
# artwork sources: art, a list of free text, each entry its own (a duplicate's never its original's); older strings and
# the retired ability_art only in history (fold_art); the bot's card_edits.ART_MAX
ART_MAX = 500
# what a card needs from a developer: {"hand": "reason", "bars": "", "name": "", "psd": "1a2b3c4d"}, each reason optional,
# psd the PSD blob it was set on (flags.js, the bot's card_edits)
FLAGS, FLAG_MAX = ("hand", "bars", "name"), 300
# the name flag's "intended" (owner 2026-11-11): [website name, printed title, file stem] as someone marked them; the
# checks leave the flag off until one changes (flags.js namesOk, the bot's card_edits.NAMES_OK)
NAMES_OK = "names_ok"
# text colours: [{"field", "phrase"?, "color": "#rrggbb"}], a phrase as the effect layers' ("word#n"; none: the whole
# field) (textcolor.js, the bot's card_edits.valid_colors)
COLOR_FIELDS = ("name", "ability")            # the card image's alone (owner 2026-11-11: never the site's text)
COLOR_RE, COLORS_MAX, PHRASE_MAX = re.compile(r"^#[0-9a-f]{6}\Z"), 64, 200
SWATCHES = ("MDW/Status Effects.aco", "MDW/Attributes.aco")   # the team's status and attribute colours (Effect Layers.jsx readAco)


def art_list(art, ability_art=None):
    """The artwork sources, in order: art (a list, or one string) then a legacy ability_art; whitespace collapsed, empty ones left out."""
    items = (art if isinstance(art, list) else [art]) + [ability_art]
    return [t for t in (" ".join(str(x).split()) for x in items if isinstance(x, str)) if t]


def fold_art(fields):
    """fields with art as art_list's list (None when empty) and no ability_art, when either is there."""
    if "art" in fields or "ability_art" in fields:
        fields["art"] = art_list(fields.get("art"), fields.pop("ability_art", None)) or None
    return fields
# printed on the card image, so an edit waits for the pipeline ("PSD pending"). The same set lives in edit.js FROM, app.js
# FIELD_LABEL, the bot's CardEdits.KIND ("psd") and psd_edit STAT_FIELDS + TEXT_FIELDS + ICON_FIELDS. creatures: on a bar per
# creature; the bake makes any other list website only
PSD_FIELDS = {"name", "stars", "types", "hp", "def", "atk", "spd", "ability", "creatures", "colors"}   # colors: the name's and ability's
# true beside a name: the bake renames the card's files to it (owner 2026-10-25; edit.js RENAME, the bot's card_edits.RENAME)
RENAME_KEY = "_rename"
# an entry's website-only fields: printed differently on purpose, never baked (edit.js SITE, the bot's card_edits.SITE)
SITE_KEY, SITE_FIELDS = "_site", ("name", "stars", "types", "hp", "def", "atk", "spd", "ability", "creatures")
DATA_FIELDS = ("type", "subtype", "series", "subseries", "stars", "types", "hp", "def", "atk", "spd", "ability", "note", "creatures")
STAT_KEYS = {"hp": "hp", "def": "defense", "atk": "attack", "spd": "speed"}
# parser notes an edit answers
FIXED_BY = {"hp": ("HP NOT FOUND",), "def": ("DEF NOT FOUND",), "atk": ("ATK NOT FOUND",), "spd": ("SPD NOT FOUND",),
            "stars": ("NO STARS FOUND",), "type": ("UNKNOWN TYPE",),
            "allow_high_stats": ("STATS TOO HIGH",), "creatures": ("NO STATS FOUND",)}
FIXED_BY_ALL = {("hp", "def", "atk", "spd"): ("NO STATS FOUND",)}    # answered once every one has a value
SKIP_PARTS = ("MDW", "Markers")
MORGUE = "MDW/The Morgue/"                    # retired cards (owner 11-08): cards.json morgue, picture only, never a live card
# the card timelines before this repo (AutoCroissant discord_preview; docs/Future/CARD_TIMELINE.md): the history branch's
# checkout (site.yml's), or the local preview's; unset or missing: the site goes without them
HISTORY_DIR = os.environ.get("HISTORY_DIR", "")
# its pictures' host (owner 11-17 (3): not in the Pages artifact): raw.githubusercontent.com at the history checkout's
# commit, as the plates' older copies (D19); HISTORY_URL another (a local preview's server); neither: dist/history copies
HISTORY_URL = os.environ.get("HISTORY_URL", "")
HISTORY_ROWS = ("discord", "old repo")                         # Image versions' rows (changelog facts: Recorded changes only)
HISTORY_KINDS = HISTORY_ROWS + ("text",)
HISTORY_BEFORE = ("discord", "text")                            # before the card's first git record (stop at git; the old repo overlaps it)
HISTORY_FROM = {"discord": "discord", "old repo": "old repo", "first repo": "first repo", "git": "git", "physical card photo": "photo",
                "changelog": "changelog", "owner": "review"}   # a proposed Created's source (owner: a date typed on the review page)
BEFORE_DAY = "Before 2020"                    # a Created from a physical card photo (owner Q6): HISTORY_DAY, createdBefore 2020
HISTORY_DAY = "2019-01-01"                    # before every dated card: the team's Discord began in 2019-02
HISTORY_IMAGE = re.compile(r"[\w.-]+\.webp\Z")
HISTORY_LIST = "-list.avif"                    # a Morgue entry's list copy of its picture: <webp stem>-list.avif, 360 px
HISTORY_STATS = ("hp", "def", "atk", "spd")
HISTORY_REMOVE = ("remove", "drop")           # a type fact's ops taking the type away (AC discord_facts writes remove)


def log(*args):
    print(*args, flush=True)


def fetch(url, tries=3):
    headers = {"User-Agent": "card-browser-build"}
    for attempt in range(tries):
        try:
            with urlopen(Request(url, headers=headers), timeout=60) as r:
                return r.read()
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(2 * (attempt + 1))


def norm(text):
    """Lenient name key for showing icons: case, spaces, _ - . ' don't matter. (Looser than the bot's parser on
    purpose: the website only decides which image to show, it never judges whether a card is correct.)"""
    return re.sub(r"[\s_\-.'’]+", "", (text or "").lower())


def alnum(text):
    """Looser key for hand-typed lists (the ban list): letters and digits only."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def slugify(name):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-") or "card"


# ---- stand-ins of the bot's card classes (its data, none of its code) ------------------------------------------
class _Obj:
    """A record's keys as fields (stand_in)."""


class CardInfo(_Obj):
    """Stub of the bot's CardInfo (commands/card_models.py): its fields, no code."""


class CardStats(_Obj):
    """Stub of the bot's CardStats."""


# fields the site reads; other known fields
CARD_FIELDS = {"card_type", "path", "timestamp", "ability", "stars", "subtype", "series", "types", "stats", "problems", "author",
               "blob_sha", "parsed_values"}
# may be missing; archived: a deleted PSD's record; version: a version's start and end (analytics.when)
CARD_FIELDS_OPTIONAL = {"name", "display_name", "duplicate_of", "creatures", "note", "hidden", "problems_ok", "allow_high_stats",
                        "subseries", "parser_version", "archived", "version", "created",
                        "variant", "variant_of", "variants",             # a PSD's pictures (PARTS_EDITOR.md §2.4)
                        "art", "ability_art"}                            # from Card Edits.json (ability_art: older records')
STATS_FIELDS = {"hp", "defense", "attack", "speed"}
HISTORY_FIELDS = {"ability", "timestamp"}


def warn(message):
    """A warning in the log, and on the run's summary page in GitHub Actions."""
    log(f"warning: {message}")
    if os.environ.get("GITHUB_ACTIONS"):
        text = str(message).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")   # workflow command escaping
        print(f"::warning title=Card browser build::{text}", flush=True)


def bot_field_warnings(stats, old_stats):
    """Fields the site reads that the bot's objects lack, and fields it doesn't know (a rename in card_models.py)."""
    out = []
    def check(source, objs, needed, known):
        objs = [o for o in objs if isinstance(o, _Obj)]
        for field in sorted(needed):
            missing = sum(1 for o in objs if field not in o.__dict__)
            if missing:
                out.append(f"{source}: {missing} of {len(objs)} lack the field {field!r} (renamed in the bot?); "
                           f"the site shows them without it")
        extra = {}
        for o in objs:
            for field in o.__dict__.keys() - known:
                extra[field] = extra.get(field, 0) + 1
        for field, n in sorted(extra.items()):
            out.append(f"{source}: {n} have the field {field!r} the site doesn't know (new or renamed in the bot?); it isn't shown")
    cards = list(stats.values())
    check("stats.json cards", cards, CARD_FIELDS, CARD_FIELDS | CARD_FIELDS_OPTIONAL)
    check("stats.json stat lines", [getattr(c, "stats", None) for c in cards] + [x for c in cards for x in getattr(c, "creatures", None) or []],
          STATS_FIELDS, STATS_FIELDS)
    old = [o for versions in old_stats.values() for o in versions or []]
    check("old_stats.json cards", old, HISTORY_FIELDS, CARD_FIELDS | CARD_FIELDS_OPTIONAL)
    return out


def psd_sizes(path):
    """{blob sha: bytes} of the PSDs in a trees API reply (git's tree has no sizes, the blobless clone no blobs); {}
    when there is none."""
    if not path:
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        items = data["tree"]
    except (OSError, ValueError, KeyError, TypeError) as e:
        warn(f"no PSD sizes: {type(e).__name__}: {e}")
        return {}
    if data.get("truncated"):
        warn("PSD sizes: the trees API cut the list short")
    return {i["sha"]: i["size"] for i in items if isinstance(i, dict) and i.get("type") == "blob"
            and str(i.get("path", "")).lower().endswith(".psd") and isinstance(i.get("size"), int)}


def psd_records(data):
    """The records of psd_details.json by blob sha; {} for anything but its shape."""
    cards = data.get("cards") if isinstance(data, dict) else None
    return {sha: rec for sha, rec in cards.items() if isinstance(rec, dict)} if isinstance(cards, dict) else {}


# ---- the card sync's data (db/ on the branch data, AutoCroissant docs/Campaigns/DATA_BUILD_ACTION.md §8, §10) ----------
# site.yml checks it out and sets CARD_DATA_DIR; the build needs it.
CARD_DATA_DIR = os.environ.get("CARD_DATA_DIR", "")
DB_SCHEMA = 1                                 # AutoCroissant card_db.SCHEMA


def stand_in(cls, rec):
    """A cls stand-in with rec's keys as its fields."""
    if not isinstance(rec, dict):
        raise ValueError(f"a {cls.__name__} record is {type(rec).__name__}, not an object")
    obj = cls()
    obj.__dict__.update(rec)
    return obj


def card_of(rec):
    """A db/ record (card_db.record: CardInfo's attribute names; stats and creatures as CardStats') as a stand-in."""
    card = stand_in(CardInfo, rec)
    if card.__dict__.get("stats") is not None:
        card.stats = stand_in(CardStats, card.stats)
    if card.__dict__.get("creatures") is not None:
        card.creatures = [stand_in(CardStats, line) for line in card.creatures]
    return card


def db_cards(folder, name):
    """{name: record or [record, ...]} of db/<name>; ValueError for anything but a schema DB_SCHEMA card file."""
    with open(os.path.join(folder, name), encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or data.get("schema") != DB_SCHEMA or not isinstance(data.get("cards"), dict):
        raise ValueError(f"{name} is not a schema {DB_SCHEMA} card file")
    return data["cards"]


def load_card_data(folder):
    """(stats, old_stats, PSD records) from the card sync's db/: stats.json, old_stats.json and psd_details.json. No
    readable stats.json: SystemExit."""
    try:
        stats = {name: card_of(rec) for name, rec in db_cards(folder, "stats.json").items()}
    except Exception as e:
        raise SystemExit(f"error: can't load the card data ({os.path.join(folder, 'stats.json')}): {e}. Not building a site without it.")
    try:
        old_stats = {name: [card_of(rec) for rec in recs] for name, recs in db_cards(folder, "old_stats.json").items()}
    except Exception as e:
        warn(f"no card history: {e}")
        old_stats = {}
    try:
        with open(os.path.join(folder, DETAILS_JSON), encoding="utf-8") as fh:
            records = psd_records(json.load(fh))
    except Exception as e:
        log("no PSD details:", e)
        records = {}
    return stats, old_stats, records


def load_checks(folder):
    """(the automatic flags by PSD blob, the people's flags that went by PSD path) from the card data; ({}, {}) before the
    first run."""
    try:
        with open(os.path.join(folder, CHECKS_JSON), encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}, {}
    except Exception as e:
        warn(f"no card checks: {e}")
        return {}, {}
    return psd_records(data), data.get("cleared") or {}


PNG_CHANGES_JSON = "png_changes.json"          # db/: each card PNG change's visibly changed share (AutoCroissant png_changes)
PNG_RULE = 1                                   # its per-pixel rule (png_changes.RULE): a share by another rule is not read
PNG_VISIBLE = 0.05                             # a share this or more shows (png_changes.VISIBLE); one not measured shows too


def load_png_changes(folder):
    """{"<old blob>..<new blob>": share of the card's pixels visibly changed (None: unreadable)} by PNG_RULE; {} before the
    record (every change then shows)."""
    try:
        with open(os.path.join(folder, PNG_CHANGES_JSON), encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return {}
    except Exception as e:
        warn(f"no picture changes: {e}")
        return {}
    return {k: v[0] for k, v in (data.get("pairs") or {}).items() if isinstance(v, list) and len(v) == 2 and v[1] == PNG_RULE}


def picture_shown(changes, pair):
    """Whether a PNG change (old blob, new blob) shows (owner 11-09: about 5% of the card's pixels; calibrated: PNG_VISIBLE):
    a first upload, a share at PNG_VISIBLE or more, or one not measured (nothing hides before the record has it)."""
    old, new = pair or (None, None)
    if not old or not new:
        return True
    share = 0.0 if old == new else changes.get(f"{old}..{new}")
    return share is None or share >= PNG_VISIBLE


UNKNOWN_IF = (("NO STARS FOUND", "stars"), ("MISSPELT TYPE", "types"), ("NO ABILITY LAYER", "ability"))   # card_history


def unknown_fields(v):
    """What a reading could not know (AutoCroissant card_history.unknown): the title and types before parser 2, a field its
    parse failed on."""
    found = set()
    if getattr(v, "parser_version", None) is None:
        found.add("types")                        # parser 1 missed and mistook icons
        if not getattr(v, "display_name", None):
            found.add("display_name")
    for problem in getattr(v, "problems", None) or []:
        found.update(k for prefix, k in UNKNOWN_IF if str(problem).startswith(prefix))
    return found


def real_change(a, b):
    """Whether version b changed what the card is from version a (owner 11-09): its stats (a creature's too), stars, types,
    name or ability beyond formatting (text_key). A field either reading could not know is no change."""
    skip = unknown_fields(a) | unknown_fields(b)
    la, lb = analytics.line_of(getattr(a, "stats", None)), analytics.line_of(getattr(b, "stats", None))
    if la and lb and la != lb:
        return True
    ca = [analytics.line_of(x) for x in getattr(a, "creatures", None) or []]
    cb = [analytics.line_of(x) for x in getattr(b, "creatures", None) or []]
    if ca and cb and all(ca) and all(cb) and ca != cb:
        return True
    if "stars" not in skip and None not in (getattr(a, "stars", None), getattr(b, "stars", None)) and a.stars != b.stars:
        return True
    if "types" not in skip and Counter(getattr(a, "types", None) or []) != Counter(getattr(b, "types", None) or []):
        return True
    name = lambda v: getattr(v, "name", None) if "display_name" in skip else getattr(v, "display_name", None) or getattr(v, "name", None)
    if name(a) and name(b) and text_key(name(a)) != text_key(name(b)):      # a title's letter case is formatting too
        return True
    return "ability" not in skip and text_key(getattr(a, "ability", None)) != text_key(getattr(b, "ability", None))


def real_starts(chain):
    """[(start, its commit or None)] of the card's first version and each later one that changed it (real_change); chain:
    its versions oldest first, the current card last."""
    dated = [v for v in chain if isinstance(getattr(v, "timestamp", None), (int, float))]
    folded = [v for v, w in zip(dated, dated[1:]) if analytics.when(v) != analytics.when(w)] + dated[len(dated) - 1:]
    start = lambda v: (analytics.when(v), (getattr(v, "version", None) or {}).get("from_commit"))
    return [start(v) for i, v in enumerate(folded) if i == 0 or real_change(folded[i - 1], v)]


def set_updated(cards, real, data_key, shown_at):
    """Each card's ts ("updated", Recently updated) from its last real change (owner 11-09): the newest start of real
    (real_starts of its data's card) and its PNG's newest change shown_at (a picture change that shows, made by no pass,
    bake or guards commit); kept when neither is known. since goes when it is ts. Returns how many moved."""
    moved = 0
    for e in cards:
        if e.get("ts"):
            found = [t for t, _ in real.get(data_key(e), ())] + ([shown_at[e["png"]]] if e.get("png") in shown_at else [])
            if found and max(found) != e["ts"]:
                e["ts"], moved = max(found), moved + 1
        if e.get("since") is not None and e.get("since") == e.get("ts"):
            del e["since"]                        # the text started with the last change
    return moved


RECENT_ROWS = 60                              # app.js renderChanges: Recently updated's rows


def recent_texts(cards, history):
    """cards.json's recent: {id: its last earlier text} for the Recently updated rows
    (newest ts, ties at the last row kept) whose text changed with the update (history.js textChanged), so that tab needs
    no history.json."""
    rows = sorted((e for e in cards if e.get("ts") and not e.get("hidden")), key=lambda e: -e["ts"])
    last = rows[RECENT_ROWS - 1]["ts"] if len(rows) >= RECENT_ROWS else 0
    return {e["id"]: history[e["id"]][-1]["ability"] for e in rows if e["ts"] >= last and e.get("ability") and e["id"] in history
            and not (e.get("since") and e["since"] < e["ts"])}


def merge_flags(entry, record, cleared, second=False):
    """A card's automatic flags (checks: {"hand": note, "bars": note, "name": note}), beside the people's (flags); a
    person's that went is left out (its Card Edits entry stays, inert). second: a PSD's second picture, no name flag."""
    notes = {k: record[k] for k in FLAGS if (record or {}).get(k) and not (second and k == "name")}
    if notes:
        entry["checks"] = notes
    if (entry.get("flags") or {}).get("psd") and cleared.get(entry.get("psd")) == entry["flags"]["psd"]:
        del entry["flags"]


def check_of(checks, sha, path):
    """A PSD blob's checks record; none yet (not checked): its card's last one (card_models.card_name), the old blob's that
    save prunes with the new one's; none when two share the name. card-checks.yml's Commit keys shown flags by card."""
    if not sha or sha in checks:
        return checks.get(sha)
    name = os.path.splitext(os.path.basename(path))[0].replace("_", " ")
    last = [rec for rec in checks.values() if rec.get("card") == name]
    return last[0] if len(last) == 1 else None


def link_variants(cards):
    """The pictures of one PSD (stats.json variant, variant_of): variant 1 gets `variants` (the other ids, in picture
    order), each other picture `variantOf` (variant 1's id). A picture whose variant 1 isn't listed stays a plain card."""
    by_key = {card_key(e["key"]): e for e in cards}
    for e in cards:
        first = by_key.get(card_key(e.pop("_variantOf", None) or ""))
        if e.get("variant") and first is not None and first is not e:
            e["variantOf"] = first["id"]
            first.setdefault("variants", []).append(e)
    for e in cards:
        if e.get("variants"):
            e["variants"] = [v["id"] for v in sorted(e["variants"], key=lambda v: v["variant"])]
        elif e.get("variant") and not e.get("variantOf"):
            del e["variant"]                      # no other picture: a plain card


def details_parts(rec, e, by_id, meta, tree_blob, rec_blob):
    """The details record's VERSION 2 `parts` as one card's editor needs them (PARTS_EDITOR.md §2.5): the parts its picture
    shows, each with `shared` (the other pictures' names that show it) and `follow`; partState and the pending part edits
    from Card Edits.json; skipped edits (_psd.skipped, while that PSD is current); `stale` when the record isn't the PSD at HEAD.
    `partsTemplate`: the parts' template (a first ability or type icon); the record's own `template` stays."""
    parts = rec.get("parts")
    if not isinstance(parts, dict):
        return None
    n = e.get("variant") or 1
    first = by_id.get(e.get("variantOf")) or e
    group = [first] + [by_id[i] for i in first.get("variants", []) if i in by_id]
    pictures = {(c.get("variant") or 1): c["name"] for c in group}
    follow = [f for f in parts.get("follow") or [] if isinstance(f, dict)]

    def shows(p):
        v = p.get("variants")
        return v is None or n in v

    def view(p):
        v = p.get("variants")
        q = {**p, "shared": [name for k, name in sorted(pictures.items()) if k != n and (v is None or k in v)] if len(pictures) > 1 else [],
             "follow": [{"layer": f.get("layer"), "how": f.get("how")} for f in follow if p.get("id") in (f.get("of") or []) and shows(f)]}
        return q
    out = {k: [view(p) for p in parts.get(k) or [] if isinstance(p, dict) and shows(p)] for k in ("title", "ability")}
    out["follow"] = [f for f in follow if shows(f)]
    every = {str(p.get("id")) for k in ("title", "ability") for p in parts.get(k) or [] if isinstance(p, dict)}
    shas = {str(p.get("id")): p.get("sha") for k in ("title", "ability") for p in parts.get(k) or [] if isinstance(p, dict)}
    state, pending = {}, {}
    for key, p in ((meta or {}).get("parts") or {}).items():
        if key == "+ability":
            state[key] = "stale" if out["ability"] else "pending"
        elif key not in every:
            state[key] = "gone"
        else:
            state[key] = "pending" if p.get("sha") == shas.get(key) else "stale"
        pending[key] = {k: p[k] for k in ("field", "text", "delete", "was", "sha", "psd", "layer") if k in p}
    verdict = (meta or {}).get("_psd") or {}
    skipped = verdict.get("skipped") if tree_blob and isinstance(verdict.get("psd"), str) and tree_blob.startswith(verdict["psd"]) else None
    return {"parts": out, "partsTemplate": parts.get("template"), "partState": state, "partEdits": pending,
            "skipped": {k: {**v, "at": verdict.get("at")} for k, v in skipped.items() if isinstance(v, dict)} if isinstance(skipped, dict) else {},
            "psdBlob": rec_blob, "stale": bool(e.get("reparsePending") or (tree_blob and rec_blob and tree_blob != rec_blob)),
            "picture": {"n": n, "cards": [{"n": c.get("variant") or 1, "id": c["id"], "name": c["name"]} for c in group]} if len(group) > 1 else None}


# ---- the card's own colours (AutoCroissant psd_details VERSION 3: each type layer's "runs") ---------------------------
INK_NEAR = 40                                 # colours this close to a layer's main ink (each channel) go with it
INK_BLOCK = 3                                 # the fewest characters in a row a piece of the card's text must share with its layers
INK_SHARE = 0.8                               # of a colour run's letters that must line up for it to paint
INK_FOLD = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\n": " ", "\r": " ", "\t": " ", "\x03": " "})


def _ink_rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def layer_inks(t):
    """A details text layer's (text, [colour or None a character]): its runs, else its one colour (none known: a record
    before VERSION 3 with several). Accents only (owner 11-08): its main ink (the most used) and the colours near it are
    left out, the site's text colour standing for them."""
    text = t.get("text") if isinstance(t, dict) else None
    if not isinstance(text, str) or not text:
        return "", []
    good = lambda c: c if isinstance(c, str) and COLOR_RE.match(c) else None
    colours, runs = [good(c) for c in t.get("colors") or []], t.get("runs")
    if isinstance(runs, list) and runs:
        per = [None] * len(text)
        for r in runs:
            if isinstance(r, list) and len(r) == 3 and all(isinstance(x, int) for x in r) and 0 <= r[2] < len(colours):
                for i in range(max(0, r[0]), min(r[1], len(text))):
                    per[i] = colours[r[2]]
    elif len(colours) == 1:
        per = [colours[0]] * len(text)
    else:
        return text, [None] * len(text)
    used = Counter(c for ch, c in zip(text, per) if c and not ch.isspace())
    if used:
        main = _ink_rgb(used.most_common(1)[0][0])
        per = [c if c and max(abs(x - y) for x, y in zip(_ink_rgb(c), main)) > INK_NEAR else None for c in per]
    return text, per


def _fold(s):
    return "".join(ch.lower() if len(ch.lower()) == 1 else ch for ch in s.translate(INK_FOLD))


def drawn_spans(text):
    """[(start, end)] of what text.js draws as icons and badges in card text (textcolor.js drawnSpans): never painted."""
    return ([m.span() for m in re.finditer(r"\[[^\[\]\n]{1,52}\]", text)] + [m.span() for m in COST_RE.finditer(text)]
            + [m.span() for m in re.finditer(r"\((-?[0-9A-Za-z/]{2,8}|[Pp])\)", text) if tag_info(m.group(1), {})])


def field_inks(shown, layers, skip=()):
    """[[start, end, colour]] on shown (the card's name or ability) from its layers' layer_inks, lined up by characters
    (difflib, pieces of INK_BLOCK or more, unless the whole text); a run of one colour paints only when INK_SHARE of its
    letters line up (a word edited away leaves no stray letters); blanks and skip ([(start, end)]) unpainted."""
    if not shown or not layers:
        return []
    src, per = "", []
    for text, colours in layers:
        if src:
            src, per = src + "\n", per + [None]
        src, per = src + text, per + colours
    if not any(per):
        return []
    to = [None] * len(src)
    least = min(INK_BLOCK, len(shown))
    for i, j, n in SequenceMatcher(None, _fold(src), _fold(shown), autojunk=False).get_matching_blocks():
        if n >= least:
            to[i:i + n] = range(j, j + n)
    paint, run = [None] * len(shown), [None, []]

    def close():
        hits = [to[i] for i in run[1] if to[i] is not None]
        if run[0] and run[1] and len(hits) >= INK_SHARE * len(run[1]):
            for j in hits:
                paint[j] = run[0]
    for i, ch in enumerate(src):
        if ch.isspace():
            continue
        if per[i] != run[0]:
            close()
            run = [per[i], []]
        run[1].append(i)
    close()
    for a, b in skip:
        paint[a:b] = [None] * (b - a)
    out = []
    for i, c in enumerate(paint):
        if not c or shown[i].isspace():
            continue
        if out and out[-1][2] == c and not shown[out[-1][1]:i].strip():
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1, c])
    return out


def card_inks(e, rec):
    """The colours the card prints its name and ability in: {"name": [[start, end, colour]], "ability": [...]} (only the
    fields with any), or None. The layers: the record's parts this picture shows (title, ability), else its template's."""
    texts = [t for t in rec.get("text") or [] if isinstance(t, dict)] if isinstance(rec.get("text"), list) else []
    if not texts:
        return None
    by_id = {t.get("id"): t for t in texts}
    parts, n = rec.get("parts"), e.get("variant") or 1
    template = rec.get("template") if isinstance(rec.get("template"), dict) else {}
    out = {}
    for field, role in (("name", "title"), ("ability", "ability")):
        if isinstance(parts, dict):
            shown = [p for p in parts.get(role) or [] if isinstance(p, dict) and (p.get("variants") is None or n in (p.get("variants") if isinstance(p.get("variants"), list) else ()))]
            layers = [by_id[p.get("id")] for p in shown if isinstance(p.get("id"), int) and p.get("id") in by_id]
        else:
            paths = [template.get("name_layer")] if field == "name" else template.get("ability_layers") or []
            layers = [next((t for t in texts if t.get("layer") == path and t.get("visible")), None) for path in paths]
        shown_text = e.get(field) if isinstance(e.get(field), str) else ""
        found = field_inks(shown_text, [layer_inks(t) for t in layers if t], drawn_spans(shown_text) if field == "ability" else ())
        if found:
            out[field] = found
    return out or None


# ---- the site's word colours (owner 2026-11-11): one palette for the website's card text and TTS's Card details -----
# never the card's own colours or Card Edits colors (the card image's: the mock-up). textcolor.js wordColors is word_colors.
STAT_COLORS = {"hp": "#2fbf3a", "def": "#3d63ff", "atk": "#ff3b3b", "spd": "#ffd21f"}          # owner 2026-11-11
COUNTER_COLORS = {"points": "#00ffae", "bricks": "#a0522d", "sp": "#ffff00"}                   # the TTS table's counters (text.js COSTS)
TOKEN_RE = re.compile(r"\[[^\[\]\n]{1,52}\]")
WORD_NUM = r"(?:[+\-\u2212]?(?:[0-9]+(?:\.[0-9]+)?%?|X)|[x\u00d7][0-9]+(?:\.[0-9]+)?)"     # textcolor.js NUM
WORD_UNIT = re.compile(rf"(?<![A-Za-z0-9_.])({WORD_NUM}[ \t]*)?(?:(hp|def|atk|spd)|(points|bricks|sp|star[ \t]+points))(?![A-Za-z0-9_])"
                       rf"|(?<![A-Za-z0-9_.])({WORD_NUM})[ \t]*(?:(health|attack|defen[cs]e|speed)|(point|brick|star[ \t]+point))(?![A-Za-z0-9_])",
                       re.I | re.A)                   # textcolor.js UNIT: a stat with its number; Health & co. only after one
WORD_TIMES = re.compile(r"[+\-\u2212]?x\s*")         # textcolor.js TIMES: "2 x DEF"'s "x" a times sign ("X" a number)
WORD_LONG = {"health": "hp", "attack": "atk", "defense": "def", "defence": "def", "speed": "spd"}
TTS_BACK = (15, 23, 41)                       # Global.lua detailsPanel: the panel (opaque)
TTS_SEEN = 3                                  # a colour's least contrast with it, else a lighter shade there (TTS can't outline a word)


def text_palette(cards, chart=None, swatch_list=()):
    """cards.json `palette` and tts.json's colours: the stats', the counters', and each status card's (buff, debuff;
    app.js statusNames) in the status chart's colour (status_colors), else its swatch."""
    fills = {str(s.get("name")).lower(): s.get("color") for s in swatch_list or () if isinstance(s, dict)}
    fills.update({str(n).lower(): c for n, c in (chart or {}).items()})
    names = dict.fromkeys(str(c["name"]) for c in cards if c.get("type") in ("buff", "debuff") and c.get("name"))
    return {"stats": dict(STAT_COLORS), "counters": dict(COUNTER_COLORS),
            "statuses": {n: fills[n.lower()] for n in names if isinstance(fills.get(n.lower()), str) and COLOR_RE.match(fills[n.lower()])}}


def status_patterns(names):
    """textcolor.js statusSpans' patterns: the status names longest first, any case, whole words."""
    names = sorted((n.strip() for n in names if isinstance(n, str) and n.strip()), key=len, reverse=True)
    return [re.compile(r"(?<![A-Za-z])" + "[\\s\x03]+".join(map(re.escape, n.split())) + r"(?![A-Za-z])", re.I) for n in names]


def status_spans(text, patterns):
    """textcolor.js statusSpans: [(start, end)] of the status words in text (none over an earlier one or a [token]) that
    start with a capital, sorted."""
    taken = [(*m.span(), False) for m in TOKEN_RE.finditer(text)]
    for p in patterns:
        for m in p.finditer(text):
            a, b = m.span()
            if b > a and not any(a < e and s < b for s, e, _ in taken):
                taken.append((a, b, True))
    return sorted((a, b) for a, b, word in taken if word and "A" <= text[a] <= "Z")


def word_colors(text, palette, patterns=None, drawn=None):
    """textcolor.js wordColors: [(start, end, colour)] of the palette's words in text, in order, apart: status words
    first, then stats with their numbers and counters; none over another or over drawn ([(start, end)]; default
    drawn_spans, the icons and badges the site draws). patterns: status_patterns of the palette's statuses."""
    statuses = palette.get("statuses") or {}
    fill, out = {n.lower(): c for n, c in statuses.items()}, []
    taken = list(drawn_spans(text) if drawn is None else drawn)

    def put(a, b, colour):
        if isinstance(colour, str) and COLOR_RE.match(colour) and not any(a < e and s < b for s, e in taken):
            taken.append((a, b))
            out.append((a, b, colour))
    for a, b in status_spans(text, status_patterns(statuses) if patterns is None else patterns):
        put(a, b, fill.get(" ".join(re.split(r"[\s\x03]+", text[a:b].lower()))))
    for m in WORD_UNIT.finditer(text):
        times = bool(WORD_TIMES.fullmatch(m[1] or m[4] or ""))
        if m[4] is not None and (times or ((m[5] or "").lower() == "attack" and m[4][0] not in "+-\u2212")):   # "1 attack": attacks counted
            continue
        stat = m[2] or (m[5] and WORD_LONG[m[5].lower()])
        counter = None if stat else "sp" if re.match(r"(?:sp|star)", m[3] or m[6], re.I) else "bricks" if (m[3] or m[6]).lower().startswith("brick") else "points"
        put(m.end() - len(m[2] or m[3]) if times else m.start(), m.end(),
            (palette.get("stats") or {}).get(stat.lower()) if stat else (palette.get("counters") or {}).get(counter))
    return sorted(out)


def unlinked(runs, text, links):
    """runs ([(start, end, colour)]) less those over a card name (links: [(start, end, card)], name_links' spans) that
    isn't their own word's (text.js render: "Poison" in "Poison Circle" stays plain)."""
    return [r for r in runs if all(r[1] <= a or b <= r[0] or fold_name(text[r[0]:r[1]]) in (fold_name(card["name"]), fold_name(card.get("key")))
                                   for a, b, card in links)]


def _contrast(c, back):
    a, b = _rel_lum(*_ink_rgb(c)), _rel_lum(*back)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def tts_seen(colour):
    """colour as TTS's Card details draws it (owner 11-11): under TTS_SEEN against the panel, the least lighter shade of
    its hue that reaches it (HLS lightness up in 1% steps, saturation kept: black a grey); None when not a colour."""
    if not (isinstance(colour, str) and COLOR_RE.match(colour)):
        return None
    h, light, sat = colorsys.rgb_to_hls(*(x / 255 for x in _ink_rgb(colour)))
    for k in range(101):
        shade = colour if k == 0 else "#%02x%02x%02x" % tuple(round(x * 255) for x in colorsys.hls_to_rgb(h, light + (1 - light) * k / 100, sat))
        if _contrast(shade, TTS_BACK) >= TTS_SEEN:
            return shade


def tts_words(text, palette, icons, patterns=None, links=None):
    """tts.json `ac` (Global.lua painted): the ability's palette words as the site draws them (word_colors, unlinked by
    links: name_links') through game_words, [[text, colour]] in order, a piece the nth find of its text after the last one
    when [text, colour, n] (found by text, as MoonSharp's strings aren't bytes). A cost's words take their counter's
    colour (TTS draws no badge), icons and timing tags none (Global.lua withBadges); a dark colour in tts_seen's shade."""
    text = text or ""
    drawn = [m.span() for m in TOKEN_RE.finditer(text)] + [m.span() for m in re.finditer(r"\((-?[0-9A-Za-z/]{2,8}|[Pp])\)", text) if tag_info(m.group(1), {})]
    paint = [None] * len(text)
    for a, b, colour in unlinked(word_colors(text, palette, patterns, drawn), text, links(text, spans=True) if links else ()):
        paint[a:b] = [tts_seen(colour)] * (b - a)
    at = []
    shown = game_words(text, icons, at)
    runs = []
    for i, colour in enumerate(paint[j] if j is not None else None for j in at):
        if not colour or shown[i].isspace():
            continue
        if runs and runs[-1][2] == colour and not shown[runs[-1][1]:i].strip():
            runs[-1][1] = i + 1
        else:
            runs.append([i, i + 1, colour])
    pieces, after = [], 0
    for a, b, colour in runs:
        n, j = 1, shown.find(shown[a:b], after)
        while j != a:
            n, j = n + 1, shown.find(shown[a:b], j + 1)
        pieces.append([shown[a:b], colour] + [n] * (n > 1))
        after = b
    return pieces


def types_row(types, rec):
    """The types as the picture prints them (the record's header icons, row by row), in the card's spelling; None when they
    are in that order already or the record's are others (an edit not baked yet)."""
    head, types = rec.get("header"), types or []
    icons = head.get("types") if isinstance(head, dict) else None
    keys = [type_keys([u.get("name")])[0] for u in icons.get("row") or []] if isinstance(icons, dict) else []
    if sorted(keys) != type_keys(types):
        return None
    names = {type_keys([t])[0]: t for t in types}
    printed = [names[k] for k in keys]
    return printed if printed != types else None


def join_details(cards, records, tree, edits=None):
    """
    The record of each card's PSD: by its blob at HEAD, else the blob the bot parsed, else the newest record for its path.

    Flags the card (details: true in cards.json) and returns {card id: record + id and name} for data/details/<id>.json.
    A duplicate (same PSD) gets its original's record. A VERSION 2 record's parts come as details_parts() gives them; the
    part edits live in the PSD's entry (variant 1's). `addRoom`: card_checks' room on a card with no ability (the box a
    "+ability" goes in, or false: no room, the editor offers none); `addLook`: its look (how the bake sets it).
    """
    by_path, blob_of = {}, {id(rec): sha for sha, rec in records.items()}
    for rec in records.values():
        path = rec.get("path")
        if path and str(rec.get("at") or "") >= str(by_path.get(path, {}).get("at") or ""):
            by_path[path] = rec
    by_id = {e["id"]: e for e in cards}
    out = {}
    for e in cards:
        path = e.get("psd")
        rec = (records.get(tree.get(path, "")) or records.get(e.get("_blob") or "") or by_path.get(path)) if path else None
        plain = e.pop("_plain", None)             # apply_edits' pending without the part edits' fields
        room, look = e.pop("_room", None), e.pop("_look", None)
        if rec:
            e["details"] = True
            try:
                inks = card_inks(e, rec)
            except Exception as error:            # an odd record never fails the build
                warn(f"{path}: no text colours ({type(error).__name__}: {error})")
                inks = None
            if inks:
                e["ink"] = inks                   # the card's own colours (textcolor.js inkOf)
            if isinstance(rec.get("creature_bars"), dict):
                e["creatureBars"] = rec["creature_bars"]    # a bar per creature: each one's stats bake
            if isinstance(rec.get("stat_caps"), dict):
                e["statCaps"] = rec["stat_caps"]            # the card's own display: more is refused when typed (edit.js)
            printed = types_row(e.get("types"), rec)
            if printed:
                e["typesRow"] = printed                     # its icons are drawn in this order (grid.js typeIcons)
            out[e["id"]] = {**rec, "id": e["id"], "name": e["name"]}      # the card's id and shown name win
            if e.get("dup") and not e.get("variantOf") and by_id.get(e["dup"], {}).get("psd") == path:
                out[e["id"]].pop("parts", None)   # a numbered PNG of the PSD: not its first picture's boxes (§4.1: tag the variant layers)
                continue
            first = by_id.get(e.get("variantOf")) or e
            found = (edits or {}).get(card_key(first["key"]))
            parts = details_parts(rec, e, by_id, found[1] if found else None, tree.get(path), blob_of.get(id(rec)))
            if parts is not None:
                out[e["id"]].update(parts)
                if room is not None:
                    out[e["id"]]["addRoom"] = room    # a "+ability"'s box, or false: no room (edit.js, mockup.js)
                if room and look:
                    out[e["id"]]["addLook"] = look    # its font, px, leading, colour, stroke, just (mockup.js drawAdded)
                shown = {str(p.get("id")) for k in ("title", "ability") for p in parts["parts"][k]}
                here = {p["field"] for k, p in parts["partEdits"].items() if "field" in p and (k == "+ability" or k in shown
                        or (parts["partState"].get(k) == "gone" and first is e))} - set(e.get("siteOnly") or [])
                pending = sorted(set((e.get("pending") or []) if plain is None else plain) | here)   # a part's field: on the pictures showing its layer
                if pending:
                    e["pending"] = pending
                else:
                    e.pop("pending", None)
    return out


FONTS_DIR = "MDW/Fonts"                       # the PSDs' fonts, top level only (AutoCroissant font_check.FONTS_DIR)
FONT_EXTENSIONS = (".ttf", ".otf", ".ttc", ".otc")
WEB_FONTS = (".ttf", ".otf")                  # what the mock-up loads from raw (a collection's face: only its WOFF2 copy)
FONT_NAMES = "fonts.json"                     # in CACHE: each font file's face names and size, by blob sha
FONT_NAMES_VERSION = 2                        # bump when font_faces changes (2: PostScript names only, as font_check since 2026-10-23)
FONT_WEB_MAX = 8 * 1024 * 1024                # a bigger font (its WOFF2 copy, else the file) isn't offered: the mock-up draws a stand-in
GLYPH_SET = "".join(map(chr, range(33, 127))) + "\u2122\u00ae\u00a9\u00e9\u2019\u2014\u2013\u2026\u201c\u201d"   # typed characters
#   mockup.js checks (psd_edit.PLAIN_MARKS among them)
MGP_FONT = "MyriadPro-Regular"                # psd_edit.MGP_FONT: the bake sets a typed letter its font lacks in it
NOTDEF_MAX = 600                              # a longer .notdef path: a frame of its bounds
GAPS_VERSION = 2                              # bump when font_gaps changes (2: empty glyphs)


def ps_name(name):
    """A name as FreeType reports PostScript names: ASCII 33-126 without []{}()<>/% (font_check.ps_name)."""
    return re.sub(r"[^!-~]|[\[\]{}()<>/%]", "", name)


NAME_CODECS = {0: "utf_16_be", 3: {0: "utf_16_be", 1: "utf_16_be", 10: "utf_16_be", 2: "shift_jis", 3: "gb2312", 4: "big5", 5: "euc_kr", 6: "johab"},
               1: {0: "mac_roman", 6: "mac_greek", 7: "mac_cyrillic", 29: "mac_latin2", 35: "mac_turkish", 37: "mac_iceland"},
               2: {0: "ascii", 1: "utf_16_be", 2: "latin_1"}}          # fontTools encodingTools' map, the common part


def _name_text(platform, encoding, raw):
    """A name record's text as fontTools' toUnicode decodes it (an unknown encoding as ASCII); None when it can't."""
    codec = NAME_CODECS.get(platform, "ascii")
    codec = codec.get(encoding, "ascii") if isinstance(codec, dict) else codec
    try:
        return raw.decode(codec)
    except (UnicodeDecodeError, LookupError):
        return None


def font_faces(data):
    """
    The PostScript name of each face of a TrueType / OpenType font file, as AutoCroissant's font_check.face_names reads it
    with fontTools (without it): name ID 6, else 4, else 1 (the first decodable record, an English one preferred, as
    fontTools' getDebugName), through ps_name. A .ttc / .otc gives one per face. Raises ValueError for a file it can't read.
    """
    import struct
    try:
        offsets = list(struct.unpack_from(f">{struct.unpack_from('>I', data, 8)[0]}I", data, 12)) if data[:4] == b"ttcf" else [0]
        out = []
        for off in offsets:
            tables = {data[off + 12 + 16 * i: off + 16 + 16 * i]: struct.unpack_from(">II", data, off + 20 + 16 * i)
                      for i in range(struct.unpack_from(">H", data, off + 4)[0])}
            records = []
            if b"name" in tables:
                base = tables[b"name"][0]
                _, count, strings = struct.unpack_from(">HHH", data, base)
                for i in range(count):
                    platform, encoding, lang, nid, length, at = struct.unpack_from(">HHHHHH", data, base + 6 + 12 * i)
                    records.append((nid, platform, lang, _name_text(platform, encoding, data[base + strings + at: base + strings + at + length])))

            def pick(nid):                        # fontTools' getDebugName: Windows English, else Mac English, else the last read
                some = mac = None
                for n, platform, lang, value in records:
                    if n != nid or value is None:
                        continue
                    some = value
                    if (platform, lang) == (3, 0x409):
                        return value
                    if (platform, lang) == (1, 0) and mac is None:
                        mac = value
                return mac or some
            out.append(ps_name(next((n for n in (pick(i) for i in (6, 4, 1)) if n), "")))
        return out
    except struct.error as e:
        raise ValueError(f"not a font file ({e})")


def font_gaps(data):
    """
    Per face of a font file: [the GLYPH_SET characters its cmap lacks, its .notdef as [advance, SVG path] in 1/1000 em,
    y up ([advance] when empty; a frame of its bounds past NOTDEF_MAX), those its glyph for is empty (Belisa plumilla
    manual's ':')], or None when it draws them all. The bake sets such a typed character in another font
    (psd_edit.glyph_fonts), else as the .notdef (no_glyph), and mockup.js so.
    """
    import struct
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.svgPathPen import SVGPathPen
    from fontTools.ttLib import TTFont
    out, many = [], data[:4] == b"ttcf"
    for i in range(struct.unpack_from(">I", data, 8)[0] if many else 1):
        font = TTFont(io.BytesIO(data), lazy=True, fontNumber=i if many else -1)
        cmap = font.getBestCmap() or {}
        lacks = "".join(c for c in GLYPH_SET if ord(c) not in cmap)
        glyphs = font.getGlyphSet()

        def empty(g):
            pen = BoundsPen(glyphs)
            glyphs[g].draw(pen)
            return pen.bounds is None
        blank = "" if "SVG " in font else "".join(c for c in GLYPH_SET if ord(c) in cmap and empty(cmap[ord(c)]))
        if not lacks and not blank:
            out.append(None)
            continue
        em, name = 1000 / font["head"].unitsPerEm, font.getGlyphOrder()[0]
        pen = SVGPathPen(glyphs, lambda v: str(round(v * em)))
        glyphs[name].draw(pen)
        path = pen.getCommands()
        if len(path) > NOTDEF_MAX:
            bounds = BoundsPen(glyphs)
            glyphs[name].draw(bounds)
            x0, y0, x1, y1 = (round(v * em) for v in bounds.bounds)
            t = max(1, round(min(x1 - x0, y1 - y0) / 12))
            path = f"M{x0} {y0}H{x1}V{y1}H{x0}ZM{x0 + t} {y0 + t}V{y1 - t}H{x1 - t}V{y0 + t}Z"
        adv = round(font["hmtx"][name][0] * em)
        out.append([lacks, [adv, path] if path else [adv], blank])
    return out


def font_bytes(path):
    local = os.path.join(REPO, path)
    if os.path.isfile(local):
        with open(local, "rb") as fh:
            return fh.read()
    return fetch(RAW + quote(path))


def web_fonts(tree, names):
    """
    {font name: {"file": MDW/Fonts path, "_bytes": its size, "_face": its index in a .ttc / .otc, "lacks", "notdef" and
    "empty": font_gaps'}} for the PSD fonts in
    names a top-level MDW/Fonts file supplies, as font_check decides it (a face with exactly that PostScript name; the
    first file by path wins), for the mock-up to load as a web font (web_woff2 keeps those it can). Face names (and a used
    file's gaps) are cached by blob sha
    in CACHE/fonts.json (a file is read, from the checkout or downloaded, only when its blob is new); never fails.
    """
    path = os.path.join(CACHE, FONT_NAMES)
    try:
        with open(path, encoding="utf-8") as fh:
            cached = json.load(fh)
        cached = cached.get("fonts", {}) if cached.get("version") == FONT_NAMES_VERSION else {}
    except (OSError, ValueError, AttributeError):
        cached = {}
    files = sorted(p for p in tree if p.startswith(FONTS_DIR + "/") and "/" not in p[len(FONTS_DIR) + 1:] and p.lower().endswith(FONT_EXTENSIONS))
    ok = lambda row: isinstance(row, dict) and isinstance(row.get("faces"), list) and isinstance(row.get("bytes"), int)

    def read(p):                                  # one bad or unreachable font never stops the build
        try:
            data = font_bytes(p)
            return {"faces": font_faces(data), "bytes": len(data)}
        except Exception as e:
            log(f"font {p}: {e}")
            return None
    new = [p for p in files if not ok(cached.get(tree[p]))]
    with ThreadPoolExecutor(max_workers=8) as pool:   # a CI build downloads them the first time (no MDW/Fonts checkout)
        fresh = dict(zip(new, pool.map(read, new)))
    used, exact = {}, {}
    for p in files:
        sha = tree[p]
        row = cached.get(sha) if ok(cached.get(sha)) else fresh.get(p)
        if not row:
            continue
        used[sha] = row
        for i, ps in enumerate(row["faces"]):
            if isinstance(ps, str) and ps:
                exact.setdefault(ps, (p, i))
    names = sorted(n for n in names if isinstance(n, str) and n in exact)

    def gaps(p):                                  # None: not read (tried again next build)
        try:
            data = font_bytes(p)
        except Exception as e:
            log(f"font {p}: {e}")
            return None
        try:
            return font_gaps(data)
        except Exception as e:                    # no fontTools, or a font it can't read: its characters drawn as today
            log(f"font gaps {p}: {type(e).__name__}: {e}")
            return []
    todo = sorted(p for p in {exact[n][0] for n in names}
                  if not isinstance(used[tree[p]].get("gaps"), list) or used[tree[p]].get("gv") != GAPS_VERSION)
    if todo and importlib.util.find_spec("fontTools"):
        with ThreadPoolExecutor(max_workers=8) as pool:
            for p, row in zip(todo, pool.map(gaps, todo)):
                if row is not None:
                    used[tree[p]].update(gaps=row, gv=GAPS_VERSION)
    try:
        os.makedirs(CACHE, exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as fh:
            json.dump({"version": FONT_NAMES_VERSION, "fonts": used}, fh, separators=(",", ":"))
        os.replace(path + ".tmp", path)
    except OSError as e:
        log(f"font names not cached: {e}")
    size = {p: used[tree[p]]["bytes"] for p in files if tree[p] in used}
    out = {}
    for name in names:
        p, i = exact[name]
        row = used[tree[p]].get("gaps") or []
        gap = row[i] if i < len(row) else None
        out[name] = {"file": p, "_bytes": size[p], **({} if p.lower().endswith(WEB_FONTS) else {"_face": i}),
                     **({"lacks": gap[0], "notdef": gap[1]} if gap else {}), **({"empty": gap[2]} if gap and len(gap) > 2 and gap[2] else {})}
    return out


WOFF2 = "woff2"                               # CACHE/woff2 and DIST/fonts: <blob16>-<woff2_tag>.woff2
ICON_FONT = re.compile(r"stoogedings", re.I)  # mockup.js ICON_FONT: never drawn as a web font, so no copy


WOFF2_VERSION = 1                             # bump when woff2_bytes changes: new names, so every copy is made again


def woff2_tag():
    """A hash of WOFF2_VERSION and the encoder's versions: another fontTools or brotli encodes under new names (as thumb_tag)."""
    import brotli
    from fontTools import version
    return hashlib.sha1(f"woff2 {WOFF2_VERSION} {version} {brotli.__version__}".encode()).hexdigest()[:6]


def woff2_bytes(data, face=None):
    """The font (a collection's face: its index) as WOFF2, every glyph kept (fontTools' woff2.compress), its cmap written
    anew by fontTools: Chrome refuses Apple Kid's own (a format 4 range past the last glyph)."""
    from fontTools.ttLib import TTFont
    font = TTFont(io.BytesIO(data), recalcBBoxes=False, recalcTimestamp=False, fontNumber=-1 if face is None else face)
    if "cmap" in font:
        font["cmap"]                              # decompiled, so compiled again on save
    font.flavor = "woff2"
    out = io.BytesIO()
    font.save(out, reorderTables=False)
    return out.getvalue()


def web_woff2(fonts, tree):
    """
    WOFF2 copies of the web fonts (full glyph sets; a collection's one face) in DIST/fonts, cached in CACHE/woff2 by
    blob, face and woff2_tag; adds "woff2" (its path in the site) to each entry of fonts. A file that fails, a copy over
    FONT_WEB_MAX, or no fontTools / brotli, leaves its entry without one (web_loadable then decides). Unused copies
    pruned; never fails.
    """
    try:
        tag = woff2_tag()
    except ImportError as e:
        warn(f"no WOFF2 fonts: {e.name or e} missing (pip install -r site/build/requirements.txt); the mock-up loads them from raw")
        return 0
    cache_dir = os.path.join(CACHE, WOFF2)
    os.makedirs(cache_dir, exist_ok=True)
    os.makedirs(os.path.join(DIST, "fonts"), exist_ok=True)
    key = lambda f: (f["file"], f.get("_face"))
    want = {key(f): f"{tree[f['file']][:16]}{'' if f.get('_face') is None else '-' + str(f['_face'])}-{tag}.woff2"
            for n, f in fonts.items() if not ICON_FONT.match(n) and f["file"] in tree}

    def make(k):
        dst = os.path.join(cache_dir, want[k])
        if os.path.exists(dst):
            return False
        try:
            data = woff2_bytes(image_bytes(k[0], tree[k[0]]), k[1])
            with open(dst + ".tmp", "wb") as fh:
                fh.write(data if len(data) <= FONT_WEB_MAX else b"")     # too big: an empty file, so never made again
            os.replace(dst + ".tmp", dst)
            return True
        except Exception as e:
            log(f"woff2 {k[0]}: {type(e).__name__}: {e}")
            return False
    with ThreadPoolExecutor(max_workers=4) as pool:
        made = sum(pool.map(make, sorted(want, key=want.get)))
    for n, f in fonts.items():
        name = want.get(key(f)) if not ICON_FONT.match(n) else None
        src = os.path.join(cache_dir, name) if name else None
        if src and os.path.exists(src) and os.path.getsize(src):
            link_or_copy(src, os.path.join(DIST, "fonts", name))
            f["woff2"] = f"fonts/{name}"
    for n in set(os.listdir(cache_dir)) - set(want.values()):
        os.remove(os.path.join(cache_dir, n))
    return made


def web_loadable(fonts):
    """Keeps the web_fonts entries the browser can load: with a WOFF2 copy, else a .ttf / .otf up to FONT_WEB_MAX (from
    raw; a collection's face has no such fallback). Drops the build's own keys."""
    for n, f in list(fonts.items()):
        face, size = f.pop("_face", None), f.pop("_bytes", None)
        if "woff2" not in f and (face is not None or not f["file"].lower().endswith(WEB_FONTS) or not size or size > FONT_WEB_MAX):
            del fonts[n]
    return fonts


def record_fonts(records):
    """The font names the text layers of the details records ask for (font, and lf: mockup.js draws a layer in it; fr:
    its letters in another font; the fonts of its faces: a letter its font can't draw), an added ability's (addLook)
    too, and MGP_FONT (glyph_fonts' last pick: psd_edit.glyph_fonts)."""
    return {MGP_FONT} | {n for rec in records for t in (rec.get("text") if isinstance(rec.get("text"), list) else [])
                         + [rec.get("addLook")] if isinstance(t, dict)
                         for n in [t.get("font"), t.get("lf"), *(r[-1] for r in t.get("fr") or () if isinstance(r, list) and r),
                                   *(f[0] for f in t.get("faces") or () if isinstance(f, list) and f)]
                         if isinstance(n, str)}


CARD_FONTS = "cardfonts.json"                # data/: the grid's Font filter, loaded on its first use
EDITING_JSON = "editing.json"                # data/: {card id: its EDITOR_FIELDS}, out of cards.json (app.js loadEditor)
EDITOR_FIELDS = ("blob", "webAliases", "statCaps", "creatureBars", "ink")   # read by edit mode only


def editor_split(cards):
    """(cards as cards.json carries them: without EDITOR_FIELDS, {card id: its EDITOR_FIELDS} for editing.json)"""
    side = {c["id"]: {k: c[k] for k in EDITOR_FIELDS if k in c} for c in cards if any(k in c for k in EDITOR_FIELDS)}
    return [{k: v for k, v in c.items() if k not in EDITOR_FIELDS} for c in cards], side


def columns(cards):
    """cards.json's cards as {"n", "cols": {field: [value, None where the card has none]}} (app.js rowsOf), the fields
    in the one order every card's own keeps; the rows as they are when no order fits or a card holds a None."""
    order = graphlib.TopologicalSorter()
    for c in cards:
        keys = list(c)
        for k in keys:
            order.add(k)
        for a, b in zip(keys, keys[1:]):
            order.add(b, a)
    try:
        fields = list(order.static_order())
    except graphlib.CycleError:
        return cards
    if any(v is None for c in cards for v in c.values()):
        return cards
    return {"n": len(cards), "cols": {k: [c.get(k) for c in cards] for k in fields}}


def card_fonts(cards, detail_files):
    """The Font filter's data: {"fonts": [PostScript name, most used first], "cards": {card id: [index, ...]}}. A card's
    fonts are its Details panel's (its record's "fonts" keys), so the two agree; a card without a record has none."""
    used = {}
    for e in cards:
        f = (detail_files.get(e["id"]) or {}).get("fonts")
        names = [n for n in f if isinstance(n, str) and n] if isinstance(f, dict) else []
        if names:
            used[e["id"]] = names
    count = Counter(n for names in used.values() for n in names)
    fonts = sorted(count, key=lambda n: (-count[n], n))
    at = {n: i for i, n in enumerate(fonts)}
    return {"fonts": fonts, "cards": {cid: [at[n] for n in names] for cid, names in used.items()}}


def stat(card, attr):
    return stat_of(getattr(card, "stats", None), attr)


def stat_of(stats, attr):
    value = getattr(stats, attr, -1)
    return value if isinstance(value, int) and value >= 0 else None


text_key = analytics.text_key


def text_start(card, old, text):
    """The version the card's current text started at: the card, or the earliest of the versions just before it that
    hold the same text, formatting aside (text_key; a stats or art change kept the text). None without a date. The card
    page dates its current text by its start (analytics.when: cards.json since), not by ts."""
    if not isinstance(getattr(card, "timestamp", None), (int, float)):
        return None
    start, key = card, text_key(text)
    dated = sorted((v for v in old or [] if isinstance(getattr(v, "timestamp", None), (int, float))), key=analytics.when)
    for v in reversed(dated):
        if not getattr(v, "ability", None) or text_key(v.ability) != key:
            break
        if analytics.when(v) < analytics.when(start):
            start = v
    return start


def renamed_into(old_stats, stats=()):
    """{card name: the names renamed into it, along the bot's archive tags' renamed_to chains}: one card's history (a name
    in stats is a card again: its own)."""
    to = {}
    for name, versions in old_stats.items():
        if name in stats:
            continue
        tag = getattr(versions[len(versions) - 1], "archived", None)
        if isinstance(tag, dict) and isinstance(tag.get("renamed_to"), str) and tag["renamed_to"] != name:
            to[name] = tag["renamed_to"]
    out = {}
    for name in to:
        seen, end = {name}, to[name]
        while end in to and end not in seen:
            seen.add(end)
            end = to[end]
        out.setdefault(end, []).append(name)
    return out


def date_text(entry, card, old):
    """entry's history (the card's older texts other than entry's ability, oldest first) and since (text_start's; dropped
    when it is ts, set_updated); each text's version and the one before it (_v: text_commits). Consecutive versions
    whose texts differ only in formatting (text_key) are one text: its last form, dated and linked by its first version
    (owner 11-09; the card data keeps every reading)."""
    dated = sorted((v for v in old or [] if isinstance(getattr(v, "timestamp", None), (int, float))), key=analytics.when)
    prev = {id(v): p for v, p in zip(dated + [card], [None] + dated)}
    undated = [v for v in old or [] if not isinstance(getattr(v, "timestamp", None), (int, float))]
    runs = []                                     # [key, first version, last text]
    for v in undated + dated:
        text = getattr(v, "ability", None)
        if not text:
            continue
        if runs and runs[-1][0] == text_key(text):
            runs[-1][2] = text
        else:
            runs.append([text_key(text), v, text])
    seen, versions = {text_key(entry["ability"]) if entry["ability"] else None}, []
    for key, v, text in runs:
        if key not in seen:                       # the current text's, or an earlier one listed
            seen.add(key)
            versions.append({"ts": analytics.when(v) if getattr(v, "timestamp", None) is not None else None, "ability": text,
                             "_v": (v, prev.get(id(v)))})
    if versions:
        entry["history"] = sorted(versions, key=lambda x: x["ts"] or 0)
    start = text_start(card, old, entry["ability"])
    entry["_v"] = (start, prev.get(id(start)))    # the current text's version
    if start is not None:
        entry["since"] = analytics.when(start)


def text_commits(e, lineage):
    """The commits (analytics.version_commit, None for no link) of e's older texts, oldest first, and of its current
    text, when it has older ones; the private _v fields dropped."""
    made = lambda v: analytics.version_commit(*(v or (None, None)), lineage)
    older = [made(v.pop("_v", None)) for v in e.get("history") or ()]
    current = made(e.pop("_v", None))
    return older, current


# ---- repo listing ----------------------------------------------------------------------------------
def repo_tree(rev="HEAD"):
    """{path: blob sha} for every file at rev (works in a sparse, blobless checkout)."""
    out = subprocess.run(["git", "-C", REPO, "ls-tree", "-r", "-z", rev], capture_output=True, check=True).stdout
    tree = {}
    for entry in out.decode("utf-8").split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            tree[path] = meta.split()[2]
    return tree


def card_png(path):
    """A card picture's path: a PNG in the card folders, not in MDW or Markers."""
    return path.lower().endswith(".png") and path.startswith(CARD_FOLDERS) and not any(p in SKIP_PARTS for p in path.split("/"))


def classify(path):
    """Folder-based classification for cards the bot hasn't parsed (mirrors AutoCroissant's CardClassifier)."""
    parts = path.split("/")
    stars = None
    if len(parts) >= 2:
        m = re.match(r"(\d+)\s*Stars?", parts[len(parts) - 2])
        stars = int(m.group(1)) if m else None
    top = parts[0]
    if top == "Field":
        return {"type": "field", "stars": stars}
    if top == "Items":
        return {"type": "item", "subtype": parts[1].lower() if len(parts) > 2 else None, "stars": stars}
    if top == "Creatures":
        return {"type": "creature", "series": parts[1] if len(parts) > 2 else None, "stars": stars}
    if top == "N.M.E":
        return {"type": "nme"}
    if top == "Auxiliary" and len(parts) > 2:
        sub = parts[1]
        if sub == "Minions":
            return {"type": "minion"}
        if sub == "Items":
            return {"type": "aux item"}
        if sub == "Status Effects":
            return {"type": "debuff" if "Debuffs" in parts else "buff", "stars": stars}
        return {"type": sub.lower()}
    return {"type": "unknown"}


def morgue_cards(tree, slug):
    """The Morgue's cards: each PSD in MORGUE with its PNG beside it, picture only, named by its file (slug: its id)."""
    out = []
    for path in sorted(tree):
        rest = path[len(MORGUE):]
        if path.startswith(MORGUE) and "/" not in rest and rest.lower().endswith(".psd") and path[:-4] + ".png" in tree:
            name = os.path.splitext(rest)[0].replace("_", " ")
            out.append({"id": slug(name), "name": name, "key": name, "type": "unknown", "psd": path, "png": path[:-4] + ".png",
                        "morgue": True})
    return out


def load_history(folder):
    """The card timelines before this repo (HISTORY_DIR: index.json, <card id>/timeline.json, its webps, _morgue/): {"dir",
    "cards": {card key: (folder, timeline)}, "morgue": [(folder, timeline)] (the Morgue's entries from Discord),
    "mdw": {card key: (folder, timeline)} (MDW Morgue cards' Discord pictures), "created": {card key: {date, source}}}; None
    without them. A bad file is skipped with a warning: never a failed build."""
    if not folder:
        return None
    try:
        with open(os.path.join(folder, "index.json"), encoding="utf-8") as fh:
            index = json.load(fh)
    except (OSError, ValueError) as e:
        warn(f"HISTORY_DIR {folder}: no index.json ({type(e).__name__}); the site goes without the card timelines")
        return None
    if not isinstance(index, dict) or index.get("version") != 1:
        warn(f"HISTORY_DIR {folder}: index.json isn't version 1; the site goes without the card timelines")
        return None
    out, bad = {"dir": folder, "cards": {}, "morgue": [], "mdw": {}, "created": {}}, []

    def read(sub):
        if not isinstance(sub, str) or ".." in sub.split("/") or sub.startswith("/"):
            return None
        try:
            with open(os.path.join(folder, sub, "timeline.json"), encoding="utf-8") as fh:
                t = json.load(fh)
        except (OSError, ValueError):
            return None
        if not isinstance(t, dict) or not isinstance(t.get("name"), str) or not isinstance(t.get("entries"), list):
            return None
        t["entries"] = [e for e in t["entries"] if isinstance(e, dict) and e.get("kind") in HISTORY_KINDS]
        return t
    for sub, row in (index.get("cards") or {}).items():
        t = read((row or {}).get("dir") or sub)
        if t and isinstance(t.get("key"), str):
            out["cards"][card_key(t["key"])] = ((row or {}).get("dir") or sub, t)
        else:
            bad.append(sub)
    for row in index.get("morgue") or ():
        t = read((row or {}).get("dir"))
        if t:
            out["morgue"].append((row["dir"], t))
        else:
            bad.append(str((row or {}).get("dir")))
    for row in index.get("mdw") or ():
        t = read((row or {}).get("dir"))
        if t and isinstance(row.get("card"), str):
            out["mdw"][card_key(row["card"])] = (row["dir"], t)
        else:
            bad.append(str((row or {}).get("dir")))
    for key, c in (index.get("created") or {}).items():
        day = (c or {}).get("date")
        try:
            ok = day == BEFORE_DAY or isinstance(day, str) and date.fromisoformat(day).isoformat() == day
        except ValueError:
            ok = False
        if ok and c.get("source") in HISTORY_FROM:
            out["created"][card_key(key)] = {"date": day, "source": c["source"], **({"same": True} if c.get("same") else {})}
        else:
            bad.append(f"created {key}")
    if bad:
        warn(f"HISTORY_DIR: {len(bad)} entries skipped: {', '.join(bad[:10])}")
    log(f"card timelines ({folder}): {len(out['cards'])} cards, {len(out['morgue'])} Morgue entries from Discord, "
        f"{len(out['mdw'])} Morgue cards' pictures, {len(out['created'])} Created dates")
    return out


def history_ts(e):
    """A timeline entry's date as epoch seconds; None when undated."""
    try:
        return int(datetime.fromisoformat(e["date"]).timestamp()) if isinstance(e.get("date"), str) else None
    except ValueError:
        return None


def history_rows(folder, t):
    """A timeline's Image versions rows, newest first (undated ones last): versions early (app.js versionList).
    k: kind; r: "first" for the first repo's versions (kind old repo); ts; ch: Discord channel; a, s: author and commit
    subject (old repo); fl: its file's name when not the card's (a rename, an MDW draft); as: the old card it was (a split,
    owner Q3); img (history/<folder>/<webp>), w, h; f: its sure
    fields' values; minor."""
    rows = []
    for e in t["entries"]:
        if e["kind"] not in HISTORY_ROWS:
            continue
        row = {"k": e["kind"], "ts": history_ts(e)}
        if e["kind"] == "old repo" and e.get("repo") == "first":
            row["r"] = "first"                    # the first repo's file (2022-08..2023-04)
        for src, key in (("channel", "ch"), ("author", "a"), ("subject", "s"), ("as", "as"), ("file", "fl")):
            if isinstance(e.get(src), str) and e[src]:
                row[key] = e[src]
        if isinstance(e.get("image"), str) and HISTORY_IMAGE.match(e["image"]):
            row["img"] = f"history/{folder}/{e['image']}"
            if isinstance(e.get("w"), int) and isinstance(e.get("h"), int):
                row["w"], row["h"] = e["w"], e["h"]
        fields = {k: f["value"] for k, f in (e.get("fields") or {}).items()
                  if isinstance(f, dict) and f.get("confidence") == "sure" and "value" in f}
        if fields:
            row["f"] = fields
        if e.get("minor"):
            row["minor"] = 1
        rows.append(row)
    return sorted(rows[::-1], key=lambda r: r["ts"] if r["ts"] is not None else float("-inf"), reverse=True)


def history_change(ch):
    """A timeline version's change from the one before (fields sure on both sides) as a Recorded changes row's parts
    (analytics.change's keys; moves: [stat, from, to] when a side lacks one of the four, as an item's bars)."""
    row = {}
    st = ch.get("stats")
    a, b = st if isinstance(st, list) and len(st) == 2 else (None, None)
    if isinstance(a, dict) and isinstance(b, dict):
        if all(isinstance(a.get(k), int) and isinstance(b.get(k), int) for k in HISTORY_STATS):
            row["stats"] = [[a[k] for k in HISTORY_STATS], [b[k] for k in HISTORY_STATS]]
            if ch.get("bal") in ("buff", "nerf", "shift"):
                row["bal"] = ch["bal"]
        else:
            moves = [[k, a[k], b[k]] for k in HISTORY_STATS if isinstance(a.get(k), int) and isinstance(b.get(k), int) and a[k] != b[k]]
            if moves:
                row["moves"] = moves
    if isinstance(ch.get("stars"), list) and len(ch["stars"]) == 2:
        row["stars"] = ch["stars"]
    if isinstance(ch.get("types"), dict):
        row["types"] = {"add": list(ch["types"].get("add") or []), "drop": list(ch["types"].get("drop") or [])}
    if isinstance(ch.get("name"), list) and len(ch["name"]) == 2:
        row["name"] = ch["name"]
    if ch.get("ability_change") in ("changed", "removed"):
        row["words"] = True
    if ch.get("ability_change") == "removed":
        row["gone"] = True                        # a blank ability box after a text (owner 11-17)
    return row


def history_fact(change):
    """A changelog fact (owner Q4: data, never its text) as a Recorded changes row's parts."""
    if change.get("ability") == "changed":
        return {"words": True}
    field = change.get("field")
    if field == "type" and isinstance(change.get("to"), str):
        return {"types": {"add": [], "drop": [change["to"]]} if change.get("op") in HISTORY_REMOVE else {"add": [change["to"]], "drop": []}}
    if field == "name" and isinstance(change.get("to"), str):
        return {"name": [change.get("from"), change["to"]]}
    if field in HISTORY_STATS + ("stars",):
        fact = {k: change[k] for k in ("from", "to", "by") if isinstance(change.get(k), int)}
        return {"fact": {"field": field, **fact}} if fact else {}
    return {}


def history_shown(change, parts):
    """Whether a version's change (parts: history_change's) records a changelog fact's change too."""
    if change.get("ability") == "changed":
        return bool(parts.get("words"))
    field = change.get("field")
    if field in HISTORY_STATS:
        i = HISTORY_STATS.index(field)
        return bool(parts.get("stats") and parts["stats"][0][i] != parts["stats"][1][i]) or any(m[0] == field for m in parts.get("moves") or ())
    if field == "type":
        return change.get("to") in ((parts.get("types") or {}).get("drop" if change.get("op") in HISTORY_REMOVE else "add") or ())
    return field in ("stars", "name") and field in parts


def history_stats(t, kind):
    """A timeline's part in the balance analytics (analytics.build early): points [{ts, line, stars, kind}] for each dated
    version (its sure stats and stars, else None; none for a Meme folder copy) and rows: each version's and changelog
    fact's change, "early" saying where it comes from, and its first recorded version's change from the last one before
    (git_first; approx: the card had versions before that one). A confirmed fact whose confirming version records the same change is that version's
    row (counted once)."""
    points, rows = [], []
    shown = {e.get("id"): history_change(e.get("changes") or {}) for e in t["entries"] if e["kind"] in HISTORY_ROWS}
    for e in t["entries"]:
        ts = history_ts(e)
        if ts is None:
            continue
        if e["kind"] == "text":
            if history_shown(e.get("change") or {}, shown.get(e.get("confirmed_by")) or {}):
                continue
            row = history_fact(e.get("change") or {})
        elif e["kind"] in HISTORY_ROWS:
            fields = {k: f.get("value") for k, f in (e.get("fields") or {}).items() if isinstance(f, dict) and f.get("confidence") == "sure"}
            st = fields.get("stats") if isinstance(fields.get("stats"), dict) else {}
            line = [st.get(k) for k in HISTORY_STATS]
            if not e.get("meme_copy"):                # a Meme folder copy: a row, never a point (owner 11-17)
                points.append({"ts": ts, "line": line if all(isinstance(x, int) for x in line) else None,
                               "stars": fields.get("stars") if isinstance(fields.get("stars"), int) else None, "kind": kind})
            row = history_change(e.get("changes") or {})
        else:
            continue
        if row:
            rows.append({"ts": ts, **row, "early": "first repo" if e.get("repo") == "first" else e["kind"]})
    first = t.get("git_first") or {}
    if isinstance(first.get("changes"), dict) and history_ts(first) is not None:
        row = history_change(first["changes"])
        if row:
            rows.append({"ts": history_ts(first), **row, "early": "git", **({"approx": True} if first.get("approx") else {})})
    return {"points": points, "rows": rows}


def history_cut(t, fs):
    """Leaves out a timeline's Discord and changelog entries at or after the card's first version here (fs, its
    first upload): what came before this repo comes before its first version. Returns how many."""
    keep = [e for e in t["entries"] if e["kind"] not in HISTORY_BEFORE or (history_ts(e) or 0) < fs]
    gone, t["entries"] = len(t["entries"]) - len(keep), keep
    return gone


def history_day(first):
    """A Morgue entry's first post as a Pacific day (its rows' dates are Pacific), else its stored day; None for
    "Before 2020" (history_morgue)."""
    try:
        when = datetime.fromisoformat(first["date"])
        if when.tzinfo:
            return when.astimezone(analytics.ZONE).date().isoformat()
    except (KeyError, TypeError, ValueError):
        pass
    return first.get("day") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(first.get("day"))) else None


def history_morgue(hist, slug, old_slugs=()):
    """The Morgue's entries from Discord (owner Q1, Q2: joke cards and cards played but lost before git): name and
    pictures only, never a live card (cards.json morgue). Each: lost (joke | played | idea), pic (its newest picture; lpic: its
    360 px list copy, the timeline's 'list' when it is that picture's, for the Morgue list's tiles), first
    (its Pacific day) and firstCh (also: [day, channel] of that picture's later posts, the owner's one picture; firstOld:
    first seen in the old repo; inGit: a file in the old or first repo), or a Created "Before 2020" from a physical card photo (owner Q6: M'uru) as a card's
    (createdFrom photo); their rows: {id: history_rows}. An entry named as a renamed card once was (old_slugs:
    its old page redirects to it) is "<slug>-morgue", as one named as a card of today is."""
    out, rows = [], {}
    for folder, t in hist["morgue"]:
        mine = history_rows(folder, t)
        pics = [r for r in mine if r.get("img")]
        if not pics:
            continue
        first = t.get("first") if isinstance(t.get("first"), dict) else {}
        base = slugify(str(t.get("card") or t["name"]))
        e = {"id": slug(f"{base}-morgue" if base in old_slugs else base), "name": t["name"], "key": t["name"], "type": "unknown",
             "psd": None, "png": None, "morgue": True, "lost": t.get("kind_of") if t.get("kind_of") in ("joke", "played", "idea") else "joke",
             "pic": pics[0]["img"], "tw": pics[0].get("w"), "th": pics[0].get("h"), "ive": len(mine)}
        if t.get("list") == pics[0]["img"].rsplit("/", 1)[1][:-len(".webp")] + HISTORY_LIST:
            e["lpic"] = f"history/{folder}/{t['list']}"   # else the tiles show the webp
        if history_day(first):
            e["first"] = history_day(first)
        elif first.get("day") == BEFORE_DAY and first.get("source") in HISTORY_FROM:     # no day: apply_created's form
            e.update(created=HISTORY_DAY, createdFrom=HISTORY_FROM[first["source"]], createdBefore=2020)
        if isinstance(first.get("channel"), str):
            e["firstCh"] = first["channel"]
            post = next((x for x in t["entries"] if x.get("date") == first.get("date") and isinstance(x.get("also"), list)), {})
            also = [[history_day(a), a.get("channel")] for a in post.get("also") or () if isinstance(a, dict) and history_day(a)]
            if also:
                e["also"] = also                           # the same picture posted again (owner 11-21): its days
        elif first.get("source") == "old repo" and e.get("first"):
            e["firstOld"] = True                       # first seen in the old repo, not on Discord
        if t.get("git_file") or e.get("firstOld"):
            e["inGit"] = True                          # a file in the old or first repo: lost before this repo
        if isinstance(t.get("live"), str):
            e["_live"] = t["live"]                     # an in-joke's live card (owner 11-17 ~23:50): live_links
        out.append(e)
        rows[e["id"]] = mine
    return out, rows


def live_links(morgue, by_key):
    """An in-joke Morgue entry's live card (its timeline's 'live', a name): live, that card's id, when it is one."""
    for e in morgue:
        name = e.pop("_live", None)
        if name and (card := by_key.get(card_key(name))):
            e["live"] = card["id"]


def history_mdw(hist, morgue, early, versions, commits, renamed, people):
    """The MDW Morgue cards' Discord pictures as Image versions (early), cut at their PNG's first record here (history_cut),
    after one row of this repo: their PNG's newest version, the current one Compare puts them beside (no Revert: the
    Morgue's cards can't be edited). Returns how many entries the cut left out."""
    tls = {e["id"]: tl for e in morgue if not e.get("lost") and e.get("png")
           for tl in [hist["mdw"].get(card_key(e["key"])) or hist["mdw"].get(card_key(e["name"]))] if tl}
    found = image_versions(sorted({e["png"] for e in morgue if e["id"] in tls}), commits, renamed)
    at, cut = {c[0]: i for i, c in enumerate(versions["commits"])}, 0
    for e in morgue:
        vs = found.get(e.get("png")) if e["id"] in tls else None
        if not vs:
            continue
        cut += history_cut(tls[e["id"]][1], min(ts for (_, ts, _, _), _ in vs))      # its first upload here
        rows = history_rows(*tls[e["id"]])
        if not rows:
            continue
        (sha, ts, author, subject), path = vs[0]
        if sha not in at:
            at[sha] = len(versions["commits"])
            versions["commits"].append([sha, ts, person(people, author), subject])
        versions["cards"][e["id"]] = [[at[sha]] + ([path] if path != e["png"] else [])]
        e["iv"] = 1
        early[e["id"]] = rows
        e["ive"] = len(rows)
        if sum(1 for r in rows if r.get("minor")):
            e["ivme"] = sum(1 for r in rows if r.get("minor"))
    return cut


def history_host(folder):
    """(base URL, files) of the card timelines' pictures: HISTORY_URL with the folder's files; for a history branch
    checkout (site.yml's: its JSON alone, no picture fetched) raw.githubusercontent.com pinned to its commit, as the
    plates' older copies are served, with the files its tree lists; (None, None) else: copied into dist/history."""
    if HISTORY_URL:
        return HISTORY_URL.rstrip("/") + "/", None
    if not os.path.exists(os.path.join(folder, ".git")):
        return None, None                         # no checkout of its own
    try:
        sha = subprocess.run(["git", "-C", folder, "rev-parse", "--verify", "-q", "HEAD^{commit}"], capture_output=True,
                             text=True, timeout=60, check=True).stdout.strip()
        files = subprocess.run(["git", "-C", folder, "ls-tree", "-r", "-z", "--name-only", sha], capture_output=True,
                               timeout=120, check=True).stdout.decode("utf-8", "replace").split("\0")
    except (OSError, subprocess.SubprocessError):
        return None, None
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        return None, None
    return f"https://raw.githubusercontent.com/{CARD_REPO}/{sha}/", set(filter(None, files))


def copy_history(hist, rows, morgue=()):
    """The rows' webps: each row's img a path under versions hb (history_host; the Morgue entries' pic and lpic that
    URL), else copied into dist/history/ (hardlinks); rows whose file is missing lose their img (a Morgue entry's pic and
    lpic too). Returns (how many, hb or None)."""
    base, files = history_host(hist["dir"])
    have = (lambda rel: rel in files) if files is not None else (lambda rel: os.path.isfile(os.path.join(hist["dir"], rel)))
    n = 0
    for row in rows:
        if not row.get("img"):
            continue
        rel = row["img"][len("history/"):]
        if not have(rel):
            row.pop("img")
            continue
        if base:
            row["img"] = quote(rel)
        else:
            dst = os.path.join(DIST, row["img"])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            link_or_copy(os.path.join(hist["dir"], rel), dst)
        n += 1
    for e, key in ((e, key) for e in morgue for key in ("pic", "lpic")):
        rel = e[key][len("history/"):] if str(e.get(key) or "").startswith("history/") else None
        if rel and (not have(rel) or "pic" not in e):  # no list copy without its picture
            e.pop(key)
        elif rel and base:
            e[key] = base + quote(rel)
        elif rel and key == "lpic":                # pic is a row's img, copied above
            os.makedirs(os.path.dirname(os.path.join(DIST, e[key])), exist_ok=True)
            link_or_copy(os.path.join(hist["dir"], rel), os.path.join(DIST, e[key]))
    return n, base


def retired_into(morgue, archived):
    """A Morgue card's kind, stars and author from the archive row whose PSD moved to it (archived_cards)."""
    rows = {r.get("moved_to"): r for r in archived if r.get("moved_to")}
    for e in morgue:
        r = rows.get(e["psd"]) or {}
        for k, field in (("type", "card_type"), ("stars", "stars"), ("author", "author"), ("retired", "at")):
            if r.get(field):
                e[k] = r[field]


# ---- thumbnails and icons ----------------------------------------------------------------------------
_card_raw = None


def card_raw():
    """The card repo's files at the build's commit in Actions (raw main is a CDN copy up to 5 minutes old); main elsewhere
    (a local commit may not be pushed)."""
    global _card_raw
    if _card_raw is None:          # set once final: image threads may race here
        base = RAW
        if os.environ.get("GITHUB_ACTIONS") == "true":
            try:
                sha = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
                if re.fullmatch(r"[0-9a-f]{40}", sha):
                    base = f"https://raw.githubusercontent.com/{CARD_REPO}/{sha}/"
            except (OSError, subprocess.CalledProcessError):
                pass
        _card_raw = base
    return _card_raw


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def image_bytes(path, sha=None):
    """The file from the checkout, else downloaded at the build's commit (then main) and checked against its blob sha,
    so a picture named by a blob is that blob's picture."""
    local = os.path.join(REPO, path)
    if os.path.isfile(local):
        with open(local, "rb") as fh:
            return fh.read()
    err = None
    for base in dict.fromkeys((card_raw(), RAW)):
        try:
            data = fetch(base + quote(path))
        except Exception as e:
            err = e
            continue
        if sha is None or blob_sha(data) == sha:
            return data
        err = ValueError(f"{base}{path} is not blob {sha[:12]}")
    raise err


def image_names(sha):
    return {w: f"{sha[:16]}-{w}-{tag}.avif" for w, tag in thumb_tags().items()}


def make_images(path, sha, known=None):
    """Cached AVIF images of a card PNG, named by blob hash and encode settings (thumb_tag). Returns (key, width, height,
    accent color), the size of the IMAGE_WIDTH one; known = the cached [width, height, color] of this blob, kept (missing
    files are made again)."""
    names = image_names(sha)
    cached = {w: os.path.join(CACHE, "img", n) for w, n in names.items()}

    def small():                               # SMALL_SIZES from a cached bigger one: no PNG download
        for w, (frm, quality) in SMALL_SIZES.items():
            if not os.path.exists(cached[w]) and os.path.exists(cached[frm]):
                with Image.open(cached[frm]) as im:
                    im = im.convert("RGBA")
                    im.thumbnail((w, w * 3), Image.LANCZOS)
                    im.save(cached[w] + ".tmp", "AVIF", quality=quality, icc_profile=None, **avif(w))
                os.replace(cached[w] + ".tmp", cached[w])
    small()
    if known and all(os.path.exists(f) for f in cached.values()):
        return (sha[:16], *known)
    src = Image.open(io.BytesIO(image_bytes(path, sha)))
    src = src.convert("RGBA" if src.mode in ("RGBA", "LA", "P") else "RGB")
    sized = {}
    for w, quality in IMAGE_SIZES.items():
        if os.path.exists(cached[w]) and (known or w not in (240, IMAGE_WIDTH)):
            continue
        sized[w] = im = src.copy()
        im.thumbnail((w, w * 3), Image.LANCZOS)
        if not os.path.exists(cached[w]):
            im.save(cached[w] + ".tmp", "AVIF", quality=quality, icc_profile=None, **avif(w))   # no profile: WebP never had one
            os.replace(cached[w] + ".tmp", cached[w])
    small()
    if known:
        return (sha[:16], *known)
    return sha[:16], *sized[IMAGE_WIDTH].size, accent_color(sized[240])   # the colour from the PNG: no codec noise


def card_body(file):
    """The card's own box in a card picture with see-through edges, as [left, top, right, bottom] in fractions of its
    size: the columns solid in 90% of the rows, then the rows solid in 90% of those columns. None when that is the
    whole picture."""
    with Image.open(file) as im:
        if "A" not in im.getbands():
            return None
        solid = im.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
    w, h = solid.size
    xs = [x for x, v in enumerate(solid.resize((w, 1), Image.BOX).tobytes()) if v >= 230]      # a column's mean
    if not xs:
        return None
    left, right = xs[0], xs[-1] + 1
    ys = [y for y, v in enumerate(solid.crop((left, 0, right, h)).resize((1, h), Image.BOX).tobytes()) if v >= 230]
    if not ys or (left, ys[0], right, ys[-1] + 1) == (0, 0, w, h):
        return None
    return [round(left / w, 4), round(ys[0] / h, 4), round(right / w, 4), round((ys[-1] + 1) / h, 4)]


def load_image_meta():
    """{blob sha: [width, height, color]} from the last build; {} when missing or made by other image settings."""
    try:
        with open(os.path.join(CACHE, IMAGE_META), encoding="utf-8") as fh:
            meta = json.load(fh)
        ok = meta.get("version") == IMAGE_META_VERSION and isinstance(meta.get("images"), dict)
        images = meta["images"] if ok else {}
        return {sha: row for sha, row in images.items() if valid_meta(row)}
    except (OSError, ValueError, AttributeError, KeyError):
        return {}


def valid_meta(row):
    """[int width, int height, "#rrggbb" or None]"""
    return (isinstance(row, list) and len(row) == 3 and all(type(n) is int and n > 0 for n in row[:2])
            and (row[2] is None or isinstance(row[2], str) and re.fullmatch(r"#[0-9a-f]{6}", row[2]) is not None))


def save_image_meta(images):
    path = os.path.join(CACHE, IMAGE_META)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"version": IMAGE_META_VERSION, "images": images}, separators=(",", ":")))
    os.replace(path + ".tmp", path)


def early_images(rev, stop):
    """An early build's images, made during its Data wait (site.yml Images start): the card PNGs at rev whose images
    aren't cached, with their meta. None started once the file stop exists; the build makes the rest."""
    global _card_raw
    started = time.time()
    _card_raw = f"https://raw.githubusercontent.com/{CARD_REPO}/{rev}/"     # Data wait may move HEAD
    os.makedirs(os.path.join(CACHE, "img"), exist_ok=True)
    meta, made, failed = load_image_meta(), {}, []
    todo = {sha: path for path, sha in repo_tree(rev).items() if card_png(path)
            and not all(os.path.exists(os.path.join(CACHE, "img", n)) for n in image_names(sha).values())}

    def one(sha):
        if os.path.exists(stop):
            return
        try:
            made[sha] = list(make_images(todo[sha], sha, meta.get(sha))[1:])
        except Exception as err:
            failed.append(todo[sha])
            log("image failed:", todo[sha], err)
    with ThreadPoolExecutor(min(16, (os.cpu_count() or 4) * 2)) as pool:
        list(pool.map(one, todo))
    if made:
        save_image_meta({**meta, **made})
    log(f"early images: {len(made)} of {len(todo)} card PNGs at {rev[:8]}, {len(failed)} failed ({time.time() - started:.1f}s)")


def link_or_copy(src, dst, replace=False):
    """Hardlink (cache files are replaced, never rewritten in place), else copy. An existing dst is kept unless replace."""
    if os.path.lexists(dst):
        if not replace:
            return
        os.remove(dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def accent_color(im):
    """The card's most common vivid color, for embed bars (im: its 240 px picture before encoding)."""
    small = im.convert("RGB").resize((40, 80))
    px = list(small.get_flattened_data())
    buckets = {}
    for r, g, b in px:
        if max(r, g, b) >= 70 and max(r, g, b) - min(r, g, b) >= 60:
            buckets.setdefault((r // 40, g // 40, b // 40), []).append((r, g, b))
    if not buckets:
        return None
    top = max(buckets.values(), key=len)
    return "#%02x%02x%02x" % tuple(sum(c[i] for c in top) // len(top) for i in range(3))


def clip(text, limit=300):
    """A link-preview description: Discord shows about this much."""
    return text if len(text) <= limit else text[:limit - 3].rsplit(" ", 1)[0] + "…"


def share_text(c):
    """Kind line, stats line, ability: the card's link-preview description."""
    kind = "" if c.get("morgue") and c["type"] == "unknown" else KIND_LABEL.get(c["type"], c["type"].title())
    head = " · ".join(filter(None, [("The Morgue, from Discord" if c.get("lost") else "Retired (The Morgue)") if c.get("morgue") else None,
                                    f"{c['stars']}★ {kind}" if c.get("stars") else kind, c.get("series"), c.get("subseries"),
                                    f"by {c['author']}" if c.get("author") else None]))
    stats = " · ".join(f"{label} {c[k]}" for k, label in (("hp", "HP"), ("def", "DEF"), ("atk", "ATK"), ("spd", "SPD")) if c.get(k) is not None)
    text = re.sub(r"\[([^\[\]:]+)(?::\s*(?ai:(no|tint|sticker|glow|darkglow)))?\]",   # variants in any ASCII case, as the font
                  lambda m: ("non-" if (m.group(2) or "").lower() == "no" else "") + m.group(1).replace("_", " ").title(),
                  c.get("ability", "") or "")
    text = "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())
    return clip("\n".join(filter(None, [head, stats, text])))


GRID_PRELOADS = 4                            # the cards grid's first pictures that index.html preloads
PEOPLE = (("users.json", "contributions.json", "decks.json"), ("profile.js", "decks.js"))   # app.js usersReady: files, chunks
# a link to a page that loads data: its hash (a JS regex), its files (getJson), its chunks (early()) and its first screen's
# file (renderChanges HEADS: then instead of the whole, which held cards.json back). Not Recently updated (cards.json),
# Parser notes, Decks or the profile editor
EARLY_ROUTES = ((r"/^#\/?changes\/+changelog\/*(\?|$)/", ("changelog.json",), ("changelog.js",), "changelog-head.json"),
                (r"/^#\/?changes\/+edits\/*(\?|$)/", ("edits.json",), ("changelog.js",), "edits-head.json"),
                (r"/^#\/?changes\/+archive\/*(\?|$)/", ("archive.json",), ("changelog.js",), None),
                (r"/^#\/?stats(\/|\?|$)/", ("analytics.json",), ("charts.js", "balance.js"), None),     # loadAnalytics, loadCharts
                (r"/^#\/?(?!u\/+[^/?]+\/+edit\/*(\?|$))(users|u)(\/|\?|$)/", *PEOPLE, None))


def data_url(name, version="", own=None):
    """app.js dataUrl(name): data/<name> at its own stamp (own: data_stamps'), else at the build's (version)."""
    v = next((s for s in ((own or {}).get(name), version) if re.fullmatch(r"[0-9a-f]+", s or "")), "")
    return f"data/{name}" + (f"?v={v}" if v else "")


def early_hints(files, chunks, version="", own=None, lazy=None):
    """[rel, href, as] of a page's files (data_url) and its chunks' files (lazy: bundle()'s; no ?v=), each once."""
    names = dict.fromkeys(n for m in chunks for n in (lazy or {}).get(m, []))
    return [["preload", data_url(f, version, own), "fetch"] for f in files] + [["modulepreload", f"assets/{n}"] for n in names]


def grid_preload(cards, ids=None, version="", lazy=None, sheets=None, own=None):
    """index.html's preload hints for the grid's first pictures (grid.js tileHtml: srcset 192w/240w/360w, sizes = the tile size),
    added by a script only when the page opens on the plain grid (no filters, sort or table view) at the saved tile size.
    ids: the grid's first cards in order (first_screen), else Name order. A link to the Rulebook starts app.js loadBook's
    files instead: rules.json at getJson's URL (version: the build's stamp, own: the files') and the rulebook's chunks
    (lazy: bundle()'s); one to a Changes tab, Stats or People its files and chunks (EARLY_ROUTES), a tab's first screen's
    file instead of its whole one when renderChanges draws from it (no ?query, not a reload: S.placing)."""
    by_id = {c["id"]: c for c in cards}
    order = [by_id[i] for i in ids] if ids else sorted((c for c in cards if not c.get("hidden")), key=lambda c: re.sub(r"^[\W_]+", "", c["name"].lower()))   # grid.js nameKey
    first = [c["img"] for c in order if c.get("img")][:GRID_PRELOADS]
    book = [["preload", data_url("rules.json", version, own), "fetch"]]   # app.js dataUrl
    book += [["preload", sheets["rulebook"], "style"]] if (sheets or {}).get("rulebook") else []   # its sheet (sheet_tags')
    book += [["modulepreload", f"assets/{n}"] for n in (lazy or {}).get("rulebook.js", [])]    # the meta chunks' names, no ?v=
    entry = lambda p, hints, head=None: f"[{p}, {json.dumps(hints)}" + (f", {json.dumps(head)}]" if head else "]")
    routes = [entry(r"/^#\/?rules(\/|\?|$)/", book)] + [entry(p, early_hints(f, m, version, own, lazy), h and ["preload", data_url(h, version, own), "fetch"])
                                                        for p, f, m, h in EARLY_ROUTES]
    return (f"<script>(() => {{ try {{ for (const [p, hints, head] of [{', '.join(routes)}]) if (p.test(location.hash)) {{\n"
            "    const whole = /\\?./.test(location.hash) || performance.getEntriesByType(\"navigation\")[0]?.type === \"reload\";\n"   # a filter or a reload's place: no head
            "    for (const [r, h, as] of head && !whole ? [head, ...hints.slice(1)] : hints) { const l = document.createElement(\"link\"); l.rel = r; l.href = h;\n"
            "      if (as) { l.as = as; if (as === \"fetch\") l.crossOrigin = \"\"; } document.head.append(l); }\n"
            "    return; }\n"
            + ("  if (!/^(#\\/?(cards)?)?$/.test(location.hash) || localStorage.getItem(\"view\") === \"table\") return;\n"
               "  const w = { s: 160, l: 270 }[localStorage.getItem(\"size\")] || 200;\n"
               f"  for (const id of {json.dumps(first)}) {{ const l = document.createElement(\"link\"); l.rel = \"preload\"; l.as = \"image\"; l.href = `thumbs/${{id}}-360-{thumb_tag(360)}.avif`;\n"
               f"    l.imageSrcset = `thumbs/${{id}}-192-{thumb_tag(192)}.avif 192w, thumbs/${{id}}-240-{thumb_tag(240)}.avif 240w, thumbs/${{id}}-360-{thumb_tag(360)}.avif 360w`; l.imageSizes = `${{w}}px`; l.fetchPriority = \"high\"; document.head.append(l); }}\n"
               if first else "")
            + "} catch { /* storage blocked: no hints */ } })();</script>")


def fan(cards, path):
    """1200×630 JPEG of the cards' 720 px thumbs in a row: centred when they fit, else overlapping edge to edge."""
    canvas = Image.new("RGB", (1200, 630), (13, 13, 13))
    ims = []
    for c in cards:
        with Image.open(os.path.join(DIST, "thumbs", f"{c['img']}-720-{thumb_tag(720)}.avif")) as im:
            im = im.convert("RGBA")
            im.thumbnail((300, 570), Image.LANCZOS)
            ims.append(im)
    if ims:
        width = sum(im.width for im in ims) + 20 * (len(ims) - 1)
        if width <= 1160:                      # side by side
            x = (1200 - width) // 2
            for im in ims:
                canvas.paste(im, (x, (630 - im.height) // 2), im)
                x += im.width + 20
        else:
            step = (1200 - 40 - ims[-1].width) / max(1, len(ims) - 1)
            for i, im in enumerate(ims):
                canvas.paste(im, (20 + round(i * step), (630 - im.height) // 2), im)
    canvas.save(path, "JPEG", quality=85, optimize=True, progressive=True)


def site_banner(cards, path):
    """1200×630 link-preview image: a fan of the creators' cards (CREATOR_CARDS, in order; else 5★ creatures, a stable
    pick), cached in OG_CACHE by their images; the cached file's name."""
    by_key = {c.get("key"): c for c in cards if c.get("img") and not c.get("dup")}
    picks = [by_key[k] for k in CREATOR_CARDS if k in by_key]
    if not picks:
        pool = [c for c in cards if c.get("img") and c["type"] == "creature" and c.get("stars") == 5 and not c.get("dup")]
        picks = sorted(pool, key=lambda c: hashlib.md5(c["id"].encode()).hexdigest())[:6]
    key = hashlib.sha256(f"{OG_DECK_VERSION}:{'|'.join(c['img'] for c in picks)}".encode()).hexdigest()[:16]
    name = f"banner-{key}.jpg"
    cached = os.path.join(OG_CACHE, name)
    if not os.path.exists(cached):
        os.makedirs(OG_CACHE, exist_ok=True)
        fan(picks, cached + ".tmp")
        os.replace(cached + ".tmp", cached)
    link_or_copy(cached, path, replace=True)
    return name


def deck_cards(d, by_id):
    """The hand in page order (decks.js handCards): the field card, creatures, items, the rest, each by stars."""
    cards = [by_id[i] for i in d["cards"] if i != d.get("field")]
    rank = {"creature": 0, "item": 1}
    order = sorted(cards, key=lambda c: (rank.get(c["type"], 2), -(c.get("stars") or 0), c["name"].lower()))
    return ([by_id[d["field"]]] if d.get("field") in by_id else []) + order


def deck_montage(picks):
    """A deck page's link-preview image of its first cards, cached in OG_CACHE by their image hashes; (key, cached file)."""
    key = hashlib.sha256(f"{OG_DECK_VERSION}:{'|'.join(c['img'] for c in picks)}".encode()).hexdigest()[:16]
    cached = os.path.join(OG_CACHE, f"{key}.jpg")
    if not os.path.exists(cached):
        fan(picks, cached + ".tmp")
        os.replace(cached + ".tmp", cached)
    return key, cached


def font_builder():
    """FONT_BUILD as a module (variant_art draws with its icon_art), or None, with a warning, without the file or its
    packages (MDW/Fonts/stoogedings-src/requirements.txt): then token variants show as the plain icon."""
    path = os.path.join(REPO, FONT_BUILD)
    if not os.path.exists(path):
        warn(f"no {FONT_BUILD}: token variants show as the plain icon")
        return None
    try:
        spec = importlib.util.spec_from_file_location("build_stoogedings", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except ImportError as e:
        warn(f"no variant icons: {e.name or e} missing (pip install -r MDW/Fonts/stoogedings-src/requirements.txt); "
             "token variants show as the plain icon")
        return None
    if not hasattr(module, "icon_art"):
        warn(f"{FONT_BUILD} has no icon_art: token variants show as the plain icon")
        return None
    return module


def variant_reach(fb):
    """{variant: how far its image reaches past the icon's square box on each side, in box widths}: the font's
    :sticker OUTLINE and :glow GLOW_SIZE against its icon HEIGHT, in whole pixels at ICON_SIZE (text.js sizes them)."""
    px = lambda units: round(round(ICON_SIZE * units / fb.HEIGHT) / ICON_SIZE, 4)
    return {"tint": 0, "sticker": px(fb.OUTLINE), "glow": px(fb.GLOW_SIZE), "darkglow": px(fb.GLOW_SIZE)}


def variant_art(fb, png, tint, reach):
    """One icon's variant images, from the font build's own icon_art (fb: FONT_BUILD), the icon as big as the plain
    one (long side ICON_SIZE px): {variant: RGBA image}. tint and sticker take the text colour, so they are white
    masks that style.css paints: tint the shape in the plain icon's box, sticker the outline in a square under the plain
    icon. glow and darkglow are the halo with the icon on it. The squares are the icon's square box (where object-fit:
    contain puts it) plus reach[v] of it on each side; layers sit where the font's glyphs put them."""
    art = fb.icon_art(png.convert("RGBA"), tint)
    arr = art.arr
    h, w = arr.shape[:2]
    side = max(w, h)
    white = lambda alpha: Image.merge("RGBA", [Image.new("L", alpha.size, 255)] * 3 + [alpha])
    out = {}
    probe = Image.new("L", art.im.size)
    probe.thumbnail((ICON_SIZE, ICON_SIZE))                  # the plain icon's size (build_icons)
    out["tint"] = white(Image.fromarray(art.tint.astype("uint8") * 255)).resize(probe.size, Image.LANCZOS)

    def square(v):
        """(empty canvas, where the icon's top-left goes) for variant v, at arr's scale"""
        m = round(reach[v] * side)
        return Image.new("RGBA", (side + 2 * m,) * 2), (m + (side - w) // 2, m + (side - h) // 2)

    def done(v, im):
        n = ICON_SIZE + 2 * round(reach[v] * ICON_SIZE)
        return im.resize((n, n), Image.LANCZOS)

    canvas, (x, y) = square("sticker")                       # the outline glyph: pad px past the icon
    canvas.paste(white(Image.fromarray(art.sticker.astype("uint8") * 255)), (x - art.pad, y - art.pad))
    out["sticker"] = done("sticker", canvas)
    icon = Image.fromarray(arr)
    halo = Image.fromarray(art.glow_png)                     # the halo PNG: GLOW_SIZE units left of and above the icon
    halo = halo.resize((round(art.glow_w / art.upp), round(art.glow_h / art.upp)), Image.BICUBIC)
    for v, rgb in fb.GLOWS.items():
        canvas, (x, y) = square(v)
        canvas.paste(Image.merge("RGBA", [Image.new("L", halo.size, c) for c in rgb] + [halo]),
                     (x - round(fb.GLOW_SIZE / art.upp), y - round(fb.GLOW_SIZE / art.upp)))
        canvas.alpha_composite(icon, (x, y))
        out[v] = done(v, canvas)
    return {v: out[v] for v in VARIANT_IMAGES}


ICON_BOXES = {"d": "#232321", "l": "#f0efec"}  # style.css --surface-2 (the ability box), dark and light
ICON_SEEN = 0.25                              # an icon with fewer of its pixels at 3:1 against a box gets an outline there


def _rel_lum(r, g, b):
    lin = [x / 255 / 12.92 if x <= 10 else ((x / 255 + 0.055) / 1.055) ** 2.4 for x in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def icon_low(path):
    """"d", "l", "dl" or "": the themes whose ability box an icon (a cached WebP) nearly vanishes on (text.js icon: lo-d,
    lo-l)."""
    im = Image.open(path).convert("RGBA")
    im.thumbnail((32, 32))
    seen = [_rel_lum(*p[:3]) for p in im.get_flattened_data() if p[3] > 128]
    out = ""
    for k, box in ICON_BOXES.items():
        b = _rel_lum(*(int(box[i:i + 2], 16) for i in (1, 3, 5)))
        if seen and sum((max(v, b) + 0.05) / (min(v, b) + 0.05) >= 3 for v in seen) < ICON_SEEN * len(seen):
            out += k
    return out


INK_GREY = 0.05                               # an icon's mean chroma under this: no hue of its own (black, grey, white)
TYPE_INK = {"light": "#ffe680"}               # by hand over the icon's (owner 11-11: light's icon is white): pale gold


def icon_ink(path):
    """An icon's own colour (a cached WebP; owner 11-11: TTS's type words): of its opaque pixels (alpha >= 128), the
    dominant hue's chroma-weighted mean colour (chroma: max - min channel, summed in 30° hue bins centred on red; the
    heaviest bin with its two neighbours); an icon of mean chroma under INK_GREY its mean colour; None when empty."""
    with Image.open(path) as im:
        im = im.convert("RGBA")
        px = [p[:3] for p in im.get_flattened_data() if p[3] >= 128]
    if not px:
        return None
    weights, sums = [0.0] * 12, [[0.0] * 3 for _ in range(12)]
    chroma = [(max(p) - min(p)) / 255 for p in px]
    if sum(chroma) < INK_GREY * len(px):
        return "#%02x%02x%02x" % tuple(round(sum(p[i] for p in px) / len(px)) for i in range(3))
    for p, c in zip(px, chroma):
        if c:
            k = round(colorsys.rgb_to_hsv(*(x / 255 for x in p))[0] * 12) % 12
            weights[k] += c
            sums[k] = [s + x * c for s, x in zip(sums[k], p)]
    top = max(range(12), key=lambda k: weights[k - 1] + weights[k] + weights[(k + 1) % 12])
    near = [(top + d) % 12 for d in (-1, 0, 1)]
    total = sum(weights[k] for k in near)
    return "#%02x%02x%02x" % tuple(round(sum(sums[k][i] for k in near) / total) for i in range(3))


def build_icons(tree):
    """Types/ icons into dist/icons as 96 px WebP (<name>.<stamp>.webp), 68 and 34 px (.68.webp, .34.webp), and the
    variant images (<name>.<stamp>.<variant>.webp) of those in the font. Returns ({normalized spelling: {file, name, kind, a: width over
    height, v: [variants with an image]}}, {variant: reach}); no
    variant images without FONT_BUILD's packages."""
    manifest_path = os.path.join(REPO, "MDW/Fonts/stoogedings-src/stoogedings.json")
    if os.path.exists(manifest_path):
        manifest = json.load(open(manifest_path))
    else:
        log("warning: no stoogedings manifest; icons get no aliases")
        manifest = {"icons": {}}
    os.makedirs(os.path.join(DIST, "icons"), exist_ok=True)
    cache_dir = os.path.join(CACHE, "icons")
    os.makedirs(cache_dir, exist_ok=True)
    script = None                                             # a changed build script or tint mode draws them again
    if manifest["icons"] and os.path.exists(os.path.join(REPO, FONT_BUILD)):
        with open(os.path.join(REPO, FONT_BUILD), "rb") as fh:
            script = hashlib.sha256(fh.read()).hexdigest()
    fb = font_builder() if manifest["icons"] and not script else None   # its warning
    icons, used, todo = {}, set(), []
    for path in sorted(tree):
        folder, _, file = path.rpartition("/")
        if folder not in ("Types", "Types/Stars") or not file.lower().endswith(".png"):
            continue
        stem = os.path.splitext(file)[0]
        name = stem.lower() if folder == "Types" else stem.lower().replace(" ", "_")
        kind = "type" if folder == "Types" else "star"
        cached = os.path.join(cache_dir, f"{tree[path][:16]}-{ICON_VERSION}.webp")   # by blob, like the card images
        made = {ICON_SIZE: cached, **{px: cached[:-len(".webp")] + f".{px}.webp" for px in ICON_SMALL}}
        used.update(os.path.basename(f) for f in made.values())
        missing = {px: f for px, f in made.items() if not os.path.exists(f)}
        if missing:
            src = Image.open(io.BytesIO(image_bytes(path, tree[path]))).convert("RGBA")
            box = src.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
            if box:
                src = src.crop(box)
            for px, f in missing.items():            # each from the PNG: sharper and smaller than from the 96 px one
                im = src.copy()
                im.thumbnail((px, px), Image.LANCZOS)
                im.save(f + ".tmp", "WEBP", quality=90, alpha_quality=100, method=4)   # shown at ≤34 px
                os.replace(f + ".tmp", f)
        info = manifest["icons"].get(name)
        key = ""
        if script and info:                                   # the font draws every variant of every manifest icon
            tint = info.get("tint", "auto")
            key = hashlib.sha256(f"{script}:{json.dumps(tint, sort_keys=True)}:{ICON_SIZE}".encode()).hexdigest()[:8]
        # the stamp in the file names (icon and variants): an old page's URL gets its own picture or a 404, never another
        # deploy's
        stamp = hashlib.sha256(f"{tree[path]}:{ICON_VERSION}:{VARIANT_VERSION}:{key}".encode()).hexdigest()[:10]
        out_name = f"{slugify(name)}.{stamp}.webp"
        link_or_copy(cached, os.path.join(DIST, "icons", out_name), replace=True)
        for px in ICON_SMALL:
            link_or_copy(made[px], os.path.join(DIST, "icons", out_name.replace(".webp", f".{px}.webp")), replace=True)
        with Image.open(cached) as im:                        # cropped to its ink: the font's glyph shape (mockup.js iconEm)
            entry = {"file": f"icons/{out_name}", "name": name, "kind": kind, "a": round(im.width / im.height, 3)}
        low = icon_low(cached)
        if low:
            entry["lo"] = low
        if key:
            files = {v: os.path.join(cache_dir, f"{tree[path][:16]}-{v}-{VARIANT_VERSION}-{key}.webp") for v in VARIANT_IMAGES}
            todo.append((path, tint, files, out_name, entry))
        aliases = (info or {}).get("aliases", [])
        for spelling in [name] + list(aliases):
            icons.setdefault(norm(spelling), entry)

    # the font build (cv2, fontTools: about 0.2-0.7 s to import) only when a variant image or the reach isn't cached
    reach_file, reach = f"reach-{script[:16]}-{ICON_SIZE}.json" if script else "", None
    if todo:
        try:
            with open(os.path.join(cache_dir, reach_file), encoding="utf-8") as fh:
                reach = json.load(fh)
        except (OSError, ValueError):
            reach = None
    if todo and (reach is None or not all(os.path.exists(f) for job in todo for f in job[2].values())):
        fb = font_builder()
        if fb is None:
            todo = []
        else:
            reach = variant_reach(fb)
            with open(os.path.join(cache_dir, reach_file + ".tmp"), "w", encoding="utf-8") as fh:
                json.dump(reach, fh)
            os.replace(os.path.join(cache_dir, reach_file + ".tmp"), os.path.join(cache_dir, reach_file))
    if todo:
        used.add(reach_file)
        used.update(os.path.basename(f) for job in todo for f in job[2].values())
    reach = reach if todo else {}

    def draw(job):
        path, tint, files, out_name, entry = job
        if not all(os.path.exists(f) for f in files.values()):
            try:
                art = variant_art(fb, Image.open(io.BytesIO(image_bytes(path, tree[path]))), tint, reach)
            except Exception as e:                            # never a failed build: this icon's variants show plain
                warn(f"no variant images for {path}: {type(e).__name__}: {e}")
                return
            for v, im in art.items():
                mask = v in ("tint", "sticker")               # white + alpha: lossless is smaller and exact
                im.save(files[v] + ".tmp", "WEBP", **({"lossless": True} if mask else {"quality": 90, "alpha_quality": 100}), method=4)
                os.replace(files[v] + ".tmp", files[v])
        for v, f in files.items():
            link_or_copy(f, os.path.join(DIST, "icons", out_name.replace(".webp", f".{v}.webp")), replace=True)
        entry["v"] = list(VARIANT_IMAGES)
    with ThreadPoolExecutor(max_workers=min(8, os.cpu_count() or 1)) as pool:   # cv2 and Pillow work outside the GIL
        list(pool.map(draw, todo))
    for name in os.listdir(cache_dir):
        if name not in used:
            os.remove(os.path.join(cache_dir, name))
    return icons, (reach if any("v" in e for e in icons.values()) else {})


# ---- authors ---------------------------------------------------------------------------------------
def card_key(name):
    """Card names match case-insensitively, with _ and spaces alike and whitespace collapsed."""
    return " ".join((name or "").replace("_", " ").lower().split())


def printed(text):
    """psd_parser.title_text"""
    return re.sub(r"[\s\x00-\x1f]+", " ", (text or "").replace("\ufeff", "")).strip()


def ability_text(text):
    """psd_edit.normalize_ability"""
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ").replace("\x03", "\n")
    text = text.replace("\ufeff", "").rstrip()
    text = text.strip("'\"\n").rstrip(" '\"")
    if text:
        text = re.sub(r"\s+([:;,\.\?!])", r"\1", text)
    return text.strip(" '\"\n")


def type_keys(types):
    """A types list as psd_edit.same_types compares it: any order, any case, words joined by space, _, - or nothing alike
    (psd_parser.IconVocabulary.spellings)."""
    return sorted(re.sub(r"[ _\-]+", "", str(t).lower()) for t in types or [])


PEOPLE_AS_WRITTEN = {}                        # [people] with the git names' own case, for the editor


def parse_authors():
    """site/Card Authors.txt -> (people {lowercase git name: shown name}, cards {card_key: person}). Warns, never fails."""
    path = os.path.join(REPO, AUTHORS_PATH)
    if not os.path.exists(path):
        log(f"warning: no {AUTHORS_PATH}; authors come from the bot's data only")
        return {}, {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        return authors_of(fh.read(), note=log, written=PEOPLE_AS_WRITTEN)


def authors_of(text, note=None, written=None, names=None):
    """Card Authors.txt text -> (people, cards) as parse_authors; note(message) gets each skipped line, written the [people]
    lines with the git names' own case, names {card_key: the card name as written}."""
    people, cards = {}, {}
    section = None
    for n, raw in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):     # as open() reads lines
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            if section not in ("people", "cards") and note:
                note(f"warning: Card Authors.txt line {n}: unknown section [{section}], its lines are ignored")
            continue
        left, eq, right = line.partition("=")
        left, right = left.strip(), right.strip()
        if not eq or not left or not right or section not in ("people", "cards"):
            if note:
                note(f"warning: Card Authors.txt line {n} ignored (expected 'left = right' inside [people] or [cards]): {line[:60]}")
            continue
        if section == "people":
            people[left.lower()] = right
            if written is not None:
                written[left] = right
        else:
            cards[card_key(left)] = right
            if names is not None:
                names[card_key(left)] = left
    return people, cards


def person(people, name):
    return people.get(name.lower(), name) if name else name


# ---- corrections (site/Card Edits.json) ----------------------------------------------------------------
def valid_edit(field, value):
    kind = EDIT_FIELDS.get(field)
    if kind is None:
        return False
    if value is None:
        return field in EDIT_NULLABLE
    if kind is int:
        return isinstance(value, int) and not isinstance(value, bool) and value >= 0
    if field == "creatures":                     # [{"hp": 7, "def": 4, "atk": 5, "spd": 6}, ...]
        return isinstance(value, list) and all(isinstance(c, dict) and all(k in STAT_KEYS and (v is None or valid_edit("hp", v))
                                                                           for k, v in c.items()) for c in value)
    if field == "art":                           # a list of sources
        return isinstance(value, list) and all(isinstance(x, str) and len(x) <= ART_MAX for x in value)
    if field == "colors":
        return valid_colors(value)
    if field == "flags":
        return isinstance(value, dict) and any(k in FLAGS for k in value) and all(
            bool(HEX8.match(v)) if k == "psd" and isinstance(v, str) else k in FLAGS and isinstance(v, str) and len(v) <= FLAG_MAX for k, v in value.items())
    if field == NAMES_OK:
        return isinstance(value, list) and len(value) == 3 and all(isinstance(x, str) and 0 < len(x) <= FLAG_MAX for x in value)
    if kind is list:
        return isinstance(value, list) and all(isinstance(x, str) for x in value)
    return isinstance(value, kind)


def valid_colors(value):
    """A `colors` edit: [{field, color, phrase?}], one per field and phrase (the bot's card_edits.valid_colors)."""
    if not isinstance(value, list) or not value or len(value) > COLORS_MAX:
        return False
    seen = set()
    for one in value:
        if not isinstance(one, dict) or set(one) - {"field", "phrase", "color"} or one.get("field") not in COLOR_FIELDS \
                or not isinstance(one.get("color"), str) or not COLOR_RE.match(one["color"]):
            return False
        phrase = one.get("phrase")
        if "phrase" in one and not (isinstance(phrase, str) and phrase.strip() == phrase and 0 < len(phrase) <= PHRASE_MAX):
            return False
        if (one["field"], phrase) in seen:
            return False
        seen.add((one["field"], phrase))
    return True


def parse_aco(data):
    """[(name, "#rrggbb")] of a Photoshop swatch file's RGB colours: its version 2 section (named), else version 1."""
    import struct
    out, at = [], 0
    for _ in range(2):
        if at + 4 > len(data):
            break
        version, count = struct.unpack_from(">HH", data, at)
        at += 4
        found = []
        for _ in range(count):
            space, r, g, b, _z = struct.unpack_from(">5H", data, at)
            at += 10
            name = ""
            if version == 2:
                n = struct.unpack_from(">I", data, at)[0]
                name = data[at + 4:at + 4 + 2 * n].decode("utf-16-be", "replace").rstrip("\x00")
                at += 4 + 2 * n
            if space == 0:
                found.append((name, "#%02x%02x%02x" % (r >> 8, g >> 8, b >> 8)))
        out = found if version == 2 or not out else out
        if version == 2:
            break
    return out


def swatches():
    """The status and attribute colours for the editor's colour palette (textcolor.js): [{"name", "color"}]; warns, never fails."""
    out, seen = [], set()
    for path in SWATCHES:
        try:
            found = parse_aco(font_bytes(path))
        except Exception as e:                    # an unreadable file leaves the palette its other colours
            log(f"warning: {path}: {e}")
            continue
        for name, color in found:
            if (name, color) not in seen:
                seen.add((name, color))
                out.append({"name": name, "color": color})
    return out


STATUS_COLORS_JSON = "status_colors.json"     # each chart status's printed colour (AutoCroissant card_data.STATUS_COLORS)


def status_colors(folder):
    """The data branch's db/status_colors.json colours: {status name: "#rrggbb"} (text_palette's statuses, before the
    swatches); {} without one. Warns, never fails."""
    path = os.path.join(folder, STATUS_COLORS_JSON)
    if not os.path.exists(path):
        return {}
    try:
        colors = json.load(open(path, encoding="utf-8")).get("colors") or {}
    except (ValueError, AttributeError) as e:
        warn(f"{STATUS_COLORS_JSON} isn't valid JSON, no status colours read: {e}")
        return {}
    return {name: color for name, color in colors.items() if isinstance(color, str) and re.fullmatch(r"#[0-9a-f]{6}", color)}


def valid_verdict(value):
    """A pipeline `_psd` entry: {"state": "baked" | "refused", "for": {field: value}, "psd": "<blob8>", "reason": str, ...}."""
    return (isinstance(value, dict) and value.get("state") in ("baked", "refused") and isinstance(value.get("for", {}), dict)
            and isinstance(value.get("psd", ""), str) and isinstance(value.get("reason", ""), str))


PART_KEY = re.compile(r"^(\d+|\+ability)\Z")       # a part edit's key: the layer's id, or +ability (AutoCroissant CardEdits.TYPES)
HEX8 = re.compile(r"^[0-9a-f]{8}\Z")
PARTS_MAX, PART_TEXT_MAX = 64, 4096


def valid_parts(value):
    """A Card Edits.json `parts` (PARTS_EDITOR.md §3): {lyid | "+ability": {field, text | delete, was, sha, psd, layer}}."""
    if not isinstance(value, dict) or not value or len(value) > PARTS_MAX:
        return False
    for key, p in value.items():
        if not (isinstance(key, str) and PART_KEY.match(key) and isinstance(p, dict) and p.get("field") in ("name", "ability")):
            return False
        if ("text" in p) == bool(p.get("delete")) or ("text" in p and not (isinstance(p["text"], str) and len(p["text"].encode("utf-8")) <= PART_TEXT_MAX)):
            return False
        if not (isinstance(p.get("psd"), str) and HEX8.match(p["psd"]) or key == "+ability" and p.get("psd") in (None, "")):
            return False
        if not (isinstance(p.get("sha"), str) and HEX8.match(p["sha"]) or key == "+ability" and p.get("sha") is None):
            return False
        if key == "+ability" and (p.get("delete") or p["field"] != "ability"):
            return False
    return True


def edit_aliases(edits, key):
    """The aliases a card's Card Edits.json entry gives it."""
    found = edits.get(card_key(key))
    return [a for a in (found[0].get("aliases") or []) if a.strip()] if found else []


def parse_edits():
    """{card_key: (fields, meta)}; bad entries are skipped."""
    path = os.path.join(REPO, EDITS_PATH)
    if not os.path.exists(path):
        return {}
    try:
        data = json.load(open(path, encoding="utf-8"))
    except ValueError as e:
        log(f"warning: {EDITS_PATH} isn't valid JSON, no corrections applied: {e}")
        return {}
    cards = data.get("cards") if isinstance(data, dict) else None
    if not isinstance(cards, dict):
        log(f"warning: {EDITS_PATH} has no \"cards\" object, no corrections applied")
        return {}
    edits = {}
    for name, fields in cards.items():
        if not isinstance(fields, dict):
            log(f"warning: {EDITS_PATH}: {name!r} isn't an object, skipped")
            continue
        good, parts = {}, None
        for field, value in fields.items():
            if field.startswith("_"):
                continue
            if field == "parts":                        # per-layer text edits: the details' partState, never a field
                if valid_parts(value):
                    parts = value
                else:
                    log(f"warning: {EDITS_PATH}: {name}: parts isn't per-layer edits (PARTS_EDITOR.md §3), skipped")
                continue
            if valid_edit(field, value):
                good[field] = value
            else:
                log(f"warning: {EDITS_PATH}: {name}: {field} = {value!r} isn't a known field or has the wrong type, skipped")
        fold_art(good)
        meta = {k: fields[k] for k in ("_by", "_at") if isinstance(fields.get(k), str)}
        if parts:
            meta["parts"] = parts
        bot = fields.get(BOT_FIELDS)                  # the fields AutoCroissant set under another editor's _by
        if isinstance(bot, list) and all(isinstance(f, str) for f in bot):
            meta[BOT_FIELDS] = bot
        elif bot is not None:
            log(f"warning: {EDITS_PATH}: {name}: {BOT_FIELDS} = {bot!r} isn't a list of fields, skipped")
        site = fields.get(SITE_KEY)                     # website-only fields: those with a value (CardEdits.site_only)
        if isinstance(site, list):
            site = [f for f in SITE_FIELDS if f in site and good.get(f) is not None]
            if site:
                meta[SITE_KEY] = site
        elif site is not None:
            log(f"warning: {EDITS_PATH}: {name}: {SITE_KEY} = {site!r} isn't a list of fields, skipped")
        # a website-only name renames nothing (the bot's CardEdits.renames)
        if fields.get(RENAME_KEY) is True and isinstance(good.get("name"), str) and "name" not in meta.get(SITE_KEY, ()):
            meta[RENAME_KEY] = True                     # the bake renames its files too
        elif RENAME_KEY in fields and not isinstance(fields[RENAME_KEY], bool):
            log(f"warning: {EDITS_PATH}: {name}: {RENAME_KEY} = {fields[RENAME_KEY]!r} isn't true or false, skipped")
        edits[card_key(name)] = (good, meta)
    return edits


VERDICTS_JSON = "verdicts.json"                # the bake's verdicts on the data branch (AutoCroissant card_db.VERDICTS_JSON)


def add_verdicts(edits, folder):
    """The data branch's db/verdicts.json ({"cards": {card key: verdict}}) as each card's `_psd` meta. A card with a
    verdict and no entry gets one with no fields (a baked card's flags). Warns, never fails."""
    path = os.path.join(folder, VERDICTS_JSON)
    if not os.path.exists(path):
        return edits
    try:
        cards = json.load(open(path, encoding="utf-8")).get("cards")
    except (ValueError, AttributeError) as e:
        warn(f"{VERDICTS_JSON} isn't valid JSON, no verdicts read: {e}")
        return edits
    if not isinstance(cards, dict):
        warn(f"{VERDICTS_JSON} has no \"cards\" object, no verdicts read")
        return edits
    for key, verdict in cards.items():
        if not valid_verdict(verdict):
            log(f"warning: {VERDICTS_JSON}: {key}: {verdict!r} isn't a pipeline verdict, skipped")
            continue
        fields, meta = edits.get(card_key(key), ({}, {}))
        edits[card_key(key)] = (fields, {**meta, "_psd": verdict})
    return edits


def parse_created():
    """site/Card Creation Dates.json -> {card_key: {"date", "from"}}; bad entries are skipped. Warns, never fails."""
    path = os.path.join(REPO, CREATED_PATH)
    if not os.path.exists(path):
        log(f"no {CREATED_PATH}: cards are dated by their first upload")
        return {}
    try:
        data = json.load(open(path, encoding="utf-8"))
    except ValueError as e:
        warn(f"{CREATED_PATH} isn't valid JSON, cards are dated by their first upload: {e}")
        return {}
    cards = data.get("cards") if isinstance(data, dict) else None
    if not isinstance(cards, dict):
        warn(f"{CREATED_PATH} has no \"cards\" object, cards are dated by their first upload")
        return {}
    out, bad = {}, []
    for name, entry in cards.items():
        day = entry.get("date") if isinstance(entry, dict) else None
        try:
            ok = isinstance(day, str) and date.fromisoformat(day).isoformat() == day and entry.get("from") in CREATED_FROM
        except ValueError:
            ok = False
        if ok:
            before = entry.get("before")          # made before that year: a photo of the physical card (Pep Drink)
            out[card_key(name)] = {"date": day, "from": entry["from"], **({"before": before} if type(before) is int else {})}
        else:
            bad.append(name)
    if bad:
        warn(f"{CREATED_PATH}: {len(bad)} entries skipped (expected {{\"date\": \"YYYY-MM-DD\", \"from\": "
             f"{' | '.join(CREATED_FROM)}}}): {', '.join(bad[:10])}")
    return out


def created_ts(e):
    """A card's created day as epoch seconds (noon UTC), else its first upload (fs), else None."""
    if e.get("created"):
        return datetime.fromisoformat(e["created"]).replace(hour=12, tzinfo=timezone.utc).timestamp()
    return e.get("fs")


def apply_created(cards, created, proposed=None):
    """created (Pacific day, the site's dates: owner 11-17) per card: the earliest evidence, its first Discord post (the
    file) or its first upload (fs); a hand entry wins, and so does one made before a year (the file's before: a physical
    card photo's, HISTORY_DAY with createdBefore, createdFrom photo). createdFrom says which. Logs, never fails. The bot
    keeps the same rule (AutoCroissant card_edits.CardDates.created) with its own first upload: the earliest version its
    database holds. proposed: the card timelines' dates (load_history created): one earlier than both wins, never over
    a hand entry (createdFrom discord, old repo, git, first repo, changelog or photo; createdWas: the date it replaced);
    one on the same day gives its source (the file's labels are discord and git); "Before 2020" (a physical card photo,
    owner Q6) is HISTORY_DAY with createdBefore 2020."""
    used, later, today, moved = set(), 0, datetime.now(analytics.ZONE).date().isoformat(), 0
    for e in cards:
        found = created.get(card_key(e["key"]))
        upload = datetime.fromtimestamp(e["fs"], analytics.ZONE).date().isoformat() if e.get("fs") else None
        if found:
            used.add(card_key(e["key"]))
        if found and found.get("before"):
            e["created"], e["createdFrom"], e["createdBefore"] = HISTORY_DAY, "photo", found["before"]
        elif found and (found["from"] == "hand" or not upload or found["date"] <= upload):
            e["created"], e["createdFrom"] = found["date"], found["from"]
        elif upload:
            e["created"], e["createdFrom"] = upload, "git"
            later += bool(found)
        p = (proposed or {}).get(card_key(e["key"]))
        day = (HISTORY_DAY if p["date"] == BEFORE_DAY else p["date"]) if p else None
        if day and not (found and found["from"] == "hand") and (not e.get("created") or day < e["created"]):
            if e.get("created"):
                e["createdWas"] = e["created"]
            e["created"], e["createdFrom"] = day, HISTORY_FROM[p["source"]]
            if p["date"] == BEFORE_DAY:
                e["createdBefore"] = 2020
            moved += 1
        elif day and day == e.get("created") and not e.get("createdBefore") and e.get("createdFrom") in ("discord", "git"):
            e["createdFrom"] = HISTORY_FROM[p["source"]]      # the same day: where the timelines found it (Pizza's old repo)
    if proposed:
        log(f"created: {moved} cards dated earlier by the card timelines ({sum(not p.get('same') for p in proposed.values())} "
            f"proposed, {sum(bool(p.get('same')) for p in proposed.values())} on the file's own day)")
    dated = [e for e in cards if e.get("created")]
    by = Counter(e["createdFrom"] for e in dated)
    more = "".join(f", {by[k]} {k}" for k in ("old repo", "first repo", "changelog", "photo") if by[k])   # the timelines' (proposed)
    log(f"created: {len(dated)} of {len(cards)} cards dated ({by['discord']} first Discord post, {by['git']} first upload, "
        f"{by['hand']} by hand{more})")
    if later:
        log(f"created: {later} dates in {CREATED_PATH} are after the card's first upload; the upload's used")
    missing = sorted(e["key"] for e in dated if card_key(e["key"]) not in created)
    if created and missing:
        log(f"created: {len(missing)} cards not in {CREATED_PATH}, dated by their first upload: {', '.join(missing[:10])}")
    if len(created) > len(used):
        log(f"created: {len(created) - len(used)} names in {CREATED_PATH} match no card: "
            f"{', '.join(sorted(k for k in created if k not in used)[:10])}")
    future = sorted(e["key"] for e in dated if e["created"] > today)
    if future:
        warn(f"{CREATED_PATH}: {len(future)} dates in the future: {', '.join(future[:10])}")


def folder_series(path):
    """A creature's series as its folder gives it (AutoCroissant CardClassifier), else None. Not the database's: that
    can hold a Discord-only series, which reverting to would drop from Card Edits.json."""
    parts = (path or "").split("/")
    return parts[len(parts) - 3].lower() if parts[0] == "Creatures" and len(parts) >= 4 else None


def answered(fields):
    """The parser notes these edited fields answer (the bot's CardEdits.answered)."""
    return tuple(p for f in fields for p in FIXED_BY.get(f, ())) + tuple(
        p for keys, notes in FIXED_BY_ALL.items() if all(fields.get(k) is not None for k in keys) for p in notes)


def apply_edits(entry, edits, psd_sha=None, shown=None):
    """All fields but aliases and dup_of (applied later). psd_sha: the PSD's blob in the tree, to tell a stale _psd verdict.
    shown: psd_edit.shown_name, None when unknown."""
    found = edits.get(card_key(entry["key"]))
    if not found:
        return
    fields, meta = found
    verdict = meta.get("_psd") or {}             # counts only while the PSD it was tried on (or baked) is the tree's
    current = bool(psd_sha and verdict.get("psd") and psd_sha.startswith(verdict["psd"]))
    if verdict.get("state") == "baked" and current and verdict.get("reason"):
        entry["baked"] = verdict["reason"]        # the bot's bake of this PSD, its flags with it (kept alone once no field is left)
    if current and isinstance(verdict.get("parts"), dict):     # per-layer outcomes: {"baked": 2, "skipped": 1}
        flags = {}
        for how in verdict["parts"].values():
            if isinstance(how, str):
                flags[how] = flags.get(how, 0) + 1
        if flags:
            entry["partFlags"] = flags
    if current and isinstance(verdict.get("moved"), str):
        entry["moved"] = verdict["moved"]         # a stars edit moved the card into its N Stars folder
    for key, field, least in (("ability_fit", "abilityFit", 0.4), ("title_fit", "titleFit", 0.7)):
        fit = verdict.get(key)
        if current and isinstance(fit, (int, float)) and least <= fit < 1:
            entry[field] = fit                    # the bake set it smaller (AutoCroissant card_bake.FIT, TITLE_FIT): the mock-up grows it back
    was = verdict.get("title_was")                # the card maker's title boxes (card_bake.TITLE_WAS): a title fit holds only with them
    if "titleFit" in entry and isinstance(was, list) and was and all(isinstance(b, list) and len(b) == 4 for b in was):
        entry["titleWas"] = was
    else:
        entry.pop("titleFit", None)
    parts = verdict.get("title_fits") if current else None     # a split title's parts' (card_bake.TITLE_FITS): {layer id: [fit, boxes]}
    parts = {str(k): v for k, v in (parts.items() if isinstance(parts, dict) else ())
             if isinstance(v, list) and len(v) == 2 and isinstance(v[0], (int, float)) and 0.7 <= v[0] < 1
             and isinstance(v[1], list) and v[1] and all(isinstance(b, list) and len(b) == 4 for b in v[1])}
    if parts:
        entry["titleFits"] = parts
    if meta.get(RENAME_KEY) and "name" in fields:
        entry["renameFiles"] = True               # the bake renames its files to the name (the bot's CardEdits.renames)
    site = meta.get(SITE_KEY) or []
    parted = sorted({p["field"] for p in (meta.get("parts") or {}).values()} - set(site))
    if site:
        entry["siteOnly"] = list(site)            # never baked: "Website only", not "PSD pending"
    if parted:
        entry["_plain"] = []                      # pending without the parts: join_details adds the ones this picture shows
    if not fields:
        if parted:
            entry["pending"] = parted
        return
    orig = {}
    for field, value in fields.items():
        if field in ("aliases", "dup_of"):
            continue
        orig[field] = folder_series(entry.get("psd")) if field == "series" else entry.get(field)
        entry[field] = list(value) if isinstance(value, list) else value
    if fields.get("creatures"):                  # creature 1 is the card's stats
        for k in STAT_KEYS:
            if k not in fields:
                orig.setdefault(k, entry.get(k))
                entry[k] = fields["creatures"][0].get(k)
    entry["edited"] = sorted(fields)
    entry["orig"] = orig                          # PSD values
    # awaiting a bake, as psd_edit.classify sees it
    def waits(f):
        if f in parted:                           # per-layer edits wait on their parts, never on the derived text
            return True
        if f == "name":
            return shown is not None and printed(fields[f]) != shown
        if f == "ability":
            return ability_text(fields[f]) != ability_text(orig.get(f))
        if f == "types":                          # any order and spelling, as psd_edit.same_types
            return type_keys(fields[f]) != type_keys(orig.get(f))
        if f == "colors":                         # the name's and ability's
            return True
        return entry[f] != orig.get(f)
    plain = {f for f in fields if f in PSD_FIELDS and fields[f] is not None and f not in parted and f not in site and waits(f)}
    pending = sorted(plain | set(parted))
    if parted:
        entry["_plain"] = sorted(plain)
    if pending:
        entry["pending"] = pending
    tried = verdict.get("for")                    # a refusal: while the refused values are unchanged too
    if verdict.get("state") == "refused" and tried and all(fields.get(f) == v for f, v in tried.items()) and current \
            and any(f not in site for f in tried):    # a website-only field's old refusal stays quiet
        entry["refused"] = verdict.get("reason") or "refused"
    if fields.get("aliases"):
        entry["webAliases"] = list(fields["aliases"])
    if meta.get("_by"):
        entry["editBy"] = meta["_by"]
    bot = sorted(f for f in fields if f in meta.get(BOT_FIELDS, ()))
    if bot:                                       # not the editor's: credited to nobody
        entry["botEdited"] = bot
    if meta.get("_at"):
        entry["editAt"] = meta["_at"]
    if fields.get("problems_ok"):
        entry["problems"] = []
    else:
        notes = answered(fields)
        entry["problems"] = [p for p in entry.get("problems") or [] if not p.startswith(notes)] if notes else entry.get("problems")


def parse_admins():
    path = os.path.join(REPO, ADMINS_PATH)
    if not os.path.exists(path):
        return []
    return [l.strip() for l in open(path, encoding="utf-8") if l.strip() and not l.strip().startswith("#")]


# ---- profiles (site/profiles/<login>.json) --------------------------------------------------------------
LOGIN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,38}\Z")          # a GitHub login
PROFILE_MAX_BYTES = 16 * 1024
# the same rules as profile.js (LIMITS, PICKS, ITEM_KINDS): one-line text caps, four card slots, label/value pairs
PROFILE_TEXT = {"motto": 140, "author": 60}
PROFILE_PICKS = {"favourite": "Favourite card", "hated": "Hated card", "favouriteItem": "Favourite item", "hatedItem": "Hated item"}
ITEM_KINDS = {"item", "aux item", "nme"}
PROFILE_PAIRS, PAIR_LABEL, PAIR_VALUE, DECK_CODE = 12, 40, 200, 2000
PROFILE_FIELDS = {"login", "series", "subseries", "deck", "facts", "updated", *PROFILE_TEXT, *PROFILE_PICKS}


def decode_deck(code):
    """A deck-builder share code (deck.js encode: base64url of {"n", "c", "f"}) -> {"name", "cards", "field"} as deck.js
    decode reads it, or None. Strict base64 like atob; a hand with no cards and no field is None too (nothing to show)."""
    try:
        o = json.loads(base64.b64decode(code.replace("-", "+").replace("_", "/") + "=" * (-len(code) % 4), validate=True).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(o, dict):
        return None
    cards = [str(c) for c in o["c"]] if isinstance(o.get("c"), list) else []
    field = str(o["f"]) if o.get("f") else None
    return {"name": str(o.get("n") or "Shared hand"), "cards": cards, "field": field} if cards or field else None


def one_line(value):
    """A string as one line with single spaces; None for anything else."""
    return " ".join(value.split()) if isinstance(value, str) else None


def clean_profile(raw, stem, cards, people, moved=None):
    """One profile file's JSON -> (the fields the site shows, notes). None when the file can't be used at all; a bad field
    is dropped with a note. stem: the file name without .json; cards: visible cards by id; people: the author names on cards;
    moved: redirects()' {old id: id}, a renamed card's pick follows it."""
    if not isinstance(raw, dict):
        return None, ["not a JSON object"]
    login = raw.get("login")
    if not isinstance(login, str) or not LOGIN_RE.match(login):
        return None, ['"login" must be a GitHub login']
    if login != stem:                             # the website reads and removes the file by the login's exact spelling
        return None, [f"login {login!r} doesn't match the file name {stem!r}"]
    p, notes = {"login": login}, []
    for field, cap in PROFILE_TEXT.items():
        if raw.get(field) is None:
            continue
        text = one_line(raw[field])
        if text is None or len(text) > cap:
            notes.append(f"{field}: one line of at most {cap} characters, dropped")
        elif text:
            p[field] = text
    if "author" in p:                             # the name as cards show it, matched without case
        known = next((name for name in people if name.lower() == p["author"].lower()), None)
        if known:
            p["author"] = known
        else:
            notes.append(f"author {p.pop('author')!r} isn't a name cards are credited to, dropped")
    series = one_line(raw.get("series"))
    if series:
        if series in {c.get("series") for c in cards.values()}:
            p["series"] = series
        else:
            notes.append(f"series {series!r} isn't a known series, dropped")
    subseries = one_line(raw.get("subseries"))   # one name across series; with a series, one its cards use
    if subseries:
        within = {c.get("series") for c in cards.values() if c.get("subseries") == subseries}
        if not within:
            notes.append(f"subseries {subseries!r} isn't a known subseries, dropped")
        elif "series" in p and p["series"] not in within:
            notes.append(f"subseries {subseries!r} has no cards in series {p['series']!r}, dropped")
        else:
            p["subseries"] = subseries
    for field, label in PROFILE_PICKS.items():
        cid = raw.get(field)
        if cid is None:
            continue
        cid = (moved or {}).get(cid, cid) if isinstance(cid, str) else cid
        card = cards.get(cid) if isinstance(cid, str) else None
        if card is None:
            notes.append(f"{label} {cid!r} isn't a card, dropped")
        elif field.endswith("Item") and card["type"] not in ITEM_KINDS:
            notes.append(f"{label} {card['name']} isn't an item, dropped")
        else:
            p[field] = cid
    deck = raw.get("deck")
    if deck is not None:
        if isinstance(deck, str) and len(deck) <= DECK_CODE and decode_deck(deck):
            p["deck"] = deck
        else:
            notes.append("deck isn't a deck-builder share code, dropped")
    facts = raw.get("facts")
    if facts is not None:
        rows = [(one_line(f.get("label")), one_line(f.get("value"))) for f in facts if isinstance(f, dict)] if isinstance(facts, list) else []
        good = [{"label": l, "value": v} for l, v in rows if l and v and len(l) <= PAIR_LABEL and len(v) <= PAIR_VALUE]
        if not isinstance(facts, list) or len(good) != len(facts) or len(good) > PROFILE_PAIRS:
            notes.append(f"facts: up to {PROFILE_PAIRS} label/value pairs ({PAIR_LABEL}/{PAIR_VALUE} characters), the bad ones dropped")
        if good[:PROFILE_PAIRS]:
            p["facts"] = good[:PROFILE_PAIRS]
    if isinstance(raw.get("updated"), str) and raw["updated"] and len(raw["updated"]) <= 40:
        p["updated"] = raw["updated"]
    unknown = sorted(str(k) for k in set(raw) - PROFILE_FIELDS)
    if unknown:
        notes.append(f"unknown fields ignored: {', '.join(unknown)}")
    return p, notes


def read_profiles(cards, people, moved=None):
    """site/profiles/*.json -> the profiles the site shows, by login. Warns, never fails: a bad file is skipped.
    cards: visible ones only, so the pages and the counts match the site's."""
    folder = os.path.join(REPO, PROFILES_DIR)
    if not os.path.isdir(folder):
        return []
    visible = {c["id"]: c for c in cards if not c.get("hidden")}
    out = {}
    for name in sorted(os.listdir(folder)):
        rel, path = f"{PROFILES_DIR}/{name}", os.path.join(folder, name)
        if not name.endswith(".json") or not os.path.isfile(path):
            continue
        if os.path.getsize(path) > PROFILE_MAX_BYTES:
            log(f"warning: {rel}: over {PROFILE_MAX_BYTES // 1024} KB, skipped")
            continue
        try:
            raw = json.load(open(path, encoding="utf-8"))
        except (ValueError, OSError) as e:
            log(f"warning: {rel} can't be read as JSON, skipped: {e}")
            continue
        p, notes = clean_profile(raw, name[:-5], visible, people, moved)
        for note in notes:
            log(f"warning: {rel}: {note}")
        if p is None:
            continue
        if p["login"].lower() in out:
            log(f"warning: {rel}: another file already has this login, skipped")
            continue
        out[p["login"].lower()] = p
    if out:
        log(f"profiles: {len(out)} from {PROFILES_DIR}/")
    return [out[k] for k in sorted(out)]


# ---- decks (site/decks/<owner>/<slug>.json) -----------------------------------------------------------------
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}$")                 # the file name: decks.js slugOf(name)
DECK_MAX_BYTES = 16 * 1024
DECK_NAME, DECK_DESC, DECK_CARDS = 80, 500, 40                     # same limits as decks.js
DECK_KDF = {"name": "PBKDF2", "hash": "SHA-256"}                    # a private deck's key derivation (decks.js encrypt)
DECK_ITER_MAX = 5_000_000                                           # PBKDF2 rounds a browser may be asked for
DECK_SALT, DECK_IV, DECK_TAG = 16, 12, 16                           # bytes
DECK_UPDATED_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\Z")      # edit.js's stamp; anything else is ignored (sorts last)
DECK_FIELDS = {"v", "owner", "name", "description", "cards", "field", "updated"}
PRIVATE_FIELDS = {"v", "owner", "private", "kdf", "iv", "data", "updated"}


def b64_bytes(value, size=None):
    """Standard base64 (padding optional) -> bytes; None when it isn't, or isn't `size` bytes."""
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", value):
        return None
    body = value.rstrip("=")
    try:
        raw = base64.b64decode(body + "=" * (-len(body) % 4), validate=True)
    except ValueError:
        return None
    return raw if size is None or len(raw) == size else None


def clean_deck(raw, folder, slug, cards, moved=None):
    """One deck file's JSON -> (the entry decks.json gets, notes). None when the file can't be used; a card that isn't
    one is dropped with a note. folder: the owner folder; slug: the file name without .json; cards: visible cards by id;
    moved: redirects()' {old id: id}, a renamed card stays in the hand."""
    if not isinstance(raw, dict):
        return None, ["not a JSON object"]
    if type(raw.get("v")) is not int or raw["v"] != 1:              # not a bool: True == 1
        return None, ['"v" must be 1']
    owner = raw.get("owner")
    if not isinstance(owner, str) or not LOGIN_RE.match(owner):
        return None, ['"owner" must be a GitHub login']
    if owner.lower() != folder.lower():
        return None, [f"owner {owner!r} doesn't match the folder {folder!r}"]
    if not SLUG_RE.match(slug):
        return None, [f"file name {slug!r} isn't a slug (lowercase letters, digits and -)"]
    notes = []
    if owner != folder:                           # the path is what the website edits: its spelling wins
        notes.append(f"owner {owner!r} is spelled {folder!r} in the folder, which is used")
        owner = folder
    updated = raw.get("updated", "")
    if not (isinstance(updated, str) and (updated == "" or DECK_UPDATED_RE.match(updated))):
        notes.append(f'"updated" {str(updated)[:40]!r} isn\'t a date like 2026-10-21T13:00:00Z, ignored')
        updated = ""
    if raw.get("private") is True:                # only the owner, file name and date are in clear; the shapes are checked, not the content
        kdf = raw.get("kdf")
        if not (isinstance(kdf, dict) and kdf.get("name") == DECK_KDF["name"] and kdf.get("hash") == DECK_KDF["hash"]
                and type(kdf.get("iter")) is int and 1 <= kdf["iter"] <= DECK_ITER_MAX and b64_bytes(kdf.get("salt"), DECK_SALT)):
            return None, [f'private deck: "kdf" must be PBKDF2 / SHA-256, iter 1 to {DECK_ITER_MAX}, salt {DECK_SALT} bytes in base64']
        if not b64_bytes(raw.get("iv"), DECK_IV):
            return None, [f'private deck: "iv" must be {DECK_IV} bytes in base64']
        data = b64_bytes(raw.get("data"))
        if data is None or len(data) <= DECK_TAG:
            return None, ['private deck: "data" must be AES-GCM ciphertext in base64']
        unknown = sorted(str(k) for k in set(raw) - PRIVATE_FIELDS)
        if unknown:
            notes.append(f"unknown fields ignored: {', '.join(unknown)}")
        kdf = {"name": kdf["name"], "hash": kdf["hash"], "iter": kdf["iter"], "salt": kdf["salt"]}
        return {"owner": owner, "slug": slug, "private": True, "kdf": kdf, "iv": raw["iv"], "data": raw["data"], "updated": updated}, notes
    name = one_line(raw.get("name"))
    if not name or len(name) > DECK_NAME:
        return None, [f'"name" must be one line of 1 to {DECK_NAME} characters']
    desc = raw["description"].strip() if isinstance(raw.get("description"), str) else ""
    if raw.get("description") is not None and (not isinstance(raw["description"], str) or len(desc) > DECK_DESC):
        notes.append(f"description: text of at most {DECK_DESC} characters, dropped")
        desc = ""
    ids_raw = raw.get("cards", [])
    if not isinstance(ids_raw, list) or len(ids_raw) > DECK_CARDS:
        return None, [f'"cards" must be a list of up to {DECK_CARDS} card ids']
    ids, bad = [], []
    follow = lambda cid: (moved or {}).get(cid, cid) if isinstance(cid, str) else cid
    for cid in map(follow, ids_raw):
        (ids if isinstance(cid, str) and cid in cards and cid not in ids else bad).append(cid if isinstance(cid, str) else repr(cid))
    if bad:
        notes.append(f"{len(bad)} card(s) dropped (not a card, or twice): {', '.join(bad)}")
    field = follow(raw.get("field"))
    if field is not None and not (isinstance(field, str) and field in cards):
        notes.append(f"field {field!r} isn't a card, dropped")
        field, bad = None, bad + [field]
    if field in ids:                              # listed once, as the field card
        ids.remove(field)
        notes.append(f"field {field!r} is in \"cards\" too, listed once")
    unknown = sorted(str(k) for k in set(raw) - DECK_FIELDS)
    if unknown:
        notes.append(f"unknown fields ignored: {', '.join(unknown)}")
    return {"owner": owner, "slug": slug, "name": name, "description": desc, "cards": ids, "dropped": len(bad), "field": field,
            "updated": updated, "n": len(ids) + (1 if field else 0)}, notes


# ---- password sign-in (site/logins/<login>.json) ------------------------------------------------------------
LOGIN_MAX_BYTES = 4 * 1024
LOGIN_KDF = "PBKDF2-SHA-256"                                        # login.js KDF
LOGIN_ITER = (1_000_000, 5_000_000)                                 # login.js MIN_ITER, MAX_ITER
LOGIN_SALT, LOGIN_IV, LOGIN_CT = 16, 12, 1024                       # bytes; ct: the AES-GCM tag (16) plus a token
LOGIN_FIELDS = ("v", "login", "kdf", "iterations", "salt", "iv", "ct", "at")


def clean_login(raw, stem):
    """One password file's JSON -> (the entry data/logins/ gets, notes); None when it can't be used (login.js checkFile)."""
    if not isinstance(raw, dict):
        return None, ["not a JSON object"]
    if type(raw.get("v")) is not int or raw["v"] != 1:
        return None, ['"v" must be 1']
    login = raw.get("login")
    if not isinstance(login, str) or not LOGIN_RE.match(login):
        return None, ['"login" must be a GitHub login']
    if login != stem:                             # the file name is the login, exactly: only its owner writes it
        return None, [f"login {login!r} doesn't match the file name {stem!r}"]
    if raw.get("kdf") != LOGIN_KDF:
        return None, [f'"kdf" must be {LOGIN_KDF}']
    if type(raw.get("iterations")) is not int or not LOGIN_ITER[0] <= raw["iterations"] <= LOGIN_ITER[1]:
        return None, [f'"iterations" must be {LOGIN_ITER[0]} to {LOGIN_ITER[1]}']
    if not b64_bytes(raw.get("salt"), LOGIN_SALT):
        return None, [f'"salt" must be {LOGIN_SALT} bytes in base64']
    if not b64_bytes(raw.get("iv"), LOGIN_IV):
        return None, [f'"iv" must be {LOGIN_IV} bytes in base64']
    ct = b64_bytes(raw.get("ct"))
    if ct is None or not DECK_TAG < len(ct) <= LOGIN_CT:
        return None, [f'"ct" must be AES-GCM ciphertext in base64 (at most {LOGIN_CT} bytes)']
    notes, entry = [], {k: raw[k] for k in LOGIN_FIELDS if k != "at"}
    at = raw.get("at")
    if at is not None and not (isinstance(at, str) and DECK_UPDATED_RE.match(at)):
        notes.append(f'"at" {str(at)[:40]!r} isn\'t a date like 2026-10-23T01:45:00Z, ignored')
    elif at:
        entry["at"] = at
    unknown = sorted(str(k) for k in set(raw) - set(LOGIN_FIELDS))
    if unknown:
        notes.append(f"unknown fields ignored: {', '.join(unknown)}")
    return entry, notes


def read_logins():
    """site/logins/*.json -> the password files the site publishes, by login. Warns, never fails: a bad file is skipped."""
    folder = os.path.join(REPO, LOGINS_DIR)
    out, clash = {}, set()
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        rel, path = f"{LOGINS_DIR}/{name}", os.path.join(folder, name)
        if not name.endswith(".json") or not os.path.isfile(path):
            continue
        try:
            if os.path.getsize(path) > LOGIN_MAX_BYTES:
                log(f"warning: {rel}: over {LOGIN_MAX_BYTES // 1024} KB, skipped")
                continue
            raw = json.load(open(path, encoding="utf-8"))
        except (ValueError, OSError) as e:
            log(f"warning: {rel} can't be read as JSON, skipped: {e}")
            continue
        entry, notes = clean_login(raw, name[:-5])
        for note in notes:
            log(f"warning: {rel}: {note}")
        if entry is None:
            continue
        key = entry["login"].lower()
        if key in out or key in clash:            # names differing only in case: none is copied, the sign-in asks GitHub for each
            log(f"warning: {rel}: another file has this login in another case: neither is published (an admin should remove the wrong one)")
            clash.add(key)
            out.pop(key, None)
            continue
        out[key] = entry
    if out:
        log(f"passwords: {len(out)} from {LOGINS_DIR}/")
    return [out[k] for k in sorted(out)]


def write_logins(folder, logins):
    """data/logins/<login in lowercase>.json per password file (the sign-in fetches the typed login, any case)."""
    if not logins:
        return
    os.makedirs(folder, exist_ok=True)
    for entry in logins:
        with open(os.path.join(folder, f"{entry['login'].lower()}.json"), "w", encoding="utf-8") as fh:
            json.dump(entry, fh, separators=(",", ":"), sort_keys=True)


def read_decks(cards, moved=None):
    """site/decks/<owner>/*.json -> (public decks, private decks) for data/decks.json, newest first. Warns, never fails:
    a bad file is skipped. cards: hands are resolved against the visible ones, so the pages and the counts match the site's."""
    folder = os.path.join(REPO, DECKS_DIR)
    public, private, seen = [], [], set()
    visible = {c["id"]: c for c in cards if not c.get("hidden")}
    for owner in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not os.path.isdir(os.path.join(folder, owner)):
            continue
        for name in sorted(os.listdir(os.path.join(folder, owner))):
            rel, path = f"{DECKS_DIR}/{owner}/{name}", os.path.join(folder, owner, name)
            if not name.endswith(".json") or not os.path.isfile(path):
                continue
            if os.path.getsize(path) > DECK_MAX_BYTES:
                log(f"warning: {rel}: over {DECK_MAX_BYTES // 1024} KB, skipped")
                continue
            try:
                raw = json.load(open(path, encoding="utf-8"))
            except (ValueError, OSError) as e:
                log(f"warning: {rel} can't be read as JSON, skipped: {e}")
                continue
            d, notes = clean_deck(raw, owner, name[:-5], visible, moved)
            for note in notes:
                log(f"warning: {rel}: {note}")
            if d is None:
                continue
            if (d["owner"].lower(), d["slug"]) in seen:
                log(f"warning: {rel}: another file already has this deck, skipped")
                continue
            seen.add((d["owner"].lower(), d["slug"]))
            (private if d.pop("private", False) else public).append(d)
    for group in (public, private):
        group.sort(key=lambda d: (d["owner"].lower(), d["slug"]))
        group.sort(key=lambda d: d["updated"], reverse=True)
    if public or private:
        log(f"decks: {len(public)} public, {len(private)} private from {DECKS_DIR}/")
    return public, private


def deck_text(d, by_id):
    """A public deck's link-preview description: the hand in words ("7 creatures, 10 items, field card Deepnest"), then
    the deck's own description."""
    kinds = {}
    for c in (by_id[i] for i in d["cards"]):
        kinds[kind_of(c)] = kinds.get(kind_of(c), 0) + 1
    order = list(KIND_PLURAL)
    parts = [f"{n} {kind_word(k, n)}" for k, n in sorted(kinds.items(), key=lambda kv: (order.index(kv[0]) if kv[0] in order else len(order), kv[0]))]
    if d["field"]:
        parts.append(f"field card {by_id[d['field']]['name']}")
    return clip("\n".join(filter(None, [", ".join(parts) or "An empty hand", d["description"]])))


def profile_text(p, n_cards, by_id, contrib="", cards_line=""):
    """The profile page's link-preview description; contrib: the person's contrib_text line, if they have contributions;
    cards_line: their cards_text line, if they have cards."""
    lines = [p["motto"]] if p.get("motto") else []
    series = " › ".join(filter(None, (p.get("series"), p.get("subseries"))))
    if p.get("author"):
        lines.append(f"{n_cards} card{'' if n_cards == 1 else 's'} by {p['author']}" + (f" · {series}" if series else ""))
    elif series:
        lines.append(series)
    if contrib:
        lines.append(contrib)
    picks = [f"{label}: {by_id[p[k]]['name']}" for k, label in PROFILE_PICKS.items() if p.get(k) in by_id]
    if picks:
        lines.append(" · ".join(picks))
    deck = decode_deck(p["deck"]) if p.get("deck") else None
    if deck:
        lines.append(f"Featured hand: {(one_line(deck['name']) or 'Shared hand')[:60]}")
    return person_text(lines, cards_line) or f"{p['login']}'s profile"


def source_time():
    """The built commit's committer date (ISO), "" outside git."""
    try:
        return subprocess.run(["git", "-C", REPO, "show", "-s", "--format=%cI", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def build_branch():
    """Branch the Edit button commits to."""
    if os.environ.get("GITHUB_REF_NAME"):
        return os.environ["GITHUB_REF_NAME"]
    try:
        out = subprocess.run(["git", "-C", REPO, "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        return out if out and out != "HEAD" else "main"
    except (OSError, subprocess.CalledProcessError):
        return "main"


# ---- git history: one `git log --raw` over card PNGs, PSDs and Card Edits.json ----------------------------
EDIT_PATHS = {EDITS_PATH, "MDW/Card Edits.json"}       # the website's edit batches, after and before the 2026-10-20 move
HISTORY_PATHS = ("*.png", "*.PNG", "*.psd", "*.PSD", *sorted(EDIT_PATHS))
BOT_AUTHOR = "AutoCroissant"                  # the bot's commits (AutoCroissant git_commit.AUTHOR) and `_by` stamps: an editor's batch, already counted
NOREPLY_RE = re.compile(r"^(?:\d+\+)?([^@+]+)@users\.noreply\.github\.com$")   # GitHub's private email carries the login (old form without the id too)
OLD_CARD_FOLDERS = ("Auxillary/",)            # folder spellings before a rename: the history has them, the tree doesn't
RULE_PARTS = ("Rules", "Rulebook")            # rulebook pages are not cards
EDIT_BY = "Edit-by"                           # a bake commit's trailer, one per editor whose edit it printed (AutoCroissant card_bake)
TRAILER_RE = re.compile(r"^[^\x00-\x1f\x7f]{1,100}$")       # an Edit-by value: a login
RECOMPRESSED = "Recompressed"                 # a bot commit's trailer, one per PNG it only recompressed losslessly (AutoCroissant
                                              # card_guards.RECOMPRESSED, png_recompress): the same image, so no new version
# committer time (%ct), as the bot dates versions (commits API committer.date; card_history LOG_FORMAT): a rebased commit's
# author time can be weeks earlier (Patch 1.9: authored 2026-05-28, committed 2026-06-17), and then no date matches;
# %aN/%aE through .mailmap, as the bot's %aN
RENAMED = "Renamed"                           # a bake commit's trailer per file it renamed: "<old path> -> <new path>" (AutoCroissant
                                              # card_models.RENAMED: the editor's "Also rename the card's files")
SWEEP = "Card-sweep"                          # a scripted pass's trailer (AutoCroissant changelog.SWEEP_TRAILER): maintenance
HISTORY_FORMAT = (f"%x01%H%x09%ct%x09%aN%x09%aE%x09%s%n%x02%(trailers:key={EDIT_BY},valueonly,separator=%x1f)"
                  f"%n%x03%(trailers:key={RECOMPRESSED},valueonly,separator=%x1f)"
                  f"%n%x04%(trailers:key={RENAMED},valueonly,separator=%x1f)"
                  f"%n%x05%(trailers:key={SWEEP},valueonly,separator=%x1f)")


def unquote_path(path):
    """A path as `git -c core.quotePath=false log --raw` prints it: quoted only when it has unusual characters."""
    if path.startswith('"'):
        return path[1:-1].encode("latin-1", "backslashreplace").decode("unicode_escape").encode("latin-1").decode("utf-8", "replace")
    return path


def parse_history(text, last=None, renamed=None, sweeps=None):
    """`git log --raw --no-renames --no-abbrev --format=HISTORY_FORMAT` -> commits newest first: (sha, committer time, author
    name, author email, subject, [(status, old blob, new blob, path), ...], [Edit-by values: logins]).
    A bot commit's change of a PNG its Recompressed trailers name is left out: the same image, losslessly smaller.
    last (a dict): filled with {(path, blob): the newest commit that made that blob there}, recompressions included (so a
    merge that kept the older side's file still has a commit for it).
    renamed (a dict): filled with {sha: {new path: old path}} from a bot commit's Renamed trailers.
    sweeps (a set): filled with the shas of commits with a Card-sweep trailer."""
    commits = []
    for chunk in text.split("\x01")[1:]:
        head, _, body = chunk.partition("\n")
        sha, ts, name, email, subject = (head.split("\t", 4) + [""] * 5)[:5]
        entries, editors, same = [], [], set()
        for line in body.splitlines():
            if line.startswith("\x02"):              # the Edit-by trailers' values
                editors = [v.strip() for v in line[1:].split("\x1f") if TRAILER_RE.match(v.strip())]
                continue
            if line.startswith("\x03"):              # the Recompressed trailers' values: paths
                same = {v.strip() for v in line[1:].split("\x1f") if v.strip()}
                continue
            if line.startswith("\x05"):              # a Card-sweep trailer: a scripted pass
                if sweeps is not None and line[1:].strip("\x1f "):
                    sweeps.add(sha)
                continue
            if line.startswith("\x04"):              # the Renamed trailers' values: "<old> -> <new>"
                told = [v.strip().partition(" -> ") for v in line[1:].split("\x1f")]
                if renamed is not None and name.lower() == BOT_AUTHOR.lower():
                    renamed.setdefault(sha, {}).update({new: old for old, sep, new in told if sep and old and new})
                continue
            if not line.startswith(":"):
                continue
            meta, _, path = line.partition("\t")
            parts = meta.split()
            if len(parts) >= 5:
                entries.append((parts[4], parts[2], parts[3], unquote_path(path)))
                if last is not None and parts[4] != "D":
                    last.setdefault((entries[-1][3], parts[3]), sha)
        if same and name.lower() == BOT_AUTHOR.lower():
            entries = [e for e in entries if not (e[0] == "M" and e[3] in same)]
        commits.append((sha, int(ts or 0), name, email, subject, entries, editors))
    return commits


def git_history(last=None, renamed=None, sweeps=None):
    """Every commit that touched a card PNG, a PSD or Card Edits.json (parse_history's shape; last, renamed and sweeps as
    there). Commit metadata and trees only, so CI's blob:none clone has it all; a shallow clone stops the build."""
    shallow = subprocess.run(["git", "-C", REPO, "rev-parse", "--is-shallow-repository"], capture_output=True, text=True).stdout.strip()
    if shallow == "true":
        raise SystemExit("error: shallow clone: the build needs the full history (git fetch --unshallow --filter=blob:none)")
    out = subprocess.run(["git", "-C", REPO, "-c", "core.quotePath=false", "log", "--raw", "--no-renames", "--no-abbrev",
                          f"--format={HISTORY_FORMAT}", "--", *HISTORY_PATHS], capture_output=True, text=True, check=True).stdout
    return parse_history(out, last, renamed, sweeps)


# ---- image versions ----------------------------------------------------------------------------------
def image_versions(paths, commits, renamed=None, pairs=None):
    """{current path: [(commit, path then), ...] newest first, one per content change}, commits as
    (sha, committer time, author, subject). Renames are followed, so folder moves keep their history: exact ones (same blob
    deleted and added in one commit), a move that also changed the image when that commit deleted exactly one PNG
    of the same file name (alnum, any case) and added only this one, and a told rename (renamed: parse_history's or
    tag_renames', a card renamed and redrawn in one commit). pairs (a dict): filled with {(current path, sha): (blob before or None,
    blob after)}."""
    tracked = {p: p for p in paths}               # path at the commit being read -> current path
    versions = {p: [] for p in paths}
    pairs = {} if pairs is None else pairs
    file_name = lambda p: alnum(os.path.splitext(os.path.basename(p))[0])
    for sha, ts, author, _, subject, entries, _ in commits:
        commit = (sha, ts, author, subject)
        adds, dels, mods, gone_blob = [], {}, [], {}
        for status, old, new, path in entries:
            if not path.lower().endswith(".png"):
                continue
            if status == "A":
                adds.append((path, new))
            elif status == "D":
                dels.setdefault(old, []).append(path)
                gone_blob[path] = old
            elif status == "M":
                mods.append((path, old, new))
        for path, old, new in mods:
            if path in tracked:
                versions[tracked[path]].append((commit, path))
                pairs[(tracked[path], sha)] = (old, new)
        changed = defaultdict(list)               # added with an image no delete here had, by file name
        blob_of = dict(adds)
        for path, blob in sorted(adds, key=lambda a: a[0] not in tracked):     # tracked ones claim exact renames first
            renamed_from = dels.get(blob)
            if renamed_from:                      # moved without changing: keep following it under its old name
                old = renamed_from.pop(0)
                if path in tracked:
                    tracked[old] = tracked.pop(path)
            else:
                changed[file_name(path)].append(path)
        gone = defaultdict(list)                  # deleted here and no exact rename's source
        for p in (p for ps in dels.values() for p in ps):
            gone[file_name(p)].append(p)
        told = (renamed or {}).get(sha) or {}     # new path -> old path: the bake renamed and redrew it
        for name, added in changed.items():
            for path in added:
                if path not in tracked:
                    continue
                key = tracked.pop(path)
                versions[key].append((commit, path))
                pairs[(key, sha)] = (None, blob_of[path])
                if told.get(path) in gone.get(file_name(told.get(path) or ""), ()):
                    tracked[told[path]] = key     # renamed: older versions under its old name
                    pairs[(key, sha)] = (gone_blob.get(told[path]), blob_of[path])
                elif len(added) == 1 and len(gone.get(name, ())) == 1:
                    tracked[gone[name][0]] = key  # moved and changed: older versions under its old name
                    pairs[(key, sha)] = (gone_blob.get(gone[name][0]), blob_of[path])
    return versions


def tag_renames(old_stats, into, commits, renamed=None):
    """image_versions' renamed: the bake's Renamed trailers (renamed) and the card data's archive tags, a person's rename that
    also redrew the picture under another file name (c05e5d4a: Man_Serpent_Shield.png -> Man-Serpent's_Shield.png). At the
    tag's commit the one added PNG named for the card (into: renamed_into's) -> its old PSD's PNG; the trailers win."""
    end = {n: card for card, names in into.items() for n in names}
    adds = {c[0]: [p for s, _, _, p in c[5] if s == "A" and p.lower().endswith(".png")] for c in commits}
    told = {sha: dict(m) for sha, m in (renamed or {}).items()}
    file_name = lambda p: alnum(os.path.splitext(os.path.basename(p))[0])
    for name, versions in old_stats.items():
        tag = getattr(versions[len(versions) - 1], "archived", None) if versions else None
        if name not in end or not isinstance(tag, dict) or tag.get("commit") not in adds or not isinstance(tag.get("path"), str):
            continue
        names = {alnum(n) for n in (end[name], *into[end[name]])}
        old = os.path.splitext(tag["path"])[0] + ".png"
        found = [p for p in adds[tag["commit"]] if p != old and file_name(p) in names]
        if len(found) == 1:
            told.setdefault(tag["commit"], {}).setdefault(found[0], old)
    return told


def version_copies(blobs, budget):
    """The VERSION_WIDTH px copies of these PNG blobs (newest first) in VCACHE, pruned to them: those it lacks are made
    from their blobs, fetched VERSION_BATCH a call (none one by one: a blob still missing waits), batches starting until
    budget s have passed; one that fails stays an empty file (no retry: the page shows its PNG). Returns (blob -> its
    file, how many are left)."""
    tag = version_tag()
    os.makedirs(VCACHE, exist_ok=True)
    path = lambda blob: os.path.join(VCACHE, f"{blob[:16]}-{VERSION_WIDTH}-{tag}.avif")
    todo = [b for b in blobs if not os.path.exists(path(b))]
    made, failed, fetched, started = [], [], 0, time.time()

    def one(sha, data):
        try:
            with Image.open(io.BytesIO(data)) as im:
                im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
                im.thumbnail((VERSION_WIDTH, VERSION_WIDTH * 3), Image.LANCZOS)
                im.save(path(sha) + ".tmp", "AVIF", quality=VERSION_QUALITY, icc_profile=None, **AVIF)
            os.replace(path(sha) + ".tmp", path(sha))
            made.append(sha)
        except Exception as err:
            failed.append(sha)
            open(path(sha), "wb").close()
            log("version image failed:", sha[:12], err)

    with ThreadPoolExecutor(min(16, (os.cpu_count() or 4) * 2)) as pool:
        for i in range(0, len(todo), VERSION_BATCH):
            if time.time() - started >= budget:
                break
            if shutil.disk_usage(REPO).free < 3 << 30:   # fetched packs stay (gc.auto 0): the runner's disk never fills
                log("version copies: under 3 GB free; the rest wait for the next run")
                break
            listed = "".join(b + "\n" for b in todo[i:i + VERSION_BATCH])
            try:
                fetched += fetch_blobs(listed, timeout=120)
            except subprocess.TimeoutExpired:
                log("version images: a blob fetch timed out; the rest wait for the next run")
                break
            list(pool.map(lambda b: one(*b), cat_blobs(listed, lazy=False).items()))
    kept = {os.path.basename(path(b)) for b in blobs}
    if kept:
        for n in os.listdir(VCACHE):
            if n not in kept:
                os.remove(os.path.join(VCACHE, n))
    left = len(todo) - len(made) - len(failed)
    log(f"version copies: {len(made)} made ({fetched} fetched), {len(failed)} failed, {left} left ({time.time() - started:.1f}s)")
    return path, left


def version_images(olds):
    """Older image versions' copies are on PLATES, v/<card id>/<commit sha[:10]>-<tag>.avif (olds: {"<card id>/<commit
    sha[:10]>": (PNG blob, commit time)}; app.js versionCopy, the PNG for one without). Some not in VERSION_PLATES' list
    (or no list): every one, "<blob> <file>" newest first, in VERSION_LIST (site.yml's versions job makes them: --versions)."""
    tag = version_tag()
    files = {f"v/{stem}-{tag}.avif": blob for stem, (blob, _) in sorted(olds.items(), key=lambda o: -o[1][1])}
    try:
        with open(VERSION_PLATES, encoding="utf-8") as fh:
            have = set(fh.read().split())
    except OSError:
        have = set()
    left = sum(1 for f in files if f not in have)
    if left and VERSION_LIST:
        with open(VERSION_LIST, "w", encoding="utf-8") as fh:
            fh.write("".join(f"{blob} {f}\n" for f, blob in files.items()))
    log(f"version images: {len(files) - left} of {len(files)} older versions have a copy on {PLATES} ({left} to make)")


def _git(*args, data=None):
    """git in REPO (data: its stdin); its stdout."""
    return subprocess.run(["git", "-C", REPO, *args], input=data, capture_output=True, text=True, check=True).stdout


def plates_head():
    """PLATES' head fetched (depth 1, no blobs) to PLATES_REF; "" when there is no such branch."""
    if not _git("ls-remote", "--heads", "origin", f"refs/heads/{PLATES}").split():
        return ""
    _git("fetch", "-q", "--no-tags", "--no-write-fetch-head", "--depth", "1", "--filter=blob:none", "origin",
         f"+refs/heads/{PLATES}:{PLATES_REF}")
    return _git("rev-parse", "--verify", f"{PLATES_REF}^{{commit}}").strip()


def publish_versions(listed):
    """site.yml's versions job (listed: VERSION_LIST's file): the copies PLATES lacks made (version_copies, VERSION_BUDGET;
    one of a PNG blob already there reused, one that failed an empty file: the page shows its PNG) and committed onto its
    head, v/ pruned to the list, by plumbing as AutoCroissant card_plates.publish (no delta search: pushed blobs never
    wanted; TRIES times from a moved head). Returns the commit ("": no change)."""
    with open(listed, encoding="utf-8") as fh:
        rows = [line.split(" ", 1) for line in fh.read().splitlines() if " " in line]
    head = plates_head()
    tree = lambda ref: dict(line.split("\t", 1)[::-1] for line in _git("ls-tree", "-z", *ref).split("\0") if "\t" in line)
    have = {f: e.split()[2] for f, e in tree(["-r", head, "v/"]).items()} if head else {}
    known = {blob: have[f] for blob, f in rows if f in have}
    todo = list(dict.fromkeys(blob for blob, _ in rows if blob not in known))
    if todo:
        path, _ = version_copies(todo, VERSION_BUDGET)
        made = [b for b in todo if os.path.exists(path(b))]
        shas = _git("hash-object", "-w", "--stdin-paths", data="".join(path(b) + "\n" for b in made)).split()
        known.update(zip(made, shas))
    files = {f: known[blob] for blob, f in rows if blob in known}
    if files == have:
        log(f"version copies: {len(files)} on {PLATES}, no change")
        return ""
    cards = defaultdict(list)                     # v/<card id>/<file>
    for f, sha in sorted(files.items()):
        cards[f.split("/")[1]].append(f"100644 blob {sha}\t{f.split('/', 2)[2]}\n")
    ids = list(cards)
    subs = _git("mktree", "--missing", "--batch", data="\n".join("".join(cards[i]) for i in ids) + "\n").split()
    v = _git("mktree", "--missing", data="".join(f"040000 tree {sha}\t{i}\n" for i, sha in zip(ids, subs))).strip()
    added, dropped = sum(1 for f, sha in files.items() if have.get(f) != sha), len(set(have) - set(files))
    why = ""
    for attempt in range(TRIES):
        try:
            if attempt:
                time.sleep(attempt * 1.5)
                head = plates_head()
            root = {n: e for n, e in (tree([head]) if head else {}).items() if n != "v"}
            root_sha = _git("mktree", "--missing", data="".join(f"{e}\t{n}\n" for n, e in root.items()) + f"040000 tree {v}\tv\n").strip()
            commit = _git("commit-tree", root_sha, *(["-p", head] if head else []), "-m",
                          f"Card versions: {added} added, {dropped} dropped").strip()
            _git("-c", "pack.window=0", "push", "-q", "--no-thin", "origin", f"{commit}:refs/heads/{PLATES}")
        except subprocess.CalledProcessError as error:   # most often a push refused: the branch moved since the fetch
            why = (error.stderr or "").strip()
            log(f"version copies: push {attempt + 1} of {TRIES} failed: {why}")
            continue
        log(f"version copies: {added} added, {dropped} dropped, {len(files)} on {PLATES} ({commit[:8]})")
        return commit
    raise SystemExit(f"error: version copies not pushed after {TRIES} tries: {why}")


HEAVY_PSDS = 45                               # card PSDs in a commit from which GitHub's commit page fails (503 after ~10 s)


def heavy_commits(commits):
    """12-char shas of the commits changing HEAVY_PSDS card PSDs or more (cards.json heavy: text.js commitLink links the
    card's history from there instead)."""
    return sorted(sha[:12] for sha, _, _, _, _, entries, _ in commits
                  if sum(path.lower().endswith(".psd") and is_card_file(path) for _, _, _, path in entries) >= HEAVY_PSDS)


# ---- revisions (the person pages: image changes after the upload) -------------------------------------------------
MASS_PASS = 20                                # a commit changing more card images than this is a mass pass (a template or token pass)


def commit_keys(row, people, by_login, row_of):
    """A commit's (parse_history row) credited names: who() of its author; a bot commit (BOT_AUTHOR) -> the row of each
    Edit-by login (row_of: login_rows()), else the login; [] without trailers."""
    _, _, name, email, _, _, editors = row
    if name.lower() == BOT_AUTHOR.lower():
        return list(dict.fromkeys(row_of(e) or e for e in editors))
    key = who(name, email, people, by_login)
    return [key] if key else []


PASS_GAP = 3600                               # s between one author's commits of one pass (a scripted pass in batches)


def pass_commits(commits, found):
    """{sha} of the commits of a pass: a run of one author's commits, each within PASS_GAP of the one before, whose card
    images (found: image_versions) change on more than MASS_PASS cards in all (a template, token or badge pass, alone or
    in batches). Maintenance for "updated" (set_updated)."""
    size = Counter(sha for vs in found.values() for (sha, *_), _ in vs)
    out, run = set(), []
    for sha, ts, author, *_ in reversed(commits):
        if run and (author != run[-1][2] or ts - run[-1][1] > PASS_GAP):
            if sum(size[c[0]] for c in run) > MASS_PASS:
                out.update(c[0] for c in run)
            run = []
        run.append((sha, ts, author))
    if sum(size[c[0]] for c in run) > MASS_PASS:
        out.update(c[0] for c in run)
    return out


def mass_passes(found):
    """{sha} of the commits in more than MASS_PASS cards' image versions."""
    size = Counter(sha for vs in found.values() for (sha, *_), _ in vs)
    return {sha for sha, n in size.items() if n > MASS_PASS}


def card_revisions(found, by_png, commits, people, by_login, row_of):
    """{card id: {credited name: image changes after its first upload}} (found: image_versions, newest first, so its last
    row is the upload): mass passes left out, credited by commit_keys(); every card id of the PNG gets the counts (a
    duplicate's are its original's)."""
    mass, rows, out = mass_passes(found), {c[0]: c for c in commits}, {}
    for png, vs in found.items():
        got = Counter(k for (sha, *_), _ in vs[:-1] if sha not in mass and sha in rows for k in commit_keys(rows[sha], people, by_login, row_of))
        if got:
            for e in by_png.get(png, ()):
                out[e["id"]] = dict(sorted(got.items(), key=lambda kv: (-kv[1], kv[0].lower())))
    return out


# ---- changelog (data/changelog.json, archive.json, edits.json: the Changes page's Changelog, Archive, Database edits)
# The card sync's events come from CARD_DATA_DIR's changelog/ (AutoCroissant docs/Campaigns/DATA_BUILD_ACTION.md §12.1);
# without it the tabs show no events. The publish batches and the archived cards: git history and db/'s old_stats.
CHANGELOG_DAYS = 180
EVENT_KINDS = {"new", "changed", "art", "reparse", "moved", "renamed", "archived", "restored", "edited", "authors", "restore",
               "baked", "bake-refused", "guard-png", "guard-fix"}   # AutoCroissant changelog.KINDS
EVENT_KEYS = ("seq", "at", "build", "by", "edit_by", "kind", "card", "title", "card_type", "stars", "path",
              "from_path", "fields", "verdict", "buffs", "nerfs", "renamed_to", "moved_to", "restored_from",
              "reason", "line", "pngs", "minor")    # what the tabs read; blob and the rest stay in db/
PUSH_KEYS = ("after", "before", "by", "at")
AUTHOR_PATHS = {AUTHORS_PATH, "MDW/Card Authors.txt"}   # before the 2026-10-20 move too
WEBSITE_SUBJECT = "Website edit"              # edit.js publish(): "Website edit: …" / "Website edits: n changes"
BATCH_LINES = 60                              # lines kept per edit batch (Card Authors.txt's first commit credited 813 cards); the rest is `more`
EDIT_EVENTS = ("edited", "authors")           # the Database edits tab's events (changes.js EDIT_KINDS)
STUB_KEYS = ("seq", "at", "build", "push")    # a push's minor events in changelog.json: one stub with these, in the first's place


def minor_split(events):
    """events (seq order) -> (each push's minor ones as one stub where the first was: STUB_KEYS and `minors`, the counts by
    kind; {stub seq: those events without STUB_KEYS}). A push is changelog.js pushGroups' group: consecutive events with one
    build, push and re-read flag."""
    out, minor, last, stub = [], {}, None, None
    for e in events:
        key = (e.get("build"), (e.get("push") or {}).get("after"), e.get("kind") == "reparse")
        if key != last:
            last, stub = key, None
        if not e.get("minor"):
            out.append(e)
            continue
        if stub is None:
            stub = {**{k: e[k] for k in STUB_KEYS if k in e}, "minors": {}}
            out.append(stub)
            minor[stub["seq"]] = []
        stub["minors"][e["kind"]] = stub["minors"].get(e["kind"], 0) + 1
        minor[stub["seq"]].append({k: v for k, v in e.items() if k not in STUB_KEYS})
    return out, minor


def changelog_files(changelog):
    """One file per Changes tab: changelog.json (every event, a push's minor ones as a stub: minor_split),
    changelog-minor.json (those, loaded when a fold opens), archive.json (the archived cards), edits.json (the edit
    events and batches); only changelog.json carries build facts (VOLATILE)"""
    head = {k: changelog[k] for k in ("days", "repo")}
    events, minor = minor_split(changelog["events"])
    return {"changelog.json": {**{k: v for k, v in changelog.items() if k not in ("archived", "edits")}, "events": events},
            "changelog-minor.json": minor,
            "archive.json": {"repo": changelog["repo"], "archived": changelog["archived"]},
            "edits.json": {**head, "events": [e for e in changelog["events"] if e.get("kind") in EDIT_EVENTS], "edits": changelog["edits"]}}


HEAD_ROWS = 100                               # a Changes tab's first screen: its newest pushes, at least this many events
HEAD_BATCHES = 5                              # and its newest edit batches when every edit event fits


def push_groups(events):
    """changelog.js pushGroups: the events in seq order, consecutive ones with one build, push and re-read flag together."""
    out, last = [], None
    for e in sorted(events, key=lambda e: e.get("seq") or 0):
        key = (e.get("build"), (e.get("push") or {}).get("after"), e.get("kind") == "reparse")
        if key != last:
            out.append([])
        out[-1].append(e)
        last = key
    return out


def group_at(group):
    """changelog.js whoOf's time: the push's, else its first event's (daysHtml draws newest first by it)."""
    push = group[0].get("push") or {}
    return (push["at"] if push.get("at") is not None else group[0].get("at")) or 0


def head_groups(groups, rows=HEAD_ROWS):
    """How many of the newest groups (seq order) a head file holds: at least `rows` events, none older than a group left
    out, so that its blocks are the whole file's first ones as changelog.js draws them (by time, then seq)."""
    older = [0]                               # older[s]: the newest time among groups[:s]
    for g in groups:
        older.append(max(older[-1], group_at(g)))
    oldest, count = float("inf"), 0
    for s in range(len(groups) - 1, -1, -1):
        oldest, count = min(oldest, group_at(groups[s])), count + len(groups[s])
        if count >= rows and oldest >= older[s]:
            return len(groups) - s
    return len(groups)


def changelog_counts(events, names=None):
    """changelog.js changelogParts' heading total and kind counts: a stub's minor events by kind, file renames (fileRename:
    moved within its own folder, or renamed from the name the card shows today, names: {id: name}) left out."""
    folder = lambda p: "/".join(str(p or "").split("/")[:-1])
    counts = {}
    for e in events:
        if e.get("kind") == "moved" and e.get("from_path") and folder(e["from_path"]) == folder(e.get("path")):
            continue
        now = (names or {}).get(e.get("renamedId"))
        if e.get("kind") == "renamed" and e.get("renamed_to") and now and (e.get("card") or e.get("title")) == now:
            continue
        for kind, n in (e["minors"].items() if e.get("minors") else [(e.get("kind"), 1)]):
            counts[kind] = counts.get(kind, 0) + n
    return sum(counts.values()), counts


def changelog_heads(files, names=None):
    """changelog-head.json, edits-head.json: a Changes tab's first screen, drawn at once (app.js renderChanges; the rest of
    the whole file's blocks are appended when it is in): its newest pushes (head_groups) with the whole file's heading
    counts (names: the cards' {id: name}, as app.js S.byId); edits: its newest batches too when every event fits."""
    C, E = files["changelog.json"], files["edits.json"]
    groups = push_groups(C["events"])
    total, counts = changelog_counts(C["events"], names)
    out = {"changelog-head.json": {**{k: v for k, v in C.items() if k != "events"}, "total": total, "counts": counts,
                                   "events": [e for g in groups[len(groups) - head_groups(groups):] for e in g]}}
    groups, batches = push_groups(E["events"]), E["edits"]["batches"]
    k, via = head_groups(groups), {}
    for b in batches:
        via[b.get("via")] = via.get(b.get("via"), 0) + 1
    out["edits-head.json"] = {**{k: v for k, v in E.items() if k not in ("events", "edits")},
                              "head": {"events": len(E["events"]), "batches": len(batches), "via": via},
                              "events": [e for g in groups[len(groups) - k:] for e in g],
                              "edits": {**E["edits"], "batches": batches[:HEAD_BATCHES] if k == len(groups) else []}}
    return out


def read_changelog(folder):
    """The card sync's events in seq order (db/changelog/YYYY-MM.jsonl, one per line), and its manifest's build facts;
    (None, None) without the folder. A bad line is skipped, one warning per file."""
    path = os.path.join(folder, "changelog")
    if not os.path.isdir(path):
        return None, None
    events = []
    for name in sorted(os.listdir(path)):
        if not re.fullmatch(r"\d{4}-\d{2}\.jsonl", name):
            continue
        bad = 0
        with open(os.path.join(path, name), encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if not line.strip():
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    e = None
                if isinstance(e, dict) and e.get("kind") in EVENT_KINDS and isinstance(e.get("seq"), int) \
                        and isinstance(e.get("at"), (int, float)) and isinstance(e.get("card", ""), str):
                    events.append(e)
                else:
                    bad += 1
        if bad:
            warn(f"{name}: {bad} changelog lines aren't events, skipped")
    manifest = None
    try:
        with open(os.path.join(folder, "manifest.json"), encoding="utf-8") as fh:
            m = json.load(fh)
        if isinstance(m, dict):
            manifest = {k: m.get(k) for k in ("built_at", "card_commit", "run") if isinstance(m.get(k), str)}
    except (OSError, ValueError) as e:
        log(f"changelog: no manifest ({e})")
    return sorted(events, key=lambda e: e["seq"]), manifest


def site_events(events, id_of, since):
    """The events since `since` as the tabs read them: EVENT_KEYS and the push, with the card's id (`id`, `renamedId`) when
    the site has the card."""
    out = []
    for e in events:
        if e["at"] < since:
            continue
        row = {k: e[k] for k in EVENT_KEYS if e.get(k) not in (None, "", [], {})}
        push = e.get("push")
        if isinstance(push, dict) and isinstance(push.get("after"), str):
            row["push"] = {k: push[k] for k in PUSH_KEYS if push.get(k) not in (None, "")}
        for key, out_key in (("card", "id"), ("renamed_to", "renamedId")):
            found = id_of(e.get(key))
            if found:
                row[out_key] = found
        out.append(row)
    return out


def edit_history():
    """Every commit that touched Card Edits.json or Card Authors.txt (parse_history's shape), newest first."""
    out = subprocess.run(["git", "-C", REPO, "-c", "core.quotePath=false", "log", "--raw", "--no-renames", "--no-abbrev",
                          f"--format={HISTORY_FORMAT}", "--", *sorted(EDIT_PATHS | AUTHOR_PATHS)], capture_output=True, text=True, check=True).stdout
    return parse_history(out)


def fetch_blobs(listed, timeout=None):
    """Fetches the blobs (listed: their shas, one a line) a blobless clone lacks, in one call: git's own lazy fetch is
    one each. Returns how many were missing."""
    git = ["git", "-C", REPO]
    check = subprocess.run(git + ["cat-file", "--batch-check"], input=listed, capture_output=True, text=True,
                           env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})
    missing = [line.split()[0] for line in check.stdout.splitlines() if line.endswith(" missing")]
    if missing:
        subprocess.run(git + ["-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "--no-tags", "--no-write-fetch-head",
                              "--recurse-submodules=no", "--filter=blob:none", "--stdin", "origin"],
                       input="".join(s + "\n" for s in missing), capture_output=True, text=True, timeout=timeout)
    return len(missing)


def cat_blobs(listed, lazy=True):
    """{blob sha: bytes} of the listed blobs (shas, one a line) the history repo has; lazy=False: none fetched one by one."""
    out = subprocess.run(["git", "-C", REPO, "cat-file", "--batch"], input=listed.encode(), capture_output=True,
                         env=None if lazy else {**os.environ, "GIT_NO_LAZY_FETCH": "1"}).stdout
    blobs, i = {}, 0
    while i < len(out):
        end = out.index(b"\n", i)
        head = out[i:end].decode().split()
        if len(head) < 3 or head[1] == "missing":
            i = end + 1
            continue
        size = int(head[2])
        blobs[head[0]] = out[end + 1:end + 1 + size]
        i = end + 2 + size
    return blobs


def read_blobs(shas):
    """{blob sha: text} from the history repo. In a blobless clone the missing ones come in one fetch, not one each."""
    shas = sorted({s for s in shas if s and s.strip("0")})
    if not shas:
        return {}
    listed = "".join(s + "\n" for s in shas)
    fetch_blobs(listed)                           # on failure cat-file fetches what is left
    return {sha: data.decode("utf-8", "replace") for sha, data in cat_blobs(listed).items()}


def edits_entries(text):
    """Card Edits.json text -> {card_key: (name as written, {field: value}, (_by, _at))}; {} for anything but its shape.
    The pipeline's verdicts and stamps are not edits."""
    try:
        cards = json.loads(text).get("cards") if text else None
    except (ValueError, AttributeError):
        return {}
    if not isinstance(cards, dict):
        return {}
    return {card_key(name): (name, fold_art({f: v for f, v in fields.items() if not f.startswith("_") and f != "parts"}), (fields.get("_by"), fields.get("_at")))
            for name, fields in cards.items() if isinstance(fields, dict)}   # art folded: an older string reads as its list


def edit_changes(before, after):
    """[(card_key, name, {field: [old, new]}, _by)] between two Card Edits.json texts, by name. _by is the new entry's
    when this change stamped it (a _by/_at pair no entry had before), else None: a commit that left the stamp alone, or
    moved it to a renamed key, isn't that editor's."""
    a, b = edits_entries(before), edits_entries(after)
    had = {stamp for _, _, stamp in a.values()}
    out = []
    for key in sorted(set(a) | set(b)):
        old, new = a.get(key, (None, {}, (None, None))), b.get(key, (None, {}, (None, None)))
        fields = {f: [old[1].get(f), new[1].get(f)] for f in sorted(set(old[1]) | set(new[1])) if old[1].get(f) != new[1].get(f)}
        if fields:
            out.append((key, new[0] or old[0], fields, new[2][0] if key in b and new[2] not in had else None))
    return out


def edit_batches(commits, people, by_login, id_of, name_of, since, row_of, fields_by=None, stamped=None):
    """
    The database edits, newest first: each commit since `since` that changed a Card Edits.json entry or a Card
    Authors.txt line (a website publish batch, a commit by hand). The bot's bakes (they write verdicts
    and delete the baked entries; the card sync's changed event shows the bake), a pure move and a change of the file's
    notes are none. A batch is credited to the stamps it wrote (_by), else its Edit-by trailers, else its author.

    Returns:
        {"batches": [{sha, at, via: website|git, by: [credited name], subject,
          cards: [{key, name, id?, fields: {field: [old, new]}}], authors: [{key, name, id?, from, to}],
          people: [[git name, from, to]], more?: lines past BATCH_LINES}]}
    fields_by: filled with {credited name: {field: lines}} over every line (BATCH_LINES doesn't cut it; a Card Authors.txt
    line is "author", but not in the commit that created the file: 813 imported credits); the bot left out. row_of:
    login_rows(). stamped: filled with {sha: [the _by logins of the stamps it wrote]} (contributions credits those).
    """
    def card(key, name):
        row = {"key": name or key, "name": name_of(name or key)}       # name: as written, when the site lacks the card
        found = id_of(name or key)
        if found:
            row["id"] = found
        return row

    def shown(by):
        """The credited name"""
        by = str(by or "")
        return row_of(by) or by

    def tally(names, fields):
        if fields_by is None:
            return
        for name in names:
            if name and name.lower() != BOT_AUTHOR.lower():
                mine = fields_by.setdefault(name, {})
                for f in fields:
                    mine[f] = mine.get(f, 0) + 1

    wanted = [c for c in commits if c[1] >= since]
    blobs = read_blobs([s for c in wanted for _, old, new, path in c[5] if path in EDIT_PATHS | AUTHOR_PATHS for s in (old, new)])
    text = lambda sha: blobs.get(sha, "") if sha and sha.strip("0") else ""
    out = []
    for sha, ts, name, email, subject, entries, editors in wanted:
        if name.lower() == BOT_AUTHOR.lower():
            continue                              # a bake's verdicts
        before = {"e": "", "a": ""}
        after = {"e": "", "a": ""}
        for status, old, new, path in entries:
            kind = "e" if path in EDIT_PATHS else "a" if path in AUTHOR_PATHS else None
            if kind and status in ("M", "D") and not before[kind]:
                before[kind] = text(old)
            if kind and status in ("M", "A") and not after[kind]:
                after[kind] = text(new)
        cards = edit_changes(before["e"], after["e"]) if before["e"] != after["e"] else []
        authors, people_changes = [], []
        if before["a"] != after["a"]:
            names, people_written = {}, {}
            (p0, c0), (p1, c1) = (authors_of(t, None, people_written, names) for t in (before["a"], after["a"]))
            git_name = {k.lower(): k for k in people_written}
            authors = [{**card(k, names.get(k)), "from": c0.get(k), "to": c1.get(k)} for k in sorted(set(c0) | set(c1)) if c0.get(k) != c1.get(k)]
            people_changes = [[git_name.get(k, k), p0.get(k), p1.get(k)] for k in sorted(set(p0) | set(p1)) if p0.get(k) != p1.get(k)]
        if not (cards or authors or people_changes):
            continue
        stamps = sorted({shown(by) for _, _, _, by in cards if by and str(by).lower() != BOT_AUTHOR.lower()}, key=str.lower)
        if stamps and stamped is not None:
            stamped[sha] = sorted({str(by) for _, _, _, by in cards if by and str(by).lower() != BOT_AUTHOR.lower()}, key=str.lower)
        named = {shown(e) for e in editors}
        by = stamps or sorted(named, key=str.lower) or [who(name, email, people, by_login)]
        tally(by, [f for _, _, fields, _ in cards for f in fields] + ["author"] * (len(authors) if before["a"] else 0))   # the file's creation: an import
        row = {"sha": sha, "at": ts, "subject": subject, "by": by,
               "via": "website" if subject.startswith(WEBSITE_SUBJECT) else "git",
               "cards": [{**card(key, written), "fields": fields} for key, written, fields, _ in cards[:BATCH_LINES]],
               "authors": authors[:max(0, BATCH_LINES - len(cards))], "people": people_changes[:max(0, BATCH_LINES - len(cards) - len(authors))]}
        more = len(cards) + len(authors) + len(people_changes) - len(row["cards"]) - len(row["authors"]) - len(row["people"])
        if more:
            row["more"] = more
        out.append(row)
    return {"batches": out}


ARCHIVED_PERSON = ("card", "title", "renamed_to", "renamedId", "moved_to", "at", "created")       # contributions.json people[].archived


def archived_cards(old_stats, id_of, stats=(), people=None, credited=None, author_of=None, created_of=None):
    """The cards whose PSD left the card repo: old_stats names whose last version carries the bot's `archived` tag
    {at, path, blob, commit, renamed_to?, moved_to?, author?, backfill?} (moved_to: the PSD moved into MDW, retired; changes.js archiveTag tells the tag from these), newest first. A name in stats is back, whatever its tag says (the
    bot clears it on its next save: card_models.stale_archives). author: a renamed card's Card Authors.txt
    line > the old name's (credited, by name, or by title when no live card has it) > the renamed card's (author_of: a card name ->
    its author) > the tag's > the last version's, through person(); created: a renamed card's is the card it became's
    (created_of: a card name -> its created; the renamed_to chain followed), else the last version's created date, else the
    Pacific day of its oldest version. A renamed row has no title: its old name (card) shows, as Discord's "renamed from"."""
    out = []
    for name, versions in old_stats.items():
        if name in stats:
            continue
        last = versions[len(versions) - 1]
        tag = getattr(last, "archived", None)
        if not isinstance(tag, dict):
            continue
        title = getattr(last, "display_name", None) or name
        renamed = id_of(tag.get("renamed_to"))
        new = tag["renamed_to"] if renamed else None    # history stays with the card it became
        listed = (new and (credited or {}).get(card_key(new))) or (credited or {}).get(card_key(name)) \
            or (None if id_of(title) else (credited or {}).get(card_key(title))) or (new and author_of and author_of(new))   # a live card's title is its own
        made = getattr(last, "created", None)
        made = made.get("date") if isinstance(made, dict) else None
        if not made:
            dated = [analytics.when(v) for v in versions if isinstance(getattr(v, "timestamp", None), (int, float))]
            made = datetime.fromtimestamp(min(dated), analytics.ZONE).strftime("%Y-%m-%d") if dated else None
        row = {"card": name, "title": None if tag.get("renamed_to") else title, "card_type": getattr(last, "card_type", None),
               "stars": getattr(last, "stars", None), "at": tag.get("at"),
               "created": made, "author": person(people or {}, listed or tag.get("author") or getattr(last, "author", None)),
               "path": tag.get("path") or getattr(last, "path", None),
               "commit": tag.get("commit"), "renamed_to": tag.get("renamed_to"), "moved_to": tag.get("moved_to")}
        if renamed:
            row["renamedId"] = renamed
        out.append({k: v for k, v in row.items() if v not in (None, "")})
    to = {r["card"]: r["renamed_to"] for r in out if r.get("renamed_to")}
    for r in out:
        made = r["card"] in to and created_of and created_of(renamed_end(to, r["card"], id_of))
        if made:
            r["created"] = made                   # as the card's page says
    return sorted(out, key=lambda r: (-(r.get("at") or 0), r["card"].lower()))


def renamed_end(to, name, id_of):
    """name's renamed_to chain (to: {old name: new name}) followed to a card of today, else to its last name."""
    seen, end = {name}, to[name]
    while id_of(end) is None and end in to and end not in seen:
        seen.add(end)
        end = to[end]
    return end


def redirects(archived, used, id_of):
    """{old slug: card id} for the renamed cards (archived_cards' rows, renamed_to chains followed to a card of today)
    whose old c/<slug>/ no card has now: their share links keep working."""
    to = {r["card"]: r["renamed_to"] for r in archived if r.get("renamed_to")}
    out = {}
    for name in sorted(to):
        slug, target = slugify(name), id_of(renamed_end(to, name, id_of))
        if target and slug not in used and slug != target:
            out.setdefault(slug, target)
    return out


def redirect_page(target, site_url=""):
    """c/<old slug>/index.html: straight on to c/<target>/ (the address's #part kept), with a plain link."""
    url = f"{site_url}/c/{target}/" if site_url else f"../{target}/"
    href = html.escape(url)
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>Moved · {SITE_NAME}</title>\n'
            f'<meta name="robots" content="noindex"><link rel="canonical" href="{href}">\n'
            f'<meta http-equiv="refresh" content="0; url={href}">\n'
            f'<script>location.replace({json.dumps(url)} + location.search + location.hash)</script></head>\n'
            f'<body><p>This card has a new name: <a href="{href}">{href}</a></p></body></html>\n')


# ---- contributions (data/contributions.json: who made, edited and committed cards) ---------------------------
TITLES = (("cards", "Top card maker"), ("edits", "Top editor"), ("commits", "Top committer"))   # top count per column; ties share; same list in profile.js
OVERALL = "Top contributor"                   # the top total of the three columns; profile.js OVERALL
RECENT_COMMITS = 10
RECENT_BAL = 5                                # P1: the newest buffs and nerfs kept per person
PAGE_KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,60}$")       # a name that can be a u/<key>/ folder


def login_rows(commits, people, by_login):
    """A login -> its row, or None: credit(), else the name its noreply commits (not the bot's) credit most."""
    noreply = {}                                  # a noreply email's login -> {credited name: commits}
    for _, _, name, email, _, _, _ in commits:
        m = NOREPLY_RE.match(email or "")
        if m and name.lower() != BOT_AUTHOR.lower():
            c = noreply.setdefault(m.group(1).lower(), {})
            k = who(name, email, people, by_login)
            if k:
                c[k] = c.get(k, 0) + 1

    def row_of(login):
        c = noreply.get((login or "").lower())
        return credit(login, people, by_login) or (min(c, key=lambda n: (-c[n], n.lower())) if c else None)
    return row_of


def credit(key, people, by_login):
    """A git name or GitHub login -> the name the site credits: the author field of the profile with that login (the
    person's own statement), else [people]; None when neither knows it (case-insensitive, like person())."""
    p = by_login.get((key or "").lower())
    if p and p.get("author"):
        return p["author"]
    return people.get((key or "").lower())


def who(name, email, people, by_login):
    """A commit's author -> the credited name: credit() of the git name, else of the login in a GitHub noreply email,
    else the git name as written."""
    m = NOREPLY_RE.match(email or "")
    return credit(name, people, by_login) or (m and credit(m.group(1), people, by_login)) or name or ""


def is_card_file(path):
    """A card's PSD or PNG under the card folders (today's or a renamed spelling), not a template, marker or rulebook page."""
    return path.lower().endswith((".psd", ".png")) and path.startswith(CARD_FOLDERS + OLD_CARD_FOLDERS) \
        and not any(p in SKIP_PARTS or p in RULE_PARTS for p in path.split("/"))


def contributions(cards, people, profiles, edits, commits, balance=None, revisions=None, archived=(), fields_by=None, row_of=None, stamped=None):
    """{"since", "people": [{key, logins, github?, cards, edits, commits, first, recent, recentEdits,
    months, + person_extras' keys}], "site"?: {z}} by cards, then commits.
    cards: visible non-duplicate cards credited to the name. edits = publish batches: commits that changed Card Edits.json
    (a hand commit counts, a pure move doesn't), credited to the logins whose new _by stamps it wrote (stamped), else to
    its author; a git name nothing else credits whose commits stamped one person (a website publish carries the editor's
    GitHub name) is that person's, in logins too. commits: commits that added or changed a card PSD or PNG (a move, the same blob deleted and
    added, isn't a change), one however many files. The bot's own commits and stamps are left out, but a bake (a bot
    commit changing a card, with Edit-by trailers, one per card and editor) is one card commit of each editor it names,
    its recent entry counting their trailers as cards, never an edit (their batch already counted). A login is the row credit() names, else the row its noreply commits credit most, else its own (any
    case). logins: the names credited to the person (key, profile logins, [people] names, GitHub logins seen), each in
    one row.
    github: a GitHub login known to be theirs (their profile's, else the most used of the logins in their noreply commit
    emails, _by stamps and Edit-by trailers), never a git name. recent / recentEdits: the last card commits [ts, subject,
    n cards] and edit batches [ts, subject, sha]. months: [["YYYY-MM" Pacific, cards created (created, else fs), edits, commits]].
    balance: analytics.json; revisions: card_revisions(); archived: archived_cards(); fields_by: edit_batches' (person_extras);
    row_of: login_rows() (made here without); stamped: edit_batches'."""
    by_login = {p["login"].lower(): p for p in profiles}
    rec, seen_logins, spelled = {}, {}, {}
    row_of = row_of or login_rows(commits, people, by_login)
    stamped = stamped or {}
    taken = {n.lower() for n in [*people.values(), *(c.get("author") for c in cards), *(p.get("author") for p in profiles), BOT_AUTHOR] if n} | set(by_login)   # names already someone's
    wrote = {}                                    # a git name nothing credits -> {its stamps' row or login: (name, login)}
    for sha, _, name, email, *_ in commits:
        if name and name.lower() not in taken and who(name, email, people, by_login) == name:
            for login in stamped.get(sha, ()):
                wrote.setdefault(name.lower(), {}).setdefault((row_of(login) or login).lower(), (name, login))
    aka = {n: next(iter(v.values())) for n, v in wrote.items() if len(v) == 1}   # one person's: (name as written, login)

    def key_of(login):
        """A website or Edit-by login -> the credited name: row_of(), else the login as first spelled."""
        return row_of(login) or spelled.setdefault(login.lower(), login)

    def rec_of(key):
        return rec.setdefault(key, {"key": key, "cards": 0, "edits": 0, "commits": 0, "first": 0, "recent": [], "recentEdits": [], "months": {}})

    def seen(r, ts):
        r["first"] = min(r["first"] or ts, ts)

    def tally(r, ts, i):
        m = r["months"].setdefault(datetime.fromtimestamp(ts, analytics.ZONE).strftime("%Y-%m"), [0, 0, 0])   # Pacific, as the site's dates
        m[i] += 1

    def known(key, login):
        if login and LOGIN_RE.match(login):
            c = seen_logins.setdefault(key, {})
            c[login] = c.get(login, 0) + 1

    for c in cards:
        if c.get("author") and not c.get("dup") and not c.get("hidden"):
            r = rec_of(c["author"])
            r["cards"] += 1
            if c.get("created") or c.get("fs"):
                tally(r, created_ts(c), 0)
    for sha, ts, name, email, subject, entries, editors in commits:
        bot = name.lower() == BOT_AUTHOR.lower()
        key = who(name, email, people, by_login)
        if not bot and key == name and name.lower() in aka:
            key = key_of(aka[name.lower()][1])
        if not bot and (not key or key.lower() == BOT_AUTHOR.lower()):
            continue
        gone = {old for s, old, _, _ in entries if s == "D"}
        changed = lambda s, new: s == "M" or (s == "A" and new not in gone)       # not a blob moved from another path
        touched = {os.path.splitext(os.path.basename(p))[0].lower() for s, _, new, p in entries if changed(s, new) and is_card_file(p)}
        if bot:                               # a bake: the card commit of each editor named
            named = {}                        # row -> [login as first spelled, their cards: one trailer per card]
            for login in [e for e in editors if LOGIN_RE.match(e)] if touched else ():
                named.setdefault(key_of(login), [login, 0])[1] += 1      # one commit per row named
            for k, (login, n) in named.items():
                if k.lower() == BOT_AUTHOR.lower():
                    continue
                r = rec_of(k)
                known(k, login)
                seen(r, ts)
                r["commits"] += 1
                tally(r, ts, 2)
                if len(r["recent"]) < RECENT_COMMITS:
                    r["recent"].append([ts, subject, n])
            continue
        edited = any(p in EDIT_PATHS and changed(s, new) for s, _, new, p in entries)
        if not touched and not edited:
            continue
        logins = stamped.get(sha, ()) if edited else ()
        done = set()
        for login in logins:                  # the edit: the editors' whose stamps it wrote, one each
            k = key_of(login)
            if k in done or k.lower() == BOT_AUTHOR.lower():
                continue
            done.add(k)
            x = rec_of(k)
            known(k, login)
            seen(x, ts)
            x["edits"] += 1
            tally(x, ts, 1)
            if len(x["recentEdits"]) < RECENT_COMMITS:
                x["recentEdits"].append([ts, subject, sha])
        if not touched and logins:
            continue
        r = rec_of(key)
        m = NOREPLY_RE.match(email or "")
        known(key, m and m.group(1))
        seen(r, ts)
        if edited and not logins:
            r["edits"] += 1
            tally(r, ts, 1)
            if len(r["recentEdits"]) < RECENT_COMMITS:
                r["recentEdits"].append([ts, subject, sha])
        if touched:
            r["commits"] += 1
            tally(r, ts, 2)
            if len(r["recent"]) < RECENT_COMMITS:
                r["recent"].append([ts, subject, len(touched)])
    for _, meta in edits.values():                # website logins: one per batch stamp
        by = meta.get("_by")
        if by and by.lower() != BOT_AUTHOR.lower():
            known(key_of(by), by)
    joined = {n: key_of(login) for n, (_, login) in aka.items()}      # a git name aka -> its row
    out = []
    for r in rec.values():
        if not (r["cards"] or r["edits"] or r["commits"]):
            continue
        names = {r["key"]} | {p["login"] for p in profiles if p.get("author") == r["key"]} | {g for g, shown in PEOPLE_AS_WRITTEN.items() if shown == r["key"]} \
            | set(seen_logins.get(r["key"], ())) | {aka[n][0] for n, k in joined.items() if k == r["key"]}
        own_names = {n.lower(): n for n in sorted(names, reverse=True) if (row_of(n) or joined.get(n.lower()) or n) == r["key"]}   # a name credits one row
        r["logins"] = sorted(own_names.values(), key=str.lower)
        own = [n for n in r["logins"] if n.lower() in by_login and LOGIN_RE.match(n)]
        counted = seen_logins.get(r["key"], {})
        github = own[0] if own else min(counted, key=lambda n: (-counted[n], n.lower())) if counted else ""
        if github:
            r["github"] = github
        r["months"] = [[k, *v] for k, v in sorted(r["months"].items())]
        out.append(r)
    out.sort(key=lambda r: (-r["cards"], -r["commits"], -r["edits"], r["key"].lower()))
    res = {"since": min((r["first"] for r in out if r["first"]), default=0), "people": out}
    zs = [v["z_total"] for v in (balance or {}).get("cards", {}).values() if "z_total" in v]
    if zs:
        res["site"] = {"z": round(sum(zs) / len(zs), 2)}
    person_extras(out, cards, commits, {**people, **joined}, by_login, balance or {}, revisions, archived or (), fields_by or {}, row_of)
    return res


# ---- person stats (contributions.json people[]: the person page's Balance, Revisions, Archived cards) -------------------
def psd_commits_at(commits, people, by_login, row_of):
    """{committer time: [(credited names, {alnum PSD file names})]} of the commits that added or changed a PSD."""
    out = {}
    for row in commits:
        names = {alnum(os.path.splitext(os.path.basename(p))[0]) for s, _, _, p in row[5] if s != "D" and p.lower().endswith(".psd")}
        if names:
            out.setdefault(row[1], []).append((commit_keys(row, people, by_login, row_of), names))
    return out


def change_by(at_ts, card, row):
    """Who made an analytics change row (at_ts: psd_commits_at): the one commit at its second; with more, the one that
    touched a PSD of the card's file name. [] when it's still not one."""
    got = at_ts.get(row.get("ts"), [])
    if len(got) > 1:
        name = alnum(os.path.splitext(os.path.basename(card.get("psd") or ""))[0])
        got = [g for g in got if name in g[1]]
    return got[0][0] if len(got) == 1 else []


def person_extras(rows, cards, commits, people, by_login, balance, revisions, archived, fields_by, row_of):
    """Adds to each contributions row (key K; own cards: credited to K, not duplicates, not hidden) what it has of:
    power (P2) {n, z, top, bottom, dots [[id, z, top|bottom?]]}; bal (P1) {buff, nerf, madeBuff, madeNerf, swing? [id, delta, ts],
    recent [[id, buff|nerf, delta, ts]]}; revisions (P3, P12, P13) {self, others, top, theirs, most?, untouched, oldest?};
    rework (P11) {n, of, most?}; editFields (P21) [[field, n]]; archived (P17). NOTES.md §8."""
    A = balance.get("cards", {})
    vis = [c for c in cards if c.get("author") and not c.get("dup") and not c.get("hidden")]
    own = defaultdict(list)
    for c in vis:
        own[c["author"]].append(c)
    at_ts = psd_commits_at(commits, people, by_login, row_of)
    made = defaultdict(Counter)                   # K -> buffs and nerfs they made to others' cards
    for c in vis:
        for r in A.get(c["id"], {}).get("changes", ()):
            if r.get("bal") in ("buff", "nerf"):
                for k in change_by(at_ts, c, r):
                    if k != c["author"]:
                        made[k][r["bal"]] += 1
    theirs = defaultdict(Counter)                 # K -> {author: their revisions of the author's cards}
    for c in vis:
        for k, n in (revisions or {}).get(c["id"], {}).items():
            if k != c["author"]:
                theirs[k][c["author"]] += n
    top = lambda counts: [[k, n] for k, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:3]]
    for r in rows:
        K, mine = r["key"], own.get(r["key"], [])
        dots = sorted(([c["id"], A[c["id"]]["z_total"], *A[c["id"]].get("flags", ())[:1]] for c in mine if "z_total" in A.get(c["id"], {})),
                      key=lambda d: (d[1], d[0]))
        if dots:
            flags = Counter(f for c in mine for f in A.get(c["id"], {}).get("flags", ()))
            r["power"] = {"n": len(dots), "z": round(sum(d[1] for d in dots) / len(dots), 2), "top": flags["top"], "bottom": flags["bottom"], "dots": dots}
        bal = {"buff": 0, "nerf": 0, "madeBuff": made[K]["buff"], "madeNerf": made[K]["nerf"], "recent": []}
        moves, shifts = [], 0
        for c in mine:
            for row in A.get(c["id"], {}).get("changes", ()):
                if row.get("bal") == "shift":
                    shifts += 1
                elif row.get("bal") in ("buff", "nerf"):
                    bal[row["bal"]] += 1
                    old, new = row["stats"]
                    moves.append([c["id"], row["bal"], sum(new) - sum(old), row["ts"]])
        if moves:
            swing = max(moves, key=lambda m: (abs(m[2]), m[3]))
            bal["swing"] = [swing[0], swing[2], swing[3]]
            bal["recent"] = sorted(moves, key=lambda m: -m[3])[:RECENT_BAL]
        if dots or shifts or any(bal[k] for k in ("buff", "nerf", "madeBuff", "madeNerf")):
            r["bal"] = bal
        if revisions is not None:
            n = {c["id"]: sum(revisions.get(c["id"], {}).values()) for c in mine}
            by = Counter()
            for c in mine:
                by.update(revisions.get(c["id"], {}))
            rev = {"self": by.pop(K, 0), "others": sum(by.values()), "top": top(by), "theirs": top(theirs[K]),
                   "untouched": sum(1 for c in mine if not n[c["id"]])}
            most = min(mine, key=lambda c: (-n[c["id"]], c["name"].lower()), default=None)
            if most and n[most["id"]] >= 2:
                rev["most"] = [most["id"], n[most["id"]]]
            still = [c for c in mine if not n[c["id"]] and created_ts(c)]
            if still:
                rev["oldest"] = min(still, key=lambda c: (created_ts(c), c["name"].lower()))["id"]
            if mine or rev["theirs"]:
                r["revisions"] = rev
        reworks = {c["id"]: (sum(1 for row in A.get(c["id"], {}).get("changes", ()) if analytics.reworked(row)), c["name"].lower()) for c in mine}
        hit = [i for i, (k, _) in reworks.items() if k]
        if hit:
            r["rework"] = {"n": len(hit), "of": len(mine)}
            most = min(hit, key=lambda i: (-reworks[i][0], reworks[i][1]))
            if reworks[most][0] >= 2:
                r["rework"]["most"] = [most, reworks[most][0]]
        fields = Counter(fields_by.get(K, {}))
        if fields:
            r["editFields"] = [[f, n] for f, n in sorted(fields.items(), key=lambda kv: (-kv[1], kv[0]))]
        gone = [{k: a[k] for k in ARCHIVED_PERSON if k in a} for a in archived if a.get("author") == K]
        if gone:
            r["archived"] = gone


def titles_of(rows):
    """{key: [titles]}: OVERALL for the top total of TITLES' columns, then the top count in each column; ties share;
    nobody at 0. profile.js titlesOf is the same rule."""
    out = {r["key"]: [] for r in rows}
    best = max((sum(r[f] for f, _ in TITLES) for r in rows), default=0)
    for r in rows:
        if best and sum(r[f] for f, _ in TITLES) == best:
            out[r["key"]].append(OVERALL)
    for field, title in TITLES:
        top = max((r[field] for r in rows), default=0)
        for r in rows:
            if top and r[field] == top:
                out[r["key"]].append(title)
    return out


def people_count(rows, profiles):
    """The People table's row count, as profile.js peopleRows makes them: each contributor, plus each profile no
    contributor row takes (a row takes the first profile, by login, whose login is theirs or whose author is their key)."""
    taken, n = set(), len(rows)
    for p in sorted(profiles, key=lambda p: p["login"].lower()):
        r = next((r for r in rows if p["login"].lower() in {l.lower() for l in r["logins"]} or (p.get("author") and r["key"] == p["author"])), None)
        if r and r["key"] not in taken:
            taken.add(r["key"])
        else:
            n += 1
    return n


def contrib_text(r, titles, with_cards=True):
    """One link-preview line: "Top card maker · 237 cards · 4 edits · 57 card commits"."""
    n = lambda field, word: f"{r[field]} {word}{'' if r[field] == 1 else 's'}"
    parts = list(titles) + ([n("cards", "card")] if with_cards and r["cards"] else []) + ([n("edits", "edit")] if r["edits"] else []) \
        + ([n("commits", "card commit")] if r["commits"] else [])
    return " · ".join(parts)


def kind_of(c):
    """The card's kind as the site's filters group it: status effects together (app.js kindOf)."""
    return "status" if c.get("type") in ("buff", "debuff") else c.get("type")


def kind_word(kind, n):
    """The kind's word for n cards: 1 field card, 2 field cards."""
    return KIND_PLURAL.get(kind, kind) if n != 1 else KIND_PLURAL.get(kind, kind).rstrip("s")


def cards_text(key, cards):
    """One link-preview line for a person's cards: "120 items, 53 creatures, 32 field cards · mostly Hollow Knight, The
    Binding of Isaac" (the three biggest kinds and series); "" without cards. Counts as cardsBy() in profile.js."""
    own = [c for c in cards if key and c.get("author") == key and not c.get("dup") and not c.get("hidden")]
    if not own:
        return ""
    kinds, series = {}, {}
    for c in own:
        kinds[kind_of(c)] = kinds.get(kind_of(c), 0) + 1
        if c.get("series"):
            series[c["series"]] = series.get(c["series"], 0) + 1
    order = list(KIND_PLURAL)
    by_count = sorted(kinds.items(), key=lambda kv: (-kv[1], order.index(kv[0]) if kv[0] in order else len(order), kv[0]))
    line = ", ".join(f"{n} {kind_word(k, n)}" for k, n in by_count[:3])
    top = sorted(series.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:3]
    return line + (f" · mostly {', '.join(name for name, _ in top)}" if top else "")


def person_text(lines, cards_line="", limit=300):
    """A person's link-preview description: the lines, then the cards line last, whole series dropped from its "mostly"
    list (then the list itself) rather than cut mid-name when the cap is near."""
    head = "\n".join(filter(None, lines))
    while cards_line and len(head) + len(cards_line) + 1 > limit:
        kinds, _, mostly = cards_line.partition(" · mostly ")
        cards_line = f"{kinds} · mostly {mostly.rsplit(', ', 1)[0]}" if ", " in mostly else kinds if mostly else ""
    return clip("\n".join(filter(None, [head, cards_line])), limit)


# ---- ban list --------------------------------------------------------------------------------------
def parse_banlist(by_norm):
    path = os.path.join(REPO, BANLIST_PATH)
    if not os.path.exists(path):
        return {"notes": [], "groups": []}
    notes, groups, current = [], [], None
    for raw in open(path, encoding="utf-8", errors="replace").read().splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.endswith(":"):
            current = {"title": line.rstrip(":"), "entries": []}
            groups.append(current)
        elif current is None:
            notes.append(line)
        else:
            name, _, reason = line.partition(" - ")
            card = by_norm.get(alnum(name)) or by_norm.get(alnum(re.sub(r"\(.*?\)", "", name)))
            current["entries"].append({"name": name.strip(), "reason": reason.strip(), "id": card["id"] if card else None})
    return {"notes": notes, "groups": groups}


# ---- game.txt: the whole game as plain text (AutoCroissant docs/Future/GAME_TXT.md) ----------------
GAME_TXT = "game.txt"
GAME_KINDS = ("creature", "item", "field", "minion", "nme", "aux item", "buff", "debuff", "creatures")   # app.js KINDS order


def game_words(text, icons, at=None):
    """Icon tokens as words ([fire] -> fire, [fire:no] -> not fire); other [..] text prints as it is, as on the site.
    at: a list, set to each result character's index in text (None: an icon's word, a line break)."""
    text, out, last = text or "", [], 0
    for m in re.finditer(r"\[([^\[\]\n]{1,52})\]", text):
        base, _, v = m.group(1).partition(":")
        if norm(base) not in icons or (v and v.lower() not in VARIANT_IMAGES + ("no",)):
            continue
        out += [(ch, i) for i, ch in enumerate(text[last:m.start()], last)]
        out += [(ch, None) for ch in ("not " if v.lower() == "no" else "") + base.replace("_", " ")]
        last = m.end()
    out += [(ch, i) for i, ch in enumerate(text[last:], last)]
    flat = "".join(ch for ch, _ in out)
    lead, flat = len(flat) - len(flat.lstrip()), flat.strip()
    out, lines, k = out[lead:lead + len(flat)], [], 0
    for n, line in enumerate(flat.splitlines(keepends=True)):     # each line's end blanks dropped, joined by "\n"
        lines += [("\n", None)] * (n > 0) + out[k:k + len((line.splitlines() or [""])[0].rstrip())]
        k += len(line)
    if at is not None:
        at[:] = [i for _, i in lines]
    return "".join(ch for ch, _ in lines)


RULEBOOK = os.path.join(SITE, "rulebook")      # the rulebook's chapters (NN-slug.md), img/ and fonts/
RULE_FILE = re.compile(r"^(\d{2})-([a-z0-9]+(?:-[a-z0-9]+)*)\.md$")


OUTLINE_BANDS = 32                             # a transparent rulebook picture's outline: its opaque extent per band


def picture_outline(im):
    """A transparent picture's outline, for text to wrap to its edges (rulebook.js: a floated picture's shape-outside):
    its opaque extent (alpha past half) in OUTLINE_BANDS bands, down its right side and up its left, as polygon points
    in % ("98% 0%, 98% 3.1%, ..."); "" without transparency or when every band spans it."""
    if "A" not in im.getbands() and "transparency" not in im.info:
        return ""
    alpha, (w, h) = im.convert("RGBA").getchannel("A").point(lambda v: 255 if v > 127 else 0), im.size
    pct = lambda v, of: f"{round(v / of * 100, 1):g}%"
    right, left, full = [], [], True
    for b in range(OUTLINE_BANDS):
        y0, y1 = b * h // OUTLINE_BANDS, (b + 1) * h // OUTLINE_BANDS
        box = alpha.crop((0, y0, w, y1)).getbbox() if y1 > y0 else None
        if not box:
            continue
        full = full and box[0] <= w * 0.01 and box[2] >= w * 0.99
        right += [(pct(box[2], w), pct(y0, h)), (pct(box[2], w), pct(y1, h))]
        left[:0] = [(pct(box[0], w), pct(y1, h)), (pct(box[0], w), pct(y0, h))]
    if full or not right:
        return ""
    points = right + left
    kept = [q for i, q in enumerate(points)              # a point between two of its own x dropped: the same line
            if not (0 < i < len(points) - 1 and points[i - 1][0] == q[0] == points[i + 1][0])]
    return ", ".join(f"{x} {y}" for x, y in kept)


def rulebook_chapters(src=RULEBOOK):
    """The rulebook's chapters in file order, [{id, num, title, file, source}] (id: the slug after the number, so a
    renumbered chapter keeps its links), and its pictures, {file: [width, height, stamp]} (a transparent one's outline
    after them: picture_outline)."""
    chapters, ids = [], set()
    for name in sorted(os.listdir(src)) if os.path.isdir(src) else []:
        m = RULE_FILE.match(name)
        if not m:
            if name.endswith(".md") and name != "README.md":
                warn(f"rulebook: {name} is not named NN-slug.md: left out")
            continue
        with open(os.path.join(src, name), encoding="utf-8") as fh:
            text = fh.read().replace("\r\n", "\n")
        heads = [line[2:] for line in text.splitlines() if line.startswith("# ")]
        title = re.sub(r"\s*\{[^{}]*\}\s*$", "", heads[0]).strip() if heads else m.group(2).replace("-", " ").title()
        cid = m.group(2)
        if cid in ids:
            warn(f"rulebook: two chapters named {cid}: {name} is {cid}-{m.group(1)}")
            cid = f"{cid}-{m.group(1)}"
        ids.add(cid)
        chapters.append({"id": cid, "num": m.group(1), "title": title, "file": name, "source": text})
    images, folder = {}, os.path.join(src, "img")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        path = os.path.join(folder, name)
        try:
            with Image.open(path) as im:
                size, outline = im.size, picture_outline(im)
        except Exception as e:                # not a picture: not listed (and not copied)
            warn(f"rulebook: img/{name} is not a picture ({type(e).__name__})")
            continue
        with open(path, "rb") as fh:
            images[name] = [size[0], size[1], stamp_of(fh.read())] + ([outline] if outline else [])
    return chapters, images


COVER, COVER_SIZES = "cover.webp", {540: 60, 800: 55}   # the rulebook cover's copies: width -> AVIF quality


def cover_copies(images, src=RULEBOOK):
    """The rulebook cover's smaller AVIF copies for the book view, which shows it 260 px wide at most (style.css .rb-cover;
    the 1080 px file was the Rulebook tab's largest download): ([[width, file]], {file: bytes}), files under
    rulebook/img named by the source and the settings, cached in CACHE/cover (others pruned). The TTS pages keep the
    full file. No cover or a failure: none."""
    if COVER not in images:
        return [], {}
    cache_dir = os.path.join(CACHE, "cover")
    try:
        with open(os.path.join(src, "img", COVER), "rb") as fh:
            data = fh.read()
        os.makedirs(cache_dir, exist_ok=True)
        sizes, files, im = [], {}, None
        for w, q in sorted(COVER_SIZES.items()):
            if w >= images[COVER][0]:
                continue
            name = f"cover-{w}.{stamp_of(data + json.dumps([w, q, AVIF], sort_keys=True).encode())}.avif"
            path = os.path.join(cache_dir, name)
            if not os.path.exists(path):      # about 0.5 s each
                im = im or Image.open(io.BytesIO(data)).convert("RGB")
                im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(path + ".tmp", "AVIF", quality=q, icc_profile=None, **AVIF)
                os.replace(path + ".tmp", path)
            with open(path, "rb") as fh:
                files[name] = fh.read()
            sizes.append([w, name])
        for name in set(os.listdir(cache_dir)) - set(files):
            os.remove(os.path.join(cache_dir, name))
        return sizes, files
    except Exception as e:                    # never a failed build: the book view shows the full file
        warn(f"rulebook: no smaller cover ({type(e).__name__}: {e})")
        return [], {}


TAG_ROW = re.compile(r"^\|\s*\((-?[0-9A-Za-z/]{2,8}|[Pp])\)\s*\|\s*(.+?)\s*\|\s*$")


def printed_chapters(chapters):
    """The chapters the TTS PDF and game.txt hold: all but those titled {.web} (rulebook.js printed)."""
    return [c for c in chapters if not re.search(r"^# .*\{[^{}]*\.web\b[^{}]*\}\s*$", c["source"], re.M)]


def tag_meanings(chapters):
    """{tag: meaning} from the Timing Tags chapter's table rows ("| (OYT) | On your turn |"; "(XCD)" stands for a
    family): text.js setTagMeanings, the badges' tooltips everywhere on the site."""
    found = {}
    for c in chapters:
        if c["id"] == "timing-tags":
            for line in c["source"].splitlines():
                m = TAG_ROW.match(line.strip())
                if m and m.group(1).lower() != "tag":
                    found[m.group(1)] = rulebook_text(m.group(2))
    return found


def rulebook_text(source):
    """A chapter's words without markup (rulebook.js plainText): pictures and fences dropped (a fence's "Title" kept),
    card pictures and links as their names, list markers as typed."""
    out = []
    for line in str(source or "").replace("\r\n", "\n").split("\n"):
        t = line.strip()
        titled = re.match(r'^:{3,}\s*[a-z][\w-]*\s*["“](.*)["”]\s*(?:\{[^{}]*\})?$', t, re.I)   # ::: panel "Title"
        if titled and titled.group(1).strip():
            t = titled.group(1)
        elif re.match(r"^:{3,}", t) or re.match(r"^=+\s*page\s*=+$", t, re.I) or re.match(r"^(?:-{3,}|\*{3,})$", t) \
                or re.match(r"^\{[^}]*\}$", t) or re.match(r"^\|[\s|:-]+\|$", t) and "-" in t:
            continue
        t = re.sub(r"^#{1,3}\s+", "", t)
        t = re.sub(r"^>\s?", "", t)
        t = re.sub(r"^\[![\w-]+(?:\s+[\w-]+)*\]\s*", "", t)
        t = re.sub(r"\s*\{[^{}]*\}$", "", t) if not re.search(r"\]\{[^{}]*\}$", t) else t
        t = re.sub(r"!\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", r"\1", t)
        t = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", lambda m: m.group(2) or m.group(1), t)
        t = re.sub(r"!\[[^\]]*\]\([^)]*\)(?:\{[^}]*\})?", "", t)
        t = re.sub(r"\[([^\[\]]+)\]\{[^}]*\}", r"\1", t)
        t = re.sub(r"\[([^\[\]]+)\]\((?:https?:|#|mailto:)[^)]*\)", r"\1", t)
        t = re.sub(r"\*\*\*(.+?)\*\*\*", r"\1", t)
        t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
        t = re.sub(r"\*([^*\s](?:[^*]*[^*\s])?)\*", r"\1", t)
        t = re.sub(r"\\([\\*\[\]{}()!_`|])", r"\1", t)
        if t.startswith("|"):
            t = " | ".join(c.strip() for c in t.strip("|").split("|"))
        out.append(t.strip())
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def kind_label(kind, c):
    """'Item (heal, equip)': the kind, then an item's subtype and each other item type it prints (grid.js itemTypes)."""
    subs = [c["subtype"]] if c.get("subtype") else []
    if kind in ITEM_KINDS:
        subs += [k for k in dict.fromkeys(map(ICON_ITEM_TYPES.get, c.get("types") or [])) if k and k not in subs]
    return KIND_LABEL.get(kind, kind) + (f" ({', '.join(subs)})" if subs else "")


def game_text(cards, rules, banlist, icons):
    """game.txt: a header, the rulebook chapters in book order, the ban list, then every visible card by
    kind and series; a duplicate as its own card, its text only when it differs. Stats as printed (bars). ’ as '."""
    shown = [c for c in cards if not c.get("hidden")]
    by_id = {c["id"]: c for c in shown if c.get("id")}     # a hidden original: the duplicate keeps its text
    out = [f"{SITE_NAME}: every card and rulebook chapter as plain text.", f"{len(shown)} cards, {len(rules)} rulebook chapters."
           + (f" {SITE_URL}/" if SITE_URL else ""),
           "Card lines: name | kind | stars | types | HP DEF ATK SPD (one set per creature) | series, then on a duplicate"
           " | duplicate of its original. - is an empty field. The ability follows.", "", "# Rulebook", ""]
    for p in rules:
        out += [f"## {p['name']}", game_words(p.get("ability"), icons), ""]
    out += ["# Constructed ban list", *banlist["notes"], ""]
    for g in banlist["groups"]:
        out += [f"## {g['title']}", *(e["name"] + (f" - {e['reason']}" if e["reason"] else "") for e in g["entries"]), ""]
    order = {k: i for i, k in enumerate(GAME_KINDS)}
    for kind in sorted({c.get("type") or "unknown" for c in shown}, key=lambda k: (order.get(k, len(order)), k)):
        group = sorted((c for c in shown if (c.get("type") or "unknown") == kind),
                       key=lambda c: ((c.get("series") or "~").lower(), c["name"].lower()))
        plural = {**KIND_PLURAL, "buff": "buffs (status effects)", "debuff": "debuffs (status effects)"}.get(kind, kind)
        out += [f"# {plural[:1].upper() + plural[1:]} ({len(group)})", ""]
        for c in group:
            bars = [" ".join(f"{k.upper()} {s[k]}" for k in STAT_KEYS if s.get(k) is not None) for s in c.get("creatures") or [c]
                    if any(s.get(k) is not None for k in STAT_KEYS)]
            line = [c["name"], kind_label(kind, c), f"{c['stars']}★" if c.get("stars") is not None else "",
                    ", ".join(t.replace("_", " ") for t in c.get("types") or []), "; ".join(bars),
                    " / ".join(x for x in (c.get("series"), c.get("subseries")) if x)]
            orig = by_id.get(c.get("dup"))           # a duplicate: same text not repeated
            if orig:
                line.append(f"duplicate of {orig['name']}")
            text = c.get("ability") if not orig or c.get("ability") != orig.get("ability") else None
            out += [" | ".join(x or "-" for x in line), *([game_words(text, icons)] if text else []), ""]
    return "\n".join(out).replace("’", "'")


# ---- data/tts.json: the TTS save's card details (TTS/Global.lua fetches it on load: Card details, Find a card) -----
TTS_JSON = "tts.json"
TAG_FIXED = {"OYT": ("turn", "On your turn"), "AAT": ("any", "At any time"), "BOT": ("forced", "Beginning of turn (forced)"),
             "ENDT": ("forced", "End of turn (forced)"), "BOGT": ("forced", "Beginning of global turn (forced)"),
             "ENDGT": ("forced", "End of global turn (forced)"), "OFS": ("trigger", "On first summon"),
             "OS": ("trigger", "On summon"), "OD": ("trigger", "On death"), "WOF": ("trigger", "While on field"),
             "P": ("forced", "Perpetual: activates at (OS) and (BOGT), wears off at (ENDGT) and at (OS) before it activates again (forced)"),
             "Action": ("neutral", "Costs the creature's action")}           # text.js FIXED
TAG_CANON = {k.upper(): k for k in TAG_FIXED}
TAG_IN_TEXT = re.compile(r"\((-?[0-9A-Za-z/]{2,8}|[Pp])\)")                     # text.js TAG


def _badge_tags():
    """text.js BADGE_TAGS (build_stoogedings.badge_tags), upper case: n 1-20 or X, a/b with a from -9 up to b, the
    first -1 to 9 with any b to 9; the old system 1-9 or X."""
    old, counts, firsts = [*map(str, range(1, 10)), "X"], [*map(str, range(1, 21)), "X"], [*map(str, range(-9, 21)), "X"]
    out = {t.upper() for t in TAG_FIXED} | {f"{n}{k}" for n in counts for k in ("CD", "GCD", "U", "PG")}
    for cd in ("CD", "GCD"):
        out |= {f"{a}/{b}{cd}" for a in ["-1", *map(str, range(10)), "X"] for b in old}
        out |= {f"{a}/{b}{cd}" for b in counts for a in firsts if "X" in (a, b) or int(a) <= int(b)}
    return out | {t for n in old for t in (f"{n}PT", f"E{n}T", f"FTE{n}T", f"{n}PGT", f"E{n}GT")}


BADGE_TAGS = _badge_tags()
BADGE_FONT = "rulebook/fonts/roboto-black.woff2"   # style.css's @font-face "Roboto" url from the site root, no ?v=
COST_RE = re.compile(r"(?<![\w.])\(((?:\d{1,2}(?:\.5)?|[Xx]) (?:points?|bricks?|SP|star points?|souls?|counters?))\)", re.I)   # text.js COST


def has_badges(text):
    """Whether card text draws a badge (text.js: a timing tag or a cost in parentheses): its page preloads BADGE_FONT."""
    return bool(COST_RE.search(text)) or any(tag_info(t, {}) for t in re.findall(r"\((-?[0-9A-Za-z/]{2,8}|[Pp])\)", text))


def _count(n, one):
    return f"{n} {one if n in ('1', '-1') else one + 's'}"


def _tag_base(tag):
    """text.js tagMeaning: (group, meaning, old) or None."""
    if tag in TAG_FIXED:
        return (*TAG_FIXED[tag], False)
    if tag.upper() not in BADGE_TAGS and tag.upper() not in ("Y/XCD", "Y/XGCD"):   # + the chapter's family rows
        return None
    times = lambda n: "X times" if n == "X" else "once" if n == "1" else f"{n} times"
    rules = ((r"(\d+|X)CD", lambda m: ("turn", f"Cooldown: {_count(m[1], 'turn')}", False)),
             (r"(\d+|X)GCD", lambda m: ("any", f"Global cooldown: {_count(m[1], 'global turn')}", False)),
             (r"(-?\d+|X|Y)/(\d+|X)CD", lambda m: ("turn", f"Cooldown: starts with {m[1]} of {_count(m[2], 'turn')} of charge", False)),
             (r"(-?\d+|X|Y)/(\d+|X)GCD", lambda m: ("any", f"Global cooldown: starts with {m[1]} of {_count(m[2], 'turn')} of charge", False)),
             (r"(\d+|X)U", lambda m: ("trigger", _count(m[1], "use"), False)),
             (r"(\d+|X)PG", lambda m: ("trigger", f"Can only be activated {times(m[1])} per game", False)),
             (r"([1-9X])PGT", lambda m: ("any", f"Old system: usable {times(m[1])} per global turn (at any time)", True)),
             (r"([1-9X])PT", lambda m: ("turn", f"Old system: usable {times(m[1])} per turn (on your turn)", True)),
             (r"FTE([1-9X])T", lambda m: ("turn", f"Old system: every {m[1]} turns, starting on your 1st turn (multi-turn)", True)),
             (r"E([1-9X])GT", lambda m: ("any", f"Old system: every {m[1]} global turns (at any time, multi-turn)", True)),
             (r"E([1-9X])T", lambda m: ("turn", f"Old system: every {m[1]} turns, starting on turn {m[1]} (multi-turn)", True)))
    for pattern, make in rules:
        if m := re.fullmatch(pattern, tag):
            return make(m)
    return None


def tag_info(typed, table):
    """text.js tagInfo: (tag, group, meaning) or None; table: tag_meanings' {tag: meaning}, whose own line (or its X
    family's: "XCD" for (3CD), "turn(s)" agreeing) wins."""
    tag = TAG_CANON.get(typed.upper(), typed.upper())
    base = _tag_base(tag)
    if not base:
        return None
    table = {TAG_CANON.get(k.upper(), k.upper()): v for k, v in table.items()}
    own = table.get(tag, "")
    m = re.match(r"(-?[0-9]+)(?!/)", re.sub(r"^(E|FTE)(?=\d)", "", tag))
    if not own and m and "/" not in tag and (text := table.get(tag.replace(m[1], "X", 1))):
        own = re.sub(r"\b(-?\d+) (\w+)\(s\)", lambda k: f"{k[1]} {k[2] if k[1] in ('1', '-1') else k[2] + 's'}",
                     re.sub(r"\bX\b", m[1], text))
    if own and base[2] and not own.lower().startswith("old system"):
        own = f"Old system: {own}"
    return tag, base[0], own or base[1]


def section_words(lines, i, own=False):
    """The words under a chapter's heading at line i, up to the next heading or page; own: up to a rule or the end of the
    fence it stands in too."""
    end, depth = next((k for k in range(i + 1, len(lines)) if re.match(r"^#{1,3}\s|^=+\s*page\s*=+$", lines[k].strip(), re.I)), len(lines)), 0
    for k in range(i + 1, end) if own else ():
        fence = re.match(r"^:{3,}\s*(\w?)", lines[k].strip())
        depth += (1 if fence[1] else -1) if fence else 0
        if depth < 0 or not depth and re.match(r"^(?:-{3,}|\*{3,})$", lines[k].strip()):
            end = k
            break
    return re.sub(r"\n{2,}", "\n", rulebook_text("\n".join(lines[i + 1:end])).strip())


def type_meanings(chapters, icons):
    """{type token (norm): {"n": name, "x": text, "c": chapter id}} from the chapters: a heading naming its icon
    ("## FIRE {icon=fire}", "## [food] HEALING": its section to the next heading or page), a "[token]:text" line, or a
    line ending in tokens ("... creature. [buff] [debuff]"). Icons only; the first one found wins; secret text and
    "(See: ...)" left out."""
    found = {}

    def put(token, name, text, cid):
        text = game_words(re.sub(r"\s*\(See:[^)]*\)", "", text), icons).strip()
        if norm(token) in icons and norm(token) not in found and text:
            found[norm(token)] = {"n": name, "x": text, "c": cid}
    for c in chapters:
        lines = re.sub(r"\s*\[[^\[\]]*\]\{\.secret\}", "", c["source"].replace("\r\n", "\n")).split("\n")
        for i, line in enumerate(lines):
            t = line.strip()
            if h := re.match(r"^#{2,3}\s+(.+)$", t):
                tokens = re.findall(r"\{icon=([\w ]+)\}", h[1]) + re.findall(r"\[([\w ]+)\]", h[1])
                name = re.sub(r"\s+", " ", re.sub(r"\{[^}]*\}|\[[^\]]*\]", "", h[1])).strip().title()
                if tokens and name:
                    text = section_words(lines, i)
                    for token in tokens:
                        put(token, name, text, c["id"])
            elif m := re.match(r"^\[([\w ]+)\]\s*:\s*(.+)$", t):
                put(m[1], m[1].replace("_", " ").title(), rulebook_text(m[2]), c["id"])
            elif m := re.match(r"^(.*[.!?:])\s*((?:\[[\w ]+\]\s*)+)$", t):
                for token in re.findall(r"\[([\w ]+)\]", m[2]):
                    put(token, token.replace("_", " ").title(), rulebook_text(m[1]), c["id"])
    return found


# ---- the terms index (site/Terms.json; terms.js, termspage.js): words explained on hover on the site and in TTS ----
TERM_MAX, TERM_TEXT, TERM_ALSO = 40, 600, 8               # terms.js TERM_MAX, TEXT_MAX, ALSO_MAX
_CAPS = re.compile(r"[^a-z]*[A-Z][^a-z]*")


def clip_text(text):
    """terms.js clipText: at most TERM_TEXT characters, cut after a sentence."""
    if len(text) <= TERM_TEXT:
        return text
    at = max(text.rfind(s, 0, TERM_TEXT) for s in (". ", ".\n"))
    return text[:at + 1] if at > 0 else text[:TERM_TEXT]


def book_section(chapters, see):
    """The words of a rulebook section by its link ("damage-types/overkill": rulebook.js slugify), up to its first rule;
    "" when the book has none."""
    cid, _, section = str(see).partition("/")
    for c in chapters:
        lines = c["source"].split("\n") if c["id"] == cid and section else []
        for i, line in enumerate(lines):
            if (h := re.match(r"^#{2,3}\s+(.+)$", line.strip())) and slugify(rulebook_text(re.sub(r"\{[^{}]*\}|\[[^\[\]]*\](?![({])", "", h[1])).replace("'", "").replace("\u2019", "")) == section:
                return clip_text(re.sub(r"\s*\(See:[^)]*\)", "", section_words(lines, i, own=True)))
    return ""


def read_terms(chapters):
    """cards.json `terms`: {name: {"x": its definition (the entry's text, else its rulebook section's words), "text" or "see",
    "also", "by"}}, A-Z. A bad entry is left out and a section the book no longer has shows no hover, each with a warning."""
    path = os.path.join(REPO, TERMS_PATH)
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            entries = json.load(fh)["terms"].items()
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        warn(f"{TERMS_PATH}: not readable ({type(error).__name__}), so no terms")
        return {}
    good, out = lambda v, n: isinstance(v, str) and 0 < len(v.strip()) <= n, {}
    for name, t in sorted(entries, key=lambda e: e[0].lower()):
        t = {k: v for k, v in t.items() if v} if isinstance(t, dict) else {}
        also = t.get("also", [])
        if not good(name, TERM_MAX) or not (good(t.get("text"), TERM_TEXT) or "text" not in t and good(t.get("see"), 200)) \
                or not isinstance(also, list) or len(also) > TERM_ALSO or not all(good(a, TERM_MAX) for a in also):
            warn(f"{TERMS_PATH}: {str(name)[:60]!r} is not a term with a text or a section: left out")
            continue
        words = t.get("text") or book_section(chapters, t["see"])
        if not words:
            warn(f"{TERMS_PATH}: {name}: the rulebook has no section {t['see']}: no hover")
        out[name] = {"x": words, **{k: t[k] for k in ("text", "see", "also", "by") if k in t}}
    return out


def term_index(terms):
    """terms.js termIndex: (pattern, {folded word: (term, the exact capitals it needs or "")}), or None."""
    found, fold = {}, lambda s: re.sub(r"[\s-]+", " ", s.lower()).strip()
    for name, t in terms.items():
        for w in [name, *t.get("also", [])] if t["x"] else ():
            caps = bool(_CAPS.fullmatch(w))
            for f in [w] if caps or not re.search(r"[a-rt-z]$", w, re.I) else [w, w + "s"]:
                if fold(f):
                    found.setdefault(fold(f), (name, w if caps else ""))
    if not found:
        return None
    words = "|".join(r"(?:[^\S\n]+|-)".join(map(re.escape, k.split(" "))) for k in sorted(found, key=lambda k: (-len(k), k)))
    return re.compile(rf"(?<![A-Za-z0-9_'\u2019])(?:{words})(?![A-Za-z0-9_])", re.I), found, fold


def term_spans(text, index):
    """terms.js termSpans: [(start, end, term)] in text, in order."""
    if not index:
        return []
    pattern, found, fold = index
    hits = ((m, found.get(fold(m[0]))) for m in pattern.finditer(text or ""))   # none: re.I matches a dotless i that lower() keeps
    return [(*m.span(), t[0]) for m, t in hits if t and (not t[1] or t[1] == m[0])]


def tts_terms(text, index, icons, links, typed=None):
    """tts.json `w`: where Global.lua gives an ability's terms their hover, each term once, [piece, term] in order, a piece the nth find
    of its text after the last one when [piece, term, n] (as tts_words'). None in an icon's word, a timing tag or a card's
    name, as on the site, nor in a type's word Global.lua explains itself (typed, its typeWordList: "offensive minion")."""
    drawn = lambda m: m[1] is None or tag_info(m[1], {})
    flat = re.sub(r"\[[^\[\]\n]{1,52}\]|" + TAG_IN_TEXT.pattern, lambda m: "\0" * len(m[0]) if drawn(m) else m[0], text or "")
    spans = [s for s in term_spans(flat, index) if all(b <= s[0] or s[1] <= a for a, b, _ in links(text, spans=True))]
    at, pieces, after, told = [], [], 0, set()
    shown = game_words(text, icons, at) if spans else ""
    place = {j: i for i, j in enumerate(at) if j is not None}
    for a, b, name in spans:
        if name in told or a not in place or b - 1 not in place \
                or typed and any(m.start() <= place[b - 1] and place[a] < m.end() for m in typed.finditer(shown)):
            continue
        told.add(name)
        start, piece = place[a], shown[place[a]:place[b - 1] + 1]
        n, j = 1, shown.find(piece, after)
        while j != start:
            n, j = n + 1, shown.find(piece, j + 1)
        pieces.append([piece, name] + [n] * (n > 1))
        after = start + len(piece)
    return pieces


_STATUS_VERB = re.compile(r"\b(?:inflict|cleanse|stacks? of)(?:[^\S\n]+[\dX]+T[\dX]+(?:\([^)\n]*\))?)?[^\S\n]+$", re.I)
NAME_VERB = {"buff": _STATUS_VERB, "debuff": _STATUS_VERB,                                         # text.js VERB
             "minion": re.compile(r"\b(?:summon|resummon|revive)(?:[^\S\n]+(?:a|an|the|\d+))?[^\S\n]+$", re.I)}


def fold_name(s):
    """text.js makeRenderer's fold: a card name for comparing (any case, either apostrophe, blanks as one)."""
    return re.sub(r"\s+", " ", str(s or "").strip().lower().replace("‘", "'").replace("’", "'"))


def name_links(cards, icons, tag_table):
    """text.js makeRenderer's card links, for the build: links(text) -> the cards the text names, as the site links them
    ("summon a silithid": a lowercase one-word name after its verb; its own name too); spans: [(start, end, card)]."""
    one_word = lambda s: not re.search(r"\s", str(s or "").strip())
    by_name = {}

    def add(n, c):
        if len(k := fold_name(n)) >= 3:
            by_name.setdefault(k, c)
    for c in cards:
        add(c["name"], c)
    for c in cards:
        if not one_word(c.get("key")) or one_word(c["name"]):
            add(c.get("key"), c)
    for c in cards:
        add(re.sub(r"[!?.]+$", "", c["name"].strip()), c)
    for c in cards:
        if not one_word(c["name"]) and re.search(r"[^siu]s$", c["name"].strip(), re.I):
            add(c["name"].strip()[:-1], c)
    if not by_name:
        return lambda text, spans=False: []
    pat = lambda k: re.escape(k).replace("'", "['‘’]").replace(r"\ ", "[ \t]+")
    names = re.compile(r"(?<![\w'‘’])(" + "|".join(pat(k) for k in sorted(by_name, key=len, reverse=True)) + r")"
                       r"((?:['‘’]s|(?<=s)['‘’]|e?s)(?![\w'‘’]))?(?![\w'‘’])", re.I)

    def piece(m):
        if m[1] is None:
            return bool(tag_info(m[2], tag_table))
        base, colon, v = m[1].partition(":")
        return norm(base) in icons and (not colon or v.lower() in VARIANT_IMAGES + ("no",))

    def is_ref(m, text, card):
        t, spelt = m[1], [card["name"].strip(), str(card.get("key") or "").strip()]
        if t == t.upper() and t != t.lower() and t not in spelt:       # a heading ("PANDA")
            return False
        if re.search(r"\s", t):
            return True
        after, before = text[m.end():], text[:m.start()]
        if after[:1] == ":" or re.match(r"[^\S\n]+(?:\d|X\b)", after):  # a label or a verb ("Heal 2 HP")
            return False
        if not (t in spelt and not m[2]) and not t[0].isupper():
            return bool((verb := NAME_VERB.get(card.get("type"))) and verb.search(before))
        return not (re.search(r"(?:^|[\n.!?:)])[^\S\n]*$", before)
                    and re.match(r"[^\S\n]+(?:to|the|a|an|your|its|all|any|each|it|this|that)\b", after))

    def links(text, spans=False):
        flat = spaced = text or ""
        for m in re.finditer(r"\[([^\[\]\n]{1,52})\]|" + TAG_IN_TEXT.pattern, flat):
            if piece(m):
                i, n = m.start(), len(m[0])
                flat, spaced = flat[:i] + "\0" * n + flat[i + n:], spaced[:i] + " " * n + spaced[i + n:]
        out = []
        for m in names.finditer(flat):
            card = by_name[fold_name(m[1])]
            if is_ref(m, spaced, card):
                out.append((*m.span(), card) if spans else card)
        return out
    return links


RULE_WORDS = (("damage-types", r"piercing|true (?:damage|dmg)|life ?steal|shockwave|overkill|counter (?:damage|dmg)|cdmg"),   # a card's text -> a chapter
              ("negation", r"negat(?:e|es|ed|ing|ions?)"), ("reactions", r"react(?:s|ions?|ive|ively)?"), ("shops", r"shops?"),
              ("minions", r"minions?"), ("death", r"reviv(?:e[sd]?|ing|al)|graveyard|resurrect(?:s|ed|ing)?"),   # not "summon": "On first summon"
              ("attacking", r"combo (?:damage|dmg|attack(?:s|ed|ing)?)|sneak attacks?|multi-?hit|redirect(?:s|ed|ing|ions?)?"),
              ("the-field", r"(?:primary|secondary) field|(?-i:PF|SF)"))
KIND_RULES = (("field", "field-cards"), ("nme", "shops"))   # types the rulebook gives no meaning -> their chapter


def tts_details(cards, chapters, icons, tag_table, palette=None, terms=None):
    """data/tts.json for the TTS save's script, cards keyed by their PNG's path (the save's card links): name, kind,
    stars, stats, ability (icons as words), types, timing tags, the status effects the ability names and the other cards
    it names (m: their paths, exact names) and the chapters its words point to (r: damage types, negation, reactions,
    shops, minions (a minion card it names too), death, attacking, the field; none its types reach; a [field] card's
    Field Cards, an [nme] card's Shops first), its aliases not part of its name (al: Find a
    card's words), its series (se: its 1-based place in series, each the series then its subseries where that differs:
    Find a card's words too) and its ability's word colours (ac: tts_words, palette: text_palette's, the site's); with
    the types', tags' and statuses' meanings (a status's path: p, its colour: c, the rule its Card details line shows,
    its words' colours too (xc), and on hover: x), a type's own colour (ic: its icon's in dist, icon_ink, or TYPE_INK's,
    in tts_seen's shade), the terms (read_terms'; a card's places: w, tts_terms), what a rulebook search takes as one
    (spellings: term_index's words), the section each stands on (sections: its chapter, its heading's words) and the
    chapters (their numbers find the PDF's pages). Hidden cards left out."""
    shown = [c for c in cards if not c.get("hidden")]
    palette = palette or text_palette(cards)
    marks = status_patterns(palette["statuses"])
    types, statuses = type_meanings(chapters, icons), {}
    for k, t in types.items():
        if (f := icons[k].get("file")) and os.path.isfile(path := os.path.join(DIST, f)) and (ink := tts_seen(TYPE_INK.get(k) or icon_ink(path))):
            t["ic"] = ink
    links = name_links(shown, icons, tag_table)       # the cards a text names, as the site links them
    terms = {n: t for n, t in (terms or {}).items() if t["x"]}
    index = term_index(terms)
    typed = {w for k, t in types.items() if t["c"] in ("creature-types", "minions") for w in (k, t["n"].lower())}
    typed = re.compile(rf"(?<![A-Za-z])(?:{'|'.join(map(re.escape, sorted(typed, key=len, reverse=True)))})(?![A-Za-z])") if typed else None
    for c in shown:
        if c.get("type") in ("buff", "debuff") and c.get("ability") and not c.get("dup"):
            colour, words = tts_seen(palette["statuses"].get(c["name"])), tts_words(c["ability"], palette, icons, marks, links)
            statuses.setdefault(c["name"], {"x": game_words(c["ability"], icons), "k": c["type"], **({"p": c["png"]} if c.get("png") else {}),
                                            **({"c": colour} if colour else {}), **({"xc": words} if words else {})})
    named = re.compile(r"(?<![\w'’])(" + "|".join(re.escape(n) for n in sorted(statuses, key=len, reverse=True)) + r")(?![\w'’])", re.I) \
        if statuses else None
    lower = {n.lower(): n for n in statuses}
    originals = {c["id"]: c for c in shown if c.get("id")}   # a duplicate -> its original
    out_cards, used_tags = {}, {}
    ids = {c["id"] for c in chapters}
    rule_words = [(cid, re.compile(rf"\b(?:{words})\b", re.I)) for cid, words in RULE_WORDS if cid in ids]
    kinds = {t: cid for t, cid in KIND_RULES if cid in ids}
    series_of = lambda c: " ".join(dict.fromkeys(filter(None, (c.get("series"), c.get("subseries")))))
    count = Counter(s for c in shown if c.get("png") and (s := series_of(c)))
    series = sorted(count, key=lambda s: (-count[s], s))   # most cards first: short numbers
    place = {s: i for i, s in enumerate(series, 1)}   # 1-based, as Lua's lists
    for c in shown:
        if not c.get("png"):
            continue
        text = c.get("ability") or ""
        tags = []
        for m in TAG_IN_TEXT.finditer(text):
            info = tag_info(m[1], tag_table)
            if info and info[0] not in tags:
                tags.append(info[0])
                used_tags[info[0]] = {"g": info[1], "m": info[2]}
        hits = [] if not named else [lower[m[1].lower()] for m in named.finditer(text)]
        refs = [(q, originals.get(q["dup"], q) if q.get("dup") else q) for q in links(text)]   # itself too (owner 10-30)
        named_cards = [o.get("png") for q, o in refs if q["name"] not in statuses]
        named_cards = [q for q in named_cards if q]
        mentioned = [q for i, q in enumerate(named_cards) if q not in named_cards[:i]][:6]
        bars = [" ".join(f"{k.upper()} {s[k]}" for k in STAT_KEYS if s.get(k) is not None) for s in c.get("creatures") or [c]
                if any(s.get(k) is not None for k in STAT_KEYS)]
        try:
            colours = tts_words(text, palette, icons, marks, links)
        except Exception as error:                # an odd card never fails the build
            warn(f"{c['png']}: no TTS colours ({type(error).__name__}: {error})")
            colours = []
        said = tts_terms(text, index, icons, links, typed) if index else []
        own = {(types.get(t) or {}).get("c") for t in map(norm, c.get("types") or [])}   # its types' chapters
        name = str(c["name"]).lower()
        aliases = {a.lower(): a for a in (c.get("aliases") or []) + (c.get("webAliases") or []) + (c.get("was") or []) if a.strip() and a.lower() not in name}
        out_cards[c["png"]] = {k: v for k, v in {
            "n": c["name"], "k": kind_label(c.get("type") or "", c),
            "st": c.get("stars"), "s": "; ".join(bars) or None, "a": game_words(text, icons) or None,
            "t": [norm(t) for t in c.get("types") or []] or None, "g": tags or None,
            "x": [n for i, n in enumerate(hits) if n not in hits[:i]] or None, "m": mentioned or None,
            "r": list(dict.fromkeys([kinds[t] for t in map(norm, c.get("types") or []) if t in kinds] +
                                    [cid for cid, words in rule_words if cid not in own and (words.search(text) or
                                     cid == "minions" and any(o.get("type") == "minion" for _, o in refs))])) or None,
            "al": list(aliases.values()), "se": place.get(series_of(c)), "by": c.get("author"), "ac": colours, "w": said}.items() if v}
    return {"chapters": {c["id"]: {"num": c["num"], "title": c["title"]} for c in chapters}, "types": types,
            "tags": dict(sorted(used_tags.items())), "statuses": dict(sorted(statuses.items())), "terms": {n: game_words(t["x"], icons) for n, t in terms.items()},
            "spellings": {w.replace("\u2019", "'"): n for w, (n, _) in index[1].items()} if index else {},
            "sections": {n: [cid, words.replace("-", " ")] for n, t in terms.items() for cid, _, words in [t.get("see", "").partition("/")] if words},
            "cards": out_cards, "series": series}


# ---- main ------------------------------------------------------------------------------------------
# ---- build versions (?v=) ------------------------------------------------------------------------------
IMPORT_RE = re.compile(r'((?:from\s+|import\()"\./([\w-]+\.js))"')   # a module's imports (static, dynamic), as they are stamped
# the build's clock and facts (changelog.json's source: the data's build, run): a data commit that changes only them
# deploys nothing
VOLATILE = {"cards.json": ("generated", "source"), "decks.json": ("generated",), "changelog.json": ("source",), "changelog-head.json": ("source",)}


def stamp_of(data):
    return hashlib.sha256(data).hexdigest()[:10]


def asset_stamps(texts):
    """{file: (stamp, text as served)} for site/assets ({file: text}): a file's stamp hashes its served text, and a module's
    imports carry their own stamps, so a change reaches the URLs of that file and its importers only. An import cycle: one
    stamp over every file."""
    deps = {n: [m.group(2) for m in IMPORT_RE.finditer(t)] if n.endswith(".js") else [] for n, t in texts.items()}
    out = {}

    def stamp(name, path=()):
        if name in out:
            return out[name][0]
        if name in path:
            raise ValueError(f"import cycle: {' -> '.join(path + (name,))}")
        text = texts[name]
        if deps[name]:
            got = {d: stamp(d, path + (name,)) for d in deps[name] if d in texts}
            text = IMPORT_RE.sub(lambda m: f'{m.group(1)}?v={got.get(m.group(2)) or stamp_of(m.group(2).encode())}"', text)
        out[name] = (stamp_of(text.encode("utf-8")), text)
        return out[name][0]
    try:
        for name in sorted(texts):
            stamp(name)
    except ValueError as e:
        log(f"assets: {e}; one stamp for all")
        digest = hashlib.sha256()
        for name in sorted(texts):
            digest.update(name.encode() + b"\0" + texts[name].encode("utf-8") + b"\0")
        one = digest.hexdigest()[:10]
        out = {n: (one, IMPORT_RE.sub(rf'\1?v={one}"', t) if n.endswith(".js") else t) for n, t in texts.items()}
    return out


def esbuild():
    """esbuild's path ($ESBUILD, else on PATH; site.yml pins it), or None"""
    return os.environ.get("ESBUILD") or shutil.which("esbuild")


def minify(texts):
    """{file: text} minified file by file with esbuild, as {file: bytes}. No esbuild, or it failed: None (the files go out
    as they are)."""
    exe = esbuild()
    if not exe:
        log("assets: no esbuild, not minified")
        return None
    with tempfile.TemporaryDirectory() as tmp:
        src, out = os.path.join(tmp, "src"), os.path.join(tmp, "out")
        os.makedirs(src)
        for name, text in texts.items():
            with open(os.path.join(src, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        try:
            ver = subprocess.run([exe, "--version"], capture_output=True, text=True, check=True).stdout.strip()
            subprocess.run([exe, *(os.path.join(src, n) for n in sorted(texts)), "--minify", "--format=esm", "--log-level=error",
                            f"--outdir={out}"], capture_output=True, text=True, check=True)
            got = {}
            for name in texts:
                with open(os.path.join(out, name), "rb") as fh:
                    got[name] = fh.read()
        except (OSError, subprocess.CalledProcessError) as e:
            warn(f"assets not minified: esbuild: {getattr(e, 'stderr', '') or e}")
            return None
    log(f"assets: minified with esbuild {ver}, {sum(len(t.encode()) for t in texts.values())} -> {sum(map(len, got.values()))} bytes")
    return got


BUNDLE = "app.js"                             # the entry module: the bundle keeps its name; app.js.map beside it


def shared_once(texts):
    """texts with each module BUNDLE loads by import() ending in a bare import of every module the page loads (BUNDLE's
    static imports, transitively), for esbuild only: a chunk holds the code shared by one set of entries, so the page's
    modules, reached by every entry alike, make one chunk, not one per set (each a request beside the first screen's
    pictures). The page has them all already: no code moves into the lazy chunks and nothing runs twice."""
    deps = {n: [(m.group(1).startswith("import("), m.group(2)) for m in IMPORT_RE.finditer(t)] for n, t in texts.items()}
    page, todo = set(), [BUNDLE]
    while todo:
        n = todo.pop()
        if n in texts and n not in page:
            page.add(n)
            todo += [d for dyn, d in deps[n] if not dyn]
    lazy = {d for dyn, d in deps.get(BUNDLE, []) if dyn and d in texts}
    tail = "".join(f'import "./{m}";' for m in sorted(page - {BUNDLE}))
    return {n: t + f"\n{tail}\n" if n in lazy else t for n, t in texts.items()}


def bundle(texts):
    """site/assets' modules ({file: text}, as written) bundled from BUNDLE by esbuild, minified, split where app.js imports
    a module with import() (loaded on first use): (files, stamp, hints, lazy). files {name: bytes}: BUNDLE, its chunks
    (`<name>-<hash>.js`, the hash their stamp) and a source map beside each (sources assets/src/<file>, their text inside
    it), each code's sourceMappingURL stamped by the map and the code. stamp: BUNDLE's. hints: the chunks BUNDLE imports.
    lazy {module as import() names it: its chunks the page lacks}, so one round trip brings them. No esbuild, or it
    failed: None (the modules go out one by one)."""
    exe = esbuild()
    if not exe:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)           # esbuild's map paths: relative to the real one (macOS /var -> /private/var)
        src = os.path.join(tmp, "assets", "src")
        os.makedirs(src)
        for name, text in shared_once(texts).items():
            with open(os.path.join(src, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        meta = os.path.join(tmp, "meta.json")
        try:
            subprocess.run([exe, os.path.join(src, BUNDLE), "--bundle", "--splitting", "--minify", "--format=esm", "--sourcemap",
                            "--log-level=error", "--entry-names=[name]", "--chunk-names=[name]-[hash]", f"--metafile={meta}",
                            f"--outdir={os.path.join(tmp, 'assets')}"], capture_output=True, text=True, check=True, cwd=tmp)   # metafile paths: from tmp
            with open(meta, encoding="utf-8") as fh:
                outputs = json.load(fh)["outputs"]
            files = {}
            for path in outputs:
                with open(os.path.join(tmp, path), "rb") as fh:
                    files[os.path.basename(path)] = fh.read()
        except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as e:
            warn(f"assets not bundled: esbuild: {getattr(e, 'stderr', '') or e}")
            return None
    stamps = {}
    for name in [n for n in files if n.endswith(".js")]:
        code, smap = files[name], files.get(name + ".map", b"")
        tail = f"//# sourceMappingURL={name}.map".encode()
        if not smap or not code.rstrip().endswith(tail):
            warn(f"assets not bundled: no sourceMappingURL in {name}")
            return None
        stamps[name] = stamp_of(code + b"\0" + smap)
        files[name] = code.rstrip()[:-len(tail)] + tail + f"?v={stamps[name]}\n".encode()
    if BUNDLE not in files:
        warn("assets not bundled: no entry")
        return None
    out_of = {os.path.basename(p): o for p, o in outputs.items() if p.endswith(".js")}
    def static(name, seen):                   # name and the chunks it imports, transitively
        if name not in seen:
            seen.add(name)
            for i in out_of[name].get("imports", []):
                if i.get("kind") == "import-statement":
                    static(os.path.basename(i["path"]), seen)
        return seen
    page = static(BUNDLE, set())
    hints = sorted(page - {BUNDLE})
    lazy = {}
    for i in out_of[BUNDLE].get("imports", []):
        if i.get("kind") == "dynamic-import":
            name = os.path.basename(i["path"])
            entry = os.path.basename(out_of[name].get("entryPoint", ""))
            lazy[entry] = [name] + sorted(static(name, set()) - page - {name})
    log(f"assets: {len(texts)} modules bundled with esbuild into {BUNDLE} ({len(files[BUNDLE])} bytes) and the {len(hints)} chunk(s) it "
        f"imports, {len(lazy)} loaded on first use ({', '.join(f'{k}: {sum(len(files[n]) for n in v)} bytes' for k, v in sorted(lazy.items()))})")
    return files, stamps[BUNDLE], hints, lazy


def chunk_tags(lazy):
    """index.html's map of the chunks each import() of app.js loads (meta chunks: app.js early()). No modulepreload for the
    chunk app.js imports: beside the first screen's pictures it cost them (LCP +80 ms on slow 4G, +45 on fast; NOTES §33)."""
    if not lazy:
        return ""
    return f'\n<meta name="chunks" content="{html.escape(json.dumps({k: [f"assets/{n}" for n in v] for k, v in sorted(lazy.items())}, separators=(",", ":")))}">'


SHEET_MARK = re.compile(r"/\*\s*@sheet\s+([\w-]+)\b.*\*/", re.S)   # style.css: "/* @sheet <name>: ... */" to "/* @sheet end */"
CSS_TOKEN = re.compile(r"""/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[{}]""", re.S)   # comments, strings, braces


def split_css(css):
    """style.css as (the page's part, {name: part}): each stretch from "/* @sheet <name> */" to "/* @sheet end */" goes to
    assets/<name>.css, which app.js sheet() loads before what draws with it, out of the CSS every page inlines. A mark
    inside a rule or unpaired: not split (a warning)."""
    page, parts, name, at, depth = [], {}, None, 0, 0
    for t in CSS_TOKEN.finditer(css):
        if t[0] in ("{", "}"):
            depth += 1 if t[0] == "{" else -1
            continue
        m = SHEET_MARK.fullmatch(t[0])
        if not m:
            continue
        if depth or (m[1] == "end") == (name is None):
            warn(f"style.css not split: {m[0][:30]}… {'inside a rule' if depth else 'unpaired'}")
            return css, {}
        (page if name is None else parts.setdefault(name, [])).append(css[at:t.start()])
        name, at = None if m[1] == "end" else m[1], t.end()
    if name is not None:
        warn(f"style.css not split: {name}'s sheet has no end")
        return css, {}
    return "".join(page) + css[at:], {n: "".join(p) for n, p in parts.items()}


def sheet_tags(urls):
    """Every page's map of split_css's sheets to their stamped URLs (app.js sheet())."""
    return f'\n<meta name="sheets" content="{html.escape(json.dumps(urls, separators=(",", ":")))}">' if urls else ""


def inline_css(page, css, what="index.html"):
    """page with its style.css link swapped for the stylesheet itself (index.html and card pages: one round trip less on first paint)."""
    link = re.search(r'<link rel="stylesheet" href="assets/style\.css\?v=\w+">', page)
    if not link or "</style" in css.lower():
        warn(f"{what}: style.css not inlined")
        return page
    # url()s are relative to assets/; inlined, to the page (../rulebook/fonts/x went outside the site). A quoted one is
    # read to its closing quote: an SVG data URI's own url(%23g) is no file (it became url(assets/%23g))
    rebase = lambda m: m[0] if re.match(r"[a-z][\w+.-]*:|/|#", m[2], re.I) else f"url({m[1]}{posixpath.normpath('assets/' + m[2])}{m[1]})"
    css = re.sub(r"""url\(\s*(["']?)((?<=")[^"]*|(?<=')[^']*|(?<!["'])[^"')\s]+)\1\s*\)""", rebase, css)
    return page[:link.start()] + f"<style>{css}</style>" + page[link.end():]


FIRST_TILES, FIRST_EAGER = 8, 4               # index.html's pre-written grid: tiles, and of them loaded eagerly
BLANK_GIF = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"   # 1x1, see-through
FIRST_CHECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_first.mjs")
MENTIONS_JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mentions.mjs")


def js_esc(s):
    """text.js esc"""
    return re.sub(r"[&<>\"']", lambda m: {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[m.group()], "" if s is None else str(s))


def node_assets(script, payload):
    """node <script> <dir>: dir a copy of site/assets' modules, payload as JSON on its stdin; its stdout as JSON. None
    without node; raises when the run fails."""
    exe = os.environ.get("NODE") or shutil.which("node")
    if not exe:
        return None
    src = os.path.join(SITE, "assets")
    with tempfile.TemporaryDirectory() as tmp:
        for name in os.listdir(src):
            if name.endswith(".js"):
                shutil.copyfile(os.path.join(src, name), os.path.join(tmp, name))
        with open(os.path.join(tmp, "package.json"), "w") as fh:
            fh.write('{"type": "module"}')
        done = subprocess.run([exe, script, tmp], input=json.dumps(payload, ensure_ascii=False), capture_output=True, text=True,
                              encoding="utf-8", check=True, timeout=300)
    return json.loads(done.stdout)


def mention_lists(cards, icons, variants):
    """cards.json's mentions: per card the indexes of the cards its ability names, 0 for none (mentions.mjs: text.js in
    node, as app.js derive() finds them), so a page's boot skips parsing every ability. None without node or when the
    run fails: app.js parses them then."""
    try:
        got = node_assets(MENTIONS_JS, {"cards": cards, "icons": icons, "iconVariants": variants})
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        warn(f"mentions: node run failed, pages find them at boot: {getattr(e, 'stderr', '') or e}")
        return None
    if got is None:
        log("mentions: no node, pages find them at boot")
        return None
    log(f"mentions: {sum(map(len, filter(None, got)))} names in {sum(1 for m in got if m)} cards' abilities")
    return got


def first_screen(cards, icons):
    """index.html's first screen: the plain grid's toolbar and first FIRST_TILES tiles as links to the cards' pages, in a
    <template> a script puts in the view when the page opens on the plain grid (grid_preload's rule) at the saved tile
    size; app.js redraws the view when it runs. Lazy tiles below the window get a blank picture there, so theirs don't
    hold up the scripts (app.js draws them). The cards and the markup are the site's own code's (grid.js, run in node
    by check_first.mjs). (html, ids), or None without node."""
    try:
        got = node_assets(FIRST_CHECK, {"cards": cards, "icons": icons, "thumbs": thumb_tags(), "n": FIRST_TILES, "eager": FIRST_EAGER})
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        raise SystemExit(f"error: the first screen's node run failed: {getattr(e, 'stderr', '') or e}")
    if got is None:
        log("first screen: no node to draw it with, index.html goes without")
        return None
    tiles, toolbar, sizes = got["tiles"], got["toolbar"], got["sizes"]   # sizes: grid.js TILE_SIZES, M here, S and L by the script
    page = ('<template id="first"><div class="browse">\n    <aside class="filters" aria-label="Filters"></aside>\n    <section>\n      '
            f'{toolbar}\n      <div id="deck-hits"></div>\n      <div class="grid" style="--tile:{sizes["m"][0]};min-height:200vh;align-content:start">{"".join(tiles)}</div>\n    </section></div></template>\n'
            "<script>(() => { try { if (!/^(#\\/?(cards)?)?$/.test(location.hash) || localStorage.getItem(\"view\") === \"table\") return;\n"
            f"  const z = localStorage.getItem(\"size\"), t = {json.dumps({k: v for k, v in sizes.items() if k != 'm'})}[z], f = document.getElementById(\"first\").content;\n"
            "  if (t) { f.querySelector(\".grid\").style.setProperty(\"--tile\", t[0]); for (const i of f.querySelectorAll(\"img.art\")) i.sizes = `${t[1]}px`;\n"
            "    for (const b of f.querySelectorAll('[data-key=\"size\"]')) b.className = b.dataset.value === z ? \"on\" : \"\"; }\n"
            "  document.getElementById(\"view\").replaceChildren(f);\n"
            "  const far = [...document.querySelectorAll('#view .grid img.art[loading=\"lazy\"]')].filter(i => i.getBoundingClientRect().top > innerHeight);\n"
            f"  for (const i of far) {{ i.removeAttribute(\"srcset\"); i.src = \"{BLANK_GIF}\"; }}\n"   # no src at all draws a broken-picture icon
            "} catch { /* storage blocked: app.js draws the view */ } })();</script>")
    log(f"first screen: {len(tiles)} tiles from grid.js")
    return page, got["ids"]


EMPTY_MODAL = '<div id="modal" class="modal" hidden></div>'   # index.html's


def card_view_srcset(c):
    """The card view's 480 and 720 px pictures: a c/<id>/ page's picture and preload pick one as app.js openCard does."""
    return ", ".join(f'thumbs/{c["img"]}-{w}-{thumb_tag(w)}.avif {w}w' for w in (480, 720))


def card_frame(c):
    """A c/<id>/ page's #modal: app.js openCard's dialog with only its picture (480 or 720 px by CARD_VIEW_SIZES, the
    one the page preloads; placeholderOf keeps it) and name, so the card shows before the scripts; openCard's markup,
    so nothing moves when it draws the dialog over it. "" without a picture, or when the art hangs out (grid.js hangs)."""
    if not (c.get("img") and c.get("png")) or (c.get("hang") and c.get("tw") and c.get("th")):
        return ""
    name = js_esc(c["name"])
    full = js_esc(RAW + "/".join(quote(p, safe="!~*'()") for p in c["png"].split("/")))   # fullUrl (urlPath)
    dims = f' width="{c["tw"]}" height="{c["th"]}"' if c.get("tw") else ""
    ratio = f'{c["tw"]}/{c["th"]}' if c.get("tw") and c.get("th") else "2/3"
    return (f'<div id="modal" class="modal"><div class="dialog" role="dialog" aria-modal="true" aria-label="{name}">'
            '<button type="button" class="ghost icon close" data-action="close" aria-label="Close (Esc)">✕</button><div class="detail">'
            '<div class="image-wrap"><div class="iv"><div class="iv-stage"><div class="iv-orig">'
            f'<a href="{full}" target="_blank" rel="noopener" title="Full-size image"><img id="detail-img" '
            f'src="thumbs/{c["img"]}-720-{thumb_tag(720)}.avif" srcset="{card_view_srcset(c)}" sizes="{CARD_VIEW_SIZES}" '
            f'alt="{name}"{dims} style="aspect-ratio:{ratio}"></a>'
            f'</div></div></div></div><div><h2>{name}</h2></div></div></div></div>')


def steady(files, blobs):
    """{data file: its bytes without the build's clock (VOLATILE)}"""
    return {name: json.dumps({k: v for k, v in files[name].items() if k not in VOLATILE.get(name, ())}, separators=(",", ":"),
                             ensure_ascii=False).encode("utf-8") if VOLATILE.get(name) else blob for name, blob in blobs.items()}


def data_stamp(data, folders):
    """The data's stamp: the data files (steady()) and the folders' files ({"details/": {name: bytes}, ...})."""
    digest = hashlib.sha256()
    for name in sorted(data):
        digest.update(name.encode() + b"\0" + data[name] + b"\0")
    for folder in sorted(folders):
        for name in sorted(folders[folder]):
            digest.update(f"{folder}{name}".encode() + b"\0" + folders[folder][name] + b"\0")
    return digest.hexdigest()[:10]


def data_stamps(data, folders):
    """index.html's meta data, app.js getJson's ?v=: {file: its own stamp} (data: steady()'s), so a deploy keeps unchanged
    files cached; a folder ("details/", "versions/"): one over its files. Not cards.json: on the build's stamp, its build
    facts stay fresh (edit.js: a publish is live)."""
    out = {name: stamp_of(blob) for name, blob in sorted(data.items()) if name != "cards.json"}
    for folder, files in sorted(folders.items()):
        if files:
            out[folder] = data_stamp({}, {folder: files})
    return out


def card_sections(cid, history, balance):
    """A card's own part of history.json and analytics.json, for its versions file (app.js loadVersions: its History,
    Balance and recorded changes without the all-cards files): texts (its rows, c/n into shas, its commits) and bal (its
    row, the changes' c into its commits; its cohort, minCohort)."""
    out = {}
    rows = history.get(cid)
    if rows:
        idx = sorted({v[k] for v in rows for k in ("c", "n") if k in v})
        at = {i: n for n, i in enumerate(idx)}
        out["texts"] = [{**v, **{k: at[v[k]] for k in ("c", "n") if k in v}} for v in rows]
        out["shas"] = [history["_shas"][i] for i in idx]
    a = balance.get("cards", {}).get(cid)
    if a:
        idx = sorted({r["c"] for r in a.get("changes", []) if "c" in r})
        at = {i: n for n, i in enumerate(idx)}
        card = {**a, "changes": [{**r, "c": at[r["c"]]} if "c" in r else r for r in a["changes"]]} if "changes" in a else a
        cohorts = balance.get("cohorts", {})
        out["bal"] = {"card": card, "cohorts": {a["cohort"]: cohorts[a["cohort"]]} if a.get("cohort") in cohorts else {},
                      "minCohort": balance.get("minCohort"), "commits": [balance["commits"][i] for i in idx]}
    return out


def version_files(versions, sections=lambda cid: {}):
    """data/versions/<id>.json, the versions cut to one card (app.js loadVersions, on the card's open): repo, visible,
    hb, that card's commits, its rows (indexes into those), minor, early; for every card and Morgue entry with rows;
    sections(cid): more of the card's own (card_sections)."""
    shared = {k: versions[k] for k in ("repo", "visible", "hb") if k in versions}
    out = {}
    for cid in sorted(set(versions["cards"]) | set(versions.get("early", {}))):
        rows = versions["cards"].get(cid, [])
        at = {ci: n for n, ci in enumerate(sorted({r[0] for r in rows}))}
        one = {**shared, "commits": [versions["commits"][ci] for ci in at], "cards": {cid: [[at[r[0]], *r[1:]] for r in rows]}}
        for part in ("minor", "early"):
            if cid in versions.get(part, {}):
                one[part] = {cid: versions[part][cid]}
        one.update(sections(cid))
        out[f"{cid}.json"] = json.dumps(one, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return out


BUILD_TXT = "build.txt"                       # in DIST: dist_digest() (which build is live), then the page stamp
FAVICONS = os.path.join(SITE, "favicon")      # the tab and home-screen icons, the header's logo mask (the game's logo): DIST's root, stamped


def dist_digest(data):
    """sha256 over every file in DIST but BUILD_TXT (thumbs/ too, by content), the data files without the build's clock
    (data: steady()): a build that only changed this script digests the same."""
    paths = sorted(os.path.relpath(os.path.join(root, name), DIST).replace(os.sep, "/")
                   for root, _, names in os.walk(DIST) for name in names)

    def sha(rel):
        if rel.startswith("data/") and rel[5:] in data:
            return hashlib.sha256(data[rel[5:]]).digest()
        with open(os.path.join(DIST, rel), "rb") as fh:
            return hashlib.sha256(fh.read()).digest()
    digest = hashlib.sha256()
    with ThreadPoolExecutor(max_workers=8) as pool:   # hashlib works outside the GIL
        for rel, h in zip(paths, pool.map(sha, paths)):
            if rel != BUILD_TXT:
                digest.update(rel.encode() + b"\0" + h)
    return digest.hexdigest()


def main():
    started = time.time()
    os.makedirs(os.path.join(CACHE, "img"), exist_ok=True)
    shutil.rmtree(os.path.join(CACHE, "ver"), ignore_errors=True)   # the copies' cache until 11-14: now VCACHE
    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(os.path.join(DIST, "thumbs"))

    tree = repo_tree()
    log(f"repo files: {len(tree)}")
    if not CARD_DATA_DIR:
        raise SystemExit("error: no CARD_DATA_DIR: set it to a checkout of the data branch's db/ "
                         "(git worktree add /tmp/carddata origin/data; CARD_DATA_DIR=/tmp/carddata/db).")
    data_dir = os.path.abspath(CARD_DATA_DIR)
    stats, old_stats, records = load_card_data(data_dir)
    checks, cleared = load_checks(data_dir)
    if len(stats) < MIN_CARDS:
        raise SystemExit(f"error: the card data (stats.json in {data_dir}) has "
                         f"{len(stats)} entries (expected at least {MIN_CARDS}); "
                         f"refusing to deploy a truncated site.")
    log(f"card data ({data_dir}): {len(stats)} entries, {len(old_stats)} with history, {len(records)} PSD records")
    for message in bot_field_warnings(stats, old_stats):
        warn(message)
    edits = add_verdicts(parse_edits(), data_dir)

    png_by_name = {}
    for path in tree:
        if card_png(path):
            png_by_name.setdefault(os.path.basename(path).lower(), path)

    cards, used_slugs = [], set()
    into = renamed_into(old_stats, stats)
    own_history = lambda name: [v for n in into.get(name, ()) for v in old_stats.get(n) or []] + list(old_stats.get(name) or [])
    dated_at = lambda v: analytics.when(v) if isinstance(analytics.when(v), (int, float)) else None

    def history_of(name):
        """name's versions; a variant picture's go back through its picture 1's from before its own (the same card then,
        owner 10-25), as the bot's /query as_of."""
        mine, first = own_history(name), getattr(stats.get(name), "variant_of", None)
        starts = [t for t in map(dated_at, mine + [stats[name]]) if t is not None] if first else []
        if not starts:
            return mine
        return [v for v in own_history(first) if dated_at(v) is not None and dated_at(v) < min(starts)] + mine

    def unique_slug(name):
        base = slugify(name)
        slug, n = base, 2
        while slug in used_slugs:
            slug, n = f"{base}-{n}", n + 1
        used_slugs.add(slug)
        return slug

    def png_for(psd_path, name, variant=None):
        number = str(variant) if isinstance(variant, int) and variant > 1 else ""     # variant N: NameN.png
        guess = psd_path[: len(psd_path) - 4] + number + ".png" if psd_path.lower().endswith(".psd") else None
        if guess in tree:
            return guess
        return png_by_name.get(name.replace(" ", "_").lower() + ".png")

    seen_pngs, bot_dups = set(), []
    for name, c in sorted(stats.items(), key=lambda kv: kv[0].lower()):
        path = getattr(c, "path", "") or ""
        own = os.path.splitext(os.path.basename(path))[0].replace("_", " ") == name   # a marked PSD (card_models.picture_only)
        if getattr(c, "duplicate_of", None) and not getattr(c, "variant_of", None) and not own:   # the bot's: made below
            bot_dups.append((name, c))
            continue
        variant = getattr(c, "variant", None)
        png = png_for(path, name, variant)
        if png:
            seen_pngs.add(png)
        # the printed title the bot read (since 2026-10-21): shown instead of the file name; a Card Edits.json name wins below
        parsed = getattr(c, "parsed_values", None) or {}
        title = parsed["name"] if "name" in parsed else getattr(c, "display_name", None)
        shown = title or name
        entry = {
            "id": unique_slug(name), "name": title or name, "type": getattr(c, "card_type", "unknown"),
            "subtype": getattr(c, "subtype", None), "series": getattr(c, "series", None), "subseries": None,   # from edits only
            "stars": getattr(c, "stars", None), "types": list(getattr(c, "types", []) or []),
            "hp": stat(c, "hp"), "def": stat(c, "defense"), "atk": stat(c, "attack"), "spd": stat(c, "speed"),
            "ability": getattr(c, "ability", None), "author": getattr(c, "author", None),
            "ts": getattr(c, "timestamp", None) or None, "psd": path, "png": png,
            "problems": list(getattr(c, "problems", []) or []), "key": name,
            "creatures": [{k: stat_of(x, a) for k, a in STAT_KEYS.items()} for x in getattr(c, "creatures", None) or []] or None,
        }
        # undo the bot's applied edits; the file is the authority
        for field, value in (getattr(c, "parsed_values", None) or {}).items():
            if field in DATA_FIELDS or field == "problems":
                entry[field] = list(value) if isinstance(value, list) else value
        sha = tree.get(path)
        entry["_blob"] = getattr(c, "blob_sha", None)       # the PSD the bot read; join_details, dropped below
        if sha and getattr(c, "blob_sha", None) and sha != c.blob_sha:
            entry["reparsePending"] = True       # PSD committed since the bot last read it (a bake, or any edit)
        if sha:
            entry["blob"] = sha[:8]               # a person's flag remembers it
        apply_edits(entry, edits, sha, shown)
        checked = check_of(checks, sha, path)
        merge_flags(entry, checked, cleared, bool(getattr(c, "variant_of", None)))
        if (checked or {}).get("room") is not None:
            entry["_room"] = checked["room"]      # card_checks' room: join_details, dropped below
            entry["_look"] = checked.get("look")
        date_text(entry, c, history_of(name))     # a renamed card's history goes on (its old names' versions)
        if isinstance(variant, int) and not isinstance(variant, bool) and variant >= 1:
            entry["variant"] = variant            # one picture of a PSD with several (" #N" layers); variantOf/variants below
            entry["_variantOf"] = getattr(c, "variant_of", None) or name
        cards.append(entry)
    link_variants(cards)

    def add_dup(original, key, path):
        """A duplicate of original: its data, author and history; its own name (alias, else key), picture and edits."""
        names = edit_aliases(edits, key)              # its longest, as the bot's _duplicate_name
        name = " ".join(w[:1].upper() + w[1:] for w in max(names, key=len).replace("_", " ").split()) if names else key
        dup = {k: original.get(k) for k in DATA_FIELDS + ("author", "ts", "psd")}
        dup.update(id=unique_slug(name), name=name, key=key, png=path, problems=[], dup=original["id"])
        apply_edits(dup, edits, tree.get(original["psd"]))
        date_text(dup, stats[original["key"]], history_of(original["key"]))   # its PSD's history, against its own text
        if original.get("reparsePending") and not dup.get("reparsePending"):   # its data's; not the bake's (its own picture)
            dup["reparsePending"] = original["reparsePending"]
        original.setdefault("dups", []).append(dup["id"])
        cards.append(dup)
        seen_pngs.add(path)

    # picture-only duplicates (owner 10-26): a PNG with no PSD whose Card Edits dup_of names its original (Stubborn_Queen.png),
    # the bot's duplicate_of record; the original's data, its own name, picture and art
    originals = {c["key"]: c for c in cards if not c.get("dup")}
    for name, c in bot_dups:
        original = originals.get(c.duplicate_of)
        own = os.path.dirname(original["psd"] or "") + "/" + name.replace(" ", "_") + ".png" if original else None
        png = own if own in tree else png_by_name.get(name.replace(" ", "_").lower() + ".png")
        if original is None or not png or png in seen_pngs:
            continue                              # no original listed, no picture, or a numbered duplicate made above
        add_dup(original, name, png)
    log(f"duplicates: {sum(1 for c in cards if c.get('dup'))} PNGs share another card's PSD")

    # PSDs the bot hasn't parsed yet: list them, image only
    known = {norm(c[k]) for c in cards for k in ("name", "key")}     # a shown title differs from the file name
    for path in sorted(tree):
        low = path.lower()
        if not path.startswith(CARD_FOLDERS) or any(p in SKIP_PARTS for p in path.split("/")):
            continue
        if not low.endswith(".psd"):
            continue
        name = os.path.splitext(os.path.basename(path))[0].replace("_", " ")
        if norm(name) in known:
            continue
        known.add(norm(name))
        png = png_for(path, name)
        info = classify(path)
        entry = {"id": unique_slug(name), "name": name, "key": name, "type": info["type"], "subtype": info.get("subtype"),
                 "series": info.get("series"), "subseries": None, "stars": info.get("stars"), "types": [], "hp": None, "def": None,
                 "atk": None, "spd": None, "ability": None, "author": None, "ts": None,
                 "psd": path, "png": png, "problems": [], "parsed": False}
        apply_edits(entry, edits, tree.get(path))
        cards.append(entry)
    # cards.json leaves "parsed" out when true
    morgue = morgue_cards(tree, unique_slug)
    hist, early = load_history(HISTORY_DIR), {}   # the card timelines before this repo; early: their Image versions rows
    if hist:
        lost, early = history_morgue(hist, unique_slug, {slugify(n) for names in into.values() for n in names})
        morgue += lost

    # dup_of ("" = not a duplicate)
    by_id = {e["id"]: e for e in cards}
    by_key = {}
    for field in ("key", "name"):
        for e in cards:
            by_key.setdefault(card_key(e[field]), e)
    live_links(morgue, by_key)
    for e in cards:
        found = edits.get(card_key(e["key"]))
        if not found or "dup_of" not in found[0]:
            continue
        own, target_name = found[0], found[0]["dup_of"]
        old = by_id.get(e.get("dup"))
        if old is not None and e["id"] in old.get("dups", []):
            old["dups"].remove(e["id"])
        e.pop("dup", None)
        if not target_name:
            continue
        target = by_key.get(card_key(target_name))
        if target is None or target is e:
            log(f"warning: {EDITS_PATH}: {e['key']}: dup_of {target_name!r} isn't another card, ignored")
            continue
        e["dup"] = target["id"]
        target.setdefault("dups", []).append(e["id"])
        for field in DATA_FIELDS if not e.get("variantOf") else ():     # fill blanks from the original (a variant: its own)
            if field not in own and e.get(field) in (None, [], ""):
                e[field] = target.get(field)
    for e in cards:                               # a variant picture is a duplicate (owner 10-25): of picture 1, else the card its dup_of names
        if not e.get("variantOf"):
            continue
        if "dup_of" in e.get("edited", []):
            e.setdefault("orig", {})["dup_of"] = by_id[e["variantOf"]]["key"]     # the editor's default
        target = by_id.get(e.get("dup"))
        if target is not None and target is not e and not target.get("variantOf") and not target.get("dup"):
            continue
        if target is not None and e["id"] in target.get("dups", []):
            target["dups"].remove(e["id"])
        e["dup"] = e["variantOf"]
        by_id[e["dup"]].setdefault("dups", []).append(e["id"])
    for e in cards:                               # a picture-only duplicate: its original's automatic flags but name (a person's on it stays)
        target = by_id.get(e.get("dup"))
        notes = {k: v for k, v in (target or {}).get("checks", {}).items() if k != "name"}
        if target is not None and not e.get("variantOf") and notes and e.get("psd") == target.get("psd"):
            e["checks"] = notes
    edited = [e for e in cards if e.get("edited")]
    if edits:
        log(f"corrections: {len(edited)} cards from {EDITS_PATH}" + (f" ({len(edits) - len(edited)} names match no card)" if len(edits) > len(edited) else ""))

    for e in cards:                               # website aliases
        for alias in e.get("webAliases", []):
            if norm(alias) != norm(e["name"]) and norm(alias) not in {norm(a) for a in e.get("aliases", [])}:
                e.setdefault("aliases", []).append(alias)
    for e in cards:                               # the file name stays searchable under a printed or corrected title
        if (not e.get("dup") or e.get("variantOf")) and norm(e["key"]) != norm(e["name"]) and norm(e["key"]) not in {norm(a) for a in e.get("aliases", [])}:
            e.setdefault("aliases", []).append(e["key"])
    for e in cards:                               # a renamed card's old names find it (search, hands, TTS), as /query does
        known = {s.lower() for s in (e["name"], e["key"], *e.get("aliases", []))}
        was = sorted({n for n in into.get(e["key"], []) if n.lower() not in known}, key=str.lower)
        if was and not e.get("dup"):
            e["was"] = was

    # authors: site/Card Authors.txt wins over the bot ([people] maps git names to shown names)
    people, credited = parse_authors()
    listed_n = 0
    for e in cards:
        if not e.get("dup") or e.get("variantOf"):     # a variant picture: its own author
            listed = credited.get(card_key(e["key"])) or credited.get(card_key(e["name"]))
            e["author"] = person(people, listed or e.get("author"))
            listed_n += bool(listed)
    for e in cards:
        if e.get("dup") and not e.get("variantOf"):
            e["author"] = by_id[e["dup"]]["author"]          # a duplicate is its original's card
    if credited:
        log(f"authors: {listed_n} cards credited by Card Authors.txt, {len(people)} people")

    # images (cached by blob hash; only new or changed PNGs are fetched and encoded)
    if not features.check("avif"):
        raise SystemExit("error: this Pillow can't write AVIF (the card images); pip install -r site/build/requirements.txt")
    jobs = [e for e in cards + morgue if e["png"] and e["png"] in tree]
    failed, later, meta = [], [], load_image_meta()
    deadline = time.time() + IMAGE_BUDGET if IMAGE_BUDGET > 0 else None
    def images(e):
        if deadline and time.time() > deadline and not all(
                os.path.exists(os.path.join(CACHE, "img", n)) for n in image_names(tree[e["png"]]).values()):
            later.append(e["png"])                # over the budget: the next run makes it
            return
        try:
            e["img"], e["tw"], e["th"], e["color"] = make_images(e["png"], tree[e["png"]], meta.get(tree[e["png"]]))
        except Exception as err:
            failed.append(e["png"])
            log("image failed:", e["png"], err)
    cache_dir = os.path.join(CACHE, "img")
    cached_before = len(os.listdir(cache_dir))
    try:
        with ThreadPoolExecutor(min(16, (os.cpu_count() or 4) * 2)) as pool:
            list(pool.map(images, jobs))
    finally:                                      # whatever stops the build now, site.yml saves the cache with what was made
        save_image_meta({**meta, **{tree[e["png"]]: [e["tw"], e["th"], e["color"]] for e in jobs if e.get("img")}})
    if later:
        raise SystemExit(f"error: {len(later)} of {len(jobs)} card images not made within IMAGE_BUDGET ({IMAGE_BUDGET:.0f}s); "
                         f"the next run makes them (the {len(jobs) - len(later)} done are cached). Not deploying.")
    if len(failed) > max(5, len(jobs) // 50):
        raise SystemExit(f"error: {len(failed)} of {len(jobs)} card images failed (network?); not deploying a site with missing images.")
    used = set()
    for e in jobs:
        if e.get("img"):
            for name in image_names(tree[e["png"]]).values():
                used.add(name)
                link_or_copy(os.path.join(cache_dir, name), os.path.join(DIST, "thumbs", name))
    pruned = [n for n in os.listdir(cache_dir) if n not in used]
    for n in pruned:
        os.remove(os.path.join(cache_dir, n))
    save_image_meta({tree[e["png"]]: [e["tw"], e["th"], e["color"]] for e in jobs if e.get("img")})
    made = len(os.listdir(cache_dir)) - cached_before + len(pruned)
    log(f"images: {len(jobs)} cards, {made} new files, {len(pruned)} unused pruned, {len(failed)} failed")
    overhang = {card_key(n) for n in OVERHANG}
    for e in jobs:
        if e.get("img") and overhang & {card_key(e["key"]), card_key(e["name"])}:
            try:
                body = card_body(os.path.join(cache_dir, image_names(tree[e["png"]])[720]))
            except Exception as err:
                warn(f"overhang: {e['name']}: {type(err).__name__}: {err}")
                continue
            if body:
                e["hang"] = body
            else:
                warn(f"overhang: {e['name']} has no see-through edge to hang out")

    icons, icon_variants = build_icons(tree)
    by_norm = {}
    for c in cards:
        by_norm.setdefault(alnum(c["name"]), c)
        by_norm.setdefault(alnum(c["key"]), c)
        for a in c.get("aliases", []):
            by_norm.setdefault(alnum(a), c)
    banlist = parse_banlist(by_norm)

    # image versions: commits table + per card [[commit index, path then if it differs], ...], newest first
    by_png = {}
    for e in cards:
        if e.get("png") and e["png"] in tree:
            by_png.setdefault(e["png"], []).append(e)
    last, renamed, sweeps, pairs = {}, {}, set(), {}
    commits = git_history(last, renamed, sweeps)
    pin = lambda path: last.get((path, tree[path])) if path in tree else None
    for e in cards:                               # deck.js: the TTS save's pinned links (AutoCroissant tts_save _pin_links)
        if e.get("png") and pin(e["png"]):
            e["pin"] = pin(e["png"])
    found = image_versions(list(by_png), commits, tag_renames(old_stats, into, commits, renamed), pairs)
    versions = {"repo": CARD_REPO, "commits": [], "cards": {}, "minor": {}, "visible": PNG_VISIBLE}
    changes = load_png_changes(data_dir)
    data_key = lambda e: by_id[e["dup"]]["key"] if e.get("dup") in by_id and not e.get("variantOf") else e["key"]   # a copy: its original's
    dated = lambda name: sorted((v for v in history_of(name) if isinstance(getattr(v, "timestamp", None), (int, float))), key=analytics.when)
    real = {k: real_starts(dated(k) + [stats[k]]) for k in {data_key(e) for e in cards} if k in stats}
    shown_at = {}                                 # PNG -> its newest change that counts for "updated"
    olds = {}                                     # version_images: older versions' copies
    if found:
        index, mass = {}, pass_commits(commits, found)
        for png, vs in found.items():
            rows, minor = [], []
            starts = [s for e in by_png[png] for s in real.get(data_key(e), ())]
            made = {c for _, c in starts if c}
            for i, ((sha, ts, author, subject), path) in enumerate(vs):
                if sha not in index:
                    index[sha] = len(versions["commits"])
                    versions["commits"].append([sha, ts, person(people, author), subject])
                rows.append([index[sha]] + ([path] if path != png else []))
                before = vs[i + 1][0][1] if i + 1 < len(vs) else float("-inf")
                data = sha in made or any(before < t <= ts for t, _ in starts)     # the first picture since a data change
                if not data and not picture_shown(changes, pairs.get((png, sha))):
                    minor.append(i)               # folded (owner 11-09: nothing deleted)
                elif sha not in sweeps and sha not in mass and author.lower() != BOT_AUTHOR.lower():
                    shown_at[png] = max(shown_at.get(png, 0), ts)     # no pass, bake or guards' commit (maintenance)
            for e in by_png[png]:                 # fs: first upload (the oldest row): created's fallback (apply_created)
                if rows:
                    e["fs"] = min(ts for (_, ts, _, _), _ in vs)
            timeline = hist and any(card_key(e["key"]) in hist["cards"] for e in by_png[png])
            if len(rows) > 1 or timeline:         # one version = nothing to compare (unless versions before this repo)
                for e in by_png[png]:
                    versions["cards"][e["id"]] = rows
                    e["iv"] = len(rows)
                    olds.update({f"{e['id']}/{sha[:10]}": (pairs[png, sha][1], ts) for (sha, ts, _, _), _ in vs[1:] if (png, sha) in pairs})
                    if minor:
                        versions["minor"][e["id"]] = minor
                        e["ivm"] = len(minor)
        first = min((c[1] for c in versions["commits"]), default=0)
        log(f"image versions: {sum(len(r) for r in versions['cards'].values())} versions of {len(versions['cards'])} cards "
            f"({sum(len(m) for m in versions['minor'].values())} minor) from {len(versions['commits'])} commits, since "
            f"{datetime.fromtimestamp(first, timezone.utc):%Y-%m-%d}; {len(changes)} picture changes measured")
        version_images(olds)
    cut = 0
    for e in cards if hist else ():               # the card timelines' rows, after this repo's (newest first)
        tl = hist["cards"].get(card_key(e["key"]))
        if tl and e.get("fs"):
            cut += history_cut(tl[1], e["fs"])
        rows = history_rows(*tl) if tl and e["id"] in versions["cards"] else []
        if rows:
            early[e["id"]] = rows
            e["ive"] = len(rows)
            if sum(1 for r in rows if r.get("minor")):
                e["ivme"] = sum(1 for r in rows if r.get("minor"))
    cut += history_mdw(hist, morgue, early, versions, commits, renamed, people) if hist else 0
    if cut:
        warn(f"card timelines: {cut} Discord or changelog entries at or after their card's first version here left out")
    if early:
        versions["early"] = early
        pictures, base = copy_history(hist, [r for rows in early.values() for r in rows], [c for c in morgue if c.get("lost")])
        if base:
            versions["hb"] = base                 # the rows' pictures' host (app.js versionList)
        log(f"card timelines: {sum(len(r) for r in early.values())} versions before this repo on {len(early)} cards "
            f"({sum(1 for c in morgue if c.get('lost'))} Morgue entries from Discord), {pictures} pictures"
            + (f" from {base}" if base else " copied into dist/history"))
    moved = set_updated(cards, real, data_key, shown_at)
    log(f"updated: {moved} of {sum(1 for e in cards if e.get('ts'))} cards dated by their last real change")

    apply_created(cards, parse_created(), hist and hist["created"])   # after fs: a card's first upload can be the earlier evidence
    detail_files = join_details(cards, records, tree, edits)
    sizes = psd_sizes(PSD_TREE)
    for e in cards:                               # a duplicate or variant: its PSD's
        size = sizes.get(tree.get(e.get("psd") or ""))
        if size:
            e["psdSize"] = size
    log(f"PSD sizes: {sum('psdSize' in e for e in cards)} of {len(cards)} cards" + ("" if PSD_TREE else " (no PSD_TREE)"))
    for e in cards:
        e.pop("_blob", None)
        e.pop("_room", None)
        e.pop("_look", None)
    if records:
        log(f"PSD details: {len(detail_files)} cards have a record ({len(records)} in {DETAILS_JSON})")
    font_use = card_fonts(cards, detail_files)    # the Font filter (data/cardfonts.json)
    log(f"font filter: {len(font_use['fonts'])} fonts on {len(font_use['cards'])} cards")
    fonts = web_fonts(tree, record_fonts(detail_files.values())) if detail_files else {}     # the mock-up's web fonts (data/fonts.json)
    if fonts:
        made = web_woff2(fonts, tree)
        web_loadable(fonts)
        log(f"web fonts: {len(fonts)} of the {len(record_fonts(detail_files.values()))} PSD fonts from {FONTS_DIR}, "
            f"{sum('woff2' in f for f in fonts.values())} as WOFF2 ({made} new)")

    if analytics.ZONE_MISSING:
        warn("no tz database: balance days and months in UTC, not Pacific time as balance.js shows them")
    lineage = analytics.psd_lineage(commits, renamed)    # each version's commit
    psd_commits = {(ts, os.path.basename(path).lower()) for _, ts, _, _, _, entries, _ in commits
                   for status, _, _, path in entries if status != "D" and path.lower().endswith(".psd")}
    try:                                          # balance analytics: never a failed build
        before = {e["id"]: history_stats(hist["cards"][card_key(e["key"])][1], e.get("type")) for e in cards
                  if hist and not e.get("dup") and card_key(e["key"]) in hist["cards"]}
        balance = analytics.build(cards, stats, old_stats, psd_commits=psd_commits, lineage=lineage, into=into, early=before)
        for message in analytics.summary(balance):
            log(message)
    except Exception as e:
        warn(f"no balance analytics: {type(e).__name__}: {e}")
        balance = {"cohorts": {}, "cards": {}, "counts": {}, "versions": 0, "time": {"months": [], "series": {}}}
    for e in cards:
        if e["id"] in balance["cards"]:
            e["balance"] = True                   # its Balance block loads data/analytics.json

    history, shas = {}, {}                    # shas: commit -> index in history.json _shas
    for e in cards:
        older, current = text_commits(e, lineage)
        if e.get("history"):                  # loaded on demand: the first screen only needs the count
            for v, sha in zip(e["history"], older):
                if sha:
                    v["c"] = shas.setdefault(sha, len(shas))      # its commit (history.js)
            if current:
                e["history"][-1]["n"] = shas.setdefault(current, len(shas))   # the current text's, on the newest older one
            history[e["id"]] = e.pop("history")
            e["hv"] = len(history[e["id"]])
        for k in [k for k, v in e.items() if v in (None, [], "") or (k == "parsed" and v is True)]:
            del e[k]                          # drop empty fields to keep the JSON small
    history["_shas"] = list(shas)             # card ids never start with _
    id_of = lambda name: (by_key.get(card_key(name)) or {}).get("id") if isinstance(name, str) and name else None
    archived = archived_cards(old_stats, id_of, stats, people=people, credited=credited,
                             author_of=lambda name: (by_key.get(card_key(name)) or {}).get("author"),
                             created_of=lambda name: (by_key.get(card_key(name)) or {}).get("created"))
    moved = redirects(archived, used_slugs, id_of)   # renamed cards: their old ids (pages, picks, hands) go on to the new one
    retired_into(morgue, archived)
    public_decks, private_decks = read_decks(cards, moved)
    swatch_list = swatches()
    palette = text_palette(cards, status_colors(data_dir), swatch_list)
    book = rulebook_chapters()[0]
    terms = read_terms(book)
    data = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": source_time(),              # edit.js: a publish is live once this reaches its commit's date
        "repo": CARD_REPO, "botRepo": BOT_REPO, "raw": RAW,
        "pins": {p: pin(p) for p in CARD_BACKS if pin(p)},    # deck.js: the card backs' pinned links
        "heavy": heavy_commits(commits),      # commit links: the commits GitHub can't show
        "cards": cards, "icons": icons, "iconVariants": icon_variants, "banlist": banlist, "tagMeanings": tag_meanings(book), "terms": terms,
        "swatches": swatch_list,              # the editor's colour palette (textcolor.js): the status and attribute colours
        "palette": palette,                   # the site's word colours (textcolor.js wordColors; the mock-up's status words)
        "thumbs": {**thumb_tags(), "v": version_tag()},   # app.js img(): thumbs/<img>-<w>-<tag>.avif; versionCopy: v
        # for the editor
        "branch": build_branch(), "files": {"edits": EDITS_PATH, "authors": AUTHORS_PATH, "banlist": BANLIST_PATH, "admins": ADMINS_PATH, "terms": TERMS_PATH,
                                            "profiles": PROFILES_DIR, "decks": DECKS_DIR, "logins": LOGINS_DIR},
        "admins": parse_admins(),
        "decks": {"public": len(public_decks), "private": len(private_decks)},     # the Deck builder page shows the public count; the list is decks.json
        "people": sorted(set(people.values()) | {e["author"] for e in cards if e.get("author")}, key=str.lower),
        "peopleMap": PEOPLE_AS_WRITTEN,
        **({"moved": moved} if moved else {}),     # app.js: a renamed card's old id -> its id (links, share codes)
        "morgue": morgue,                     # app.js: the Morgue chip's cards, outside every live list
    }
    profiles = read_profiles(cards, data["people"], moved)
    by_login = {p["login"].lower(): p for p in profiles}
    name_of = lambda key: (by_key.get(card_key(key)) or {}).get("name") or key
    row_of = login_rows(commits, people, by_login)   # a login's row, as contributions keys it
    revs = card_revisions(found, by_png, commits, people, by_login, row_of=row_of)
    log(f"revisions: {sum(n for v in revs.values() for n in v.values())} card image changes on {len(revs)} cards "
        f"({len(mass_passes(found))} mass-pass commits left out)")

    # the Changes page's Changelog and Database edits tabs: the card sync's events, the edit batches, archived cards
    since = int(time.time()) - CHANGELOG_DAYS * 86400
    events, manifest = read_changelog(data_dir)
    if events is None:
        warn(f"CARD_DATA_DIR {CARD_DATA_DIR} has no changelog folder; the Changelog tab shows no events")
    fields_by, stamped = {}, {}                   # the person pages' edits by field: all time; each commit's stamps
    try:
        every = edit_batches(edit_history(), people, by_login, id_of, name_of, 0, row_of, fields_by=fields_by, stamped=stamped)
        batches = {"batches": [b for b in every["batches"] if b["at"] >= since]}
    except Exception as e:                        # never a failed build
        warn(f"no edit batches: {type(e).__name__}: {e}")
        batches = {"batches": []}
        fields_by.clear()
        stamped.clear()
    contrib = contributions(cards, people, profiles, edits, commits, balance=balance, revisions=revs, archived=archived, fields_by=fields_by, row_of=row_of,
                            stamped=stamped)
    titles = titles_of(contrib["people"])
    person_of = {login.lower(): r for r in contrib["people"] for login in r["logins"]}        # a profile's login -> its contributions
    previews = {}                                 # u/<name>/ -> its link-preview text, for the share dialog too
    for p in profiles:
        n = sum(1 for c in cards if c.get("author") == p["author"] and not c.get("dup") and not c.get("hidden")) if p.get("author") else 0   # as cardsBy() counts
        r = person_of.get(p["login"].lower())
        previews[p["login"]] = profile_text(p, n, by_id, contrib_text(r, titles[r["key"]], with_cards=not p.get("author")) if r else "",
                                            cards_text(r["key"] if r else p.get("author"), cards))
    with_profile = {p["login"].lower() for p in profiles}
    for r in contrib["people"]:                   # a contributor without a profile, whose name no profile's page has
        if not any(login.lower() in with_profile for login in r["logins"] + [r["key"]]) and PAGE_KEY_RE.match(r["key"]):
            previews[r["key"]] = person_text([contrib_text(r, titles[r["key"]])], cards_text(r["key"], cards))
    contrib["previews"] = previews
    data["peopleCount"] = people_count(contrib["people"], profiles)      # the People tab's counter
    log(f"contributions: {len(contrib['people'])} people, {sum(r['edits'] for r in contrib['people'])} edit batches, "
        f"{sum(r['commits'] for r in contrib['people'])} card commits")

    changelog = {"days": CHANGELOG_DAYS, "repo": CARD_REPO, "source": manifest,
                 "events": site_events(events or [], id_of, since), "archived": archived, "edits": batches}
    log(f"changelog: {len(changelog['events'])} events" + ("" if events is not None else " (no changelog folder)") +
        f", {len(batches['batches'])} edit batches, {len(changelog['archived'])} archived cards")
    try:                                      # password files (read before cards.json: data.passwords opens the sign-in on Password)
        logins = read_logins()
    except Exception as e:                    # never a failed build
        warn(f"no password files: {type(e).__name__}: {e}")
        logins = []
    data["passwords"] = len(logins)
    os.makedirs(os.path.join(DIST, "data"))
    chapters, rule_images = rulebook_chapters()
    cover_sizes, cover_files = cover_copies(rule_images)
    shown, editing = editor_split(cards)
    recent = recent_texts(cards, history)     # Recently updated draws at once (versions: data/versions/ alone since 11-19)
    mentions = mention_lists(shown, data["icons"], data["iconVariants"])   # app.js derive() at boot
    files = {"cards.json": {**data, "cards": columns(shown), "recent": recent, **({"mentions": mentions} if mentions else {})}, EDITING_JSON: editing, "rules.json": {"chapters": chapters, "images": rule_images, **({"cover": cover_sizes} if cover_sizes else {})}, "history.json": history, "users.json": {"users": profiles},
             "contributions.json": contrib, "decks.json": {"generated": data["generated"], "decks": public_decks, "private": private_decks},
             "analytics.json": balance, **changelog_files(changelog), CARD_FONTS: font_use, **({"fonts.json": {"fonts": fonts}} if fonts else {})}
    files.update(changelog_heads(files, {c["id"]: c.get("name") for c in shown}))   # the Changelog's and Database edits' first screens
    blobs = {name: json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8") for name, obj in files.items()}
    for name, blob in blobs.items():
        with open(os.path.join(DIST, "data", name), "wb") as fh:
            fh.write(blob)
    try:                                      # password files: the sign-in's copy when GitHub's API can't be reached
        write_logins(os.path.join(DIST, "data", "logins"), logins)
    except Exception as e:                    # never a failed build
        warn(f"no password files written: {type(e).__name__}: {e}")
    details = {f"{cid}.json": json.dumps(rec, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
               for cid, rec in detail_files.items()}   # json.dumps: json.dump to a file is the slow pure-Python encoder
    if details:                               # one small file per card, fetched when its Details dropdown opens
        os.makedirs(os.path.join(DIST, "data", "details"))
        for name, blob in details.items():
            with open(os.path.join(DIST, "data", "details", name), "wb") as fh:
                fh.write(blob)
    per_card = version_files(versions, lambda cid: card_sections(cid, history, balance))   # one small file per card, fetched when it opens (Image versions, History, Balance)
    if per_card:
        os.makedirs(os.path.join(DIST, "data", "versions"))
        for name, blob in per_card.items():
            with open(os.path.join(DIST, "data", "versions", name), "wb") as fh:
                fh.write(blob)
    for part in ("img", "fonts"):             # the rulebook's pictures (the listed ones) and web fonts
        src = os.path.join(RULEBOOK, part)
        if os.path.isdir(src):
            os.makedirs(os.path.join(DIST, "rulebook", part))
            for name in os.listdir(src):
                if part == "fonts" or name in rule_images:
                    shutil.copyfile(os.path.join(src, name), os.path.join(DIST, "rulebook", part, name))
            for name, blob in cover_files.items() if part == "img" else ():
                with open(os.path.join(DIST, "rulebook", part, name), "wb") as fh:
                    fh.write(blob)
    log(f"cards: {len(cards)} ({sum(1 for c in cards if c.get('parsed') is False)} image only), {len(morgue)} in the Morgue, rulebook: {len(chapters)} chapters, {len(rule_images)} pictures, "
        f"icons: {len(set(i['file'] for i in icons.values()))}, banned: {sum(len(g['entries']) for g in banlist['groups'])}")
    game = game_text(cards, [{"name": f"{int(c['num'])}. {c['title']}" if int(c["num"]) else c["title"], "ability": rulebook_text(c["source"])}
                             for c in printed_chapters(chapters)], banlist, icons)
    with open(os.path.join(DIST, GAME_TXT), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(game)
    log(f"{GAME_TXT}: {len(game.encode())} bytes, about {round(len(game.split()) * 1.3)} tokens")
    tts = json.dumps(tts_details(cards, printed_chapters(chapters), icons, tag_meanings(chapters), palette, terms), ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(DIST, "data", TTS_JSON), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tts)
    log(f"{TTS_JSON}: {len(tts.encode())} bytes")

    # static files, stamped so browsers never mix an old script with new data: each asset by its content (and its imports'),
    # the data by its content without the build's clock, so a deploy that changed nothing keeps every URL (and the caches)
    assets_src = os.path.join(SITE, "assets")
    texts = {}
    for name in os.listdir(assets_src):
        with open(os.path.join(assets_src, name), encoding="utf-8") as fh:
            texts[name] = fh.read()
    texts["style.css"], sheets = split_css(texts["style.css"])   # the rulebook's and the editor's styles: sheets of their own
    texts.update({f"{n}.css": t for n, t in sheets.items()})
    assets = asset_stamps(texts)
    data = steady(files, blobs)
    folders = {"details/": details, "versions/": per_card}
    version, own = data_stamp(data, folders), data_stamps(data, folders)
    os.makedirs(os.path.join(DIST, "assets"))
    packed = bundle({name: text for name, text in texts.items() if name.endswith(".js")})   # with esbuild: one script and its chunks
    if packed:
        assets = {name: v for name, v in assets.items() if not name.endswith(".js")}
    served = minify({name: text for name, (_, text) in assets.items()}) or {name: text.encode("utf-8") for name, (_, text) in assets.items()}
    stamps = {name: stamp for name, (stamp, _) in assets.items()}
    hints, lazy = [], {}
    if packed:
        files, stamps[BUNDLE], hints, lazy = packed
        served.update(files)
    for name, blob in served.items():           # stamps hash the source (the bundle: its code and map): same source, same URL
        with open(os.path.join(DIST, "assets", name), "wb") as fh:
            fh.write(blob)
    favicons = {}
    for name in sorted(os.listdir(FAVICONS)) if os.path.isdir(FAVICONS) else ():
        with open(os.path.join(FAVICONS, name), "rb") as fh:
            blob = fh.read()
        with open(os.path.join(DIST, name), "wb") as fh:
            fh.write(blob)
        favicons[name] = stamp_of(blob)
    def url(m):                               # index.html's asset and data URLs
        name = m.group(1).removeprefix("assets/")
        return f'{m.group(1)}?v={stamps[name] if name in stamps else version}"'
    with open(os.path.join(SITE, "index.html"), encoding="utf-8") as fh:
        template = fh.read()
    if packed:                                # the bundle holds every module: no hints for them
        template = re.sub(r'<link rel="modulepreload" href="assets/(?!' + re.escape(BUNDLE) + r'")[\w-]+\.js">\n', "", template)
    template = re.sub(r'((?:assets/[\w-]+\.(?:js|css))|data/cards\.json)"', url, template).replace("<!--BUILD-->", version)
    template = re.sub(r'(href="|url\()([\w-]+\.png)(?=[")])', lambda m: f'{m[1]}{m[2]}?v={favicons[m[2]]}' if m[2] in favicons else m[0], template)   # every page's <base>: the root
    template = template.replace("<!--DATA-->", html.escape(json.dumps(own, separators=(",", ":"))))
    if packed:                                # the lazy chunks' list, after the bundle's hint
        tag = f'<link rel="modulepreload" href="assets/{BUNDLE}?v={stamps[BUNDLE]}">'
        if tag in template:
            template = template.replace(tag, tag + chunk_tags(lazy), 1)
        else:
            warn("index.html: no modulepreload for the bundle, so no chunks list: a first open loads chunk after chunk")
    sheet_urls = {n: f"assets/{n}.css?v={stamps[f'{n}.css']}" for n in sheets}
    template = re.sub(r'<link rel="stylesheet" href="assets/style\.css\?v=\w+">', lambda m: m[0] + sheet_tags(sheet_urls), template, count=1)
    page = stamp_of(template.encode("utf-8"))  # the page's stamp: build.txt's 2nd line (fresh.js)
    template = template.replace("<!--PAGE-->", page)
    share = template                          # share pages and d/: with the chunks app.js imports (not index.html: §33)
    if hints and tag in template:             # no ?v=: the URL app.js imports
        share = template.replace(tag, tag + "".join(f'\n<link rel="modulepreload" href="assets/{h}">' for h in hints), 1)
    banner = site_banner(cards, os.path.join(DIST, "og.jpg"))
    with open(os.path.join(DIST, "og.jpg"), "rb") as fh:        # link previews cache the image by URL: a new image, a new URL
        og_url = f"{SITE_URL}/og.jpg?v={stamp_of(fh.read())}" if SITE_URL else ""
    def og_tags(title, desc, url, image="", size=None, alt=""):
        tags = [f'<meta property="og:site_name" content="{SITE_NAME}">', '<meta property="og:type" content="website">',
                f'<meta property="og:title" content="{html.escape(title)}">', f'<meta property="og:description" content="{html.escape(desc)}">',
                f'<meta name="twitter:card" content="{"summary_large_image" if image else "summary"}">']
        if url:
            tags += [f'<meta property="og:url" content="{html.escape(url)}">', f'<link rel="canonical" href="{html.escape(url)}">']
        if image:
            tags.append(f'<meta property="og:image" content="{html.escape(image)}">')
            if size:
                tags += [f'<meta property="og:image:width" content="{size[0]}">', f'<meta property="og:image:height" content="{size[1]}">']
            if alt:
                tags.append(f'<meta property="og:image:alt" content="{html.escape(alt)}">')
        return "\n".join(tags)
    site_desc = "Every card, the rulebook, a starting-hand builder and stats."
    site_og = og_tags(f"{SITE_NAME} · Card Browser", site_desc, f"{SITE_URL}/" if SITE_URL else "", og_url, (1200, 630))
    with open(os.path.join(DIST, "index.html"), "w", encoding="utf-8") as fh:
        first = first_screen(cards, icons)
        index = inline_css(template, served["style.css"].decode("utf-8")).replace("<!--HEAD-->", '<base href="./">\n' + site_og + "\n" + grid_preload(cards, first and first[1], version, lazy, sheet_urls, own))
        fh.write(index.replace("</main>\n", f"</main>\n{first[0]}\n", 1) if first else index)
    with open(os.path.join(DIST, "404.html"), "w", encoding="utf-8") as fh:
        fh.write(template.replace("<!--HEAD-->", f'<base href="{SITE_URL}/">\n' + site_og))   # absolute: the 404 page can be served at any depth
    os.makedirs(os.path.join(DIST, "d"))                # shared hands: d/#/deck/<code>
    with open(os.path.join(DIST, "d", "index.html"), "w", encoding="utf-8") as fh:
        fh.write(share.replace("<!--HEAD-->", '<base href="../">\n' + og_tags(f"Shared starting hand · {SITE_NAME}",
                 "Open to see the hand, check it and save a copy.", f"{SITE_URL}/d/" if SITE_URL else "", og_url, (1200, 630))))
    default_meta = ('<meta name="theme-color" content="#0d0d0d">', '<meta name="description" content="Every Impossibility Simulator card, the rulebook and a starting-hand builder.">')
    if EMPTY_MODAL not in share:
        warn("index.html: no empty #modal, so card pages go without their picture (card_frame)")
    card_share = inline_css(share, served["style.css"].decode("utf-8"), "card pages")   # they draw the card before the scripts
    people = "".join(f'\n<link rel="preload" href="{h}" as="fetch" crossorigin>' if r == "preload" else f'\n<link rel="modulepreload" href="{h}">'
                     for r, h, *_ in early_hints(*PEOPLE, version, own, lazy))
    person_share = re.sub(r'<link rel="stylesheet" href="assets/style\.css\?v=\w+">', lambda m: m[0] + people, share, count=1)   # after it: first paint first
    def share_page(parts, head, modal=""):
        """DIST/<parts>/index.html: the app with its own <head> (<base> climbs back to the site root); modal: #modal's markup.
        A card page (c/) has style.css inline; a person page (u/) preloads People's files and chunks."""
        page = {"c": card_share, "u": person_share}.get(parts[0], share).replace("<!--HEAD-->", "\n".join([f'<base href="{"../" * len(parts)}">'] + head)).replace("<title>Impossibility Simulator · Card Browser</title>", "")
        for tag in default_meta:
            page = page.replace(tag, "")
        if modal:
            page = page.replace(EMPTY_MODAL, modal, 1)
        os.makedirs(os.path.join(DIST, *parts), exist_ok=True)
        with open(os.path.join(DIST, *parts, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(page)
    def og_image(c):
        """The card's PNG on raw GitHub at its last change (pin), else at the build's commit: a new picture, a new URL.
        No size: the PNG isn't downloaded (link previews measure it). A Morgue entry from Discord: its pic, with its size."""
        if c.get("png") not in tree:
            pic = c.get("pic") or ""
            pic = pic if "://" in pic else f"{SITE_URL}/{quote(pic)}" if pic and SITE_URL else ""   # else under dist/history
            return pic, ((c["tw"], c["th"]) if pic and c.get("tw") and c.get("th") else None)
        at = pin(c["png"])
        return (f"https://raw.githubusercontent.com/{CARD_REPO}/{at}/" if at else card_raw()) + quote(c["png"]), None
    for c in cards + morgue:
        if c.get("hidden"):
            continue
        desc, (image, size), frame = share_text(c), og_image(c), card_frame(c)
        share_page(("c", c["id"]), [
            *([f'<link rel="preload" as="image" imagesrcset="{card_view_srcset(c)}" imagesizes="{CARD_VIEW_SIZES}" fetchpriority="high">'] if frame   # card_frame's picture; no href: no wrong guess without imagesrcset
              else [f'<link rel="preload" as="image" href="thumbs/{c["img"]}-720-{thumb_tag(720)}.avif" fetchpriority="high">'] if c.get("img")   # the dialog's picture (app.js placeholderOf)
              else [f'<link rel="preload" as="image" href="{html.escape(c["pic"])}" fetchpriority="high">'] if c.get("pic") else []),   # a Morgue entry from Discord's (morgueFirst)
            *([f'<link rel="preload" as="font" type="font/woff2" href="{BADGE_FONT}" crossorigin>'] if has_badges(c.get("ability") or "") else []),   # its badges' labels
            og_tags(c["name"], desc, f"{SITE_URL}/c/{c['id']}/" if SITE_URL else "", image, size, f"{c['name']} card"),
            f'<meta name="theme-color" content="{c.get("color") or "#3987e5"}">',
            f'<meta name="description" content="{html.escape(desc)}">',
            f'<title>{html.escape(c["name"])} · {SITE_NAME}</title>',
        ], frame)
    for slug, target in moved.items():
        os.makedirs(os.path.join(DIST, "c", slug), exist_ok=True)
        with open(os.path.join(DIST, "c", slug, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(redirect_page(target, SITE_URL))
    if moved:
        log(f"redirects: {len(moved)} renamed cards' old pages")
    for p in profiles:                            # u/<login>/: the favourite card as the preview image, else the site banner
        desc = previews[p["login"]]
        fav = by_id.get(p.get("favourite") or "")
        image, size = og_image(fav) if fav and fav.get("img") else ((og_url, (1200, 630)) if SITE_URL else ("", None))
        share_page(("u", p["login"]), [
            og_tags(p["login"], desc, f"{SITE_URL}/u/{p['login']}/" if SITE_URL else "", image, size, f"{fav['name']} card" if fav else ""),
            f'<meta name="theme-color" content="{(fav or {}).get("color") or "#3987e5"}">',
            f'<meta name="description" content="{html.escape(desc)}">',
            f'<title>{html.escape(p["login"])} · {SITE_NAME}</title>',
        ])
    for r in contrib["people"]:                   # u/<key>/ for a contributor without a profile: the same page, the site banner as its image
        if r["key"] not in previews or r["key"].lower() in with_profile:
            continue
        desc = previews[r["key"]]
        share_page(("u", r["key"]), [
            og_tags(r["key"], desc, f"{SITE_URL}/u/{r['key']}/" if SITE_URL else "", og_url, (1200, 630)),
            '<meta name="theme-color" content="#3987e5">',
            f'<meta name="description" content="{html.escape(desc)}">',
            f'<title>{html.escape(r["key"])} · {SITE_NAME}</title>',
        ])
    os.makedirs(OG_CACHE, exist_ok=True)
    montages = set()
    for d in public_decks:                        # decks/<owner>/<slug>/: a montage of its first cards, else one card, else the site banner
        hand = deck_cards(d, by_id)
        picks = [c for c in hand if c.get("img")][:OG_DECK_CARDS]
        pic = picks[0] if picks else (hand[0] if hand else None)
        desc, title = deck_text(d, by_id), f"{d['name']} by {d['owner']}"
        image, size = og_image(pic) if pic and pic.get("img") else ((og_url, (1200, 630)) if SITE_URL else ("", None))
        alt = f"{pic['name']} card" if pic and pic.get("img") else ""
        if SITE_URL and len(picks) > 1:
            try:
                key, cached = deck_montage(picks)
                os.makedirs(os.path.join(DIST, "decks", d["owner"], d["slug"]), exist_ok=True)
                link_or_copy(cached, os.path.join(DIST, "decks", d["owner"], d["slug"], f"og-{key}.jpg"))
                montages.add(f"{key}.jpg")
                image, size, alt = f"{SITE_URL}/decks/{d['owner']}/{d['slug']}/og-{key}.jpg", (1200, 630), ", ".join(c["name"] for c in picks)
            except Exception as err:              # one card instead
                warn(f"deck {d['owner']}/{d['slug']}: no preview montage ({err})")
        share_page(("decks", d["owner"], d["slug"]), [
            f'<meta name="deck" content="{html.escape(d["owner"])}/{d["slug"]}">',
            og_tags(title, desc, f"{SITE_URL}/decks/{d['owner']}/{d['slug']}/" if SITE_URL else "", image, size, alt),
            f'<meta name="theme-color" content="{(pic or {}).get("color") or "#3987e5"}">',
            f'<meta name="description" content="{html.escape(desc)}">',
            f'<title>{html.escape(title)} · {SITE_NAME}</title>',
        ])
    for n in os.listdir(OG_CACHE) if SITE_URL else []:   # no montages without SITE_URL: keep the cache
        if n not in montages and n != banner:     # site.yml saves the cache under these names, so only the ones in use
            os.remove(os.path.join(OG_CACHE, n))
    if montages:
        log(f"deck previews: {len(montages)} montages")
    with open(os.path.join(DIST, BUILD_TXT), "w", encoding="utf-8") as fh:
        fh.write(dist_digest(data) + "\n" + page + "\n")
    log(f"site written to {DIST} (build {version}, {time.time() - started:.0f}s)")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--images"]:             # site.yml Images start: --images <commit> <stop file>
        sys.exit(early_images(*sys.argv[2:4]))
    if sys.argv[1:2] == ["--versions"]:           # site.yml versions job: --versions <VERSION_LIST's file>
        publish_versions(sys.argv[2])
        sys.exit(0)
    sys.exit(main())
