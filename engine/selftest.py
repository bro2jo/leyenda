#!/usr/bin/env python3
"""THE UNKNEELING - the engine's self-test. Run from the repo root: python3 engine/selftest.py [--keep]

Read-only on the repo: the live state is only checked; every mutation runs on a scratch copy of engine/, saga/ and
real/ under a temporary directory (the engines find their root from their own file, so the copy's engine works on the
copy). It adapts to wherever the story stands: it takes the current chapter's next open slot as "today" (DARROW_TODAY),
the first due item, the first open thread and an armed rule from the live state, and skips the climax flow when a choice or micro is open, or the
live chapter has already passed it. It exercises the whole flow a session runs: the checks, the projections, the brief
in every mode, a day closed and its scene recorded, a climax recorded and its choice carried across a chapter open, the
answer and its Choice block, the vocabulary gate, a rule fired, a glimpse kept, and the works: a project opened, its
tale bound, a task reported, the pieces recorded (refused ahead of their task), the keepsake (the lesser one when the
project came late), the site built with the tale; the inbox (the ring's sleep filed, listed, confirmed, dismissed). Exit 1 on the first failure, with the output that failed.
"""
import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
FAILED = []
ENV = dict(os.environ)


def run(args, cwd, expect=0, quiet=True):
    r = subprocess.run([PY] + args, cwd=cwd, capture_output=True, text=True, env=ENV)
    out = (r.stdout + r.stderr).strip()
    ok = True if expect is None else (r.returncode == 0) if expect == 0 else (r.returncode != 0)
    if not ok:
        FAILED.append(f"$ {' '.join(args)}\n  expected exit {'0' if expect == 0 else 'non-zero'}, got {r.returncode}\n  {out[-1500:]}")
    return r.returncode, out


def check(cond, what, detail=""):
    print(("  ok   " if cond else "  FAIL ") + what)
    if not cond:
        FAILED.append(what + ("\n  " + detail if detail else ""))


def skip(what):
    print("  skip " + what)


