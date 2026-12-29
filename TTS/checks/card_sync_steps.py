"""card-sync.yml's lanes and step scripts, offline: which jobs and steps run, both gates, the fonts, the commits.

    python3 card_sync_steps.py [group ...]    (default every group in GROUPS; needs git 2.37+, bash and jq (flock: a stand-in
    where the host has none); no network)
1. The step plans: every step's `if:` evaluated as GitHub does (&&, ||, !, ==, the status functions, the implicit
   success()), per lane. Data (Card data, and after the bake): a dry run commits, posts and dispatches nothing; switched
   it posts, commits data and dispatches the site and the checks (after the bake, whatever the data did; a push's
   and a named cards re-parse's early too); a failed build commits and posts nothing. Main (Bake and save): bake, save, M and the re-pin of baked PNGs; bake=none skips the bake; a rejected or late M re-pins nothing; GO from Pending edits runs the
   stages. A failed live job (a retry too) alerts, a dry one doesn't; the deadline's reserve covers the caps of Commit
   main and every later step; after runs the data steps with AFTER = the main lane's last commit (M, or R on it)
   and RECORDS, also for a bake that only recorded verdicts.
2. The data Gate on sandbox history (the data lane's depth-1 checkout from Cards start, its history from History start,
   History join and History wait (.github/actions/history); failed, fetched once more; failed again, the job fails;
   History start's fetch late: the cached copy, restored, fetches the commits since it and is joined first, a broken
   one waits for the fetch; site.yml's History start, join and wait the same cases; Cards start failed: the checkout as
   ever): stoogedings-src/ alone
   and a hand-edited save don't start the data lane; fonts, stoogedings.json, an upper-case .PSD and the creation dates do; AFTER does, without the dispatch's inputs; so does the builder's rulebook text when it differs from db/rulebook.json (a chapter not checked out: not compared). The Build
   step's arguments: the dispatch's inputs, none after the bake; --own the main lane's commits since the last build.
   The main Gate: a push and a dispatch go; the schedule goes when a card input or the save changed (the lane's own
   commits aside) since the last live run whose Bake and save succeeded (faked run lists; dry runs passed over), or
   none is found; with nothing changed, a PSD-kind website edit sends it to the Pending edits step.
3. The fonts: a cache hit restores them outside the sparse patterns; after the Fonts tree step the bake's fast-forward
   merge (git_commit.local_commit's) keeps them (without it git deletes them: the control). A push's and a follow-up's
   come before their wait (Fonts first): Newest's reset keeps them; a font push in the wait: fetched again, current.
4. The Bake step's arguments: --pending for a push's run, a schedule, their retries and bake=pending, not for another
   dispatch.
5. Commit main's own script on a sandbox origin: M pushed with its outputs (baked, pngs); a push that failed but landed
   counts as pushed; main moved: M is dropped and one new run is dispatched (marked retry, the bake carried, no data
   inputs), none from a retry or while another run is unfinished; past minute 60 nothing is pushed. Re-pin: the save
   run again on M, a change is a second commit on M; none when the links were current or main moved. The save starts
   in the background before the rulebook PDF; TTS save waits for it (its report, changed, its exit code). A look's new
   key no landed M carried: kept as an artifact named for HEAD's pages.json (no ref), read back for it only.
6. The timer: the schedule's run looks for a push run about to bake (Another timer: one with its Bake and
   save queued or in its Guards' fixes; not itself, not one stuck 40 minutes; unreadable runs count as none) and skips
   its main lane when there is one (no cancel: the data lane ran); else it goes. A push's run has no timer: its main
   lane sets up at once and waits in itself for its guards (no sleep); a dispatch's
   at once; a follow-up's (input guards) two lanes set up, then wait for that guards run's Land, then take main's head. The data lane runs at once on every event but a retry. A chained run looks like the schedule; its main Gate is
   the schedule's.
7. Tell Discord on faked runs and commit comments: once per broken push, by the marker comment on its head commit (a
   push's run and a guards follow-up: the marker only; Card guards' marker counts); a run without a push also once per
   failing streak of its lane (the newest other live run where the lane ended; runs that skipped it, and dry runs,
   passed over) and once a lane per run (after sees data's failure), then the marker on its head. The post: the
   standards webhook's, flags 4, no ping, the failed steps named; unread comments post anyway; a failed post marks nothing.
8. The verdicts (AutoCroissant docs/Finished/session-2026-10-26/CARD_SYNC_VERDICTS.md): Bake records keeps M's part only when M landed (the
   baked events get M), records nothing on a dry run; every data job looks for unmerged records; the data gate goes for
   records alone; Build passes them on and lists them in bake-records.json; Guard
   events finds a guards commit's guard-events.json through its Guarded-push run (faked gh), skips one naming another
   commit, and warns for one not found.
9. The chain (faked gh): Leftover edits counts the pending website edits; Chain dispatches at once for cards still to
   re-parse, unmerged bake records, pending edits or a rulebook PDF the website lagged (not after the schedule's lane or
   a chained one); none when nothing is left, a lane failed, another live run's lane reads it (queued, waiting), after
   CHAIN_IDLE runs without progress or CHAIN_MAX runs (said in the summary), or on a dry run; a fork's run's bake
   records are passed over; the dispatch is tried 3 times. A push's run also looks after its data lane (Chain after the
   data, the same step), so a re-parse goes on at once; it passes over this run's own bake records (its after job
   merges them), Chain does not. TTS names this run's data commit moved after its save read the
   data: one plain run (no chain input), past the caps; none while another run's lane reads it.
10. One main lane per guarded push (P-2; faked gh and curl): Guards' fixes (in the push's Bake and save, after its setup)
   waits for the push's own guards' check job (conditional reads 1 s apart, 3 s after 2 minutes or 15 changed in a row),
   then skips the rest of the push's main lane (its Gate on) when that guards run has
   fixes to land (card-guards.yml's "Fixes to land"; unfinished, or done with Follow up started), or keeps it to the save
   alone (no bake, rulebook PDF, redraw or leftovers) when they keep every card picture ("Pictures kept"), the schedule's and a
   chain's while any guards run with fixes is unfinished; it goes when the guards have nothing to land, failed to start
   Card sync, were cancelled, are absent or unreadable. A follow-up's wait ends at its guards run's Landed or the check
   job's end (never another job's), holds nothing, slows to 15 s looks after 2 minutes and stops at 60. card-guards.yml's
   side: the names Card sync reads, Plan's fixes (a push in on mode with writes), the check job's Start Card sync right
   after Fixes to land with 25 PSDs or fewer to convert (by the API, its run id kept), Follow up's dispatch with fixes whether Land
   landed or ran (tried 3 times) unless that start did and neither lane of its run was cancelled; a follow-up's data job
   gets the main lane's extra time for the wait.
11. Rulebook PDF start (faked look and GitHub): a push's lane whose website lags has its Pages build served on localhost
   to decide (--local; a 404 just after it is listed asked again); its exit 4, no artifact or a failed download: the
   website's look; the server stopped after.
12. The save's data watcher (a sandbox data branch): a data commit moving names makes the save again on it (this run's
   build: named run); the same names keep it; idle, TTS save stops the watcher at once; Re-pin takes the save's names;
   every save and Re-pin pass --baked with the Gate's main.
13. A website edit's bake in the push's own runs (sandbox origin, faked gh): the data job's second round (Bake wait: the
   lane's bake and its records there -> one more data commit with them merged, the after job skipped; none baked, 60 s,
   another push between, another Card sync run: it ends, the after job goes as ever), and site.yml's Follow-up build on it
   (the bake's data found: built; the lane past Commit main with no bake, or a newer site run waiting: over at once; the
   guards' fixes first); the site is dispatched only when that step does not take the data.
Exits 1 when a case gets the wrong answer.
"""
import atexit
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile

from checks_env import REPO

WORKFLOW = os.path.join(REPO, ".github/workflows/card-sync.yml")
HISTORY_ACTION = os.path.join(REPO, ".github/actions/history")         # History wait's steps, History join's join.sh
GUARDS = os.path.join(REPO, ".github/workflows/card-guards.yml")
BASH = ["bash", "--noprofile", "--norc", "-eo", "pipefail"]           # GitHub's `shell: bash`
FAILED = []
LANE = "Bake and save"                                              # the main job's name (its gate's cursor)


def check(ok: bool, what: str) -> None:
    print(f"{'ok  ' if ok else 'FAIL'} {what}")
    if not ok:
        FAILED.append(what)


# ---------- The workflow file (the subset of YAML it uses: anchors on steps, step lists and scalars) ----------
def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def _block(lines: list, at: int, indent: int) -> tuple:
    """The literal block after line at (deeper than indent): (text, next line)."""
    body, i = [], at + 1
    while i < len(lines) and (not lines[i].strip() or _indent(lines[i]) > indent):
        body.append(lines[i])
        i += 1
    while body and not body[-1].strip():
        body.pop()
    cut = min(_indent(x) for x in body if x.strip())
    return "\n".join(x[cut:] for x in body) + "\n", i


def _value(text: str) -> str:
    """A scalar: quotes taken off, a trailing comment dropped."""
    text = text.strip()
    if text[:1] in ("'", '"'):
        return text[1:text.index(text[0], 1)]
    return re.sub(r"\s+#.*$", "", text)


def _mapping(lines: list, at: int, indent: int, anchors: dict = None) -> tuple:
    """key: value lines deeper than indent after line at: (dict, next line); a `|` block, &anchor and *alias read."""
    out, i, anchors = {}, at + 1, {} if anchors is None else anchors
    while i < len(lines) and (not lines[i].strip() or _indent(lines[i]) > indent):
        x = lines[i].strip()
        if x and not x.startswith("#"):
            key, _, rest = x.partition(":")
            key, rest, name = key.strip(), rest.strip(), ""
            if rest.startswith("&"):
                name, _, rest = rest[1:].partition(" ")
                rest = rest.strip()
            if rest == "|":
                out[key], after = _block(lines, i, _indent(lines[i]))
            else:
                out[key], after = anchors[rest[1:]] if rest.startswith("*") else _value(rest), i + 1
            if name:
                anchors[name] = out[key]
            i = after
            continue
        i += 1
    return out, i


def _step(lines: list, at: int, anchors: dict) -> tuple:
    """One step from its `      - ` line: (dict, next line). An anchor on the dash line names it (the caller's)."""
    step, j = {}, at
    while j < len(lines):
        y = lines[j]
        if j > at and (y.startswith("      - ") or (y.strip() and _indent(y) < 8)):
            break
        line = y[8:]
        if j == at and line.strip()[:1] == "&":
            j += 1
            continue
        if y.strip() and not y.strip().startswith("#") and (_indent(y) == 8 or j == at):
            key, _, rest = line.partition(":")
            key, rest = key.strip(), rest.strip()
            name = ""
            if rest.startswith("&"):
                name, _, rest = rest[1:].partition(" ")
                rest = rest.strip()
            if rest.startswith("*"):
                step[key] = anchors[rest[1:]]
                j += 1
                continue
            if rest == "|":
                step[key], j = _block(lines, j, 8)
                if name:
                    anchors[name] = step[key]
                continue
            if rest == "" and key in ("env", "with"):
                step[key], j = _mapping(lines, j, 8, anchors)
                continue
            step[key] = _value(rest)
        j += 1
    return step, j


def load(path: str = WORKFLOW) -> dict:
    """{"env": the workflow's, "run_name", "jobs": {id: {"steps", "env", "timeout", "concurrency", "outputs", "name",
    "if", "needs", "environment"}}}; aliases resolved."""
    lines = open(path, encoding="utf-8").read().split("\n")
    flow = {"env": {}, "jobs": {}}
    anchors: dict = {}
    job, jobs = None, False                   # nothing before `jobs:` is a job's (the push paths look like steps)
    i = 0
    while i < len(lines):
        x = lines[i]
        if x == "env:":
            flow["env"], i = _mapping(lines, i, 0)
            continue
        if x.startswith("run-name:"):
            flow["run_name"] = x.split(":", 1)[1].strip()
        jobs = jobs or x == "jobs:"
        m = re.match(r"^  ([\w-]+):$", x) if jobs else None
        if m:
            job = {"steps": [], "env": {}}
            flow["jobs"][m.group(1)] = job
        if job is None:
            i += 1
            continue
        if x.startswith("    timeout-minutes:"):
            value = _value(x.split(":", 1)[1])
            job["timeout"] = int(value) if value.isdigit() else value
        if x == "    env:":
            job["env"], i = _mapping(lines, i, 4, anchors)
            continue
        if x in ("    concurrency:", "    outputs:"):
            job[x.strip()[:-1]], i = _mapping(lines, i, 4)
            continue
        if re.match(r"^    (name|if|needs|environment):", x):
            key, _, rest = x.strip().partition(":")
            job[key] = _value(rest)
        if x.startswith("    steps:"):
            ref = x.split(":", 1)[1].strip()
            if ref.startswith("*"):
                job["steps"] = anchors[ref[1:]]
            elif ref.startswith("&"):
                anchors[ref[1:]] = job["steps"]
        if x.startswith("      - "):
            text = x[8:].strip()
            if text.startswith("*"):
                job["steps"].append(anchors[text[1:]])
                i += 1
                continue
            s, i = _step(lines, i, anchors)
            if text.startswith("&"):
                anchors[text[1:]] = s
            job["steps"].append(s)
            continue
        i += 1
    return flow


def step(job: dict, name: str) -> dict:
    return next(s for s in job["steps"] if s.get("name") == name or s.get("id") == name)


# ---------- GitHub expressions ----------
TOKEN = re.compile(r"\s*(\$\{\{|\}\}|&&|\|\||==|!=|!|\(|\)|,|'(?:[^']|'')*'|[A-Za-z_][\w.\-]*)")
STATUS = ("success(", "failure(", "always(", "cancelled(")


def evaluate(text: str, ctx: dict):
    text = text.strip()
    if text.startswith("${{") and text.endswith("}}"):
        text = text[3:-2]
    tokens, at = [], 0
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            if text[at:].strip():
                raise ValueError(f"cannot read {text[at:]!r}")
            break
        tokens.append(m.group(1))
        at = m.end()
    pos = [0]

    def peek():
        return tokens[pos[0]] if pos[0] < len(tokens) else None

    def take():
        pos[0] += 1
        return tokens[pos[0] - 1]

    def truthy(v):
        return v not in (None, False, 0, "")

    def eq(a, b):
        if isinstance(a, str) and isinstance(b, str):
            return a.lower() == b.lower()
        if isinstance(a, bool) or isinstance(b, bool):
            return str(a).lower() == str(b).lower()
        return a == b

    def primary():
        t = take()
        if t == "(":
            v = or_()
            assert take() == ")"
            return v
        if t == "!":
            return not truthy(primary())
        if t.startswith("'"):
            return t[1:-1].replace("''", "'")
        if peek() == "(":
            take()
            args = []
            while peek() != ")":
                args.append(or_())
                if peek() == ",":
                    take()
            take()
            return ctx["functions"][t](*args)
        if t in ("true", "false"):
            return t == "true"
        value = ctx
        for part in t.split("."):
            value = value.get(part) if isinstance(value, dict) else None
        return value

    def cmp_():
        v = primary()
        while peek() in ("==", "!="):
            op, w = take(), primary()
            v = eq(v, w) if op == "==" else not eq(v, w)
        return v

    def and_():
        v = cmp_()
        while peek() == "&&":
            take()
            w = cmp_()
            v = w if truthy(v) else v
        return v

    def or_():
        v = and_()
        while peek() == "||":
            take()
            w = and_()
            v = v if truthy(v) else w
        return v

    out = or_()
    assert pos[0] == len(tokens), f"left over in {text!r}"
    return out


def plan(flow: dict, job: str, event: str = "workflow_dispatch", inputs: dict = None,
         actor: str = "MichaelJSr", outcomes: dict = None, outputs: dict = None, needs: dict = None) -> dict:
    """{step id or name: outcome} of one job's run: a step that runs gets its outcome from outcomes (default success)."""
    inputs = dict(inputs or {})
    outcomes, outputs = outcomes or {}, outputs or {}
    github = {"event_name": event, "actor": actor, "job": job, "run_attempt": "1"}
    env: dict = {}
    ctx = {"github": github, "inputs": inputs, "vars": {}, "secrets": {}, "steps": {}, "env": env, "needs": needs or {},
           "functions": {"toJSON": json.dumps}}
    for layer in (flow["env"], flow["jobs"][job]["env"]):
        for key, value in layer.items():
            whole = value.startswith("${{") and value.endswith("}}") and value.count("${{") == 1
            env[key] = evaluate(value, ctx) if whole else value
    failed = [False]
    ctx["functions"].update(success=lambda: not failed[0], failure=lambda: failed[0], always=lambda: True,
                            cancelled=lambda: False)
    ran = {}
    for s in flow["jobs"][job]["steps"]:
        key = s.get("id") or s.get("name") or s.get("uses")
        cond = s.get("if", "")
        if cond and not any(f in cond for f in STATUS):
            cond = f"success() && ({cond[3:-2] if cond.startswith('${{') else cond})"
        go = bool(evaluate(cond, ctx)) if cond else not failed[0]
        outcome = outcomes.get(key, "success") if go else "skipped"
        ctx["steps"][key] = {"outcome": outcome, "conclusion": outcome, "outputs": outputs.get(key, {}) if go else {}}
        if go:
            env.update(outputs.get(key, {}).get("GITHUB_ENV") or {})     # a step's `>> "$GITHUB_ENV"`
        if outcome == "failure":
            failed[0] = True
        ran[key] = outcome
    ran["env"] = env
    return ran


