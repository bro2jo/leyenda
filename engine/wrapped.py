#!/usr/bin/env python3
"""THE UNKNEELING - As Built: the year in review, the third view of the Ledger's trends page (engine/report.py).

Real only, like the page it lives in: it reads the logs through the engine's own readers and nothing under saga/.
Every number, date and quoted word on it is computed here from the logs each time the page is built, so a rebuild
(`python3 engine/report.py`) always shows the latest data; nothing is typed in, and a sheet with no data is left out.

The idea: the plans say what was designed; this is the record of what was built ("as built" is the drawing set a
builder files once the work is done). So it is laid out as a set of drawing sheets (a title block, sheet numbers,
dimension lines, a revision table for the gates) with the notes of the log written over them in red, as a builder
marks up a drawing. Red always means the same thing on a sheet: the left knee, or the one mark the sheet is about.

The year: a calendar year. From December on the page shows the current year; before that, the last year with logs
(so January still shows the year just ended). `report.py --year` picks another.

The rules behind the counts (each is the engine's own reading unless said):
  days          a day is logged when the engine says so; the dial's tick is the rows the logs hold for that day
  marks         one per kind a day carried: knee session, upper, conditioning, throwing, clinic, pool, sauna,
                Game Ready, light therapy, time together; the weekday totals count the six kinds of session
  food          items are counted by name; "Name, variant" joins "Name" when "Name" is logged too; the list leaves
                out anything whose usual serving is under 50 kcal (supplements, sauces, drinks)
  the bike      every `bike` row of the exercise log with its minutes (the lower bound of a range)
  throws        the sport log's reps, a row counted inside another left out; forehand, backhand, overhead and long
                are read from the drill's words
  firsts        the first row of its kind in the logs (a ride, a day without crutches, a throw, an impact, a jog,
                a pool visit, a morning graded 0, a weigh-in at the pre-injury weight), with the note's first clause
  phases        config.json -> rehab.knots: gate N opened Phase N+1; the names are the master plan's headings

Fonts: engine/fonts/ (Barlow Condensed, Barlow Semi Condensed, IBM Plex Mono, Nanum Pen Script; SIL OFL 1.1),
embedded in the page so it still needs no network. Standard library only (Python 3.9+).
"""
import base64
import datetime as dt
import re
import statistics
from collections import Counter
from pathlib import Path

import darrow as E

FONT_DIR = Path(__file__).resolve().parent / "fonts"
FONTS = [  # family in the page, weight, file
    ("WR Cond", 600, "barlow-condensed-600.woff2"), ("WR Cond", 800, "barlow-condensed-800.woff2"),
    ("WR Text", 400, "barlow-semi-condensed-400.woff2"), ("WR Text", 600, "barlow-semi-condensed-600.woff2"),
    ("WR Mono", 400, "ibm-plex-mono-400.woff2"), ("WR Mono", 600, "ibm-plex-mono-600.woff2"),
    ("WR Hand", 400, "nanum-pen-script-400.woff2"),
]
GRADES = ["0", "trace", "1+", "2+", "3+"]
SESSION_MARKS = "KUCTPW"  # knee, upper, conditioning, throwing, clinic, pool
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# ---------------------------------------------------------------- small readers
def clause(text, limit=72):
    """The first clause of a log note, as written: what the row says before its first full stop, colon or semicolon."""
    s = re.split(r";|\.\s|:\s", str(text or "").strip(), maxsplit=1)[0].strip().rstrip(".")
    return s if len(s) <= limit else s[:limit - 1].rstrip() + "…"


def minutes_of(text):
    """Minutes in a duration cell ("8 min", "6-7 min": the lower bound, "5 min 19 s"); None when it names no minutes."""
    m = re.match(r"\s*(\d+(?:\.\d+)?)(?:\s*-\s*\d+(?:\.\d+)?)?\s*min(?:\w*)?(?:\s+(\d+)\s*s)?", str(text or ""))
    if not m:
        return None
    return round(float(m.group(1)) + (int(m.group(2)) / 60 if m.group(2) else 0), 2)


def nice_day(day):
    return f"{MONTHS[day.month - 1]} {day.day}"


def adjunct_kind(a):
    return ("S" if re.search(r"sauna", a, re.I) else "G" if re.search(r"game ?ready|go ready", a, re.I)
            else "H" if re.search(r"lllt|laser|red light|light therap", a, re.I) else "")


def marks_of(rec, fact):
    """One letter per kind the day carried (module docstring: marks)."""
    out = ""
    if rec["knee"] or rec["knee_partial"]:
        out += "K"
    if rec["addons"]:
        out += "U"
    if rec["cond_min"] > 0:
        out += "C"
    if rec["sport"] > 0 or rec["sport_min"] is not None:
        out += "T"
    if rec["pt"]:
        out += "P"
    if fact and fact.get("pool"):
        out += "W"
    for k in "SGH":
        if any(adjunct_kind(a) == k for a in rec["adjunct_list"]):
            out += k
    if rec["together"]:
        out += "R"
    return out


def pick_year(recs, asof):
    years = sorted({r["date"][:4] for r in recs if r["logged"]})
    if not years:
        return asof.year
    cur = str(asof.year)
    if cur in years and (asof.month == 12 or len(years) == 1):
        return asof.year
    past = [y for y in years if y < cur]
    return int(past[-1] if past else years[-1])


def phase_names():
    """Phase number -> its name, from the master plan's own headings ("Phase 5 — Return to Running: Weeks 13–16+")."""
    out = {}
    try:
        for line in Path(E.P["master"]).read_text(encoding="utf-8").splitlines():
            m = re.match(r"#+\s*Phase (\d+)\s*[—–-]\s*([^:]+)", line)
            if m:
                out.setdefault(int(m.group(1)), m.group(2).strip())
    except OSError:
        pass
    return out


def clinic_visit_numbers(year, through):
    """The first and last numbered visit of the year, up to `through`, in the PT notes' headings
    ("## 2026-12-07 (POD 105) — Visit 21")."""
    nums = []
    try:
        for line in Path(E.P["ptnotes"]).read_text(encoding="utf-8").splitlines():
            m = re.match(rf"##\s+({year}-\d\d-\d\d)\b.*?\bVisit (\d+)\b", line)
            if m and m.group(1) <= through.isoformat():
                nums.append(int(m.group(2)))
    except OSError:
        pass
    return (min(nums), max(nums)) if nums else None