def jload(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def page_of(path):
    """A built page's text, or "" when the build did not produce it (the check that reads it then fails, it never crashes)."""
    path = Path(path)
    return path.read_text(encoding="utf-8") if path.exists() else ""


def main():
    keep = "--keep" in sys.argv
    print("live repo")
    code, out = run(["engine/darrow.py", "check"], ROOT)
    check(code == 0 and out.endswith("all logs look clean"), "darrow.py check: all logs look clean", out[-400:])
    code, out = run(["engine/saga.py", "check"], ROOT)
    check(code == 0, "saga.py check passes", out[-600:])
    code, out = run(["engine/saga.py", "project", "--dry"], ROOT)
    check(code == 0 and "none" in out, "every projection is fresh against the records", out)
    live_plan = jload(ROOT / "saga/state/_gm/plan.json")
    live_stage = live_plan["position"].get("stage")
    modes = [(["--between", "--with", "hollis-garrow"], 30000), (["--chapter"], 24000)]
    if live_stage == "scene" and any(s.get("status") in ("planned", "next") for s in live_plan["chapter"].get("slots", [])):
        modes.insert(0, ([], 36000))
    if live_stage in ("scene", "climax"):
        # 42,000 (40,000 until 11/17): a Book's transition folds into its chapter's climax, so that brief carries it too
        modes.append((["--climax"], 42000))
    for mode, budget in modes:
        code, out = run(["engine/saga.py", "brief"] + mode + ["--size"], ROOT)
        marker = "== TEMPLATE" if mode == ["--chapter"] else "== RECORD"
        check(code == 0 and marker in out and len(out) <= budget, f"brief {' '.join(mode) or '(next slot)'} prints within {budget:,} chars (got {len(out):,})", out[-300:])
        if mode == ["--climax"]:
            check("use DC" in out or "roll sets DC" in out or "odds: the DCs are set once" in out, "brief --climax prints the dice odds for the tier (or says the tier is not frozen yet)", out[-400:])
    code, out = run(["engine/saga.py", "now"], ROOT)
    check(code == 0 and len(out.splitlines()) <= 30, "now stays within 30 lines", out[-200:])
    # the dice's odds: the same rule as the die, exactly (deterministic: no die is cast)
    code, out = run(["engine/darrow.py", "odds", "--bonus", "4", "--dc", "13", "--json"], ROOT)
    try:
        o = json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        o = None
    # the live sheet may add its own (Ember Blazing: +1 to every check): the die's rule is checked at the total odds reports
    total = (o or {}).get("mods")
    code2, brute = run(["-c", "import sys; sys.path.insert(0, 'engine'); import darrow; "
                        f"ns = [darrow.check_result(n, n + {total!r}, 13) for n in range(1, 21)]; "
                        "print(sum(r in ('SUCCESS', 'CRITICAL SUCCESS') for r in ns) / 20, sum(r.startswith('PARTIAL') for r in ns) / 20)"], ROOT)
    bs, bp = (brute.split() + ["0", "0"])[:2]
    row = (o or {}).get("rows", {}).get("13") or {}
    check(code == 0 and code2 == 0 and row and "+4 bonus" in (o or {}).get("mods_text", "") and abs(row["success"] - float(bs)) < 1e-6 and abs(row["partial"] - float(bp)) < 1e-6 and abs(sum(row.values()) - 1) < 1e-6,
          "odds match the die's own rule and sum to one", out[-300:] + " | " + brute[-200:])
    code, out = run(["engine/darrow.py", "odds", "--stat", "resolve", "--prof", "--target", "0.8", "--json"], ROOT)
    tdc = ((json.loads(out.strip().splitlines()[-1]) if code == 0 and out.strip() else {}) or {}).get("target_dc")
    check(code == 0 and isinstance(tdc, int) and 5 <= tdc <= 30, "odds --target names a DC", out[-200:])

    tmp = Path(tempfile.mkdtemp(prefix="unkneeling-selftest-"))
    try:
        for d in ("engine", "saga", "real"):
            shutil.copytree(ROOT / d, tmp / d, ignore=shutil.ignore_patterns("__pycache__", "*.tmp"))
        (tmp / "docs").mkdir()
        print(f"scratch copy at {tmp}")
        # the scenes below put Darrow at Saint Ysolde's: the map's road goes there with him, as a session extends it
        places = jload(tmp / "saga/state/places.json")
        places["route"] = places.get("route", []) + ["saint-ysoldes"]
        (tmp / "saga/state/places.json").write_text(json.dumps(places, indent=2, ensure_ascii=False) + "\n")
        saga, darrow = ["engine/saga.py"], ["engine/darrow.py"]
        plan = jload(tmp / "saga/state/_gm/plan.json")
        pos = plan["position"]
        ch, next_scene = int(pos["chapter"]), int(pos["next_scene"])
        chapter = tmp / jload(tmp / "saga/state/world.json")["chapter_file"]
        slots = plan["chapter"].get("slots", [])
        open_slots = [s for s in slots if s.get("day") and s.get("kind") != "interlude" and s.get("status") in ("planned", "next")]
        key = f"ch{ch:02d}:s{next_scene}"

        # the vocabulary gate
        day0 = (open_slots[0]["day"] if open_slots else dt.date.today().isoformat())
        code, out = run(darrow + ["set", "daily", day0, "knee_session=skipped"], tmp, expect=1)
        check("refused" in out, "set daily refuses a code outside the vocabulary, writing nothing")
        code, out = run(darrow + ["ex", "add", json.dumps([{"date": day0, "session": "Upper B", "block": "push", "exercise": "x"}])], tmp, expect=1)
        check("refused" in out, "ex add refuses a misspelt session")

        # sleep: minutes only, the night's and the week's awards, the morning check that needs it, the Art it feeds, and
        # the Arts' tiers. A week far ahead of the logs is written, read and taken out again, so nothing later sees it.
        code, out = run(darrow + ["set", "daily", day0, "sleep_min=7.5"], tmp, expect=1)
        check("refused" in out and "minutes" in out, "set daily refuses a night given in hours, writing nothing")
        rules_t, cfg_t = jload(tmp / "engine/rules.json"), jload(tmp / "real/config.json")
        night, week_t = cfg_t["sleep_targets"]["min_per_night"], cfg_t["sleep_targets"]["min_per_week"]
        near_min = int(-(-night * rules_t["daily"]["sleep_near"]["threshold"] // 1))  # the fewest minutes that still count
        sun = dt.date(2031, 1, 5)
        counsel = lambda: next((a for a in jload(tmp / "saga/state/darrow.json")["arts"] if a["id"] == "morning_counsel"), {})
        nights0 = counsel().get("practice", 0)  # the live log's own nights at the line: the six below are counted on top of them
        mins = [night, near_min, near_min - 1, week_t - 4 * night - 2 * near_min + 1, night, night, night]  # one long night covers the short one
        for i, m in enumerate(mins):
            run(darrow + ["set", "daily", (sun + dt.timedelta(i)).isoformat(), "am_swelling=0", f"sleep_min={m}"], tmp)
        run(darrow + ["set", "daily", (sun + dt.timedelta(7)).isoformat(), "am_swelling=0"], tmp)  # a grade with no minutes
        ENV["DARROW_TODAY"] = (sun + dt.timedelta(7)).isoformat()
        code, out = run(darrow + ["sync"], tmp)
        with open(tmp / "engine/deeds.csv", newline="", encoding="utf-8") as fh:
            deeds = [row for row in __import__("csv").reader(fh) if row and row[0].startswith("2031-01")]
        labels = [x[2] for x in deeds]
        D_ = rules_t["daily"]
        check(code == 0 and labels.count(D_["sleep_hit"]["label"]) == 5 and labels.count(D_["sleep_near"]["label"]) == 1,
              "a night at the target pays, one close to it pays its half, one under the line and the minutes past the target pay nothing", str(labels))
        check(rules_t["weekly"]["sleep_week"]["label"] in labels, "the week's nights summing to its target pay the week's bonus (a long night covers a short one)", str(labels))
        check(labels.count(D_["morning_check"]["label"]) == 7 and not any(x[0] == (sun + dt.timedelta(7)).isoformat() and x[2] == D_["morning_check"]["label"] for x in deeds),
              "from its date on, a swelling grade without last night's minutes is not a morning check", str(labels))
        art = counsel()
        check(art.get("practice") == nights0 + 6 and art.get("rank", 0) >= 2 and art.get("tier", 0) >= 1, "six nights at the line or close are six days of practice for the Art sleep feeds", json.dumps(art))
        code, out = run(saga + ["counsel"], tmp)
        check(code == 0 and "0 of 1 used" in out, "counsel show reads the Art from the sheet", out[-300:])
        code, out = run(saga + ["counsel", "ask"], tmp, expect=1)
        check("page has not named" in out or "no choice is open" in out or "already asked" in out, "counsel ask is refused while the page has not named the Art or nothing is open", out[-300:])
        probe = ("import sys, json; sys.path.insert(0, 'engine'); import darrow as D; rules = D.load_json(D.P['rules']); L, per = D.art_ladder(rules); "
                 "print(json.dumps({'ladder': L, 'per': per, 'label': D.art_label({'rank': 5, 'tier': 2, 'tier_short': 'Blood', 'tier_rank': 2}), "
                 "'first': D.art_label({'rank': 3, 'tier': 1, 'tier_rank': 3}), 'steps': D.art_steps({'rank': 4})}))")
        r = subprocess.run([PY, "-c", probe], cwd=tmp, capture_output=True, text=True, env=ENV)
        pr = json.loads(r.stdout or "{}")
        check(pr.get("ladder") == sorted(set(pr.get("ladder") or [0, 0])) and len(pr.get("ladder") or []) % (pr.get("per") or 1) == 0 and pr.get("ladder", [])[:pr.get("per", 0)] == rules_t["art_ranks"]
              and pr.get("label") == "Blood II" and pr.get("first") == "III" and pr.get("steps") == 4,
              "the Arts' ladder climbs tier after tier from art_ranks, and a tier past the first is named on the sheet", r.stdout[-300:] + r.stderr[-300:])
        rows_ = (tmp / "real/logs/daily_log.csv").read_text(encoding="utf-8").splitlines()
        (tmp / "real/logs/daily_log.csv").write_text("\n".join(l for l in rows_ if not l.startswith("2031-01")) + "\n", encoding="utf-8")
        ENV.pop("DARROW_TODAY", None)
        code, out = run(darrow + ["sync"], tmp)
        check(code == 0 and not any(l.startswith("2031") for l in (tmp / "engine/deeds.csv").read_text(encoding="utf-8").splitlines()), "the test week is taken out again", out[-200:])

        # a glimpse
        last_kind = next((l.split(" · ")[1] for l in reversed((tmp / "saga/state/glimpses.md").read_text(encoding="utf-8").splitlines()) if l.startswith("- ")), "weather")
        code, out = run(saga + ["glimpse", "add", "--kind", last_kind, "a test glimpse"], tmp, expect=1)
        check("rotate" in out, "glimpse add refuses the same kind twice running")
        other_kind = "ledger" if last_kind != "ledger" else "house"
        code, out = run(saga + ["glimpse", "add", "--kind", other_kind, "From Wren's ledgers, a page headed Tests: 1."], tmp)
        check(code == 0 and "note:" in out, "glimpse add keeps a new one and only notes a capitalised common noun")
        # a name the GM files know and the page has not spoken, picked from the copy as it stands (a fixed name goes stale
        # the day the page speaks it); read from the engine itself, so it never sits in this file
        r = subprocess.run([PY, "-c", "import sys; sys.path.insert(0, 'engine'); import saga; print(' '.join(sorted(saga.gm_unspoken_names())))"],
                           cwd=tmp, capture_output=True, text=True, env=ENV)
        unspoken = r.stdout.split()
        if unspoken:
            code, out = run(saga + ["glimpse", "add", "--kind", "body" if other_kind != "body" else "weather", f"Brother {unspoken[0]} counts the stores again."], tmp, expect=1)
            check(unspoken[0] in out and "refusing" in out, "glimpse add refuses a name the GM files know and the page has not spoken")
        else:
            skip("glimpse add refusing an unspoken name: the GM files hold none the page has not spoken")
        lines = [l for l in (tmp / "saga/state/glimpses.md").read_text(encoding="utf-8").splitlines() if l.startswith("- ")]
        check(len(lines) <= 20 and lines[-1].endswith("Tests: 1."), "the glimpses file holds the last 20, newest last")

        # the title ladder: a lean is kept through a dip and lapses once the axis has clearly left it; both ways long enough is a name of its own
        def bearing_move(pole, n):
            """A shift of n toward a pole, in the engine's steps: a single move is at most ±4 (betrayal or sacrifice)."""
            code, out, n = 0, "", int(n)
            while n > 0 and code == 0:
                step = min(4, n)
                code, out = run(saga + ["bearing", pole, str(step), "--why", "gm:self-test"], tmp)
                n -= step
            return code, out

        b0 = jload(tmp / "saga/state/bearing.json")
        v0 = b0["axes"]["hearth_banner"]["value"]
        code, out = bearing_move("hearth", 5 + v0 if v0 > -5 else 0)  # to the lean (−5); one already there stays, short of the name
        b = jload(tmp / "saga/state/bearing.json")
        kins = b["names"].get("Hearth.lean")
        # the move never gives an epithet (only a climax or a Choice block that speaks it does); with none given yet the
        # lean's own name is next in line, and an epithet already given stays next while its title holds
        check(code == 0 and any(t["rung"] == "lean" and t["pole"] == "Hearth" for t in b["titles"]) and b["epithet"] == b0.get("epithet")
              and b["epithet_next"] == (b0.get("epithet") or kins),
              "a lean at 4 or more holds its title and queues the epithet without giving it", json.dumps(b.get("titles")) + f" next {b.get('epithet_next')}")
        v1 = b["axes"]["hearth_banner"]["value"]
        bearing_move("banner", -2 - v1)  # back to −2: a dip, not a lapse
        b = jload(tmp / "saga/state/bearing.json")
        check(b["axes"]["hearth_banner"]["value"] == -2 and any(t["pole"] == "Hearth" for t in b["titles"]), "a dip to 2 keeps the title (hysteresis)", json.dumps(b.get("titles")))
        bearing_move("banner", 2)  # to 0: lapsed
        b = jload(tmp / "saga/state/bearing.json")
        check(b["axes"]["hearth_banner"]["value"] == 0 and not any(t["pole"] == "Hearth" for t in b["titles"]), "back at 0 the lean lapses")
        mf0 = jload(tmp / "saga/state/bearing.json")["axes"]["mercy_flint"]["value"]
        if mf0:  # the live story may lean it already: start from even (Mercy counts down, Flint up)
            bearing_move("mercy" if mf0 > 0 else "flint", abs(mf0))
        for pole in ("mercy", "mercy", "flint", "flint"):
            run(saga + ["bearing", pole, "3", "--why", "gm:self-test"], tmp)
        b = jload(tmp / "saga/state/bearing.json")
        # mixed outranks a lean, so a mixed name is next in line (another axis may hold a mixed title of its own in a live
        # copy); an epithet the live story has already given on a named pole outranks it and stays (the epithet is sticky)
        mixed_names = {t["name"] for t in b["titles"] if t["rung"] == "mixed"}
        named_held = any(t["rung"] == "named" and t["name"] == b.get("epithet") for t in b["titles"])
        check(b["axes"]["mercy_flint"]["value"] == 0 and any(t["rung"] == "mixed" and t["axis"] == "mercy_flint" for t in b["titles"])
              and (b["epithet_next"] == b.get("epithet") if named_held else b["epithet_next"] in mixed_names),
              "six each way inside the lean is a mixed name, next in line", json.dumps(b.get("titles")) + f" next {b.get('epithet_next')}")
        code, out = run(saga + ["check"], tmp)
        check(code == 0, "check passes with the ladder's titles", out[-400:])
        code, out = run(saga + ["bearing", "show"], tmp)
        check(code == 0 and "titles held:" in out and ("nothing pending" if b["epithet_next"] == b.get("epithet") else "next in line") in out,
              "bearing show prints the titles and the epithet next in line", out[-300:])

        # a rule fired has state (the first armed rule the digest shows)
        code, out = run(saga + ["now"], tmp)
        m = re.search(r"RULE armed[^\n]*?(r\.[a-z0-9_.]+)", out)
        if m:
            rid = m.group(1)
            code, out = run(saga + ["fire", rid, "--where", key], tmp)
            check(code == 0 and "honoured" in out, "fire takes a rule id", out[-300:])
            code, out = run(saga + ["now"], tmp)
            check(rid not in out, "a fired rule leaves the digest")
        else:
            skip("no armed rule in the digest to fire")

        # the day close prints the brief, and refuses a second close
        did_scene = False
        if pos.get("stage") == "scene" and open_slots:
            slot = open_slots[0]
            day = slot["day"]
            ENV["DARROW_TODAY"] = day  # the scratch engines live on the slot's day
            code, out = run(darrow + ["set", "daily", day, "am_swelling=0", "am_pain=0"], tmp)
            check(code == 0, f"the slot's day {day} gets a morning check so it can close", out[-300:])
            code, out = run(darrow + ["close", day], tmp)
            check(code == 0 and "== RECORD" in out and key in out, "darrow.py close closes the day and prints the brief for its slot", out[-500:])
            code, out = run(darrow + ["close", day], tmp, expect=1)
            check("already closed" in out, "a closed day is refused a second close")

            # the brief's people: the turn is read before the plan, so the person it is built around leads with the depth lines;
            # everyone the slot names prints (past the first six, the core lines), and the record skeleton carries them all
            many = "Wren counts, Hollis sings, Maelis mends, Ash sleeps, Tobin is remembered and Aldric is far away (self-test)."
            code, out = run(saga + ["plan", "slot", str(slot["n"]), f"plan={many}", "turn=Rae decides what the inn will do (self-test)."], tmp)
            check(code == 0, "plan slot takes a new plan and turn for the open slot", out[-300:])
            code, out = run(saga + ["brief"], tmp)
            sec = out.split("== MAY: the people in the room")[1].split("\n== ")[0] if "== MAY: the people in the room" in out else ""
            blocks = re.split(r"^· ", sec, flags=re.M)[1:]
            heads = [b.splitlines()[0] for b in blocks]
            depth_of = {b.splitlines()[0].split(" (")[0]: any(l.strip().startswith("The lie:") for l in b.splitlines()) for b in blocks}
            skel = out.split("== RECORD")[1] if "== RECORD" in out else ""
            check(len(heads) >= 8 and heads[0].startswith("Ser Darrow") and heads[1].startswith("Rae Thorne") and depth_of.get("Rae Thorne")
                  and "more named" not in sec and all(f'"id": "{x}"' in skel for x in ("rae-thorne", "wren-ashdown", "tobin-marsh", "aldric-vane")),
                  "the brief reads the turn first: its person leads with the depth lines, all eight named print, the skeleton carries them all",
                  " | ".join(h[:30] for h in heads) + " || " + skel[:400])
            probe = ("import sys, json, pathlib; sys.path.insert(0, 'engine'); import saga; "
                     "pl = next(iter(saga.known_places().values()))['name']; anchor = saga.load_json('saga/characters/rae-thorne.json')['name'].split()[0]; "
                     "f = pathlib.Path('saga/characters/selftest-keeper.json'); "
                     "f.write_text(json.dumps({'id': 'selftest-keeper', 'name': 'Odo Selftest', 'aliases': [anchor + \"'s keeper\", 'the warden at ' + pl]}))\n"
                     "try:\n"
                     "    names, by_word = saga.people_index(); pin = lambda t: saga.people_in([t], names, by_word)\n"
                     "    print('PLACE', 'selftest-keeper' in pin(anchor + ' waits at ' + pl + '.'))\n"
                     "    print('ANCHORED', pin('the keeper looks at ' + anchor + '.')[:2] == ['selftest-keeper', 'rae-thorne'])\n"
                     "    print('UNANCHORED', pin('the keeper looks up.') == [])\n"
                     "    print('ROLE', pin('the warden at ' + pl + ' nods.') == ['selftest-keeper'])\n"
                     "finally:\n"
                     "    f.unlink()")
            code, out = run(["-c", probe], tmp)
            check(code == 0 and "PLACE False" in out and "ANCHORED True" in out and "UNANCHORED True" in out and "ROLE True" in out
                  and not (tmp / "saga/characters/selftest-keeper.json").exists(),
                  "an alias names a person by its role (anchored when it hangs on someone), never by a place or another person's name in it", out[-300:])

            # callbacks: one that fits Wren's company (worth a beat), one that waits for a companion still to come and lapses after this scene at a cost
            cb = {"id": f"c{ch:02d}.981", "made": {"chapter": ch, "scene": "s0", "date": day}, "chose": "Promised two things (self-test).", "now": {},
                  "due": [{"id": f"c{ch:02d}.981a", "when": "later", "weight": "color", "fits": "present.wren", "priority": 3, "what": "A thing owed in Wren's hearing (self-test)."},
                          {"id": f"c{ch:02d}.981b", "when": "later", "weight": "color", "fits": "present.ilse", "valid_until": key, "if_void": {"approval": {"wren": -2}}, "what": "A promise to keep by this scene (self-test)."}]}
            code, out = run(saga + ["add", json.dumps(cb)], tmp)
            check(code == 0 and "2 due item(s)" in out, "add takes a callback's fits, priority, valid_until and if_void", out[-300:])
            stale_cb = {"id": f"c{ch:02d}.984", "made": {"chapter": ch, "scene": "s0", "date": day}, "chose": "Promised a thing that never found its moment (self-test).", "now": {},
                        "due": [{"id": f"c{ch:02d}.984a", "when": "later", "weight": "color", "fits": "present.wren", "priority": 3, "what": "A thing passed by too often (self-test)."}]}
            code, out = run(saga + ["add", json.dumps(stale_cb)], tmp)
            mark = ("import sys; sys.path.insert(0, 'engine'); import saga; st = saga.State(); "
                    f"it = next(it for e in st.ledger['entries'] for it in e.get('due', []) if it['id'] == 'c{ch:02d}.984a'); "
                    f"it['offered'] = saga.STALE_OFFERS; it['offered_at'] = ['ch{ch:02d}:s0'] * saga.STALE_OFFERS; st.touch('ledger'); st.save(); print('marked')")
            code2, out2 = run(["-c", mark], tmp)
            check(code == 0 and code2 == 0 and "marked" in out2, "a callback can be added and brought to the stale threshold (self-test setup)", (out + out2)[-300:])
            bad_cb = {"id": f"c{ch:02d}.982", "made": {"chapter": ch, "scene": "s0", "date": day}, "chose": "x", "now": {},
                      "due": [{"id": f"c{ch:02d}.982a", "when": "later", "weight": "color", "fits": "present.nobody_here", "what": "x"}]}
            code, out = run(saga + ["add", json.dumps(bad_cb)], tmp, expect=1)
            check("unknown term" in out, "a callback whose fits names nobody the registries know is refused")
            code, out1 = run(saga + ["brief", "--between", "--with", "wren-ashdown"], tmp)
            check(code == 0 and f"c{ch:02d}.981a" in out1 and f"c{ch:02d}.981b" not in out1 and "wait for other company" in out1, "the brief lists a callback where it fits and only counts the ones that wait for other company", out1[-300:])
            check(f"· c{ch:02d}.984a" not in out1 and any(l.strip().startswith("(set aside") and f"c{ch:02d}.984a" in l for l in out1.splitlines()),
                  "a stale callback is set aside in the brief: named once, never listed", out1[-400:])
            wren_before = jload(tmp / "saga/state/world.json")["companions"]["wren"]["approval"]
            # regard moves only for who saw it or heard of it; Betweens raise an old friend less than a new one
            pres = {"id": f"c{ch:02d}.983", "made": {"chapter": ch, "scene": "s0", "date": day}, "chose": "Said a kind thing of Maelis (self-test).", "now": {"approval": {"maelis": 1}}, "due": []}
            code, out = run(saga + ["add", json.dumps(pres)], tmp, expect=1)
            check("nobody saying they were there" in out, "an approval delta for a companion nobody saw or told is refused")
            code, out = run(saga + ["add", json.dumps(pres), "--learned", "maelis:Wren told her at the ovens"], tmp)
            check(code == 0 and "approval maelis" in out, "--learned accounts for a companion who was not there", out[-300:])
            hol0 = jload(tmp / "saga/state/world.json")["companions"]["hollis"]["approval"]
            # what Betweens have already raised him this chapter counts against the cap (a live copy may carry some)
            so_far = sum(int(((e.get("now") or {}).get("approval") or {}).get("hollis", 0))
                         for e in jload(tmp / "saga/state/_gm/consequences.json").get("entries", [])
                         if int((e.get("made") or {}).get("chapter", -1)) == ch and str((e.get("made") or {}).get("scene", "")).startswith("between"))
            btw = {"id": f"c{ch:02d}.985", "made": {"chapter": ch, "scene": "between-77", "date": day}, "chose": "Won a game off Hollis (self-test).", "now": {"approval": {"hollis": 6}}, "due": []}
            code, out = run(saga + ["add", json.dumps(btw), "--witnessed", "hollis"], tmp)
            hol1 = jload(tmp / "saga/state/world.json")["companions"]["hollis"]["approval"]
            want = max(0, min(6, (6 if hol0 < 40 else 4 if hol0 < 50 else 2 if hol0 < 70 else 1) - so_far))  # the caps by standing (design §9, 2026-11-05)
            check(code == 0 and hol1 - hol0 == want, f"a Between raises a companion at regard {hol0} by what is left of its cap this chapter (+{want}; got {hol1 - hol0:+d})", out[-300:])
            code, out = run(saga + ["approval", "forecast"], tmp)
            check(code == 0 and "hollis" in out and "rule(s) met for free" in out, "approval forecast names every companion and a verdict", out[-300:])
            # a tally the GM keeps: counted, printed, read by the rule grammar
            held0 = int((jload(tmp / "saga/state/_gm/plan.json").get("tallies") or {}).get("held") or 0)  # a live copy may carry a count
            code, out = run(saga + ["plan", "tally", "held", "+1", "--why", "self-test: a hold"], tmp)
            code2, out2 = run(saga + ["plan", "tally", "held", "+1"], tmp)
            code3, out3 = run(saga + ["plan", "tally"], tmp)
            check(code == 0 and code2 == 0 and f"held {held0 + 2}" in out3, "plan tally counts a hold twice and lists it", (out + out2 + out3)[-300:])
            code, out = run(saga + ["now"], tmp)
            check("Tallies: " in out and f"held {held0 + 2}" in out, "now prints the tallies", out[-300:])
            code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; st = saga.State(); "
                             f"print(saga.rule_state({{'id': 'r.x', 'if': 'tally.held >= {held0 + 2} && tally.nothing == 0', 'then': '', 'where': 'any'}}, st)[0])"], tmp)
            check(code == 0 and out.strip().endswith("ARMED"), "a rule reads tally.<name>, and a missing tally reads 0", out[-200:])

            # the scene recorded: a refusal first, then the record, then the projections
            with open(chapter, "a", encoding="utf-8") as f:
                f.write(f"\n### Scene {next_scene} — The Self-Test\n\nRae came up the last flight at dusk with a letter in blue wax, and called him Darrow. Wren counted the steps she took, aloud, and wrote the number down twice. The Quorrel stood at the gate with a lamp.\n")
            bad = json.dumps({"key": key, "date": day, "people": [{"id": "wren-ashdown", "did": "counted"}]})
            code, out = run(saga + ["record", bad], tmp, expect=1)
            check("last_beat is required" in out and "Quorrel" in out and key not in page_of(tmp / f"saga/state/events/ch{ch:02d}.jsonl"),
                  "record refuses a missing last_beat and an unregistered name, writing nothing")
            code, out = run(saga + ["due"], tmp)
            due_id = next((x for x in re.findall(r"^(c\d+\.\d+[a-z])\s", out, re.M)), None)
            if not due_id:  # nothing due now: a callback (when=later) fires wherever it fits, this scene included
                code, out = run(saga + ["due", "--later"], tmp)
                due_id = next((x for x in re.findall(r"^(c\d+\.\d+[a-z])\s", out, re.M)), None)
            code, out = run(saga + ["threads"], tmp)
            tid = next((int(x) for x in re.findall(r"^\s*(\d+)\s+open", out, re.M)), None)
            good = {"key": key, "date": day, "where": {"place": "saint-ysoldes", "detail": "the gate wall at dusk"}, "time": "dusk",
                    "last_beat": "Rae put the letter in his hand and called him Darrow.",
                    "people": [{"id": "darrow", "did": "Counted her down and got his name back.", "now": "Holds a letter he has not opened."},
                               {"id": "rae-thorne", "did": "Came up the last flight with a letter in blue wax.", "now": "Up at the House again, her oxen stabled below.",
                                "facts": [{"fact": "She called him Darrow, not Ser, not Captain.", "evidence": "called him Darrow"}]},
                               {"id": "wren-ashdown", "did": "Counted Rae's steps aloud and wrote the number down twice.",
                                "facts": [{"fact": "She wrote the count down twice.", "evidence": "wrote the number down twice"}]}],
                    "codex": [{"section": "Places and things", "name": "The Quorrel", "text": f"A lamp at the gate (Ch {ch} Sc {next_scene})."}],
                    "now": {"against": "Marrant and his grey cloaks on the lower terrace.", "next": "The letter under the mattress."},
                    "gm": {"note": "Self-test scene."}}
            if tid is not None:
                good["threads"] = [{"id": tid, "how": "touch"}]
                good["gm"]["threads"] = [{"id": tid, "who_knows": "The House; the reader."}]
            if due_id:
                # a consequence is proved, never only marked: a bare id and a wrong excerpt are refused, the block's words pass
                bare = dict(good, fired=[due_id])
                code, out = run(saga + ["record", json.dumps(bare, ensure_ascii=False)], tmp, expect=1)
                check("no evidence" in out, "a fired item without the block's words is refused", out[-300:])
                wrong = dict(good, fired=[{"id": due_id, "evidence": "words the scene never says"}])
                code, out = run(saga + ["record", json.dumps(wrong, ensure_ascii=False)], tmp, expect=1)
                check("not a verbatim excerpt" in out, "a fired item with words the block does not carry is refused", out[-300:])
                good["fired"] = [{"id": due_id, "evidence": "wrote the number down twice"}]
            # a truth is revealed only after two plants: a payoff, or a thread closed as paid, on one planted less is refused
            thin = next((t for t in jload(tmp / "saga/state/_gm/threads.json")["threads"]
                         if t.get("status") == "open" and t.get("truth") and len(t.get("on_page") or []) < 2), None)
            if thin is None:
                skip("the two-plants gate: no open thread with a truth and fewer than two plants in the copy")
            else:
                for how, extra in (("payoff", {"threads": [{"id": thin["id"], "how": "payoff"}]}),
                                   ("paid", {"threads": [{"id": thin["id"], "how": "touch"}], "gm": {"note": "x", "threads": [{"id": thin["id"], "status": "paid"}]}})):
                    code, out = run(saga + ["record", json.dumps({**good, **extra}, ensure_ascii=False)], tmp, expect=1)
                    check("a truth is revealed only after two plants" in out, f"record refuses a reveal ({how}) on a thread planted fewer than twice", out[-300:])
            good["gm"]["next_must_know"] = "The letter stays sealed until morning."
            code, out = run(saga + ["record", json.dumps(good, ensure_ascii=False)], tmp)
            check(code == 0 and "recorded" in out and "ok:" in out, "record accepts the scene and check passes afterwards", out[-900:])
            code, out = run(saga + ["brief", "--between", "--with", "rae-thorne"], tmp)
            check("what it asked this block to honour: The letter stays sealed until morning." in out,
                  "the next brief carries what the last block asked it to honour", out[-300:])
            did_scene = code == 0
            world = jload(tmp / "saga/state/world.json")
            check(world["scenes"][-1]["scene"] == next_scene and world["location"]["detail"] == "the gate wall at dusk", "world.json follows the record (the scene, the location)")
            rae = jload(tmp / "saga/characters/rae-thorne.json")
            check(rae["last_seen"]["scene"] == str(next_scene) and any(f.get("evidence") == "called him Darrow" and str(f.get("chapter")) == f"{ch:02d}" for f in rae["known_facts"]),
                  "the character file follows the record (last_seen, the fact; a tale's facts list after the chapters')")
            codex = (tmp / "saga/state/codex.md").read_text(encoding="utf-8")
            check("**The Quorrel**" in codex, "the Codex page carries the new entry")
            now_md = (tmp / "saga/NOW.md").read_text(encoding="utf-8")
            check("The Self-Test" in now_md and "The letter under the mattress." in now_md, "the NOW page follows the record")
            plan2 = jload(tmp / "saga/state/_gm/plan.json")
            s2 = next(s for s in plan2["chapter"]["slots"] if s["n"] == slot["n"])
            check(s2["status"] == "written" and s2["wrote"] == key and plan2["position"]["next_scene"] == next_scene + 1, f"the plan moved: slot {slot['n']} written, next scene {next_scene + 1}")
            if due_id:
                ledger = jload(tmp / "saga/state/_gm/consequences.json")
                item = next(it for e in ledger["entries"] for it in e["due"] if it["id"] == due_id)
                check(item["status"] == f"fired@{key}" and item.get("evidence") == "wrote the number down twice", "the due item the scene honoured is fired there, with the words that pay it")
                code, out = run(saga + ["history", "--chapter", str(ch), "--last", "1"], tmp)
                check(code == 0 and f"paid {due_id}" in out and "wrote the number down twice" in out, "history prints what the block paid with its words", out[-300:])
            else:
                skip("no due item to fire in the scene")
            if tid is not None:
                thr = jload(tmp / "saga/state/_gm/threads.json")
                t = next(t for t in thr["threads"] if t["id"] == tid)
                check(f"{ch:02d}:s{next_scene}" in t["on_page"] and t["who_knows"] == "The House; the reader.", "the thread's plants and who-knows follow the record")
            ledger = jload(tmp / "saga/state/_gm/consequences.json")
            items = {it["id"]: it for e in ledger["entries"] for it in e["due"]}
            a_, b_ = items.get(f"c{ch:02d}.981a") or {}, items.get(f"c{ch:02d}.981b") or {}
            check(a_.get("offered") == 1 and a_.get("offered_at") == [key] and a_.get("status") == "pending", "a callback that fit the scene and was not paid counts one offer", json.dumps(a_)[:200])
            c_ = items.get(f"c{ch:02d}.984a") or {}
            check(c_.get("offered") == len(c_.get("offered_at") or []) > 0 and key not in (c_.get("offered_at") or []) and c_.get("status") == "pending", "a stale callback the brief set aside is not counted again by the record", json.dumps(c_)[:200])
            wren_after = jload(tmp / "saga/state/world.json")["companions"]["wren"]["approval"]
            auto = [e for e in ledger["entries"] if e.get("auto")]
            check(str(b_.get("status", "")).startswith("void:expired@") and wren_after == wren_before - 2 and auto and auto[-1]["now"]["approval"] == {"wren": -2},
                  "a callback past its valid_until lapses at the record, at its if_void cost, through an entry the engine writes", f"{b_.get('status')} wren {wren_before}→{wren_after}")
            code, out = run(saga + ["due", "--later"], tmp)
            check(code == 0 and "offered 1×" in out and "fits: present.wren" in out, "due --later shows a callback's fit and its offers", out[-300:])
            run(saga + ["plan", "flag", "--new", "selftest_orphan=false"], tmp)
            code, out = run(saga + ["check"], tmp)
            check(code == 0 and "flag selftest_orphan has no reader" in out, "check notes a flag nothing reads (a plant without a payoff), without failing", out[-300:])
            code, out = run(saga + ["history", "--person", "rae-thorne", "--chapter", str(ch), "--last", "1"], tmp)
            check(code == 0 and key in out and "called him Darrow" in out, "history reads the record back", out[-400:])
            code, out = run(saga + ["record", json.dumps(good, ensure_ascii=False)], tmp, expect=1)
            check("already recorded" in out, "a block is not recorded twice without --force")
        else:
            skip(f"the day close and the scene: the live chapter is at stage {pos.get('stage')} with {len(open_slots)} open slot(s)")

        # the climax: recorded with its choice; the choice survives the chapter open; the answer and its Choice block
        # a climax choice carried from the last chapter (most weeks, right after the checkpoint): the copy settles it by its
        # default, the way the second close would, so the chapter flow below can run
        oc_live = plan.get("open_choice")
        if pos.get("stage") == "scene" and oc_live and not plan.get("answered_choice"):
            oc_ch = int(oc_live.get("chapter"))
            settle = {"id": f"c{oc_ch:02d}.980", "chose": "Answered for himself with the default (self-test).", "now": {}, "due": []}
            code, out = run(saga + ["choose", "--by", "bearing", "--which", "climax", json.dumps(settle)], tmp)
            check(code == 0 and f"option {oc_live.get('default')} by bearing" in out, "a carried climax choice resolves to its default by the Bearing", out[-400:])
            oc_file = next(iter(sorted(tmp.glob(f"saga/chronicle/{oc_ch:02d}-*.md"))), None)
            if code == 0 and oc_file:
                with open(oc_file, "a", encoding="utf-8") as f:
                    f.write("\n### Choice — Settled by the Self-Test\n\nHe let the matter stand as it was, and the House went on with its night.\n")
                code, out = run(saga + ["record", json.dumps({"key": f"ch{oc_ch:02d}:choice", "last_beat": "He let the matter stand.", "people": [{"id": "darrow", "did": "Let the matter stand."}]})], tmp)
                check(code == 0 and "ok:" in out, "the settled choice's block records into its own chapter", out[-500:])
            plan = jload(tmp / "saga/state/_gm/plan.json")
            pos = plan["position"]
        has_climax = any(l.startswith("## Climax") for l in chapter.read_text(encoding="utf-8").splitlines())
        if pos.get("stage") == "scene" and not has_climax and not plan.get("open_choice") and not plan.get("answered_choice") and not plan.get("open_micro"):
            code, out = run(saga + ["plan", "set", "stage=climax"], tmp)
            check(code == 0, "plan set stage=climax")
            with open(chapter, "a", encoding="utf-8") as f:
                f.write("\n## Climax — The Test of the Stair\n\nDarrow laid the night out before the House, and Hollis said nothing.\n\n**What does Darrow do?**\n1. **Ask Maelis.**\n2. **Send Wren.** *[Inspiration]*\n3. **Ask the Prior.**\n")
            climax = {"key": f"ch{ch:02d}:climax", "where": {"place": "saint-ysoldes", "detail": "the hall"}, "last_beat": "The House waited on his answer.",
                      "people": [{"id": "darrow", "did": "Laid the night out before the House."}, {"id": "hollis-garrow", "did": "Said nothing."}],
                      "choice": {"ask": "What does Darrow do?", "options": ["Ask Maelis.", "Send Wren. *[Inspiration]*", "Ask the Prior."], "default": 3},
                      "recap": "The House heard the night laid out.", "story_so_far": {"hollis-garrow": "He kept the Grey Cot through the week."}}
            bad_default = dict(climax, choice={**climax["choice"], "default": 2})
            code, out = run(saga + ["record", json.dumps(bad_default, ensure_ascii=False)], tmp, expect=1)
            check("Inspiration" in out, "a climax whose default costs Inspiration is refused", out[-300:])
            b = jload(tmp / "saga/state/bearing.json")
            held = next((t for t in b["titles"] if t["name"] == b.get("epithet")), None)
            if b.get("epithet_next") == b.get("epithet") and held:  # nothing pending in the live copy: let the held title lapse (its axis back to even) so another is next
                ax = b["axes"][held["axis"]]
                if ax["value"]:
                    bearing_move((ax["left"] if ax["value"] > 0 else ax["right"]).lower(), abs(ax["value"]))
            ep0 = jload(tmp / "saga/state/bearing.json").get("epithet")
            code, out = run(saga + ["record", json.dumps(climax, ensure_ascii=False)], tmp)
            check(code == 0 and "climax choice open" in out, "the climax is recorded and its choice opened", out[-600:])
            check("EPITHET PENDING" in out and jload(tmp / "saga/state/bearing.json").get("epithet") == ep0, "a climax that does not speak the pending epithet leaves it pending (the one he has, if any, stays)", out[-400:])
            hol = jload(tmp / "saga/characters/hollis-garrow.json")
            check(hol["story_so_far"] == "He kept the Grey Cot through the week.", "story_so_far follows the climax's record")
            days = sorted(s["day"] for s in slots if s.get("day"))
            last_day = dt.date.fromisoformat(days[-1])
            next_sunday = last_day + dt.timedelta(days=(6 - last_day.weekday()) % 7 or 7)  # the Sunday after the chapter's week
            code, tpl = run(saga + ["plan", "chapter", "template", "--week_start", next_sunday.isoformat()], tmp)
            t = json.loads(tpl)
            for s in t["slots"]:
                s["plan"], s["turn"] = "a test slot", "by the end something turns"
            t.update({"question": "a test question", "world_moves": ["a move", "another", "a third"], "climax": {"plan": "test", "checks": [], "options": ["a", "b"], "default": 1}})
            nxt_file = tmp / f"saga/chronicle/{ch + 1:02d}-the-test.md"
            made = not any(tmp.glob(f"saga/chronicle/{ch + 1:02d}-*.md"))
            if made:
                nxt_file.write_text(f"# Chapter {ch + 1} — The Test\n\n*A test epigraph.*\n\n— a test source\n\n---\n", encoding="utf-8")
            code, out = run(saga + ["plan", "chapter", "open", "--number", str(ch + 1), json.dumps(t)], tmp)
            check(code == 0, "the next chapter opens from the template as filled (the template respects the live-quest cap)", out[-600:])
            if code != 0 and made:
                nxt_file.unlink()  # a refused open leaves no empty chapter behind to fail every later build
            code, out = run(saga + ["plan", "choice", "show"], tmp)
            check(f"chapter {ch}" in out and "default 3" in out, "the open choice survives the chapter open with its own default")
            entry = {"id": f"c{ch:02d}.990", "chose": "Sent Wren down with a lamp (self-test).", "now": {"approval": {"wren": 3}, "bearing": {"guile": 2}}, "due": []}
            # option 2 costs Inspiration: refused while he holds none (writing nothing), spent when he does
            sp_path = tmp / "saga/state/spends.csv"
            sp_before = sp_path.read_text(encoding="utf-8")
            held = int(jload(tmp / "saga/state/darrow.json").get("inspiration") or 0)
            with open(sp_path, "a", encoding="utf-8") as f:
                for _ in range(held):
                    f.write(f"{dt.date.today().isoformat()},inspiration,self-test drain\n")
            run(darrow + ["sync"], tmp)
            code, out = run(saga + ["choose", "--option", "2", json.dumps(entry), "--witnessed", "hollis", "--learned", "wren:Hollis told her"], tmp, expect=1)
            led_ids = {e["id"] for e in jload(tmp / "saga/state/_gm/consequences.json")["entries"]}
            check("holds none" in out and f"c{ch:02d}.990" not in led_ids, "an *[Inspiration]* option is refused while he holds none, and nothing is written", out[-300:])
            sp_path.write_text(sp_before, encoding="utf-8")
            run(darrow + ["sync"], tmp)
            if held < 1:
                skip("the spend on choose: the live sheet holds no Inspiration")
            code, out = run(saga + ["choose", "--option", "2", json.dumps(entry), "--witnessed", "hollis"], tmp, expect=1)
            check("nobody saying they were there" in out, "choose refuses an approval delta for a companion nobody saw or told")
            code, out = run(saga + ["choose", "--option", "2", json.dumps(entry), "--witnessed", "hollis", "--learned", "wren:Hollis told her"], tmp)
            check(code == 0 and "answered: option 2" in out, "choose records the entry, the row and closes the choice", out[-600:])
            if held >= 1:
                check("Inspiration spent" in out and "choice ch" in sp_path.read_text(encoding="utf-8"), "choose spends the Inspiration the option costs, under the choice's name", out[-300:])
                led = jload(tmp / "saga/state/_gm/consequences.json")["entries"][-1]
                check(led.get("inspiration") is True and led.get("declined") == ["Ask Maelis.", "Ask the Prior."], "the entry marks the spend and keeps the options he declined", json.dumps(led)[:300])
            world = jload(tmp / "saga/state/world.json")
            check(world["choices"][-1]["ledger"] == f"c{ch:02d}.990" and world["choices"][-1]["chapter"] == ch, "the choices[] row the site reads is written")
            code, out = run(saga + ["brief", "--choice"], tmp)
            check(code == 0 and f"ch{ch:02d}:choice" in out, "brief --choice prints the answered choice")
            # an invitation let pass costs its person: planned on the new chapter's second slot, passed by hand
            inv = {"who": "hollis-garrow", "kind": "favour", "want": "a hand with the beech leg's strap", "why_now": "the strap broke at the dusk bell", "if_ignored": "he mended it himself and swore at it"}
            code, out = run(saga + ["plan", "slot", "2", "invite=" + json.dumps(inv)], tmp)
            hol0 = jload(tmp / "saga/state/world.json")["companions"]["hollis"]["approval"]
            code2, out2 = run(saga + ["invite", "2", "pass"], tmp)
            hol1 = jload(tmp / "saga/state/world.json")["companions"]["hollis"]["approval"]
            check(code == 0 and code2 == 0 and "its cost" in out2 and hol1 == hol0 - 2, "an invitation let pass costs its person's regard through an entry the engine writes", out[-200:] + " | " + out2[-300:])
            pending = jload(tmp / "saga/state/bearing.json").get("epithet_next") or "the Even-Handed"
            with open(chapter, "a", encoding="utf-8") as f:
                f.write(f"\n### Choice — The Lamp Goes Down\n\nWren went, and Hollis disapproved in the usual way. \"{pending[0].upper() + pending[1:]},\" he said, \"sends nobody.\"\n")
            choice = {"key": f"ch{ch:02d}:choice", "where": {"place": "saint-ysoldes", "detail": "the hall"}, "last_beat": "Wren went down with the lamp.",
                      "people": [{"id": "wren-ashdown", "did": "Went down with the lamp."}, {"id": "hollis-garrow", "did": "Disapproved."}]}
            code, out = run(saga + ["record", json.dumps(choice, ensure_ascii=False)], tmp)
            check(code == 0 and "ok:" in out, "the Choice block records into its own chapter once the next is open, and check passes", out[-900:])
            b = jload(tmp / "saga/state/bearing.json")
            check(b.get("epithet") == pending and b.get("epithet_since") == f"ch{ch:02d}:choice" and "spoken in the block" in out, "a Choice block that speaks the pending epithet gives it", out[-300:])
            plan3 = jload(tmp / "saga/state/_gm/plan.json")
            check(plan3.get("answered_choice") is None and plan3.get("open_choice") is None and plan3["position"]["chapter"] == ch + 1, f"the answered choice is cleared; the plan is on chapter {ch + 1}")
            code, out = run(saga + ["brief", "--between", "--with", "hollis-garrow"], tmp)
            check(code == 0 and f"ch{ch + 1:02d}:between-" in out, "a Between's brief in the new chapter keys the new chapter")
        else:
            skip("the climax flow: the live chapter has its climax, an open or answered choice, an open micro, or is past the scene stage")
        code, out = run(saga + ["check"], tmp)
        check(code == 0, "check passes at the end of the chapter flow", out[-900:])
        # Inspiration at the cap: a climax check that fails outright rerolls by itself; --paid casts again without a second spend
        rules_path = tmp / "engine/rules.json"
        rules_json = jload(rules_path)
        held = int(jload(tmp / "saga/state/darrow.json").get("inspiration") or 0)
        closed = [r for r in (tmp / "saga/state/chapters.csv").read_text(encoding="utf-8").splitlines()[1:] if r.strip()]
        sp_path = tmp / "saga/state/spends.csv"
        if closed:
            # Inspiration is counted in order with the cap applied as it goes, so the one sure way to stand him at the cap is
            # no spends and a cap of one: whatever he has earned, he holds exactly one
            cap0 = rules_json["inspiration"]["cap"]
            sp_text = sp_path.read_text(encoding="utf-8")
            sp_path.write_text(sp_text.splitlines()[0] + "\n", encoding="utf-8")
            rules_json["inspiration"]["cap"] = 1
            rules_path.write_text(json.dumps(rules_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            run(darrow + ["sync"], tmp)
            at_cap = int(jload(tmp / "saga/state/darrow.json").get("inspiration") or 0) >= 1
            chap = closed[-1].split(",")[0]
            code, out = run(darrow + ["roll", "selftest-dc", "--stat", "might", "--dc", "40", "--chapter", chap], tmp, expect=1)
            check("Leave --dc out" in out, "a climax check refuses a DC of the writer's: the frozen tier sets it", out[-300:])
            code, out = run(darrow + ["roll", "selftest-cap", "--stat", "might", "--bonus", "-40", "--dis", "--chapter", chap], tmp)
            dice = [l for l in out.splitlines() if l.startswith("`[") and not l.startswith("`[INSPIRATION]")]  # the d20 lines only
            sp_after = len(sp_path.read_text(encoding="utf-8").splitlines())
            if not at_cap:
                skip("the cap's auto-reroll: nothing earned yet in the copy")
            elif dice and "Critical success" in dice[0]:
                check(code == 0 and len(dice) == 1 and sp_after == 1, "a critical success at the cap is not rerolled")
            else:
                # one held (the cap of one): the failure is cast again on it, once, and the spend is written
                check(code == 0 and len(dice) == 2 and "1 → 0 · cast again" in out and sp_after == 2, "an outright failure of a climax check rerolls by itself on his Inspiration and spends one", f"code {code} · dice {len(dice)} · spends.csv lines {sp_after}\n" + out[-400:])
            sp_path.write_text(sp_text, encoding="utf-8")
            rules_json["inspiration"]["cap"] = cap0
            rules_path.write_text(json.dumps(rules_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            run(darrow + ["sync"], tmp)
        else:
            skip("the cap's auto-reroll: no closed chapter in the copy")
        sp_n = len(sp_path.read_text(encoding="utf-8").splitlines())
        run(darrow + ["roll", "selftest-paid", "--stat", "might", "--dc", "12"], tmp)
        code, out = run(darrow + ["roll", "selftest-paid", "--stat", "might", "--dc", "15", "--reroll"], tmp, expect=1)
        check("keeps the first cast's DC" in out and len(sp_path.read_text(encoding="utf-8").splitlines()) == sp_n,
              "a reroll at another DC is refused before any Inspiration is spent", out[-300:])
        code, out = run(darrow + ["roll", "selftest-paid", "--stat", "might", "--reroll", "--paid"], tmp)
        sp_after = len(sp_path.read_text(encoding="utf-8").splitlines())
        check(code == 0 and "#reroll" in out and "DC 12]" in out and sp_after == sp_n, "--reroll --paid casts again at the first cast's DC without a second spend", out[-300:])

        # the works and the tales: a project, its tale, a task reported, the piece written and recorded, the keepsake, the site
        for q in [q for q in jload(tmp / "real/projects.json").get("projects", []) if q.get("status") == "live"]:  # every live project in the copy is set aside first
            run(darrow + ["project", "drop", "--id", q["id"], "--why", "self-test"], tmp, expect=None)
        settled = 0
        for _ in range(12):  # a piece the live state already owes (a task reported, its piece not yet written) is settled first, so the flow starts clean
            code, out = run(saga + ["brief", "--tale"], tmp, expect=None)
            m = re.search(r"THIS BLOCK: (tale(\d+):p(\d+))", out)
            if code != 0 or not m:
                break
            okey, on, ok_ = m.group(1), int(m.group(2)), int(m.group(3))
            ofile = tmp / re.search(r"· the file: (\S+)", out).group(1)
            with open(ofile, "a", encoding="utf-8") as f:
                f.write(f"\n### Piece {ok_} — Settled by the Self-Test\n\nThe House kept its count and said nothing of it.\n")
            rec = {"key": okey, "last_beat": "The House said nothing of it.", "people": [{"id": "darrow", "did": "Kept the count."}]}
            if "THE KEEPSAKE" in out or "THE LESSER KEEPSAKE" in out:
                rec["keepsake"] = {"name": "A count kept", "text": "The House kept its count and said nothing of it.", "to": "darrow"}
            code, out = run(saga + ["record", json.dumps(rec)], tmp)
            check(code == 0 and "ok:" in out, f"an owed piece the live state carried ({okey}) is settled first", out[-400:])
            settled += 1
        if settled:
            print(f"  (settled {settled} owed piece(s) from the live state)")
        dropped = {q["id"] for q in jload(tmp / "real/projects.json").get("projects", []) if q.get("status") == "dropped"}
        resting = [f"tale{int(b['n']):02d}" for b in jload(tmp / "saga/state/_gm/plan.json").get("tales") or [] if b.get("project") in dropped]
        w_tales = {t["id"]: t for t in jload(tmp / "saga/state/world.json").get("tales") or []}
        if resting:
            check(all(w_tales[t]["rests"] or w_tales[t]["done"] for t in resting if t in w_tales),
                  "a tale whose work was set aside rests (told in part), and the drop rebuilt the projections", str(w_tales)[:300])
        else:
            skip("no set-aside work in the live state to rest a tale")
        code, out = run(darrow + ["project", "open", "Sell the cart", "--tasks", "Clean it", "Park it", "List it"], tmp)
        check(code == 0 and "sell-the-cart" in out and "due Sat" in out, "project open starts the week's work with three tasks, due Saturday", out[-300:])
        code, out = run(darrow + ["project", "open", "Another", "--tasks", "Sweep the yard", "Mend the fence"], tmp)
        check(code == 0 and "alongside: sell-the-cart" in out, "a second project opens alongside the first", out[-300:])
        code, out = run(darrow + ["today"], tmp)
        check("Project: Sell the cart" in out and "Project: Another" in out, "today names every live project, one line each", out[-400:])
        code, out = run(darrow + ["project", "done", "1"], tmp, expect=1)
        check("needs --id" in out, "with two live, a task number alone is refused (it needs --id)", out[-300:])
        code, out = run(darrow + ["project", "drop", "--why", "x"], tmp, expect=1)
        check("--id" in out, "with two live, drop asks which (--id)", out[-300:])
        code, out = run(darrow + ["project", "drop", "--id", "another", "--why", "self-test: the second one"], tmp)
        check(code == 0 and "set aside" in out, "drop --id sets one of two aside", out[-300:])
        code, out = run(saga + ["brief", "--tale"], tmp, expect=1)
        check("no piece is owed" in out, "brief --tale refuses while no task is reported")
        code, out = run(saga + ["tale", "bind", "sell-the-cart", "--tale", "tale.quickstep", "--force"], tmp)
        n = int((re.search(r"tale (\d+) bound", out) or re.search(r"(\d+)", "0")).group(1))
        tid1 = f"tale{n:02d}"
        tale = next(iter(tmp.glob(f"saga/chronicle/tales/{n:02d}-*.md")), None)
        check(code == 0 and n > 0 and tale is not None, "tale bind starts the tale's file and keeps the binding", out[-400:])
        code, out = run(darrow + ["project", "done", "clean"], tmp)
        check(code == 0 and "task 1/3 done" in out, "project done takes a few words of the task", out[-300:])
        code, out = run(darrow + ["sync"], tmp)
        check("WORK: a task done" in out, "sync reports the task as a work", out[-300:])
        code, out = run(saga + ["now"], tmp)
        check(f"TALE OWED: {tid1} piece 1 of 3" in out, "now shows the piece owed", out[-300:])
        code, out = run(saga + ["brief", "--tale", "--size"], tmp)
        check(code == 0 and f"{tid1}:p1" in out and "== RECORD" in out and "THE KEEPSAKE" not in out and len(out) <= 12000,
              f"brief --tale prints the first piece's brief without the keepsake, within 12,000 chars (got {len(out):,})", out[-400:])
        with open(tale, "a", encoding="utf-8") as f:
            f.write("\n### Piece 1 — The Breeder's Son\n\nThe boy walked at the grey's head down the hill before he could argue, and his father said nothing and opened the gate.\n")
        piece = {"key": f"{tid1}:p1", "last_beat": "His father said nothing and opened the gate.", "where": {"place": "edgemoor", "detail": "the paddock gate"},
                 "people": [{"id": "darrow", "did": "Walked at the grey's head down the hill.", "facts": [{"fact": "As a boy he walked at a horse's head before he could argue.", "evidence": "before he could argue"}]}],
                 "gm": {"note": "Self-test piece.", "next_must_know": "The grey mare is in the far field."}}
        code, out = run(saga + ["record", json.dumps(piece, ensure_ascii=False)], tmp)
        check(code == 0 and f"{tid1}:p1 recorded" in out and "ok:" in out, "the piece is recorded and check passes", out[-600:])
        code, out = run(saga + ["record", json.dumps({**piece, "key": f"{tid1}:p2"}, ensure_ascii=False)], tmp, expect=1)
        check("no piece 2" in out or "not owed yet" in out, "a piece ahead of its task is refused")
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; "
                         "print(any('stock phrases' in l for l in saga.reread_notes('Something shifted in him.', 'scene')), "
                         "any('stock phrases' in l for l in saga.reread_notes('He shifted the pack.', 'scene')))"], tmp)
        check(code == 0 and out.strip().endswith("True False"), "the reread names a stock phrase, and only a stock phrase", out[-300:])
        code, out = run(["engine/report.py"], tmp)
        check(code == 0 and (tmp / "real/trends.html").exists() and "trends:" in out and "<title>The Ledger</title>" in (tmp / "real/trends.html").read_text(encoding="utf-8"),
              "the trends page builds from the copy's logs", out[-300:])
        trends = (tmp / "real/trends.html").read_text(encoding="utf-8")
        check('data-tab="wrapped"' in trends and 'id="tab-wrapped"' in trends and '"wrapped":{"year":' in trends and "@font-face" in trends
              and not re.search(r"""(?:src|href)=["']https?:|url\(["']?https?:|@import""", trends),
              "the trends page carries the year's sheets (the Wrapped view) with their fonts inside it, and still asks the network for nothing")
        code, out = run(["engine/report.py", "--year", "1999", "--out", str(tmp / "no-year.html")], tmp)
        check(code == 0 and "no wrapped yet" in out and 'data-tab="wrapped"' not in (tmp / "no-year.html").read_text(encoding="utf-8"),
              "a year with nothing logged has no Wrapped view, and the page still builds", out[-300:])
        code, out = run(["engine/build_site.py"], tmp)
        page = page_of(tmp / "docs/darrow/index.html")
        check(code == 0 and 'class="slot pending"' in page and 'class="told"' in page and ("Nothing kept yet" in page or 'class="slot kept"' in page),
              "the shelf shows the tale in progress and its pieces told, and what the shelf is for while it is empty", out[-300:])
        ward = page_of(tmp / "docs/darrow/wardrobe.html")
        check('id="forge-data"' in ward and 'class="pc locked"' in ward and 'class="pk-row"' in ward and 'class="look-tile"' in ward
              and 'class="wear-strip' in page, "the Wardrobe builds: the Forge's data, its pickers, a locked piece, the lookbook, and his current look on his page")
        coll = page_of(tmp / "docs/darrow/collection.html")
        check('class="col-rank"' in coll and 'class="cset' in coll and 'href="wardrobe.html#piece-' in coll and "darrow/collection.html" in page,
              "the Collection builds: his rank, the sets, every piece linked to its card in the Forge, and its chip on his page")
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import darrow as D; a = [{'id': 'wardens_eye', 'rank': 3}]; "
                         "print(len(D.wardrobe_earned(9, a, [])) < len(D.wardrobe_earned(25, a, [1, 2, 3, 4, 5, 6, 7])), "
                         "'expression.reading' in D.wardrobe_earned(1, a, []), 'expression.reading' in D.wardrobe_earned(30, [], []), "
                         "'pose.running' in D.wardrobe_earned(30, a, [1, 2, 3]))"], tmp)
        check(code == 0 and out.strip().endswith("True True False False"),
              "the Wardrobe opens by level, Art rank and Knot: an Art's piece waits for its rank, a pose for its Knot", out[-300:])
        from PIL import Image, ImageDraw
        for name, bg in (("screen-test.png", (0, 0, 255)), ("dark-test.png", (29, 30, 34))):
            pic = Image.new("RGB", (1024, 1536), bg)
            ImageDraw.Draw(pic).rectangle((380, 300, 640, 1300), fill=(120, 80, 60))
            ImageDraw.Draw(pic).rectangle((800, 0, 880, 1535), fill=(110, 100, 90))  # a post running off the frame, as a pose may draw one
            pic.save(tmp / name)
        code, out = run(["engine/looks.py", "check", "screen-test.png"], tmp)
        check(code == 0 and "blue screen, keyed out" in out, "looks.py keys out a chroma screen", out[-300:])
        code, out = run(["engine/looks.py", "check", "dark-test.png"], tmp, expect=1)
        check("neither transparent nor a flat chroma screen" in out, "looks.py refuses a picture on a dark wash", out[-300:])
        code, out = run(["engine/looks.py", "add", "screen-test.png", "Look: side=none pose=nope", "--name", "Test", "--alt", "a test"], tmp, expect=1)
        check("does not match engine/wardrobe.json" in out and not (tmp / "saga/art/looks/test.webp").exists(),
              "looks.py refuses a Look line the Wardrobe does not know, and files nothing", out[-300:])
        check(re.search(r'href="\.\./site\.css\?v=[0-9a-f]{10}"', page) is not None and re.search(r'src="\.\./site\.js\?v=[0-9a-f]{10}"', page) is not None,
              "pages link the stylesheet and the script by a version that changes with their content")
        check('class="rring"' in page and 'stroke="#262D37"' in page and 'class="tg"' in page and 'stroke="#CFA65F"' in page,
              "the drawings carry their own colours, so an older stylesheet never turns them black")
        code, out = run(saga + ["brief", "--between", "--with", "hollis-garrow"], tmp)
        people = out[out.index("== MAY: the people"):out.index("== MAY: threads")]
        dar_lines = people[people.index("· Ser Darrow"):].split("\n· ")[0]
        kept = [k for k in jload(tmp / "saga/state/world.json").get("keepsakes") or [] if k.get("tale") == tid1]
        check(code == 0 and "fact (p1)" not in dar_lines and "the past, from the tales (" in dar_lines and not kept,
              "a block's brief keeps the present's facts and gives the tale one line; this tale has left no keepsake yet", dar_lines[-500:])
        dar = jload(tmp / "saga/characters/darrow.json")
        check(any(a.get("chapter") == tid1 and a.get("scene") == "p1" for a in dar["appearances"]) and dar["last_seen"]["chapter"] != tid1,
              "the tale adds an appearance and never moves last_seen")
        # the cap is applied as the day's earnings and spends are counted, earnings first: a work finished on a day he
        # already stood at the cap (what he holds plus what he spent that day) adds nothing, and sync says nothing of it
        sheet0 = jload(tmp / "saga/state/darrow.json")
        spent_today = sum(1 for l in (tmp / "saga/state/spends.csv").read_text(encoding="utf-8").splitlines() if l.startswith(f"{sheet0['asof']},inspiration"))
        capped = int(sheet0["inspiration"]) + spent_today >= int(sheet0["inspiration_cap"])
        for task in ("2", "3"):
            code, out = run(darrow + ["project", "done", task], tmp)
        check(code == 0 and "project finished" in out and "in its week" in out, "the last task finishes the project, in its week", out[-300:])
        code, out = run(darrow + ["sync"], tmp)
        check("WORK FINISHED:" in out and (capped or "INSPIRATION +1" in out), "sync reports the finished work, and its Inspiration unless he stood at the cap", out[-400:])
        code, out = run(darrow + ["sheet"], tmp)
        check("WORKS ·" in out, "the sheet shows WORKS")
        with open(tale, "a", encoding="utf-8") as f:
            f.write("\n### Piece 2 — The Grey\n\nShe stood in the thistles to be left alone, and he named her for it.\n")
        p2 = {"key": f"{tid1}:p2", "last_beat": "He named her for the thistles.", "people": [{"id": "darrow", "did": "Named the filly."}]}
        code, out = run(saga + ["threads"], tmp)
        tid = next((int(x) for x in re.findall(r"^\s*(\d+)\s+open", out, re.M)), None)
        if tid is not None:
            p2["threads"] = [{"id": tid, "how": "touch"}]
        code, out = run(saga + ["record", json.dumps(p2, ensure_ascii=False)], tmp)
        check(code == 0 and "ok:" in out, "the second piece records with a thread touch", out[-400:])
        with open(tale, "a", encoding="utf-8") as f:
            f.write("\n### Piece 3 — The Name\n\nThe sergeant said it down the line and the Ninth said it back, and he answered to it: Quickstep.\n")
        code, out = run(saga + ["brief", "--tale"], tmp)
        check(code == 0 and f"{tid1}:p3" in out and "THE KEEPSAKE" in out, "the last piece's brief carries the keepsake")
        p3 = {"key": f"{tid1}:p3", "last_beat": "He answered to the name.", "people": [{"id": "darrow", "did": "Answered to the name the Ninth gave him."}]}
        code, out = run(saga + ["record", json.dumps(p3, ensure_ascii=False)], tmp, expect=1)
        check("keepsake" in out, "the last piece without its keepsake is refused")
        p3["keepsake"] = {"name": "Quickstep", "text": "The name the Ninth gave him, for the feet.", "to": "darrow", "mark": "saddle"}
        code, out = run(saga + ["record", json.dumps(p3, ensure_ascii=False)], tmp, expect=1)
        check("mark" in out, "a keepsake mark the shelf cannot draw is refused")
        p3["keepsake"]["mark"] = "word"
        code, out = run(saga + ["record", json.dumps(p3, ensure_ascii=False)], tmp)
        check(code == 0 and "told in full" in out and "ok:" in out, "the last piece records with its keepsake and the tale is told in full", out[-500:])
        world = jload(tmp / "saga/state/world.json")
        check(world["keepsakes"][-1]["to"] == "darrow" and world["keepsakes"][-1].get("lesser") is None and next(t for t in world["tales"] if t["id"] == tid1)["done"] is True,
              "world.json carries the full keepsake and the tale's state")
        led = jload(tmp / "saga/state/_gm/consequences.json")
        check(sum(1 for e in led["entries"] if (e.get("made") or {}).get("scene") == f"tale:{tid1}:p3" and (e.get("due") or [{}])[0].get("when") == "later") == 1,
              "the last piece writes its keepsake's one callback in the ledger")
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; "
                         "print(all(t['fits'][0] <= t['n_pieces'] <= t['fits'][1] for t in saga.tale_plans().values()))"], tmp)
        check(code == 0 and out.strip().endswith("True"), "every tale plan fits its own piece count (its `fits` range holds it)", out[-300:])
        code, out = run(saga + ["brief", "--between", "--with", "hollis-garrow"], tmp)
        check(code == 0 and "kept from the tales" in out and "Quickstep (darrow)" in out, "a block's brief lists the keepsake for an echo")
        code, out = run(darrow + ["recap"], tmp)
        check(code == 0 and "**Works:**" in out, "the weekly recap carries the works", out[-300:])
        code, out = run(["engine/build_site.py"], tmp)
        n_tales = len(list(tmp.glob("saga/chronicle/tales/*.md")))
        check(code == 0 and f"{n_tales} tale" in out, "the site builds with the tale", out[-600:])
        page = page_of(tmp / "docs/darrow/index.html")
        check("Works ·" in page and "What he keeps" in page and "Quickstep" in page, "Darrow's page shows the work and the keepsake")
        check('class="slot kept"' in page and 'class="tally"' in page and 'class="rring"' in page and 'class="tg"' in page, "Darrow's page draws the shelf, the tally, the rank rings and the tree glyphs")
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import records, build_site; print(set(records.KEEPSAKE_MARKS) == build_site.SHELF_MARKS)"], tmp)
        check(code == 0 and out.strip().endswith("True"), "the record's keepsake marks and the shelf's are the same set", out[-200:])
        tale_page = tmp / f"docs/tales/{tale.stem}.html"
        check("Piece 3" in page_of(tale_page), "the tale has its page")
        # a late project: due the Saturday of the week it opened, finished after it; the lesser keepsake
        today = dt.date.fromisoformat(ENV.get("DARROW_TODAY") or dt.date.today().isoformat())
        early = (today - dt.timedelta(days=9)).isoformat()
        code, out = run(darrow + ["project", "open", "Late one", "--tasks", "a", "b", "--date", early], tmp)
        check(code == 0 and "due Sat" in out, "a project is due the Saturday of the week it opens", out[-300:])
        for task in ("1", "2"):
            code, out = run(darrow + ["project", "done", task], tmp)
        check(code == 0 and "LATE" in out, "a project finished after its due day is late", out[-300:])
        code, out = run(saga + ["now"], tmp)
        check("TALE UNBOUND: project late-one" in out, "now names a project with tasks reported and no tale bound")
        code, out = run(saga + ["tale", "bind", "late-one", "--tale", "tale.hollis_table", "--force"], tmp)
        n2 = int((re.search(r"tale (\d+) bound", out) or re.search(r"(\d+)", "0")).group(1))
        tid2 = f"tale{n2:02d}"
        tale2 = next(iter(tmp.glob(f"saga/chronicle/tales/{n2:02d}-*.md")), None)
        check(code == 0 and tale2 is not None, "a finished project can still be bound with --force", out[-300:])
        code, out = run(saga + ["brief", "--tale"], tmp)
        check(code == 0 and f"{tid2}:p1" in out and "lesser" in out, "the brief of a late project's tale names the lesser keepsake ahead", out[-300:])
        with open(tale2, "a", encoding="utf-8") as f:
            f.write("\n### Piece 1 — The Stake\n\nHollis said pay, then, and the table went quiet.\n")
        code, out = run(saga + ["record", json.dumps({"key": f"{tid2}:p1", "last_beat": "The table went quiet.", "people": [{"id": "darrow", "did": "Won the game."}, {"id": "hollis-garrow", "did": "Said pay, then."}]})], tmp)
        check(code == 0 and "ok:" in out, "the late tale's first piece records", out[-400:])
        with open(tale2, "a", encoding="utf-8") as f:
            f.write("\n### Piece 2 — Paid\n\nHollis showed him the stone on the back of the hand, and that was all he paid.\n")
        code, out = run(saga + ["record", json.dumps({"key": f"{tid2}:p2", "last_beat": "That was all he paid.", "people": [{"id": "darrow", "did": "Learned the catch."}],
                                                     "keepsake": {"name": "The stone on the back of the hand", "text": "The catch Hollis showed him, a trick and not a stake.", "to": "darrow"}})], tmp)
        check(code == 0 and "the lesser one" in out and "ok:" in out, "the late tale's last piece records its keepsake as the lesser one", out[-400:])
        world = jload(tmp / "saga/state/world.json")
        check(world["keepsakes"][-1].get("lesser") is True, "world.json marks the lesser keepsake")
        code, out = run(darrow + ["project", "open", "Next", "--tasks", "a", "b"], tmp)
        check(code == 0, "a new project opens once the last is finished", out[-300:])
        code, out = run(darrow + ["project", "drop", "--why", "not this week"], tmp)
        check(code == 0 and "set aside" in out, "a project can be set aside")
        # a work set aside past its day, its tale finished by the next: the pieces earned count, the lesser keepsake carries
        code, out = run(darrow + ["project", "open", "Set aside late", "--tasks", "a", "b", "--date", early], tmp)
        code, out = run(saga + ["tale", "bind", "set-aside-late", "--tale", "tale.two_boys", "--force"], tmp)
        n3 = int((re.search(r"tale (\d+) bound", out) or re.search(r"(\d+)", "0")).group(1))
        tid3 = f"tale{n3:02d}"
        check(code == 0 and n3 > 0, "a third tale binds for the set-aside test", out[-300:])
        code, out = run(darrow + ["project", "done", "1"], tmp)
        code, out = run(darrow + ["project", "drop", "--why", "self-test: late"], tmp)
        check(code == 0 and "past its due day" in out and "lesser keepsake" in out, "a work set aside past its day says its tale keeps the lesser keepsake", out[-300:])
        code, out = run(saga + ["tale", "list"], tmp)
        check(f"{tid3}" in out and "RESTS" in out, "the tale of a work set aside rests, and the list says how to resume it", out[-400:])
        code, out = run(darrow + ["project", "open", "Finish it", "--tasks", "c", "d"], tmp)
        code, out = run(saga + ["tale", "bind", "finish-it"], tmp, expect=None)
        check("rests" in out and "--resume" in out, "a plain bind points at the resting tale first", out[-300:])
        if code == 0:  # undo that plain bind: the resume is what is under test
            pl = jload(tmp / "saga/state/_gm/plan.json")
            gone = [b for b in pl["tales"] if b.get("project") == "finish-it"]
            pl["tales"] = [b for b in pl["tales"] if b.get("project") != "finish-it"]
            (tmp / "saga/state/_gm/plan.json").write_text(json.dumps(pl, ensure_ascii=False, indent=1), encoding="utf-8")
            for b in gone:
                (tmp / b["file"]).unlink(missing_ok=True)
            run(saga + ["project"], tmp)
        code, out = run(saga + ["tale", "bind", "finish-it", "--resume", tid3], tmp)
        check(code == 0 and "resumed" in out and "1 more already earned" in out and "lesser keepsake" in out,
              "--resume moves the tale to the next work, keeps the piece already earned, and carries the lateness", out[-400:])
        code, out = run(saga + ["now"], tmp)
        check(f"TALE OWED: {tid3} piece 1 of 3" in out and "the work it was resumed from" in out, "the piece earned before the drop is still owed, by the earlier work", out[-400:])
        code, out = run(saga + ["brief", "--tale"], tmp)
        check(code == 0 and "RESUMED" in out and "lesser keepsake" in out, "the resumed tale's brief names the resume and the carried lateness", out[-500:])
        code, out = run(saga + ["check"], tmp)
        check(code == 0, "check passes after the tales", out[-600:])

        print("\n# the craft aids: the reread, the Book's register, the dice on the page")
        code, out = run(saga + ["reread"], tmp)
        check(code == 0 and "length:" in out and "opens:" in out and "closes:" in out, "reread prints a block's length and its first and last lines", out[-400:])
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; "
                         "n = saga.reread_notes('He did not answer. She did not look. Nobody spoke. It was not a yes. It was not a no, either. ' * 3, 'scene'); "
                         "print('|'.join(n))"], tmp)
        check(code == 0 and "negation beats" in out and "It was not" in out, "reread names the Book I habits it finds", out[-400:])
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; "
                         "a = saga.reread_notes('He was learning to ask. The lamp flickered. ' * 2, 'scene'); "
                         "b = saga.reread_notes('He asked her the way to the stream, and she told him. ' * 4, 'scene'); "
                         "print(any('growth narrated' in l for l in a), any('stock phrases' in l for l in a), "
                         "any('growth narrated' in l or 'stock phrases' in l for l in b))"], tmp)
        check(code == 0 and out.strip().endswith("True True False"), "the reread names narrated growth and a model's stock phrase, and leaves plain prose alone", out[-300:])
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; "
                         "old = [('ch01:s1', 'The song had a turn in the middle that went down where you expected it to go up. *Hold your mouths till the iron goes by.*')]; "
                         "a = saga.repeat_notes('Then the hall sang it, the tune with a turn in the middle that went down where you expected it to go up.', old); "
                         "b = saga.repeat_notes('The children sang: *Hold your mouths till the iron goes by.* He kept his seat.', old); "
                         "c = saga.repeat_notes('She set the loaf on the cut stump by the lamp. Later she set the loaf on the cut stump by the lamp again.', []); "
                         "d = saga.reread_notes('She looked at him a long moment. He looked back a long moment.', 'scene'); "
                         "print(any('said before' in l for l in a), any('ch01:s1' in l for l in a), b == [], any('said twice in this block' in l for l in c), "
                         "any(l.startswith('habit') and 'a long moment' in l for l in d))"], tmp)
        check(code == 0 and out.strip().endswith("True True True True True"),
              "the reread names a run said in an earlier block and one said twice in the block, leaves a verse sung again alone, and counts 'a long moment'", out[-400:])
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; "
                         "a = saga.reread_notes('Hollis swore at the gate and said something filthy about the cold. ' * 2, 'scene'); "
                         "b = saga.reread_notes('\"Bells take the gate,\" said Hollis. \"And the bloody cold with it.\" He swore an oath to the Sixth. ' * 2, 'scene'); "
                         "print(any(l.startswith('habit: swearing reported') for l in a), any(l.startswith('habit: swearing reported') for l in b))"], tmp)
        check(code == 0 and out.strip().endswith("True False"), "the reread names swearing reported instead of quoted, and leaves a quoted oath and a sworn one alone", out[-300:])
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; "
                         "names = {'smith': {'name': 'Brother Smith', 'aliases': ['the farrier'], 'last_seen': {'place': 'the-house'}}}; by = {'Smith': {'smith'}}; "
                         "r = []\n"
                         "for t, place in [('A farrier from the high holds shoes the ponies; the farrier kneels.', 'the-forest'), "
                         "('Brother Smith, the farrier, comes up the road.', 'the-forest'), ('The farrier is at his forge.', 'the-house')]:\n"
                         "    how = {}; ids = saga.people_in([t], names, by, how); r.append(saga.role_only_elsewhere(ids, how, names, place))\n"
                         "print(r)"], tmp)
        check(code == 0 and out.strip().endswith("[['smith'], [], []]"),
              "a brief leaves out a person named only by a role while the page has them elsewhere, and keeps one named by name or there", out[-400:])
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; "
                         "print(saga.tone_notes([{'n': 1, 'tone': 'warm'}, {'n': 2, 'tone': 'warm'}, {'n': 3, 'tone': ''}], {'tone': ''}))"], tmp)
        check(code == 0 and "no tone" in out and "climax has no tone" in out and "neighbouring" in out, "a week's tones draw notes, never a refusal", out[-400:])
        code, out = run(["-c", "import sys; sys.path.insert(0, 'engine'); import saga; print(isinstance(saga.gm_drift_notes(saga.State()), list))"], tmp)
        check(code == 0 and "True" in out, "check reads the GM character notes for drift the page has overtaken (notes, never a refusal)", out[-300:])
        code, out = run(saga + ["arc", "book2.tone"], tmp)
        check(code == 0 and "register" in out.lower(), "the arc carries a Book's register (book2.tone)", out[-300:])
        probe = ("import sys; sys.path.insert(0, 'engine'); import saga; "
                 "full = saga.gm_character_lines('Rae Thorne', others=['Wren Ashdown'], depth=True, book=2); "
                 "lean = saga.gm_character_lines('Rae Thorne'); "
                 "tale = saga.gm_character_lines('Rae Thorne', others=['Wren Ashdown'], depth=True, past=True, book=2); "
                 "print('FULL', any(l.startswith('The lie:') for l in full), any(l.startswith('Book II:') for l in full), "
                 "any(l.startswith('With Wren:') for l in full), any(l.startswith('With Hollis:') for l in full), any(l.startswith('Book I:') for l in full)); "
                 "print('LEAN', any(l.startswith('The lie:') for l in lean), any(l.startswith('With ') for l in lean)); "
                 "print('TALE', any(l.startswith(('Now:', 'Book ', 'With ', 'Grown')) for l in tale), any(l.startswith('Needs:') for l in tale)); "
                 "print('HIDES', any('Hides' in l or 'Carries' in l or 'calling' in l.lower() for l in full)); "
                 "fond = saga.gm_character_lines('Rae Thorne', regard='fond'); cold = saga.gm_character_lines('Rae Thorne', regard='cold'); "
                 "print('BAND', sum(l.startswith('By regard (fond)') for l in fond), sum(l.startswith('By regard (cold)') for l in cold), fond != cold, "
                 "any(l.startswith('By regard') for l in saga.gm_character_lines('Rae Thorne', regard='fond', past=True))); "
                 "print('SIZE', isinstance(saga.gm_size_notes(saga.State()), list))")
        code, out = run(["-c", probe], tmp)
        check(code == 0 and "FULL True True True False False" in out and "LEAN False False" in out and "TALE False True" in out and "HIDES False" in out and "BAND 1 1 True False" in out and "SIZE True" in out,
              "the brief's depth lines: need, lie, the current Book only, With lines only for who is in the room, the regard band of today; a tale gets no present; never the hides; check measures their size", out[-300:])
        chap_pages = sorted((tmp / "docs/chronicle").glob("0[1-9]*.html"))
        dice_pages = [p_ for p_ in chap_pages if '<details class="dice">' in page_of(p_)]
        check(bool(dice_pages), "a check on the page is one line, its modifiers behind a tap (details.dice)", ", ".join(p_.name for p_ in chap_pages))

        print("the inbox (the ring's sleep, pending until he says so)")
        (tmp / "real/inbox.json").unlink(missing_ok=True)
        with open(tmp / "real/logs/daily_log.csv", encoding="utf-8", newline="") as f:
            logged_night = next((r["date"] for r in reversed(list(csv.DictReader(f))) if (r.get("sleep_min") or "").strip()), None)
        stage = lambda st, a, b, sec: {"stage": st, "start_time": a, "end_time": b, "duration_seconds": sec}
        night = {"session_end_time": "2030-01-02T13:00:00Z", "duration_seconds": 28800, "metadata": {"id": "s-1", "data_origin": "com.ringconn.app"},
                 "stages": [stage("4", "2030-01-02T05:00:00Z", "2030-01-02T07:00:00Z", 7200), stage("STAGE_TYPE_DEEP", "2030-01-02T07:00:00Z", "2030-01-02T08:30:00Z", 5400),
                            stage("1", "2030-01-02T08:30:00Z", "2030-01-02T09:00:00Z", 1800), stage("rem", "2030-01-02T09:00:00Z", "2030-01-02T13:00:00Z", 14400)]}
        nap = {"session_end_time": "2030-01-02T20:30:00Z", "duration_seconds": 1800, "stages": [], "metadata": {"id": "nap"}}
        old = {"session_end_time": f"{logged_night}T12:00:00Z", "duration_seconds": 27000, "stages": [], "metadata": {"id": "old"}} if logged_night else None
        payload = tmp / "payload.json"
        payload.write_text(json.dumps({"timezone": "America/New_York", "sleep": [night, nap] + ([old] if old else [])}), encoding="utf-8")
        code, out = run(darrow + ["inbox", "ingest", str(payload)], tmp)
        check(code == 0 and "pending: sleep-2030-01-02 = 450 min asleep" in out and "skipped: a nap" in out,
              "a night files as pending on the day he woke, as minutes asleep (stages by number or name), a nap left out", out[-400:])
        if old:
            check(f"left alone: {logged_night} already holds" in out, "a night already in the log is left alone", out[-400:])
        code, out = run(darrow + ["inbox"], tmp)
        check(code == 0 and "INBOX: 1 pending" in out and "7h30" in out and "from RingConn" in out and "awake 30 min" in out, "inbox lists the pending night for the session to ask about", out[-400:])
        code, out = run(darrow + ["today"], tmp)
        check("Waiting for his OK: the ring's sleep for" in out, "today names the night waiting for his word", out[-300:])
        run(darrow + ["inbox", "ingest", str(payload)], tmp)
        check(jload(tmp / "real/inbox.json")["items"][0]["value"] == 450, "a session sent twice counts once (by its Health Connect id)")
        payload.write_text(json.dumps({"deleted": [{"type": "sleep", "id": "s-1"}]}), encoding="utf-8")
        code, out = run(darrow + ["inbox", "ingest", str(payload)], tmp)
        check("removed: sleep-2030-01-02" in out and not any(i["status"] == "pending" for i in jload(tmp / "real/inbox.json")["items"]),
              "a session deleted on the phone leaves the inbox", out[-300:])
        payload.write_text(json.dumps({"sleep": [night]}), encoding="utf-8")
        run(darrow + ["inbox", "ingest", str(payload)], tmp)
        code, out = run(darrow + ["show", "daily", "2030-01-02"], tmp)
        check("sleep_min" not in out, "nothing is logged before he confirms", out[-300:])
        code, out = run(darrow + ["inbox", "confirm", "2030-01-02", "455"], tmp)
        code2, shown = run(darrow + ["show", "daily", "2030-01-02"], tmp)
        check(code == 0 and "his number; the ring said 450" in out and "sleep_min: 455" in shown, "confirm writes sleep_min, his own number winning", out + shown[-200:])
        code, out = run(darrow + ["inbox", "ingest", str(payload)], tmp)
        check("left alone: sleep-2030-01-02 is already logged" in out, "a confirmed night is never filed again", out[-300:])
        payload.write_text(json.dumps({"sleep": [{"id": "s-2", "start": "2030-01-03T04:00:00Z", "end": "2030-01-03T12:00:00Z", "stages": {"LIGHT": 20000, "DEEP": 6000}}]}), encoding="utf-8")
        run(darrow + ["inbox", "ingest", str(payload)], tmp)
        code, out = run(darrow + ["inbox", "dismiss", "--why", "test"], tmp)
        code2, shown = run(darrow + ["inbox", "--quiet"], tmp)
        check(code == 0 and "dismissed: sleep-2030-01-03" in out and shown == "", "dismiss writes nothing, and a quiet inbox prints nothing", out + shown)
        run(darrow + ["inbox", "confirm", "2030-01-03"], tmp, expect=1)
        code, out = run(darrow + ["check"], tmp)
        check(code == 0 and out.endswith("all logs look clean"), "the logs are clean after the inbox's round trip", out[-300:])

        print("the swim program (a ladder of milestones; the pool waits on the PT's word)")
        ladder = tmp / "real/swim.json"
        if not ladder.exists():
            skip("no swim program in this repo")
        else:
            sw = jload(ladder)  # a clean ladder, whatever the live one holds
            sw["cleared"] = None
            sw["starts"] = ENV.get("DARROW_TODAY") or dt.date.today().isoformat()
            for st_ in sw["stages"]:
                for m_ in st_["milestones"]:
                    m_["done"] = None
            ladder.write_text(json.dumps(sw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            (tmp / "real/logs/swim_log.csv").write_text("date,session,skill,drill,sets,reps,minutes,rpe,metric,value,notes\n", encoding="utf-8")
            d0 = ENV.get("DARROW_TODAY") or dt.date.today().isoformat()
            ahead = (dt.date.fromisoformat(d0) + dt.timedelta(days=3)).isoformat()
            art = lambda i: next(a for a in jload(tmp / "saga/state/darrow.json")["arts"] if a["id"] == i)
            code, out = run(darrow + ["today", "--date", d0], tmp)
            check("swim home routine (0 of 3 this week" in out, "the home routine is a to-do in Still open, like the morning check", out[-400:])
            sport_before = out.count("sport x")
            code, out = run(darrow + ["swim", "add", json.dumps([
                {"date": d0, "session": "pool", "skill": "", "drill": "water walking", "minutes": 5},
                {"date": d0, "session": "pool", "skill": "breath", "drill": "nose bubbles", "minutes": 10},
                {"date": d0, "session": "pool", "skill": "float", "drill": "supported back float", "minutes": 15},
                {"date": d0, "session": "home", "skill": "breath", "drill": "the hum in the shower", "minutes": 5}])], tmp)
            check(code == 0 and "appended 4" in out, "a pool visit and the home routine go in their own log", out[-300:])
            run(darrow + ["swim", "add", json.dumps({"date": d0, "session": "lake", "skill": "breath"})], tmp, expect=1)
            code, out = run(darrow + ["today", "--date", d0], tmp)
            check("pool visit 30 min" in out and "water practice" in out and out.count("sport x") == sport_before and "Swim: milestones 0 of 20" in out,
                  "today shows the visit and the routine, and a pool day is never a sport session", out[-500:])
            code, out = run(darrow + ["swim", "next"], tmp)
            check(code == 0 and "work toward: Submerge my head without pinching my nose" in out and "Treading water · not yet" in out,
                  "the first session is built from what is ready; a block with nothing ready says what it waits for", out[-600:])
            code, out = run(darrow + ["swim", "home"], tmp)
            check("swim home routine" not in run(darrow + ["today", "--date", d0], tmp)[1], "logged, it leaves Still open")
            bath = jload(tmp / "real/swim.json")["home"]["drills"]["bath_float"]["title"]  # its title is his to reword
            check(code == 0 and f"1. {bath}" in out and out.count(bath) == 1 and "Picture it" in out,
                  "the home routine is built from the milestones that are ready, a shared drill counted once", out[-400:])
            run(darrow + ["swim", "pass", "no_pinch"], tmp, expect=1)
            run(darrow + ["swim", "pass", "no_pinch", "--date", ahead, "--evidence", "x"], tmp, expect=1)
            code, out = run(darrow + ["swim", "pass", "no_pinch", "--date", d0, "--evidence", "three, hands on thighs, chest-deep", "--witness", "a buddy"], tmp)
            check(code == 0 and "1 of 20" in out and "Now ready: Resurface calmly" in out, "a milestone is recorded with its evidence and names what it makes ready", out[-300:])
            run(darrow + ["sync"], tmp)
            with open(tmp / "engine/deeds.csv", encoding="utf-8", newline="") as f:
                mine = [r for r in csv.DictReader(f) if r["date"] == d0]
            check(any(r["deed"] == "Pool visit (logged; not paid)" and r["xp"] == "0" for r in mine)
                  and any(r["deed"] == "A swim milestone (logged; not paid)" for r in mine) and any(r["deed"] == "Water practice at home" and r["xp"] != "0" for r in mine),
                  "before the PT's word the pool is kept and pays nothing; the home routine pays", str([r["deed"] for r in mine]))
            check(art("quiet_under")["rank"] == 0 and art("quiet_under")["sealed_by_first"] and art("quiet_under")["practice"] >= 1,
                  "the Art stays shut, its practice banked", str(art("quiet_under")))
            run(darrow + ["swim", "cleared", "--date", d0, "--evidence", "the PT: the pool is fine, flutter kick only"], tmp)
            code, out = run(darrow + ["sync"], tmp)
            check("ART LEARNED: The Quiet Under" in out and art("quiet_under")["rank"] >= 1 and not art("quiet_under")["sealed_by_first"],
                  "with the PT's word in, the visit and the milestone pay and the Art opens on its own first", out[-500:])
            check(art("swans_feet")["rank"] == 0 and art("swans_feet")["sealed_by_first"] and art("swans_feet")["banked_rank"] >= 1,
                  "the other Art waits for its own first, its practice banked", str(art("swans_feet")))
            code, out = run(darrow + ["sheet"], tmp)
            check("The Quiet Under I" in out and "Swan's Feet (its first)" in out, "the sheet lists the open Art and the banked one", out[-400:])
            code, out = run(darrow + ["swim", "next"], tmp)
            check("work toward: Exhale gently through my nose underwater" in out and "work toward: Submerge my head" not in out,
                  "the next session moves on from a milestone checked off", out[-600:])
            plan_page = page_of(tmp / "real/plan/swim_plan.md")
            check("### The next pool session" in plan_page and "[x] Submerge my head without pinching my nose" in plan_page,
                  "the plan's last section is printed from the ladder", plan_page[-300:])
            code, out = run(darrow + ["swim", "clear", "no_pinch", "--why", "the test's own"], tmp)
            check(code == 0 and "Taken back" in out, "a milestone recorded by mistake is taken back", out[-200:])
            code, out = run(darrow + ["check"], tmp)
            check(code == 0 and out.endswith("all logs look clean"), "the logs are clean after the swim round trip", out[-300:])
    finally:
        if keep:
            print(f"scratch copy kept at {tmp}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    if FAILED:
        print(f"\n{len(FAILED)} failure(s):")
        for f in FAILED:
            print("- " + f)
        sys.exit(1)
    print("\nall tests passed")


if __name__ == "__main__":
    main()