def plans(flow: dict) -> None:
    runs = lambda p: {k for k, v in p.items() if v not in ("skipped",) and k != "env"}    # noqa: E731
    go = {"gate": {"go": "true", "main": "a" * 40, "GITHUB_ENV": {"GO": "true"}}}
    data, main, after = (flow["jobs"][j] for j in ("data", "main", "after"))
    rec, bot = "${{ github.workspace }}/carddata/db", data["env"].get("BOT_FILES")
    check(after["steps"] is data["steps"] and data["env"] == {"AFTER": "", "RECORDS": "", "CARD_RECORDS_DIR": rec, "BOT_FILES": bot}
          and after["env"] == {"AFTER": "${{ (needs.main.outputs.baked == 'true' || needs.main.outputs.redrawn == 'true') && needs.main.outputs.top || '' }}",
                               "RECORDS": "true", "CARD_RECORDS_DIR": rec, "BOT_FILES": bot}
          and bool(bot) and main["env"].get("BOT_FILES") is bot,
          "after: the data lane's steps, with AFTER the main lane's last commit (a bake or a redraw), its records, the data's render records; one BOT_FILES")

    # The data lane
    p = plan(flow, "data", inputs={"dry_run": True}, outputs=go)
    check(p["env"]["DRY_RUN"] == "true" and {"build", "posts"} <= runs(p) and not {"Site build start", "data-commit", "Site build", "Card checks", "Send the posts", "tts-names"} & runs(p),
          "data, dry dispatch: build and posts; nothing committed, sent or dispatched")
    p = plan(flow, "data", event="push", outputs={**go, "data-commit": {"committed": "true"}})
    check({"Site build start", "venv", "fonts", "build", "posts", "Send the posts", "data-commit", "Site build", "Card checks", "tts-names"} <= runs(p),
          "data, a push at once: the early site build and checks, build, posts, data commit, their fallbacks, its TTS names")
    got = ["Site build start" in runs(plan(flow, "data", inputs={"dry_run": False, "bake": "all", **i}, outputs=go))
           for i in ({"cards": "Grapes"}, {"cards": "Grapes", "full": True}, {"cards": "Grapes", "restore": "a" * 40},
                     {"cards": "Grapes", "dry_run": True}, {"full": True}, {}, {"bake": "pending", "chain": "now 1 0"})]
    check(got == [True, False, False, False, False, False, False],
          f"data, a dispatch re-parsing named cards: the early site build and checks; not a full, restore, dry, plain or chained one ({got})")
    p = plan(flow, "data", event="schedule", outputs=go, outcomes={"build": "failure"})
    check(not {"Send the posts", "data-commit"} & runs(p) and "Tell Discord" in runs(p),
          "data, build failed: no posts, no data commit; Discord told")
    p = plan(flow, "data", event="schedule", outputs={"gate": {"go": "false", "GITHUB_ENV": {"GO": "false"}}})
    check("venv" in runs(p) and not {"guards", "Newest", "build", "posts", "data-commit", "Site build"} & runs(p),
          "data, nothing to do: its setup, then the job ends at the gate")
    order = lambda job, p: [k for k in (s.get("id") or s.get("name") for s in flow["jobs"][job]["steps"]) if k in runs(p)]  # noqa: E731
    follow = {"dry_run": False, "bake": "pending", "guards": "77"}
    fast = {**go, "venv-key": {"key": "k"}, "cards": {"ok": "true"}}
    p, q = plan(flow, "data", inputs=follow, outputs=fast), plan(flow, "main", inputs=follow, outputs=go)
    r = plan(flow, "after", inputs=follow, outputs=go, needs={"main": {"outputs": {"top": "m" * 40, "baked": "true"}}})
    check(order("data", p)[:16] == ["Site build start", "Clones start", "Cards start", "History start", "venv-key", "venv-cache", "cards",
                                    "History join", "clones", "venv", "guards", "History wait", "Newest", "Guard events start", "records-in",
                                    "gate"] and "build" in runs(p)
          and [k for k in order("main", q) if k in ("venv", "guards", "Newest", "gate")][:4] == ["venv", "guards", "Newest", "gate"] and "bake" in runs(q)
          and not {"guards", "Newest"} & runs(r),
          "a follow-up (guards): the site build and clones first; both lanes set up, wait for the guards' Land, the data's history, take main's head, then gate; after waits for nothing")
    cards = [s for s in data["steps"] if s.get("uses", "").startswith("actions/checkout") and s.get("with", {}).get("ref") == "main"]
    see = lambda ok, key="k": {"steps": {"cards": {"outputs": {"ok": ok}}, "venv-key": {"outputs": {"key": key}}}, "functions": {}}  # noqa: E731
    got = [bool(evaluate(cards[0]["if"], see(ok))) for ok in ("true", "")] if len(cards) == 1 else []
    got += [bool(evaluate(step(data, "venv-cache")["if"], see("", key))) for key in ("k", "")]
    got += ["Records start" in runs(plan(flow, j, event=e, inputs=i, outputs=go))
            for j, e, i in (("data", "push", {}), ("data", "workflow_dispatch", follow), ("after", "workflow_dispatch", follow),
                            ("main", "push", {}))]
    check(got == [False, True, True, False, True, False, True, False]
          and cards[0]["with"]["sparse-checkout"] is step(data, "Cards start")["env"]["CARD_FILES"],
          f"data: Cards start's fetch ok, no checkout; failed, checked out with its patterns; the venv restored with a key; "
          f"Records start but in a follow-up's data job ({got})")
    fonts = ("fonts-first", "fonts-first-cache", "Fonts first (cache miss)", "guards", "gate", "fonts", "font-cache", "Fonts (cache miss)")
    hit = {"fonts-first-cache": {"cache-hit": "true"}, "font-cache": {"cache-hit": "true"}}
    seq = lambda event, inputs, more: [k for k in order("main", plan(flow, "main", event=event, inputs=inputs, outputs={  # noqa: E731
        **go, "fonts-first": {"sha": "f"}, "fonts": {"sha": "f"}, **more})) if k in fonts]
    first = ["fonts-first", "fonts-first-cache", "guards", "gate", "fonts"]
    got = [seq("push", {}, hit), seq("workflow_dispatch", follow, hit), seq("push", {}, {**hit, "fonts": {"sha": "g"}}),
           seq("push", {}, {}), seq("schedule", {}, hit), seq("schedule", {}, {})]
    check(got == [first, first, first + ["Fonts (cache miss)"], first[:2] + ["Fonts first (cache miss)"] + first[2:],
                  ["gate", "fonts", "font-cache"], ["gate", "fonts", "font-cache", "Fonts (cache miss)"]],
          f"fonts: a push's and a follow-up's before their wait, fetched again when Newest moved them; the schedule's after its Gate ({got})")
    p = plan(flow, "after", event="push", outputs=go, needs={"main": {"outputs": {"top": "m" * 40, "baked": "true"}}})
    check(p["env"]["AFTER"] == "m" * 40 and {"records-in", "build", "Send the posts", "data-commit", "Site build"} <= runs(p)
          and "tts-names" not in runs(plan(flow, "after", event="push", outputs={**go, "data-commit": {"committed": "true"}},
                                           needs={"main": {"outputs": {"top": "m" * 40, "baked": "true"}}})),
          "after: the data lane on M with the bake's records; the site build follows the bake even with db/ unchanged; no TTS names")
    p = plan(flow, "after", event="push", outputs=go, needs={"main": {"outputs": {"top": "r" * 40, "redrawn": "true"}}})
    check(p["env"]["AFTER"] == "r" * 40 and {"records-in", "build", "data-commit", "Site build"} <= runs(p),
          "after a link redraw alone: the data lane on its commit")
    p = plan(flow, "after", event="push", outputs=go, needs={"main": {"outputs": {"m": "", "records": "true"}}})
    check(p["env"]["AFTER"] == "" and {"records-in", "build"} <= runs(p) and "Site build" not in runs(p),
          "after, verdicts only: the records merged, no site build unless the data commit lands")
    m, main_out = "m" * 40, lambda **o: {"result": "success", "outputs": {"m": "m" * 40, "baked": "true", "records": "true", **o}}  # noqa: E731
    got = [bool(evaluate(after["if"], {"needs": {"main": n, "data": {"outputs": {"bake": b}}}, "functions": {"cancelled": lambda: False}}))
           for b, n in ((m, main_out()), ("", main_out()), (m, main_out(m="n" * 40)), ("", main_out(m="", baked="false")),
                        ("", main_out(m="", baked="false", records="")))]
    check(got == [False, True, True, True, False] and after["needs"] == "[data, main]" and "bake-commit" in data["outputs"]["bake"],
          f"after: not when the data job read this bake itself; another bake's, none, or verdicts alone: as ever ({got})")
    second = {"bake-build", "bake-posts", "Send the bake's posts", "bake-commit", "Bake site build", "Bake card checks"}
    done = {**go, "data-commit": {"committed": "true"}}
    p = plan(flow, "data", event="push", outputs={**done, "bake-wait": {"go": "true", "m": m}, "bake-commit": {"committed": "true"}})
    q = plan(flow, "data", event="push", outputs={**done, "bake-wait": {"go": "true", "m": m}}, outcomes={"bake-build": "failure"})
    got = ["bake-wait" in runs(plan(flow, j, event=e, inputs=i, outputs=o)) for j, e, i, o in (
        ("data", "push", {}, go), ("data", "schedule", {}, done), ("data", "workflow_dispatch", follow, done), ("after", "push", {}, done))]
    check(second <= runs(p) and runs(q) & second == {"bake-build"} and not second & runs(plan(flow, "data", event="push", outputs=done))
          and got == [False] * 4 and all(step(data, a)["run"] is step(data, b)["run"] for a, b in (
              ("bake-build", "build"), ("bake-posts", "posts"), ("Send the bake's posts", "Send the posts"), ("bake-commit", "data-commit"),
              ("Bake site build", "Site build"), ("Bake card checks", "Card checks"))),
          f"data, the second round: the first one's scripts, only once Bake wait says go; a failed build commits nothing; "
          f"a push's data job alone, with a data commit ({got})")
    p = plan(flow, "data", event="push", outputs=go)
    check({"records-in", "Guard events"} <= runs(p), "data: unmerged bake records and the guards' events looked up")
    p = plan(flow, "data", inputs={"dry_run": True}, outputs=go, outcomes={"build": "failure"})
    q = plan(flow, "data", inputs={"dry_run": False}, outputs=go, outcomes={"build": "failure"})
    check("Tell Discord" not in runs(p) and "Tell Discord" in runs(q), "data, a failed dispatch: a live one alerts, a dry one doesn't")

    # The main lane
    baked = {**go, "bake": {"baked": "true", "b": "b" * 40}, "save": {"changed": "true"}}
    p = plan(flow, "main", inputs={"dry_run": True, "bake": "all"}, outputs=baked)
    check({"bake", "save"} <= runs(p) and not {"main", "repin"} & runs(p), "main, dry dispatch: bake (dry) and save; no M")
    p = plan(flow, "main", inputs={"dry_run": False, "bake": "none"}, outputs={**go, "save": {"changed": "true"}})
    check("bake" not in runs(p) and {"save", "main"} <= runs(p), "main, bake=none: no bake; the save and M")
    p = plan(flow, "main", event="push", outputs={**baked, "main": {"pushed": "true", "pngs": "true"}})
    check({"venv", "fonts", "bake", "save", "main", "repin"} <= runs(p) and "Site build" not in runs(p),
          "main, after a push's window: bake, save, M, the baked PNGs re-pinned (the site follows the after job)")
    p = plan(flow, "main", event="schedule", outputs={**baked, "main": {"pushed": "true", "pngs": "false"}})
    check("main" in runs(p) and "repin" not in runs(p), "main, M without PNGs: nothing to re-pin")
    p = plan(flow, "main", event="schedule", outputs={**baked, "main": {"rejected": "true"}})
    check("main" in runs(p) and "repin" not in runs(p), "main moved: M dropped, no re-pin")
    p = plan(flow, "main", event="schedule", outputs=baked, outcomes={"main": "failure"})
    check("repin" not in runs(p) and "Tell Discord" in runs(p), "main, M failed (too late): no re-pin; Discord told")
    p = plan(flow, "main", event="schedule", outputs=baked, outcomes={"bake": "failure"})
    check({"save", "main"} <= runs(p), "main, a card's bake error: the save and M go on with the other cards (B kept)")
    edits = {"gate": {"go": "false", "edits": "true", "main": "a" * 40, "GITHUB_ENV": {"GO": "false", "EDITS": "true"}}}
    p = plan(flow, "main", event="schedule", outputs={**edits, "edits": {"GITHUB_ENV": {"GO": "true"}}, "bake": baked["bake"],
                                                      "save": {"changed": "true"}, "main": {"pushed": "true"}})
    check({"venv", "edits", "bake", "save", "main"} <= runs(p),
          "main, a put-off website edit (Pending edits sets GO): bake, save, M")
    p = plan(flow, "main", event="schedule", outputs=edits)
    check({"venv", "edits"} <= runs(p) and not {"bake", "save", "main"} & runs(p),
          "main, no website edit pending: the Python environment and Pending edits only")
    p = plan(flow, "main", event="schedule", outputs={"gate": {"go": "false", "edits": "false", "GITHUB_ENV": {"GO": "false", "EDITS": "false"}}})
    check({"venv", "Linked due", "left"} <= runs(p) and not {"edits", "bake", "save"} & runs(p),
          "main, nothing to do: its setup, Linked due (none due) and Leftover edits")
    p = plan(flow, "main", event="push", outputs={**baked, "guards": {"run": "51"}})
    check({"venv", "guards"} <= runs(p) and not {"Newest", "gate", "bake", "save", "main", "left", "Tell Discord"} & runs(p),
          "main, a push whose guards land fixes: the setup and the wait, then nothing (their Follow up's run bakes)")
    p = plan(flow, "main", event="push", outputs={**baked, "guards": {"kept": "59"}, "save": {"changed": "true"}})
    check({"venv", "guards", "Newest", "gate", "save-start", "save", "main"} <= runs(p)
          and not {"bake", "pages", "redraw", "left", "records", "repin"} & runs(p) and "Rulebook PDF stop" in runs(p),
          "main, a push whose guards' fixes keep every card picture: the save alone (no bake, rulebook PDF, redraw or leftovers)")
    p = plan(flow, "main", event="push", outputs={**baked, "main": {"pushed": "true", "m": "m" * 40}})
    q = plan(flow, "main", event="schedule", outputs=edits)
    r = plan(flow, "main", event="schedule", outputs={**baked, "main": {"rejected": "true"}})
    d = plan(flow, "main", inputs={"dry_run": True, "bake": "all"}, outputs=baked)
    check("left" in runs(p) and "left" in runs(q) and "left" not in runs(r) and "left" not in runs(d),
          "main, Leftover edits: after M, and after Pending edits found none; not after a rejected M or on a dry run")
    keyed = {**go, "pages": {"key": "true"}}
    got = ["Rulebook look kept" in runs(plan(flow, "main", event=e, inputs=i, outputs={**keyed, **o})) for e, i, o in (
        ("schedule", {}, {}), ("push", {}, {"save": {"changed": "true"}, "main": {"pushed": "true", "m": "m" * 40}}),
        ("push", {}, {"main": {"pushed": "true", "m": "", "top": "r" * 40}}), ("push", {}, {"main": {"rejected": "true"}}),
        ("schedule", {}, {"pages": {"key": "false"}}), ("workflow_dispatch", {"dry_run": True}, {}))]
    check(got == [True, False, True, True, False, False],
          f"main, a look's new key that no landed M carried (R alone, a rejected M) kept for the next lane; not on a dry run ({got})")
    chain = flow["jobs"]["chain"]
    got = [bool(evaluate(chain["if"], {"github": {"event_name": e}, "inputs": i, "functions": {"cancelled": lambda: False}}))
           for e, i in (("push", {}), ("schedule", {}), ("workflow_dispatch", {"dry_run": False, "chain": "now 1 0"}),
                        ("workflow_dispatch", {"dry_run": True}), ("workflow_dispatch", {"dry_run": False, "retry": "push"}))]
    check(got == [True, True, True, False, True] and chain["needs"] == "[data, main, after]"
          and chain["concurrency"] == {"group": "card-chain", "cancel-in-progress": "false"},
          f"chain: at the end of every live run (a retry's too), never a dry run's; one at a time ({got})")
    undrawn = step(main, "undrawn")
    when = lambda e, i, lag: {"github": {"event_name": e}, "inputs": i, "steps": {"pages": {"outputs": {"lag": lag}}}}  # noqa: E731
    got = [evaluate(undrawn["env"]["NEXT"], when(e, i, lag)) for e, i, lag in (
        ("push", {}, "true"), ("workflow_dispatch", {"retry": "push"}, "true"), ("schedule", {}, "true"),
        ("workflow_dispatch", {"chain": "now 1 0"}, "true"), ("push", {}, None))]
    check(got == [True, True, False, False, False] and "steps.undrawn.outputs.chain" in main["outputs"]["lag"]
          and "needs.main.outputs.lag" in chain["env"]["LAG"],
          f"main, a rulebook PDF the website lagged: Chain starts a run, not after the schedule's lane or a chained one ({got})")
    early = flow["jobs"]["chain-data"]
    ctx = lambda e, i: {"github": {"event_name": e}, "inputs": i, "functions": {"cancelled": lambda: False}}  # noqa: E731
    got = [bool(evaluate(early["if"], ctx(e, i))) for e, i in (
        ("push", {}), ("push", {"dry_run": True}), ("schedule", {}), ("workflow_dispatch", {"chain": "now 1 0"}),
        ("workflow_dispatch", {"dry_run": True}))]
    check(got == [True, False, False, False, False] and early["needs"] == "data"
          and early["steps"][0] is chain["steps"][0] and early["env"]["DUE"] == early["env"]["LAG"] == ""
          and "HELD" not in early["env"]
          and early["concurrency"] == chain["concurrency"],
          f"chain after the data: only in a push's run (its main lane waits for its guards), the same step, "
          f"data leftovers only ({got})")
    retry = {"dry_run": False, "bake": "all", "force": True, "retry": "schedule"}
    p = plan(flow, "main", inputs=retry, actor="github-actions[bot]", outputs=go, outcomes={"save": "failure"})
    q = plan(flow, "main", inputs=retry, actor="MichaelJSr", outputs=go, outcomes={"save": "failure"})
    check("Tell Discord" in runs(p) and "Tell Discord" in runs(q), "main, a failed retry tells Discord, whoever dispatched it")

    names = [evaluate(flow["run_name"], {"github": {"event_name": e}, "inputs": i, "functions": {}})
             for e, i in (("workflow_dispatch", {"dry_run": True}), ("workflow_dispatch", {"dry_run": False}), ("schedule", {}),
                          ("workflow_dispatch", {"dry_run": False, "retry": "schedule"}))
             if "run_name" in flow] or ["no run-name"]
    tells = [step(flow["jobs"][j], "Tell Discord")["run"] for j in ("data", "main")]
    check(names == ["Card sync (dry run)", "Card sync", "Card sync", "Card sync (retry)"] and tells[0] is tells[1]
          and f'\\"{names[0]}\\"' in tells[0] and "actions/runs/$GITHUB_RUN_ID/jobs" in tells[0],
          f"run names {names}: one alert script (once a run) whose streak leaves out the dry runs by that name")
    late = re.search(r"late=\$\(\( \((\d+) - (\d+)\) \* 60 \)\)", step(main, "main")["run"])
    rest = main["steps"][main["steps"].index(step(main, "main")):]
    caps = [int(s.get("timeout-minutes", "0")) for s in rest]
    wait = int(step(main, "guards")["timeout-minutes"])       # before the Gate: the setup and the guards' wait
    check(bool(late) and int(late.group(1)) + wait <= main["timeout"] and all(caps) and int(late.group(2)) >= sum(caps),
          f"Commit main's deadline: the job's timeout ({late and late.group(1)} + {wait} <= {main['timeout']}) less "
          f"{late and late.group(2)} minutes, at least the caps of it and every later step ({' + '.join(map(str, caps))})")


# ---------- Sandboxes ----------
BASE_ENV = {k: v for k, v in os.environ.items() if k != "GIT_NO_LAZY_FETCH"}  # sandboxes lazy-fetch, as on a runner


def runner_git() -> None:
    """Every sandbox git as on a runner: the user's global config, no machine hooks, no auto maintenance. A global file,
    not GIT_CONFIG_COUNT: Clones start sets that, and a local push's receive-pack drops it."""
    own = [os.environ["GIT_CONFIG_GLOBAL"]] if os.environ.get("GIT_CONFIG_GLOBAL") else [
        os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "git", "config"),
        os.path.expanduser("~/.gitconfig")]                          # git skips a missing one
    fd, cfg = tempfile.mkstemp(prefix="css_git_", suffix=".gitconfig")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        for path in own:
            fh.write('[include]\n\tpath = "%s"\n' % path.replace("\\", "\\\\").replace('"', '\\"'))
        fh.write("[core]\n\thooksPath = /dev/null\n[maintenance]\n\tauto = false\n")
    atexit.register(os.remove, cfg)
    os.environ["GIT_CONFIG_GLOBAL"] = BASE_ENV["GIT_CONFIG_GLOBAL"] = cfg


def runner_flock() -> None:
    """util-linux's flock (every runner has it: Newest and the save's data watcher take carddata.lock): where the host has
    none (a Mac), a stand-in for its `flock [-w seconds] fd` form."""
    if shutil.which("flock"):
        return
    d = tempfile.mkdtemp(prefix="css_flock_")
    atexit.register(shutil.rmtree, d, ignore_errors=True)
    write(os.path.join(d, "flock"), f"#!{sys.executable}\n" + """import fcntl, sys, time
a = sys.argv[1:]
end = time.monotonic() + float(a[a.index("-w") + 1]) if "-w" in a else None
while True:
    try:
        sys.exit(fcntl.flock(int(a[-1]), fcntl.LOCK_EX | fcntl.LOCK_NB))
    except BlockingIOError:
        if end is not None and time.monotonic() >= end:
            sys.exit(1)
        time.sleep(0.01)
""")
    os.chmod(os.path.join(d, "flock"), 0o755)
    os.environ["PATH"] = BASE_ENV["PATH"] = d + os.pathsep + os.environ["PATH"]


def git(cwd: str, *args, env: dict = None, check_: bool = True) -> str:
    e = {**BASE_ENV, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
         "GIT_COMMITTER_EMAIL": "t@t", **(env or {})}
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, env=e, check=check_).stdout.strip()


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def commit(work: str, files: dict, message: str = "c", author: str = "t") -> str:
    for path, text in files.items():
        write(os.path.join(work, path), text)
    git(work, "add", "--", *files)
    git(work, "commit", "-qm", message, env={"GIT_AUTHOR_NAME": author})
    return git(work, "rev-parse", "HEAD")


_TEMPLATE = {}                                          # one origin (and checkout) a process, copied per case


def _fresh_origin(tmp: str) -> tuple:
    work = os.path.join(tmp, "work")
    os.makedirs(work)
    git(work, "init", "-q", "-b", "main")
    commit(work, {"MDW/Fonts/a.ttf": "font a", "MDW/Fonts/b.otf": "font b", "MDW/Fonts/stoogedings-src/stoogedings.json": "{}",
                  "MDW/Fonts/stoogedings-src/x.svg": "svg", "site/Card Edits.json": "{}", "site/Card Authors.txt": "a",
                  "TTS/Impossibility Simulator.json": "{}", "TTS/decks.json": "{}", "Cards/One.psd": "psd",
                  "Cards/One.png": "png", "site/index.html": "x",
                  ".github/actions/history/join.sh": open(os.path.join(HISTORY_ACTION, "join.sh"), encoding="utf-8").read()},
           "init")
    bare = os.path.join(tmp, "origin.git")
    subprocess.run(["git", "clone", "-q", "--bare", work, bare], check=True)
    git(bare, "config", "uploadpack.allowFilter", "true")
    git(work, "remote", "add", "origin", bare)
    return work, bare


def _fresh_checkout(tmp: str, bare: str, name: str) -> str:
    ws = os.path.join(tmp, name)
    subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", f"file://{bare}", ws], check=True)
    git(ws, "sparse-checkout", "set", "--no-cone", "/site/Card Edits.json", "/site/Card Authors.txt",
        "/site/Card Creation Dates.json", "/MDW/Fonts/stoogedings-src/stoogedings.json", "/TTS/")
    git(ws, "checkout", "-q", "main")
    git(ws, "config", "user.name", "t")
    git(ws, "config", "user.email", "t@t")
    return ws


def _copy(src: str, dest: str, old: str, new: str) -> None:
    """src copied to dest, the old path in its git config now new."""
    shutil.copytree(src, dest, symlinks=True)
    for cfg in (os.path.join(dest, ".git", "config"), os.path.join(dest, "config")):
        if os.path.isfile(cfg):
            with open(cfg, encoding="utf-8") as fh:
                text = fh.read()
            with open(cfg, "w", encoding="utf-8") as fh:
                fh.write(text.replace(old, new))


def origin(tmp: str) -> tuple:
    """A source repo shaped like the card repo and a bare origin served blobless: (work, origin.git)."""
    t = _TEMPLATE
    if not t:
        t["dir"] = os.path.realpath(tempfile.mkdtemp(prefix="css_tpl_"))
        atexit.register(shutil.rmtree, t["dir"], ignore_errors=True)
        t["work"], t["bare"] = _fresh_origin(t["dir"])
        t["refs"] = git(t["bare"], "for-each-ref")
    os.makedirs(tmp, exist_ok=True)
    work, bare = os.path.join(tmp, "work"), os.path.join(tmp, "origin.git")
    _copy(t["work"], work, t["bare"], bare)
    _copy(t["bare"], bare, t["work"], work)
    return work, bare


def checkout(tmp: str, bare: str, name: str = "ws") -> str:
    """The workflow's main checkout: blobless, full history, the sparse patterns of its first step."""
    t = _TEMPLATE
    if not t or git(bare, "for-each-ref") != t["refs"]:                # pushed to since origin(): a clone
        return _fresh_checkout(tmp, bare, name)
    if "ws" not in t:
        t["ws"] = _fresh_checkout(t["dir"], t["bare"], "ws")
    ws = os.path.join(tmp, name)
    _copy(t["ws"], ws, f"file://{t['bare']}", f"file://{bare}")
    return ws


def served(url: str) -> dict:
    """The repo URL as $GITHUB_SERVER_URL/$GITHUB_REPOSITORY (Cards start's and History start's origin)."""
    server, _, repo = url.rpartition("/")
    return {"GITHUB_SERVER_URL": server, "GITHUB_REPOSITORY": repo}


def checkout_data(tmp: str, bare: str, name: str, job: dict = None, url: str = "") -> str:
    """The data lane's checkout: Cards start's and Cards' (job's; url its origin; failed: AssertionError), else a clone as
    actions/checkout's (site.yml's): blobless, depth 1, sparse (no TTS/). Cards waits for Cards start's fetch (a loaded
    Mac outlasts its 25 s); the sandbox's fetch cut by its own timeout (124) runs once more."""
    ws, runner = os.path.join(tmp, name), os.path.join(tmp, "runner")
    if job:
        env = {**served(url or f"file://{bare}"), "GITHUB_API_URL": f"file://{tmp}/no-api", "TOKEN": "", "BOT_REPO": "b/b",
               "BUILDER_REF": "main", "CARD_FILES": step(job, "Cards start")["env"]["CARD_FILES"]}
        for again in (False, True):
            if again:
                shutil.rmtree(ws)
            os.makedirs(ws)
            for f in ("cards.code", "reqs.done", "bot.reqs"):                  # a fresh RUNNER_TEMP's
                if os.path.exists(os.path.join(runner, f)):
                    os.remove(os.path.join(runner, f))
            run_step(job, "Cards start", ws, env, tmp)
            _written(os.path.join(runner, "cards.code"), 120)
            if url or again or _read(os.path.join(runner, "cards.code")) != "124":
                break
        code, text, out = run_step(job, "Cards", ws, {"HIT": "", "KEY": ""}, tmp)
        assert code == 0 and out.get("ok") == "true", f"{text.rstrip()}\ncards.code {_read(os.path.join(runner, 'cards.code')) or '-'}"
        return ws
    subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--depth=1", "--no-checkout", f"file://{bare}", ws], check=True)
    git(ws, "sparse-checkout", "set", "--no-cone", "/.github/actions/history/", "/site/Card Edits.json",
        "/site/Card Authors.txt", "/site/Card Creation Dates.json", "/MDW/Fonts/stoogedings-src/stoogedings.json")
    git(ws, "checkout", "-q", "main")
    return ws


def _written(path: str, seconds: float = 60) -> bool:
    end = time.monotonic() + seconds
    while (not os.path.exists(path) or not open(path).read().strip()) and time.monotonic() < end:
        time.sleep(0.05)
    return os.path.exists(path) and bool(open(path).read().strip())


def _read(path: str) -> str:
    return open(path).read().strip() if os.path.exists(path) else ""