# ---------------------------------------------------------------- the year's facts
def collect(cfg, rules, facts, recs, asof, streak, year=None):
    """Everything the sheets show, from the logs. `recs` are report.py's day records, `streak` its streak reader."""
    year = year or pick_year(recs, asof)
    y = str(year)
    yr = [r for r in recs if r["date"].startswith(y)]
    if not yr:
        return None
    by = {r["date"]: r for r in yr}
    first, through = E.d(yr[0]["date"]), E.d(yr[-1]["date"])
    in_span = lambda day: str(day or "").startswith(y) and str(day) <= through.isoformat()  # the year, up to its last day on record
    in_year = lambda r: in_span(r.get("date"))
    pod = lambda day: E.pod(cfg, day)
    stamp = lambda day: {"date": day.isoformat(), "day": nice_day(day), "pod": pod(day)}
    ex = [r for r in E.read_csv("exercise") if in_year(r)]
    food = [r for r in E.read_csv("food") if in_year(r)]
    sport = [r for r in E.read_csv("sport") if in_year(r)]
    swim = [r for r in E.read_csv("swim") if in_year(r)]
    open_day = asof.isoformat() if (asof.isoformat() in by and not by[asof.isoformat()]["closed"]) else None
    out = {"year": year, "first": stamp(first), "through": stamp(through), "complete": through == dt.date(year, 12, 31),
           "procedure": cfg.get("procedure", ""), "days": len(yr), "logged": sum(1 for r in yr if r["logged"])}

    # ---- the dial: every day of the year; a logged day's tick is as long as the rows it holds
    rows_on = Counter(r["date"] for r in ex + food + sport + swim)
    jan1, n_days = dt.date(year, 1, 1), (dt.date(year + 1, 1, 1) - dt.date(year, 1, 1)).days
    doy = lambda day: (day - jan1).days
    marks = []
    for key, label in (("injury_date", "injury"), ("surgery_date", "surgery")):
        if str(cfg.get(key, "")).startswith(y):
            marks.append({"doy": doy(E.d(cfg[key])), "label": label, "day": nice_day(E.d(cfg[key]))})
    marks.append({"doy": doy(first), "label": "the log opens", "day": nice_day(first)})
    out["dial"] = {"n": n_days, "first": doy(first), "through": doy(through), "marks": marks,
                   "rows": [(rows_on[r["date"]] + 1) if r["logged"] else 0 for r in yr]}

    # ---- the record: every day's marks, week by week
    weeks, ws = [], E.week_start(first)
    by_dow, kinds = [0] * 7, Counter()
    while ws <= through:
        row = []
        for i in range(7):
            r = by.get((ws + dt.timedelta(i)).isoformat())
            if not r:
                row.append(None)
                continue
            m = marks_of(r, facts.get(r["date"])) if r["logged"] else "!"
            row.append(m)
            if m != "!":
                by_dow[i] += sum(1 for c in m if c in SESSION_MARKS)
                kinds.update(m)
        weeks.append(row)
        ws += dt.timedelta(7)
    run = streak(yr, "logged")
    visits = clinic_visit_numbers(year, through)
    out["record"] = {
        "week_start": E.week_start(first).isoformat(), "weeks": weeks, "by_dow": by_dow, "kinds": dict(kinds),
        "run": {"best": run["best"], "from": nice_day(E.d(run["best_from"])) if run["best_from"] else "",
                "to": nice_day(E.d(run["best_to"])) if run["best_to"] else "", "live": run["current"] == run["best"]},
        "counts": {"food_items": len(food), "exercise_rows": len(ex), "movements": len({r["exercise"] for r in ex if r.get("exercise")}),
                   "weighins": sum(1 for r in yr if r["weight"] is not None), "graded": sum(1 for r in yr if r["swelling"] is not None),
                   "clinic": sum(1 for r in yr if r["pt"]), "sessions": sum(by_dow)},
        "clinic_numbers": list(visits) if visits else None,
    }

    # ---- the bill of materials: what was eaten, by count
    names = Counter(str(r.get("item") or "").strip() for r in food)
    names.pop("", None)

    def base(name):  # "Name, variant" joins "Name" when "Name" is itself logged
        head = name.rsplit(", ", 1)[0]
        return head if head != name and head in names else name

    merged, kcals, meals_of, variants = Counter(), {}, {}, {}
    for r in food:
        name = str(r.get("item") or "").strip()
        if not name:
            continue
        b = base(name)
        merged[b] += 1
        k = E.num(r.get("kcal"))
        if k is not None:
            kcals.setdefault(b, []).append(k)
        meals_of.setdefault(b, Counter())[str(r.get("meal") or "").strip()] += 1
        if b != name:
            variants.setdefault(b, Counter())[name[len(b) + 2:]] += 1
    counted = [(n, c) for n, c in merged.most_common() if kcals.get(n) and statistics.median(kcals[n]) >= 50]
    eaten = [r for r in yr if r["kcal"] is not None]
    settled = [r for r in eaten if r["date"] != open_day]
    if food or eaten:
        top = []
        for n, c in counted[:5]:
            v = variants.get(n)
            top.append({"item": n, "n": c, "meal": meals_of[n].most_common(1)[0][0],
                        "variant": v.most_common(1)[0][0] if v and v.most_common(1)[0][1] * 2 > c else ""})
        big = max(settled, key=lambda r: r["kcal"]) if settled else None
        since = min((r["date"] for r in food), default=None)
        out["food"] = {
            "top": top, "items": len(food), "different": len(merged),
            "since": nice_day(E.d(since)) if since else "", "weeks": round(((through - E.d(since)).days + 1) / 7, 1) if since else None,
            "kcal": round(sum(r["kcal"] for r in eaten)), "protein": round(sum(r["protein"] or 0 for r in eaten)), "days": len(eaten),
            "big": {"kcal": round(big["kcal"]), "day": nice_day(E.d(big["date"])), "dow": big["dow"]} if big else None,
        }

    # ---- revolutions: every ride
    rides = []
    for r in ex:
        if str(r.get("exercise") or "").strip().lower() != "bike":
            continue
        mins = minutes_of(r.get("hold_or_duration"))
        if mins is None:
            continue
        mi = re.search(r"(\d+(?:\.\d+)?)\s*mi\b", str(r.get("notes") or ""))
        rides.append({"date": r["date"], "day": nice_day(E.d(r["date"])), "pod": pod(E.d(r["date"])), "min": mins,
                      "mi": float(mi.group(1)) if mi else None, "note": clause(r.get("notes"))})
    if rides:
        longest = max(rides, key=lambda x: x["min"])
        with_mi = [x["mi"] for x in rides if x["mi"] is not None]
        out["bike"] = {"rides": [{"min": x["min"], "day": x["day"]} for x in rides], "n": len(rides),
                       "minutes": round(sum(x["min"] for x in rides)), "first": rides[0], "longest": longest,
                       "miles": round(sum(with_mi), 1) if with_mi else None, "miles_rides": len(with_mi),
                       "common": [{"min": m, "n": n} for m, n in Counter(round(x["min"]) for x in rides).most_common(2) if n >= 4]}

    # ---- flight paths: every throw
    throws, sessions = [], set()
    for r in sport:
        reps = E.num(r.get("reps"))
        drill, notes = str(r.get("drill") or ""), str(r.get("notes") or "")
        sessions.add(r["date"])
        if not reps or re.search(r"counted within|same \d+ throws", notes, re.I):
            continue
        fh, bh = bool(re.search(r"\bFH\b|flick|forehand", drill, re.I)), bool(re.search(r"\bBH\b|backhand", drill, re.I))
        kind = ("long" if r.get("skill") == "hucks" else "over" if r.get("skill") == "overheads" or re.search(r"scoober|hammer", drill, re.I)
                else "both" if fh == bh else "fh" if fh else "bh")
        throws.append({"date": r["date"], "kind": kind, "n": int(reps), "off": bool(re.search(r"off-hand", drill, re.I)), "drill": clause(drill, 60)})
    if throws:
        kinds_n = Counter()
        for t in throws:
            if t["kind"] == "both":
                kinds_n["fh"] += t["n"] - t["n"] // 2
                kinds_n["bh"] += t["n"] // 2
            else:
                kinds_n[t["kind"]] += t["n"]
        f = throws[0]
        out["throws"] = {"rows": [{"k": t["kind"], "n": t["n"], "o": t["off"], "s": t["date"]} for t in throws],
                         "total": sum(t["n"] for t in throws), "sessions": len(sessions), "by": dict(kinds_n),
                         "first": {**stamp(E.d(f["date"])), "n": f["n"], "drill": f["drill"]},
                         "sport": cfg.get("sport", {}).get("name", "")}

    # ---- the mornings: the swelling grade, day by day
    graded = [r for r in yr if r["swelling"] is not None]
    if graded:
        g_of = lambda r: GRADES.index(r["swelling"])
        def run_at_most(grade):  # mornings in a row, ending now, graded `grade` or less; an ungraded morning ends it
            n = 0
            for r in reversed(yr):
                if r["swelling"] is None:
                    if r["date"] == open_day:
                        continue
                    break
                if g_of(r) > grade:
                    break
                n += 1
            return n
        quiet, zero_run = run_at_most(1), run_at_most(0)
        by_month = {}
        for r in graded:
            by_month.setdefault(int(r["date"][5:7]), Counter())[g_of(r)] += 1
        pains = [r["pain"] for r in yr if r["pain"] is not None]
        zero_from = next((r for r in graded if g_of(r) == 0), None)
        out["mornings"] = {
            "days": [None if r["swelling"] is None else g_of(r) for r in yr], "graded": len(graded),
            "counts": {GRADES[g]: n for g, n in sorted(Counter(g_of(r) for r in graded).items())},
            "zero": sum(1 for r in graded if g_of(r) == 0), "quiet_run": quiet, "zero_run": zero_run,
            "months": [{"month": MONTHS[m - 1], "grade": GRADES[min(c, key=lambda g: (-c[g], g))], "n": sum(c.values())} for m, c in sorted(by_month.items())],
            "pain": {"n": len(pains), "zero": sum(1 for p in pains if p == 0)},
            "first_zero": stamp(E.d(zero_from["date"])) if zero_from else None,
        }

    # ---- measured: range of motion and force (clinic numbers, as recorded)
    sets = [g for g in E.measurement_sets(cfg) if g["date"] == "pre-op" or in_span(g["date"])]

    def when(g):
        return {"date": g["date"], "day": "pre-op" if g["date"] == "pre-op" else nice_day(E.d(g["date"])),
                "pod": None if g["date"] == "pre-op" else pod(E.d(g["date"])), "method": g["method"], "source": g["source"]}

    flex = [g for g in sets if g["metric"] == "flex_deg" and g["L"] is not None]
    post = [g for g in flex if g["date"] != "pre-op"]
    if post:
        pre = next((g for g in flex if g["date"] == "pre-op"), None)
        best = {}
        for g in post:  # one reading a day: the active one when the day has it, else the day's highest
            rank = ("active" in g["method"].lower(), g["L"])
            if g["date"] not in best or rank > best[g["date"]][0]:
                best[g["date"]] = (rank, g)
        best = {k: v[1] for k, v in best.items()}
        series = [{**when(g), "deg": g["L"]} for g in best.values()]
        ext = [{**when(g), "deg": g["L"]} for g in sets if g["metric"] == "ext_deg" and g["L"] is not None]
        out["flexion"] = {"series": series, "first": series[0], "latest": series[-1],
                          "preop": {"L": pre["L"], "R": pre["R"]} if pre else None, "extension": ext}
    force = []
    for metric, label in (("quad_lb", "Quad"), ("ham_lb", "Hamstring")):
        ms = [g for g in sets if g["metric"] == metric and g["L"] is not None and g["R"] is not None]
        if len(ms) >= 2:
            a, b = ms[0], ms[-1]
            force.append({"metric": metric, "label": label, "unit": ms[0]["unit"],
                          "sets": [{**when(g), "L": g["L"], "R": g["R"], "lsi": round(g["lsi"], 1) if g["lsi"] is not None else None} for g in ms],
                          "gain_pct": round((b["L"] / a["L"] - 1) * 100) if a["L"] else None, "gain": round(b["L"] - a["L"], 1),
                          "ahead": b["L"] > b["R"]})
    if force:
        out["force"] = force
    squat = [g for g in sets if g["metric"] == "sl_squat_reps" and g["L"] is not None]
    if len(squat) >= 2:
        out["squat"] = [{**when(g), "L": g["L"], "R": g["R"]} for g in squat]

    # ---- load: the weigh-ins
    weighs = [r for r in yr if r["weight"] is not None]
    if len(weighs) >= 2:
        before = cfg.get("athlete", {}).get("pre_injury_weight_lb")
        crossed = next((r for r in weighs if before and r["weight"] >= before), None)
        lo, hi = min(weighs, key=lambda r: r["weight"]), max(weighs, key=lambda r: r["weight"])
        out["weight"] = {
            "points": [{"doy": doy(E.d(r["date"])), "lb": r["weight"]} for r in weighs], "n": len(weighs),
            "first": {**stamp(E.d(weighs[0]["date"])), "lb": weighs[0]["weight"]}, "last": {**stamp(E.d(weighs[-1]["date"])), "lb": weighs[-1]["weight"]},
            "low": {**stamp(E.d(lo["date"])), "lb": lo["weight"]}, "high": {**stamp(E.d(hi["date"])), "lb": hi["weight"]},
            "before": before, "crossed": {**stamp(E.d(crossed["date"])), "lb": crossed["weight"], "doy": doy(E.d(crossed["date"]))} if crossed and crossed is not weighs[0] else None,
        }

    # ---- the sequence of work: firsts and gates, in order
    seq = []

    def add(day, kind, title, quote="", detail="", gate=False):
        seq.append({**stamp(day), "kind": kind, "title": title, "quote": quote, "detail": detail, "gate": gate})

    if rides:
        f = rides[0]
        m = f["min"]
        add(E.d(f["date"]), "ride", "The log opens" if E.d(f["date"]) == first else "First ride in the log", f["note"],
            f"bike, {int(m) if m == int(m) else m} min")
    free = next((r for r in yr if r["crutches"].lower().startswith("none")), None)
    if free and any(r["crutches"] and not r["crutches"].lower().startswith("none") for r in yr if r["date"] < free["date"]):
        add(E.d(free["date"]), "walk", "First day without crutches", clause(free["crutches"]))
    if throws:
        f = out["throws"]["first"]
        add(E.d(f["date"]), "throw", "First throws", "", f"{f['n']} × {f['drill']}")
    hit = next((r for r in ex if r.get("block") in ("landing", "plyo")), None)
    if hit:
        add(E.d(hit["date"]), "impact", "First impact", clause(hit.get("notes")), str(hit.get("exercise") or ""))
    jog = next((r for r in ex if str(r.get("exercise") or "").strip().lower() == "jog"), None)
    if jog:
        add(E.d(jog["date"]), "jog", "First jog", clause(jog.get("notes")))
    pool = next((r for r in swim if r.get("session") == "pool"), None)
    if pool:
        add(E.d(pool["date"]), "pool", "First pool visit", clause(pool.get("notes")))
    if out.get("mornings", {}).get("first_zero"):
        add(E.d(out["mornings"]["first_zero"]["date"]), "zero", "First morning graded 0", "", "no swelling")
    if out.get("weight", {}).get("crossed"):
        c = out["weight"]["crossed"]
        add(E.d(c["date"]), "weight", f"Back over {out['weight']['before']:g} lb", "", f"{c['lb']:g} lb; the weight before the injury")
    names_of = phase_names()
    for k in cfg.get("rehab", {}).get("knots", []):
        day = E.d(k["date"]) if str(k.get("date", "")).startswith(y) else None
        if day and first <= day <= through:
            phase = int(k["knot"]) + 1  # gate N opens Phase N+1 (config.json -> rehab.knot_gates)
            add(day, "phase", f"Phase {phase}", "", names_of.get(phase, ""), gate=True)
    seq.sort(key=lambda s: (s["date"], not s["gate"]))
    out["sequence"] = seq

    # ---- also built: what the year held beside the knee
    also = {}
    together = [r for r in yr if r["together"]]
    if together:
        also["together"] = {"n": len(together), "days": [nice_day(E.d(r["date"])) for r in together]}
    works = []
    for p in E.load_projects().get("projects", []):
        done = [t for t in p.get("tasks", []) if in_span(t.get("done"))]
        if in_span(p.get("done")):
            works.append({"title": p["title"], "done": nice_day(E.d(p["done"])), "tasks": len(p.get("tasks", [])), "of": len(p.get("tasks", []))})
        elif done and p.get("status") == "live":
            works.append({"title": p["title"], "done": "", "tasks": len(done), "of": len(p.get("tasks", []))})
    if works:
        also["works"] = works
    nights = [(r, int(float(r["sleep_min"]))) for r in yr if r["sleep_min"]]
    if nights:
        goal = cfg.get("sleep_targets", {}).get("min_per_night")
        best = max(nights, key=lambda t: t[1])
        also["sleep"] = {"nights": len(nights), "avg": round(sum(m for _, m in nights) / len(nights)), "since": nice_day(E.d(nights[0][0]["date"])),
                         "best": {"min": best[1], "day": nice_day(E.d(best[0]["date"]))},
                         "at_goal": sum(1 for _, m in nights if goal and m >= goal), "goal": goal}
    heat = {k: kinds.get(k, 0) for k in "SGH" if kinds.get(k)}
    if heat:
        also["recovery"] = heat
    if out["record"]["counts"]["clinic"]:
        also["clinic"] = {"n": out["record"]["counts"]["clinic"], "numbers": out["record"]["clinic_numbers"]}
    if swim:
        visits_ = sorted({r["date"] for r in swim if r.get("session") == "pool"})
        home = [r for r in swim if r.get("session") == "home"]
        water = {"visits": len(visits_), "home": len({r["date"] for r in home})}
        if pool:
            water["first"] = {**stamp(E.d(pool["date"])), "min": E.num(pool.get("minutes"))}
        under = next((r for r in home if E.num(r.get("sets")) and E.num(r.get("value")) and "second" in str(r.get("metric") or "").lower()), None)
        if under:
            water["under"] = {"rounds": int(E.num(under["sets"])), "seconds": E.num(under["value"]), "day": nice_day(E.d(under["date"])), "drill": clause(under.get("drill"), 60)}
        also["water"] = water
    if also:
        out["also"] = also
    return out


# ---------------------------------------------------------------- the fonts, inside the page
def font_css():
    faces = []
    for family, weight, name in FONTS:
        p = FONT_DIR / name
        if not p.exists():
            continue  # the page falls back to the system's faces
        data = base64.b64encode(p.read_bytes()).decode("ascii")
        faces.append(f'@font-face{{font-family:"{family}";font-weight:{weight};font-style:normal;font-display:swap;'
                     f'src:url(data:font/woff2;base64,{data}) format("woff2");}}')
    return "\n".join(faces)


