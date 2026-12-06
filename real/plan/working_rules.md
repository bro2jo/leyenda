# ACL Working Rules

How the rehab runs: definitions, load and pain rules, clearance, red flags, check-in questions, the weekly rhythm's structure, the Sunday checkpoint, and the log columns.

**This file holds no dates, doses, counts, or statuses.** Current facts live in the Recovery State; `real/README.md` says where each fact lives. This file changes only when a rule changes.

**Revision history:**
- 12/6 (PT 20, Nick 12/3, patient-reported; `pt_notes.md`, 2026-12-06): **progression goes as far as comfortable.** The master plan's one-major-variable-at-a-time rule and its load steps are gone on every exercise, the home impact ladder, the walk-jog and the throwing pivot work; so are the depth rule's one step at a time and the left knee extension's one-plate cap. The pain rule, the effort rule, mechanics ending the set, the next-morning verdict and its reversal, the plan's impact dose and the gates stand (load rules 3, 5, 9)
- 11/29 (repo, his call): the high day's upper session is tailored to the day by the Add-On's tiers (its rule 10), no longer capped
- 11/23 (repo, his call): **the ring's sleep comes in by itself and waits for his word**: RingConn writes each night to Health Connect, and the repo files it as pending (`real/inbox.json`); it becomes `sleep_min` only when he confirms it, and his own number wins when he gives another. The number is the minutes asleep (light, deep and REM), not the time in bed; a night goes to the day he woke; naps are left out
- 11/19 (repo, his call with the trainer; Phase 5): the weekly rhythm is high days and low days. High days hold the clinic visit or the home knee session, the walk-jog when one is due, and the upper session (the trainer moved the uppers onto the PT days); low days hold easy conditioning and the throwing. Runs go on high days only. Conditioning's text follows Phase 5
- 11/18 (repo, his call): **sleep joins the morning check**: from 11/19 the check is the swelling grade and last night's minutes of sleep together; a morning with the grade and no minutes is not a check yet. The log column is `sleep_min` (it was `sleep_h`, never used). His targets, 480 minutes a night and 3,360 a week, live in `config.json → sleep_targets`
- 11/17 (repo, his call): **the morning check is the swelling grade alone**; pain, extension, wellness and anything new move to the Sunday check. On the mornings that judge or precede a run or a home knee session he still looks, and reports pain or extension only when off (the master plan's running rules: no meaningful pain increase, no loss of extension). A clean morning is swelling same or down with nothing reported worse; the pre-session check reads the same way
- 11/17 (repo, his call): the exercise log gains `hr_avg`, the average heart rate in bpm when he gives it
- 11/16 (repo, his call; Phase 5 from PT 15): the checks simplified. The morning check is five questions (swelling grade, pain and where, extension vs the right, wellness, anything new); the Sunday checks keep the weigh-in and the single-leg squat test while the State keeps it; the heel prop and photo, the SLR lag and the flexion heel slide are retired and come back when a morning shows a problem; the check-in set adds the run
- 11/7 (repo, his call): the exercise log's `load or band` column split into `load`, `load_unit`, `band` and `height_in` (numbers, with the load conventions below); one exercise name per movement, set-ups and machine ids in `notes`; the morning readings are numbers (pain, extension and flexion in degrees, hours on feet), the catch `none` / `yes`, adjuncts one format
- 11/1 (repo, his call): progression follows the master plan's own rule ("Progressive Overload Rules": one major variable at a time per exercise, loads +2.5–10%); the stricter limits this file had added are gone: one change per session made on the last set only, one new exercise per session, one new impact rung per session. Any number of exercises may progress in the same session
- 10/30 (repo, his call): impact paces like the lifts (one change per exercise, one new exercise per session, inside the plan's caps); the dashboard's one-change-per-session limit for the whole impact block is gone (the master plan sets none)
- 10/28 (repo, from the dashboard's correction): impact prep follows the plan's own start criteria (Phase 4: "when basic strength, control, and knee response permit"), not a PT start; "only when appropriately cleared" is the drop vertical jump's alone, and Nick cleared it on its criteria (10/28, patient-reported). The 10/9 reading had merged the two. Impact guards added (rule 5); the clearance list follows (Priority and clearance)
- 10/22 (repo): the dashboard's 10/15, 10/18 and 10/21 revisions folded in (`/ingest`); throwing follows the Add-On §3 (days without a knee session; slight pivots within reason; the step-out with the PT's OK) and is logged in `sport_log.csv` (the pivot foot named in the row's `drill`)
- 10/21: once the photo passes, the daily minimum is the morning check alone; check-ins: the off day no longer asks about the heel prop, the upper check-in drops the leg-up question, the throwing check-in adds the pivot foot
- 10/18: check-in set covers Phases 3–4; Sunday weigh-in in the morning; the weekly heel prop joins the Sunday checks; the bike-interval gate points to the Add-On
- 10/15: disc throwing is an add-on session; a throwing check-in
- 10/12 (repo): moved into this repo; the dashboard's thread workflow and kickoff prompt replaced by the repo's checkpoint and logs; the log columns are `daily_log.csv`'s; throwing named (program structure, priority)
- 10/12: mid-week checkpoint on request; pre-session pain ≤2 (was ≤1–2, now matches the clean-morning rule); knee-session check-in adds single-leg control and the cooldown; exercise-log `block` defined; the bike intervals after Phase 3 credited to the Add-On (the rehab plan sets none); the graft-window date points to the State
- 10/10: audit cleanup (current facts moved to the Recovery State; index added; posture plan dropped; log columns added)
- 10/9: Nick: the master plan governs, no PT approval needed; pain rule; daily minimum; A/B rotation; upper on its own days
- 10/4: home progression rules; add-on redesign
- 9/27: Phase 3 entry
- 9/20: PT clarifications; Add-On

**Week = Sunday → Saturday. Checkpoint every Sunday (`/checkpoint`).**

---

## Definitions

- **Swelling scale** (the plan's none / trace / 1+ / 2+ / 3+), judged against the right knee:
  - none = looks the same
  - trace = only visible side by side
  - 1+ = obvious puffiness, kneecap outline still clear
  - 2+ = kneecap outline blurred
  - 3+ = tight, tense

  **Grade it every morning.** "Quiet," "same," "no additional," and "great" are trends, not grades; they go in the trend column, not instead of the grade.
- **Extension target:** as close as possible to the right knee, measured the same way (plan principle 1). The right knee's passive hyperextension on a heel prop is the target until the clinic measures it. Home checks:
  - a side-by-side look on the mornings that judge or precede a run or a home knee session (reported only when the left isn't matching), and every Sunday as part of the full check
  - a side-view photo, both legs on the heel prop, same setup, when a morning says the left isn't matching (weekly until 11/16)

  A photo can't see 2–3°. Goniometer readings live in the Recovery State §4.
- **Clean morning:** the verdict on the previous day's load; the home version of the plan's "returns to baseline by the following morning". All of these must hold:
  - swelling same or down vs the previous morning (graded every morning)
  - nothing reported worse: extension unchanged, pain ≤2, no new stiffness, no hard or painful patellar sticking. From 11/17 these are reported by exception: on a morning that judges a run or a home knee session he looks, and says so only when one is off; a swelling-only report on such a morning means he looked and nothing was worse (logged blank, never as 0)
- **Painless kneecap catch:** normal per PT as long as there is no hard or painful sticking. It does not fail the pre-session check or a clean morning. Logged present / absent.
- **Loaded day (a high day, from 11/19):** a home strength session (Session A or B, run at least to its minimum version) or a PT visit. A walk-jog (Phase 5) goes on a loaded day and never makes a new one by design. These are not loaded days:
  - daily-minimum-only days
  - partial sessions below the minimum
  - conditioning rides
  - add-on sessions
- **Add-on session:** upper core, the accessory day, Saturday power & mobility, arms-only conditioning, disc throwing (Whole-Athlete Add-On; the sport plan for throwing's content). **Not a knee variable,** except that throwing pivots load the planted knee (Add-On §3).
- **Time on feet:** hours standing or walking, gym minutes on feet included. It counts as load and is logged. It is not a reason to skip a knee session unless a morning shows it.
- **Batch:** everything changed in one session: sets, reps, load, range, height, speed, support, a new exercise, or a PT item done at home for the first time. Judged together by the next morning and reversed together if that morning is not clean.
- **In-plan / out-of-plan:**
  - **In-plan** = anything the master plan writes for the current or an earlier phase, at its doses and progressions, plus anything the PT has introduced (listed in the Recovery State §5). The PT's approval isn't needed for in-plan progression (Nick, 10/9).
  - Progressions of plan exercises along the plan's own variables (load, reps, sets, range, speed, holds) are in-plan.
  - **Out-of-plan** = modalities or exercises the plan doesn't contain. These go to the PT first.
  - **Later-phase items** stay behind the plan's criteria (load rule 9).
- **Daily minimum:** the morning check (Check-in question set): the swelling grade and last night's minutes of sleep. The weighted heel prop was part of it until the photo showed the left as straight as the right (10/18), then a Sunday check until 11/16; it returns daily, at the dose in the Recovery State §6, if a morning shows the left short of the right.
- **Minimum session:** the version of each session marked in the Recovery State §6. Below it, the day is partial, not loaded.
- **Week:** Sunday through Saturday, identified by its Sunday date (`dash_week_start`).
- **Post-op week:** counted from surgery (Mon 2026-08-24). Week n = POD 7n−6 to 7n, Tuesday → Monday (`postop_week`). Example: POD 43 = 6 weeks + 1 day = the first day of post-op week 7.

## Load rules

1. **Pre-session check gates every home loading session and run:** swelling graded and not up vs the previous morning · and nothing reported off (extension side by side, pain ≤2, no hard or painful sticking: he looks, and reports them only when off). If it fails: last clean doses, 2 sets, no changes, or daily minimum only.
2. **No back-to-back loaded days by design.** A forced back-to-back (a PT reschedule) is acceptable. Don't schedule one on purpose.
3. **Progression is response-driven, inside the master plan's phases and gates, as far as comfortable.**
   - Sources: PT 9/20 and 9/30; surgeon 9/25 ("ramp up strength while the knee stays quiet"); Nick 10/8 and 10/9 ("up to the master plan, no approval needed, don't push through pain"); Nick 12/3 (PT 20, patient-reported: as far as comfortable, in place of the master plan's one-variable rule and its load steps).
   - PT doses are the starting point, not the ceiling.
4. **Pain rule (plan pain guide + Nick).** Never push through pain to finish a set.
   - In-session 0–2: fine.
   - 3–4: hold that exercise at its current dose; don't progress it.
   - ≥5: reduce load or range, or stop.
   - Front-of-knee / donor-site pain is watched most closely: knee extension, isometrics, wall squat, heel tap, step-down.
5. **Progression mechanics:**
   - **Effort:** working sets end with 2–3 clean reps left (RPE 7–8) once that exercise has produced a clean morning at its current dose. New exercises and new loads start at 3–4 in reserve. Never to failure (plan Phase 3).
   - **Mechanics end the set before effort does:** knee drifting in, hip dropping, rushed lowering, compensation onto the right.
   - **As far as comfortable (Nick, PT 20, 12/3, patient-reported):** on any exercise, raise any of load, reps, sets, range, speed, impact or complexity, together if comfortable, by any step, when its target reps were completed with excellent technique and the knee stayed quiet. **Any number of exercises may progress in the same session**, and an exercise may change on every set. It replaces the master plan's "Progress one major variable at a time" and its load steps (~2.5–10%); the pain rule (4), the effort line above and the next morning (6, 8) are its bounds.
   - **New exercises** start at a load that leaves 3–4 reps in reserve. Several may start in one session. PT items run at the PT's dose.
   - **Ladders** for every exercise live in the Recovery State §6: the path, not the pace; a session goes along one as far as comfortable.
   - **Impact (the plan's Phase 4 sequence):** the plan's dose (2 exercises, 2–3 sets, 5–8 contacts a set; stop while mechanics are still excellent), fresh, before the lifts. Each impact exercise moves as far as comfortable (sets, contacts, the next rung), inside the plan's dose. Landings quiet, knee over the foot.
   - A morning that isn't clean reverses **every** change from the previous session, **the impact block first** (back one rung; on the first rung, out until a clean morning).
6. **Progress only after a clean morning.** A slightly-up morning holds the dose.
7. **Reduce in this order when yellow** (plan: volume → load → range/impact/complexity):
   1. Reverse the most recent batch.
   2. Drop the third set on the offending exercise.
   3. Drop the exercise.
   4. Daily minimum only.
8. **The next morning is the main verdict.** Pain during a session is a stop signal (rule 4), not the measure of the load.
9. **Response drives dosing, not graft loading.**
   - Swelling and pain report joint irritation, not graft strength.
   - The graft is at its weakest at roughly weeks 6–12 (dates in the Recovery State §1).
   - Impact, running, rotation and pivoting, and anything from a later phase stay gated by the plan's criteria, its minimum healing time, and its own clearance steps: impact prep begins "when basic strength, control, and knee response permit" and climbs the plan's sequence as far as comfortable (rule 5); the drop vertical jump "only when appropriately cleared" (Nick 10/28: cleared once the rungs before it are clean); running needs week 13 and "rehabilitation team agrees". Nick's 10/9 and 10/28 instructions put the plan's criteria and minimum times in charge; they do not remove them.
   - A quiet knee is not evidence that they can come forward.
10. **Missed sessions are not repaid.** A missed or partial session is gone; the next one runs at its planned dose, never doubled or crammed onto the next day. The week is judged by:
    - loaded days (3)
    - daily-minimum days (7)
    - conditioning rides (3+)
    - upper sessions (2)

## Program structure

**Weekly rhythm (from 11/19: high days and low days):**

| Day | What it holds |
|---|---|
| **High day** | A clinic visit or the home knee session (the next in the A/B rotation) → the walk-jog when one is due (Phase 5) → the upper session (the next in the A/B rotation), tailored to the day by its tiers (Add-On rule 10; Recovery State §7) |
| **Low day** | Easy conditioning (zone 2) · throwing |
| **Rest day** | Sunday: the full check and the checkpoint |

- Every day: the daily minimum.
- **High days are never back to back by design** (load rule 2): a low day or the rest day sits between two.
- **Knee sessions alternate A → B → A** regardless of day. Knee strength stays 2–3 sessions a week through the running phase (the master plan): with two clinic visits a week, the two visits plus one home session (the Recovery State's calendar). If a visit moves, keep a day between it and the nearest home session where possible.
- **Upper sessions alternate A → B** regardless of day, at least 2 days apart, because both train chest, back and shoulders. From 11/19 they sit on high days (the trainer; before that, on their own days); on the home knee session's day the upper session comes after the knee work.
- **Runs** go on high days only and never on consecutive days (the master plan: non-impact conditioning on off days).
- This week's actual days are in the Recovery State §6–7.

**Daily minimum and checks:**
- Daily: see Definitions.
- **Weekly (Sunday morning):** **the full morning check** (swelling grade, pain and where, extension vs the right, wellness 1–5, anything new) · body mass · the single-leg squat test, filmed, while the Recovery State keeps it. The SLR lag, the flexion heel slide, the extension photo and the heel prop are retired (11/16); each returns when a morning shows its problem (the quad not firing, flexion down, extension short of the right).
- **Optional extras:** Game Ready after big sessions · step hamstring stretch · TKE in the warm-up.
- **Not part of the program:** NMES, quad sets, heel slides, SLR, and patellar glides. The plan uses them for poor activation and early ROM, both resolved before Phase 3. They return only if a red-light morning brings back an extension or activation problem.

**Conditioning:**
- Low days: easy, low-impact work (bike, elliptical; zone 2), at the minutes the Recovery State gives. Not a loaded day.
- **Phase 5: the walk-jog progression is the running** and the hard conditioning; it sits on high days. Bike intervals and tempo work come from the off-season plan and wait for their stage (Add-On §5).
- The knee-session warm-up bike stays ≤8 min.

**Other structure rules:**
- **PT items replace plan equivalents rather than stacking.** The current mapping is in the Recovery State §6.
- **Height rule:** step height (step-up, heel tap, step-down) goes up only when the current height is fully unassisted with clean control.
- **Depth rule:** a squat pattern goes deeper as far as comfortable (load rule 5); the next morning judges the new depth.
- **The plan's exercises are tools; the gates are the program.** Being handed a later-phase exercise doesn't change the phase. The response-based gates hold a phase open, not the calendar.
- **Right leg** mirrors the left's single-leg strength work inside the knee sessions, so the right-side strength reference doesn't drift down and flatter the symmetry number.
- **Throwing** (disc skills) runs on its own plan, `sport_plan.md`: three sessions a week plus film, on **low days**, never on a high day (Add-On §2–3). It is an add-on session, not a loaded day. The knee's part is the footwork: feet planted or slight pivots on the planted foot (Cody 10/15, "within reason"); step-out throws, throwing on the move and marking wait for the PT's OK per drill. The pivot foot is logged every session. It never replaces the morning check.

## Gait

A limp returning under fatigue means shorter bouts and a sit, not a crutch. Gait status lives in the Recovery State.

## Priority and clearance

- **Priority:** latest PT/surgeon instruction → rehab plan → Recovery State → Whole-Athlete Add-On → sport plan (throwing) → logs → general ACL knowledge. Claude never clears a major progression. The add-on never changes a left-knee item.
- **In-plan progression** doesn't need PT approval (Nick, 10/9). It is done at home and judged by response (load rules 3–7).
- **The plan's own gates** decide when something starts: its criteria and its minimum times (Nick, 10/28). That covers the Phase 4 impact sequence and the single-leg squat test (both at home), and the drop vertical jump once the rungs before it are clean (Nick's clearance, 10/28). Where the plan waits for a criterion or a week, the wait stands.
- **Still goes through the PT / clinic:**
  - strength testing (equipment)
  - phase-gate measurements that can't be taken at home
  - running (the plan: "rehabilitation team agrees")
  - modalities and exercises not in the plan
  - throwing beyond the Add-On §3 limits (step-out throws, throwing on the move, marking)
- **Patient-reported verbal PT instructions** are written into `real/visits/pt_notes.md`, labelled as patient-reported, and carry PT priority. Anything that changes a gate or a restriction is reconfirmed at the next visit.
- **Own adjuncts** (Game Ready / Go Ready, LLLT, red light, sauna) are logged, not evaluated. Ibuprofen can mask the morning feel — trust swelling and extension.

## Red flags (from the plan) — contact the surgical team, not Claude

Fever · calf pain or calf swelling · wound drainage or spreading redness · rapidly increasing swelling · sudden loss of extension · giving-way · chest pain or shortness of breath.

**Other triggers:**
- **Kneecap catch → PT** if it turns painful, becomes a hard stop that has to be worked free, or comes with giving-way.
- **Extension → PT** before the next session if the left looks visibly bent next to the right, or a hard block appears at the end of the stretch.
- **Back-of-knee tightness** that becomes calf pain or calf swelling → surgical team.

## Check-in question set (Phases 3–5)

- **Morning: the swelling grade** (none / trace / 1+ — the grade, not a trend; from 11/17) **and last night's sleep in minutes** (from 11/19; from his ring, which sends it in to wait for his yes (`darrow.py inbox`), or his own estimate: "7h40" is 460). Both make the check; nothing else is asked. On a morning that judges or precedes a run or a home knee session he also looks at pain and extension, and reports them only when off (pain over 2 and where, the left short of the right). Red flags any time, as always. Hours on feet are logged when he gives them.
- **After a run (Phase 5):** which walk-jog session · walk and jog minutes × rounds, as run · surface · pain during and after (front of the knee especially) · anything off in the stride · minutes and RPE.
- **After a knee session:** which session (A or B) · doses, including anything changed on the fly · **impact: rung, sets × contacts, landings quiet or not** · pain during (front of knee especially) and after · **control on the single-leg items** (knee over the foot, hip level, slow lowering) · fullness stable or building · gait after · posture cooldown done · **minutes and RPE**.
- **After an upper session:** loads, sets and reps · **minutes and session RPE** · warm-up and finisher done · anything about the setup the knee noticed.
- **After a throwing session:** throws by type · stance (feet planted / slight pivots) · **pivot foot** · minutes and session RPE · anything the knee, elbow or shoulder noticed.
- **Off day:** bike minutes and distance · rest, or what the accessory day included.
- **Weekly (Sunday morning):** **the full morning check:** swelling grade · **pain 0–10**, and where if not 0 · **extension: matches the right?** · **wellness 1–5** · **anything new?** (a catch, stiffness, giving way; a "no" logs the catch as none) · body mass · the single-leg squat test, filmed, while the Recovery State keeps it.
- **Every PT visit:** any numbers taken (goniometer, dynamometer, 1RM) · anything said verbally · who treated.

## Weekly checkpoint (every Sunday)

1. **PT day:** the note goes into `pt_notes.md` word for word the same day, with his account after it. Verbal instructions he relays are appended as patient-reported.
2. **Saturday:** daily minimum + bike; the day's log as usual.
3. **Sunday morning, before the loading session:** log the full Sunday check (all five), weigh in, run the single-leg squat test if the Recovery State still keeps it, then say **"checkpoint"** (`/checkpoint`). It:
   - writes the week's review in `real/checkpoints/<Sunday>.md`
   - reviews the Recovery State: a new `recovery_state.md` when the program changed (the old one to `real/state/archive/`), otherwise its "Last reviewed" line and whatever status moved
   - updates `real/NOW.md` for the new week
   - revises this file or the Add-On only if a rule or the design changed
4. The Sunday session and its Monday reading belong to the new week.

**Mid-week:**
- A decision (moving a session, a new dose) goes to `real/NOW.md`'s top (a moved session also to `config.json → plan_changes`); the State takes it at the checkpoint. A new rule comes here.
- **Mid-week checkpoint (on request):** the Recovery State is revised in place under the week's Sunday name, with "revised <date>" in its title.

The Recovery State is named by the Sunday it was produced.

## Log files

Logs are written as he reports (`/log`) and read through the engine, never raw. Empty cell = not logged.

**daily_log.csv** — one row per day.

| Column | Meaning |
|---|---|
| `date`, `dow`, `pod`, `post_op_week`, `dash_week_start` | Calendar (filled by the engine) |
| `light` | `green` / `yellow` / `red` (red = the plan says stop; the day is excused) |
| `am_swelling` | **The grade only:** 0 (none) / trace / 1+ / 2+ / 3+ (blank = not reported) |
| `am_trend` | Trend words vs the previous morning |
| `am_pain`, `pain_session`, `pain_pm` | Pain 0–10, **a number**: a range he gives is logged as its midpoint ("1–2" → 1.5), "fine" and "quiet" are 0; what he said beyond the number goes in `am_notes` |
| `am_extension`, `flexion` | ROM self-checks **in degrees**. Extension: 0 = straight and symmetric with the right (a heel-prop or side-by-side check that passes), negative = short of straight ("−3"), positive = hyperextension. Flexion: a number only when he gives one or compares to the right's measured range; words alone ("good") go in `am_notes` and the cell stays blank. Clinic numbers also go to `measurements.csv` |
| `catch` | Kneecap catch: `none` / `yes`; what it felt like goes in `am_notes` |
| `wellness` | Morning wellness, 1 = poor, 5 = great |
| `am_notes` | Stiffness and anything else from the morning check |
| `floor_am`, `floor_pm` | Daily minimum: one `Y` per weighted heel-prop round |
| `knee_session` | `A` / `B` / `min` (minimum session) / `partial` (below the minimum: not a loaded day) |
| `knee_min`, `knee_rpe`, `knee_as_planned` | Every knee session: minutes, session RPE (a number), `Y` if it ran as prescribed (the State's doses for that day, a planned progression included, nothing past the plan), `N` otherwise (an item past the plan, a change the plan did not call for, a session cut short). Never blank: it is the deed that pays for discipline |
| `pt` | `Y` for a visit, `missed` for a booked one he didn't go to |
| `addon_session`, `addon_min`, `addon_rpe` | Add-on session (`upperA`, `upperB`, `accessory`, `power`, `arms`; join with `+`), minutes, session RPE |
| `conditioning_type`, `conditioning_min` | Off-day bike (or other) and its minutes |
| `sport_min` | Throwing and film minutes |
| `hours_on_feet`, `gym_min_on_feet` | Time on feet, **a number** (an estimate from his words is fine: "about half the day" = 6, "all day" = 8; "a lot" with no anchor stays blank, the words in `am_notes`) |
| `adjuncts` | Each item with its minutes, joined with `;`: `sauna 20 min; Game Ready 25 min; red light 20 min` |
| `crutches`, `gait_notes` | — |
| `sleep_min` | Last night's sleep in **whole minutes**, logged on the day he woke (a night is one number; naps are not added). Part of the morning check from 11/19. Blank = not reported, never estimated for him. The ring's minutes asleep, once he confirms them (`darrow.py inbox confirm`), are reported. The targets it is read against: `config.json → sleep_targets` (480 a night, 3,360 a week, Sun–Sat); the plan's own line is 8–9 h (Add-On §9) |
| `together`, `closed` | The repo's bookkeeping (`CLAUDE.md`) |
| `notes` | Only what doesn't fit a column, ≤2 sentences |

- Session load = RPE × minutes, computed from the columns, not stored.
- Body mass goes to `nutrition_log.csv` (`weight_lb`); measured numbers to `measurements.csv`, one row per side.
- Decisions and instructions go in the State, NOW or PT Notes, not in `notes`.

**exercise_log.csv** — one row per exercise instance: date, dash_week_start, pod, session, block, exercise, side, sets, reps, hold_or_duration, load, load_unit, band, height_in, assist, notes, hr_avg.
- `exercise`: **one name per movement**, reused from the log (`python3 engine/darrow.py ex names`). The set-up, the machine or its id, a seat setting, the impact rung, a test's criteria and the content of an "as written" warm-up, finisher or cooldown go in `notes`, never in the name (`goblet squat` + `height_in` 18, not `goblet squat to 18 in box`). Every ride is `bike` (home: the air bike, State §1; the clinic's upright bike named in `notes`).
- `load`: the working weight as **a number** (`50`, `52.5`), or one per set with `/` (`40/50/60`); `load_unit`: `lb` / `plates` (a machine stack counted in plates) / `level` (a bike's resistance); the engine refuses anything else. A dumbbell load is per dumbbell, a barbell's includes the bar, a landmine's is the plates on the bar (the bar in `notes`), a cable's or machine's is the stack number. **Blank = no external load** (bodyweight); a load he used but didn't give is `load not recorded` in `notes`. NMES and other settings go in `notes`.
- `band`: the band's colour or kind (`red`, `red tube`, `teal`; `band` when he didn't say). `height_in`: the box, step or seat height in inches, one per set with `/` (`6/8`).
- `hr_avg`: the session's or the ride's average heart rate in whole bpm, from his watch or the machine, when he gives it (blank otherwise; never estimated). A ride's distance stays in `notes` (`10.58 mi`).
- `session`: `home` / `PT` / `HEP` / `floor` for the knee · `conditioning` for off-day rides · `upperA` / `upperB` / `accessory` / `power` / `arms` for the add-on.
- `block`: the slot type — `warmup`, `mobility`, `quad`, `knee`, `single-leg`, `posterior`, `hip`, `calf`, `balance`, `gait`, `test`, `manual`, `posture`, `cooldown`, `floor`, `conditioning`, `push`, `pull`, `finisher`.
- **Impact and field drills take the block of the master plan progression they belong to, one block per movement** (the whole list: `real/config.json → vocabulary`; `ex names` shows what a drill was logged as before):
  - `landing`: the point is to land and stick. The plan's Plyometric Level 1 (snap-down, double-leg landing, low double-leg pogo, box step-off or drop-down: the clinic's "drop decel") and any jump judged on its stuck landing (jump to single-leg landing).
  - `plyo`: the point is to leave the ground or rebound. Levels 2–3: box jump, vertical jump, drop vertical jump, forward jump, line and cone hops, single-leg pogo, hops, bounds, split-squat jump.
  - `decel`: the Deceleration Progression: a run brought to a stop (the short decel, the 3-step stop). Stepping off a box is `landing`, whatever it is called.
  - `run`: the return-to-running sessions and running-form drills · `sprint`: the Sprint Progression · `agility`: Lateral Agility · `cut`: the Cutting Progression · `reactive`: Reactive Agility.
  - `balance`: a balance drill only (single-leg stance, a wobble board, a ball toss on one leg). A knee session counts as balance work only on a day one of these rows is logged.
- `side`: `L` / `R` / `bil` (both legs) for leg exercises; blank for upper-body and conditioning rows.
- Single-leg work done on both legs gets one row per side (`L`, then `R`); `bil` is only for movements where both legs work together. Right-leg mirrored sets are their own rows with side `R`.
- Add-on accessories are one "as written" row unless something changed.
- A planned item that didn't happen may be a row whose `notes` start `NOT DONE`: a record, never a deed.

**sport_log.csv** — one row per skill worked in a throwing or film session (the sport plan §9): `date, session, skill, drill, sets, reps, minutes, rpe, metric, value, notes`.
- `drill` carries what was done with the stance and the place, and on pivot rows the foot the pivot turned on (`slight pivot, left foot`); pivot throws are counted as reps on pivot rows.

**swim_log.csv** — one row per block worked in a pool visit, or one for the day's home routine (the swim plan §10): `date, session, skill, drill, sets, reps, minutes, rpe, metric, value, notes`. `session` is `pool` or `home`; `skill` is one of `config.json → swim.skills` (breath, float, roll, stroke, tread, deep), blank on a pool row for the warm-up or cool-down, and always `breath` on a home row. A milestone is never a row: it is recorded in `real/swim.json` (`darrow.py swim pass`). In the week's plan the pool visit is the code `swim`.

**measurements.csv** — one row per measured number and side: `date` (ISO, or `pre-op`), `source` (PT, surgeon, clinic, self), `metric` (one of `config.json → measurement_metrics`), `side` (`L` / `R`; blank for a metric the config marks `sided: false`, a girth with no side), `value`, `unit`, `method` (goniometer, dynamometer, 1RM, tape…), `visit` (its `pt_notes.md` entry, `YYYY-MM-DD_PTn`), `notes`. The engine computes LSI.
- **Girths (tape):** by his guide (`real/plan/measurement_guide.md`, `doc tape`): first thing in the morning before food, muscles relaxed unless the metric says flexed, the tape snug but not compressing, the same landmarks each time (each metric's `about` names them); two readings and their average; about every four weeks (a Sunday's checkpoint morning fits), never over a sore muscle. The thigh and the calf are measured on **both legs** every time: the gap between the legs is the quad's bulk (the clinic's atrophy mark above the kneecap, if he adds it, is its own metric). A limb girth reported without its side is held and asked, never guessed.
- **Girth targets** (`config.json → measurement_metrics.<metric>.target`) are his own numbers for the look he wants, with their `source`; `measures` prints them next to the latest value. They are not doses or gates: nothing in the program moves because of a girth.
- **Performance tests** (his standards: `real/plan/performance_standards.md`, `doc standards`; the engine's copy: `measurement_metrics.<metric>.standard`): occasional and his own choice, never a session, a dose or a gate, and they earn nothing. Each waits for the rehab phase that clears its kind of effort (Add-On §8): the strict and weighted pull-ups and the bench have no knee gate (step down from the bar, never drop); the back squat, the trap-bar deadlift, the Bulgarian split squat and both jumps open in Phase 6 (the testing battery's rule); the 10 m and 20 m sprints are max-effort sprinting, Phase 7 with a PT gate. A test run earlier is logged truthfully, and the log skill's off-plan screen applies.
- **Logging a test:** a lift as `load` + `reps` (a set of 2–10 taken close to failure: the engine estimates the 1RM) or a tested single; `reps` with the weighted pull-up and the split squat (outside the standard's range it is logged and flagged); bodyweight from the weigh-in on or up to 7 days before, or `bw_lb` if he weighed in at the test; `method` keeps how a jump was measured and how a sprint was timed, the same each time (hand times read fast). `darrow.py standards` shows where he stands.

**Both logs:**
- Give doses, loads, heights, minutes and RPE when reporting so the rows are complete.
- Measurement anchors (goniometer, dynamometer, 1RM) come from PT notes; home readings are marked "(self)" or "(est)".