def history(job: dict, ws: str, tmp: str, start: str = "", wait: str = "", fetch: str = "", copy: str = None,
            late: str = "") -> tuple:
    """History start (from fetch, else start, into history.git; History join adds it, else origin), then History wait
    (origin at start, wait while each fetches). copy: History wait's cache restore (a bare repo; "" a miss), right after
    History join, History start's fetch held until runner/<late> is in (20 s at most); else History wait once
    history.code is in: (exit code, output)."""
    runner = os.path.join(tmp, "runner")
    for name in ("history.code", "history.log", "history-fetch.code", "history-copy.code", "history-copy.started",
                 "history-copy.looked"):
        if os.path.exists(os.path.join(runner, name)):
            os.remove(os.path.join(runner, name))
    for name in ("history.git", "history-copy.git"):
        shutil.rmtree(os.path.join(runner, name), ignore_errors=True)             # a fresh RUNNER_TEMP's
    was = git(ws, "remote", "get-url", "origin")
    git(ws, "remote", "set-url", "origin", start or was)
    env = served(fetch or start or was)
    fake = os.path.join(tmp, "slow-bin")                    # History start's fetch alone waits for runner/<late>
    hold = f'until [ -s "{runner}/{late}" ] || [ $SECONDS -ge 20 ]; do sleep 0.05; done' if late else ":"
    write(os.path.join(fake, "timeout"), f'#!/bin/bash\ncase "$*" in *"/history.git "*) {hold};; esac\n'
                                         f'exec {shutil.which("timeout")} "$@"\n')
    os.chmod(os.path.join(fake, "timeout"), 0o755)
    run_step(job, "History start", ws, {**env, "PATH": f"{fake}:{os.environ['PATH']}"}, tmp)
    run_step(job, "History join", ws, env, tmp)
    if copy is None and not _written(os.path.join(runner, "history.code")):     # History wait would wait forever
        return 124, "history.code not written in 60 s"
    git(ws, "remote", "set-url", "origin", wait or was)
    code, text = history_wait(ws, tmp, copy or "")
    git(ws, "remote", "set-url", "origin", was)
    _written(os.path.join(runner, "history-fetch.code"))                           # History start's, before the next
    return code, text


def history_wait(ws: str, tmp: str, copy: str = "") -> tuple:
    """History wait: .github/actions/history's steps in order, each `if:` on the steps before; its cache restore copies
    `copy` (the newest main-history- entry) to its path, a miss without: (exit code, output)."""
    lines = open(os.path.join(HISTORY_ACTION, "action.yml"), encoding="utf-8").read().split("\n")
    lines = ["  " + x for x in lines[lines.index("  steps:") + 1:]]                 # a job's step indent
    runner = os.path.join(tmp, "runner")
    ctx, i, text = {"steps": {}, "runner": {"temp": runner}}, 0, ""
    while i < len(lines):
        if not lines[i].startswith("      - "):
            i += 1
            continue
        s, i = _step(lines, i, {})
        outputs = {}
        if s.get("if") and not evaluate(s["if"], ctx):
            pass
        elif s.get("uses", "").startswith("actions/cache/restore@"):
            write(os.path.join(runner, "history-copy.looked"), "1")                 # the no-copy hold ends
            if copy:
                shutil.copytree(copy, s["with"]["path"].replace("${{ runner.temp }}", runner))
                outputs = {"cache-matched-key": "main-history-2026-01-01"}
        else:
            env = {k: str(evaluate(v, ctx) or "") for k, v in s.get("env", {}).items()}
            code, out, outputs = _run(s["run"], ws, env, tmp)
            text += out
            if code:
                return code, text
        ctx["steps"][s.get("id")] = {"outputs": outputs}
    return 0, text


def run_step(job: dict, name: str, cwd: str, env: dict, tmp: str) -> tuple:
    """A step's run: script under bash -e: (exit code, output, $GITHUB_OUTPUT as a dict)."""
    return _run(step(job, name)["run"], cwd, env, tmp)


def _run(script: str, cwd: str, env: dict, tmp: str) -> tuple:
    out = os.path.join(tmp, f"output-{time.monotonic_ns()}")
    open(out, "w").close()
    e = {**BASE_ENV, "GITHUB_OUTPUT": out, "GITHUB_ENV": out + ".env", "GITHUB_STEP_SUMMARY": os.path.join(tmp, "summary.md"),
         "GITHUB_WORKSPACE": cwd, "RUNNER_TEMP": os.path.join(tmp, "runner"), "GITHUB_REPOSITORY": "MichaelJSr/TTSCardMaker",
         **env}
    r = subprocess.run(BASH + ["-c", script], cwd=cwd, capture_output=True, text=True, env=e)
    outputs = dict(line.split("=", 1) for line in open(out, encoding="utf-8").read().splitlines() if "=" in line)
    return r.returncode, r.stdout + r.stderr, outputs


def timer_cases(flow: dict) -> None:
    """The timer: which runs look for another timer or bake; Another timer on faked run lists."""
    jobs = flow["jobs"]
    timer, main = jobs["timer"], jobs["main"]
    ctx = lambda event, actor="MichaelJSr", attempt="1", inputs=None, **needs: {  # noqa: E731
        "github": {"event_name": event, "actor": actor, "run_attempt": attempt}, "needs": needs, "inputs": inputs or {},
        "functions": {"cancelled": lambda: False}}
    got = [bool(evaluate(jobs["data"]["if"], ctx(e, inputs=i))) for e, i in (("push", None), ("schedule", None),
                                                                              ("workflow_dispatch", {"cards": "X"}),
                                                                              ("workflow_dispatch", {"retry": "push"}))]
    got.append(bool(evaluate(jobs["data"]["if"], ctx("workflow_dispatch", inputs={"chain": "now 1 0"}))))
    lock = lambda job, inputs: evaluate(jobs[job]["concurrency"]["group"], {  # noqa: E731
        "github": {"run_id": "77"}, "inputs": inputs, "functions": {"format": lambda f, *a: f.format(*a)}})
    locks = [lock("data", i) for i in ({}, {"dry_run": False}, {"dry_run": True})]
    check(got == [True, True, True, False, True] and "needs" not in jobs["data"] and "environment" not in jobs["data"]
          and jobs["data"]["concurrency"] == jobs["after"]["concurrency"] and jobs["data"]["concurrency"]["cancel-in-progress"] == "false"
          and locks == ["card-data", "card-data", "card-data-dry-77"],
          f"data: at once on a push, the schedule and a dispatch, never a retry; one group with after, a dry run's its own ({got}, {locks})")
    got = [bool(evaluate(timer["if"], ctx(e, a))) for e, a in (("push", "MichaelJSr"), ("push", "AutoCroissant"),
                                                              ("schedule", "x"), ("workflow_dispatch", "x"))]
    check(got == [False, False, True, False],
          f"timer: the schedule looks for a push lane about to bake; a push and a dispatch never (their lanes go at once) ({got})")
    t = lambda result, other="": {"result": result, "outputs": {"other": other} if result != "skipped" else {}}  # noqa: E731
    other = step(timer, "other")
    check("concurrency" not in timer
          and other["env"]["LANE"] == main["name"] == step(main, "gate")["env"]["LANE"] == LANE
          and other["env"]["WAIT"] == step(main, "guards")["name"],
          "Another timer looks for main's lane in its guards' wait, the main Gate for main's name")
    want = [(("push", t("skipped")), True),
            (("schedule", t("success")), True), (("schedule", t("success", "41")), False),
            (("schedule", t("failure")), True), (("workflow_dispatch", t("skipped")), True)]
    got = [bool(evaluate(main["if"], ctx(e, timer=n))) for (e, n), _ in want]
    now = {"chain": "now 1 0"}
    chained = [(("workflow_dispatch", now), True), (("workflow_dispatch", {"cards": "X"}), False)]
    got_timer = [bool(evaluate(timer["if"], ctx(e, inputs=i))) for (e, i), _ in chained]
    check(got_timer == [w for _, w in chained], f"timer: a chained run looks for a push window, another dispatch doesn't ({got_timer})")
    want_m = [((now, t("success")), True), ((now, t("success", "41")), False)]
    got_m = [bool(evaluate(main["if"], ctx("workflow_dispatch", inputs=i, timer=n))) for (i, n), _ in want_m]
    check(got_m == [w for _, w in want_m], f"main: a chained run's lane goes unless a push window runs ({got_m})")
    locks = [lock("main", i) for i in ({}, {"dry_run": False}, {"dry_run": True})]
    check(got == [w for _, w in want] and main["needs"] == "timer" and main["concurrency"]["cancel-in-progress"] == "false"
          and locks == ["card-main", "card-main", "card-main-dry-77"],
          f"main: a push's and a dispatch's at once, the schedule's unless a push's lane is about to bake; one group, a dry run's its own ({got}, {locks})")
    a = lambda result, baked="", records="": {"result": result, "outputs": {"baked": baked, "records": records}}  # noqa: E731
    got = [bool(evaluate(jobs["after"]["if"], ctx("push", main=n))) for n in (a("success", "true"), a("success", "false"),
                                                                              a("success"), a("skipped"), a("failure", "true"),
                                                                              a("success", "false", "true"))]
    check(got == [True, False, False, False, True, True] and jobs["after"]["needs"] == "[data, main]",
          f"after: once M brought the bake's card files (a later failure too) or the bake recorded verdicts, not a save-only M ({got})")

    with tempfile.TemporaryDirectory() as tmp:
        fake = os.path.join(tmp, "bin")
        os.makedirs(os.path.join(tmp, "runner"))
        write(os.path.join(fake, "gh"), "#!/bin/bash\n"      # gh's --jq on canned JSON: the run list, a run's jobs
              'q=""; prev=""; for a in "$@"; do [ "$prev" = --jq ] && q=$a; prev=$a; done\n'
              '[ -n "$FAKE_FAIL" ] && exit 1\n'
              '[ -n "$FAKE_CREATED" ] && { echo "$FAKE_CREATED"; exit; }\n'
              f'if [ "$2" = cancel ]; then echo "$3" > "{os.path.join(tmp, "cancelled")}"; exit; fi\n'
              'if [ "$1" = run ]; then jq -r "$q" <<< "$FAKE_RUNS"; exit; fi\n'
              'id=$(sed -n "s|.*/runs/\\([0-9]*\\)/jobs|\\1|p" <<< "$2"); jq -r "$q" "$FAKE_JOBS/$id.json"\n')
        write(os.path.join(fake, "sleep"), f'#!/bin/bash\necho "$1" > "{os.path.join(tmp, "slept")}"\n')
        for name in ("gh", "sleep"):
            os.chmod(os.path.join(fake, name), 0o755)
        jobs_dir = os.path.join(tmp, "jobs")
        stamp = lambda minutes: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - minutes * 60))  # noqa: E731
        run = lambda rid, status, minutes=5: {"databaseId": rid, "status": status, "createdAt": stamp(minutes)}  # noqa: E731
        wait = other["env"]["WAIT"]
        lane = lambda status, *steps_: {"name": LANE, "status": status, "steps": [  # noqa: E731
            {"name": n, "status": "completed" if c else "in_progress", "conclusion": c} for n, c in steps_]}
        for rid in (41, 43, 99):                # 43 (stuck) and 99 (this run) would ride if not passed over
            write(os.path.join(jobs_dir, f"{rid}.json"), json.dumps({"jobs": [{"name": "timer", "status": "completed"}, lane("queued")]}))
        write(os.path.join(jobs_dir, "42.json"), json.dumps({"jobs": [lane("in_progress", (wait, "success"), ("Gate", None))]}))
        write(os.path.join(jobs_dir, "44.json"), json.dumps({"jobs": [lane("in_progress", ("Python environment", "success"), (wait, None))]}))
        cases = [([], "", "no other push run"),
                 ([run(41, "in_progress")], "41", "a run whose lane is queued"),
                 ([run(44, "in_progress")], "44", "a run whose lane waits for its guards"),
                 ([run(42, "in_progress")], "", "a run past its guards' wait (baking)"),
                 ([run(99, "in_progress")], "", "this run itself"), ([run(43, "in_progress", 50)], "", "a run stuck 50 minutes"),
                 ([run(42, "in_progress"), run(41, "in_progress")], "41", "the second of two runs")]
        cancelled = os.path.join(tmp, "cancelled")
        env = {}
        for runs, want, what in cases:
            env = {"PATH": f"{fake}:{os.environ['PATH']}", "FAKE_RUNS": json.dumps(runs), "FAKE_JOBS": jobs_dir, "GITHUB_RUN_ID": "99",
                   "GITHUB_EVENT_NAME": "schedule", "GITHUB_SERVER_URL": "https://github.com", "GH_TOKEN": "x",
                   "LANE": LANE, "WAIT": wait}
            code, text, out = run_step(timer, "other", tmp, env, tmp)
            check(code == 0 and out.get("run", "") == want and not os.path.exists(cancelled),
                  f"Another timer: {what} -> {out.get('run') or 'none'} (the run goes on: its data lane)"
                  + ("" if code == 0 else f"\n{text}"))
        code, text, out = run_step(timer, "other", tmp, {**env, "FAKE_FAIL": "1"}, tmp)
        check(code == 0 and "run" not in out and "were not read" in text, "Another timer: runs not read -> none (this run goes on)")


def _bot(ws: str) -> None:
    """The builder checkout a gate reads: PARSER_VERSION 2, psd_details VERSION 3, a rulebook text of the chapters
    joined, one commit."""
    write(os.path.join(ws, "bot/commands/psd_parser.py"), "PARSER_VERSION = 2\n")
    write(os.path.join(ws, "bot/commands/psd_details.py"), "VERSION = 3\n")
    write(os.path.join(ws, "bot/global_config.py"), 'RULEBOOK_SRC = "site/rulebook"\n')
    write(os.path.join(ws, "bot/commands/rulebook.py"), "from global_config import RULEBOOK_SRC\n"
          "def chapters(files): return [t for p, t in sorted(files.items()) if p.startswith(RULEBOOK_SRC + '/')]\n"
          "def rulebook_text(entries): return ''.join(entries)\n")
    subprocess.run(["git", "init", "-q", os.path.join(ws, "bot")], check=True)
    git(os.path.join(ws, "bot"), "commit", "-q", "--allow-empty", "-m", "bot")


DATA_GATE = {"DRY_RUN": "false", "BUILDER_REF": "main", "BOT_REPO": "bobberlington/AutoCroissant",
             "GIT_NO_LAZY_FETCH": "1", "FORCE": "false", "FULL": "false", "CARDS": "", "RESTORE": "", "AFTER": "", "RECORDS": ""}


