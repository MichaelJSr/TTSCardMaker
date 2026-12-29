"""The global script (TTS/Global.lua, as written into the save) against a mock TTS API (lupa, Lua 5.2), on the save's own
objects and hand zones, with adversarial cases.

    lua_mock.py [save.json] [script.lua]     (the repo's save: the checkout's Global.lua; script.lua: that instead)

Checks: Lua 5.2 / MoonSharp syntax only; no Lua patterns (every find, match, gmatch and gsub with a magic character and
no plain flag is caught as it runs: MoonSharp fails long ones with "pattern too complex"); handlers are TTS events, none
per frame; loading does nothing by itself and builds no UI; teams Red/Orange/Green -> Hearts, Blue/Purple/Pink -> Clubs,
other seats None, Grey/Black untouched; hand zones shared on a side (a free seat's zones go to its first seated
teammate and come back when someone sits there, kept through a save and load; other seats' zones never move); a
creature's or auxiliary creature's card (by its picture's folder) scaled 3,1,3 three frames after leaving a container, no
other; turn markers cycle on a flip only; card details, the
rulebook panel (a search lists the pages its words name first, then those with a section heading as typed (pages.json "h":
"item shop" Shops), then those with them as whole words, then the rest; a terms-index word (tts.json spellings) its words
first, on its section's page; a word
without punctuation also in the text without it: "nme" finds N.M.E.; a timing tag as typed: "(-1/1CD)" finds the book's
−1/1CD, a numbered one no page holds its X row: "(3CD)" XCD; each row's lines within its button) and the card finder (aliases, plurals, "status effects", "1 star" the 1★ cards only, "food", a series
word's start, every name typed with or without its punctuation listed first, cards where a word starts one of theirs before
those holding it inside a longer word: "buff" before "debuff"; a word that starts no card's name, kind, type, tag or series: also the cards whose ability
holds it, "piercing", or its term, "life steal", never a word only across a line break; "burn" names only) on the
website's data/tts.json and the repo's TTS/Rulebook/pages.json (fetched at the commit of the rulebook PDF's link, the
PDF on the table before the Rulebooks bag's, else at main; one refused or failed: the host told once, a click that needs
it why nothing opens; the seated
players' panels built once the data is in, a player seated later's a moment after, none on use; the save's own UI kept, every id set exists, every onClick a function, spawns into the hand
face down (at the pointer on a seat without one, once the card has gone), Rules buttons and searches turn the PDF to the right page, hidden cards stay hidden (a teammate's hand shown); the name plain,
the ability in the website's palette (tts.json ac), every "<" of a text kept from starting a tag; every card's details at each
size: the text only the kind line, the stats and the ability (no rule sections, no ban), each chapter a whole Rules button, rows
fit, each "+ name" spawns its card; the ability laid out line by line as one text would draw it, each status word, timing
tag and creature or minion type word with its rule on hover (wrapped to the text's width), each terms-index word (w) its
definition while the rows last, a type word in its type's colour (tts.json types ic); a button's tooltip only on a name cut short (its whole name), above every row of buttons;
every tooltip in the opaque style (TIP)); each deck button a copy of the full deck, every card at its count in the save's
piles.
Data: $TTS_DETAILS (a tts.json file), else the live website. Exits 1 on a failure.
"""
import json
import os
import re
import sys
from collections import Counter
from urllib.parse import quote, unquote
from urllib.request import urlopen

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checks_env import REPO, SAVE, SITE_URL, need_lupa, save_arg  # noqa: E402

need_lupa()
import lupa.lua52 as lupa  # noqa: E402

SEATS = ["White", "Brown", "Red", "Orange", "Yellow", "Green", "Teal", "Blue", "Purple", "Pink"]
TEAM = {"Red": "Hearts", "Orange": "Hearts", "Green": "Hearts", "Blue": "Clubs", "Purple": "Clubs", "Pink": "Clubs"}
SIDE = {"Hearts": ["Red", "Orange", "Green"], "Clubs": ["Blue", "Purple", "Pink"]}
TTS_TEAMS = {"None", "Clubs", "Diamonds", "Hearts", "Spades", "Jokers"}
TTS_EVENTS = {
    "onLoad", "onSave", "onUpdate", "onFixedUpdate", "onChat", "onExternalMessage", "onBlindfold", "onPlayerAction",
    "onPlayerChangeColor", "onPlayerChangeTeam", "onPlayerConnect", "onPlayerDisconnect", "onPlayerHotkey",
    "onPlayerPing", "onPlayerTurn", "onObjectCollisionEnter", "onObjectCollisionExit", "onObjectCollisionStay",
    "onObjectDestroy", "onObjectDrop", "onObjectEnterContainer", "onObjectEnterZone", "onObjectFlick", "onObjectHover",
    "onObjectLeaveContainer", "onObjectLeaveZone", "onObjectLoopingEffect", "onObjectNumberTyped", "onObjectPageChange",
    "onObjectPeek", "onObjectPickUp", "onObjectRandomize", "onObjectRotate", "onObjectSearchEnd", "onObjectSearchStart",
    "onObjectSpawn", "onObjectStateChange", "onObjectTriggerEffect", "onScriptingButtonDown", "onScriptingButtonUp",
    "onZoneGroupSort"}
NEEDED = {"onLoad", "onSave", "onPlayerChangeColor", "onPlayerDisconnect", "onObjectLeaveContainer", "onObjectSpawn",
          "onObjectEnterZone", "onObjectRotate"}
PER_FRAME = {"onUpdate", "onFixedUpdate"}
RAW = "https://raw.githubusercontent.com/MichaelJSr/TTSCardMaker/"
LINK = re.compile(re.escape(RAW) + r"[^/]+/(.+)")
REF = re.compile(re.escape(RAW) + r"([^/]+)/")
LARGE = ("Creatures/", "Auxiliary/Creatures/")              # Global.lua isLarge
NOT_52 = [(r"//", "integer division"), (r"\bgoto\b", "goto"), (r"::", "label"), (r"&", "bitwise and"),
          (r"\|", "bitwise or"), (r"~(?!=)", "bitwise not/xor"), (r"<<|>>", "shift"), (r"\butf8\.", "utf8 lib"),
          (r"\bmath\.(type|tointeger|ult)\b", "5.3 math"), (r"\bstring\.(pack|unpack|packsize)\b", "5.3 string"),
          (r"\btable\.move\b", "5.3 table.move")]
GUARD = r"""
local raw = {find = string.find, match = string.match, gmatch = string.gmatch, gsub = string.gsub}
PATTERN_HITS = {}
local function note(fn, s, p)
    if type(p) == "string" and raw.find(p, "[%^%$%(%)%%%.%[%]%*%+%-%?]") then
        table.insert(PATTERN_HITS, fn .. "('" .. p .. "') over " .. #tostring(s) .. " characters")
    end
end
string.find = function(s, p, i, plain) if not plain then note("find", s, p) end return raw.find(s, p, i, plain) end
string.match = function(s, p, i) note("match", s, p) return raw.match(s, p, i) end
string.gmatch = function(s, p) note("gmatch", s, p) return raw.gmatch(s, p) end
string.gsub = function(s, p, r, n) note("gsub", s, p) return raw.gsub(s, p, r, n) end
"""

failures = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        failures.append(what)


def code_only(src):
    """Source with comments and string contents blanked; also returns the strings."""
    out, strings, i = [], [], 0
    while i < len(src):
        long = re.match(r"(--)?\[(=*)\[", src[i:])
        if long:
            end = src.find("]" + long.group(2) + "]", i)
            end = len(src) if end < 0 else end + len(long.group(2)) + 2
            if not long.group(1):
                strings.append(src[i:end])
            out.append(" ")
            i = end
        elif src.startswith("--", i):
            end = src.find("\n", i)
            i = len(src) if end < 0 else end
        elif src[i] in "\"'":
            j = i + 1
            while j < len(src) and src[j] != src[i]:
                j += 2 if src[j] == "\\" else 1
            strings.append(src[i:j + 1])
            out.append('""')
            i = j + 1
        else:
            out.append(src[i])
            i += 1
    return "".join(out), strings


def walk(objs):
    for o in objs or []:
        yield o
        yield from walk(o.get("ContainedObjects"))


def pdf_ref(save):
    """The ref of the Rulebooks bag's PDF link (its Custom_PDF's PDFUrl), or None."""
    for bag in save.get("ObjectStates") or []:
        if bag.get("Nickname") == "Rulebooks" and str(bag.get("Name", "")).endswith("Bag"):
            for o in bag.get("ContainedObjects") or []:
                m = REF.match((o.get("CustomPDF") or {}).get("PDFUrl") or "") if o.get("Name") == "Custom_PDF" else None
                if m:
                    return m.group(1)
    return None