# ---------------------------------------------------------------- the sheets: styles
CSS = r"""
/* As Built: the year as a set of drawing sheets. Grounds: drafting vellum, blueprint, canary trace, one red sheet.
   Ink for linework, red for the markup (the left knee, or the one mark a sheet is about). One sheet a screen:
   a frame, a title block, the drawing. Type: a condensed engineering gothic, a mono for schedules, a marker hand. */
.wr { container-type: inline-size;
  margin-inline: calc(-1 * max(16px, env(safe-area-inset-left, 0px))) calc(-1 * max(16px, env(safe-area-inset-right, 0px)));
  --w-vellum: #EDF0EA; --w-ink: #17202E; --w-blue: #17407F; --w-pale: #E6EFFA; --w-red: #D4232B; --w-coral: #FF8370; --w-canary: #F3D958;
  --f-cond: "WR Cond", "Arial Narrow", "Roboto Condensed", system-ui, sans-serif;
  --f-text: "WR Text", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --f-mono: "WR Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  --f-hand: "WR Hand", "Bradley Hand", "Segoe Print", cursive; }
html.wr-on { scroll-snap-type: y proximity; scroll-padding-top: var(--wr-top, 54px); }
html.wr-on .tabs { margin-bottom: 0; }
html.wr-on .bar { padding-bottom: 0; margin-inline: calc(-1 * max(16px, env(safe-area-inset-left, 0px))) calc(-1 * max(16px, env(safe-area-inset-right, 0px)));
  padding-inline: max(16px, env(safe-area-inset-left, 0px)) max(16px, env(safe-area-inset-right, 0px)); }
@media (min-width: 540px) { .wr { max-width: 460px; margin-inline: auto; } }  /* a phone's column on a wide screen */
html.wr-on .wrap { padding-bottom: 20px; }
html.wr-on .head, html.wr-on .foot { display: none; }
html.wr-on body { background: var(--bg); }
.sh { position: relative; display: flex; flex-direction: column; padding: 9px; overflow: hidden; scroll-snap-align: start;
  min-height: calc(100vh - var(--wr-top, 54px)); min-height: calc(100svh - var(--wr-top, 54px));
  background-color: var(--s-bg); color: var(--s-fg); font-family: var(--f-text); font-size: 16px; line-height: 1.35;
  background-image: linear-gradient(var(--s-grid2) 1px, transparent 1px), linear-gradient(90deg, var(--s-grid2) 1px, transparent 1px),
    linear-gradient(var(--s-grid) 1px, transparent 1px), linear-gradient(90deg, var(--s-grid) 1px, transparent 1px);
  background-size: 60px 60px, 60px 60px, 12px 12px, 12px 12px; background-position: 9px 9px; }
.sh.v { --s-bg: var(--w-vellum); --s-fg: var(--w-ink); --s-fg2: #47525F; --s-hair: rgba(23,32,46,.42); --s-mark: var(--w-red); --s-grid: rgba(60,150,195,.15); --s-grid2: rgba(60,150,195,.24); }
.sh.b { --s-bg: var(--w-blue); --s-fg: var(--w-pale); --s-fg2: #B9CCE8; --s-hair: rgba(230,239,250,.5); --s-mark: var(--w-coral); --s-grid: rgba(255,255,255,.05); --s-grid2: rgba(255,255,255,.1); }
.sh.y { --s-bg: var(--w-canary); --s-fg: var(--w-ink); --s-fg2: #4A4720; --s-hair: rgba(23,32,46,.45); --s-mark: var(--w-red); --s-grid: rgba(23,32,46,.045); --s-grid2: rgba(23,32,46,.085); }
.sh.r { --s-bg: var(--w-red); --s-fg: #fff; --s-fg2: #FFE1DE; --s-hair: rgba(255,255,255,.6); --s-mark: var(--w-ink); --s-grid: rgba(255,255,255,.07); --s-grid2: rgba(255,255,255,.12); }
.sh-fr { flex: 1; display: flex; flex-direction: column; border: 1.5px solid var(--s-fg); min-height: 0; }
.sh-in { flex: 1; display: flex; flex-direction: column; gap: 12px; padding: 14px 14px 16px; position: relative; min-width: 0; }
.tb { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; border-top: 1.5px solid var(--s-fg); font: 600 11px/1 var(--f-cond); letter-spacing: .14em; text-transform: uppercase; }
.tb span { padding: 9px 10px 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.tb span + span { border-left: 1.5px solid var(--s-fg); }
.w-tag { display: flex; justify-content: space-between; gap: 10px; font: 600 12px/1.2 var(--f-cond); letter-spacing: .16em; text-transform: uppercase; color: var(--s-fg2); }
.w-big { margin: 0; font: 800 clamp(96px, 34cqw, 210px)/.8 var(--f-cond); letter-spacing: -.015em; font-variant-numeric: lining-nums; text-wrap: nowrap; }
.w-big.mid { font-size: clamp(76px, 25cqw, 160px); }
.w-big small, .w-big .u { font-size: .34em; font-weight: 600; letter-spacing: .01em; color: var(--s-fg2); margin-left: .12em; }
.w-big.red, .red { color: var(--s-mark); }
.w-h { margin: 0; font: 800 clamp(34px, 12cqw, 76px)/.9 var(--f-cond); text-transform: uppercase; letter-spacing: .005em; text-wrap: balance; }
.w-lede { margin: 0; font: 400 17px/1.36 var(--f-text); max-width: 33em; text-wrap: pretty; }
.w-lede b { font-weight: 600; }
.w-note { margin: 0; font: 400 10.5px/1.5 var(--f-mono); letter-spacing: .02em; text-transform: uppercase; color: var(--s-fg2); }
.w-hand { font: 400 25px/1.02 var(--f-hand); color: var(--s-mark); margin: 0; }
.w-rule { border: 0; border-top: 1.5px solid var(--s-fg); margin: 0; }
.w-grow { flex: 1; min-height: 0; }
.w-mid { margin-block: auto; }
.dw { display: block; width: 100%; height: auto; overflow: visible; }
.dw text { font-family: var(--f-mono); font-size: 9.5px; fill: var(--s-fg2); }
.dw text.fg { fill: var(--s-fg); }
.dw text.halo { paint-order: stroke; stroke: var(--s-bg); stroke-width: 3px; stroke-linejoin: round; }
.dw text.hand { font-family: var(--f-hand); font-size: 22px; fill: var(--s-mark); }
.dw text.cn { font-family: var(--f-cond); font-weight: 800; fill: var(--s-fg); }
.dw text.cl { font-family: var(--f-cond); font-weight: 600; fill: var(--s-fg2); letter-spacing: .12em; }
.dw text.mk-t { fill: var(--s-mark); }
.dw .ln { stroke: var(--s-fg); fill: none; stroke-width: 1.2; stroke-linecap: round; stroke-linejoin: round; }
.dw .hair { stroke: var(--s-hair); fill: none; stroke-width: .8; }
.dw .dash { stroke-dasharray: 4 3; }
.dw .rd { stroke: var(--s-mark); fill: none; stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.dw .f-fg { fill: var(--s-fg); stroke: none; }
.dw .f-mk { fill: var(--s-mark); stroke: none; }
.dw .f-bg { fill: var(--s-bg); }

/* the cover */
.cover .sh-in { gap: 6px; }
.cv-tape { position: absolute; inset: 0; pointer-events: none; }
.cv-tape svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.cv-title { position: relative; margin: 6px 0 0 23%; display: flex; flex-direction: column; font: 800 27cqw/.83 var(--f-cond); text-transform: uppercase; letter-spacing: -.01em; }
.cv-title .out { color: transparent; -webkit-text-stroke: 1.6px var(--s-fg); letter-spacing: .01em; }
.cv-meta { position: absolute; right: 14px; bottom: 12px; width: 47%; display: grid; gap: 6px; text-align: right; justify-items: end; }
.cv-meta .w-lede { font-size: 15px; line-height: 1.25; }
.cv-meta b { font: 800 30px/1 var(--f-cond); display: block; }

/* the record: one row a week */
.mx { display: grid; grid-template-columns: 34px repeat(7, minmax(0, 1fr)); border-top: 1.5px solid var(--s-fg); }
.mx > div { min-height: 23px; display: flex; align-items: center; justify-content: center; gap: 2px; flex-wrap: wrap; padding: 2px 0; border-bottom: 1px solid var(--s-hair); min-width: 0; }
.mx .hd { font: 600 11px/1 var(--f-cond); letter-spacing: .12em; color: var(--s-fg2); min-height: 20px; border-bottom: 1.5px solid var(--s-fg); }
.mx .wk { justify-content: flex-start; font: 400 9px/1 var(--f-mono); color: var(--s-fg2); }
.mx .c + .c { border-left: 1px solid var(--s-hair); }
.mx .c.out { background: repeating-linear-gradient(135deg, transparent 0 4px, var(--s-hair) 4px 4.6px); opacity: .45; }
.mx .dot { width: 3px; height: 3px; border-radius: 50%; background: var(--s-fg2); opacity: .7; }
.mx .tot { font: 800 19px/1 var(--f-cond); border-bottom: 0; border-top: 1.5px solid var(--s-fg); margin-top: -1px; min-height: 30px; }
.mx .tot.wk { font: 600 9px/1.1 var(--f-cond); letter-spacing: .08em; text-transform: uppercase; }
.mx .tot.top { color: var(--s-mark); position: relative; }
.mx .tot.top::after { content: ""; position: absolute; inset: 2px 12%; border: 1.8px solid var(--s-mark); border-radius: 50% 46% 52% 44%; transform: rotate(-6deg); }
.mx.tight > div { min-height: 15px; padding: 1px 0; gap: 1px; }
.mx.tight .gl { width: 7px; height: 7px; }
.gl { width: 10px; height: 10px; flex: none; overflow: visible; }
.gl * { stroke: currentColor; fill: none; stroke-width: 1.5; stroke-linecap: round; stroke-linejoin: round; }
.gl .f { fill: currentColor; stroke: none; }
.lg { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 5px 14px; font: 400 10.5px/1.2 var(--f-mono); text-transform: uppercase; letter-spacing: .02em; }
.lg span { display: flex; align-items: center; gap: 7px; min-width: 0; }
.lg b { margin-left: auto; font-weight: 600; }
.rc-top { display: flex; align-items: flex-end; gap: 12px; }
.rc-top .w-lede { padding-bottom: 6px; }
.rc-top.stack { flex-direction: column; align-items: flex-start; gap: 10px; }
.rc-top.stack .w-lede { padding-bottom: 0; }

/* bill of materials */
.bm-1 { display: grid; gap: 4px; }
.bm-1 .nm { font: 800 clamp(26px, 9cqw, 54px)/.92 var(--f-cond); text-transform: uppercase; text-wrap: balance; }
.bm-1 .w-hand { transform: rotate(-2deg); transform-origin: left; margin-top: 4px; }
/* a schedule: the readings behind a drawing */
.sch { display: grid; grid-template-columns: auto auto minmax(0, 1fr); border-top: 1.5px solid var(--s-fg); font: 400 10.5px/1.2 var(--f-mono); text-transform: uppercase; letter-spacing: .02em; }
.sch > * { padding: 5px 12px 4px 0; border-bottom: 1px solid var(--s-hair); color: var(--s-fg2); }
.sch b { font-weight: 600; color: var(--s-fg); text-align: right; }
.sch .hd { font: 600 10px/1.2 var(--f-cond); letter-spacing: .14em; border-bottom: 1.5px solid var(--s-fg); }
.sch .rd, .sch b.rd { color: var(--s-mark); }
.bm { display: grid; grid-template-columns: 46px minmax(0, 1fr); border-top: 1.5px solid var(--s-fg); }
.bm > div { padding: 7px 0 6px; border-bottom: 1px solid var(--s-hair); }
.bm .q { font: 800 30px/1 var(--f-cond); }
.bm .i { font: 600 17px/1.08 var(--f-cond); text-transform: uppercase; letter-spacing: .01em; padding-top: 9px; }
.bm .i small { display: block; font: 400 9.5px/1.4 var(--f-mono); letter-spacing: .02em; color: var(--s-fg2); margin-top: 2px; }
.st3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; }
.st3 div { display: grid; gap: 2px; align-content: start; }
.st3 b { font: 800 clamp(24px, 8.2cqw, 46px)/.95 var(--f-cond); }
.st3 span { font: 400 9.5px/1.35 var(--f-mono); text-transform: uppercase; color: var(--s-fg2); }

/* the sequence of work */
.sq { list-style: none; margin: 0; padding: 0; position: relative; display: grid; }
.sq::before { content: ""; position: absolute; left: 70px; top: 4px; bottom: 4px; border-left: 1.5px solid var(--s-fg); }
.sq li { display: grid; grid-template-columns: 58px 26px minmax(0, 1fr); align-items: start; padding: 9px 0 11px; position: relative; }
.sq li::before { content: ""; position: absolute; left: 64px; top: 30px; width: 13px; border-top: 1.5px solid var(--s-fg); }
.sq .n { grid-column: 1; text-align: right; font: 800 38px/.9 var(--f-cond); padding-top: 8px; }
.sq .n small { display: block; font: 600 9.5px/1 var(--f-cond); letter-spacing: .14em; color: var(--s-fg2); margin-bottom: 2px; }
.sq .x { grid-column: 3; display: grid; gap: 2px; padding-top: 8px; min-width: 0; }
.sq .d { font: 400 10px/1.2 var(--f-mono); text-transform: uppercase; color: var(--s-fg2); }
.sq .t { font: 800 22px/1 var(--f-cond); text-transform: uppercase; letter-spacing: .01em; }
.sq .e { font: 400 14px/1.3 var(--f-text); color: var(--s-fg2); }
.sq .w-hand { font-size: 26px; margin-top: 2px; transform: rotate(-1.2deg); transform-origin: left; }
.sq li.z .n { font-size: 26px; padding-top: 12px; }
.sq li.z .t { font-size: 17px; color: var(--s-fg2); }
.sq li.g::before { border-color: var(--s-mark); width: 19px; border-top-width: 2.5px; }
.sq li.g .n { color: var(--s-mark); }
.stamp { justify-self: start; max-width: calc(100% - 8px); display: grid; gap: 3px; padding: 7px 12px 6px; border: 2.5px solid var(--s-mark); outline: 1px solid var(--s-mark); outline-offset: 2px; color: var(--s-mark);
  transform: rotate(-2.4deg); transform-origin: left center; margin: 4px 0 2px 2px; border-radius: 2px; }
.stamp b { font: 800 24px/.95 var(--f-cond); text-transform: uppercase; letter-spacing: .04em; }
.stamp span { font: 600 10.5px/1.1 var(--f-cond); text-transform: uppercase; letter-spacing: .14em; }

/* also built */
.al { display: grid; border-top: 1.5px solid var(--s-fg); }
.al > div { display: grid; grid-template-columns: minmax(96px, 30%) minmax(0, 1fr); gap: 12px; align-items: start; padding: 10px 0 11px; border-bottom: 1px solid var(--s-hair); }
.al .q { font: 800 clamp(44px, 14.5cqw, 84px)/.82 var(--f-cond); text-wrap: nowrap; }
.al .q small { font-size: .42em; font-weight: 600; color: var(--s-fg2); margin-left: .08em; }
.al .x { display: grid; gap: 4px; padding-top: 2px; min-width: 0; }
.al .t { font: 800 17px/1.05 var(--f-cond); text-transform: uppercase; letter-spacing: .03em; }
.al .e { font: 400 14px/1.32 var(--f-text); color: var(--s-fg2); }
.al .m { font: 400 9.5px/1.5 var(--f-mono); text-transform: uppercase; color: var(--s-fg2); }
.al .w-hand { font-size: 23px; }
.al .rings { display: flex; flex-wrap: wrap; gap: 5px; color: var(--s-mark); }
.al .rings .gl { width: 17px; height: 17px; }

/* the record sheet (the poster) */
.sh.poster .sh-in { padding: 0; gap: 0; }
.poster-act { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-top: 1.5px solid var(--s-fg); }
.poster-act button { font: 600 13px/1 var(--f-cond); letter-spacing: .14em; text-transform: uppercase; color: var(--s-bg); background: var(--s-fg); border: 0; padding: 11px 14px 10px; min-height: 40px; cursor: pointer; border-radius: 2px; }
.poster-act button:focus-visible { outline: 2px solid var(--s-mark); outline-offset: 2px; }
.poster-act span { font: 400 10px/1.35 var(--f-mono); text-transform: uppercase; color: var(--s-fg2); }

/* motion: a sheet drafts itself as it comes into view; without the observer, or with reduced motion, it is simply there */
.wr .a-up { transition: opacity .55s ease, transform .7s cubic-bezier(.2,.7,.2,1); transition-delay: calc(var(--i, 0) * 80ms); }
.wr.anim .ob:not(.in) .a-up, .wr.anim .ob:not(.in).a-up { opacity: 0; transform: translateY(16px); }
.wr .a-draw { stroke-dasharray: 1; stroke-dashoffset: 0; transition: stroke-dashoffset 1.1s cubic-bezier(.3,.6,.2,1); transition-delay: calc(var(--i, 0) * 1ms); }
.wr.anim .ob:not(.in) .a-draw { stroke-dashoffset: 1; }
.wr .a-fade { transition: opacity .7s ease; transition-delay: calc(var(--i, 0) * 1ms); }
.wr.anim .ob:not(.in) .a-fade { opacity: 0; }
.wr .a-grow { transform-box: fill-box; transform-origin: left center; transition: transform .7s cubic-bezier(.2,.7,.2,1); transition-delay: calc(var(--i, 0) * 1ms); }
.wr.anim .ob:not(.in) .a-grow { transform: scaleX(0); }
.wr .a-pop { transform-box: fill-box; transform-origin: center; transition: transform .45s cubic-bezier(.3,1.4,.5,1), opacity .3s ease; transition-delay: calc(var(--i, 0) * 1ms); }
.wr.anim .ob:not(.in) .a-pop { transform: scale(0); opacity: 0; }
.wr .a-write { transition: clip-path .8s steps(14, end), opacity .2s ease; transition-delay: calc(var(--i, 0) * 80ms + 350ms); clip-path: inset(-20% -5% -20% -5%); }
.wr.anim .ob:not(.in) .a-write { clip-path: inset(-20% 105% -20% -5%); opacity: 0; }
.wr .a-stamp { transition: transform .32s cubic-bezier(.3,1.5,.5,1), opacity .12s ease; transition-delay: calc(var(--i, 0) * 80ms + 250ms); }
.wr.anim .ob:not(.in) .a-stamp, .wr.anim .ob:not(.in).a-stamp { opacity: 0; transform: rotate(-9deg) scale(1.7); }
.wr .a-swing { transform-box: view-box; transition: transform 1.5s cubic-bezier(.3,.7,.2,1) .25s; }
.wr.anim .ob:not(.in) .a-swing { transform: rotate(calc(var(--rot, 0) * -1deg)); }
@media (prefers-reduced-motion: reduce) { .wr * { transition: none !important; } html.wr-on { scroll-snap-type: none; } }
"""