def gate_cases(flow: dict) -> None:
    data, main = flow["jobs"]["data"], flow["jobs"]["main"]
    with tempfile.TemporaryDirectory() as tmp:
        work, bare = origin(tmp)
        os.makedirs(os.path.join(tmp, "runner"))
        write(os.path.join(tmp, "runner", "venv/bin/python"), f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')   # the rulebook's
        os.chmod(os.path.join(tmp, "runner", "venv/bin/python"), 0o755)
        cases = [  # (files, message, author, expected go)
            ({"MDW/Fonts/stoogedings-src/x.svg": "svg 2"}, "icon source", "t", False),
            ({"site/index.html": "y"}, "site code", "t", False),
            ({"TTS/Impossibility Simulator.json": '{"a":2}'}, "TTS save by hand", "t", False),
            ({"MDW/Fonts/c.ttf": "font c"}, "a font", "t", True),
            ({"MDW/Fonts/stoogedings-src/stoogedings.json": '{"x":1}'}, "the icon manifest", "t", True),
            ({"Deep/Two/Card.PSD": "psd", "Deep/Two/Card.PNG": "png"}, "an upper-case card", "t", True),
            ({"site/Card Creation Dates.json": '{"cards":{}}'}, "creation dates", "t", True),
        ]
        full, ws = [], None
        for files, message, author, want in cases:
            base = git(work, "rev-parse", "HEAD")
            head = commit(work, files, message, author)
            git(work, "push", "-q", "origin", "main")
            if ws is None:                                  # one data-lane checkout, fetched forward for later cases
                ws = checkout_data(tmp, bare, "ws-data", data)
                code, text = history(data, ws, tmp)
                full.append(code == 0 and git(ws, "rev-parse", "--is-shallow-repository") == "false")
                _bot(ws)
            else:
                git(ws, "fetch", "-q", "origin", "main")
                git(ws, "checkout", "-q", "-B", "main", "FETCH_HEAD")
                full.append(git(ws, "rev-parse", "--is-shallow-repository") == "false" and git(ws, "rev-parse", "HEAD") == head)
            write(os.path.join(ws, "carddata/db/manifest.json"), json.dumps(
                {"card_commit": base, "builder": {"parser_version": 2, "details_version": 3}, "pending": {"stale": []}}))
            code, text, out = run_step(data, "gate", ws, DATA_GATE, tmp)
            check(code == 0 and out.get("go") == str(want).lower(),
                  f"data gate: {message} -> go={out.get('go')} (want {str(want).lower()})" + ("" if code == 0 else f"\n{text}"))
            if message == "icon source":
                code, text, out = run_step(data, "gate", ws, {**DATA_GATE, "AFTER": "f" * 40, "RECORDS": "true"}, tmp)
                check(code == 0 and out.get("go") == "true" and "the main lane's commit ffffffff" in text,
                      "data gate: after the bake (AFTER) -> go, nothing else changed" + ("" if code == 0 else f"\n{text}"))
                write(os.path.join(tmp, "runner", "records-in", "verdicts.json"), '{"schema":1,"cards":{"x":{"state":"refused"}}}')
                code, text, out = run_step(data, "gate", ws, {**DATA_GATE, "RECORDS": "true"}, tmp)
                shutil.rmtree(os.path.join(tmp, "runner", "records-in"))
                check(code == 0 and out.get("go") == "true" and "the records to merge: 1 verdicts, 0 events" in text,
                      "data gate: after a bake that only recorded a verdict -> go" + ("" if code == 0 else f"\n{text}"))
                inputs = {"FULL": "true", "CARDS": "X", "RESTORE": "r" * 40}
                code, text, out = run_step(data, "gate", ws, {**DATA_GATE, **inputs}, tmp)
                check(code == 0 and out.get("go") == "true" and text.count("dispatched with") == 3,
                      "data gate: a dispatch's full, cards and restore -> go" + ("" if code == 0 else f"\n{text}"))
                code, text, out = run_step(data, "gate", ws, {**DATA_GATE, **inputs, "AFTER": "f" * 40, "RECORDS": "true"}, tmp)
                check(code == 0 and "dispatched with" not in text,
                      "data gate: after the bake on a dispatch -> its inputs left out" + ("" if code == 0 else f"\n{text}"))
                for built, want in ((3, "false"), (2, "true")):          # the details version
                    write(os.path.join(ws, "carddata/db/manifest.json"), json.dumps(
                        {"card_commit": git(work, "rev-parse", "HEAD"), "builder": {"parser_version": 2, "details_version": built},
                         "pending": {"stale": []}}))
                    code, text, out = run_step(data, "gate", ws, DATA_GATE, tmp)
                    check(code == 0 and out.get("go") == want and ("details version 2 -> 3" in text) == (want == "true"),
                          f"data gate: details version {built} at VERSION 3 -> go={out.get('go')} (want {want})"
                          + ("" if code == 0 else f"\n{text}"))

        check(all(full) and len(full) == len(cases), f"data gate: on the data lane's depth-1 checkout (Cards start) after History start, join and wait ({full})")
        for files, book, want, what in (                    # (d) the builder's rulebook text (_bot's) vs db/rulebook.json
                ({"site/rulebook/01-a.md": "A\n"}, "A\n", "false", "the builder's rulebook text matches"),
                ({}, "old\n", "true", "the builder's rulebook text differs"),
                ({"site/rulebook/x/02-b.md": "B\n"}, "old\n", "false", "a chapter not checked out: not compared")):
            if files:
                commit(work, files, "rulebook")
                git(work, "push", "-q", "origin", "main")
                git(ws, "fetch", "-q", "origin", "main")
                git(ws, "checkout", "-q", "-B", "main", "FETCH_HEAD")
            write(os.path.join(ws, "carddata/db/manifest.json"), json.dumps(
                {"card_commit": git(ws, "rev-parse", "HEAD"), "builder": {"parser_version": 2, "details_version": 3},
                 "pending": {"stale": []}}))
            write(os.path.join(ws, "carddata/db/rulebook.json"), book)
            code, text, out = run_step(data, "gate", ws, DATA_GATE, tmp)
            check(code == 0 and out.get("go") == want and ("rulebook text differs" in text) == (want == "true")
                  and ("not compared" in text) == ("not compared" in what),
                  f"data gate: {what} -> go={out.get('go')} (want {want})" + ("" if code == 0 else f"\n{text}"))

        # The main lane's gate: the cursor is the head of the last run whose Bake and save succeeded
        fake = os.path.join(tmp, "bin")
        write(os.path.join(fake, "gh"), "#!/bin/bash\n"
              'q=""; prev=""; for a in "$@"; do [ "$prev" = --jq ] && q=$a; prev=$a; done\n'
              '[ -n "$FAKE_FAIL" ] && exit 1\n'
              'if [ "$1" = run ]; then jq -r "$q" <<< "$FAKE_RUNS"; exit; fi\n'
              'id=$(sed -n "s|.*/runs/\\([0-9]*\\)/jobs|\\1|p" <<< "$2"); jq -r "$q" "$FAKE_JOBS/$id.json"\n')
        os.chmod(os.path.join(fake, "gh"), 0o755)
        jobs_dir = os.path.join(tmp, "jobs")
        write(os.path.join(jobs_dir, "7.json"), json.dumps({"jobs": [{"name": "Card data", "conclusion": "success"},
                                                                     {"name": LANE, "conclusion": "skipped"}]}))
        gated = [{"name": "Gate", "conclusion": "success"}]                     # a held push lane (Gate skipped) is passed over
        write(os.path.join(jobs_dir, "6.json"), json.dumps({"jobs": [{"name": LANE, "conclusion": "success", "steps": gated}]}))
        write(os.path.join(jobs_dir, "8.json"), json.dumps({"jobs": [{"name": LANE, "conclusion": "success", "steps": gated}]}))
        write(os.path.join(jobs_dir, "5.json"), json.dumps({"jobs": [{"name": LANE, "conclusion": "failure"}]}))
        before = git(work, "rev-parse", "HEAD")
        commit(work, {"Cards/Two.psd": "psd 2"}, "a card", "bob")
        commit(work, {"TTS/Impossibility Simulator.json": '{"a":3}'}, "Card sync: TTS save updated", "AutoCroissant")
        git(work, "push", "-q", "origin", "main")
        head = git(work, "rev-parse", "HEAD")
        ws = checkout(tmp, bare, "ws-main")
        _bot(ws)
        env = {"PATH": f"{fake}:{os.environ['PATH']}", "FAKE_JOBS": jobs_dir, "GH_TOKEN": "x", "GIT_NO_LAZY_FETCH": "1",
               "LANE": LANE, "RETRY": "", "DRY_RUN": "false"}
        listed = lambda *pairs, dry=(): json.dumps([{"databaseId": i, "headSha": s,  # noqa: E731
                                                      "displayTitle": "Card sync (dry run)" if i in dry else "Card sync"}
                                                     for i, s in pairs])
        for event, runs, fail, want, what in (
                ("push", "[]", "", "true", "a push: its window is up"),
                ("workflow_dispatch", "[]", "", "true", "a dispatch"),
                ("schedule", listed((7, head), (6, before), (5, head)), "", "true", "a card commit since the last Bake and save"),
                ("schedule", listed((7, before), (6, head)), "", "false", "only the lane's own commit since (skipped runs passed over)"),
                ("schedule", listed((5, head)), "", "true", "no Bake and save succeeded in the last runs"),
                ("schedule", listed((8, head), (6, before), dry=(8,)), "", "true", "a dry run's Bake and save passed over"),
                ("schedule", "[]", "1", "true", "the runs not read")):
            code, text, out = run_step(main, "gate", ws, {**env, "GITHUB_EVENT_NAME": event, "FAKE_RUNS": runs, "FAKE_FAIL": fail}, tmp)
            check(code == 0 and out.get("go") == want and out.get("main") == head,
                  f"main gate: {what} -> go={out.get('go')} (want {want})" + ("" if code == 0 else f"\n{text}"))
        for runs, want, what in ((listed((7, before), (6, head)), "false", "only the lane's own commit since"),
                                 (listed((7, head), (6, before)), "true", "a card commit since")):
            code, text, out = run_step(main, "gate", ws, {**env, "GITHUB_EVENT_NAME": "workflow_dispatch", "CHAIN": "now 1 0",
                                                          "FAKE_RUNS": runs, "FAKE_FAIL": ""}, tmp)
            check(code == 0 and out.get("go") == want,
                  f"main gate: a chained run gates as the schedule: {what} -> go={out.get('go')} (want {want})"
                  + ("" if code == 0 else f"\n{text}"))
        commit(work, {"site/Card Edits.json": '{"cards":{"X":{"hp":1,"_by":"web"},"Y":{"series":"s"}}}'}, "Card sync: edit verdicts",
               "AutoCroissant")
        git(work, "push", "-q", "origin", "main")
        ws = checkout(tmp, bare, "ws-edits")
        _bot(ws)
        code, text, out = run_step(main, "gate", ws, {**env, "GITHUB_EVENT_NAME": "schedule", "FAKE_RUNS": listed((6, head))}, tmp)
        check(code == 0 and out.get("go") == "false" and out.get("edits") == "true",
              f"main gate: nothing changed, a PSD-kind edit in the file -> go={out.get('go')} edits={out.get('edits')} (want false, true)"
              + ("" if code == 0 else f"\n{text}"))
        runner = os.path.join(tmp, "runner")       # Help start's --help in the background, the Gate joins it
        write(os.path.join(runner, "venv/bin/python"), '#!/bin/bash\n[ -n "$FAKE_HELP" ] && [ "$2" = commands.card_bake ] '
              '&& { echo boom >&2; exit 3; }\nsleep 0.3\n')
        os.chmod(os.path.join(runner, "venv/bin/python"), 0o755)
        got = []
        for bad in ("1", ""):
            for f in ("help.bg", "help.code"):
                if os.path.exists(os.path.join(runner, f)):
                    os.remove(os.path.join(runner, f))
            run_step(main, "Help start", os.path.join(ws, "bot"), {"FAKE_HELP": bad}, tmp)
            code, text, out = run_step(main, "gate", ws, {**env, "GITHUB_EVENT_NAME": "push"}, tmp)
            got.append((code, out.get("go"), "commands.card_bake --help: exit 3" in text and "boom" in text))
        os.remove(os.path.join(runner, "help.bg"))
        check(got == [(1, None, True), (0, "true", False)],
              f"main gate: joins Help start's --help; card_bake's failed: the Gate fails before go, with its log ({got})")


def history_cases(flow: dict) -> None:
    """The data lane's history (History start's history.git, History join, History wait's action; site.yml's build the
    same cases): fetched in the background; failed, from GitHub, then once more; failed again, the job fails shallow.
    History start's fetch late at History wait: the cached copy (two commits behind) fetches the commits since it and is
    joined first; a broken copy or none: the fetch is joined. The data lane's Cards start failed: its workspace emptied
    for the checkout."""
    data = flow["jobs"]["data"]
    site = load(os.path.join(REPO, ".github/workflows/site.yml"))["jobs"]["build"]
    with tempfile.TemporaryDirectory() as tmp:
        work, bare = origin(tmp)
        os.makedirs(os.path.join(tmp, "runner"))
        commit(work, {"Cards/Two.psd": "psd 2"}, "a card")
        git(work, "push", "-q", "origin", "main")
        gone = f"file://{tmp}/gone.git"
        broken = os.path.join(tmp, "broken.git")
        os.makedirs(broken)
        for label, job in (("", data), ("site.yml: ", site)):
            for fetch, start, wait, copy, want, what in (
                    ("", "", "", None, 0, "main moved after the checkout: its full history"),
                    (gone, "", "", None, 0, "History start's fetch failed: from GitHub in the background"),
                    ("", gone, "", None, 0, "the background fetch failed: once more, in the step"),
                    ("", gone, gone, None, 1, "failed twice: the job fails, never a shallow build"),
                    ("", "", "", "copy", 0, "History start's fetch late: the cached copy joined first"),
                    ("", "", "", broken, 0, "History start's fetch late, a broken copy: the fetch joined"),
                    ("", "", "", "", 0, "History start's fetch late, no copy cached: the fetch joined")):
                ws = checkout_data(tmp, bare, f"ws-{time.monotonic_ns()}", data if job is data else None)
                if copy == "copy":                          # Card data's saved copy, two commits behind
                    copy = os.path.join(tmp, f"copy-{time.monotonic_ns()}.git")
                    subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none", f"file://{bare}", copy], check=True)
                    git(copy, "config", "uploadpack.allowFilter", "true")          # as History start's history.git
                    git(copy, "update-ref", "refs/heads/main", git(copy, "rev-parse", "main~2"))
                commit(work, {"Cards/Three.psd": f"psd {time.monotonic_ns()}"}, "another card")
                git(work, "push", "-q", "origin", "main")
                # held until the copy joined, join.sh read a broken one's code (history.log) or History wait looked
                late = {None: "", "": "history-copy.looked", broken: "history.log"}.get(copy, "history.code")
                code, text = history(job, ws, tmp, start, wait, fetch, copy, late)
                shallow = git(ws, "rev-parse", "--is-shallow-repository")
                ok = (code == 0) == (want == 0) and shallow == ("false" if want == 0 else "true") and ("once more" in text) == bool(start)
                ok = ok and ("History join: joined" in text) == (not (fetch or start))
                ok = ok and ("joined the cached copy" in text) == (copy not in (None, "", broken))
                ok = ok and ("History copy: exit" in text) == bool(copy) and ("History copy: exit 0" in text) == (copy not in (None, "", broken))
                ok = ok and (want or git(ws, "rev-list", "--count", "HEAD") == git(bare, "rev-list", "--count", git(ws, "rev-parse", "HEAD")))
                check(ok, f"{label}History wait: {what} (exit {code}, shallow {shallow})" + ("" if ok else f"\n{text}"))
        try:
            checkout_data(tmp, bare, "ws-gone", data, gone)
            text = "(ok)"
        except AssertionError as e:
            text = str(e)
        ok = "checked out instead" in text and not os.path.exists(os.path.join(tmp, "ws-gone", ".git"))
        check(ok, "Cards start's fetch failed: not ok, warned, its .git removed for the checkout" + ("" if ok else f"\n{text}"))
    names = [s.get("id") or s.get("name") or s.get("uses") for s in site["steps"]]
    at = [names.index(n) for n in ("History start", "actions/checkout@v7", "History join", "History wait", "Data wait", "build")]
    check(at == sorted(at) and names[at[1] + 1] == "History join",
          "site.yml: History start before its checkout, History join right after it, History wait before Data wait's fetch "
          "and the build")


def fonts_cases(flow: dict) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        work, bare = origin(tmp)
        os.makedirs(os.path.join(tmp, "runner"))
        for with_step in (True, False):
            ws = checkout(tmp, bare, f"ws-{with_step}")
            if with_step:
                code, text, _ = run_step(flow["jobs"]["main"], "fonts", ws, {}, tmp)
                if code:
                    check(False, f"the Fonts tree step ran\n{text}")
            for name in ("a.ttf", "b.otf"):                     # the cache hit: actions/cache untars MDW/Fonts
                shutil.copy(os.path.join(work, "MDW/Fonts", name), os.path.join(ws, "MDW/Fonts", name))
            git(ws, "status", "--porcelain")                     # any index refresh (the bake's own git calls)
            head = git(ws, "rev-parse", "HEAD")                  # local_commit: a commit on head, then merge --ff-only
            blob = subprocess.run(["git", "-C", ws, "hash-object", "-w", "--stdin"], input="baked", capture_output=True,
                                  text=True, check=True).stdout.strip()
            index = os.path.join(tmp, f"index-{with_step}")
            git(ws, "read-tree", head, env={"GIT_INDEX_FILE": index})
            git(ws, "update-index", "--add", "--cacheinfo", f"100644,{blob},Cards/One.psd", env={"GIT_INDEX_FILE": index})
            tree = git(ws, "write-tree", "--missing-ok", env={"GIT_INDEX_FILE": index})
            b = git(ws, "commit-tree", tree, "-p", head, "-m", "bake")
            git(ws, "merge", "--ff-only", "-q", b, env={"GIT_NO_LAZY_FETCH": "1"})
            kept = all(os.path.isfile(os.path.join(ws, "MDW/Fonts", n)) for n in ("a.ttf", "b.otf"))
            if with_step:
                check(kept and git(ws, "rev-parse", "HEAD") == b, "fonts: a cache hit's fonts survive the bake's ff merge")
            else:
                check(not kept, "fonts (control): without the Fonts tree step's config the ff merge deletes them")
        main = flow["jobs"]["main"]
        read = lambda ws, n: open(os.path.join(ws, "MDW/Fonts", n)).read() if os.path.isfile(os.path.join(ws, "MDW/Fonts", n)) else None  # noqa: E731
        for n, hit in enumerate((True, False)):        # Fonts first (hit or miss), then a font push lands in the wait
            ws = checkout(tmp, bare, f"ws-first-{hit}")
            _, _, first = run_step(main, "fonts-first", ws, {}, tmp)
            if hit:
                for name in ("a.ttf", "b.otf"):
                    shutil.copy(os.path.join(work, "MDW/Fonts", name), os.path.join(ws, "MDW/Fonts", name))
            else:
                run_step(main, "Fonts first (cache miss)", ws, {}, tmp)
            run_step(main, "Newest", ws, {}, tmp)
            kept = read(ws, "a.ttf") == read(work, "a.ttf")
            commit(work, {"MDW/Fonts/a.ttf": f"font a{n}", "MDW/Fonts/c.ttf": f"font c{n}"}, "fonts")
            git(work, "push", "-q", "origin", "main")
            run_step(main, "Newest", ws, {}, tmp)
            _, _, late = run_step(main, "fonts", ws, {}, tmp)
            code, text, _ = run_step(main, "Fonts (cache miss)", ws, {}, tmp)
            now = [read(ws, x) for x in ("a.ttf", "b.otf", "c.ttf")]
            ok = kept and late["sha"] != first["sha"] and code == 0 and now == [f"font a{n}", "font b", f"font c{n}"] \
                and not git(ws, "status", "--porcelain")
            check(ok, f"fonts first ({'hit' if hit else 'miss'}): Newest's reset keeps them; a font push in the wait: fetched again"
                  + ("" if ok else f" ({kept}, {now})\n{text}"))


def bake_cases(flow: dict) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        work, bare = origin(tmp)
        ws = checkout(tmp, bare)
        runner = os.path.join(tmp, "runner")
        python = os.path.join(runner, "venv", "bin", "python")
        write(python, f'#!/bin/bash\nprintf "%s\\n" "$@" > "{os.path.join(tmp, "bake.args")}"\n')
        os.chmod(python, 0o755)
        os.makedirs(os.path.join(ws, "bot"))
        main = git(ws, "rev-parse", "HEAD")
        for event, retry, want, card in (("schedule", "", True, "all"), ("workflow_dispatch", "schedule", True, "all"),
                                         ("push", "", True, ""), ("workflow_dispatch", "push", True, "all"),
                                         ("workflow_dispatch", "workflow_dispatch", False, "all"), ("workflow_dispatch", "", False, "all"),
                                         ("workflow_dispatch", "", True, "pending")):
            code, text, out = run_step(flow["jobs"]["main"], "bake", os.path.join(ws, "bot"),
                                       {"GITHUB_WORKSPACE": ws, "MAIN": main, "CARD": card, "RETRY_OF": retry,
                                        "GITHUB_EVENT_NAME": event, "DRY_RUN": "true"}, tmp)
            args = open(os.path.join(tmp, "bake.args")).read().split("\n")
            check(code == 0 and ("--pending" in args) == want and "--card" not in args and "baked" not in out,
                  f"bake: {event}{' retry of ' + retry if retry else ''} bake={card} -> --pending {'yes' if want else 'no'}"
                  + ("" if code == 0 else f"\n{text}"))
        code, text, out = run_step(flow["jobs"]["main"], "bake", os.path.join(ws, "bot"),
                                   {"GITHUB_WORKSPACE": ws, "MAIN": main, "CARD": "all", "RETRY_OF": "",
                                    "GITHUB_EVENT_NAME": "schedule", "DRY_RUN": "true"}, tmp)
        args = open(os.path.join(tmp, "bake.args")).read().split("\n")
        got = args[args.index("--verdicts") + 1] if "--verdicts" in args else None
        check(code == 0 and got == os.path.join(ws, "carddata/db/verdicts.json"),
              f"bake: --verdicts {got} (the data's)" + ("" if code == 0 else f"\n{text}"))


def main_cases(flow: dict) -> None:
    job = flow["jobs"]["main"]
    script_env = {"GIT_NO_LAZY_FETCH": "1", "GH_TOKEN": "x", "GITHUB_EVENT_NAME": "workflow_dispatch"}

    def setup(tmp: str, name: str) -> tuple:
        work, bare = origin(os.path.join(tmp, name))
        ws = checkout(os.path.join(tmp, name), bare)
        runner = os.path.join(tmp, name, "runner")
        os.makedirs(os.path.join(runner, "venv", "bin"))
        fake = os.path.join(tmp, name, "bin")
        os.makedirs(fake)
        write(os.path.join(fake, "gh"), "#!/bin/bash\n"           # run list: the number pending (gh applies --jq)
              f'if [ "$1" = run ]; then echo "${{FAKE_WAITING:-0}}"; exit 0; fi\n'
              f'printf "%s\\n" "$@" > "{os.path.join(tmp, name, "gh.args")}"\n')
        os.chmod(os.path.join(fake, "gh"), 0o755)
        subprocess.run(["git", "init", "-q", os.path.join(ws, "bot")], check=True)
        git(os.path.join(ws, "bot"), "commit", "-q", "--allow-empty", "-m", "builder")
        main = git(ws, "rev-parse", "HEAD")
        write(os.path.join(ws, "TTS/Impossibility Simulator.json"), '{"saved":1}')       # the save stage's change
        env = {**script_env, "MAIN": main, "START": str(int(time.time())), "SAVED": "true", "RETRY": "false",
               "INPUTS": "null", "PATH": f"{fake}:{os.environ['PATH']}"}
        return ws, bare, main, env, os.path.join(tmp, name)

    def moved(bare: str) -> None:
        tip = git(bare, "rev-parse", "main")
        other = git(bare, "commit-tree", f"{tip}^{{tree}}", "-p", tip, "-m", "another writer")
        git(bare, "update-ref", "refs/heads/main", other)

    def gh_args(root: str) -> list:
        path = os.path.join(root, "gh.args")
        return open(path).read().split("\n")[:-1] if os.path.exists(path) else []

    def bake(ws: str) -> str:
        """B on main's head: a verdict, a PSD and its PNG (outside the sparse patterns, as the bake writes them)."""
        files = {"site/Card Edits.json": '{"verdict":1}', "Cards/One.psd": "baked", "Cards/One.png": "baked"}
        for path, text in files.items():
            write(os.path.join(ws, path), text)
        git(ws, "add", "--sparse", "--", *files)
        git(ws, "commit", "-qm", "bake")
        return git(ws, "rev-parse", "HEAD")

    with tempfile.TemporaryDirectory() as tmp:
        ws, bare, main, env, root = setup(tmp, "save-only")
        code, text, out = run_step(job, "main", ws, env, root)
        m = git(bare, "rev-parse", "main")
        check(code == 0 and out.get("pushed") == "true" and out.get("m") == m != main and out.get("baked") == "false"
              and out.get("pngs") == "false" and git(bare, "log", "-1", "--format=%an|%s", "main") == "AutoCroissant|Card sync: TTS save updated",
              "main: a save-only M is pushed (no after job, nothing to re-pin)" + ("" if code == 0 else f"\n{text}"))

        ws, bare, main, env, root = setup(tmp, "baked")
        env["B"] = bake(ws)
        code, text, out = run_step(job, "main", ws, env, root)
        m = git(bare, "rev-parse", "main")
        check(code == 0 and out.get("m") == m and out.get("baked") == "true" and out.get("pngs") == "true"
              and git(bare, "rev-parse", "main^") == main and git(bare, "log", "-1", "--format=%s", "main").startswith("Card sync: 1 card baked, TTS save updated"),
              "main: B plus the save as one M on main's head (the after job re-reads it; its PNG to re-pin)"
              + ("" if code == 0 else f"\n{text}"))

        ws, bare, main, env, root = setup(tmp, "push-landed")
        real = shutil.which("git")
        write(os.path.join(root, "bin", "git"), f'#!/bin/bash\n"{real}" "$@"; code=$?\n[ "$1" = push ] && exit 1\nexit $code\n')
        os.chmod(os.path.join(root, "bin", "git"), 0o755)
        code, text, out = run_step(job, "main", ws, env, root)
        m = git(bare, "rev-parse", "main")
        check(code == 0 and m != main and out.get("pushed") == "true" and out.get("m") == m and "rejected" not in out
              and not gh_args(root), "main: a push that failed on the client but landed counts as pushed (no retry)"
              + ("" if code == 0 else f"\n{text}"))

        ws, bare, main, env, root = setup(tmp, "save-only-moved")
        moved(bare)
        env["INPUTS"] = json.dumps({"dry_run": False, "full": True, "cards": "Mini Doomer", "bake": "Mini Doomer",
                                    "force": False, "allow_archive": True, "restore": "", "builder_ref": "", "retry": ""})
        code, text, out = run_step(job, "main", ws, env, root)
        args = gh_args(root)
        check(code == 0 and out.get("rejected") == "true" and "pushed" not in out and "m" not in out
              and args[:3] == ["workflow", "run", "card-sync.yml"]
              and {"dry_run=false", "force=true", "bake=Mini Doomer", "retry=workflow_dispatch"} <= set(args)
              and f"builder_ref={git(os.path.join(ws, 'bot'), 'rev-parse', 'HEAD')}" in args
              and not any(a.startswith(("full=", "allow_archive=", "restore=", "cards=")) for a in args),
              f"main moved: M dropped, one retry of the main lane dispatched, no data inputs ({' '.join(args[3:])})"
              + ("" if code == 0 else f"\n{text}"))

        ws, bare, main, env, root = setup(tmp, "baked-moved")
        env["B"] = bake(ws)
        moved(bare)
        env["GITHUB_EVENT_NAME"] = "schedule"
        code, text, out = run_step(job, "main", ws, env, root)
        args = gh_args(root)
        check(code == 0 and out.get("rejected") == "true" and "baked" not in out and {"bake=all", "retry=schedule", "force=true"} <= set(args),
              f"main moved after a scheduled bake: no after job; the retry is marked as the schedule's ({' '.join(args[3:])})"
              + ("" if code == 0 else f"\n{text}"))

        ws, bare, main, env, root = setup(tmp, "bake-unreported")
        bake(ws)                                                                  # B made, b= never written
        code, text, out = run_step(job, "main", ws, env, root)
        check(code == 1 and git(bare, "rev-parse", "main") == main and "pushed" not in out and not gh_args(root),
              "main: HEAD is a B the bake never reported: nothing pushed (red)")

        ws, bare, main, env, root = setup(tmp, "pending-moved")
        moved(bare)
        env["FAKE_WAITING"] = "1"
        code, text, out = run_step(job, "main", ws, env, root)
        check(code == 0 and out.get("rejected") == "true" and not gh_args(root) and "does the work" in text,
              "main moved with another run unfinished (a push's or a pending one): no retry")

        ws, bare, main, env, root = setup(tmp, "retry-moved")
        moved(bare)
        env["RETRY"] = "true"
        code, text, out = run_step(job, "main", ws, env, root)
        check(code == 0 and out.get("rejected") == "true" and not gh_args(root),
              "main moved during a retry: a warning, no further run")

        ws, bare, main, env, root = setup(tmp, "late")
        env["START"] = str(int(time.time()) - 61 * 60)
        code, text, out = run_step(job, "main", ws, env, root)
        check(code == 1 and git(bare, "rev-parse", "main") == main and "pushed" not in out,
              "main: 61 minutes into the lane, M is not pushed (red)")

        # Re-pin: the save again on M (a fake tts_save that writes the given save), a second commit on M
        for name, saved, move, want in (("repin", '{"saved":2}', False, "pushed"), ("repin-current", None, False, "current"),
                                        ("repin-moved", '{"saved":2}', True, "moved")):
            ws, bare, main, env, root = setup(tmp, name)
            env["B"] = bake(ws)
            code, text, out = run_step(job, "main", ws, env, root)
            m = out.get("m", "")
            python = os.path.join(root, "runner", "venv", "bin", "python")
            write(python, "#!/bin/bash\n" + (f"printf '%s' '{saved}' > \"$3\"\n" if saved else "") + 'echo "args: $*"\n')
            os.chmod(python, 0o755)
            if move:
                moved(bare)
            tip = git(bare, "rev-parse", "main")
            code, text, out = run_step(job, "repin", os.path.join(ws, "bot"), {"GITHUB_WORKSPACE": ws, "M": m,
                                                                               "GIT_NO_LAZY_FETCH": "1"}, root)
            now = git(bare, "rev-parse", "main")
            if want == "pushed":
                ok = (out.get("pushed") == "true" and git(bare, "rev-parse", "main^") == m
                      and git(bare, "diff", "--name-only", m, "main") == "TTS/Impossibility Simulator.json"
                      and git(bare, "log", "-1", "--format=%an|%s", "main") == "AutoCroissant|Card sync: TTS save re-pinned")
            elif want == "current":
                ok = now == m and "pushed" not in out and "were current" in text
            else:
                ok = now == tip and "pushed" not in out and "main moved since M" in text
            check(code == 0 and ok, f"re-pin: {want} -> main {now[:8]}" + ("" if code == 0 else f"\n{text}"))


def build_cases(flow: dict) -> None:
    """The Build step's arguments (a fake Python): the dispatch's inputs, none after the bake; --own the lane's commits."""
    data = flow["jobs"]["data"]
    with tempfile.TemporaryDirectory() as tmp:
        work, bare = origin(tmp)
        base = git(work, "rev-parse", "HEAD")
        commit(work, {"Cards/One.psd": "psd 2"}, "a card", "bob")
        m = commit(work, {"Cards/One.psd": "baked"}, "Card sync: 1 card baked, TTS save updated", "AutoCroissant")
        r = commit(work, {"TTS/Impossibility Simulator.json": '{"r":1}'}, "Card sync: TTS save re-pinned", "AutoCroissant")
        commit(work, {"site/Card Edits.json": '{"v":2}'}, "Card edits: X", "AutoCroissant")      # the bot's: not the lane's
        commit(work, {"Cards/One.psd": "psd 3"}, "Card sync: by hand", "bob")
        git(work, "push", "-q", "origin", "main")
        ws = checkout(tmp, bare)
        os.makedirs(os.path.join(ws, "bot"))
        python = os.path.join(tmp, "runner", "venv", "bin", "python")
        write(python, f'#!/bin/bash\nprintf "%s\\n" "$@" > "{os.path.join(tmp, "build.args")}"\n')
        os.chmod(python, 0o755)
        manifest = os.path.join(ws, "carddata/db/manifest.json")
        inputs = {"FULL": "true", "CARDS": "X", "ALLOW_ARCHIVE": "true", "RESTORE": "r" * 40}
        none = {"FULL": "false", "CARDS": "", "ALLOW_ARCHIVE": "false", "RESTORE": ""}
        flags = ("--full", "--cards", "--allow-archive", "--restore")
        records = os.path.join(tmp, "runner", "records-in")
        merged = os.path.join(ws, "carddata/db/bake-records.json")
        for what, extra, has_manifest, want_flags, want_own in (
                ("a dispatch", {**inputs, "AFTER": ""}, True, True, f"{r},{m}"),
                ("after the bake on a dispatch", {**inputs, "AFTER": m, "RECORDS": "true"}, True, False, f"{r},{m}"),
                ("a push, no data yet", {**none, "AFTER": ""}, False, False, None)):
            if extra.get("RECORDS"):
                write(os.path.join(records, "verdicts.json"), "{}")
                write(os.path.join(records, "events.json"), "[]")
                write(os.path.join(records, "listed.json"), '[{"id":"5","run":50},{"id":"7","run":70}]')
                write(os.path.join(records, "ids.json"), '{"7":70}')
                write(merged, '{"merged":{"3":30,"5":50}}')
            elif os.path.isdir(records):
                shutil.rmtree(records)
            if has_manifest:
                write(manifest, json.dumps({"card_commit": base}))
            elif os.path.exists(manifest):
                os.remove(manifest)
            env = {"GITHUB_WORKSPACE": ws, "HEAD_SHA": git(ws, "rev-parse", "HEAD"), "GIT_NO_LAZY_FETCH": "1",
                   "RUN_URL": "u", "BUILDER_REF": "main", **extra}
            code, text, _ = run_step(data, "build", os.path.join(ws, "bot"), env, tmp)
            args = open(os.path.join(tmp, "build.args")).read().split("\n")
            own = args[args.index("--own") + 1] if "--own" in args else None
            budget = args[args.index("--budget") + 1]   # a full re-parse in one run
            passed = {"--verdicts", "--events"} <= set(args)
            if passed:                                  # the merged artifacts: still listed ones kept, these added
                passed = json.load(open(merged)) == {"merged": {"5": 50, "7": 70}}
            check(code == 0 and all((f in args) == want_flags for f in flags) and own == want_own and passed == bool(extra.get("RECORDS"))
                  and budget == ("800" if want_flags else "400"),
                  f"build: {what} -> inputs {'passed' if want_flags else 'left out'}, --own {own}, --budget {budget}"
                  + ("" if code == 0 else f"\n{text}"))


def tell_cases(flow: dict) -> None:
    """Tell Discord on faked runs, jobs and commit comments: once per broken push (the marker on its head commit); a run
    without a push also once per failing streak of its lane and once a lane per run, then the marker."""
    tell = step(flow["jobs"]["data"], "Tell Discord")
    mark = "<!-- discord-failure-told -->"
    body = f"Failure told in Discord: https://run/99\n{mark}"
    keep = {"data": "The website and the bot keep the last good data.", "main": "Website edits wait for the next bake."}
    with tempfile.TemporaryDirectory() as tmp:
        fake = os.path.join(tmp, "bin")
        told = os.path.join(tmp, "told")
        write(os.path.join(fake, "gh"), r'''#!/bin/bash
q=""; prev=""; path=""
for a in "$@"; do [ "$prev" = --jq ] && q=$a; case $a in repos/*) path=$a ;; esac; prev=$a; done
if [ "$1" = run ]; then jq -r "$q" <<< "$FAKE_RUNS"; exit; fi
case $path in
  */comments)                     # a commit's comments: read, or one added
    f="$FAKE_COMMENTS/$(cut -d/ -f5 <<< "$path").json"; [ -f "$f" ] || echo "[]" > "$f"
    if [[ " $* " == *" POST "* ]]; then b=$(cat); jq --argjson b "$b" '. + [{id: length, body: $b.body}]' "$f" > "$f.new"; mv "$f.new" "$f"
    else echo read >> "$FAKE_COMMENTS/reads"; [ -z "$FAKE_UNREAD" ] || exit 1; jq -r "$q" "$f"; fi ;;
  */attempts/*/jobs) jq -r "$q" "$FAKE_JOBS/attempt.json" ;;
  */jobs) jq -r "$q" "$FAKE_JOBS/$(sed -n "s|.*/runs/\([0-9]*\)/jobs|\1|p" <<< "$path").json" ;;
  *) jq -r "$q" "$FAKE_JOBS/run-${path##*/}.json" ;;          # a guards run
esac
''')
        write(os.path.join(fake, "curl"), f'#!/bin/bash\n[ -z "$FAKE_DOWN" ] || exit 22\ncat > "{told}"\n')
        write(os.path.join(fake, "sleep"), "#!/bin/bash\n")       # the comment reads' retries at once
        for name in ("gh", "curl", "sleep"):
            os.chmod(os.path.join(fake, name), 0o755)
        os.makedirs(os.path.join(tmp, "runner"))

        def run(this, own, others, comments=None, files=None, **extra) -> tuple:
            """The step once: (exit code, output, the post or None, {sha: its comments}, comment reads)."""
            box = os.path.join(tmp, f"case-{time.monotonic_ns()}")
            jobs_dir, notes = os.path.join(box, "jobs"), os.path.join(box, "comments")
            os.makedirs(notes)
            for name, data in [("99", {"jobs": own}), *((str(r), {"jobs": j}) for r, j, _ in others), *(files or {}).items()]:
                write(os.path.join(jobs_dir, f"{name}.json"), json.dumps(data))
            for sha, bodies in (comments or {}).items():
                write(os.path.join(notes, f"{sha}.json"), json.dumps([{"id": i, "body": b} for i, b in enumerate(bodies)]))
            runs = [{"databaseId": 99, "displayTitle": "Card sync"}] + [
                {"databaseId": rid, "displayTitle": "Card sync (dry run)" if dry else "Card sync"} for rid, _, dry in others]
            if os.path.exists(told):
                os.remove(told)
            outcomes = "Gate=success\nBake=failure\nCommit main=skipped\n" if this == "main" else "Gate=success\nBuild=failure\nPosts=skipped\n"
            env = {"PATH": f"{fake}:{os.environ['PATH']}", "FAKE_RUNS": json.dumps(runs), "FAKE_JOBS": jobs_dir,
                   "FAKE_COMMENTS": notes, "GITHUB_RUN_ID": "99", "GITHUB_JOB": this, "GH_TOKEN": "x", "WEBHOOK": "w",
                   "RUN_URL": "https://run/99", "RUNNER_NAME": "GitHub Actions 3", "GITHUB_EVENT_NAME": "schedule",
                   "GITHUB_ACTOR": "github-actions[bot]", "GITHUB_SHA": "5" * 40, "OUTCOMES": outcomes, **extra}
            code, text, _ = run_step({"steps": [tell]}, "Tell Discord", tmp, env, tmp)
            post = json.load(open(told)) if os.path.exists(told) else None
            state = {f[:-5]: [c["body"] for c in json.load(open(os.path.join(notes, f)))]
                     for f in os.listdir(notes) if f.endswith(".json")}
            reads = os.path.join(notes, "reads")
            return code, text, post, {k: v for k, v in state.items() if v}, open(reads).read().count("read") if os.path.exists(reads) else 0

        def alert(where: str, steps: str, this: str) -> dict:
            return {"content": f"Card sync failed on {where}: {steps} https://run/99\n{keep['main' if this == 'main' else 'data']}",
                    "flags": 4, "allowed_mentions": {"parse": []}}

        def said(post) -> str:
            return "told: " + post["content"].split("\n")[0] if post else "quiet"

        job = lambda name, conclusion=None: {"name": name, "conclusion": conclusion}  # noqa: E731
        D, A = "Card data", "Card data after the bake"
        cases = [  # runs without a push (the schedule's): (what, this job, this run's jobs, the other runs [(id, jobs, dry)], want told)
            ("main fails after a data-only run, its last main failed", "main", [job(D, "success"), job(LANE)],
             [(7, [job(D, "success"), job(LANE, "skipped")], False), (6, [job(LANE, "failure")], False)], False),
            ("main fails after a data-only run, its last main passed", "main", [job(D, "success"), job(LANE)],
             [(7, [job(D, "success"), job(LANE, "skipped")], False), (6, [job(LANE, "success")], False)], True),
            ("data fails, the last data passed", "data", [job(D), job(LANE)], [(7, [job(D, "success")], False)], True),
            ("after fails once data failed in this run", "after", [job(D, "failure"), job(LANE, "success"), job(A)],
             [(7, [job(D, "success")], False)], False),
            ("main fails once data failed in this run (the other lane)", "main", [job(D, "failure"), job(LANE)],
             [(7, [job(D, "success"), job(LANE, "success")], False)], True),
            ("data fails, a push run in its window failed its data", "data", [job(D), job(LANE)],
             [(10, [job(D, "failure"), job("Quiet window")], False), (7, [job(D, "success")], False)], False),
            ("main fails, a dry run's main passed", "main", [job(D), job(LANE)],
             [(11, [job(LANE, "success")], True), (6, [job(LANE, "failure")], False)], False),
            ("data fails, a replaced data job passed over", "data", [job(D), job(LANE)],
             [(12, [job(D, "cancelled")], False), (6, [job(D, "failure")], False)], False),
            ("data fails, the lane never ran before", "data", [job(D)], [(6, [job(LANE, "failure")], False)], True)]
        for what, this, own, others, want in cases:
            code, text, post, state, _ = run(this, own, others)
            ok = (post == alert("main 55555555", "Bake" if this == "main" else "Build", this) and state == {"5" * 40: [body]}
                  if want else post is None and not state)
            check(code == 0 and ok, f"tell: {what} -> {said(post)}" + ("" if code == 0 else f"\n{text}"))

        P, G, H = "a" * 40, "b" * 40, "c" * 40           # a push's head, a guards run's push, main's head
        failing = [(7, [job(D, "failure"), job(LANE, "failure")], False)]       # a streak keeps a run without a push quiet
        passed = [(7, [job(D, "success"), job(LANE, "success")], False)]
        push = {"GITHUB_EVENT_NAME": "push", "GITHUB_ACTOR": "Croissant2", "GITHUB_SHA": P, "others": failing}
        follow = {"GITHUB_EVENT_NAME": "workflow_dispatch", "GUARDS_RUN": "77", "GITHUB_SHA": H, "others": failing,
                  "files": {"run-77": {"event": "push", "head_sha": G, "actor": {"login": "netverk"}}}}
        guards = "Card guards failed on Croissant2's push aaaaaaaa: Land\n" + mark
        me = {"status": "in_progress", "runner_name": "GitHub Actions 3", "steps": [
            job("Gate", "success"), job("Build", "failure"), job("Commit data", "timed_out"), job("Tell Discord")]}
        other = {"status": "in_progress", "runner_name": "GitHub Actions 4", "steps": [job("Bake", "failure")]}
        cases = [  # (what, this job, run's keywords, want post, want comments, want comment reads)
            ("a push's data fails in a failing streak: told, the mark on its head", "data", dict(push),
             alert("Croissant2's push aaaaaaaa", "Build", "data"), {P: [body]}, 1),
            ("that push's main fails too: its mark, quiet", "main", dict(push, comments={P: [body]}), None, {P: [body]}, 1),
            ("a push Card guards told: quiet", "after", dict(push, comments={P: [guards]}), None, {P: [guards]}, 1),
            ("a guards follow-up: told on its guards run's push, the mark there", "main", dict(follow),
             alert("netverk's push bbbbbbbb", "Bake", "main"), {G: [body]}, 1),
            ("a run without a push, its head told already: quiet", "data",
             dict(GITHUB_SHA=H, others=passed, comments={H: [body]}), None, {H: [body]}, 1),
            ("a push's comments unread 3 times: posted anyway", "data", dict(push, FAKE_UNREAD="1"),
             alert("Croissant2's push aaaaaaaa", "Build", "data"), {P: [body]}, 3),
            ("a push's failed steps from its job in the run's job list", "data", dict(push, files={"attempt": {"jobs": [me, other]}}),
             alert("Croissant2's push aaaaaaaa", "Build, Commit data", "data"), {P: [body]}, 1),
            ("a push's post fails: no mark", "data", dict(push, FAKE_DOWN="1"), None, {}, 1)]
        for what, this, kw, want, comments, reads in cases:
            code, text, post, state, n = run(this, [job(D), job(LANE)], **kw)
            check(code == 0 and post == want and state == comments and n == reads,
                  f"tell: {what} -> {said(post)}, marks {sum(map(len, state.values()))}, reads {n}" + ("" if code == 0 else f"\n{text}"))


def save_cases(flow: dict) -> None:
    """TTS save start: the save in the background (a fake one that ends once TTS save waits), started before the
    rulebook PDF, once History start's fetch is in (its history clone); TTS save waits for it: its report, changed, its
    exit code."""
    job = flow["jobs"]["main"]
    ids = [s.get("id") for s in job["steps"]]
    at, between = ids.index("pages"), [s.get("name") for s in job["steps"][ids.index("pages") + 1:ids.index("save")]]
    check(step(job, "save-start")["if"] == step(job, "save")["if"] and ids[at - 1] == "save-start"
          and between in ([], ["Rulebook PDF not drawn"]),
          "save: started just before the rulebook PDF, whenever TTS save runs; TTS save right after the PDF (and its mark)")
    for name, body, want, changed in (("changed", "printf '%s' '{\"s\":2}' > \"$3\"", 0, "true"), ("same", "", 0, "false"),
                                      ("failed", "exit 3", 3, None)):
        with tempfile.TemporaryDirectory() as tmp:
            _, bare = origin(tmp)
            ws = checkout(tmp, bare)
            os.makedirs(os.path.join(ws, "bot"))
            python, gate = os.path.join(tmp, "runner", "venv", "bin", "python"), os.path.join(tmp, "go")
            # the fake save ends once TTS save's wait first sleeps (10 s at most), not on a clock
            began = os.path.join(tmp, "began")
            write(python, f'#!/bin/bash\n: > "{began}"\nuntil [ -e "{gate}" ] || [ "$SECONDS" -ge 10 ]; do sleep 0.01; done\n'
                          f'echo "report $*"\necho "a warning" >&2\n{body}\n')
            os.chmod(python, 0o755)
            env = {"AUTOCROISSANT_LOCAL_DIR": ws, "AUTOCROISSANT_HISTORY_CLONE": tmp}
            fetched = os.path.join(tmp, "runner", "history-fetch.code")
            code, text, _ = run_step(job, "save-start", os.path.join(ws, "bot"), {**env, "GITHUB_WORKSPACE": ws}, tmp)
            quick = not os.path.exists(os.path.join(tmp, "runner", "save", "code"))     # returned with the save still running
            time.sleep(0.3)
            held = not os.path.exists(began)                    # History start's fetch still out: not started
            write(fetched, "0\n")
            code2, text2, out = run_step(job, "save", ws, {"STARTED": "success",
                                                           "BASH_FUNC_sleep%%": f'() {{ : > "{gate}"; command sleep 0.02; }}'}, tmp)
            ok = (code == 0 and quick and held and code2 == want and out.get("changed") == changed and "a warning" in text2
                  and "report -m commands.tts_save" in text2 and "report" in open(os.path.join(tmp, "runner", "save.md")).read())
            check(ok, f"save, {name}: the start step returns at once, the save waits for History start's fetch, TTS save "
                      f"waits (exit {code2}, held={held}, changed={out.get('changed')})"
                  + ("" if ok else f"\n{text}\n{text2}"))
    with tempfile.TemporaryDirectory() as tmp:
        code, text, _ = run_step(job, "save", tmp, {"STARTED": "failure"}, tmp)
    check(code == 1 and "did not start" in text, "save: a start step that failed fails TTS save at once")

    # Rulebook look kept: the workspace's pages.json uploaded as rulebook-look-<HEAD's pages.json's blob id> (no ref, no
    # push); KEPT_SH (both look steps') reads the newest unexpired one of this repo (a fake gh on canned artifacts) once
    # per blob id, for HEAD's pages.json only
    kept, kept_sh = step(job, "Rulebook look kept"), step(job, "pdf-start")["env"]["KEPT_SH"]
    check(kept.get("uses", "").startswith("actions/upload-artifact@") and "run" not in kept
          and kept["with"].get("name") == "rulebook-look-${{ steps.pages.outputs.base }}"
          and kept["with"].get("path") == "TTS/Rulebook/pages.json",
          f"rulebook look kept: an artifact named for HEAD's pages.json, nothing pushed ({kept.get('with')})")
    with tempfile.TemporaryDirectory() as tmp:
        work, bare = origin(tmp)
        commit(work, {"TTS/Rulebook/pages.json": '{"key": "k0", "pages": []}\n'})
        git(work, "push", "-q", "origin", "main")
        ws = checkout(tmp, bare)
        base, look = git(ws, "rev-parse", "HEAD:TTS/Rulebook/pages.json"), '{"key": "k1", "pre": "p1", "pages": []}\n'
        arts, calls, fake = os.path.join(tmp, "arts"), os.path.join(tmp, "gh.calls"), os.path.join(tmp, "bin")
        for d in (arts, os.path.join(tmp, "runner")):
            os.makedirs(d, exist_ok=True)
        for aid, text in ((5, "fork"), (6, "older"), (7, look), (8, "expired")):
            with zipfile.ZipFile(os.path.join(arts, f"{aid}.zip"), "w") as z:
                z.writestr("pages.json", text)
        mine = {"repository_id": 1, "head_repository_id": 1}
        write(os.path.join(arts, "none.json"), '{"artifacts": []}')
        write(os.path.join(arts, f"rulebook-look-{base}.json"), json.dumps({"artifacts": [   # newest first
            {"id": 8, "expired": True, "workflow_run": mine}, {"id": 5, "expired": False, "workflow_run": {"repository_id": 1, "head_repository_id": 2}},
            {"id": 7, "expired": False, "workflow_run": mine}, {"id": 6, "expired": False, "workflow_run": mine}]}))
        write(os.path.join(fake, "gh"), "#!/bin/bash\n"
              f'q=""; prev=""; for a in "$@"; do [ "$prev" = --jq ] && q=$a; prev=$a; done; echo "$2" >> "{calls}"\n'
              f'case $2 in */zip) id=${{2%/zip}}; cat "{arts}/${{id##*/}}.zip";; '
              f'*) n=${{2#*name=}}; f="{arts}/${{n%%&*}}.json"; [ -f "$f" ] || f="{arts}/none.json"; jq -r "$q" "$f";; esac\n')
        os.chmod(os.path.join(fake, "gh"), 0o755)
        env = {"KEPT_SH": kept_sh, "GH_TOKEN": "x", "PATH": f"{fake}:{os.environ['PATH']}"}
        read = lambda *a: _run(f'bash -c "$KEPT_SH" kept {" ".join(a)}', ws, env, tmp)[1].strip()  # noqa: E731
        early = read("fetch")
        named = read()
        held = bool(named) and open(named, encoding="utf-8").read() == look
        n = len(open(calls).read().split())
        commit(ws, {"TTS/Rulebook/pages.json": '{"key": "k2", "pages": [1]}\n'})          # HEAD's pages.json moved
        other = read()
        asked = open(calls).read().split()
        ok = early == "" and held and n == 2 and other == "" and len(asked) == 3 and f"rulebook-look-{base}&" not in asked[2]
        check(ok, f"rulebook look kept: read back for HEAD's pages.json, the newest unexpired of this repo ({held}), "
                  f"fetched once ({n} calls); not after it moved ({other!r}, {asked[2:]})")


def names_cases(flow: dict) -> None:
    """The save's data watcher (save-sh's look_data on a sandbox data branch; a fake save that ends once told, a fake
    NAMES_PY comparing the two files): a data commit moving names makes the save again on it (this run's build: named
    run, the watcher done); the same names keep the save; another run's commit moving names makes it again and the
    watcher goes on; idle, TTS save stops it at once (named old); read after this run's build: named run, nothing
    watched; a Bake's B: the watcher stopped, the save made again on B, a new watcher. Every save and Re-pin get --baked
    with the Gate's main (the names B took out of Card Edits.json); Re-pin takes the save's names."""
    job = flow["jobs"]["main"]
    url = "https://github.com/MichaelJSr/TTSCardMaker/actions/runs/1"

    def lines(path: str, n: int, seconds: float = 15) -> bool:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if os.path.exists(path) and len(open(path).read().splitlines()) >= n:
                return True
            time.sleep(0.02)
        return False

    for name, stats, run, saves, named in (("moved", "names 2", url, 2, "run"), ("same", "names 1", url, 1, "run"),
                                           ("another run's", "names 2", "https://x/runs/2", 2, "old"),
                                           ("idle", None, None, 1, "old"), ("read after this run's build", None, url, 1, "run"),
                                           ("a Bake's B", None, None, 2, "old")):
        with tempfile.TemporaryDirectory() as tmp:
            _, bare = origin(tmp)
            ws = checkout(tmp, bare)
            os.makedirs(os.path.join(ws, "bot"))
            work, data = os.path.join(tmp, "data-work"), os.path.join(tmp, "data.git")
            os.makedirs(work)
            git(work, "init", "-q", "-b", "data")
            commit(work, {"db/stats.json": "names 1", "db/manifest.json": json.dumps({"run": url if run and not stats else "https://x/runs/0"})})
            subprocess.run(["git", "clone", "-q", "--bare", work, data], check=True)
            subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", "data", f"file://{data}",
                            os.path.join(ws, "carddata")], check=True)
            runner, log, gate = os.path.join(tmp, "runner"), os.path.join(tmp, "names.log"), os.path.join(tmp, "go")
            nb = os.path.join(runner, "names")
            python = os.path.join(runner, "venv", "bin", "python")
            write(python, '#!/bin/bash\nif [ "$1" = -c ]; then cmp -s "$3" "$4" || echo Cards/One.png; exit 0; fi\n'
                          f'echo "$5" >> "{log}"\necho "$6 $7" >> "{log}.args"\nuntil [ -e "{gate}" ] || [ "$SECONDS" -ge 30 ]; do sleep 0.02; done\n'
                          'echo "report names: $(cat "$5")"\n')
            os.chmod(python, 0o755)
            write(os.path.join(runner, "history-fetch.code"), "0\n")
            main = git(ws, "rev-parse", "HEAD")
            env = {"GITHUB_WORKSPACE": ws, "NAMES_PY": "-", "RUN_URL": url, "AUTOCROISSANT_LOCAL_DIR": ws, "MAIN": main}
            code, text, _ = run_step(job, "save-start", os.path.join(ws, "bot"), env, tmp)
            ok, took = code == 0 and lines(log, 1), 0.0
            if name == "a Bake's B":                      # TTS save start on B: the watcher stopped, both made again
                was = int(open(os.path.join(nb, "pid")).read())
                commit(ws, {"site/Card Edits.json": '{"baked": 1}'})
                code, text, _ = run_step(job, "save-start", os.path.join(ws, "bot"), env, tmp)
                try:
                    os.kill(was, 0)
                    ok = False
                except ProcessLookupError:
                    pass
                ok = (ok and code == 0 and "the save made again on them" in text and lines(log, 2)
                      and int(open(os.path.join(nb, "pid")).read()) != was
                      and open(os.path.join(runner, "save", "at")).read().strip() == git(ws, "rev-parse", "HEAD")
                      and git(ws, "status", "--porcelain", "--", "TTS") == "")
            if stats:
                at = time.monotonic()
                commit(work, {"db/stats.json": stats, "db/manifest.json": json.dumps({"run": run})})
                git(work, "push", "-q", data, "data")
                ok = ok and lines(os.path.join(nb, "log"), 1) and lines(log, saves)
                took = time.monotonic() - at
            head = git(work, "rev-parse", "HEAD")
            at = time.monotonic()
            write(gate, "")
            code2, text2, out = run_step(job, "save", ws, {"STARTED": "success"}, tmp)
            joined = time.monotonic() - at
            pid = int(open(os.path.join(nb, "pid")).read())
            try:
                os.kill(pid, 0)
                gone = False
            except ProcessLookupError:
                gone = True
            used = open(os.path.join(runner, "save", "names")).read().strip()
            newer = bool(stats) and saves == 2
            want = os.path.join(nb, f"{head}.json") if newer else os.path.join(nb, "start.json")     # the data's names, copied
            ok = (ok and code2 == 0 and out.get("named") == named and used == want and gone and joined < 3
                  and len(open(log).read().splitlines()) == saves
                  and set(open(log + ".args").read().splitlines()) == {f"--baked {main}"}
                  and f"report names: {stats if newer else 'names 1'}" in text2
                  and (not stats or ("made again" in text2) == (saves == 2)))
            if ok and name == "moved":                    # Re-pin: the save's names
                write(python, '#!/bin/bash\necho "args: $*"\n')
                code3, text3, _ = run_step(job, "repin", os.path.join(ws, "bot"), {"GITHUB_WORKSPACE": ws, "GIT_NO_LAZY_FETCH": "1",
                                                                                   "M": git(ws, "rev-parse", "HEAD"), "MAIN": main}, tmp)
                ok = code3 == 0 and f"--names {want} --baked {main}" in text3 and "were current" in text3
            check(ok, f"names, {name}: {saves} save(s), named={out.get('named')}, the data seen in {took:.1f} s, "
                      f"TTS save joined in {joined:.2f} s, the watcher gone={gone}" + ("" if ok else f"\n{text}\n{text2}"))