def face_path(d):
    deck = d.get("CustomDeck") or {}
    entry = deck.get(str((d.get("CardID") or 0) // 100)) or next(iter(deck.values()), {})
    m = LINK.match(entry.get("FaceURL") or "")
    return unquote(m.group(1)) if m else None


def kind(name):
    if name in ("Card", "CardCustom"):
        return "Card"
    if name in ("Deck", "DeckCustom"):
        return "Deck"
    if name == "Infinite_Bag":
        return "Infinite"
    if name.endswith("Bag"):
        return "Bag"
    return {"HandTrigger": "Hand"}.get(name, "Generic")


class Player:
    def __init__(self, world, color):
        self._w, self.color, self.seated, self.steam_name, self._team = world, color, False, "", "None"
        self.host = False

    @property
    def team(self):
        return self._team

    @team.setter
    def team(self, value):
        if self.color in ("Grey", "Black"):
            raise RuntimeError(f"team set on {self.color}")
        if value not in TTS_TEAMS:
            raise RuntimeError(f"invalid team {value!r}")
        self._team = value
        self._w.log.append(("team", self.color, value))

    def broadcast(self, message, color=None):
        self._w.told.append((self.color, message))

    def getHandCount(self):                                 # the hand zones this seat holds
        return sum(z.owner == self.color for z in self._w.zones)

    def getHandObjects(self, index=1):                      # zone index's (hands[(color, i)] past 1); no zone: an error
        if self.color not in self._w.hands and self.color not in {z.owner for z in self._w.zones}:
            raise RuntimeError("Object reference not set to an instance of an object")
        return self._w.lua.table_from(self._w.hands.get(self.color if index == 1 else (self.color, index), []))

    def getPointerPosition(self):
        return self._w.vec(4, 1, 4)

    def getHandTransform(self, index=1):                   # None on a seat without a hand zone, as TTS
        if self.color not in {z.owner for z in self._w.zones}:
            return None
        i = SEATS.index(self.color)
        return self._w.to_lua({"position": {"x": i * 3.0, "y": 1.0, "z": -20.0}, "rotation": {"x": 0, "y": 30.0 * i, "z": 0}})


class Book:
    def __init__(self, world):
        self._w = world

    def setPage(self, n):
        self._w.log.append(("page", n))


class Obj:
    def __init__(self, world, name, nickname="", guid="", data=None):
        self._w, self.name, self.type, self._name, self._guid = world, name, kind(name), nickname, guid
        self._data, self.destroyed, self.is_face_down, self.Book = data or {}, False, False, None
        self.pos = (1, 1, 1)
        self.scale = tuple((self._data.get("Transform") or {}).get(f"scale{k}", 1.0) for k in "XYZ")
        if name == "Custom_PDF":
            self.Book = Book(world)

    @classmethod
    def of(cls, world, d):
        o = cls(world, d.get("Name", ""), d.get("Nickname", ""), d.get("GUID", ""), d)
        o.is_face_down = bool((d.get("Transform") or {}).get("rotZ", 0) % 360 == 180)
        return o

    def getName(self):
        return self._name

    def getGUID(self):
        return self._guid

    def isDestroyed(self):
        return self.destroyed

    def setScale(self, v):
        if self.destroyed:
            raise RuntimeError("setScale on a destroyed object")
        self.scale = tuple(self._w.from_lua(v))
        self._w.log.append(("scale", self._guid, self.scale))

    def getScale(self):
        return self._w.vec(*self.scale)

    def setName(self, n):
        self._name = n
        self._w.log.append(("name", self._guid, n))

    def setColorTint(self, t):
        self._w.log.append(("tint", self._guid, tuple(self._w.from_lua(t))))

    def addContextMenuItem(self, label, fn):
        self._w.menus.setdefault(self, []).append((label, fn))

    def getCustomObject(self):                              # a deck's Card answers {}: the script reads its CustomDeck
        url = None
        if self.name == "CardCustom":
            deck = self._data.get("CustomDeck") or {}
            url = (deck.get(str((self._data.get("CardID") or 0) // 100)) or {}).get("FaceURL")
        return self._w.to_lua({"face": url} if url else {})

    def getData(self):
        return self._w.to_lua(self._data)

    def getPosition(self):
        return self._w.vec(*self.pos)

    def getRotation(self):
        return self._w.vec(0, 180, 0)

    def getObjects(self):
        return self._w.to_lua([{"name": c.get("Nickname", ""), "guid": c.get("GUID", "")}
                               for c in self._data.get("ContainedObjects") or []])

    def takeObject(self, params):
        guid = params["guid"]
        kids = self._data.get("ContainedObjects") or []
        d = next(c for c in kids if c.get("GUID") == guid)
        self._data["ContainedObjects"] = [c for c in kids if c is not d]
        o = Obj.of(self._w, d)
        self._w.objects.append(o)
        self._w.log.append(("take", guid))
        if params["callback_function"]:
            params["callback_function"](o)
        return o


class Zone(Obj):
    def __init__(self, world, guid, owner, transform=None):
        super().__init__(world, "HandTrigger", "", guid)
        self.owner, self._t = owner, transform or {}
        self.pos = (self._t.get("posX", 0), self._t.get("posY", 0), self._t.get("posZ", 0))

    def getRotation(self):
        return self._w.vec(0, self._t.get("rotY", 0), 0)

    def getScale(self):
        return self._w.vec(self._t.get("scaleX", 1), self._t.get("scaleY", 1), self._t.get("scaleZ", 1))

    def getData(self):
        return self._w.to_lua({"FogColor": self.owner})

    def setValue(self, color):
        self.owner = color
        self._w.log.append(("zone", self._guid, color))


class Hands:
    def __init__(self, world):
        self._w = world

    def getHands(self):
        return self._w.lua.table_from(self._w.zones)


class UI:
    def __init__(self, world, base):
        self._w, self.base, self.builds, self.ids, self.attrs, self.values, self.unknown = world, base, [], {}, {}, {}, []
        self._busy = 0
        self.calls = 0                                      # setAttribute(s) and setValue calls: what crosses into the game

    @property
    def loading(self):                                      # busy for a few reads after a build, as TTS loads it
        self._busy = max(0, self._busy - 1)
        return self._busy > 0

    def getXmlTable(self):
        return self._w.to_lua(self.base)

    def setXmlTable(self, t):
        xml = self._w.from_lua(t)
        self.builds.append(xml)
        self.ids, self.attrs, self.values, self._busy = {}, {}, {}, 3
        def visit(e):
            a = e.get("attributes") or {}
            if "id" in a:
                self.ids[a["id"]] = self.ids.get(a["id"], 0) + 1
                self.attrs[a["id"]] = {k: str(v) for k, v in a.items()}
                self.values[a["id"]] = e.get("value", "")
            for c in e.get("children") or []:
                visit(c)
        for e in xml:
            visit(e)

    def setAttribute(self, id, key, value):
        if id not in self.ids:
            self.unknown.append(f"setAttribute({id!r}, {key!r})")
        self.attrs.setdefault(id, {})[key] = str(value)
        self.calls += 1

    def setAttributes(self, id, data):
        data = self._w.from_lua(data)
        for key, value in data.items():
            self.setAttribute(id, key, value)
        self.calls += 1 - len(data)

    def setValue(self, id, value):
        if id not in self.ids:
            self.unknown.append(f"setValue({id!r})")
        self.values[id] = value
        self.calls += 1

    def on(self, id):
        return self.attrs.get(id, {}).get("active") == "true"

    def text(self, id):
        return self.attrs.get(id, {}).get("text", "")


class Wait:
    LIMIT = 1000    # callbacks one flush may run: a callback that keeps re-arming a wait would otherwise never end

    def __init__(self, world):
        self._w, self.queue = world, []

    def time(self, fn, seconds, reps=1):
        self._w.log.append(("wait.time", seconds))
        self.queue.append(fn)

    def frames(self, fn, frames=1):
        self._w.log.append(("wait.frames", frames))
        self.queue.append(fn)

    def condition(self, fn, cond, timeout=None, on_timeout=None):
        tries = [0]
        def poll():
            if cond():
                fn()
            elif tries[0] < 50:
                tries[0] += 1
                self.queue.append(poll)
            elif on_timeout:
                on_timeout()
        self.queue.append(poll)

    def flush(self):
        for _ in range(self.LIMIT):
            if not self.queue:
                return
            self.queue.pop(0)()
        self.queue.clear()
        raise RuntimeError(f"waits still queued after {self.LIMIT} callbacks (one keeps re-arming itself?)")


class World:
    """One table: a Lua runtime with the mock TTS API around the save's objects, the script loaded."""

    def __init__(self, script, save, zones, base_ui=()):
        self.log, self.shout, self.told, self.logs, self.prints = [], [], [], [], []
        self.menus, self.table_menu, self.spawns, self.web, self.hands = {}, {}, [], [], {}
        self.lua = lupa.LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute("collectgarbage('stop')")          # lupa 2.8's wrapper cache can hand back another object after a collection
        g = self.g = self.lua.globals()
        self.wait, self.ui = Wait(self), UI(self, list(base_ui))
        self.players = {c: Player(self, c) for c in SEATS + ["Grey", "Black"]}
        self.objects = [Obj.of(self, d) for d in save.get("ObjectStates") or [] if d.get("Name") != "HandTrigger"]
        where = {o.get("GUID"): o.get("Transform") for o in walk(save.get("ObjectStates")) if o.get("Name") == "HandTrigger"}
        self.zones = [Zone(self, guid, owner, where.get(guid)) for guid, owner in zones]
        g.Player = self.lua.table_from({**self.players, "getPlayers": lambda: self.lua.table_from(
            [p for p in self.players.values() if p.seated])})
        g.Wait, g.UI, g.Hands = self.wait, self.ui, Hands(self)
        g.JSON = self.lua.table_from({"decode": lambda s: self.to_lua(json.loads(s)),
                                      "encode": lambda t: json.dumps(self.from_lua(t))})
        g.WebRequest = self.lua.table_from({"get": lambda url, cb: self.web.append((url, cb))})
        g.broadcastToAll = lambda msg, color=None: self.shout.append(msg)
        g.broadcastToColor = lambda msg, who, color=None: self.told.append((who, msg))
        g.printToAll = lambda msg, color=None: self.prints.append(msg)
        g.printToColor = lambda msg, who, color=None: self.prints.append(msg)
        g.print = lambda *a: self.prints.append(" ".join(map(str, a)))
        g.log = lambda *a: self.logs.append(" ".join(map(str, a)))
        g.getSeatedPlayers = lambda: self.lua.table_from([c for c, p in self.players.items() if p.seated and c not in ("Grey", "Black")])
        g.getObjects = lambda: self.lua.table_from(self.objects)
        g.getObjectFromGUID = lambda guid: next((o for o in self.objects + self.zones if o.getGUID() == guid), None)
        g.addContextMenuItem = lambda label, fn: self.table_menu.__setitem__(label, fn)
        g.spawnObjectData = self.spawn
        self.lua.execute(GUARD)
        self.before = set(g.keys())
        self.lua.execute(script)
        self.defined = set(g.keys()) - self.before
        self.lua.execute("setmetatable(_G, {__index = function(_, k) error('undefined global ' .. tostring(k), 2) end})")

    def to_lua(self, v):
        if isinstance(v, dict):
            return self.lua.table_from({k: self.to_lua(x) for k, x in v.items()})
        if isinstance(v, (list, tuple)):
            return self.lua.table_from([self.to_lua(x) for x in v])
        return v

    def from_lua(self, v):
        if lupa.lua_type(v) != "table":
            return v
        items = sorted(v.items(), key=lambda kv: (not isinstance(kv[0], int), str(kv[0]) if not isinstance(kv[0], int) else kv[0]))
        if [k for k, _ in items] == list(range(1, len(items) + 1)):
            return [self.from_lua(x) for _, x in items]
        return {k: self.from_lua(x) for k, x in items}

    def vec(self, x, y, z):
        return self.lua.table_from({"x": x, "y": y, "z": z})

    def spawn(self, params):
        p = {k: self.from_lua(params[k]) for k in ("data", "position", "rotation", "scale")}
        self.spawns.append(p)
        o = Obj.of(self, p["data"])
        if params["callback_function"]:
            params["callback_function"](o)
        return o

    def call(self, name, *args):
        fn = self.g[name] if name in self.defined else None
        if fn is None:
            check(False, f"{name} defined")
            return
        try:
            fn(*args)
            self.wait.flush()
        except (lupa.LuaError, RuntimeError) as e:
            self.wait.queue.clear()
            check(False, f"{name}{args}: {e}")

    def run(self, fn, *args, what=""):
        try:
            fn(*args)
            self.wait.flush()
        except (lupa.LuaError, RuntimeError) as e:
            self.wait.queue.clear()
            check(False, f"{what}: {e}")

    def seat(self, *colors):
        for c, p in self.players.items():
            p.seated = c in colors
            p.steam_name = p.steam_name or f"P{c}"

    def respond(self, details, pages):
        for url, cb in self.web:
            text = pages if "pages.json" in url else details
            res = {"is_error": text is None, "error": "offline", "text": text or ""}
            self.run(cb, self.to_lua(res), what=f"WebRequest {url}")
        self.web.clear()

    def team_events(self):
        return [e[1:] for e in self.log if e[0] == "team"]

    def zone_calls(self):
        return [e[1:] for e in self.log if e[0] == "zone"]

    def owners(self):
        return {z.getGUID(): z.owner for z in self.zones}


def expected_owners(homes, seated):
    """Each zone's owner: its own seat when seated or not on a side, else the side's first seated seat, else its own."""
    out = {}
    for guid, home in homes.items():
        owner = home
        if home in TEAM and home not in seated:
            owner = next((c for c in SIDE[TEAM[home]] if c in seated), home)
        out[guid] = owner
    return out


def chapters_of(card, d):
    out = []
    def add(i):
        if i and i not in out and i in d["chapters"]:
            out.append(i)
    if card.get("g"):
        add("timing-tags")
    for t in card.get("t") or []:
        add((d["types"].get(t) or {}).get("c"))
    if card.get("x"):
        add("status-effects")
    for i in card.get("r") or []:
        add(i)
    return out


def plain(text):                                            # Global.lua plain: a "<" never starts a tag
    return text.replace("<", "<<b></b>")


def spots(text, pieces, use):                                # Global.lua spots: each piece the nth find after the last, where
    out, at = [], 0                                          # use(value) isn't None: [(start, end, that)]
    for p in pieces or []:
        v, s = use(p[1]) if isinstance(p, list) and len(p) > 1 and isinstance(p[0], str) and p[0] else None, at - 1
        if v is None:
            continue
        for _ in range(max(1, int(p[2]) if len(p) > 2 else 1)):
            s = text.find(p[0], s + 1)
            if s < 0:
                break
        if s >= 0:
            at = s + len(p[0])
            out.append((s, at, v))
    return out


def colour_of(c):
    return c if re.fullmatch(r"#[0-9a-f]{6}", str(c)) else None


def painted(text, pieces):                                  # Global.lua painted
    out, at = [], 0
    for s, e, c in spots(text, pieces, colour_of):
        out.append(f"{plain(text[at:s])}<color={c}>{plain(text[s:e])}</color>")
        at = e
    return "".join(out) + plain(text[at:])


TERM_INK = "#bae6fd"


def with_terms(card, d, n):                                 # Global.lua abilitySpots: the card with its first n terms (w) among
    text, told = card.get("a") or "", []                    # its coloured pieces (ac), and their hovers, told: [(piece, colour, name, definition)]
    at = [[s, e, c, text[s:e] in d["statuses"]] for s, e, c in spots(text, card.get("ac"), colour_of)]
    terms = d.get("terms") or {}
    for s, e, name in spots(text, card.get("w"), lambda k: k if isinstance(terms.get(k), str) else None)[:n]:
        on = next((p for p in at if s < p[1] and e > p[0]), None)
        if on is None:
            at.append(on := [s, e, TERM_INK, False])
        elif on[3] or s < on[0] or e > on[1]:
            continue
        on[3] = True
        told.append((text[on[0]:on[1]], on[2], name, terms[name]))
    pieces, after = [], 0
    for s, e, c, _ in sorted(at):
        nth, j = 1, text.find(text[s:e], after)
        while j != s:
            nth, j = nth + 1, text.find(text[s:e], j + 1)
        pieces.append([text[s:e], c, nth])
        after = e
    return {**card, "ac": pieces, "told": told}


def offset_y(ui, i):
    return -float(ui.attrs[i].get("offsetXY", "0 0").split()[1])


def pool(ui, panel):                                        # the ability's plain lines, rows and each row's texts (ids)
    got = getattr(ui, "_pools", None)
    if not got or got[0] is not ui.ids:                     # ids change only with a build (a new dict)
        got = ui._pools = (ui.ids, {})
    if panel not in got[1]:                                 # one pass over the ids
        al, rows, texts, pre = [], {}, {}, panel + "_a"
        pat = re.compile(rf"({re.escape(panel)}_a([ls])\d+)(?:_(\d+))?")
        for i in ui.ids:
            m = pat.fullmatch(i) if i.startswith(pre) else None
            if not m:
                continue
            if m.group(3):
                if m.group(2) == "s":
                    texts.setdefault(m.group(1), []).append(i)
            elif m.group(2) == "l":
                al.append(i)
            else:
                rows[i] = []
        for i in rows:
            rows[i] = sorted(texts.get(i, []), key=lambda j: int(j.rsplit("_", 1)[1]))
        got[1][panel] = al, rows
    return got[1][panel]


def ability_lines(ui, panel):                               # the ability's laid-out lines, top down:
    memo = getattr(ui, "_lines", None)                      # the same until the UI next changes
    if memo and memo[0] is ui.ids and memo[1:3] == (ui.calls, panel):
        return memo[3]
    ui._lines = (ui.ids, ui.calls, panel, _ability_lines(ui, panel))
    return ui._lines[3]


def _ability_lines(ui, panel):
    out, (al, rows) = [], pool(ui, panel)                   # [(y, [(text, tooltip)], row id or None)]
    for i in al:
        if ui.on(i):
            out.append((offset_y(ui, i), [(ui.values.get(i) or "", "")], None))
    for row, texts in rows.items():
        if ui.on(row):
            out.append((offset_y(ui, row), [(ui.values.get(j) or "", ui.attrs[j].get("tooltip") or "") for j in texts if ui.on(j)], row))
    return sorted(out)


def panel_text(ui, panel):                                  # the details as one text (the ability's lines joined)
    head, lines = ui.values.get(f"{panel}_text") or "", ability_lines(ui, panel)
    if not lines:
        return head
    return head + "\n\n" + "\n".join(" ".join(t for t, _ in els) for _, els, _ in lines)


RICH = re.compile(r"<color=(#[0-9a-fA-F]{6})>|</color>|<b>|</b>")


def drawn(rich):                                            # rich text as drawn: [(char, colour, bold)], tags gone
    out, colours, bold, i = [], [None], 0, 0
    while i < len(rich):
        m = RICH.match(rich, i) if rich[i] == "<" else None
        if m:
            t = m.group(0)
            if m.group(1):
                colours.append(m.group(1))
            elif t == "</color>":
                colours.pop() if len(colours) > 1 else None
            else:
                bold += 1 if t == "<b>" else -1
            i = m.end()
        else:
            out.append((rich[i], colours[-1], bold > 0))
            i += 1
    return out


BADGE = {"turn": "#60a5fa", "any": "#a78bfa", "forced": "#f87171", "trigger": "#fbbf24", "neutral": "#cbd5e1"}


def with_badges(text, d):                                   # Global.lua withBadges: a known "(tag)" in its group's colour
    case, out, i = {t.upper(): t for t in d["tags"]}, [], 0
    while True:
        o = text.find("(", i)
        if o < 0:
            return "".join(out) + text[i:]
        c = text.find(")", o + 1)
        tag = case.get(text[o + 1:c].upper()) if c >= 0 and c - o <= 8 else None
        if tag:
            out += [text[i:o], f"<color={BADGE.get(d['tags'][tag].get('g'), BADGE['neutral'])}><b>({tag})</b></color>"]
            i = c + 1
        else:
            out.append(text[i:o + 1])
            i = o + 1


def type_words(d):                                          # creature and minion types' words (lowercase): {word: type}
    out = {}
    for k, t in d["types"].items():
        if t.get("c") in ("creature-types", "minions"):
            out[k] = k
            out.setdefault(str(t.get("n") or k).lower(), k)
    return out


_PATS = {}


def patterns(d):                                            # d's tag and type-word patterns, compiled once (d kept)
    if id(d) not in _PATS:
        _PATS[id(d)] = (d, [(tag, re.compile(re.escape(f"({tag})"))) for tag in d["tags"]],
                        [(word, k, re.compile(rf"(?<![A-Za-z]){re.escape(word)}(?![A-Za-z])"))
                         for word, k in sorted(type_words(d).items(), key=lambda x: -len(x[0]))])
    return _PATS[id(d)]


def badges(chars, d):                                       # drawn text's badges: [(start, end, tag)] (bold, the tag's case)
    seen = "".join(c[0] for c in chars)
    return [(m.start(), m.end(), tag) for tag, pat in patterns(d)[1] for m in pat.finditer(seen) if chars[m.start()][2]]


def type_hits(chars, d):                                    # drawn text's type words past its badges: [(start, end, type)]
    seen, out, taken = "".join(c[0] for c in chars), [], [range(s, e) for s, e, _ in badges(chars, d)]
    for word, k, pat in patterns(d)[2]:
        for m in pat.finditer(seen):
            if not any(m.start() in r or m.end() - 1 in r for r in taken):
                out.append((m.start(), m.end(), k))
                taken.append(range(m.start(), m.end()))
    return sorted(out)


def ink(d, k):                                              # Global.lua typeInk: a type's colour (ic), else None
    c = (d["types"].get(k) or {}).get("ic")
    return c if isinstance(c, str) and re.fullmatch(r"#[0-9a-f]{6}", c) else None


def inked(chars, d):                                        # Global.lua abilityRuns: each type word in its type's colour
    out = list(chars)
    for s, e, k in type_hits(chars, d):
        out[s:e] = [(ch, ink(d, k) or colour, bold) for ch, colour, bold in out[s:e]]
    return out


def hovers(chars, card, d):                                 # the hovers drawn text ([(char, colour, bold)]) holds, in
    out = [(s, f"({tag})", d["tags"][tag].get("m") or "") for s, _, tag in badges(chars, d)]   # order: [(at, label, rule)]
    out += [(s, d["types"][k].get("n") or k, d["types"][k].get("x") or "") for s, _, k in type_hits(chars, d)]
    seen = "".join(c[0] for c in chars)
    for p in card.get("ac") or []:                          # status words: a piece naming a status, in its colour
        if isinstance(p, list) and len(p) > 1 and p[0] in d["statuses"]:
            for w in p[0].split():
                at = next((m.start() for m in re.finditer(re.escape(w), seen)
                           if all(c[1] == p[1] for c in chars[m.start():m.end()])), None)
                if at is not None:
                    out.append((at, p[0], d["statuses"][p[0]].get("x") or ""))
                    break
    for piece, colour, name, says in card.get("told") or []:   # terms: a word of the piece, in its colour
        at = next((m.start() for w in piece.split() for m in re.finditer(re.escape(w), seen) if all(c[1] == colour for c in chars[m.start():m.end()])), None)
        if at is not None:
            out.append((at, name, says))
    return sorted(set(out))


def advance_table(script):                                  # Global.lua glyphW: Arial advances, whole pixels at size f
    rows = {b: [int(x) for x in re.search(rf'local ARIAL_{b} = "([0-9,]+)"', script).group(1).split(",")] for b in "RB"}
    more = {ch: int(u) for ch, u in re.findall(r'\["(.)"\] = (\d+)', re.search(r"local ARIAL_MORE = \{(.*?)\}", script).group(1))}
    def width(text, f):
        return sum(int((rows["R"][ord(ch) - 32] if 32 <= ord(ch) <= 126 else more.get(ch, 1139)) * f / 2048 + 0.5) for ch in text)
    return width


def terms_shown(ui, panel, card, d, *how):                  # how many of its terms have their hover: the last ones go without
    most = len(card.get("w") or [])                         # when the pools are too few; None when it is wrong at any count
    return next((n for n in range(most, -1, -1) if not laid_wrong(ui, panel, with_terms(card, d, n), d, *how)), None)


def ability_wrong(ui, panel, card, d, *how):
    return [] if terms_shown(ui, panel, card, d, *how) is not None else laid_wrong(ui, panel, with_terms(card, d, len(card.get("w") or [])), d, *how)


def laid_wrong(ui, panel, card, d, wide, f=None, width=None):   # an ability with a hover laid out, drawn as one text
    lines = ability_lines(ui, panel)                        # would; each hover its rule (wrapped to the text's width);
    want = inked(drawn(with_badges(painted(card.get("a") or "", card.get("ac")), d)), d)   # lines stacked; type words inked
    if not lines:
        return ["not laid out"] if hovers(want, card, d) else []
    wrong = []
    got = drawn("\n".join(" ".join(t for t, _ in els) for _, els, _ in lines))
    if [c for c in want if not c[0].isspace()] != [c for c in got if not c[0].isspace()] \
            or "".join(c[0] for c in want).split() != "".join(c[0] for c in got).split():
        wrong.append("ability drawn differently")
    flat = lambda t: re.sub(r"\s+", " ", t).strip()
    once, had = {n for _, _, n, _ in card.get("told") or []}, set()   # a term has one hover: its colour alone ("3 points" after "2 points") none
    for _, els, _ in lines:
        for t, tip in els:
            every = hovers(drawn(t), card, d)               # a term's piece may be two texts ("(2", "points)"), each with it
            found = [h for h in every if h[1] not in had]
            ok = {flat(r) for _, _, r in every} | {flat("\n".join(f"{n}: {r}" for _, n, r in hs)) for hs in (every, found)}
            if tip:
                had |= {n for _, n, r in found if n in once and flat(r) in flat(tip)}
            if tip and flat(tip) not in ok:
                wrong.append(f"tooltip {tip!r} on {t!r}")
            if found and not tip:
                wrong.append(f"no tooltip on {t!r}")
            if tip and width and f and any(" " in x and width(x, f) > wide for x in tip.split("\n")):
                wrong.append(f"tooltip wider than the text {tip!r}")
    wrong += [f"the term {n} has no hover" for n in sorted(once - had)]
    ys = [y for y, _, _ in lines]
    if any(b - a <= 0 for a, b in zip(ys, ys[1:])):
        wrong.append(f"lines overlap {ys}")
    if any(float(ui.attrs[i]["width"]) != wide for i in ui.attrs if i.startswith(f"{panel}_a") and ui.on(i) and "width" in ui.attrs[i]):
        wrong.append("a line not the text's width")
    return wrong


def text_wrong(ui, panel, card, d):                         # the text: the kind line, the stats, the ability; no sections
    bits = " · ".join([card.get("k") or ""] + ([f"{int(card['st'])}★"] if card.get("st") else []) + ([f"by {card['by']}"] if card.get("by") else []))
    head = f"<color=#94a3b8>{plain(bits)}</color>" + (f"\n<b>{plain(card['s'])}</b>" if card.get("s") else "")
    text, wrong = ui.values.get(f"{panel}_text") or "", []
    if ability_lines(ui, panel):
        if text != head:
            wrong.append(f"text before the ability {text[:80]!r}")
    elif text != head + (f"\n\n{with_badges(painted(card['a'], card.get('ac')), d)}" if card.get("a") else ""):
        wrong.append(f"text {text[-80:]!r}")
    if any(h in panel_text(ui, panel) for h in ("TIMING TAGS", "TYPES", "STATUS EFFECTS")):
        wrong.append("a rule section")
    return wrong


# Global.lua TIP: every tooltip opaque (no sprite, no fade), lighter than the panel, light border, white text, above
TIP = {"tooltipPosition": "Above", "tooltipBackgroundColor": "#1b2740", "tooltipBackgroundImage": "none", "tooltipBorderColor": "#7dd3fc",
       "tooltipTextColor": "#ffffff", "tooltipFadeTime": "0"}


def panel_ids(ui, panel):                                   # the panel's ids, found once per build: [(id, tippable, ability text)]
    got = getattr(ui, "_panel_ids", None)
    if not got or got[0] is not ui.ids:
        got = ui._panel_ids = (ui.ids, {})
    if panel not in got[1]:
        some, text = re.compile(rf"{re.escape(panel)}_(as\d+_\d+|[rck]\d_\d)"), re.compile(rf"{re.escape(panel)}_as\d+_\d+")
        got[1][panel] = [(i, bool(some.fullmatch(i)), bool(text.fullmatch(i))) for i in ui.ids if i.startswith(panel + "_")]
    return got[1][panel]


def style_wrong(ui, panel):                                 # every element that can show a tooltip: TIP, its size's font
    wrong = []
    for i, tippable, text in panel_ids(ui, panel):
        a = ui.attrs.get(i, {})
        if not ("tooltip" in a or tippable):
            continue
        if any(a.get(k) != v for k, v in TIP.items()):
            wrong.append((i, "style"))
        if a.get("tooltip") and not a.get("tooltipFontSize"):
            wrong.append((i, "no font size"))
        if text and a.get("tooltipOffset") != "6":
            wrong.append((i, "offset", a.get("tooltipOffset")))
    return wrong


def tip_wrong(ui, panel):                                   # a tooltip only on a name cut short: the whole name, as the
    wrong, top = [], 0                                      # panel, above every row of buttons
    kinds = {"rules": ("r", 3, 5), "cards": ("c", 2, 6), "decks": ("k", 3, 8)}      # button prefix, rows, buttons
    rows = [(f"{panel}_{k}{r}", k, r) for k, (_, n, _) in kinds.items() for r in range(1, n + 1)]
    for row, _, _ in rows:
        if ui.on(row):
            top = max(top, float(ui.attrs[row]["offsetXY"].split()[1]) + 30)
    for row, kind, r in rows:
        x, _, n = kinds[kind]
        for i in range(r, n + 1):
            b = f"{panel}_{x}{r}_{i}"
            a, tip = ui.attrs.get(b, {}), ui.attrs.get(b, {}).get("tooltip") or ""
            if any(a.get(k) != v for k, v in TIP.items()):
                wrong.append((b, "style"))
            if not ui.on(b) or not tip:
                continue
            text = ui.text(b)
            if not text.endswith("...") or not tip.startswith(text[:-3].replace("<<b></b>", "<")) or "\n" in tip:
                wrong.append((b, text, tip))
            if float(ui.attrs[row]["offsetXY"].split()[1]) + 30 + float(a.get("tooltipOffset", 8)) < top + 8:
                wrong.append((b, "over the buttons", a.get("tooltipOffset")))
    return wrong


def named_of(card, d):                                      # [(name, path)]
    out = [(n, d["statuses"][n]["p"]) for n in card.get("x") or [] if (d["statuses"].get(n) or {}).get("p")]
    return out + [(d["cards"][p]["n"], p) for p in card.get("m") or [] if p in d["cards"]]


def spawn_label(ui, b):                                     # a "+ name" button's name (whole on hover when shortened)
    return ui.attrs[b].get("tooltip") or ui.text(b)


def details_text():
    path = os.environ.get("TTS_DETAILS")
    if path:
        with open(path, encoding="utf-8") as f:
            return f.read()
    with urlopen(f"{SITE_URL}/data/tts.json", timeout=60) as r:
        return r.read().decode("utf-8")


def main():
    with open(save_arg(), encoding="utf-8") as f:
        save = json.load(f)
    script = save.get("LuaScript") or ""
    lua = sys.argv[2] if len(sys.argv) > 2 else os.path.join(REPO, "TTS", "Global.lua")
    if len(sys.argv) > 2 or save_arg() == SAVE:         # the repo's save: Global.lua, as Card sync writes it in
        with open(lua, encoding="utf-8") as f:
            script = f.read()
    with open(os.path.join(REPO, "TTS", "Rulebook", "pages.json"), encoding="utf-8") as f:
        pages_text = f.read()
    pages = json.loads(pages_text)["pages"]
    details_raw = details_text()
    details = json.loads(details_raw)

    code, strings = code_only(script)
    for pattern, what in NOT_52:
        hits = [m.group(0) for m in re.finditer(pattern, code)]
        check(not hits, f"Lua 5.2: no {what}" + (f" (found {hits[:3]})" if hits else ""))
    check(not any("\\u{" in s for s in strings), "Lua 5.2: no \\u{} escapes")
    zones = [(o["GUID"], o.get("FogColor")) for o in walk(save.get("ObjectStates")) if o.get("Name") == "HandTrigger"]
    zones.append(("w00001", "White"))                       # a seat on no side: its zone never moves
    homes = dict(zones)
    saved_ui = [{"tag": "Text", "attributes": {"id": "saved_ui"}, "value": "the save's own UI"}]
    try:
        w = World(script, save, zones, saved_ui)
    except lupa.LuaError as e:
        check(False, f"script loads under Lua 5.2: {e}")
        return
    check(True, "script loads under Lua 5.2")
    on = {n for n in w.defined if re.match(r"on[A-Z]", n) and w.lua.eval(f"type(rawget(_G, '{n}'))") == "function"}
    check(on <= TTS_EVENTS, f"handlers are TTS events (not: {sorted(on - TTS_EVENTS)})")
    check(NEEDED <= on, f"handles {sorted(NEEDED)} (missing {sorted(NEEDED - on)})")
    check(not on & PER_FRAME, f"nothing runs every frame ({sorted(on & PER_FRAME)})")
    check(not w.log and not w.shout and not w.told and not w.web and not w.ui.builds and not w.prints,
          "loading does nothing by itself")

    # ---- onLoad: seated Red, Orange, Blue, White ----
    w.seat("Red", "Orange", "Blue", "White")
    for c, n in [("Red", "Ann"), ("Orange", "Bob"), ("Blue", "Cy"), ("White", "Di")]:
        w.players[c].steam_name = n
    w.g.onLoad("")
    check(not w.team_events() and not w.zone_calls() and not w.web, "onLoad waits before acting")
    w.wait.flush()
    check(w.team_events() == [("White", "None"), ("Red", "Hearts"), ("Orange", "Hearts"), ("Blue", "Clubs")],
          f"onLoad teams {w.team_events()}")
    joined = lambda c, n: f"{n} joined {c} → assigned to {TEAM[c]}."
    check(w.shout == [joined("Red", "Ann"), joined("Orange", "Bob"), joined("Blue", "Cy")], f"onLoad broadcasts {w.shout}")
    want = expected_owners(homes, {"Red", "Orange", "Blue", "White"})
    check(w.owners() == want, "onLoad: free seats' hand zones go to the side's first seated player")
    told = dict(w.told)
    check(told.get("Red") == "You hold Green's hand zones too (their seats are free)."
          and told.get("Blue") == "You hold Pink and Purple's hand zones too (their seats are free).",
          f"onLoad: players told which zones they hold {w.told}")
    check(not w.ui.builds, "loading builds no panels")
    urls, pdf = [u for u, _ in w.web], pdf_ref(save)
    check(pdf and sorted(urls) == sorted([f"{SITE_URL}/data/tts.json", f"{RAW}{pdf}/TTS/Rulebook/pages.json"]),
          f"fetches tts.json, and pages.json at the commit of the Rulebooks bag's PDF ({pdf}): {urls}")
    rulebooks = next(o for o in save["ObjectStates"] if o.get("Nickname") == "Rulebooks")
    def book(url):
        return {"Name": "Custom_PDF", "Nickname": "Rulebook", "GUID": "bk0001", "CustomPDF": {"PDFUrl": url}}
    for what, objs, ref in [("on the table", [rulebooks, book(f"{RAW}{'a' * 40}/TTS/Rulebook/Rulebook.pdf")], "a" * 40),
                            ("only in the bag, another PDF on the table", [book("https://example.org/Rulebook.pdf"), rulebooks], pdf),
                            ("nowhere", [{**rulebooks, "ContainedObjects": []}], "main")]:
        at = World(script, {"ObjectStates": objs}, [])
        at.run(at.g.onLoad, "", what="onLoad")
        got = [u for u, _ in at.web if u.endswith("pages.json")]
        check(got == [f"{RAW}{ref}/TTS/Rulebook/pages.json"], f"the rulebook PDF {what}: its pages.json at {ref[:8]} {got}")
    check("Find a card" in w.table_menu, "right-click the table: Find a card")
    bag = next((o for o in w.objects if o.type == "Bag" and o.getName() == "Rulebooks"), None)
    check(bag is not None and [x[0] for x in w.menus.get(bag, [])] == ["Contents and search"],
          "right-click the Rulebooks bag: Contents and search")

    # ---- onPlayerChangeColor: every seat, then Grey and Black ----
    for c in SEATS:
        w.log.clear(), w.shout.clear()
        w.players[c].seated, w.players[c].steam_name, w.players[c]._team = True, f"P{c}", "Spades"
        w.call("onPlayerChangeColor", c)
        team = TEAM.get(c, "None")
        check(w.players[c].team == team and w.team_events() == [(c, team)], f"{c} -> {team}")
        check(w.shout == ([joined(c, f"P{c}")] if c in TEAM else []), f"{c} broadcast {w.shout}")
    check(w.owners() == homes, "every seat taken: every hand zone its own seat's")
    for c in ("Grey", "Black"):
        w.log.clear(), w.shout.clear()
        w.players[c].seated = True
        w.call("onPlayerChangeColor", c)
        check(not w.team_events() and not w.shout and not w.zone_calls(), f"{c} left alone")
    for c in ("Magenta", "", "red"):
        w.log.clear(), w.shout.clear()
        w.call("onPlayerChangeColor", c)
        check(not w.team_events() and not w.shout and not w.zone_calls(), f"unknown colour {c!r}: no error, nothing done")
    w.log.clear(), w.shout.clear()
    w.players["Red"].seated, w.players["Red"]._team = False, "Spades"
    w.call("onPlayerChangeColor", "Red")
    check(w.players["Red"].team == "Spades" and not w.team_events() and not w.shout, "unseated Red: team left alone")

    # ---- hand zones shared on a side ----
    def step(what, seated, fn, *args):
        w.seat(*seated)
        w.log.clear(), w.told.clear()
        w.call(fn, *args)
        check(w.owners() == expected_owners(homes, set(seated)), f"hand zones: {what}")
    step("Red alone on Hearts holds every Hearts zone; Clubs' stay", ["Red"], "onPlayerChangeColor", "Orange")
    check(("Red", "You hold Green and Orange's hand zones too (their seats are free).") in w.told, f"Red told {w.told}")
    step("Orange sits: Orange's come back, Green's stay with Red", ["Red", "Orange"], "onPlayerChangeColor", "Orange")
    step("Red disconnects: Red's and Green's go to Orange", ["Orange"], "onPlayerDisconnect", w.players["Red"])
    step("Orange to Grey: Hearts' zones home again", ["Grey"], "onPlayerChangeColor", "Grey")
    w.seat("Blue", "Yellow")
    w.call("onPlayerChangeColor", "Blue")
    w.log.clear()
    w.call("onPlayerChangeColor", "Yellow")
    check(not w.zone_calls(), "a seat change that moves nothing: no zone calls")
    check(w.owners()["w00001"] == "White", "a seat on no side: its zone never moves")
    state = w.g.onSave()
    try:
        saved = json.loads(state)
        check(saved.get("zoneHome") == homes, "onSave keeps every zone's own seat")
    except (TypeError, ValueError) as e:
        check(False, f"onSave returns JSON: {e}")
        saved = {}
    # load that save (zones as left: Purple's and Pink's with Blue), Purple sits: its zone comes back
    left = [(g, w.owners()[g]) for g, _ in zones]
    w2 = World(script, save, left)
    w2.seat("Blue", "Purple")
    w2.run(w2.g.onLoad, state, what="onLoad(saved state)")
    check(w2.owners() == expected_owners(homes, {"Blue", "Purple"}), "after a load, a zone still knows its own seat")

    # ---- onObjectLeaveContainer: large cards, menus ----
    w.seat("Red", "Blue")
    deck = Obj(w, "Deck", "Minions", "deck01")
    def card_of(path, guid, name="CardCustom", scale=2.0):
        return Obj.of(w, {"Name": name, "Nickname": "Any name", "GUID": guid, "CardID": 100, "CustomDeck": {"1": {"FaceURL": f"{RAW}main/{quote(path)}"}},
                          "Transform": {"scaleX": scale, "scaleY": 1.0, "scaleZ": scale}})
    scaled = lambda: [e for e in w.log if e[0] == "scale"]
    creature, aux = "Creatures/Other/2 Stars/Stubborn_Queen.png", "Auxiliary/Creatures/Militron_(No_Armor).png"
    for path, name in ((creature, "CardCustom"), (aux, "CardCustom"), (aux, "Card")):
        w.log.clear()
        w.g.onObjectLeaveContainer(deck, card_of(path, "large1", name))
        early = scaled()
        w.wait.flush()
        check(not early and w.log == [("wait.frames", 3), ("scale", "large1", (3, 1, 3))], f"{path} ({name}) resized three frames after leaving")
    for path, name, scale in [("Auxiliary/Minions/Offensive/1 Stars/Creatures.png", "CardCustom", 2.0), ("Items/Heal/2 Stars/A.png", "CardCustom", 2.0),
                              (creature, "CardCustom", 3.0), (creature, "Deck", 2.0), (creature, "Custom_Tile", 2.0)]:
        w.log.clear()
        w.call("onObjectLeaveContainer", deck, card_of(path, "other1", name, scale))
        check(not scaled(), f"{path} ({name}, scale {scale}): not resized")
    want, got = set(), set()                                # every card of the save as it leaves its deck or bag, at that deck's size
    def leave(objs, scale=None):
        for d in objs or []:
            if d.get("Name") in ("Card", "CardCustom") and scale:
                o = Obj.of(w, d)
                o.scale = scale
                w.log.clear()
                w.call("onObjectLeaveContainer", deck, o)
                if (face_path(d) or "").startswith(LARGE) and scale[0] != 3:
                    want.add(d.get("Nickname"))
                got.update([d.get("Nickname")] * len(scaled()))
            t = d.get("Transform") or {}
            leave(d.get("ContainedObjects"), (t["scaleX"], t["scaleY"], t["scaleZ"]) if d.get("Name") == "Deck" else (1.0, 1.0, 1.0))
    leave(save["ObjectStates"])
    check(got == want and got, f"the save's cards resized out of their decks: the creatures in smaller ones, no other {sorted(got)}")
    w.log.clear()
    card = card_of(aux, "again1")
    w.call("onObjectLeaveContainer", deck, card)
    card.scale = (2.0, 1.0, 2.0)
    w.call("onObjectLeaveContainer", deck, card)
    check(scaled() == [("scale", "again1", (3, 1, 3))] * 2, "resized every time it leaves")
    check([x[0] for x in w.menus.get(card, [])] == ["Card details"], "Card details added once per card")
    w.log.clear()
    a, b = card_of(aux, "same01"), card_of(aux, "same01")
    w.g.onObjectLeaveContainer(bag, a)
    a.destroyed = True
    w.run(w.g.onObjectLeaveContainer, bag, b, what="re-enter then leave again")
    check(scaled() == [("scale", "same01", (3, 1, 3))], "re-enter then leave again (same GUID): new object resized once, old skipped")

    # ---- turn markers ----
    markers = [o for o in w.objects if o.getName() in ("Has not taken its turn", "Is taking its turn", "Has taken its turn")]
    check(len(markers) == 6, f"six turn markers in the save ({len(markers)})")
    if markers:
        mk = markers[0]
        seen = []
        for _ in range(3):
            w.log.clear()
            w.call("onObjectRotate", mk, 0, 180, "Red", 0, 0)
            seen.append((mk.getName(), [e[2] for e in w.log if e[0] == "tint"]))
        check(seen == [("Is taking its turn", [(1, 1, 0)]), ("Has taken its turn", [(1, 0, 0)]),
                       ("Has not taken its turn", [(0, 1, 0)])], f"a flip cycles a turn marker {seen}")
        w.log.clear()
        w.call("onObjectRotate", mk, 90, 180, "Red", 0, 180)
        check(not w.log, "a spin without a flip: marker unchanged")
        other = Obj(w, "CardCustom", "Mini Doomer", "nm0001")
        w.log.clear()
        w.call("onObjectRotate", other, 0, 180, "Red", 0, 0)
        check(not w.log, "another object flipped: nothing")

    # ---- card details ----
    cards = list({face_path(d): d for d in walk(save.get("ObjectStates")) if d.get("Name") in ("Card", "CardCustom")
                  and face_path(d) in details["cards"]}.values())         # one copy of each card
    def score(d):
        c = details["cards"][face_path(d)]
        return (bool(named_of(c, details)), len(chapters_of(c, details)), bool(c.get("g")), face_path(d))
    cards.sort(key=score, reverse=True)
    check(len(cards) >= 4, f"save cards with details ({len(cards)})")
    if len(cards) < 4:
        return
    target = Obj.of(w, cards[0])
    target.is_face_down = False
    w.call("onObjectLeaveContainer", deck, target)
    menu = dict(w.menus.get(target, []))
    w.run(menu["Card details"], "Red", what="Card details before the data")
    check(w.told[-1:] == [("Red", "The card list is still loading. If Tabletop Simulator asks about internet access, the host needs to "
                           "allow it (Settings > Mod Permissions).")] and not w.ui.builds, f"before the data: why nothing opens {w.told[-1:]}")
    w.respond(details_raw, pages_text)
    ui = w.ui
    check(len(ui.builds) == 1 and "Red_d1" in ui.ids and "Blue_d1" in ui.ids and not any(i.startswith("Orange_") for i in ui.ids),
          f"the data in: the seated players' panels built, no one else's ({len(ui.builds)} builds)")
    red = w.players["Red"]
    w.told.clear()
    w.run(menu["Card details"], "Red", what="Card details")
    check(len(ui.builds) == 1, f"a first right-click builds nothing ({len(ui.builds)} builds)")
    if not ui.builds:
        return
    xml = ui.builds[-1]
    check(any((e.get("attributes") or {}).get("id") == "saved_ui" for e in xml), "a build keeps the save's own UI")
    check(all(n == 1 for n in ui.ids.values()), f"ids unique {[i for i, n in ui.ids.items() if n > 1][:3]}")
    calls = {a[k] for a in ui.attrs.values() for k in ("onClick", "onValueChanged") if k in a}
    funcs = {n for n in calls if w.lua.eval(f"type(rawget(_G, '{n}'))") == "function"}
    check(calls and calls == funcs, f"every onClick / onValueChanged is a function (not: {sorted(calls - funcs)})")
    check({a.get("visibility") for i, a in ui.attrs.items() if i.startswith("Red_") and "visibility" in a} == {"Red"},
          "Red's panels only Red sees")
    card = details["cards"][face_path(cards[0])]
    check(ui.on("Red_d1") and ui.values.get("Red_d1_title") == plain(card["n"]) and ui.values.get("Red_d1_text"),
          f"Card details: panel 1 shows {card['n']!r}")
    rules, named = chapters_of(card, details), named_of(card, details)
    def slot(kind, i):                                      # the button of item i ("Red_d1_r2_3"), in whichever row it went
        return next((f"Red_d1_{kind}{r}_{i}" for r in range(1, 4) if ui.on(f"Red_d1_{kind}{r}_{i}")), None)
    shown_rules = [ui.text(b) for b in (slot("r", i) for i in range(1, 6)) if b]
    check(shown_rules == [f"Rules: {details['chapters'][r]['title']}" for r in rules[:5]], f"Rules buttons {shown_rules}")
    shown_cards = [spawn_label(ui, b) for b in (slot("c", i) for i in range(1, 7)) if b]
    check(shown_cards == [f"+ {n}" for n, _ in named[:6]] and not tip_wrong(ui, "Red_d1"),
          f"spawn buttons; a tooltip only on a name cut short {shown_cards} {tip_wrong(ui, 'Red_d1')}")
    before = ui.calls
    w.run(w.g.showDetails, "Red", target, what="Card details again")
    check(ui.calls == before, f"the same card again sends nothing to the game ({ui.calls - before} calls)")
    width = lambda: ui.attrs.get("Red_d1", {}).get("width")
    w.call("detailsSize", red, None, "Red_d1_bigger")
    big = width()
    for _ in range(3):
        w.call("detailsSize", red, None, "Red_d1_smaller")
    check((big, width()) == ("660", "440"), f"A+ / A- size the panel ({big}, {width()})")
    over, cut = [], []                                      # at the smallest size, each row of buttons fits its width
    for kind, n, rows in (("rules", 5, 3), ("cards", 6, 2)):
        for r in range(1, rows + 1):
            row = f"Red_d1_{kind}{r}"
            if not ui.on(row):
                continue
            bs = [b for b in (f"Red_d1_{kind[0]}{r}_{i}" for i in range(r, n + 1)) if ui.on(b)]
            ws = [int(ui.attrs[b]["preferredWidth"]) for b in bs]
            if sum(ws) + 6 * (len(ws) - 1) > int(ui.attrs[row]["width"]):
                over.append((row, ws))
            cut += [(ui.text(b), ui.attrs[b].get("tooltip")) for b in bs if ui.text(b).endswith("...")]
    check(not over and all(tip and tip.startswith(text[:-3]) for text, tip in cut) and not any(t.startswith("Rules") for t, _ in cut),
          f"a row's buttons fit it (Rules wrap, never shortened; a long name shortened with '...', whole on hover) {over or cut}")
    if rules:
        w.log.clear()
        w.call("openRules", red, None, slot("r", 1))
        turned = [e[1] for e in w.log if e[0] == "page"]
        ch = details["chapters"][rules[0]]
        ok = turned and 0 <= turned[0] < len(pages) and (pages[turned[0]].get("num") == str(int(ch["num"]))
                                                          or pages[turned[0]].get("name") == ch["title"])
        check(bool(ok) and ("take", "3a33a8") in w.log, f"Rules: {ch['title']} takes the PDF out of its bag and turns to "
              f"its page {turned}")
        w.log.clear()
        w.call("openRules", red, None, slot("r", 1))
        check(not any(e[0] == "take" for e in w.log) and any(e[0] == "page" for e in w.log),
              "Rules again: the PDF already on the table")
    if named:
        w.spawns.clear()
        w.call("spawnNamed", red, None, slot("c", 1))
        sp = w.spawns[0] if w.spawns else {}
        hand = red.getHandTransform()
        ok = sp and face_path(sp["data"]) == named[0][1] and sp["rotation"][2] == 180 and \
            sp["position"][0] == hand.position.x and len(sp["scale"]) == 3 and min(sp["scale"]) > 0
        check(bool(ok), f"+ {named[0][0]}: spawned into Red's hand face down {sp and (sp['position'], sp['rotation'])}")
    for d in cards[1:4]:                                    # three more: the fourth replaces the oldest panel
        o = Obj.of(w, d)
        o.is_face_down = False
        w.run(w.g.showDetails, "Red", o, what="Card details")
    names = [ui.values.get(f"Red_d{k}_title") for k in (1, 2, 3)]
    want = [plain(c["n"]) for c in (details["cards"][face_path(cards[k])] for k in (3, 1, 2))]
    check(names == want and all(ui.on(f"Red_d{k}") for k in (1, 2, 3)), f"three panels; a fourth replaces the oldest {names}")
    w.call("closeDetails", red, None, "Red_d2_close")
    check(not ui.on("Red_d2"), "X closes a panel")
    w.told.clear()
    down = Obj.of(w, cards[1])
    down.is_face_down = True
    w.run(w.g.showDetails, "Red", down, what="face-down card")
    check(("Red", "No details for this card.") in w.told, "a face-down card: no details")
    for c in ("Red", "Orange", "Blue"):                     # as onPlayerChangeColor sets them
        w.players[c]._team = TEAM[c]
    secret = Obj.of(w, cards[1])
    w.hands["Blue"] = [secret]
    w.told.clear()
    w.run(w.g.showDetails, "Red", secret, what="card in Blue's hand")
    check(("Red", "No details for this card.") in w.told, "a card in an opponent's hand: no details")
    slot = Obj.of(w, cards[1])
    w.hands[("Blue", 3)] = [slot]
    w.told.clear()
    w.run(w.g.showDetails, "Red", slot, what="card in Blue's third hand zone")
    check(("Red", "No details for this card.") in w.told, "a card in an opponent's third hand zone: no details")
    w.seat("Red")                                           # Clubs all free: their zones home, nobody seated there
    w.call("onPlayerDisconnect", w.players["Blue"])
    kept, shown = dict(w.hands), []
    free = [(c, i) for c in SIDE["Clubs"] for i in range(1, w.players[c].getHandCount() + 1)]
    for c, i in free:
        o = Obj.of(w, cards[1])
        o.is_face_down = False
        w.hands.clear()
        w.hands[c if i == 1 else (c, i)] = [o]
        w.told.clear()
        w.run(w.g.showDetails, "Red", o, what=f"card in free {c}'s hand zone {i}")
        if ("Red", "No details for this card.") not in w.told:
            shown.append(f"{c} {i}")
    check(free and not shown, f"a side with nobody seated: its hand zones' cards stay hidden (shown {shown} of {len(free)})")
    w.hands.clear(), w.hands.update(kept)
    w.seat("Red", "Blue")
    w.call("onPlayerDisconnect", w.players["Red"])
    w.run(w.g.showDetails, "Blue", secret, what="Blue's own card")
    check(len(ui.builds) == 1 and ui.on("Blue_d1"), "Blue's panels were built with the data: none on use")
    w.seat("Red", "Blue", "Teal")
    w.call("onPlayerChangeColor", "Teal")
    check(len(ui.builds) == 2 and "Teal_d1" in ui.ids and ui.on("Blue_d1") and ui.on("Red_d1") and ui.on("Red_d3")
          and not ui.on("Red_d2"), "Teal seated later: Teal's panels built; the open ones are drawn again")
    if named:                                               # Teal has no hand zone; the card then went into a deck
        teal, gone = w.players["Teal"], Obj.of(w, cards[0])
        gone.is_face_down = False
        w.run(w.g.showDetails, "Teal", gone, what="Teal: Card details")
        gone.destroyed = True
        b = next((f"Teal_d1_c{r}_1" for r in range(1, 3) if ui.on(f"Teal_d1_c{r}_1")), None)
        w.spawns.clear()
        if b:
            w.call("spawnNamed", teal, None, b)
        sp, p = (w.spawns[0] if len(w.spawns) == 1 else {}), teal.getPointerPosition()
        check(bool(sp) and sp["position"] == [p.x + 2.6, p.y + 1.5, p.z] and sp["rotation"][2] == 0,
              f"a seat with no hand: + name after the card left spawns at the pointer {sp and sp['position']}")
        w.call("closeDetails", teal, None, "Teal_d1_close")
    w.seat("Red", "Orange", "Blue", "White", "Teal")        # a teammate's zones: TTS shows them to the team
    w.call("onPlayerDisconnect", w.players["Green"])        # Green's zones to Red
    kept, wrong, n = dict(w.hands), [], w.players["Red"].getHandCount()
    asks = [("Red", i, who) for i in range(1, n + 1) for who in ("Orange", "Blue")]   # strips, Green's, item holders
    for c, i, who in asks + [("White", 1, "Teal")]:         # two seats on no side: hidden
        o = Obj.of(w, cards[1])
        o.is_face_down = False
        w.hands.clear()
        w.hands[c if i == 1 else (c, i)] = [o]
        w.told.clear()
        w.run(w.g.showDetails, who, o, what=f"{who}: card in {c}'s hand zone {i}")
        if ((who, "No details for this card.") not in w.told) != (who == "Orange"):
            wrong.append(f"{who}: {c} {i}")
    check(n > 1 and not wrong, f"Red's {n} hand zones: details for teammate Orange, not opponent Blue; White's not for Teal {wrong}")
    w.hands.clear(), w.hands.update(kept)
    w.seat("Red", "Blue", "Teal")
    w.call("onPlayerDisconnect", w.players["Orange"])

    # ---- deck buttons ----
    block = re.search(r"\nlocal DECKS = \{\n(.*?)\n\}", script, re.DOTALL)
    listed = re.findall(r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=', block.group(1), re.MULTILINE) if block else []
    by_name = {c["n"]: p for p, c in details["cards"].items()}
    check(listed and all(n in by_name for n in listed), f"DECKS: every card named is in tts.json {[n for n in listed if n not in by_name]}")
    row = dict(re.findall(r'^\s*\["((?:[^"\\]|\\.)*)"\]\s*=\s*(.*?),?\s*$', block.group(1), re.MULTILINE)) if block else {}
    same = lambda a: " ".join(re.sub(r"[.,;:!?]", " ", (a or "").lower()).split())   # case and punctuation aside, signs kept
    abil = {same(details["cards"][by_name[n]].get("a")): n for n in row if n in by_name}
    abil.pop("", None)
    twins = sorted(f"{c['n']} (as {abil[same(c.get('a'))]})" for c in details["cards"].values()
                   if same(c.get("a")) in abil and row.get(c["n"]) != row[abil[same(c.get("a"))]])
    check(not twins, f"DECKS: a card with a listed card's ability has its row {twins}")
    eden = by_name.get("Tainted Eden")
    if eden:
        teal = w.players["Teal"]
        url = RAW + "main/" + eden.replace(" ", "%20")
        o = Obj.of(w, {"Name": "CardCustom", "Nickname": "Tainted Eden", "GUID": "te0001", "CardID": 100,
                       "CustomDeck": {"1": {"FaceURL": url, "BackURL": RAW + "main/MDW/Assets/cardback.png"}}})
        w.run(w.g.showDetails, "Teal", o, what="Card details: Tainted Eden")
        for _ in range(3):
            w.call("detailsSize", teal, None, "Teal_d1_smaller")
        btn = {i: next((f"Teal_d1_k{r}_{i}" for r in range(1, 4) if ui.on(f"Teal_d1_k{r}_{i}")), None) for i in range(1, 9)}
        labels = [ui.text(b) if b else None for b in btn.values()]
        want = [f"+ {n}★ Equips" for n in range(1, 5)] + [f"+ {n}★ Items" for n in range(1, 5)]
        over = [r for r in range(1, 4) if ui.on(f"Teal_d1_decks{r}") and sum(int(ui.attrs[b]["preferredWidth"]) + 6 for b in btn.values()
                if b and b.startswith(f"Teal_d1_k{r}_")) - 6 > int(ui.attrs[f"Teal_d1_decks{r}"]["width"])]
        check(labels == want and not over, f"Tainted Eden: 8 deck buttons, unshortened at the smallest size {labels} {over}")
        w.spawns.clear()
        w.call("spawnDeck", teal, None, btn[8])
        sp = w.spawns[0] if len(w.spawns) == 1 else {}
        d = sp.get("data") or {}
        kids = d.get("ContainedObjects") or []
        paths = sorted(face_path(k) for k in kids)
        expect = sorted(p for p in details["cards"] if p.startswith("Items/") and "/4 Stars/" in p)
        ok = d.get("Name") == "Deck" and paths == expect and d.get("DeckIDs") == [k["CardID"] for k in kids] and \
            all(str(int(k["CardID"]) // 100) in d["CustomDeck"] for k in kids) and sp["rotation"][2] == 180 and \
            sp["position"][1] == 3 and min(sp["scale"]) > 0
        check(bool(ok), f"+ 4★ Items: one shuffled deck of every Items/*/4 Stars card ({len(paths)} of {len(expect)}), face down beside the card")
        w.spawns.clear()
        w.call("spawnDeck", teal, None, btn[3])
        got = Counter(map(face_path, w.spawns[0]["data"].get("ContainedObjects") or [] if len(w.spawns) == 1 else []))
        typed = sorted(p for p, c in details["cards"].items() if p.startswith("Items/") and "/3 Stars/" in p
                       and {"equip", "fragileequip"} & set(c.get("t") or []))
        most = Counter()                                  # path -> the most copies one saved deck holds
        for x in walk(save.get("ObjectStates")):
            if x.get("Name") == "Deck":
                most |= Counter(map(face_path, x.get("ContainedObjects") or []))
        want = Counter({p: most[p] or 1 for p in typed})
        check(got == want, f"+ 3★ Equips: every 3★ item with an equip icon, at its count ({got.total()} of {want.total()}; "
              f"from other folders {[p.split('/')[-1] for p in typed if not p.startswith('Items/Equip/')]})")
        every = lambda names: set.intersection(*(set(x) for x in walk(save.get("ObjectStates")) if x.get("Name") in names))
        saved_deck, saved_card = every({"Deck"}), every({"Card", "CardCustom"})   # the fields every saved one has
        lacks = lambda have, model: sorted(set(model) - {"GUID"} - set(have))
        check(not lacks(d, saved_deck) and not any(lacks(k, saved_card) for k in kids) and d.get("Nickname") == "4★ Items",
              f"the deck has a saved deck's fields, named '4★ Items' ({d.get('Nickname')!r}; lacks {lacks(d, saved_deck)})")
        # a copy of the full deck: each card at its count in the save's 2★ item deck (Metronome 5, Bomb 3), else once
        two = {p for p in details["cards"] if p.startswith("Items/") and "/2 Stars/" in p}
        held = max((Counter(p for p in map(face_path, x.get("ContainedObjects") or []) if p in two)
                    for x in walk(save.get("ObjectStates")) if x.get("Name") == "Deck"), key=lambda c: c.total(), default=Counter())
        want = Counter({p: held[p] or 1 for p in two})
        w.spawns.clear(), w.told.clear()
        w.call("spawnDeck", teal, None, btn[6])
        got = Counter(map(face_path, w.spawns[0]["data"]["ContainedObjects"] if len(w.spawns) == 1 else []))
        check(got == want and max(held.values(), default=0) > 1 and ("Teal", f"2★ Items: {want.total()} cards, shuffled.") in w.told,
              f"+ 2★ Items: a copy of the save's full deck ({got.total()} of {want.total()} cards; {held.most_common(3)})")
        hand = next(z for z in w.zones if z._t.get("scaleX", 0) > 10)    # a card in a big hand zone, then in a small one
        clear = lambda x, z: all(abs(x - h.pos[0]) > h._t["scaleX"] / 2 + 1.9 or abs(z - h.pos[2]) > h._t["scaleZ"] / 2 + 1.9
                                 for h in w.zones if h._t)
        for zone in (hand, next(z for z in w.zones if 0 < z._t.get("scaleX", 0) < 10)):
            o.pos = zone.pos
            w.spawns.clear()
            w.call("spawnDeck", teal, None, btn[1])
            sp = w.spawns[0] if len(w.spawns) == 1 else {}
            x, y, z = sp["position"] if sp else (0, 0, 0)
            check(bool(sp) and clear(x, z) and abs(x - zone.pos[0]) < 15 and abs(z - zone.pos[2]) < 12,
                  f"+ 1★ Equips from a card in hand zone {zone.getGUID()} at {zone.pos}: beside it, clear of every hand zone ({x:.1f}, {z:.1f})")
        o.pos = (1, 1, 1)
        # a card the save lacks: made, in a saved card's fields (another table, without one 4★ item)
        drop = expect[0]
        save2 = json.loads(json.dumps(save))
        def strip(objs):
            kept = [x for x in objs or [] if face_path(x) != drop]
            for x in kept:
                if x.get("ContainedObjects"):
                    x["ContainedObjects"] = strip(x["ContainedObjects"])
            return kept
        save2["ObjectStates"] = strip(save2["ObjectStates"])
        w2 = World(script, save2, zones, saved_ui)
        w2.seat("Teal")
        w2.g.onLoad("")
        w2.wait.flush()
        w2.respond(details_raw, pages_text)
        w2.run(w2.g.showDetails, "Teal", Obj.of(w2, o._data), what="Card details: Tainted Eden (second table)")
        b8 = next((f"Teal_d1_k{r}_8" for r in range(1, 4) if w2.ui.on(f"Teal_d1_k{r}_8")), None)
        w2.call("spawnDeck", w2.players["Teal"], None, b8)
        kids2 = w2.spawns[0]["data"]["ContainedObjects"] if len(w2.spawns) == 1 else []
        made = [k for k in kids2 if face_path(k) == drop]
        ok = len(kids2) == len(expect) and len(made) == 1 and not lacks(made[0], saved_card) and \
            made[0].get("Nickname") == details["cards"][drop]["n"] and int(made[0]["CardID"]) // 100 > 1727 and \
            str(int(made[0]["CardID"]) // 100) in w2.spawns[0]["data"]["CustomDeck"]
        check(ok, f"a card the save lacks ({drop}) is made in a saved card's fields, its own CustomDeck key {made and made[0].get('CardID')}")
        check(not w2.told or all("failed" not in m for _, m in w2.told), f"no deck button errors {w2.told}")

    # ---- rulebook panel ----
    w.call("openRulebook", "Red")
    chapters = [p for p in pages if (p.get("num", "").isdigit()) or p.get("name") == "Table of Contents"]
    slots = len([i for i in ui.ids if i.startswith("Red_rb_g")])
    listed = [ui.text(f"Red_rb_g{i}") for i in range(1, slots + 1) if ui.on(f"Red_rb_g{i}")]
    check(ui.on("Red_rb") and len(chapters) <= slots and len(listed) == len(chapters),
          f"Contents: {len(listed)} of {len(chapters)} chapters listed ({slots} slots)")
    whole = lambda x, t: len(x) == 1 or re.search(rf"(?<![a-z0-9]){re.escape(x)}(?![a-z0-9])", t)   # no letter or digit beside it
    flat = lambda t: re.sub(r"[^a-z0-9 \x80-\U0010ffff]", "", t)              # unpunct(t, "", true): "n.m.e." -> "nme"
    def keys(t):                                                             # headKeys: "N.M.E SHOP" -> "n.m.e shop", "nme shop", "n m e shop"
        low = t.replace("\u2212", "-").lower()
        return {" ".join(w for w in x.split(" ") if w) for x in (low, *(re.sub(r"[^a-z0-9 \x80-\U0010ffff]", g, low) for g in ("", " ")))}
    def own_page(typed, d=details):                                          # the page of a term's section, or None
        cid, section = (d.get("sections") or {}).get((d.get("spellings") or {}).get(typed.lower().replace("-", " "))) or ("", "")
        num = str(int((d["chapters"].get(cid) or {}).get("num") or 0))       # "21", "21.2": its chapter's pages
        return next((i for i, p in enumerate(pages) if p.get("num", "").split(".")[0] == num and any(section in keys(h) for h in p.get("h") or [])), None)
    def search(query, d=details):
        words = query.replace("\u2212", "-").lower().replace("(", " ").replace(")", " ").split()   # "(1CD)" finds the drawn 1CD
        typed = " ".join(words)
        headed = lambda i: any(typed in keys(h) for h in pages[i].get("h") or [])   # a heading as typed
        low = [(p.get("t") or "").replace("\u2212", "-").lower() for p in pages]                # the PDF's minus typed "-"
        for k, x in enumerate(words):                                           # "3cd" in no page: the X row ("xcd")
            m = re.fullmatch(r"(-?\d+/)?\d+(gcd|cd|u|pg|pt)", x)
            if m and not any(x in t for t in low):
                words[k] = ("y/x" if m[1] else "x") + m[2]
        text = lambda x, t: t if x in t or flat(x) != x else flat(t)            # a word without punctuation not in t: t flat
        hits = [i for i, t in enumerate(low) if words and (all(x in text(x, t) for x in words) or headed(i))]
        named = lambda i: all(re.search(rf"(?<![a-z0-9]){re.escape(x)}", (pages[i].get("name") or "").lower()) for x in words)
        own = own_page(typed, d)                                                # a term's page, with its words, first
        return sorted({*hits, *([own] if own is not None else [])},
                      key=lambda i: (i != own, not named(i), not headed(i), not all(whole(x, text(x, low[i])) for x in words), i))
    def listing(ui=ui):                                                      # the pages listed: "p. 3  Name: ...", a term's "Term:  words  p. 3"
        rows = [ui.text(f"Red_rb_g{i}") for i in range(1, slots + 1) if ui.on(f"Red_rb_g{i}")]
        return [int(m[1] or m[2]) - 1 for r in rows if (m := re.search(r"\Ap\. (\d+)  |\sp\.\s(\d+)\Z", r))]
    w.call("rulebookSearch", red, " (P)")                    # the tag alone reads as its word, not a lone p
    alone = [ui.text(f"Red_rb_g{i}") for i in range(1, slots + 1) if ui.on(f"Red_rb_g{i}")]
    w.call("rulebookSearch", red, "perpetual")
    check(alone == [ui.text(f"Red_rb_g{i}") for i in range(1, slots + 1) if ui.on(f"Red_rb_g{i}")], f"search '(P)': as 'perpetual' {alone[:2]}")
    width, wrong = advance_table(script), []                 # 436: the list less its padding; an Arial line is 1.15 high
    for query in ("discard", "true damage", "(OS)", "steal"):
        w.call("rulebookSearch", red, query)
        for b in (f"Red_rb_g{i}" for i in range(1, slots + 1) if ui.on(f"Red_rb_g{i}")):
            row = ui.text(b).split("\n")
            if max(width(x, 14) for x in row) > 436 or len(row) * 14 * 1.15 > float(ui.attrs[b]["preferredHeight"]):
                wrong.append((query, row, ui.attrs[b]["preferredHeight"]))
    check(not wrong, f"a found page's lines fit its button {wrong[:3]}")
    for query in ("stall", "true damage", "(1CD)", "(1cd) 50%", "zzqqxx", "items", "Status Effects", "(OS)", "(Action)", "nme",
                  "nme shop", "(-1/1CD)", "(3CD)"):
        w.call("rulebookSearch", red, query)
        hits = search(query)
        listed = listing()
        title = ui.values.get("Red_rb_title")
        check(listed == hits[:slots] and (title == "Nothing found") == (not hits) and ("+" in (title or "")) == (len(hits) >= slots),
              f"search {query!r}: pages {[i + 1 for i in listed]} ({title})")
        if query == "(OS)":
            snip = ui.text("Red_rb_g1").split(":  ", 1)[-1].lower()
            check(whole("os", snip), f"search '(OS)': the snippet shows OS, not 'most' ({snip!r})")
        if query == "nme":
            snip = ui.text("Red_rb_g1").split(":  ", 1)[-1].lower()
            check(ui.on("Red_rb_g1") and "n.m.e" in snip, f"search 'nme': the snippet shows N.M.E. ({snip!r})")
        if query == "(-1/1CD)":
            check(listed and pages[listed[0]].get("name") == "Timing Tags", f"search '(-1/1CD)': Timing Tags first ({listed})")
        if query == "(3CD)":
            snip = ui.text("Red_rb_g1").split(":  ", 1)[-1].lower()
            check(ui.on("Red_rb_g1") and "xcd" in snip, f"search '(3CD)': the XCD row ({snip!r})")
        if hits and query == "stall":
            w.log.clear()
            w.call("rulebookGo", red, None, "Red_rb_g1")
            check([e[1] for e in w.log if e[0] == "page"] == [hits[0]], f"a found page turns the PDF there ({hits[0]})")
    heads = sorted({h for p in pages for h in p.get("h") or []})             # pages.json "h": the section headings
    wrong = []
    for h in heads:                                                          # each lists a page with it first, else its chapter's
        w.call("rulebookSearch", red, h)
        listed = listing()
        words = h.lower().split()
        top = listed and (h in (pages[listed[0]].get("h") or []) or listed[0] == own_page(h) or all(re.search(rf"(?<![a-z0-9]){re.escape(x)}", pages[listed[0]]["name"].lower()) for x in words))
        if listed != search(h)[:slots] or not top:
            wrong.append((h, [i + 1 for i in listed[:3]]))
    if heads:
        check(not wrong, f"each of {len(heads)} section headings ('item shop', 'specifics') lists a page with it first, else its chapter: {wrong[:5]}")
    syntax = next(i for i, p in enumerate(pages) if p.get("name") == "Status Effects 2")   # its "[X]T[Y]" row
    for query in ("2T1", "2T", "5T1", "1T1 Restrained", "2T1 Poison", "5T", "5t", "5T Poison"):   # as cards print it; "5T" starts "5T1"
        w.call("rulebookSearch", red, query)
        listed = listing()
        others = [i for i in search(query.partition(" ")[2]) if i != syntax] if " " in query else []
        check(listed == [syntax] + others[:slots - 1], f"search {query!r}: Status Effects 2 first, then its other words' pages {[i + 1 for i in listed]}")
    known = {**details, "terms": {"Life steal": "Heals <i>.", "Status effect": "A buff or debuff."}, "sections": {"Life steal": ["damage-types", "life steal"]},
             "spellings": {"life steal": "Life steal", "lifesteal": "Life steal", "de buff": "Status effect", "status effect": "Status effect"}}
    w9 = World(script, {"ObjectStates": [book("")]}, [])   # a term: its words first; the click: its section, else the first page found
    w9.seat("Red")
    w9.g.onLoad("")
    w9.wait.flush()
    w9.respond(json.dumps(known), pages_text)
    w9.call("openRulebook", "Red")
    life, effect = own_page("life steal", known), "Status effect:  A buff or debuff."
    for query, words, to in (("Lifesteal", f"Life steal:  Heals <<b></b>i>.  p. {(life or 0) + 1}", life), ("status effect", effect, search("status effect", known)[0]),
                             ("de-buff", effect, None), ("hand", None, search("hand", known)[0])):
        w9.call("rulebookSearch", w9.players["Red"], query)
        w9.log.clear()
        w9.call("rulebookGo", w9.players["Red"], None, "Red_rb_g1")
        top, turned = w9.ui.text("Red_rb_g1"), [e[1] for e in w9.log if e[0] == "page"]
        check((top == words if words else top.startswith("p. ")) and listing(w9.ui) == search(query, known)[:slots] and turned == [to] * (to is not None),
              f"search {query!r}: {'its words first, ' if words else ''}a click turns to {turned} ({top!r}, pages {[i + 1 for i in listing(w9.ui)]})")
    w.call("closeRulebook", red)
    check(not ui.on("Red_rb"), "X closes the rulebook panel")

    # ---- card finder ----
    w.run(w.table_menu["Find a card"], "Red", w.vec(10, 1, 10), what="Find a card")
    check(ui.on("Red_fc"), "Find a card opens")
    w.call("finderSearch", red, card["n"].lower())
    check(ui.text("Red_fc_g1").startswith(card["n"]), f"search by name: first {ui.text('Red_fc_g1')!r}")
    w.spawns.clear()
    w.call("finderGo", red, None, "Red_fc_g1")
    w.call("finderGo", red, None, "Red_fc_g1")
    ok = len(w.spawns) == 2 and all(face_path(s["data"]) == face_path(cards[0]) and s["rotation"][2] == 180 for s in w.spawns)
    check(ok, "a found card spawns into the hand face down, every click")
    w.call("finderSearch", red, "zzqqxx")
    check(ui.values.get("Red_fc_title") == "No card found" and not ui.on("Red_fc_g1"), "nothing found")
    finder_rows = lambda: (ui.values.get("Red_fc_title"), [ui.text(i) for i in sorted(ui.ids) if i.startswith("Red_fc_g") and ui.on(i)])
    w.call("finderSearch", red, "5 star")
    one = finder_rows()
    w.call("finderSearch", red, "5 stars")
    check(one[0] != "No card found" and finder_rows() == one, f"a plural finds what its singular does: '5 stars' {finder_rows()[0]!r}, '5 star' {one[0]!r}")
    ones = [c for c in details["cards"].values() if c.get("st") is not None and int(c["st"]) == 1]
    w.call("finderSearch", red, "1 star")
    title, rows = finder_rows()
    check(rows and all(r.endswith(" 1★") for r in rows) and title.split()[0] == str(len(ones)),
          f"'1 star' lists the 1★ cards only, not every '1' ((1CD)): {title!r}, {len(ones)}")
    words = lambda c: " ".join([c.get("n", ""), c.get("k", "")] + [(details["types"].get(t) or {}).get("n", "") for t in c.get("t") or []] + list(c.get("al") or [])).lower()
    w.call("finderSearch", red, "1 star creature")
    title, rows = finder_rows()
    check(all(r.endswith(" 1★") for r in rows) and (title == "No card found") == (not any("creature" in words(c) for c in ones)),
          f"'1 star creature': 1★ creatures only ({title!r})")
    foods = sum("food" in (c.get("t") or []) for c in details["cards"].values())
    w.call("finderSearch", red, "food")
    check(foods and ui.values.get("Red_fc_title").split()[0] == str(foods), f"'food' finds every food-typed card ({ui.values.get('Red_fc_title')!r}, {foods})")
    w.call("finderSearch", red, "status effects")
    kinds = [c.get("k") in ("Buff", "Debuff") for c in details["cards"].values()]
    says = sum("status effects" in (c.get("a") or "").lower().replace("\n", " ") for c, k in zip(details["cards"].values(), kinds) if not k)
    title, rows = finder_rows()
    check(any(kinds) and title.split()[0] == str(sum(kinds) + says) and all(re.search(r"   (Buff|Debuff)\b", r) for r in rows),
          f"'status effects' finds every buff and debuff, then the cards that print it ({title!r}, {sum(kinds)} + {says})")
    named, series = {}, details.get("series") or []
    for c in details["cards"].values():
        named.setdefault(plain(c["n"]), []).append(c)

    def starts(c, q):                                   # Global.lua: q starts a word of the card's (no letter or digit before)
        se = c.get("se") or 0
        text = " ".join([words(c), *(c.get("t") or []), *(f"({g})" for g in c.get("g") or []), series[se - 1] if 0 < se <= len(series) else ""]).lower()
        return any(re.search(rf"(?<![a-z0-9\x80-\U0010ffff]){q}", t) for t in (text, re.sub(r"[^ a-z0-9\x80-\U0010ffff]", "", text)))
    for q in ("buff", "od"):                            # "debuff", "food": after
        w.call("finderSearch", red, q)
        top = [any(starts(c, q) for c in named.get(ui.text(f"Red_fc_g{i}").split("   ")[0], [])) for i in range(1, 25) if ui.on(f"Red_fc_g{i}")]
        check(top == sorted(top, reverse=True), f"{q!r}: cards where it starts a word first {top}")
    told = lambda c: " ".join([words(c), *(c.get("t") or []), *(f"({g})" for g in c.get("g") or []),
                               series[c["se"] - 1] if 0 < (c.get("se") or 0) <= len(series) else ""]).lower()
    ability, every = lambda c: (c.get("a") or "").lower(), list(details["cards"].values())
    q = next((q for q in ("piercing", "summon", "negate") if not any(q in told(c) for c in every)), "")
    w.call("finderSearch", red, q)
    title, rows = finder_rows()
    held = [any(q in ability(c) for c in named.get(r.split("   ")[0], [])) for r in rows]
    w.call("finderSearch", red, "burn")
    burn = [any("burn" in told(c) for c in named.get(r.split("   ")[0], [])) for r in finder_rows()[1]]
    check(q and held and all(held) and title.split()[0] == str(sum(q in ability(c) for c in every)) and burn and all(burn),
          f"a word no card's name, kind, type, tag or series holds: the cards whose ability holds it ({q!r}: {title!r}); "
          f"'burn', in names: those only {burn}")
    seen, line = {}, lambda c: ability(c).replace("\n", " ")
    for q, holds in (("pf", lambda c: "pf" in line(c)), ("life steal", lambda c: "lifesteal" in line(c)), ("max hp", lambda c: "max hp" in line(c) or any(t[1] == "Max HP" for t in c.get("w") or [])),
                     ("inflict burning", lambda c: all(x in told(c) + line(c) for x in ("inflict", "burning")))):
        w.call("finderSearch", red, q)
        title, rows = finder_rows()
        seen[q] = (title, sum(map(holds, every)), [any(map(holds, named.get(r.split("   ")[0], []))) for r in rows])
    check(all(top and top[-1] and top == sorted(top) and int(t.split()[0]) >= n for t, n, top in seen.values()),
          f"a word that starts no name: the cards named by it, then those whose ability prints it, its term, or the words side by side or apart {seen}")
    held_by = lambda c: [told(c), re.sub(r"[^ a-z0-9\x80-\U0010ffff]", "", told(c)), ability(c).replace("\n", " ").replace("'", "")]
    hay = " | ".join(t for c in every for t in held_by(c))
    lines = lambda c: ability(c).split("\n")            # a line's last letters and the next line's first, held by no card
    glued = sorted({g for c in every for a, b in zip(lines(c), lines(c)[1:]) if (g := a[-3:] + b[:3]).isascii() and g.isalpha()
                    and all(x not in hay and x not in "status effect" for x in (g, g.removesuffix("s")))})
    found = []
    for g in glued:
        w.call("finderSearch", red, g)
        found += [g] if ui.values.get("Red_fc_title") != "No card found" else []
    check(glued and not found, f"a word only across an ability's line break: no card found ({len(glued)}) {found[:5]}")
    flat = lambda t: "".join(ch for ch in t.lower() if ch.isalnum() or not ch.isascii())    # Global.lua unpunct(t, "")
    late = []                                           # a name, typed as written or without punctuation: that name first
    for n in sorted({c["n"] for c in details["cards"].values()}):
        if any(ch.isupper() and not ch.isascii() for ch in n) or re.search(r"(^|\s)[1-9](★|\s|$)", n):
            continue                                    # Lua lowers ASCII only; a lone digit is the stars
        for q in (n.lower(), " ".join(flat(x) for x in n.lower().split())):
            w.call("finderSearch", red, q)
            if not ui.on("Red_fc_g1") or flat(ui.text("Red_fc_g1").split("   ")[0].replace("<b></b>", "")) != flat(n):
                late.append(q)
    check(not late, f"a name typed in full, punctuation or not, lists that name first ({len(late)}: {late[:5]})")
    grey = w.players["Grey"]
    w.run(w.table_menu["Find a card"], "Grey", w.vec(10, 1, 10), what="Grey: Find a card")
    w.call("finderSearch", grey, card["n"].lower())
    w.spawns.clear()
    w.call("finderGo", grey, None, "Grey_fc_g1")
    check(len(w.spawns) == 1 and w.spawns[0]["position"][0] == 10 and w.spawns[0]["rotation"][2] == 0,
          "a spectator's card spawns face up where the table was right-clicked")
    stray = Obj(w, "CardCustom", "Stray", "stray1", {"Name": "CardCustom", "CardID": 100, "CustomDeck": {
        "1": {"FaceURL": RAW + "main/MDW/Nothing_Here.png"}}})
    w.told.clear()
    w.run(w.g.showDetails, "Red", stray, what="unknown card")
    check(("Red", "No details for this card.") in w.told, "a card the data lacks: no details")
    bare = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())    # noqa: E731
    names = {bare(c["n"]) for c in details["cards"].values()}
    old, alias = next((c, a) for c in details["cards"].values() for a in c.get("al") or [] if bare(a) not in names)
    for nick in (old["n"].upper() + ".", alias):            # an older copy's card, renamed since (its picture gone)
        stray._name, stray.is_face_down = nick, False
        for k in (1, 2, 3):
            w.call("closeDetails", red, None, f"Red_d{k}_close")
        w.told.clear()
        w.run(w.g.showDetails, "Red", stray, what=f"renamed card {nick!r}")
        check(not w.told and ui.values.get("Red_d1_title") == plain(old["n"]), f"a renamed card ({nick!r}): its details by name")
    stray.is_face_down = True
    w.run(w.g.showDetails, "Red", stray, what="renamed card face down")
    check(("Red", "No details for this card.") in w.told, "a renamed card face down: no details")

    # ---- the palette's colours, hovers (status words, timing tags, type words), and text that looks like rich text ----
    path = face_path(cards[0])
    st = {"Burn": {"x": "3 DMG <hot>, -1 SPD", "k": "debuff", "c": "#db923d", "xc": [["-1 SPD", "#ffd21f"]], "p": path},
          **{f"S{i}": {"x": f"rule {i}", "k": "buff"} for i in range(1, 7)}}
    tags = {"1CD": {"g": "turn", "m": "Cooldown: needs 1 turn of charge"}, "OS": {"g": "trigger", "m": "On summon"},
            "BOGT": {"g": "forced", "m": "Beginning of global turn (forced)"}}
    long_rule = " ".join(["Immune to Corruption and every other long word in this rule"] * 6)
    types = {"fire": {"n": "Fire", "x": "Immune to Smoldering, Burning, Blazing", "c": "creature-types", "ic": "#f8af1e"},
             "darkmatter": {"n": "Dark Matter", "x": long_rule, "c": "creature-types", "ic": "blue"},
             "offensiveminion": {"n": "Offensive Minion", "x": "Offensive minions occupy the same field.", "c": "minions", "ic": "#826545"},
             "attack": {"n": "Attack", "x": "These items do damage.", "c": "item-types", "ic": "#686460"}}
    odd = {**details["cards"][path], "n": "Rose <b>Thorn</b> <color=#ff0000>x", "nc": [["Thorn", "#ff7a1a"]], "al": ["Zqrose"],
           "a": "<i>Burn</i> a Burn, then Burn<3\nBurn\n(1cd) offensive minion: fire, darkmatter; (OS)/(BOGT) not Fire, firework or attack",
           "ac": [["Burn", "#ff0000", 2], ["Burn<3", "#00ff00"], ["gone", "#0000ff"], ["Burn", "#0000ff"]],
           "x": ["Burn", "Gone", *list(st)[1:]], "b": "too strong"}   # b: an old tts.json's ban, shown nowhere (owner 11-15)
    w4 = World(script, save, zones)
    w4.seat("Red")
    w4.g.onLoad("")
    w4.wait.flush()
    series = [*details.get("series", []), "Xqj'vkq: Zqf Saga"]
    odd["se"] = len(series)
    odd_details = {**details, "statuses": {**details["statuses"], **st}, "tags": {**details["tags"], **tags},
                   "types": {**details["types"], **types}, "cards": {**details["cards"], path: odd}, "series": series}
    w4.respond(json.dumps(odd_details), pages_text)
    w4.run(w4.g.showDetails, "Red", Obj.of(w4, cards[0]), what="Card details: colours")
    title, text = w4.ui.values.get("Red_d1_title") or "", panel_text(w4.ui, "Red_d1")
    check(title == "Rose <<b></b>b>Thorn<<b></b>/b> <<b></b>color=#ff0000>x" and title == plain(odd["n"]),
          f"the name plain (no nc), the card's own '<' no tag {title!r}")
    check(not text_wrong(w4.ui, "Red_d1", odd, odd_details) and not w4.ui.attrs["Red_d1_text"].get("tooltip"),
          f"the text: the kind line, the stats, the ability; no ban, TIMING TAGS, TYPES or STATUS EFFECTS; no tooltip on it "
          f"{text_wrong(w4.ui, 'Red_d1', odd, odd_details)}")
    check("anned" not in (w4.ui.values.get("Red_d1_text") or ""), f"a banned card (b): no ban line {w4.ui.values.get('Red_d1_text')!r}")
    check("<<b></b>i>Burn<<b></b>/i> a <color=#ff0000>Burn</color>, then <color=#00ff00>Burn<<b></b>3</color>\n<color=#0000ff>Burn</color>" in text,
          "the ability in its colours: the nth find, a piece not found skipped, '<' no tag")
    laid = ability_lines(w4.ui, "Red_d1")
    tips = {"".join(c[0] for c in drawn(t)): tip for _, els, _ in laid for t, tip in els}
    width = advance_table(script)
    dm = tips.get("darkmatter;", "")
    check([[tip for _, tip in els] for _, els, _ in laid[:2]] == [["", st["Burn"]["x"], ""], [st["Burn"]["x"]]]
          and not ability_wrong(w4.ui, "Red_d1", odd, odd_details, 496, 16, width) and not style_wrong(w4.ui, "Red_d1"),
          f"the ability line by line, each status word its rule on hover, as the panel, the rest no tooltip "
          f"{ability_wrong(w4.ui, 'Red_d1', odd, odd_details, 496, 16, width) + style_wrong(w4.ui, 'Red_d1')} {laid[:2]}")
    check(tips.get("(1CD)") == tags["1CD"]["m"] and tips.get("(OS)/(BOGT)") == "(OS): On summon\n(BOGT): Beginning of global turn (forced)",
          f"a timing tag its meaning on hover (as written: '1cd'); two in a word, each 'tag: meaning' {tips}")
    check(tips.get("fire,") == types["fire"]["x"] and tips.get("offensive minion:") == types["offensiveminion"]["x"]
          and "\n" in dm and dm.replace("\n", " ") == long_rule and all(width(x, 16) <= 496 for x in dm.split("\n"))
          and all(not tip for t, tip in tips.items() if any(w in t for w in ("Fire,", "firework", "attack"))),
          f"a creature or minion type's word its rule on hover, a long one in lines the text's width; 'Fire', 'firework' "
          f"and an item type's word none {tips}")
    many = {f"Term{i}": f"says {i}" for i in range(1, 10)}   # terms: in a coloured piece all of it, none in a status word, none unknown;
    for said, told, want in (("Deal 3 CDMG, piercing\nBurn piercing", [["CDMG", "CDMG"], ["piercing", "Piercing"], ["Burn", "Burn"], ["Deal", "Gone"]],   # more than
                        {"3 CDMG,": "Counter damage.", "piercing": "Ignores DEF.", "Burn": st["Burn"]["x"]}),   # the rows hold: the last without,
                       ("\n".join(f"a term{i}" for i in range(1, 10)) + "\nBurn", [[f"term{i}", f"Term{i}"] for i in range(1, 10)],   # never a status
                        {**{f"term{i}": f"says {i}" for i in range(1, 7)}, "Burn": st["Burn"]["x"]})):
        card = {**odd, "a": said, "w": told, "ac": [["3 CDMG", "#ffaa00"], ["Burn", "#ff0000"]] if "CDMG" in said else [["Burn", "#ff0000"]]}
        w6 = World(script, save, zones)
        w6.seat("Red")
        w6.g.onLoad("")
        w6.wait.flush()
        w6.respond(json.dumps({**odd_details, "terms": {**many, "CDMG": "Counter damage.", "Piercing": "Ignores DEF.", "Burn": "not this"},
                               "cards": {**details["cards"], path: card}}), pages_text)
        w6.run(w6.g.showDetails, "Red", Obj.of(w6, cards[0]), what="Card details: terms")
        got = {"".join(c[0] for c in drawn(t)): tip for _, els, _ in ability_lines(w6.ui, "Red_d1") for t, tip in els if tip}
        check(got == want, f"a term its definition on hover {got}")
    w7 = World(script, save, zones)                         # a seat only Tabletop Simulator 2.0 has
    w7.players["Navy"] = Player(w7, "Navy")
    w7.seat("Navy")
    w7.g.onLoad("")
    w7.wait.flush()
    w7.respond(json.dumps(details), pages_text)
    w7.run(w7.g.showDetails, "Navy", Obj.of(w7, cards[0]), what="Card details: a seat of 2.0's")
    check(w7.ui.on("Navy_d1") and bool(w7.ui.values.get("Navy_d1_title")), "Card details open at a seat only 2.0 has")
    inks = {}
    for _, els, _ in laid:
        for t, _ in els:
            ch = drawn(t)
            for word in ("fire", "offensive minion", "darkmatter", "Fire", "firework", "attack", "Burn<3", "(1CD)"):
                for m in re.finditer(rf"(?<![A-Za-z]){re.escape(word)}(?![A-Za-z])", "".join(c[0] for c in ch)):
                    inks.setdefault(word, set()).update(c[1:] for c in ch[m.start():m.end()])
            inks.setdefault("after fire", set()).update(c[1:] for c in ch[4:] if "".join(c[0] for c in ch).startswith("fire,"))
    check(inks.get("fire") == {("#f8af1e", False)} and inks.get("offensive minion") == {("#826545", False)}
          and inks.get("after fire") == {(None, False)} and inks.get("darkmatter") == {(None, False)}
          and all(inks.get(w) == {(None, False)} for w in ("Fire", "firework", "attack"))
          and inks.get("Burn<3") == {("#00ff00", False)} and inks.get("(1CD)") == {(BADGE["turn"], True)},
          f"a type's word in its type's colour (ic), the rest of its text plain; one whose ic isn't #rrggbb plain; 'Fire', "
          f"'firework' and an item type's word plain; status words and badges in their own colours {inks}")
    burn = next((f"Red_d1_c{r}_1" for r in range(1, 3) if w4.ui.on(f"Red_d1_c{r}_1")), None)
    check(burn and w4.ui.text(burn) == "+ Burn" and not w4.ui.attrs[burn].get("tooltip"), f"'+ Burn': no rule on hover {burn and w4.ui.attrs[burn]}")
    w4.run(w4.table_menu["Find a card"], "Red", w4.vec(10, 1, 10), what="Find a card: '<' in a name")
    w4.call("finderSearch", w4.players["Red"], "thorn</b>")
    check(w4.ui.text("Red_fc_g1").startswith(plain(odd["n"]) + "   "), f"the finder's row: the name, '<' no tag {w4.ui.text('Red_fc_g1')!r}")
    w4.call("finderSearch", w4.players["Red"], "zqrose")
    check(w4.ui.on("Red_fc_g1") and w4.ui.text("Red_fc_g1").startswith(plain(odd["n"])), f"a card's alias finds it (al) {w4.ui.values.get('Red_fc_title')!r}")
    row = plain(odd["n"]) + "   " + (odd.get("k") or "") + (f" {int(odd['st'])}★" if odd.get("st") else "")
    check(w4.ui.text("Red_fc_g1") == row, f"a banned card's finder row: no '· Banned' {w4.ui.text('Red_fc_g1')!r}")
    w4.call("finderSearch", w4.players["Red"], "zqrose banned")
    check(w4.ui.values.get("Red_fc_title") == "No card found", f"'banned' does not find a card by its ban {w4.ui.values.get('Red_fc_title')!r}")
    got = {}
    for q in ("vkq", "zqf saga", "xqjvkq", "xqj'vkq:", "jvkq"):
        w4.call("finderSearch", w4.players["Red"], q)
        got[q] = w4.ui.on("Red_fc_g1") and w4.ui.text("Red_fc_g1").startswith(plain(odd["n"]))
    check(got == {"vkq": True, "zqf saga": True, "xqjvkq": True, "xqj'vkq:": True, "jvkq": False},
          f"a series word's start finds its cards, punctuation or not; mid-word not (se) {got}")

    # ---- every card's details at each size ----
    w5 = World(script, save, zones)
    w5.seat("Red")
    w5.g.onLoad("")
    w5.wait.flush()
    w5.respond(details_raw, pages_text)
    ui5, red5, bad, cut, laid_n, width, inked_n, termed, without = w5.ui, w5.players["Red"], [], 0, 0, advance_table(script), 0, 0, []
    def at(kind, i, rows):
        return next((f"Red_d1_{kind}{r}_{i}" for r in range(1, rows + 1) if ui5.on(f"Red_d1_{kind}{r}_{i}")), None)
    for d in cards:
        c = details["cards"][face_path(d)]
        rules, named = chapters_of(c, details), named_of(c, details)
        o = Obj.of(w5, d)
        o.is_face_down = False
        w5.run(w5.g.showDetails, "Red", o, what=f"Card details: {c['n']}")
        if not (ui5.on("Red_d1") and ui5.values.get("Red_d1_title") == plain(c["n"])):
            bad.append((c["n"], "no panel"))
            continue
        for size in (1, 2, 3):
            for b in ["smaller"] * 3 if size == 1 else ["bigger"]:
                w5.call("detailsSize", red5, None, f"Red_d1_{b}")
            shown = [ui5.text(b) for b in (at("r", i, 3) for i in range(1, 6)) if b]
            if shown != [f"Rules: {details['chapters'][r]['title']}" for r in rules[:5]]:   # RULE_BUTTONS
                bad.append((c["n"], size, shown))
            for kind, n, rows in (("rules", 5, 3), ("cards", 6, 2), ("decks", 8, 3)):
                for r in range(1, rows + 1):
                    ws = [int(ui5.attrs[b]["preferredWidth"]) for b in (f"Red_d1_{kind[0]}{r}_{i}" for i in range(r, n + 1)) if ui5.on(b)]
                    if ws and sum(ws) + 6 * (len(ws) - 1) > int(ui5.attrs[f"Red_d1_{kind}{r}"]["width"]):
                        bad.append((c["n"], size, f"{kind}{r}", ws))
            bad += [(c["n"], size, x) for x in text_wrong(ui5, "Red_d1", c, details) + tip_wrong(ui5, "Red_d1") + style_wrong(ui5, "Red_d1")]
            cut += sum(1 for b, button, text in panel_ids(ui5, "Red_d1") if button and not text and ui5.on(b) and ui5.attrs[b].get("tooltip"))
            how = (440, 540, 660)[size - 1] - 44, (14, 16, 18)[size - 1], width
            bad += [(c["n"], size, x) for x in ability_wrong(ui5, "Red_d1", c, details, *how)]
            if c.get("w"):
                got = terms_shown(ui5, "Red_d1", c, details, *how) or 0
                termed, without = termed + got, without + [(c["n"], size)] * (got < len(c["w"]))
            laid_n += bool(ability_lines(ui5, "Red_d1"))
            for ch in (drawn(t) for _, els, _ in ability_lines(ui5, "Red_d1") for t, _ in els):
                inked_n += sum(1 for s, e, k in type_hits(ch, details) if ink(details, k) and all(x[1] == ink(details, k) for x in ch[s:e]))
        for i, (name, path) in enumerate(named[:6], 1):
            b = at("c", i, 2)
            w5.spawns.clear()
            if b:
                w5.call("spawnNamed", red5, None, b)
            if not b or spawn_label(ui5, b) != f"+ {name}" or len(w5.spawns) != 1 \
                    or face_path(w5.spawns[0]["data"]) != path or path.startswith(LARGE) and w5.spawns[0]["scale"] != [3, 1, 3]:
                bad.append((c["n"], f"+ {name}"))
        w5.call("closeDetails", red5, None, "Red_d1_close")
    check(not bad and cut, f"every card's details at each size ({len(cards)} cards): the text the kind line, stats and ability "
          f"(no rule sections), each chapter a whole Rules button, rows fit, each '+ name' spawns its card; a button's tooltip "
          f"only on a name cut short ({cut}), above the buttons; every tooltip in TIP's style; {laid_n} card sizes' abilities "
          f"line by line, drawn as one text would (type words in their colours: {inked_n}), each hover its rule ({len(bad)} wrong) {bad[:5]}; "
          f"{termed} terms with their definition, {len(without)} card sizes without all of theirs {without[:5]}")

    # ---- a download refused or failed ----
    told_cards = "The card list couldn't be downloaded, so Card details and Find a card won't open. "
    told_pages = "The rulebook's page list couldn't be downloaded, so the rulebook's Contents and search and the Rules buttons won't open. "
    host_can = "If Tabletop Simulator blocked it, the host can allow it in Settings > Mod Permissions, then load this table again."
    w3 = World(script, save, zones)
    w3.seat("Red", "Blue")
    w3.players["Blue"].host = True
    w3.run(w3.g.onLoad, "", what="onLoad (refused)")
    w3.told.clear(), w3.shout.clear()
    for _, cb in w3.web:
        cb(w3.to_lua({"is_error": True, "error": "blocked", "text": ""}))
    w3.wait.flush()
    check(w3.told == [("Blue", told_cards + told_pages + "If Tabletop Simulator blocked it, allow it in Settings > Mod Permissions, then "
                       "load this table again.")] and not w3.shout, f"both downloads refused: the host told once {w3.told} {w3.shout}")
    w3.told.clear()
    w3.run(w3.g.showDetails, "Red", Obj.of(w3, cards[0]), what="Card details (refused)")
    w3.run(w3.g.openFinder, "Red", what="Find a card (refused)")
    w3.run(w3.g.openRulebook, "Red", what="rulebook (refused)")
    check(w3.told == [("Red", told_cards + host_can)] * 2 + [("Red", told_pages + host_can)] and not w3.ui.builds,
          f"a click then: why nothing opens {w3.told}")
    for what, answer in [("a 404", {"is_error": False, "response_code": 404, "text": "404: Not Found"}),
                         ("not JSON", {"is_error": False, "response_code": 200, "text": "<html>"})]:
        w7 = World(script, {"ObjectStates": []}, [])       # no host at the table: everyone is told
        w7.seat("Red")
        w7.run(w7.g.onLoad, "", what="onLoad")
        w7.shout.clear()
        for url, cb in w7.web:
            w7.run(cb, w7.to_lua(answer if "tts.json" in url else {"is_error": False, "response_code": 200, "text": pages_text}), what=url)
        check(len(w7.shout) == 1 and w7.shout[0].startswith(told_cards + "If "), f"tts.json {what}, the pages in: told of the card list only {w7.shout}")
    w8 = World(script, {"ObjectStates": []}, [])
    w8.g.WebRequest = w8.lua.eval("{get = function() error('no network access') end}")
    w8.run(w8.g.onLoad, "", what="onLoad (WebRequest.get fails)")
    check(len(w8.shout) == 1 and told_cards + told_pages in w8.shout[0], f"WebRequest.get itself failing: told the same {w8.shout}")

    for world in (w, w2, w3, w4, w5, w9):
        hits = list(world.lua.eval("PATTERN_HITS").values())
        check(not hits, f"no Lua patterns {hits[:3]}")
        check(not world.ui.unknown, f"every UI id set exists {world.ui.unknown[:3]}")
        check(not world.prints, f"no prints {world.prints[:3]}")
        check(world is w3 or not world.logs, f"the data in: nothing logged {world.logs[:3]}")


try:
    main()
except Exception as e:                                     # a crash is a failure too
    check(False, f"crashed: {type(e).__name__}: {e}")
print(f"{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