# ---------------------------------------------------------------- the sheets: drawing (inside report.py's script; its helpers el, svg, stext, DOWS are in scope)
JS = r"""
  // ---- As Built: the year's sheets. engine/wrapped.py computes every number; this only draws them.
  var WR = DATA.wrapped;
  var WMON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var WMOTION = 'IntersectionObserver' in window && !(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var WDEG = Math.PI / 180;
  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function wFmt(v, dec) { return Number(v).toLocaleString('en-US', { minimumFractionDigits: dec || 0, maximumFractionDigits: dec || 0 }); }
  function wG(v) { return String(Math.round(v * 10) / 10); }
  function wDay(iso, k) { var d = new Date(iso + 'T12:00:00'); d.setDate(d.getDate() + (k || 0)); return d; }
  function wHm(min) { return Math.floor(min / 60) + ' h ' + pad2(Math.round(min % 60)); }
  function wRand(seed) { var a = seed >>> 0; return function () { a = (a + 0x6D2B79F5) >>> 0; var t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  function wSvg(w, h, label) { var s = svg('svg', { viewBox: '0 0 ' + w + ' ' + h, role: 'img', 'aria-label': label }); s.setAttribute('class', 'dw'); return s; }
  function wT(p, x, y, str, cls, anchor, size) { var t = stext(p, x, y, str, cls, anchor); if (size) t.style.fontSize = size + 'px'; return t; }
  function wI(node, i) { node.style.setProperty('--i', i); return node; }
  function wAdd(parent) { for (var i = 1; i < arguments.length; i++) if (arguments[i]) parent.appendChild(arguments[i]); return parent; }
  function wP(cls, text, i) { var p = el('p', cls, text); if (i != null) wI(p, i); return p; }
  function wCnt(v, dec, pre, suf) {
    var s = el('span', 'cnt', (pre || '') + wFmt(v, dec) + (suf || ''));
    s.setAttribute('data-v', v); s.setAttribute('data-d', dec || 0); s.setAttribute('data-p', pre || ''); s.setAttribute('data-s', suf || '');
    return s;
  }
  function wCount(node) {
    var v = +node.getAttribute('data-v'), d = +node.getAttribute('data-d'), p = node.getAttribute('data-p'), sfx = node.getAttribute('data-s'), t0 = null;
    function step(t) { if (t0 == null) t0 = t; var k = Math.min(1, (t - t0) / 1100), e = 1 - Math.pow(1 - k, 3); node.textContent = p + wFmt(v * e, d) + sfx; if (k < 1) requestAnimationFrame(step); }
    requestAnimationFrame(step);
  }
  // the symbols: one per kind of thing a day carried
  var WGLYPH = {
    K: [['path', { d: 'M8 1.5 L3 5.5 L8.5 9' }], ['circle', { cx: 3, cy: 5.5, r: 1.3, 'class': 'f' }]],
    U: [['path', { d: 'M1.5 5 H8.5 M2.6 2.4 V7.6 M7.4 2.4 V7.6' }]],
    C: [['circle', { cx: 5, cy: 5, r: 3.7 }], ['circle', { cx: 5, cy: 5, r: 0.9, 'class': 'f' }]],
    T: [['path', { d: 'M1.3 8.6 Q3.2 1.4 8 3' }], ['circle', { cx: 8.3, cy: 3.1, r: 1.3, 'class': 'f' }]],
    P: [['path', { d: 'M5 1.4 V8.6 M1.4 5 H8.6' }]],
    W: [['path', { d: 'M.8 6 Q2.9 2.6 5 6 T9.2 6' }]],
    S: [['rect', { x: 2, y: 2, width: 6, height: 6, 'class': 'f' }]],
    G: [['rect', { x: 2, y: 2, width: 6, height: 6 }]],
    H: [['rect', { x: 2, y: 2, width: 6, height: 6 }], ['circle', { cx: 5, cy: 5, r: 1, 'class': 'f' }]],
    R: [['circle', { cx: 3.6, cy: 5, r: 2.7 }], ['circle', { cx: 6.4, cy: 5, r: 2.7 }]]
  };
  var WKIND = [['K', 'knee session'], ['U', 'upper'], ['C', 'conditioning'], ['T', 'throwing'], ['P', 'clinic'], ['W', 'pool'], ['S', 'sauna'], ['G', 'Game Ready'], ['H', 'light therapy'], ['R', 'together']];
  function wGlyph(k) { var s = svg('svg', { viewBox: '0 0 10 10', 'aria-hidden': 'true' }); s.setAttribute('class', 'gl' + (k === 'R' ? ' red' : '')); (WGLYPH[k] || []).forEach(function (p) { svg(p[0], p[1], s); }); return s; }
  function wSheet(ground, title, tag, right) {
    var a = el('article', 'sh ob ' + ground), fr = el('div', 'sh-fr'), inn = el('div', 'sh-in');
    a.setAttribute('aria-label', title);
    if (tag) { var t = el('div', 'w-tag'); t.appendChild(el('span', '', tag)); if (right) t.appendChild(el('span', '', right)); inn.appendChild(t); }
    fr.appendChild(inn); a.appendChild(fr);
    return { el: a, fr: fr, body: inn, title: title };
  }
  function wTop(big, lede) { var t = el('div', 'rc-top a-up'); t.appendChild(big); if (lede) t.appendChild(lede); return t; }
  function wBig(cls) { var p = el('p', 'w-big' + (cls ? ' ' + cls : '')); for (var i = 1; i < arguments.length; i++) p.appendChild(typeof arguments[i] === 'string' ? el('small', '', arguments[i]) : arguments[i]); return p; }

  // 01 the cover: the whole year down a ruler
  function wCover() {
    var s = wSheet('b cover', 'Cover', 'The Ledger · record drawings', 'Through ' + WR.through.day);
    var holder = el('div', 'cv-tape'); s.body.appendChild(holder);
    var t = el('h2', 'cv-title a-up');
    wAdd(t, el('span', '', 'As'), el('span', '', 'built'), el('span', 'out', String(WR.year)));
    s.body.appendChild(t);
    var meta = el('div', 'cv-meta a-up'); wI(meta, 6);
    var lede = el('p', 'w-lede'); lede.appendChild(el('b', '', WR.logged + ' days on record'));
    if (WR.procedure) lede.appendChild(document.createTextNode(WR.procedure + '.'));
    wAdd(meta, lede, el('p', 'w-note', 'One line a day. Its length is the rows logged that day.'));
    s.body.appendChild(meta);
    s.after = function () {
      var W = holder.clientWidth, H = holder.clientHeight, D = WR.dial, top = 36, bot = 10, x0 = 46, n = D.n;
      if (!W || !H) return;
      t.style.fontSize = ''; t.style.marginLeft = '';
      var g = svg('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'Every day of ' + WR.year + ' down a ruler: nothing on record before ' + WR.first.day + ', then one line a day' });
      g.setAttribute('class', 'dw'); holder.replaceChildren(g);
      var dh = (H - top - bot) / n;
      function y(d) { return top + (d + 0.5) * dh; }
      var early = y(D.first) < t.offsetTop + t.offsetHeight + 8;  // a year logged from its start: the bars share the title's rows
      if (early) { t.style.marginLeft = '48%'; t.style.fontSize = '17cqw'; }
      else {
        var room = y(D.marks[0].doy) - 30 - t.offsetTop;
        if (t.offsetHeight > room) t.style.fontSize = Math.max(44, parseFloat(getComputedStyle(t).fontSize) * room / t.offsetHeight) + 'px';
      }
      svg('line', { x1: x0, x2: x0, y1: top, y2: H - bot, 'class': 'ln' }, g);
      for (var m = 0; m < 12; m++) {
        var d0 = Math.round((Date.UTC(WR.year, m, 1) - Date.UTC(WR.year, 0, 1)) / 864e5), yy = top + d0 * dh;
        svg('line', { x1: x0 - 12, x2: x0, y1: yy, y2: yy, 'class': 'ln' }, g);
        wT(g, x0 - 16, yy + 11, WMON[m].toUpperCase(), '', 'end');
      }
      var ticks = '';
      for (var d = 0; d < n; d++) if (d < D.first || d > D.through) ticks += 'M' + (d < D.first ? x0 - 4 : x0) + ' ' + y(d).toFixed(1) + 'h4';
      svg('path', { d: ticks, 'class': 'hair' }, g);
      var max = Math.max.apply(null, D.rows), L = W * (early ? 0.28 : 0.38);
      D.rows.forEach(function (r, i) {
        if (!r) return;
        var yy = y(D.first + i), ln = svg('line', { x1: x0 + 3, x2: x0 + 3 + Math.max(2, L * r / max), y1: yy, y2: yy, 'class': 'ln a-grow' }, g);
        ln.style.strokeWidth = Math.max(0.9, Math.min(2.4, dh * 0.62)); wI(ln, 350 + i * 9);
      });
      D.marks.forEach(function (mk, j) {
        var yy = y(mk.doy), last = j === D.marks.length - 1;
        var ln = svg('line', { x1: x0 - 12, x2: W - 6, y1: yy, y2: yy, 'class': 'rd a-draw', pathLength: 1 }, g);
        ln.style.strokeWidth = 1.2; wI(ln, 200 + j * 250);
        wI(wT(g, W - 6, last ? yy + 19 : yy - 6, mk.day + ' · ' + mk.label, 'hand a-fade', 'end'), 700 + j * 250);
      });
    };
    return s;
  }

  // 02 general notes: every day's marks, a row a week
  function wRecord() {
    var R = WR.record, s = wSheet('v', 'General notes', 'General notes', WR.first.day + ' to ' + WR.through.day);
    var all = WR.logged === WR.days, lede = el('p', 'w-lede');
    lede.appendChild(el('b', '', all ? 'Every day since ' + WR.first.day + ' has an entry.' : 'days logged since ' + WR.first.day + '.'));
    if (R.run.best > 1) lede.appendChild(document.createTextNode(' The longest run: ' + R.run.best + ' days, ' + R.run.from + ' to ' + R.run.to + (R.run.live && !WR.complete ? ', and still going.' : '.')));
    s.body.appendChild(wTop(wBig('', wCnt(WR.logged, 0), '/' + WR.days), lede));
    var mx = el('div', 'mx a-up' + (R.weeks.length > 20 ? ' tight' : '')); wI(mx, 2);
    mx.appendChild(el('div', 'hd wk', ''));
    DOWS.forEach(function (d) { mx.appendChild(el('div', 'hd c', d.charAt(0))); });
    R.weeks.forEach(function (row, wi) {
      var d0 = wDay(R.week_start, wi * 7);
      mx.appendChild(el('div', 'wk', (d0.getMonth() + 1) + '/' + d0.getDate()));
      row.forEach(function (m) {
        var c = el('div', 'c' + (m == null ? ' out' : ''));
        if (m === '') c.appendChild(el('i', 'dot'));
        else if (m && m !== '!') m.split('').forEach(function (k) { c.appendChild(wGlyph(k)); });
        mx.appendChild(c);
      });
    });
    var max = Math.max.apply(null, R.by_dow), tops = R.by_dow.filter(function (v) { return v === max; }).length;
    mx.appendChild(el('div', 'tot wk', 'Sessions'));
    R.by_dow.forEach(function (v) { mx.appendChild(el('div', 'tot c' + (v === max && tops === 1 ? ' top' : ''), String(v))); });
    s.body.appendChild(mx);
    if (tops === 1 && max > 0) {
      var names = ['Sundays', 'Mondays', 'Tuesdays', 'Wednesdays', 'Thursdays', 'Fridays', 'Saturdays'];
      var hn = wP('w-hand a-write', names[R.by_dow.indexOf(max)] + ' carried the most.'); hn.style.transform = 'rotate(-1.5deg)'; hn.style.marginTop = '-4px';
      s.body.appendChild(hn);
    }
    var lg = el('div', 'lg a-up'); wI(lg, 4);
    WKIND.forEach(function (k) { var n = R.kinds[k[0]]; if (!n) return; var sp = el('span'); wAdd(sp, wGlyph(k[0]), document.createTextNode(k[1]), el('b', '', String(n))); lg.appendChild(sp); });
    var sp = el('span'); var dot = el('i', 'dot'); dot.style.cssText = 'display:inline-block;width:3px;height:3px;border-radius:50%;background:currentColor;margin:0 3.5px'; wAdd(sp, dot, document.createTextNode('logged, no session')); lg.appendChild(sp);
    s.body.appendChild(lg);
    var c = R.counts;
    s.body.appendChild(wP('w-note a-up', 'One row a week, Sunday to Saturday; one mark for each thing a day carried. Behind them: ' + wFmt(c.food_items) + ' food items, ' + wFmt(c.exercise_rows) + ' exercise rows across ' + c.movements + ' movements, ' + c.weighins + ' weigh-ins, ' + c.graded + ' graded mornings.', 5));
    return s;
  }

  // 03 bill of materials: what the year ran on
  function wMaterials() {
    var F = WR.food; if (!F || !F.top.length) return null;
    var s = wSheet('y', 'Bill of materials', 'Bill of materials', 'Qty · item');
    s.body.appendChild(wP('w-lede a-up', 'What the year ran on, by count.'));
    var a = F.top[0], one = el('div', 'bm-1 a-up'); wI(one, 1);
    wAdd(one, wBig('', wCnt(a.n, 0), '×'), el('div', 'nm', a.item + (a.variant ? ' · ' + a.variant : '')));
    if (F.weeks) one.appendChild(wP('w-hand a-write', 'about ' + wG(a.n / F.weeks) + ' a week since ' + F.since + ', most often at ' + a.meal));
    s.body.appendChild(one);
    if (F.top.length > 1) {
      var bm = el('div', 'bm a-up'); wI(bm, 3);
      F.top.slice(1).forEach(function (it) {
        var i = el('div', 'i', it.item + (it.variant ? ' · ' + it.variant : '')); i.appendChild(el('small', '', 'most often at ' + it.meal));
        wAdd(bm, el('div', 'q', String(it.n)), i);
      });
      s.body.appendChild(bm);
    }
    var st = el('div', 'st3 a-up'); wI(st, 4);
    [[wFmt(F.kcal), 'kcal over ' + F.days + ' days of totals'], [wFmt(F.protein) + ' g', 'protein'], [wFmt(F.different), 'different things, ' + wFmt(F.items) + ' items in all']].forEach(function (x) {
      var d = el('div'); wAdd(d, el('b', '', x[0]), el('span', '', x[1])); st.appendChild(d);
    });
    s.body.appendChild(st);
    if (F.big) s.body.appendChild(wP('w-note a-up', 'The biggest day: ' + wFmt(F.big.kcal) + ' kcal, ' + F.big.dow + ' ' + F.big.day + '. Items counted by name; anything under 50 kcal a serving is left off the list.', 5));
    return s;
  }

  // 04 revolutions: every ride a circle, its circumference its minutes
  function wBike() {
    var B = WR.bike; if (!B) return null;
    var s = wSheet('b', 'The bike', 'Detail · the bike', B.n + ' rides');
    s.body.appendChild(el('h2', 'w-h a-up', 'Revolutions'));
    var Wv = 360, rmax = 145, base = 24 + 2 * rmax, mx = B.longest.min, cx = Wv / 2, sy = base + 112;
    var g = wSvg(Wv, sy + 16, B.n + ' rides drawn as circles sitting on one line, from ' + wG(B.first.min) + ' minutes to ' + wG(mx) + ' minutes; below, every ride in order');
    function r(m) { return rmax * m / mx; }
    svg('line', { x1: 16, x2: Wv - 16, y1: base, y2: base, 'class': 'hair' }, g);
    B.rides.map(function (x, i) { return { min: x.min, i: i }; }).sort(function (p, q) { return q.min - p.min; }).forEach(function (x) {
      var c = svg('circle', { cx: cx, cy: base - r(x.min), r: r(x.min), 'class': 'ln a-draw', pathLength: 1 }, g);
      c.style.strokeWidth = 0.9; c.style.strokeOpacity = 0.5; wI(c, 150 + x.i * 30);
    });
    wI(svg('circle', { cx: cx, cy: base - r(mx), r: r(mx), 'class': 'rd a-draw', pathLength: 1 }, g), 150 + B.n * 30);
    wI(svg('circle', { cx: cx, cy: base - r(B.first.min), r: r(B.first.min), 'class': 'rd a-draw', pathLength: 1 }, g), 150);
    wI(wT(g, cx, 14, B.longest.day + ': ' + wG(mx) + ' min', 'hand a-fade', 'middle'), 400 + B.n * 30);
    var note = B.first.day + ': ' + wG(B.first.min) + ' min' + (B.first.note ? '. “' + B.first.note + '”' : '');
    wI(wT(g, 10, base + 36, note, 'hand a-fade', 'start'), 500);
    var ar = svg('path', { d: 'M' + (cx - 46) + ' ' + (base + 21) + ' Q' + (cx - 30) + ' ' + (base + 6) + ' ' + (cx - r(B.first.min) - 3) + ' ' + (base - r(B.first.min) + 4), 'class': 'rd a-fade' }, g);
    ar.style.strokeWidth = 1.3; wI(ar, 500);
    // the same rides in order: a bar each
    var x0 = 16, bw = (Wv - 32) / B.n, hmax = 46;
    svg('line', { x1: x0, x2: Wv - 16, y1: sy, y2: sy, 'class': 'hair' }, g);
    B.rides.forEach(function (x, i) {
      var red = i === 0 || x === B.rides.filter(function (q) { return q.min === mx; })[0];
      var ln = svg('line', { x1: x0 + (i + 0.5) * bw, x2: x0 + (i + 0.5) * bw, y1: sy, y2: sy - Math.max(2, hmax * x.min / mx), 'class': (red ? 'rd' : 'ln') + ' a-draw', pathLength: 1 }, g);
      ln.style.strokeWidth = Math.min(4, bw * 0.55); ln.style.strokeLinecap = 'butt'; wI(ln, 700 + i * 25);
    });
    wT(g, x0, sy + 13, 'EVERY RIDE, IN ORDER', 'fg', 'start');
    wT(g, Wv - 16, sy + 13, B.first.day.toUpperCase() + ' TO ' + B.rides[B.n - 1].day.toUpperCase(), '', 'end');
    s.body.appendChild(g);
    var lede = el('p', 'w-lede');
    lede.appendChild(el('b', '', 'minutes on the bike, over ' + B.n + ' rides.'));
    if (B.miles) lede.appendChild(document.createTextNode(' ' + wG(B.miles) + ' mi on the ' + B.miles_rides + ' rides that logged a distance.'));
    var top = wTop(wBig('mid', wCnt(B.minutes, 0)), lede); wI(top, 3); s.body.appendChild(top);
    var usual = (B.common || []).map(function (c) { return c.n + ' at ' + c.min + ' min'; }).join(', ');
    s.body.appendChild(wP('w-note a-up', 'Each ride is one circle; its circumference is its minutes. Rides of the same length draw over each other' + (usual ? ' (' + usual + ')' : '') + '.', 5));
    return s;
  }

  // 05 flight paths: every throw a line
  function wThrows() {
    var T = WR.throws; if (!T) return null;
    var s = wSheet('v', 'Throwing', 'Detail · throwing', T.sessions + ' sessions');
    var lede = el('p', 'w-lede'); lede.appendChild(el('b', '', 'throws.'));
    lede.appendChild(document.createTextNode(' The first, ' + T.first.day + ' (day ' + T.first.pod + '): ' + T.first.n + ' × ' + T.first.drill + '.'));
    s.body.appendChild(wTop(wBig('mid', wCnt(T.total, 0)), lede));
    var Wv = 360, Hv = 432, ox = 180, oy = 396, g = wSvg(Wv, Hv, T.total + ' throws drawn as lines from one point: forehands to the right, backhands to the left, overheads up the middle, the long ones longest');
    T.rows.forEach(function (row, ri) {
      var rnd = wRand(977 * (ri + 1));
      for (var j = 0; j < row.n; j++) {
        var k = row.k === 'both' ? (j % 2 ? 'bh' : 'fh') : row.k, a, dist, curve;
        if (k === 'long') { a = rnd() * 40 - 20; dist = 332 + rnd() * 40; curve = (rnd() - 0.5) * 110; }
        else if (k === 'over') { a = rnd() * 18 - 9; dist = 170 + rnd() * 150; curve = (rnd() - 0.5) * 30; }
        else { a = 12 + rnd() * 46; dist = Math.min(150 + rnd() * 170, (112 + rnd() * 44) / Math.sin(a * WDEG)); curve = (rnd() - 0.5) * 90; if (k === 'bh') a = -a; }
        var ex = ox + dist * Math.sin(a * WDEG), ey = oy - dist * Math.cos(a * WDEG);
        var qx = (ox + ex) / 2 - (ey - oy) / dist * curve, qy = (oy + ey) / 2 + (ex - ox) / dist * curve;
        var p = svg('path', { d: 'M' + ox + ' ' + oy + ' Q' + qx.toFixed(1) + ' ' + qy.toFixed(1) + ' ' + ex.toFixed(1) + ' ' + ey.toFixed(1), 'class': (k === 'long' ? 'rd' : 'ln') + (k === 'over' ? ' a-fade' : ' a-draw') }, g);
        p.style.strokeWidth = k === 'long' ? 1 : 0.7; p.style.strokeOpacity = k === 'long' ? 0.85 : row.o ? 0.3 : 0.55;
        if (k === 'over') p.style.strokeDasharray = '3 2.5'; else p.setAttribute('pathLength', 1);
        wI(p, 200 + ri * 45 + j * 5);
      }
    });
    svg('circle', { cx: ox, cy: oy, r: 4, 'class': 'f-fg' }, g);
    if (T.by.bh) wT(g, 2, oy - 4, 'BACKHAND · ' + T.by.bh, 'fg', 'start');
    if (T.by.fh) wT(g, Wv - 2, oy - 4, 'FOREHAND · ' + T.by.fh, 'fg', 'end');
    if (T.by.over) wT(g, ox, oy + 22, 'OVERHEAD (DASHED) · ' + T.by.over, 'fg', 'middle');
    if (T.by.long) wI(wT(g, Wv - 4, 20, T.by.long + ' long ones', 'hand a-fade', 'end'), 1500);
    g.classList.add('w-mid'); s.body.appendChild(g);
    s.body.appendChild(wP('w-note a-up', 'One line a throw, as the sport log counts them. Left and right are the side of the release; a fainter line is the off hand. The shapes are drawn, not measured.', 5));
    return s;
  }

  // 06 mornings: the swelling grade, a circle a day
  function wMornings() {
    var M = WR.mornings; if (!M) return null;
    var s = wSheet('b', 'Mornings', 'Survey · the knee, every morning', M.graded + ' graded');
    var lede = el('p', 'w-lede'); lede.appendChild(el('b', '', 'mornings graded zero swelling.'));
    if (M.zero_run >= 3) lede.appendChild(document.createTextNode(' The last ' + M.zero_run + ' mornings in a row all read zero.'));
    else if (M.quiet_run >= 3) lede.appendChild(document.createTextNode(' The last ' + M.quiet_run + ' mornings in a row were all trace or less.'));
    s.body.appendChild(wTop(wBig('', wCnt(M.zero, 0)), lede));
    var cols = 10, cell = 31.6, gut = 44, n = M.days.length, rows = Math.ceil(n / cols), RAD = [1.9, 6, 12, 14.4, 15.4];
    var g = wSvg(gut + cols * cell, rows * cell + 4, 'One circle a morning since ' + WR.first.day + ': large circles for swelling at the start, then dots for none');
    M.days.forEach(function (gr, i) {
      var cx = gut + (i % cols + 0.5) * cell, cy = (Math.floor(i / cols) + 0.5) * cell + 2, node;
      if (i % cols === 0) { var d0 = wDay(WR.first.date, i); wT(g, 0, cy + 3, WMON[d0.getMonth()].toUpperCase() + ' ' + d0.getDate()); }
      if (gr == null) node = svg('line', { x1: cx - 3, x2: cx + 3, y1: cy, y2: cy, 'class': 'hair a-fade' }, g);
      else if (gr === 0) node = svg('circle', { cx: cx, cy: cy, r: RAD[0], 'class': 'f-fg a-pop' }, g);
      else { node = svg('circle', { cx: cx, cy: cy, r: RAD[gr], 'class': 'rd a-pop' }, g); node.style.strokeWidth = 1.5; node.style.fill = 'var(--s-mark)'; node.style.fillOpacity = gr >= 2 ? 0.24 : 0; }
      wI(node, 150 + i * 14);
    });
    var gw = wAdd(el('div', 'a-up w-mid'), g); wI(gw, 2); s.body.appendChild(gw);
    var bits = M.months.map(function (m) { return m.month + ' ' + m.grade; }).join(' · ');
    s.body.appendChild(wP('w-note a-up', 'One circle a morning, ten to a row; the bigger the circle, the higher the grade (0 · trace · 1+). A dash was not graded. The most common grade each month: ' + bits + '.', 4));
    if (M.pain.n) s.body.appendChild(wP('w-lede a-up', 'Morning pain read 0 on ' + M.pain.zero + ' of the ' + M.pain.n + ' mornings it was recorded.', 5));
    return s;
  }

  // 07 flexion: the goniometer
  function wFlexion() {
    var F = WR.flexion; if (!F) return null;
    var s = wSheet('v', 'Flexion', 'Detail A · flexion, left knee', 'Goniometer');
    var a = F.first, b = F.latest, pre = F.preop && F.preop.L != null ? F.preop : null;
    var txt = (F.series.length > 1 ? wG(a.deg) + '° on ' + a.day + ' (day ' + a.pod + '). ' : '') + wG(b.deg) + '° on ' + b.day + ' (day ' + b.pod + ').';
    if (pre && b.deg > pre.L) txt += ' That is ' + wG(b.deg - pre.L) + '° past the ' + wG(pre.L) + '° ' + (pre.R === pre.L ? 'both knees' : 'it') + ' measured before surgery.';
    s.body.appendChild(wTop(wBig('red', wCnt(b.deg, 0, '', '°')), wP('w-lede', txt)));
    var Wv = 360, Hv = 250, kx = 140, ky = 220, R = 130, g = wSvg(Wv, Hv, 'A protractor with the knee at its centre: the shin at ' + wG(b.deg) + ' degrees of bend');
    function P(th, r) { return [kx - r * Math.cos(th * WDEG), ky - r * Math.sin(th * WDEG)]; }
    function seg(th, r0, r1, cls) { var p = P(th, r0), q = P(th, r1); return svg('line', { x1: p[0].toFixed(1), y1: p[1].toFixed(1), x2: q[0].toFixed(1), y2: q[1].toFixed(1), 'class': cls }, g); }
    svg('line', { x1: 4, x2: 290, y1: ky, y2: ky, 'class': 'hair' }, g);
    var e = P(165, R);
    svg('path', { d: 'M' + (kx - R) + ' ' + ky + ' A' + R + ' ' + R + ' 0 0 1 ' + e[0].toFixed(1) + ' ' + e[1].toFixed(1), 'class': 'ln' }, g);
    for (var th = 0; th <= 165; th += 5) {
      seg(th, R, R + (th % 30 === 0 ? 10 : th % 10 === 0 ? 6 : 3), 'ln').style.strokeWidth = 0.9;
      if (th % 30 === 0 && th > 0 && th < 150) { var lp = P(th, R + 20); wT(g, lp[0], lp[1] + 3, th + '°', '', 'middle'); }
    }
    seg(0, 0, R, 'hair dash');
    wT(g, kx - R + 4, ky + 13, 'straight', '', 'start');
    var thigh = svg('line', { x1: kx, y1: ky, x2: 282, y2: ky, 'class': 'ln' }, g); thigh.style.strokeWidth = 7;
    wT(g, 226, ky + 16, 'THIGH', '', 'middle');
    var seen = {}, labels = [];
    if (pre) { seg(pre.L, 0, R, 'ln dash').style.strokeWidth = 1; labels.push({ deg: pre.L, text: wG(pre.L) + '° PRE-OP', cls: '' }); seen[pre.L] = 1; }
    F.series.forEach(function (p) {
      if (p.date === b.date || seen[p.deg]) return; seen[p.deg] = 1;
      seg(p.deg, 0, R, 'hair').style.strokeWidth = 1.2; labels.push({ deg: p.deg, text: wG(p.deg) + '° ' + p.day.toUpperCase(), cls: '' });
    });
    labels.push({ deg: b.deg, text: wG(b.deg) + '° ' + b.day.toUpperCase(), cls: 'mk-t' });
    var sw = svg('g', { 'class': 'a-swing' }, g); sw.style.setProperty('--rot', b.deg); sw.style.transformOrigin = kx + 'px ' + ky + 'px';
    var end = P(b.deg, R), shin = svg('line', { x1: kx, y1: ky, x2: end[0].toFixed(1), y2: end[1].toFixed(1), 'class': 'rd' }, sw); shin.style.strokeWidth = 7;
    svg('circle', { cx: end[0].toFixed(1), cy: end[1].toFixed(1), r: 4.5, 'class': 'f-mk' }, sw);
    var joint = svg('circle', { cx: kx, cy: ky, r: 8.5, 'class': 'ln f-bg' }, g); joint.style.strokeWidth = 2.2;
    labels.sort(function (p, q) { return P(p.deg, R)[1] - P(q.deg, R)[1]; });
    var prev = -99;
    labels.forEach(function (lb, i) {
      var p = P(lb.deg, R + 3), yy = Math.max(p[1] + 3, prev + 13); prev = yy;
      svg('path', { d: 'M' + p[0].toFixed(1) + ' ' + p[1].toFixed(1) + ' L288 ' + (yy - 3), 'class': 'hair a-fade' }, g);
      var t = wT(g, 292, yy, lb.text, (lb.cls || 'fg') + ' a-fade', 'start', 9); if (lb.cls) t.style.fontWeight = 600; wI(t, 900 + i * 120);
    });
    var gw = wAdd(el('div', 'a-up w-mid'), g); wI(gw, 2); s.body.appendChild(gw);
    var sch = el('div', 'sch a-up'); wI(sch, 4);
    wAdd(sch, el('span', 'hd', 'Reading'), el('span', 'hd', 'Flexion'), el('span', 'hd', 'How'));
    if (pre) wAdd(sch, el('span', '', 'Before surgery'), el('b', '', wG(pre.L) + '°'), el('span', '', pre.R != null ? 'right ' + wG(pre.R) + '°' : ''));
    F.series.forEach(function (p) {
      var last = p.date === b.date;
      wAdd(sch, el('span', last ? 'rd' : '', p.day + ' · day ' + p.pod), el('b', last ? 'rd' : '', wG(p.deg) + '°'), el('span', '', p.method || ''));
    });
    s.body.appendChild(sch);
    s.body.appendChild(wP('w-note a-up', 'One reading a day: the active one where the day has one.', 5));
    if (F.extension && F.extension.length) s.body.appendChild(wP('w-note a-up', 'Extension, left, as recorded: ' + F.extension.map(function (x) { return (x.deg > 0 ? '+' : x.deg < 0 ? '−' : '') + wG(Math.abs(x.deg)) + '° ' + x.day; }).join(' · ') + '.', 5));
    return s;
  }

  // 08 force: left against right
  function wForce() {
    var F = WR.force; if (!F) return null;
    var best = F.slice().sort(function (p, q) { return q.gain_pct - p.gain_pct; })[0], a = best.sets[0], b = best.sets[best.sets.length - 1];
    var s = wSheet('r', 'Force', 'Detail B · force, left against right', 'Dynamometer');
    var txt = 'Left ' + best.label.toLowerCase() + ': ' + wG(a.L) + ' lb ' + (a.date === 'pre-op' ? 'before surgery' : 'on ' + a.day) + ', ' + wG(b.L) + ' lb on ' + b.day + '.' + (best.ahead ? ' It now reads above the right (' + wG(b.R) + ' lb).' : '');
    var top = wTop(wBig('', wCnt(best.gain_pct, 0, best.gain_pct >= 0 ? '+' : '', '%')), wP('w-lede', txt)); top.classList.add('stack'); s.body.appendChild(top);
    var all = []; F.forEach(function (m) { m.sets.forEach(function (x) { all.push(x.L, x.R); }); });
    var lo = Math.floor((Math.min.apply(null, all) - 4) / 5) * 5, hi = Math.ceil((Math.max.apply(null, all) + 4) / 5) * 5, PH = 140;
    var g = wSvg(360, F.length * PH, 'Left and right strength at each test: the left line rises to meet the right');
    F.forEach(function (m, pi) {
      var y0 = pi * PH + 22, ph = 84, xa = 138, xb = 318, n = m.sets.length;
      function X(i) { return xa + (xb - xa) * i / (n - 1); }
      function Y(v) { return y0 + ph * (1 - (v - lo) / (hi - lo)); }
      if (pi) svg('line', { x1: 0, x2: 360, y1: pi * PH - 2, y2: pi * PH - 2, 'class': 'hair' }, g);
      wT(g, 0, y0 + 14, m.label.toUpperCase(), 'cn', 'start', 25);
      wT(g, 0, y0 + 56, (m.gain_pct >= 0 ? '+' : '') + m.gain_pct + '%', 'cn', 'start', 44);
      wT(g, 0, y0 + 72, 'LEFT, ' + wG(m.sets[0].L) + ' TO ' + wG(m.sets[n - 1].L) + ' LB', 'fg', 'start', 9);
      var dr = '', dl = '';
      m.sets.forEach(function (x, i) { dr += (i ? ' L' : 'M') + X(i).toFixed(1) + ' ' + Y(x.R).toFixed(1); dl += (i ? ' L' : 'M') + X(i).toFixed(1) + ' ' + Y(x.L).toFixed(1); });
      var pr = svg('path', { d: dr, 'class': 'rd a-draw', pathLength: 1 }, g); pr.style.strokeWidth = 2; wI(pr, 300 + pi * 300);
      var pl = svg('path', { d: dl, 'class': 'ln a-draw', pathLength: 1 }, g); pl.style.strokeWidth = 4; wI(pl, 600 + pi * 300);
      m.sets.forEach(function (x, i) {
        var up = x.L >= x.R, anchor = i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle', xx = X(i) + (i === 0 ? -4 : i === n - 1 ? 4 : 0);
        svg('circle', { cx: X(i), cy: Y(x.R), r: 3.2, 'class': 'f-mk' }, g);
        svg('circle', { cx: X(i), cy: Y(x.L), r: 4.6, 'class': 'f-fg' }, g);
        wT(g, xx, Y(x.L) + (up ? -9 : 18), wG(x.L), 'cn', anchor, 15);
        wT(g, xx, Y(x.R) + (up ? 17 : -8), wG(x.R), 'cn mk-t', anchor, 13);
        wT(g, xx, y0 + ph + 30, x.day.toUpperCase(), 'fg', anchor, 9);
      });
    });
    var gw = wAdd(el('div', 'a-up'), g); wI(gw, 2); s.body.appendChild(gw);
    s.body.appendChild(wP('w-note a-up', 'Thick white: left. Thin dark: right. Pounds, as each test recorded them. Symmetry (left as a share of right): ' + F.map(function (m) {
      return m.label + ' ' + m.sets.filter(function (x) { return x.lsi != null; }).map(function (x) { return x.lsi + '% ' + x.day; }).join(', ');
    }).join(' · ') + '.', 4));
    if (WR.squat) {
      var q0 = WR.squat[0], top = Math.max.apply(null, WR.squat.map(function (x) { return x.L; })), q1 = WR.squat.filter(function (x) { return x.L === top; })[0];
      if (q1 !== q0 && q1.L > q0.L) s.body.appendChild(wP('w-lede a-up', 'Single-leg squats on video, left leg: ' + wG(q0.L) + ' on ' + q0.day + ', ' + wG(q1.L) + ' on ' + q1.day + '.', 5));
    }
    return s;
  }

  // 09 load: the weigh-ins
  function wLoad() {
    var Wt = WR.weight; if (!Wt) return null;
    var delta = Wt.last.lb - Wt.first.lb, s = wSheet('v', 'Load', 'Load · body weight', Wt.n + ' weigh-ins');
    var big = delta > 0 ? wBig('mid', wCnt(delta, 1, '+'), 'lb') : wBig('mid', wCnt(Wt.last.lb, 1), 'lb');
    s.body.appendChild(wTop(big, wP('w-lede', Wt.first.lb.toFixed(1) + ' lb on ' + Wt.first.day + '. ' + Wt.last.lb.toFixed(1) + ' lb on ' + Wt.last.day + '.')));
    var Wv = 360, Hv = 336, xa = 30, xb = 340, ya = 34, yb = 298, P = Wt.points, d0 = P[0].doy, d1 = Math.max(P[P.length - 1].doy, d0 + 1);
    var inDom = Wt.before != null && Wt.before >= Wt.low.lb - 4 && Wt.before <= Wt.high.lb + 4;
    var lo = Math.floor(Math.min(Wt.low.lb, inDom ? Wt.before : Wt.low.lb) - 2.5), hi = Math.ceil(Math.max(Wt.high.lb, inDom ? Wt.before : Wt.high.lb) + 1.5);
    var g = wSvg(Wv, Hv, 'Weigh-ins from ' + Wt.first.lb + ' to ' + Wt.last.lb + ' pounds');
    function X(d) { return xa + (xb - xa) * (d - d0) / (d1 - d0); }
    function Y(v) { return yb - (yb - ya) * (v - lo) / (hi - lo); }
    for (var v = Math.ceil(lo / 5) * 5; v <= hi; v += 5) { svg('line', { x1: xa, x2: xb, y1: Y(v), y2: Y(v), 'class': 'hair' }, g); wT(g, 0, Y(v) + 3, String(v)); }
    svg('line', { x1: xa, x2: xb, y1: yb, y2: yb, 'class': 'ln' }, g);
    for (var m = 0; m < 12; m++) {
      var dm = Math.round((Date.UTC(WR.year, m, 1) - Date.UTC(WR.year, 0, 1)) / 864e5);
      if (dm < d0 || dm > d1) continue;
      svg('line', { x1: X(dm), x2: X(dm), y1: yb, y2: yb + 6, 'class': 'ln' }, g); wT(g, X(dm) + 3, yb + 15, WMON[m].toUpperCase());
    }
    if (inDom) {
      var dl = svg('line', { x1: xa, x2: xb, y1: Y(Wt.before), y2: Y(Wt.before), 'class': 'ln dash' }, g); dl.style.strokeWidth = 1;
      wT(g, xa + 4, Y(Wt.before) - 5, wG(Wt.before) + ' LB · BEFORE THE INJURY', 'fg', 'start');
    }
    var d = ''; P.forEach(function (p, i) { d += (i ? ' L' : 'M') + X(p.doy).toFixed(1) + ' ' + Y(p.lb).toFixed(1); });
    var path = svg('path', { d: d, 'class': 'ln a-draw', pathLength: 1 }, g); path.style.strokeWidth = 1.1; wI(path, 300);
    P.forEach(function (p, i) { wI(svg('circle', { cx: X(p.doy).toFixed(1), cy: Y(p.lb).toFixed(1), r: 2.4, 'class': 'f-fg a-pop' }, g), 300 + i * 22); });
    wT(g, X(d0) + 7, Y(Wt.first.lb) + 17, Wt.first.lb.toFixed(1), 'cn', 'start', 16);
    wT(g, X(P[P.length - 1].doy) + 4, Y(Wt.last.lb) - 11, Wt.last.lb.toFixed(1), 'cn', 'end', 16);
    if (Wt.crossed) {
      var cx = X(Wt.crossed.doy), cy = Y(Wt.crossed.lb);
      wI(svg('circle', { cx: cx, cy: cy, r: 7.5, 'class': 'rd a-pop' }, g), 1300);
      wI(wT(g, cx - 12, cy - 30, Wt.crossed.day + ': back over ' + wG(Wt.before), 'hand a-fade', 'end'), 1500);
      var ar = svg('path', { d: 'M' + (cx - 30) + ' ' + (cy - 24) + ' Q' + (cx - 14) + ' ' + (cy - 22) + ' ' + (cx - 7) + ' ' + (cy - 9), 'class': 'rd a-fade' }, g); ar.style.strokeWidth = 1.3; wI(ar, 1500);
    }
    var gw = wAdd(el('div', 'a-up w-mid'), g); wI(gw, 2); s.body.appendChild(gw);
    s.body.appendChild(wP('w-note a-up', 'Every morning weigh-in in the log, in pounds. Lowest ' + Wt.low.lb.toFixed(1) + ' (' + Wt.low.day + '), highest ' + Wt.high.lb.toFixed(1) + ' (' + Wt.high.day + ').', 4));
    return s;
  }

  // 10 the sequence of work: firsts and gates, in order
  function wSequence() {
    var Q = WR.sequence; if (!Q || !Q.length) return null;
    var s = wSheet('v', 'Sequence of work', 'Sequence of work', 'Day 0 to day ' + WR.through.pod);
    s.body.appendChild(el('h2', 'w-h a-up', 'In order'));
    var ol = el('ol', 'sq');
    function item(cls, pod, day) {
      var li = el('li', cls), n = el('div', 'n'), x = el('div', 'x');
      wAdd(n, el('small', '', 'Day'), document.createTextNode(String(pod)));
      x.appendChild(el('div', 'd', day));
      wAdd(li, n, x); ol.appendChild(li);
      return x;
    }
    var surg = WR.dial.marks.filter(function (m) { return m.label === 'surgery'; })[0];
    if (surg) item('z', 0, surg.day).appendChild(el('div', 't', 'Surgery'));
    Q.forEach(function (q) {
      var x = item('ob a-up' + (q.gate ? ' g' : ''), q.pod, q.day);
      if (q.gate) { var st = el('div', 'stamp a-stamp'); st.appendChild(el('b', '', q.title)); if (q.detail) st.appendChild(el('span', '', q.detail)); x.appendChild(st); return; }
      x.appendChild(el('div', 't', q.title));
      if (q.detail) x.appendChild(el('div', 'e', q.detail));
      if (q.quote) x.appendChild(wP('w-hand a-write', '“' + q.quote + '”'));
    });
    s.body.appendChild(ol);
    s.body.appendChild(wP('w-note', 'The first row of each kind in the logs, with the note written that day. The stamps are the phases of the plan, on the day each was entered.'));
    return s;
  }

  // 11 also built: beside the knee
  function wAlso() {
    var A = WR.also; if (!A) return null;
    var s = wSheet('b', 'Also built', 'Also built', 'Beside the knee');
    var al = el('div', 'al'), k = 0;
    function row(q, unit, title) {
      var r = el('div', 'ob a-up'), qq = el('div', 'q', q), x = el('div', 'x'); wI(r, k++ % 3);
      if (unit) qq.appendChild(el('small', '', unit));
      x.appendChild(el('div', 't', title));
      for (var i = 3; i < arguments.length; i++) if (arguments[i]) x.appendChild(arguments[i]);
      wAdd(r, qq, x); al.appendChild(r);
    }
    if (A.together) {
      var rings = el('div', 'rings'); for (var i = 0; i < A.together.n; i++) rings.appendChild(wGlyph('R'));
      row(String(A.together.n), '', 'Days together, on purpose', rings, el('div', 'm', A.together.days.join(' · ')));
    }
    if (A.works) {
      var done = A.works.filter(function (w) { return w.done; }), open = A.works.filter(function (w) { return !w.done; }), box = el('div', 'e');
      done.forEach(function (w) { box.appendChild(el('div', '', w.title + ' (' + w.done + ')')); });
      open.forEach(function (w) { box.appendChild(el('div', '', w.title + ': ' + w.tasks + ' of ' + w.of + ' tasks so far')); });
      row(String(done.length || open.length), '', done.length ? (done.length === 1 ? 'Project finished' : 'Projects finished') : 'Project under way', box);
    }
    if (A.clinic) row(String(A.clinic.n), '', 'Clinic visits', A.clinic.numbers ? el('div', 'e', 'Visit ' + A.clinic.numbers[0] + ' through visit ' + A.clinic.numbers[1] + '.') : null);
    if (A.recovery && A.recovery.S) row(String(A.recovery.S), '', 'Days with the sauna', (A.recovery.G || A.recovery.H) ? el('div', 'e', [A.recovery.G ? 'Game Ready on ' + A.recovery.G : '', A.recovery.H ? 'light therapy on ' + A.recovery.H : ''].filter(Boolean).join(' · ') + '.') : null);
    else if (A.recovery && A.recovery.G) row(String(A.recovery.G), '', 'Days with the Game Ready');
    if (A.sleep) row(Math.floor(A.sleep.avg / 60) + ':' + pad2(A.sleep.avg % 60), '', 'The average night', el('div', 'e', A.sleep.nights + ' nights logged since ' + A.sleep.since + '. The longest: ' + wHm(A.sleep.best.min) + ', ' + A.sleep.best.day + '.'));
    if (A.water) {
      var w = A.water, first = w.first ? el('div', 'e', 'The first pool visit: ' + w.first.day + ' (day ' + w.first.pod + ')' + (w.first.min ? ', ' + wG(w.first.min) + ' min.' : '.')) : null;
      if (w.under) row(w.under.rounds + '×' + wG(w.under.seconds), 's', 'Under water, at home', el('div', 'e', w.under.day + ': ' + w.under.rounds + ' rounds, about ' + wG(w.under.seconds) + ' seconds each.'), wP('w-hand a-write', '“' + w.under.drill + '”'), first);
      else if (w.visits) row(String(w.visits), '', w.visits === 1 ? 'Pool visit' : 'Pool visits', first);
    }
    s.body.appendChild(al);
    return s;
  }

  // 12 the record sheet: the year on one drawing, 1080 x 1920, every style inline so it saves as an image
  function wPoster() {
    var s = wSheet('v poster', 'Record sheet', null);
    var PW = 1080, PH = 1920, C = { bg: '#EDF0EA', ink: '#17202E', red: '#D4232B', mute: '#47525F', g1: '#D3E4E6', g2: '#BFD9DE' };
    var COND = 'WR Cond, Arial Narrow, sans-serif', HAND = 'WR Hand, cursive';
    var g = svg('svg', { viewBox: '0 0 ' + PW + ' ' + PH, role: 'img', 'aria-label': 'As built ' + WR.year + ': the record on one sheet', xmlns: SVG });
    g.style.cssText = 'display:block;width:100%;height:auto';
    function T(x, y, str, o) {
      var t = svg('text', { x: x, y: y, 'font-family': o.f || COND, 'font-weight': o.w || 800, 'font-size': o.s, fill: o.c || C.ink, 'text-anchor': o.a || 'start', 'letter-spacing': o.ls || 0 }, o.p || g);
      t.textContent = str; if (o.r) t.setAttribute('transform', 'rotate(' + o.r + ' ' + x + ' ' + y + ')'); return t;
    }
    function Ln(x1, y1, x2, y2, c, w, p) { return svg('line', { x1: x1, y1: y1, x2: x2, y2: y2, stroke: c, 'stroke-width': w, 'stroke-linecap': 'round' }, p || g); }
    svg('rect', { x: 0, y: 0, width: PW, height: PH, fill: C.bg }, g);
    var grid = '', major = '';
    for (var i = 30; i <= PW - 30; i += 36) (((i - 30) / 36) % 5 ? (grid += 'M' + i + ' 30V' + (PH - 30)) : (major += 'M' + i + ' 30V' + (PH - 30)));
    for (var j = 30; j <= PH - 30; j += 36) (((j - 30) / 36) % 5 ? (grid += 'M30 ' + j + 'H' + (PW - 30)) : (major += 'M30 ' + j + 'H' + (PW - 30)));
    svg('path', { d: grid, stroke: C.g1, 'stroke-width': 1.5, fill: 'none' }, g);
    svg('path', { d: major, stroke: C.g2, 'stroke-width': 2.5, fill: 'none' }, g);
    svg('rect', { x: 30, y: 30, width: PW - 60, height: PH - 60, fill: 'none', stroke: C.ink, 'stroke-width': 5 }, g);
    T(72, 112, 'THE LEDGER · RECORD DRAWINGS', { s: 34, w: 600, ls: 5, c: C.mute });
    T(PW - 72, 112, 'THROUGH ' + WR.through.day.toUpperCase(), { s: 34, w: 600, ls: 5, c: C.mute, a: 'end' });
    T(62, 356, 'AS BUILT', { s: 290 });
    var yr = T(66, 598, String(WR.year), { s: 290, c: 'none', ls: 4 }); yr.setAttribute('stroke', C.ink); yr.setAttribute('stroke-width', 5);
    // the dial: every day of the year around a circle
    var D = WR.dial, cx = 540, cy = 990, R = 232, BAR = 108, max = Math.max.apply(null, D.rows);
    function pt(d, r) { var a = (d + 0.5) / D.n * 360 * WDEG; return [cx + r * Math.sin(a), cy - r * Math.cos(a)]; }
    function tick(d, r0, r1, c, w) { var p = pt(d, r0), q = pt(d, r1); return Ln(p[0].toFixed(1), p[1].toFixed(1), q[0].toFixed(1), q[1].toFixed(1), c, w); }
    svg('circle', { cx: cx, cy: cy, r: R, fill: 'none', stroke: C.ink, 'stroke-width': 3 }, g);
    for (var d = 0; d < D.n; d++) if (d < D.first || d > D.through) tick(d, d < D.first ? R - 12 : R, d < D.first ? R : R + 12, C.mute, 1.6);
    D.rows.forEach(function (r, i) { if (r) tick(D.first + i, R + 6, R + 6 + Math.max(6, BAR * r / max), C.ink, 3.4); });
    for (var m = 0; m < 12; m++) {
      var dm = Math.round((Date.UTC(WR.year, m, 1) - Date.UTC(WR.year, 0, 1)) / 864e5), a0 = dm / D.n * 360 * WDEG, mid = pt(dm + 14, R - 44);
      Ln(cx + (R - 26) * Math.sin(a0), cy - (R - 26) * Math.cos(a0), cx + R * Math.sin(a0), cy - R * Math.cos(a0), C.ink, 3);
      T(mid[0], mid[1] + 9, WMON[m].toUpperCase(), { s: 24, w: 600, ls: 3, c: C.mute, a: 'middle' });
    }
    D.marks.forEach(function (mk) {
      if (mk.label === 'the log opens') return;
      var out = R + (mk.doy >= D.first && mk.doy <= D.through ? BAR + 14 : 26), p = pt(mk.doy, out + 16), sn = (p[0] - cx) / (out + 16);
      tick(mk.doy, R - 26, out, C.red, 5);
      T(p[0], p[1] + (p[1] > cy ? 34 : 0), mk.label, { f: HAND, w: 400, s: 54, c: C.red, a: sn < -0.35 ? 'end' : sn > 0.35 ? 'start' : 'middle' });
    });
    T(cx, cy + 56, String(WR.logged), { s: 196, a: 'middle' });
    T(cx, cy + 102, 'DAYS ON RECORD', { s: 27, w: 600, ls: 5, c: C.mute, a: 'middle' });
    // the stamp
    var sg = svg('g', { transform: 'translate(16 176) rotate(-7 806 520)' }, g);
    svg('rect', { x: 612, y: 458, width: 388, height: 124, fill: C.bg, 'fill-opacity': 0.82, stroke: C.red, 'stroke-width': 6, rx: 4 }, sg);
    svg('rect', { x: 622, y: 468, width: 368, height: 104, fill: 'none', stroke: C.red, 'stroke-width': 2 }, sg);
    T(806, 518, 'CHECKED AGAINST THE LOG', { s: 33, c: C.red, a: 'middle', ls: 1.5, p: sg });
    T(806, 555, WR.through.day.toUpperCase() + ', ' + WR.year + (WR.through.pod != null ? ' · DAY ' + WR.through.pod : ''), { s: 25, w: 600, c: C.red, a: 'middle', ls: 3, p: sg });
    // the figures
    var figs = [];
    if (WR.flexion) figs.push([wG(WR.flexion.latest.deg) + '°', 'FLEXION, LEFT KNEE']);
    if (WR.force) { var bf = WR.force.slice().sort(function (p, q) { return q.gain_pct - p.gain_pct; })[0]; figs.push([(bf.gain_pct >= 0 ? '+' : '') + bf.gain_pct + '%', 'LEFT ' + bf.label.toUpperCase()]); }
    if (WR.mornings) figs.push([String(WR.mornings.zero), 'MORNINGS GRADED 0']);
    if (WR.bike) figs.push([wFmt(WR.bike.minutes), 'MINUTES ON THE BIKE']);
    if (WR.throws) figs.push([wFmt(WR.throws.total), 'THROWS']);
    if (WR.weight && WR.weight.last.lb > WR.weight.first.lb) figs.push(['+' + (WR.weight.last.lb - WR.weight.first.lb).toFixed(1), 'LB SINCE ' + WR.weight.first.day.toUpperCase()]);
    if (WR.also && WR.also.together) figs.push([String(WR.also.together.n), 'DAYS TOGETHER']);
    if (WR.food) figs.push([wFmt(WR.food.protein), 'G OF PROTEIN']);
    Ln(30, 1338, PW - 30, 1338, C.ink, 5);
    figs.slice(0, 6).forEach(function (f, i) {
      var x = 72 + (i % 3) * 330, y = 1470 + Math.floor(i / 3) * 190;
      T(x, y, f[0], { s: 124 }); T(x, y + 44, f[1], { s: 26, w: 600, ls: 3, c: C.mute });
    });
    Ln(30, 1744, PW - 30, 1744, C.ink, 5); Ln(810, 1744, 810, PH - 30, C.ink, 5);
    T(72, 1786, 'PROJECT', { s: 22, w: 600, ls: 5, c: C.mute });
    var proj = (WR.procedure || 'The year, as logged').toUpperCase(), cut = proj.length > 40 ? proj.lastIndexOf(' ', Math.max(proj.indexOf(', ') + 1, 34)) : -1;
    if (cut > 0) { T(72, 1828, proj.slice(0, cut), { s: 29, w: 600, ls: 1 }); T(72, 1864, proj.slice(cut + 1), { s: 29, w: 600, ls: 1 }); }
    else T(72, 1838, proj, { s: 29, w: 600, ls: 1 });
    T(836, 1786, 'SHEET', { s: 22, w: 600, ls: 5, c: C.mute });
    var no = T(836, 1838, '', { s: 34, w: 800, ls: 2 });
    s.setNo = function (i, n) { no.textContent = pad2(i) + ' OF ' + pad2(n); };
    s.body.appendChild(g);
    var act = el('div', 'poster-act'), btn = el('button', '', 'Save as an image'), msg = el('span', '', 'The sheet as a 1080 × 1920 picture');
    btn.type = 'button'; btn.addEventListener('click', function () { wSave(g, msg); });
    wAdd(act, btn, msg); s.fr.appendChild(act);
    return s;
  }
  function wSave(node, msg) {
    function fail() { msg.textContent = 'Could not make the picture here; a screenshot of this sheet works.'; }
    try {
      var clone = node.cloneNode(true); clone.setAttribute('width', 1080); clone.setAttribute('height', 1920); clone.removeAttribute('style');
      var st = document.createElementNS(SVG, 'style'), fonts = document.getElementById('wr-fonts'); st.textContent = fonts ? fonts.textContent : ''; clone.insertBefore(st, clone.firstChild);
      var img = new Image();
      img.onload = function () {
        try {
          var c = document.createElement('canvas'); c.width = 1080; c.height = 1920; c.getContext('2d').drawImage(img, 0, 0, 1080, 1920);
          c.toBlob(function (blob) {
            if (!blob) return fail();
            var name = 'as-built-' + WR.year + '.png', file = null;
            try { file = new File([blob], name, { type: 'image/png' }); } catch (e) { }
            if (file && navigator.canShare && navigator.canShare({ files: [file] })) { navigator.share({ files: [file] }).then(function () { msg.textContent = 'Shared.'; }, function () { }); return; }
            var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); a.remove();
            msg.textContent = 'Saved as ' + name + '.';
          }, 'image/png');
        } catch (e) { fail(); }
      };
      img.onerror = fail;
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(clone));
    } catch (e) { fail(); }
  }

  var wrWidth = -1;
  function renderWrapped() {
    var root = document.getElementById('tab-wrapped');
    if (!WR || !root) return;
    var Wd = root.clientWidth;
    if (!Wd || Wd === wrWidth) return;
    var again = wrWidth > 0;
    wrWidth = Wd;
    root.replaceChildren();
    var sheets = [wCover, wRecord, wMaterials, wBike, wThrows, wMornings, wFlexion, wForce, wLoad, wSequence, wAlso, wPoster].map(function (f) { return f(); }).filter(Boolean);
    sheets.forEach(function (s, i) {
      if (s.setNo) s.setNo(i + 1, sheets.length);
      else { var tb = el('footer', 'tb'); wAdd(tb, el('span', '', 'As built ' + WR.year), el('span', '', s.title), el('span', '', 'Sheet ' + pad2(i + 1) + ' of ' + pad2(sheets.length))); s.fr.appendChild(tb); }
      root.appendChild(s.el);
    });
    function settle() { sheets.forEach(function (s) { if (s.after) s.after(); }); }
    settle();
    if (!again && document.fonts && document.fonts.ready) document.fonts.ready.then(settle);  // the title is fitted to its real letters
    var obs = Array.prototype.slice.call(root.querySelectorAll('.ob'));
    if (!WMOTION || again) { obs.forEach(function (o) { o.classList.add('in'); }); return; }
    root.classList.add('anim');
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add('in'); io.unobserve(e.target);
        if (e.target.classList.contains('sh')) Array.prototype.forEach.call(e.target.querySelectorAll('.cnt'), wCount);
      });
    }, { threshold: 0.08, rootMargin: '0px 0px -14% 0px' });
    obs.forEach(function (o) { io.observe(o); });
  }
"""