def pdf_start_cases(flow: dict) -> None:
    """Rulebook PDF start, on a fake look and fake GitHub (run lists by gh; the site run's jobs, artifacts and zip by
    pages_wait.py and curl; the website's build.txt): a push's lane looks at once; the website lagging, the push's Pages
    build is served on localhost and decides (kept: the website not looked at; its zip's first 404 asked again), its exit
    4, no artifact, a failed download (4 tries) or another build deployed before it is listed: the website's look; the
    website up to date or another event: one look as ever. The server is stopped and its build removed."""
    import http.server
    import io
    import socket
    import tarfile
    import threading
    job = flow["jobs"]["main"]
    env0 = step(job, "pdf-start")["env"]
    build = b"d1 pg\n"
    tar = io.BytesIO()
    with tarfile.open(fileobj=tar, mode="w") as t:
        info = tarfile.TarInfo("./build.txt")
        info.size = len(build)
        t.addfile(info, io.BytesIO(build))
    blob = io.BytesIO()
    with zipfile.ZipFile(blob, "w") as z:
        z.writestr("artifact.tar", tar.getvalue())
    state = {}

    class Api(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            if path.endswith("/artifacts/5/zip"):          # 404 for its first `misses` asks
                state["asked"] += 1
                self.send_response(302 if state["asked"] > state["misses"] else 404)
                self.send_header("Location", "/blob/5")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            if path == "/blob/5":
                body = blob.getvalue()
            elif path == "/live/build.txt":             # the website: another deploy 1 s after the step's first look
                state["deploy"] = state["deploy"] or time.monotonic() + 1
                body = b"d2 p2\n" if time.monotonic() > state["deploy"] else b"d0 p0\n"
            elif path.endswith("/runs/77/artifacts"):
                body = json.dumps({"artifacts": [{"id": 5, "name": "github-pages-a1", "expired": False}] if state["listed"] is True else []}).encode()
            elif path.endswith("/runs/77/jobs"):           # listed None: still building
                body = json.dumps({"jobs": [{"name": "build", "status": "in_progress", "run_attempt": 1, "steps": [] if state["listed"] is None else [
                    {"name": "Pages upload", "status": "completed", "conclusion": "success" if state["listed"] else "skipped"}]}]}).encode()
            else:
                self.send_response(404)
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass
    api = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Api)
    threading.Thread(target=api.serve_forever, daemon=True).start()
    try:
        for name, event, wait0, listed, misses, local, want, asks in (
                ("kept", "push", 3, True, 0, 0, ["--wait 0", "--local"], 1),
                ("a 404 first", "push", 3, True, 1, 0, ["--wait 0", "--local"], 2),
                ("exit 4", "push", 3, True, 0, 4, ["--wait 0", "--local", "--wait"], 1),
                ("no artifact", "push", 3, False, 0, 0, ["--wait 0", "--wait"], 0),
                ("download failed", "push", 3, True, 99, 0, ["--wait 0", "--wait"], 4),
                ("deployed first", "push", 3, None, 0, 0, ["--wait 0", "--wait"], 0),
                ("website up to date", "push", 0, True, 0, 0, ["--wait 0"], 0),
                ("schedule", "schedule", 0, True, 0, 0, [""], 0)):
            state.update(listed=listed, misses=misses, asked=0, deploy=None if listed is None else float("inf"))
            with tempfile.TemporaryDirectory() as tmp:
                ws, runner, fake = os.path.join(tmp, "ws"), os.path.join(tmp, "runner"), os.path.join(tmp, "bin")
                git(tmp, "init", "-q", "ws")
                write(os.path.join(ws, ".github/scripts/pages_wait.py"), open(os.path.join(REPO, ".github/scripts/pages_wait.py")).read())
                os.makedirs(os.path.join(ws, "bot"))
                write(os.path.join(runner, "history.code"), "0\n")
                calls, saw = os.path.join(tmp, "calls"), os.path.join(tmp, "saw")
                # the look: its args logged; --local reads the build served there
                write(os.path.join(runner, "venv", "bin", "python"), "#!/bin/bash\n"
                      f'a="$*"; echo "$a" >> "{calls}"\n'
                      f'case $a in *--local*) curl -sf "${{a##*--local }}/build.txt" > "{saw}" && echo "kept; the push\'s build" && exit {local}; exit 4 ;;\n'
                      f'  *"--wait 0"*) echo "lags"; exit {wait0} ;; esac\necho "the website\'s look"\n')
                write(os.path.join(fake, "fc-list"), "#!/bin/bash\necho 'Noto Color Emoji'\n")
                write(os.path.join(fake, "gh"), "#!/bin/bash\n"
                      f'echo "$2" >> "{calls}.gh"\n'
                      'case $2 in *site.yml/runs?event=push*) echo "77 1";; esac\n')
                for f in (os.path.join(runner, "venv", "bin", "python"), os.path.join(fake, "fc-list"), os.path.join(fake, "gh")):
                    os.chmod(f, 0o755)
                with socket.socket() as s:
                    s.bind(("127.0.0.1", 0))
                    port = s.getsockname()[1]
                env = {**env0, "GH_TOKEN": "x", "GITHUB_WORKSPACE": ws, "GITHUB_EVENT_NAME": event, "GITHUB_SHA": "abc1234",
                       "GITHUB_API_URL": f"http://127.0.0.1:{api.server_port}", "SITE_URL": f"http://127.0.0.1:{api.server_port}/live",
                       "LOCAL_PORT": str(port),
                       "EARLY": "Card browser (after 1 data)", "PATH": f"{fake}:{os.environ['PATH']}"}
                began = time.monotonic()
                code, text, _ = run_step(job, "pdf-start", os.path.join(ws, "bot"), env, tmp)
                done = os.path.join(runner, "pdf", "code")
                while not os.path.exists(done) and time.monotonic() - began < 30:
                    time.sleep(0.05)
                time.sleep(0.2)
                got = [next((w for w in ("--local", "--wait 0", "--wait") if w in line), "") for line in open(calls).read().splitlines()]
                with socket.socket() as s:
                    stopped = s.connect_ex(("127.0.0.1", port)) != 0
                served = open(saw).read() == build.decode() if os.path.exists(saw) else None
                asked = open(calls + ".gh").read() if os.path.exists(calls + ".gh") else ""
                ended = open(done).read().strip() if os.path.exists(done) else None
                ok = (code == 0 and ended == "0" and got == want and stopped and time.monotonic() - began < 15
                      and not os.path.exists(os.path.join(runner, "pages")) and served is ("--local" in want or None)
                      and ("site.yml" in asked) == (wait0 == 3) and state["asked"] == asks)
                log = os.path.join(runner, "pdf", "log")
                check(ok, f"Rulebook PDF start, {name}: looks {got}, the build served to --local {served}, the server stopped "
                          f"{stopped}, its zip asked {state['asked']} times, exit {ended} in {time.monotonic() - began:.1f} s"
                      + ("" if ok else f"\n{text}\n{open(log).read() if os.path.exists(log) else ''}"))
                if ended is None:                   # a case that did not end: stopped as Rulebook PDF stop does
                    write(os.path.join(runner, "pdf", "stop"), "")
                    subprocess.run(["kill", open(os.path.join(runner, "pdf", "pid")).read().strip()], check=False)
                if not stopped:                     # a failed case's server: stopped here
                    subprocess.run(["kill", open(os.path.join(runner, "pages.pid")).read().strip()], check=False)
    finally:
        api.shutdown()


def records_cases(flow: dict) -> None:
    """Bake records: the refusals always, M's part (its baked events given M) only when M landed; nothing on a dry run."""
    job = flow["jobs"]["main"]
    with tempfile.TemporaryDirectory() as tmp:
        rec = os.path.join(tmp, "runner", "card-bake")
        write(os.path.join(rec, "verdicts.json"), json.dumps({"schema": 1, "cards": {"a": {"state": "refused"}},
                                                               "landed": {"b": {"state": "baked"}, "c": None}}))
        write(os.path.join(rec, "bake-events.json"), json.dumps({"events": [{"kind": "bake-refused", "card": "A"}],
                                                                 "landed": [{"kind": "baked", "card": "B"}]}))
        out = os.path.join(tmp, "runner", "bake-records")
        for landed, dry, want_cards, want_events, want in (
                ("true", "false", {"a": {"state": "refused"}, "b": {"state": "baked"}, "c": None},
                 [{"kind": "bake-refused", "card": "A"}, {"kind": "baked", "card": "B", "commit": "m" * 40}], "true"),
                ("false", "false", {"a": {"state": "refused"}}, [{"kind": "bake-refused", "card": "A"}], "true"),
                ("true", "true", None, None, None)):
            code, text, outputs = run_step(job, "records", tmp, {"LANDED": landed, "M": "m" * 40, "DRY_RUN": dry}, tmp)
            got = json.load(open(os.path.join(out, "verdicts.json"))), json.load(open(os.path.join(out, "events.json")))
            ok = code == 0 and outputs.get("records") == want and (want_cards is None or got == ({"schema": 1, "cards": want_cards}, want_events))
            check(ok, f"bake records: landed={landed} dry={dry} -> records={outputs.get('records')}" + ("" if code == 0 else f"\n{text}"))
        shutil.rmtree(rec)
        code, text, outputs = run_step(job, "records", tmp, {"LANDED": "false", "M": "", "DRY_RUN": "false"}, tmp)
        check(code == 0 and "records" not in outputs and "No bake records." in text, "bake records: none written, none recorded")


def chain_cases(flow: dict) -> None:
    """Leftover edits' counts (a faked builder) and the Chain job's decision on faked runs, data and artifacts."""
    main, chain = flow["jobs"]["main"], flow["jobs"]["chain"]
    with tempfile.TemporaryDirectory() as tmp:
        bot = os.path.join(tmp, "ws", "bot")
        write(os.path.join(tmp, "runner", "venv", "bin", "python"), '#!/bin/bash\ncat > /dev/null; echo "$FAKE_LEFT"\n')
        os.chmod(os.path.join(tmp, "runner", "venv", "bin", "python"), 0o755)
        os.makedirs(bot)
        subprocess.run(["git", "init", "-q", os.path.dirname(bot)], check=True)
        git(os.path.dirname(bot), "commit", "-q", "--allow-empty", "-m", "head")
        code, text, out = run_step(main, "left", bot, {"GITHUB_WORKSPACE": os.path.dirname(bot), "FAKE_LEFT": "3"}, tmp)
        check(code == 0 and out.get("due") == "3" and "held" not in out,
              f"Leftover edits: due={out.get('due')}" + ("" if code == 0 else f"\n{text}"))

        fake = os.path.join(tmp, "bin")
        sent, tries = os.path.join(tmp, "dispatched"), os.path.join(tmp, "tries")
        write(os.path.join(fake, "gh"), "#!/bin/bash\n"
              'q=""; prev=""; path=""; for a in "$@"; do [ "$prev" = --jq ] && q=$a; case $a in repos/*) path=$a;; esac; prev=$a; done\n'
              f'if [ "$1" = workflow ]; then printf "%s\\n" "$@" > "{sent}"; echo >> "{tries}"; '
              f'[ "$(wc -l < "{tries}")" -gt "${{FAKE_FAILS:-0}}" ]; exit; fi\n'
              'if [ "$1" = run ]; then jq -r "$q" <<< "$FAKE_RUNS"; exit; fi\n'
              'case $path in\n'
              '  */contents/db/manifest.json*) [ -n "$FAKE_MANIFEST" ] || exit 1; echo "$FAKE_MANIFEST" ;;\n'
              '  */contents/db/bake-records.json*) [ -n "$FAKE_MERGED" ] || exit 1; echo "$FAKE_MERGED" ;;\n'
              '  */artifacts*) echo "$FAKE_ARTIFACTS" ;;\n'
              '  */jobs) [[ $path =~ /runs/([0-9]+)/jobs ]]; jq -r "$q" "$FAKE_JOBS/${BASH_REMATCH[1]}.json" ;;\n'
              'esac\n')
        write(os.path.join(fake, "sleep"), "#!/bin/bash\n")
        for name in ("gh", "sleep"):
            os.chmod(os.path.join(fake, name), 0o755)
        jobs = os.path.join(tmp, "jobs")
        write(os.path.join(jobs, "40.json"), json.dumps({"jobs": [{"name": "Card data", "status": "completed"},     # a push's window
                                                                  {"name": "timer", "status": "completed"},
                                                                  {"name": "Quiet window", "status": "waiting"}]}))
        write(os.path.join(jobs, "41.json"), json.dumps({"jobs": [{"name": "Card data", "status": "queued"},       # data pending
                                                                  {"name": LANE, "status": "completed"}]}))
        art = lambda *ids, fork=(): json.dumps({"artifacts": [{"id": i, "expired": False} for i in ids] + [  # noqa: E731
            {"id": i, "expired": False, "workflow_run": {"repository_id": 1, "head_repository_id": 2}} for i in fork]})
        stale = lambda n: json.dumps({"pending": {"stale": [f"c{i}.psd" for i in range(n)]}})  # noqa: E731
        run_art = lambda rid: json.dumps({"artifacts": [{"id": 9, "expired": False,  # noqa: E731
                                                         "workflow_run": {"id": rid, "repository_id": 1, "head_repository_id": 1}}]})
        own = {k: flow["jobs"][k]["env"].get("OWN_RECORDS", "") for k in ("chain-data", "chain")}
        other = lambda rid, status="in_progress", title="Card sync": json.dumps(  # noqa: E731
            [{"databaseId": rid, "status": status, "displayTitle": title}])
        base = {"PATH": f"{fake}:{os.environ['PATH']}", "GH_TOKEN": "x", "GITHUB_RUN_ID": "99", "FAKE_JOBS": jobs, "CHAIN": "",
                "BUILDER": "", "LANES": "data=success main=success after=skipped", "PROGRESS": "true", "DUE": "", "LAG": "", "NAMES": "",
                "CHAIN_IDLE": chain["steps"][0]["env"]["CHAIN_IDLE"], "CHAIN_MAX": chain["steps"][0]["env"]["CHAIN_MAX"],
                "DATA_LANE": "Card data", "MAIN_LANE": LANE, "FAKE_MANIFEST": stale(0), "FAKE_MERGED": '{"merged": {"7": 3}}',
                "FAKE_ARTIFACTS": art(7), "FAKE_RUNS": "[]"}
        cases = [  # (env, chain input sent or None, what the summary says, what)
            ({"FAKE_MANIFEST": stale(400)}, "now 1 0", "400 cards still to re-parse", "leftover stale: at once"),
            ({"FAKE_MANIFEST": stale(400), "FAKE_RUNS": other(40, "waiting")}, "now 1 0", "Next run dispatched: at once",
             "leftover stale while a push waits its window (its data lane is done): at once"),
            ({"FAKE_MANIFEST": stale(400), "FAKE_RUNS": other(41)}, None, "run 41 is unfinished", "leftover stale, another run's data job queued: none"),
            ({"FAKE_ARTIFACTS": art(7, 8)}, "now 1 0", "1 bake records not merged", "an unmerged bake record: at once"),
            ({"FAKE_MERGED": ""}, "now 1 0", "1 bake records not merged", "no bake-records.json on data yet: the artifact counts"),
            ({"DUE": "3"}, "now 1 0", "3 website edits to bake", "edits over the cap: at once"),
            ({"DUE": "2", "FAKE_RUNS": other(40, "waiting")}, None, "run 40 is unfinished", "edits, a run waiting already: none"),
            ({"DUE": "2", "FAKE_RUNS": other(42, "queued")}, None, "run 42 is unfinished", "edits, a run queued already: none"),
            ({"DUE": "2", "FAKE_RUNS": other(40, "waiting", "Card sync (dry run)")}, "now 1 0", "Next run dispatched",
             "edits, only a dry run waiting: dispatched"),
            ({}, None, "Nothing left: no chain.", "nothing left: none"),
            ({"LAG": "true"}, "now 1 0", "the rulebook PDF the website lagged", "a rulebook PDF the website lagged: at once"),
            ({"FAKE_ARTIFACTS": art(7, fork=(8,))}, None, "Nothing left: no chain.", "a fork's run's bake records: passed over"),
            ({"FAKE_ARTIFACTS": run_art(99), "OWN_RECORDS": own["chain-data"]}, None, "Nothing left: no chain.",
             "after the data: this run's own bake records passed over (its after job merges them)"),
            ({"FAKE_ARTIFACTS": run_art(98), "OWN_RECORDS": own["chain-data"]}, "now 1 0", "1 bake records not merged",
             "after the data: another run's bake records: at once"),
            ({"FAKE_ARTIFACTS": run_art(99), "OWN_RECORDS": own["chain"]}, "now 1 0", "1 bake records not merged",
             "Chain: this run's own bake records its after job left: at once"),
            ({"FAKE_MANIFEST": stale(5), "LANES": "data=failure main=success after=skipped"}, None, "data failed",
             "a lane failed: none"),
            ({"FAKE_MANIFEST": stale(5), "LANES": "data=success main=success after=cancelled"}, "now 1 0", "Next run dispatched",
             "after replaced while pending (cancelled): not a failure"),
            ({"FAKE_MANIFEST": stale(5), "CHAIN": "now 4 2", "PROGRESS": "false"}, None, "Chain stopped: 3 runs in a row",
             "no progress for the third run: stopped, said"),
            ({"FAKE_MANIFEST": stale(5), "CHAIN": "now 4 2", "PROGRESS": "true"}, "now 5 0", "Next run dispatched",
             "progress resets the count"),
            ({"FAKE_MANIFEST": stale(5), "CHAIN": "now 11 0"}, None, "Chain stopped after 12 runs", "CHAIN_MAX runs: stopped, said"),
            ({"FAKE_MANIFEST": stale(5), "BUILDER": "abc"}, "now 1 0", "builder_ref=abc", "a pinned builder carried"),
            ({"FAKE_MANIFEST": "", "DUE": "1"}, "now 1 0", "data's manifest was not read", "the manifest not read: the rest still counts"),
            ({"FAKE_MANIFEST": stale(400), "LANES": "data=success", "FAKE_RUNS": json.dumps([{"databaseId": 99, "status": "waiting",
                                                                                           "displayTitle": "Card sync"}])},
             "now 1 0", "Next run dispatched: at once", "after the data, while this run waits its window: the re-parse at once"),
        ]
        for env, want, says, what in cases:
            for path in (sent, tries):
                if os.path.exists(path):
                    os.remove(path)
            code, text, out = run_step(chain, "chain", tmp, {**base, **env}, tmp)
            args = open(sent).read().split("\n") if os.path.exists(sent) else []
            got = next((a.split("=", 1)[1] for a in args if a.startswith("chain=")), None)
            ok = (code == 0 and got == want and (says in text or says in " ".join(args))
                  and (not args or {"dry_run=false", "bake=pending", "card-sync.yml"} <= set(args)))
            check(ok, f"chain: {what} -> {got or 'no dispatch'}" + ("" if ok else f"\n{text}\n{args}"))
        # this run's data commit moved TTS names its save never read: one plain run (no chain input), past the caps
        for env, sent_ok, says, what in (({}, True, "a plain one", "names: one plain run"),
                                         ({"FAKE_MANIFEST": stale(400)}, True, "a plain one", "names and a re-parse left: one plain run"),
                                         ({"CHAIN": "now 11 0"}, True, "a plain one", "names at CHAIN_MAX: still one plain run"),
                                         ({"BUILDER": "abc"}, True, "builder_ref=abc", "names: a pinned builder carried"),
                                         ({"FAKE_RUNS": other(42, "queued")}, False, "run 42 is unfinished", "names, a run queued: none")):
            for path in (sent, tries):
                if os.path.exists(path):
                    os.remove(path)
            code, text, out = run_step(chain, "chain", tmp, {**base, "NAMES": "true", **env}, tmp)
            args = open(sent).read().split("\n") if os.path.exists(sent) else []
            ok = (code == 0 and bool(args) == sent_ok and (says in text or says in " ".join(args))
                  and (not args or ({"dry_run=false", "bake=pending", "card-sync.yml"} <= set(args)
                                    and not any(a.startswith("chain=") for a in args))))
            check(ok, f"chain: {what} -> {' '.join(args[3:]) or 'no dispatch'}" + ("" if ok else f"\n{text}\n{args}"))
        for fails, want, what in ((1, "now", "the dispatch failed once: tried again, dispatched"),
                                  (3, None, "the dispatch failed 3 times: a warning, none (the schedule picks it up)")):
            if os.path.exists(tries):
                os.remove(tries)
            code, text, out = run_step(chain, "chain", tmp, {**base, "FAKE_MANIFEST": stale(5), "FAKE_FAILS": str(fails)}, tmp)
            n = len(open(tries).read().splitlines()) if os.path.exists(tries) else 0
            ok = (code == 0 and out.get("dispatched") == want and n == min(fails + 1, 3)
                  and ("the next run was not dispatched" in text) == (want is None))
            check(ok, f"chain: {what} ({n} tries)" + ("" if ok else f"\n{text}"))


def guard_cases(flow: dict) -> None:
    """Guard events (started in the background, joined before Build): a guards commit's guard-events.json from the run of
    its Guarded-push (faked gh); a file naming another commit is passed over; a commit with none warns."""
    data = flow["jobs"]["data"]
    with tempfile.TemporaryDirectory() as tmp:
        work, bare = origin(tmp)
        base = git(work, "rev-parse", "HEAD")
        push = commit(work, {"Cards/One.psd": "psd 2"}, "a card", "bob")
        g = commit(work, {"Cards/One.png": "png 2"}, f"Card guards: 1 PNG re-exported (push {push[:8]})\n\nCards/One.png: made\n\n"
                   f"Guarded-push: {push}", "AutoCroissant")
        lost = commit(work, {"Cards/One.png": "png 3"}, "Card guards: 1 PNG recompressed (push 00000000)\n\nGuarded-push: " + "0" * 40,
                      "AutoCroissant")
        commit(work, {"Cards/One.png": "png 4"}, "Card guards: by hand", "bob")                  # a person's: not looked up
        git(work, "push", "-q", "origin", "main")
        ws = checkout(tmp, bare)
        write(os.path.join(ws, "carddata/db/manifest.json"), json.dumps({"card_commit": base}))
        arts = os.path.join(tmp, "arts")
        for name, doc in (("1", {"commit": "f" * 40, "events": [{"kind": "guard-png", "card": "Other"}]}),
                          ("2", {"commit": g, "push": push, "events": [{"kind": "guard-png", "card": "One"}]})):
            write(os.path.join(arts, name, "guard-events.json"), json.dumps(doc))
            subprocess.run(["zip", "-q", "-j", os.path.join(arts, f"{name}.zip"), os.path.join(arts, name, "guard-events.json")], check=True)
        fake = os.path.join(tmp, "bin")
        write(os.path.join(fake, "gh"), "#!/bin/bash\n"
              f'case "$2" in\n'
              f'  *runs?head_sha={push}*) printf "11\\n12\\n" ;;\n'
              '  */runs/11/artifacts*) echo 1 ;;\n'
              '  */runs/12/artifacts*) echo 2 ;;\n'
              f'  */artifacts/*/zip) cat "{arts}/$(basename "$(dirname "$2")").zip" ;;\n'
              'esac\n')
        os.chmod(os.path.join(fake, "gh"), 0o755)
        env = {"PATH": f"{fake}:{os.environ['PATH']}", "GH_TOKEN": "x", "GIT_NO_LAZY_FETCH": "1"}
        os.makedirs(os.path.join(tmp, "runner"), exist_ok=True)
        start = step(data, "Guard events start")                          # in the background, joined by Guard events
        code, text, _ = run_step(data, start["name"], ws, {**env, "EVENTS_SH": start["env"]["EVENTS_SH"]}, tmp)
        if code == 0:
            code, text, _ = run_step(data, "Guard events", ws, env, tmp)
        got = json.load(open(os.path.join(tmp, "runner", "guard-events.json")))
        check(code == 0 and got == [{"commit": g, "push": push, "events": [{"kind": "guard-png", "card": "One"}]}]
              and f"no guard events for the guards commit {lost[:8]}" in text and text.count("no guard events") == 1,
              "guard events: found by the guarded push, the other commit's passed over, a missing one warned" + ("" if code == 0 else f"\n{text}"))


def as_functions(fake: str, *names: str) -> dict:
    """The fake gh (and names) as exported bash functions: a look costs no process."""
    out = {}
    for name in ("gh", *names):
        body = open(os.path.join(fake, name)).read().split("\n", 1)[1]
        out[f"BASH_FUNC_{name}%%"] = "() {\n" + (re.sub(r"\bexit\b", "return", body).strip() or ":") + "\n}"
    return out


def lane_cases(flow: dict) -> None:
    """One main lane per guarded push (P-2): the jobs' ifs; Guards' fixes on faked guards runs; card-guards.yml's side
    (the step names Card sync reads, Plan's fixes, Follow up's dispatch with fixes, landed or not)."""
    jobs = flow["jobs"]
    timer, main = jobs["timer"], jobs["main"]
    mark = step(timer, "guards")
    t = lambda other="", guards="": {"result": "success", "outputs": {"other": other, "guards": guards}}  # noqa: E731
    ctx = lambda e, inputs=None, job="", **needs: {  # noqa: E731
        "github": {"event_name": e, "job": job, "run_attempt": "1"}, "inputs": inputs or {}, "needs": needs, "steps": {},
        "functions": {"cancelled": lambda: False}}
    want = [(("push", None, {"result": "skipped", "outputs": {}}), True), (("schedule", None, t(guards="51")), False),
            (("schedule", None, t()), True),
            (("workflow_dispatch", {"chain": "now 1 0"}, t(guards="51")), False),
            (("workflow_dispatch", {"bake": "pending"}, {"result": "skipped", "outputs": {}}), True)]
    got = [bool(evaluate(main["if"], ctx(e, i, timer=n))) for (e, i, n), _ in want]
    check(got == [w for _, w in want], f"main: skipped while any guards' fixes are to land (the schedule's and a chain's); "
          f"a push's goes (it waits in itself), the guards' own dispatch goes ({got})")
    got = [bool(evaluate(mark["if"], ctx(e, job=j))) for e, j in (("push", "timer"), ("schedule", "timer"),
                                                                  ("workflow_dispatch", "timer"), ("push", "main"),
                                                                  ("schedule", "main"), ("workflow_dispatch", "main"),
                                                                  ("push", "data"), ("workflow_dispatch", "data"))]
    got += [bool(evaluate(mark["if"], ctx("workflow_dispatch", {"guards": "77"}, job=j))) for j in ("main", "data", "after")]
    check(got == [False, True, True, True, False, False, False, False, True, True, False] and step(main, "guards") is mark
          and step(jobs["data"], "guards") is mark
          and timer["outputs"]["guards"] == "${{ steps.guards.outputs.run }}" and step(main, "gate")["if"] == "${{ !steps.guards.outputs.run }}",
          f"Guards' fixes: a push's in its main lane after the setup (one held skips the Gate on), the schedule's and a chain's "
          f"in the timer, a follow-up's in both lanes after the setup ({got})")

    guards = load(GUARDS)
    check(any(s.get("name") == mark["env"]["FIXES"] and s.get("if") == "always() && steps.plan.outputs.fixes == 'true'" for s in guards["jobs"]["check"]["steps"])
          and step(guards["jobs"]["check"], "follow").get("name") == mark["env"]["FOLLOW"]
          and step(guards["jobs"]["check"], mark["env"]["LANDED"]).get("if") == "always()"
          and step(guards["jobs"]["check"], "follow")["env"].get("FIXES") == "${{ steps.plan.outputs.fixes }}"
          and [s.get("name") for s in guards["jobs"]["check"]["steps"]].index(mark["env"]["LANDED"])
          < [s.get("name") for s in guards["jobs"]["check"]["steps"]].index(mark["env"]["FOLLOW"])
          and step(guards["jobs"]["check"], mark["env"]["KEPT"]).get("if") == "always() && steps.plan.outputs.kept == 'true'"
          and [s.get("name") for s in guards["jobs"]["check"]["steps"]].index(mark["env"]["KEPT"])
          < [s.get("name") for s in guards["jobs"]["check"]["steps"]].index(mark["env"]["DECIDED"]),
          "card-guards.yml: the check job's marks (Pictures kept before Decided) and its Follow up (after Landed) carry the names Card sync reads")

    with tempfile.TemporaryDirectory() as tmp:
        fake = os.path.join(tmp, "bin")
        calls = os.path.join(tmp, "calls")
        write(os.path.join(fake, "gh"), "#!/bin/bash\n"
              f'echo "$*" >> "{calls}"\n'
              'q=""; prev=""; path=""; for a in "$@"; do [ "$prev" = --jq ] && q=$a; case $a in repos/*) path=$a;; esac; prev=$a; done\n'
              'if [ "$1" = workflow ]; then n=$(grep -c "^workflow run" "' + calls + '"); [ "$n" -gt "${FAKE_FAILS:-0}" ]; exit; fi\n'
              '[ -n "$FAKE_FAIL" ] && exit 1\n'
              'case $path in\n'
              '  */card-guards.yml/runs*) jq -r "$q" <<< "$FAKE_GUARDS" ;;\n'
              '  */jobs) [[ $path =~ /runs/([0-9]+)/jobs ]]; jq -r "$q" "$FAKE_JOBS/${BASH_REMATCH[1]}.json" ;;\n'
              '  */dispatches) printf %s "$FAKE_DISPATCH" ;;\n'
              'esac\n')
        write(os.path.join(fake, "curl"), r'''#!/bin/bash
o=""; prev=""; for a in "$@"; do [ "$prev" = -o ] && o=$a; prev=$a; done
n=$(grep -c "^curl" "CALLS" || true) f="$FAKE_JOBS/job-${a##*/}.json" hit=""
[ "$n" -lt "${FAKE_LOOKS:-1000}" ] || f=$f.later
tag="\"${FAKE_CHURN:+$n}${f##*.}\""
while IFS= read -r h; do [ "$h" != "If-None-Match: $tag" ] || hit=1; done
if [ -n "$hit" ]; then code=304; else code=200; cp "$f" "$o"; fi
echo "curl $code ${a##*/}" >> "CALLS"
printf '%s,%s,%s' "$code" "$FAKE_USED" "$tag"
'''.replace("CALLS", calls))      # GET actions/jobs/<id>: job-<id>.json (.later from look FAKE_LOOKS on); its ETag: a 304
        write(os.path.join(fake, "sleep"), f'#!/bin/bash\necho "$1" >> "{calls}.naps"; SECONDS=$((SECONDS + $1))\n')  # a function: the clock moves
        for name in ("gh", "curl", "sleep"):
            os.chmod(os.path.join(fake, name), 0o755)
        os.makedirs(os.path.join(tmp, "runner"), exist_ok=True)
        jobs_dir = os.path.join(tmp, "jobs")
        st = lambda name, conclusion: {"name": name, "status": "completed" if conclusion else "in_progress", "conclusion": conclusion}  # noqa: E731
        check_job = lambda fixes, kept=False: {"name": "check", "status": "completed", "steps": [  # noqa: E731
            st("Plan for the post job", "success"), st("Fixes to land", "success" if fixes else "skipped"),
            st("Pictures kept", "success" if kept else "skipped")]}
        for rid, doc in ((51, [check_job(True), {"name": "post", "status": "waiting"}]),                    # in its window
                         (52, [check_job(True), {"name": "post", "status": "in_progress", "steps": [st("Land", None)]}]),
                         (53, [check_job(False), {"name": "post", "status": "waiting"}]),                   # no writes
                         (54, [check_job(True), {"name": "post", "status": "completed", "steps": [st("Land", "success"), st("Follow up", "success")]}]),
                         (55, [check_job(True), {"name": "post", "status": "completed", "steps": [st("Land", "failure"), st("Follow up", "failure")]}]),
                         (56, [check_job(True), {"name": "post", "status": "completed", "conclusion": "cancelled", "steps": []}]),
                         (57, [{"id": 570, "name": "check", "status": "in_progress", "steps": [st("Plan for the post job", None)]}]),  # still checking
                         (59, [check_job(True, True), {"name": "post", "status": "waiting"}])):                # every picture kept
            write(os.path.join(jobs_dir, f"{rid}.json"), json.dumps({"jobs": doc}))
        write(os.path.join(jobs_dir, "job-570.json"), json.dumps(json.load(open(os.path.join(jobs_dir, "57.json")))["jobs"][0]))
        stamp = lambda minutes: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - minutes * 60))  # noqa: E731
        run = lambda rid, status, minutes=31: {"id": rid, "status": status, "created_at": stamp(minutes)}  # noqa: E731
        sha = "c" * 40
        cases = [  # (SHA, guards runs, the run held by, what)
            (sha, [run(51, "in_progress")], "51", "the push's guards waiting to land fixes: skipped"),
            (sha, [run(59, "in_progress")], "", "the push's guards' fixes keep every card picture: goes, the save alone"),
            ("", [run(59, "in_progress")], "59", "the schedule: an unfinished guards run whose fixes keep the pictures: skipped"),
            (sha, [run(52, "in_progress")], "52", "the push's guards landing: skipped"),
            (sha, [run(53, "in_progress")], "", "the push's guards with nothing to land (no writes): goes"),
            (sha, [run(54, "completed")], "54", "the push's guards done, Follow up started Card sync: skipped"),
            (sha, [run(55, "completed")], "", "the push's guards failed to start Card sync: goes (no bake lost)"),
            (sha, [run(56, "completed")], "", "the push's guards cancelled before Follow up: goes"),
            (sha, [], "", "no guards run for the push (CARD_GUARDS off): goes"),
            (sha, [run(57, "in_progress")], "", "the push's guards still checking: waits for the check (then, never done: goes)"),
            ("", [run(54, "completed"), run(51, "in_progress")], "51", "the schedule: an unfinished guards run with fixes: skipped"),
            ("", [run(54, "completed")], "", "the schedule: finished guards runs are passed over: goes"),
            ("", [run(51, "in_progress", 150)], "", "the schedule: a guards run over two hours old is passed over: goes"),
        ]
        env = {}

        def lane(runs, sha_=sha, **extra) -> tuple:
            for f in (calls, calls + ".naps"):
                os.remove(f) if os.path.exists(f) else None
            env_ = {"PATH": f"{fake}:{os.environ['PATH']}", "GH_TOKEN": "x", "SHA": sha_, "FAKE_JOBS": jobs_dir,
                    "FAKE_GUARDS": json.dumps({"workflow_runs": runs}), "GITHUB_SERVER_URL": "https://github.com",
                    "GITHUB_API_URL": "https://api.github.com", **{k: mark["env"][k] for k in ("FIXES", "DECIDED", "FOLLOW", "KEPT")}, **extra}
            code_, text_, out_ = run_step(timer, "guards", tmp, {**env_, **as_functions(fake, "sleep", "curl")}, tmp)
            naps_ = open(calls + ".naps").read().split() if os.path.exists(calls + ".naps") else []
            return env_, code_, text_, out_, open(calls).read() if os.path.exists(calls) else "", naps_

        for want_sha, runs, want, what in cases:
            env, code, text, out, asked, naps = lane(runs, want_sha)
            ok = code == 0 and out.get("run", "") == want and ((f"head_sha={want_sha}" in asked) == bool(want_sha))
            ok = ok and (out.get("kept") == "59") == (59 in [r["id"] for r in runs] and bool(want_sha))     # kept: a push's alone
            waits = any(r["id"] == 57 for r in runs)
            ok = ok and (asked.count("curl 304 570") > 50 and naps[:1] == ["1"] and naps[-1:] == ["3"]) == waits   # 1 s looks, 3 s after 2 minutes
            ok = ok and (asked.count("/jobs") == 1 or waits or not want_sha or not runs)      # one jobs read: past Decided, the hold from it
            check(ok, f"Guards' fixes: {what} -> {out.get('run') or 'none'}" + ("" if ok else f"\n{text}\n{asked}"))
        check_ = {"id": 580, "name": "check", "status": "in_progress", "steps": [st("Fixes to land", "success"), st("Decided", None)]}
        write(os.path.join(jobs_dir, "58.json"), json.dumps({"jobs": [check_, {"name": "checks", "status": "in_progress", "steps": [st("Decided", "success")]}]}))
        write(os.path.join(jobs_dir, "job-580.json"), json.dumps(check_))
        write(os.path.join(jobs_dir, "job-580.json.later"), json.dumps({**check_, "steps": [st("Fixes to land", "success"), st("Decided", "success")]}))
        for extra, naps_want, n304, what in (({"FAKE_LOOKS": "3"}, ["1"] * 4, 2, "Decided at the 4th look, 304s before it"),
                                             ({"FAKE_LOOKS": "17", "FAKE_CHURN": "1"}, ["1"] * 15 + ["3"] * 3, 0, "15 changed reads in a row: 3 s looks")):
            _, code, text, out, asked, naps = lane([run(58, "in_progress")], FAKE_USED="7", **extra)
            ok = code == 0 and out.get("run") == "58" and naps == naps_want and asked.count("curl 304") == n304 and asked.count("/jobs") == 1
            ok = ok and f"Check job: {len(naps)} looks, {len(naps) - n304} changed; rate limit used 7 -> 7" in text
            check(ok, f"Guards' fixes: the check job alone by conditional reads, 1 s apart (another job's Decided is not it): {what}"
                  + ("" if ok else f"\n{text}\n{asked}\n{naps}"))
        kept_ = {"id": 600, "name": "check", "status": "in_progress", "steps": [st("Fixes to land", "success"), st("Decided", None)]}
        write(os.path.join(jobs_dir, "60.json"), json.dumps({"jobs": [kept_]}))
        write(os.path.join(jobs_dir, "job-600.json"), json.dumps(kept_))
        write(os.path.join(jobs_dir, "job-600.json.later"), json.dumps({**kept_, "steps": [
            st("Fixes to land", "success"), st("Pictures kept", "success"), st("Decided", "success")]}))
        _, code, text, out, asked, naps = lane([run(60, "in_progress")], FAKE_USED="7", FAKE_LOOKS="2")
        check(code == 0 and out.get("kept") == "60" and "run" not in out and asked.count("/jobs") == 1,
              "Guards' fixes: Pictures kept read with Decided by the conditional reads -> the save alone" + ("" if code == 0 else f"\n{text}"))
        # A push's early save (Push save start's watcher saw this run's data commit: names/mine): once its save is done,
        # the save alone on main between two looks, then the lane stops; a save still running never pauses the looks;
        # main moved: dropped, the warning naming who saves it
        write(os.path.join(fake, "sleep"), f'#!/bin/bash\necho "$1" >> "{calls}.naps"; SECONDS=$((SECONDS + ${{1%.*}}))\n')
        for i, (what, done, moved, rid, said) in enumerate((
                ("the save done: on main first, the lane stops", True, False, 58, "the save went first"),
                ("the save still running: the looks go on, nothing early", False, False, 58, "this run's main lane is skipped"),
                ("main moved: dropped, the guards' run saves it", True, True, 58, "the Card sync run the guards start saves it"),
                ("main moved, every picture kept: dropped, this lane saves it", True, True, 60, "this lane saves it as ever"))):
            case = os.path.join(tmp, f"early{i}")
            work, bare = origin(case)
            ws = checkout(case, bare)
            head = git(ws, "rev-parse", "HEAD")
            runner = os.path.join(case, "runner")
            for path, text in (("names/mine", ""), ("history.code", "0\n"), ("save/at", head + "\n"), ("save/code", "0\n")):
                if done or path != "save/code":
                    write(os.path.join(runner, path), text)
            write(os.path.join(ws, "TTS/Impossibility Simulator.json"), '{"saved": 1}')
            if moved:
                commit(work, {"Cards/One.png": "png 2"}, "another push")
                git(work, "push", "-q", "origin", "main")
            was = git(bare, "rev-parse", "main")
            for f in (calls, calls + ".naps"):
                os.remove(f) if os.path.exists(f) else None
            e = {"PATH": f"{fake}:{os.environ['PATH']}", "GH_TOKEN": "x", "SHA": sha, "FAKE_JOBS": jobs_dir, "FAKE_USED": "7",
                 "FAKE_LOOKS": "2", "FAKE_GUARDS": json.dumps({"workflow_runs": [run(rid, "in_progress")]}),
                 "GITHUB_SERVER_URL": "https://github.com", "GITHUB_API_URL": "https://api.github.com",
                 **{k: mark["env"][k] for k in ("FIXES", "DECIDED", "FOLLOW", "KEPT")}}
            code, text, out = run_step(main, "guards", ws, {**e, **as_functions(fake, "sleep", "curl")}, case)
            naps = open(calls + ".naps").read().split() if os.path.exists(calls + ".naps") else []
            top = git(bare, "rev-parse", "main")
            early = top != was and git(bare, "log", "-1", "--format=%an %P %s", top) == f"AutoCroissant {head} Card sync: TTS save updated" \
                and git(bare, "show", f"{top}:TTS/Impossibility Simulator.json") == '{"saved": 1}' and git(ws, "rev-parse", "HEAD") == top
            ok = code == 0 and said in text and early == (done and not moved) and (top == was) == (not early)
            ok = ok and out.get("run" if rid == 58 else "kept") == str(rid) and text.count("::warning::") == moved
            ok = ok and (naps == ["1", "1"] if done else naps == ["0.05"] * 60)       # 3 looks; never a wait in between
            check(ok, f"Guards' fixes, a push's early save: {what}" + ("" if ok else f"\n{text}\n{naps}"))
        write(os.path.join(fake, "sleep"), f'#!/bin/bash\necho "$1" >> "{calls}.naps"; SECONDS=$((SECONDS + $1))\n')
        os.remove(calls + ".naps")
        code, text, out = run_step(timer, "guards", tmp, {**env, "FAKE_FAIL": "1"}, tmp)
        check(code == 0 and "run" not in out and "were not read" in text, "Guards' fixes: runs not read -> none (the main lane goes on)")

        # A follow-up's wait: its guards run's check job at Landed, or ended; never another job's step; holds nothing
        job_ = lambda status, *steps_, name="check": {"name": name, "status": status, "steps": [st(n, c) for n, c in steps_]}  # noqa: E731
        for rid, doc in ((61, [job_("in_progress", ("Land", "success"), ("Landed", None))]),
                         (62, [job_("completed", ("Land", "cancelled"))]),
                         (63, [job_("in_progress", ("Land", None))]),
                         (64, [job_("in_progress", ("Landed", None), name="post"), job_("in_progress", ("Land", None))])):
            write(os.path.join(jobs_dir, f"{rid}.json"), json.dumps({"jobs": doc}))
        for rid, seconds, ends, what in ((61, "", True, "its check job at Landed (Land and the uploads done)"),
                                         (62, "", True, "its check job ended before Landed"),
                                         (63, "3525", False, "Land still running: 15 s looks, then the 60-minute cap"),
                                         (64, "3525", False, "another job's Landed: not it")):
            if os.path.exists(calls):
                os.remove(calls)
            env = {"PATH": f"{fake}:{os.environ['PATH']}", "GH_TOKEN": "x", "SHA": "", "RUN": str(rid), "FAKE_JOBS": jobs_dir,
                   "GITHUB_SERVER_URL": "https://github.com", "LANDED": mark["env"]["LANDED"],
                   **({"SECONDS": seconds} if seconds else {})}
            write(os.path.join(fake, "sleep"), f'#!/bin/bash\necho "$1" >> "{calls}.naps"; SECONDS=$((SECONDS + $1))\n')  # a function: the clock moves
            code, text, out = run_step(timer, "guards", tmp, {**env, **as_functions(fake, "sleep")}, tmp)
            asked = open(calls).read() if os.path.exists(calls) else ""
            naps = open(calls + ".naps").read().split() if os.path.exists(calls + ".naps") else []
            os.remove(calls + ".naps") if naps else None
            ok = code == 0 and "run" not in out and asked.count(f"/runs/{rid}/jobs") >= 1 and "card-guards.yml/runs" not in asked
            ok = ok and (naps == [] if ends else (naps == ["15"] * 5 and "not past Land in 60 minutes" in text))
            check(ok, f"Guards' fixes, a follow-up: {what} -> goes on" + ("" if ok else f"\n{text}\n{asked}\n{naps}"))
        write(os.path.join(fake, "sleep"), "#!/bin/bash\n")
        gnames = [s.get("name") for s in guards["jobs"]["check"]["steps"]]
        uploads = [s["with"]["name"] for s in guards["jobs"]["check"]["steps"][gnames.index("Land"):gnames.index("Landed")] if "with" in s]
        check(mark["env"]["RUN"] == "${{ inputs.guards }}" and uploads == ["guard-events", "guard-records"]
              and gnames.index("Normalise") < gnames.index("Land") < gnames.index("Landed") < gnames.index("Comment on the commit")
              and step(main, "Newest") is step(jobs["data"], "Newest") and step(main, "Newest")["if"] == "steps.guards.outcome != 'skipped' && !steps.guards.outputs.run",
              "Guards' fixes, a follow-up: the guards run from its input, its check job's Landed after Land and both uploads; "
              "Newest after any wait that held nothing")
        cap = re.fullmatch(r"\$\{\{ inputs\.guards && (\d+) \|\| (\d+) \}\}", str(jobs["data"].get("timeout")))
        check(bool(cap) and int(cap.group(1)) >= int(cap.group(2)) + int(mark["timeout-minutes"]) and int(cap.group(1)) == main["timeout"],
              f"Card data's timeout: a follow-up's ({cap and cap.group(1)}) covers the plain one ({cap and cap.group(2)}) plus the "
              f"guards' wait ({mark['timeout-minutes']}), as the main lane's ({main['timeout']})")

        # card-guards.yml: Plan's fixes and Follow up's dispatch
        gplan, follow = step(guards["jobs"]["check"], "plan"), step(guards["jobs"]["check"], "follow")
        out_dir = os.path.join(tmp, "guards")
        for event, mode, summ, want, what in (
                ("push", "on", {"told": 0, "writes": 2}, ("true", "true"), "a push with writes (on): fixes"),
                ("workflow_dispatch", "dry", {"told": 1, "writes": 2}, ("true", None), "a dry dispatch: told, no fixes"),
                ("push", "on", {"told": 1, "writes": 0}, ("true", None), "told only: no fixes"),
                ("workflow_dispatch", "on", {"told": 0, "writes": 2}, ("true", None), "a landing dispatch: no fixes (no push run waits)")):
            write(os.path.join(out_dir, "summary.json"), json.dumps({**summ, "card_errors": 0}))
            code, text, out = run_step(guards["jobs"]["check"], "plan", tmp, {"OUT": out_dir, "MODE": mode, "GITHUB_EVENT_NAME": event}, tmp)
            check(code == 0 and (out.get("land"), out.get("fixes")) == want and "kept" not in out,
                  f"guards Plan: {what} -> land={out.get('land')} fixes={out.get('fixes')}" + ("" if code == 0 else f"\n{text}"))
        for event, kept, want in (("push", True, "true"), ("push", False, None), ("workflow_dispatch", True, None)):
            write(os.path.join(out_dir, "summary.json"), json.dumps({"told": 0, "writes": 2, "card_errors": 0, "kept": kept}))
            code, text, out = run_step(guards["jobs"]["check"], "plan", tmp, {"OUT": out_dir, "MODE": "on", "GITHUB_EVENT_NAME": event}, tmp)
            check(code == 0 and out.get("kept") == want, f"guards Plan: a {event}'s fixes, every picture kept {kept} -> kept={out.get('kept')}")
        cond = lambda ran, fixes: bool(evaluate(follow["if"], {  # noqa: E731
            "steps": {"plan": {"outputs": {"fixes": fixes}}, "land": {"outputs": {"ran": ran}}}, "functions": {"cancelled": lambda: False}}))
        check([cond("true", ""), cond("", "true"), cond("", "")] == [True, True, False] and "fixes=true" in gplan["run"],
              "guards Follow up: after Land, or with fixes even when Land never ran")
        lane = lambda name, conclusion: {"name": name, "status": "completed" if conclusion else "queued", "conclusion": conclusion}  # noqa: E731
        for rid, doc in ((71, [lane("Card data", None), lane("Bake and save", None)]),
                         (72, [lane("Card data", "success"), lane("Bake and save", "cancelled")]),
                         (73, [lane("Card data", "cancelled"), lane("Bake and save", None)]),
                         (74, [lane("Card data", "success"), lane("Bake and save", "success"), lane("Card data after the bake", "cancelled")])):
            write(os.path.join(jobs_dir, f"{rid}.json"), json.dumps({"jobs": doc}))
        for env_, fails, want_runs, want_code, what in (
                ({"SHA": "a" * 40}, 0, 1, 0, "landed: Card sync started"),
                ({"FIXES": "true"}, 0, 1, 0, "fixes, nothing landed: Card sync still started (the push's main lane skipped)"),
                ({"FIXES": "true", "SHA": "a" * 40}, 2, 3, 0, "fixes: tried again, started on the third"),
                ({"FIXES": "true"}, 3, 3, 1, "fixes, never started: red, said"),
                ({"FIXES": "true", "SHA": "a" * 40, "EARLY": "true", "EARLY_RUN": "71"}, 0, 0, 0, "fixes, started first, lanes queued: none again"),
                ({"FIXES": "true", "SHA": "a" * 40, "EARLY": "true", "EARLY_RUN": "74"}, 0, 0, 0, "started first, only its after job replaced: none again"),
                ({"FIXES": "true", "SHA": "a" * 40, "EARLY": "true", "EARLY_RUN": "72"}, 0, 1, 0, "started first, its main lane replaced: one more"),
                ({"FIXES": "true", "EARLY": "true", "EARLY_RUN": "73"}, 0, 1, 0, "started first, its data lane replaced: one more"),
                ({"FIXES": "true", "EARLY": "true", "EARLY_RUN": ""}, 0, 1, 0, "started first, no run id: one more"),
                ({"FIXES": "true", "EARLY": "true", "EARLY_RUN": "71", "FAKE_FAIL": "1"}, 0, 1, 0, "started first, its jobs not read: one more"),
                ({}, 0, 0, 0, "nothing landed, no fixes: nothing started")):
            if os.path.exists(calls):
                os.remove(calls)
            write(os.path.join(out_dir, "report-landed.md"), "landed\n")
            e = {"PATH": f"{fake}:{os.environ['PATH']}", "GH_TOKEN": "x", "OUT": out_dir, "MODE": "on", "SHA": "", "ALREADY": "0",
                 "COMMENT": "7", "TOLD_BEFORE": "", "FIXES": "", "LAND_RAN": "", "FAKE_FAILS": str(fails), "GITHUB_RUN_ATTEMPT": "1",
                 "FAKE_JOBS": jobs_dir, **env_}
            code, text, out = run_step(guards["jobs"]["check"], "follow", tmp, e, tmp)
            asked = open(calls).read().splitlines() if os.path.exists(calls) else []
            starts_ = [a for a in asked if a.startswith("workflow run card-sync.yml") and "bake=pending" in a]
            ok = code == want_code and len(starts_) == want_runs and not any("PATCH" in a for a in asked)
            check(ok, f"guards Follow up: {what} ({len(starts_)} dispatches, no comment edit without Land)" + ("" if ok else f"\n{text}\n{asked}"))
        check_steps = guards["jobs"]["check"]["steps"]
        start, early = step(guards["jobs"]["check"], "Start Card sync"), step(guards["jobs"]["check"], "early")
        reply = json.dumps({"workflow_run_id": 4242, "run_url": "u", "html_url": "h"})
        post = ["api --method POST repos/o/cards/actions/workflows/card-sync.yml/dispatches -f ref=main -F return_run_details=true "
                "-f inputs[dry_run]=false -f inputs[bake]=pending -f inputs[guards]=77"]
        got, asked = [], []
        for answer, fail, started in ((reply, "", True), ("", "", True), (reply, "1", True), ("", "", False)):
            for f in ("out", "done", "pid", "log"):     # Start Card sync's POST in the background, Landed joins it
                if os.path.exists(os.path.join(tmp, "runner", f"early.{f}")):
                    os.remove(os.path.join(tmp, "runner", f"early.{f}"))
            if os.path.exists(calls):
                os.remove(calls)
            e = {"PATH": f"{fake}:{os.environ['PATH']}", "GITHUB_RUN_ID": "77", "GH_REPO": "o/cards", "FAKE_DISPATCH": answer,
                 "FAKE_FAIL": fail}
            first = run_step(guards["jobs"]["check"], "Start Card sync", tmp, e, tmp)[0] if started else None
            code, text, out = run_step(guards["jobs"]["check"], "early", tmp, e, tmp)
            got.append((first, code, out.get("started"), out.get("run"), "not started here" in text))
            asked.append(open(calls).read().splitlines() if os.path.exists(calls) else [])
        at = check_steps.index(start)
        check(got == [(0, 0, "true", "4242", False), (0, 0, "true", "", False), (0, 0, None, None, True), (None, 0, None, None, False)]
              and asked == [post, post, post, []]
              and [check_steps[i].get("name") for i in (at - 1, at + 1, at + 2)] == [mark["env"][k] for k in ("FIXES", "KEPT", "DECIDED")]
              and start["if"] == "${{ !cancelled() && steps.plan.outputs.fixes == 'true' && steps.plan.outputs.normalise <= 25 }}"
              and start.get("continue-on-error") == "true" and early["name"] == mark["env"]["LANDED"]
              and follow["env"]["EARLY"] == "${{ steps.early.outputs.started }}" and follow["env"]["EARLY_RUN"] == "${{ steps.early.outputs.run }}",
              f"guards Start Card sync: the check job's, right after Fixes to land (then Pictures kept, Decided) with fixes and 25 PSDs or fewer to convert, this run's id as guards, "
              f"in the background; Landed joins it: its run id by the API; failed or not started, Follow up starts it ({got})")


def _bakes(tmp: str) -> tuple:
    """A push of Card Edits.json, its data commit and (not on main yet: refs/next/main) its lane's bake; a fake gh answering from
    tmp/api, a sleep that moves the clock 5 s and runs tmp/api/then (the lane's push) at the 3rd nap."""
    work, bare = origin(tmp)
    before = git(work, "rev-parse", "HEAD")
    push = commit(work, {"site/Card Edits.json": '{"One": 1}'}, "Website edits: 1 change", "bob")
    git(work, "push", "-q", "origin", "main")
    m = commit(work, {"Cards/One.psd": "baked", "Cards/One.png": "baked", "site/Card Edits.json": "{}"}, "Card sync: 1 card baked, TTS save updated", "AutoCroissant")
    git(work, "push", "-q", "origin", "HEAD:refs/next/main")
    db = os.path.join(tmp, "db")
    os.makedirs(db)
    git(db, "init", "-q", "-b", "data")
    git(db, "remote", "add", "origin", bare)
    commit(db, {"db/manifest.json": json.dumps({"card_commit": push}), "db/bake-records.json": '{"merged": {"5": 50}}'},
           f"Card data: 1 edited (main {push[:8]})")
    git(db, "push", "-q", "origin", "data")
    api, fake = os.path.join(tmp, "api"), os.path.join(tmp, "bin")
    write(os.path.join(fake, "gh"), "#!/bin/bash\n"
          f'echo "$*" >> "{tmp}/calls"\n[ "$1" = api ] || exit 0\n'
          'q=.; prev=; p=; for a in "$@"; do [ "$prev" = --jq ] && q=$a; case $a in repos/*) p=${a#repos/*/*/actions/};; esac; prev=$a; done\n'
          f'case $p in artifacts/*/zip) cat "{api}/records.zip"; exit;; esac\n'
          f'jq -r "$q" "{api}/$(sed "s/&.*//; s,[/?],_,g" <<< "$p").json"\n')
    write(os.path.join(fake, "sleep"), "#!/bin/bash\n"
          f'echo nap >> "{tmp}/naps"; SECONDS=$((SECONDS + 5))\n[ "$(grep -c . "{tmp}/naps")" != 3 ] || bash "{api}/then"\n')
    for name in ("gh", "sleep"):
        os.chmod(os.path.join(fake, name), 0o755)
    write(os.path.join(api, "then"), ":\n")
    os.makedirs(os.path.join(tmp, "runner"))
    return work, bare, before, push, m, api, fake


def _answers(api: str, **files) -> None:
    for name, doc in files.items():
        write(os.path.join(api, {"others": "workflows_card-sync.yml_runs_per_page=10", "own": "runs_9_jobs", "up": "runs_9_artifacts_name=bake-records",
                                 "bakes": "artifacts_name=bake-records", "guards": "artifacts_name=guard-records", "site": "workflows_site.yml_runs_event=push",
                                 "waiting": "workflows_site.yml_runs_branch=main", "check": "workflows_card-guards.yml_runs_event=push"}.get(name, name) + ".json"),
              json.dumps(doc))


def _lane(done: bool, status: str = "in_progress") -> dict:
    return {"jobs": [{"name": LANE, "status": status, "steps": [{"name": "Commit main", "status": "completed" if done else "in_progress"}]}]}


def bake_round_cases(flow: dict) -> None:
    """The data job's second round on a website edit's push: Bake wait's looks, then Build and Commit data by their scripts;
    and Site build (its data taken by the push's own site run or not)."""
    data = flow["jobs"]["data"]
    others = {"workflow_runs": [{"id": 9, "status": "in_progress", "display_title": "Website edits: 1 change"}]}
    queued = {"workflow_runs": [*others["workflow_runs"], {"id": 10, "status": "queued", "display_title": "Card sync"}]}
    for what, lane, listed, arrives, stop, asks in (
            ("the lane's bake on main 3 looks later, its records merged", False, others, "bake", "", True),
            ("the lane past Commit main with no bake", True, others, "", "the lane baked none", True),
            ("no bake in 60 s", False, others, "", "no bake in 60 s", True),
            ("another push between", False, others, "push", "another push came between", True),
            ("another Card sync run queued", False, queued, "bake", "another Card sync run is unfinished", True),
            ("a push without website edits", False, others, "bake", "", False)):
        with tempfile.TemporaryDirectory() as tmp:
            work, bare, before, push, m, api, fake = _bakes(tmp)
            ws, runner = checkout(tmp, bare), os.path.join(tmp, "runner")
            git(ws, "reset", "-q", "--hard", push)
            subprocess.run(["git", "clone", "-q", "--depth=1", "--branch", "data", f"file://{bare}", os.path.join(ws, "carddata")], check=True)
            os.makedirs(os.path.join(ws, "bot"))
            if arrives == "push":
                git(work, "reset", "-q", "--hard", push)
                commit(work, {"Cards/Two.psd": "psd"}, "a card", "bob")
                m = commit(work, {"Cards/One.psd": "baked"}, "Card sync: 1 card baked", "AutoCroissant")
                git(work, "push", "-qf", "origin", "HEAD:refs/next/main")
            if arrives:
                write(os.path.join(api, "then"), f'git -C "{bare}" update-ref refs/heads/main refs/next/main\n')
            mine = {"id": 7, "expired": False, "workflow_run": {"id": 9, "head_repository_id": 1, "repository_id": 1}}
            _answers(api, others=listed, own=_lane(lane), up={"artifacts": [mine]}, bakes={"artifacts": [mine]}, guards={"artifacts": []},
                     site={"workflow_runs": [{"id": 77, "status": "in_progress"}]})
            with zipfile.ZipFile(os.path.join(api, "records.zip"), "w") as z:
                z.writestr("verdicts.json", '{"cards": {"One": {"ok": 1}}}')
                z.writestr("events.json", "[]")
            python = os.path.join(runner, "venv/bin/python")
            write(python, '#!/bin/bash\necho "$@" > "' + tmp + '/args"; while [ $# -gt 0 ]; do case $1 in --db) db=$2;; --head) head=$2;; '
                  '--message) message=$2;; esac; shift; done\necho "{\\"card_commit\\": \\"$head\\"}" > "$db/manifest.json"; '
                  'echo "Card data: 1 baked (main ${head:0:8})" > "$message"\n')
            os.chmod(python, 0o755)
            env = {"PATH": f"{fake}:{os.environ['PATH']}", "GITHUB_RUN_ID": "9", "GITHUB_SHA": push, "BEFORE": before if asks else push, "BUILT": push,
                   "LANE": LANE, "RECORDS": "true", "RECORDS_SH": step(data, "bake-wait")["env"]["RECORDS_SH"], **as_functions(fake, "sleep")}
            code, text, out = run_step(data, "bake-wait", ws, env, tmp)
            ok = code == 0 and (f"No second round: {stop}." in text) == bool(stop) and os.path.exists(os.path.join(tmp, "calls")) == asks
            if stop or not asks:
                ok = ok and "go" not in out and git(ws, "rev-parse", "HEAD") == push
            else:
                ok = ok and out == {"go": "true", "m": m, "main": m} and _read(os.path.join(runner, "site-push")) == "77"
                e = {"GITHUB_WORKSPACE": ws, "RECORDS": "true", "HEAD_SHA": m, "RUN_URL": "u"}
                code, more, _ = run_step(data, "bake-build", os.path.join(ws, "bot"), e, tmp)
                code2, more2, out = run_step(data, "bake-commit", os.path.join(ws, "carddata"), {}, tmp)
                args = _read(os.path.join(tmp, "args"))
                text += more + more2
                ok = ok and code == code2 == 0 and out == {"committed": "true"} and f"--own {m}" in args and "--verdicts" in args
                ok = ok and git(bare, "log", "--format=%s", "data").split("\n") == [f"Card data: 1 baked (main {m[:8]})", f"Card data: 1 edited (main {push[:8]})"]
                ok = ok and json.loads(git(bare, "show", "data:db/bake-records.json")) == {"merged": {"7": 9}}
            check(ok, f"Bake wait: {what}" + (" -> one more data commit" if out.get("committed") else " -> the after job's") + ("" if ok else f"\n{text}\n{out}"))
    with tempfile.TemporaryDirectory() as tmp:
        work, bare, before, push, m, api, fake = _bakes(tmp)
        ago = lambda s: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - s))  # noqa: E731
        site = lambda status, *steps_: {"jobs": [{"name": "build", "status": status, "steps": [  # noqa: E731
            {"name": n, "status": "completed" if c else "in_progress", "conclusion": c, "started_at": ago(s)} for n, c, s in steps_]}]}
        waits = ("Follow-up build", None)
        write(os.path.join(tmp, "runner/site-start"), str(int(time.time())))
        for what, answer, want in (("its Follow-up build waits", site("in_progress", (*waits, 5)), 0),
                                   ("its Follow-up build waits, 85 s after the bake", site("in_progress", (*waits, 120)), 1),
                                   ("its second round went", site("in_progress", ("Follow-up build", "success", 60), ("Follow-up upload", None, 1)), 0),
                                   ("its Follow-up build gave up", site("in_progress", ("Follow-up build", "success", 9), ("Follow-up upload", "skipped", 9)), 1),
                                   ("ended", site("completed"), 1)):
            _answers(api, runs_77_jobs=answer)
            write(os.path.join(tmp, "runner/site-push"), "77")
            os.remove(os.path.join(tmp, "calls")) if os.path.exists(os.path.join(tmp, "calls")) else None
            bake = m if "85 s" not in what else git(work, "commit-tree", f"{m}^{{tree}}", "-p", push, "-m", "b", env={"GIT_COMMITTER_DATE": ago(85)})
            code, text, _ = run_step(data, "Bake site build", work, {"PATH": f"{fake}:{os.environ['PATH']}", "GITHUB_RUN_ID": "9", "BAKE": bake}, tmp)
            asked = _read(os.path.join(tmp, "calls"))
            ok = code == 0 and asked.count("workflow run site.yml") == want
            check(ok, f"Site build, a bake's data, the push's site run: {what} -> {'dispatched' if want else 'it builds this data'}" + ("" if ok else f"\n{text}\n{asked}"))
        got = []
        for job, after_, steps_ in (("after", m, [(*waits, 5)]), ("after", m, [("Images start", "success", 9)]), ("after", "", [(*waits, 5)])):
            _answers(api, runs_77_jobs=site("in_progress", *steps_), site={"workflow_runs": [{"id": 77, "status": "in_progress"}]})
            for f in ("runner/site-push", "runner/site-start", "runner/card-checks-start", "calls"):
                os.remove(os.path.join(tmp, f)) if os.path.exists(os.path.join(tmp, f)) else None
            run_step(data, "Site build start", work, {"PATH": f"{fake}:{os.environ['PATH']}", "GITHUB_RUN_ID": "9", "GITHUB_SHA": push, "GITHUB_EVENT_NAME": "push",
                                                      "GITHUB_JOB": job, "AFTER": after_, "GUARDS": ""}, tmp)
            _written(os.path.join(tmp, "runner/site-start")) and _written(os.path.join(tmp, "runner/card-checks-start"))
            got.append((_read(os.path.join(tmp, "runner/site-push")), _read(os.path.join(tmp, "calls")).count("workflow run site.yml")))
        check(got == [("77", 0), ("", 1), ("", 1)], f"Site build start, a push's after job: no early site build while the push's Follow-up build waits for its bake ({got})")


def site_round_cases(flow: dict) -> None:
    """site.yml's Follow-up build on a sandbox origin: the bake's data (the guards' landing's first), or over at once."""
    build = load(os.path.join(REPO, ".github/workflows/site.yml"))["jobs"]["build"]
    st = lambda name, conclusion="success": {"name": name, "status": "completed", "conclusion": conclusion}  # noqa: E731
    fixed = {"jobs": [{"name": "check", "status": "in_progress", "steps": [st("Fixes to land"), st("Start Card sync"), st("Decided")]}]}
    clean = {"jobs": [{"name": "check", "status": "completed", "steps": [st("Fixes to land", "skipped"), st("Decided"), st("Landed")]}]}
    ahead = {"id": 80, "status": "queued", "display_title": "another push"}
    early = {"id": 79, "status": "queued", "display_title": "Card browser (after 9 data)"}
    for what, edits, guards, lane, arrives, waiting, want in (
            ("the bake and its data 3 looks later (guards with nothing to land, an early build queued)", "true", clean, False, "bake", [early], "built"),
            ("the lane past Commit main with no bake", "true", None, True, "", [early], "The bake (none) has no data"),
            ("a newer site run waits", "true", None, False, "bake", [ahead], "A newer site run waits"),
            ("no website edit, no guards' fixes", "", clean, False, "bake", [], "no website edit: no second round"),
            ("guards' fixes with website edits: the landing's data, not the bake's", "true", fixed, True, "landing", [ahead], "built")):
        with tempfile.TemporaryDirectory() as tmp:
            work, bare, before, push, m, api, fake = _bakes(tmp)
            ws, db = checkout(tmp, bare), os.path.join(tmp, "db")
            git(ws, "reset", "-q", "--hard", push)
            subprocess.run(["git", "clone", "-q", "--depth=1", "--branch", "data", f"file://{bare}", os.path.join(ws, "carddata")], check=True)
            if arrives == "landing":
                git(work, "reset", "-q", "--hard", push)
                m = commit(work, {"Cards/One.png": "small"}, f"Card guards: 1 PNG recompressed\n\nGuarded-push: {push}", "AutoCroissant")
                git(work, "push", "-qf", "origin", "HEAD:refs/next/main")
            commit(db, {"db/manifest.json": json.dumps({"card_commit": m})}, f"Card data: 1 baked (main {m[:8]})")
            commit(db, {"db/card_checks.json": "{}"}, "Card checks")            # on top of it
            git(db, "push", "-q", "origin", "HEAD:refs/next/data")
            if arrives:
                write(os.path.join(api, "then"), f'git -C "{bare}" update-ref refs/heads/main refs/next/main; git -C "{bare}" update-ref refs/heads/data refs/next/data\n')
            _answers(api, own=_lane(lane), waiting={"workflow_runs": [{"id": 78, "status": "in_progress", "display_title": "x"}, *waiting]},
                     check={"workflow_runs": [{"id": 51}] if guards else []}, runs_51_jobs=guards or {})
            write(os.path.join(fake, "python"), '#!/bin/bash\necho "$*" >> "' + tmp + '/built"; mkdir -p site/dist; echo new > site/dist/build.txt\n')
            for name in ("curl", "tar"):
                write(os.path.join(fake, name), "#!/bin/bash\n")
            for name in ("python", "curl", "tar"):
                os.chmod(os.path.join(fake, name), 0o755)
            env = {"PATH": f"{fake}:{os.environ['PATH']}", "GITHUB_RUN_ID": "78", "GITHUB_SHA": push, "EDITS": edits, "SYNC": "9",
                   "SITE_URL": "u", **as_functions(fake, "sleep")}
            code, text, out = run_step(build, "build2", ws, env, tmp)
            built, naps = _read(os.path.join(tmp, "built")), _read(os.path.join(tmp, "naps")).count("nap")
            ok = code == 0 and (out.get("deploy") == "true") == ("site/build/build_site.py" in built) == (want == "built")
            ok = ok and (naps == 3 and git(ws, "rev-parse", "HEAD") == m and git(os.path.join(ws, "carddata"), "log", "-1", "--format=%s") == "Card checks"
                         if want == "built" else want in text and naps == 0)
            check(ok, f"site.yml's Follow-up build: {what} -> {'a second round' if out.get('deploy') else 'none, at once'}" + ("" if ok else f"\n{text}\n{naps} {built}"))
    env = step(build, "build2")["env"]
    check(env["EDITS"] == "${{ steps.early.outputs.edits }}" and env["SYNC"] == "${{ steps.early.outputs.after }}"
          and '[ "$f" != "site/Card Edits.json" ] || echo "edits=true"' in step(build, "early")["run"]
          and flow["jobs"]["main"]["name"] in step(build, "build2")["run"],
          "site.yml: Follow-up build reads Early build's edits and Card sync run, and that run's main lane by its name")


GROUPS = {"plans": plans, "timer": timer_cases, "gate": gate_cases, "history": history_cases, "build": build_cases,
          "tell": tell_cases, "fonts": fonts_cases, "bake": bake_cases, "main": main_cases, "save": save_cases,
          "records": records_cases, "guard": guard_cases, "chain": chain_cases, "lane": lane_cases, "pdf": pdf_start_cases,
          "names": names_cases, "bake round": bake_round_cases, "site round": site_round_cases}


def main():
    """Every group of cases, or the ones named (run_all.py runs them in parts)."""
    for tool in ("git", "bash", "jq"):
        if not shutil.which(tool):
            sys.exit(f"needs {tool}")
    groups = sys.argv[1:] or list(GROUPS)
    if set(groups) - set(GROUPS):
        sys.exit(f"groups: {' '.join(GROUPS)}")
    runner_git()
    runner_flock()
    flow = load()
    for g in groups:
        GROUPS[g](flow)
    print(f"{len(FAILED)} failed" if FAILED else "all passed")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
