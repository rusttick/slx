#!/usr/bin/env python3
"""Generate the current round's machine-test files and checklist.

    python3 machine-tests/generate.py

Writes (do not edit by hand):
    machine-tests/usb/*.CAM    programs with <VARIABLES> for the operator to fill in
    machine-tests/CHECKLIST.md the printable run sheet: each test ends in the list of what to write down

A test takes G-code to the lathe and brings back a PT4 or a measured part. What FreeCAD posts is not written here:
the operator fits turned_part.FCStd, which part.py builds, to the bar at hand and posts it. So the sheet gives no
number that a posted file would hold; it says where in the file to read it. Programs already run are in
machine-tests/results/roundN/.
Standard library only. Inch, 4 decimals, CR LF, X = diameter, Z0 = part face.

A test is called by what it settles. A file that goes to the control has a name of 8 letters or fewer, the
longest the control has been seen to take.
"""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

from sizes import AXIAL_MIN, BACK, BAR, BLADE_MM, FACING, PASSES, PITCH, SKETCH, SPEEDS, THREAD, TIP, TOOTH

HERE = Path(__file__).resolve().parent
USB = HERE / "usb"
FORK_SETTINGS = HERE.parent.parent / "TurningAddon" / "protolathe" / "machine.py"
ROUND = 6


# ----------------------------------------------------------------------------- converter model

MOTION = re.compile(r"\bG(13[78]|0?[0-3])\b")
AXIS = re.compile(r"\b[XZ][-+]?[\d.]")


def events(program: str) -> list[tuple[int, str]]:
    """Predict events (number, source line) as the control's .CAM converter makes them.

    G01/G02/G03, G137 and G138 each make one event. A G00 makes no event when the next motion
    block feeds (it becomes that event's begin point), nor after a thread when it goes back to
    where the G00 before the thread went; otherwise it makes a POSITION.
    """
    moves, code = [], 0
    for line in (re.sub(r"^N\d+ ", "", line) for line in program.splitlines()):
        words = line.split("(")[0]
        found = MOTION.search(words)
        code = int(found.group(1)) if found else code  # a block without a G word repeats the last one
        if found or AXIS.search(words):
            moves.append((code, line))
    out = []
    for i, (g, line) in enumerate(moves):
        if g == 0 and i + 1 < len(moves) and moves[i + 1][0] in (1, 2, 3):
            continue
        if g == 0 and i > 1 and moves[i - 1][0] > 100 and line == moves[i - 2][1]:
            continue
        out.append((len(out) + 1, line))
    return out


# ----------------------------------------------------------------------------- programs to fill in

THREAD_AWAY = """\
(THREAD AWAY FROM THE CHUCK, AIR RUN, NO PART)
G98 G40
G20
T<TOOL> M06
G97 S300 M03
G00 X<CLEAR> Z-0.5000
G138 XB+<MAJOR>A ZB-0.5000A XM+<MINOR>A XE+<MAJOR>A ZE+0.2500A PI<PITCH> NP04 SP00 A29.500 SI1 ST01 S0300 T<TOOL2>
G00 X1.5000 Z0.2500
M30
%"""

# G83's layout (manual 12.12.2) with the feed of a 0.05 pitch at 300 RPM. The PITCH the event shows says how F
# was read: 0.05 as a feed, 15 as the pitch.
TAP_OPENED = """\
(TAP CYCLE G84, OPEN ONLY, DO NOT RUN)
G98 G40
G20
T<TOOL> M06
G97 S300 M03
G00 X0.0000 Z0.3000
G84 Z-0.5000 R0.3000 F15.0
G80
G00 X0.0000 Z1.0000
M30
%"""

# The manual's own G83 (12.12.2) and G130, for the control's drill cycle. 0.6 from R to Z in pecks of 0.2 is three
# pecks. The feed is 1 in/min so that a feed crawls and a rapid does not: where one turns into the other can be read.
DRILL_CYCLE = """\
(DRILL CYCLE G83, AIR RUN, NO PART, NO DRILL)
G98 G40
G20
T<TOOL> M06
G97 S300 M03
G00 X0.0000 Z0.1000
G83 Z-0.5000 Q0.2000 R0.1000 F1.0
G80
G00 X0.0000 Z1.0000
M30
%"""

# Eight pecks of 0.2: three pecks cannot tell one rule for unequal pecks from another.
DRILL_DEEPER = """\
(DRILL CYCLE G83, DEEPER HOLE, AIR RUN, NO PART, NO DRILL)
G98 G40
G20
T<TOOL> M06
G97 S300 M03
G00 X0.0000 Z0.1000
G83 Z-1.5000 Q0.2000 R0.1000 F1.0
G80
G00 X0.0000 Z1.0000
M30
%"""

DRILL_G130 = """\
(DRILL CYCLE G130, OPEN ONLY, DO NOT RUN)
G98 G40
G20
T<TOOL> M06
G97 S300 M03
G00 X0.0000 Z0.1000
G130 ZB+0.1000A ZE-0.5000A NP03 T<TOOL2> S0300 RV0.004
G00 X0.0000 Z1.0000
M30
%"""

# A hole as the addon would write it without the control's cycle: feeds in Z at X0 and no rapid behind Z0.1. Two
# pecks of 0.3 and 0.2, each a fast feed down to 0.05 short of what is left, a slow one on, a fast one out. Every
# block is written in full, so that only the reversals and the changing feed are on trial.
PECKS_AS_MOVES = """\
(PECKS AS MOVES, AIR RUN, NO PART, NO DRILL)
G98 G40
G20
T<TOOL> M06
G97 S300 M03
G00 X0.0000 Z0.1000
G40 G01 X0.0000 Z0.0500 F20.0
G01 X0.0000 Z-0.3000 F1.0
G01 X0.0000 Z0.1000 F20.0
G01 X0.0000 Z-0.2500 F20.0
G01 X0.0000 Z-0.5000 F1.0
G01 X0.0000 Z0.1000 F20.0
G00 X0.0000 Z1.0000
M30
%"""

# Round 2's compensation program in a mirror: two cuts away from the chuck, each ending in a shoulder that faces
# the chuck, the first with G40 and the second with G42. With R 0.25 the DRO at the end of a cut says where the
# control takes the tip to be: round 3 read X0.5 Z-0.75 that way for a right-hand tool sent to X1.0 Z-0.5 with G40.
LEFT_HAND_AIR = """\
(LEFT-HAND TOOL, AIR RUN, NO PART, NO TOOL)
G98 G40
G20
T<TOOL> M06
G97 S500 M03
G00 X1.8000 Z-0.7000
G00 X1.0000 Z-0.7000
G40 G01 X1.0000 Z-0.1000 F5.0
G01 X1.6000 Z-0.1000
G40 G00 X1.8000 Z-0.1000
G00 X1.8000 Z-0.7000
G00 X1.0000 Z-0.7000
G42 G01 X1.0000 Z-0.1000 F5.0
G01 X1.6000 Z-0.1000
G40 G00 X1.8000 Z-0.1000
G00 X1.8000 Z0.5000
M30
%"""

# File name on the USB stick: its program.
PROGRAMS = {
    "THRDAWAY": THREAD_AWAY, "TAPOPEN": TAP_OPENED, "DRILLG83": DRILL_CYCLE, "DRILDEEP": DRILL_DEEPER,
    "DRILG130": DRILL_G130, "PECKMOVE": PECKS_AS_MOVES, "LEFTAIR": LEFT_HAND_AIR}
TURNED_PART, DEEP_THREAD = "TURNPART", "DEEPTHRD"  # the two files the operator posts from FreeCAD

# This round's tests: (name, file, what it settles, what comes back), in the order of the sheet.
TESTS = (
    ("Long thread, measured", "", "whether a thread cut in sections falls in one groove, and where it ends", "measurements"),
    ("Threading tool, measured", "", "the threading tool's shape and reach in the addon", "measurements"),
    ("Parting blade depth", "", "how deep the blade may cut", "a measurement"),
    ("Holder codes", "", "the holders the addon draws round its inserts", "the codes"),
    ("Tool types", "", "how a threading tool and a left-hand tool are set at the control", "what the control shows"),
    ("Turned part", TURNED_PART, "the centre of the face after the new way in; the first groove",
     "the G-code as run, measurements"),
    ("Tool change watched", TURNED_PART, "where the carriage is at a tool change, for a long drill", "DRO readings"),
    ("Deep thread", DEEP_THREAD, "whether a thread deeper than 0.050 is cleared on the way back; how many passes; "
                                 "where they end; what follows a thread",
     "the G-code as run, its PT4, DRO readings, measurements"),
    ("Left-hand thread by REV", DEEP_THREAD, "whether a thread runs with the spindle in REV", "what it did"),
    ("Thread away from the chuck", "THRDAWAY", "the other way to a left-hand thread", "the values filled in, what it did"),
    ("Tap cycle opened", "TAPOPEN", "whether G84 makes a TAP event", "the event's fields"),
    ("Tap event typed in", "", "how the control taps", "its PT4, what it did"),
    ("Drill cycle, each peck type", "DRILLG83", "how the control pecks, so that the addon can show it",
     "its PT4, DRO readings"),
    ("Drill cycle, deeper hole", "DRILDEEP", "the rule of VARIABLE pecks. Only if they are not equal", "DRO readings"),
    ("Drill cycle from G130, opened", "DRILG130", "which block a drill cycle is written as", "the event's fields"),
    ("Pecks as moves", "PECKMOVE", "whether a hole can be drilled by plain feeds, whatever the peck type", "what it did"),
    ("Left-hand tool in the air", "LEFTAIR", "where the control takes the tip of a left-hand tool to be", "DRO readings"),
)

# name: (what it is, what goes there, as used in round 5)
VARIABLES = {
    "TOOL": ("a tool's number: the threading tool's here", "3"),
    "TOOL2": ("the same number, two digits", "03"),
    "PITCH": ("1 / threads per inch, 4 decimals. Any pitch will do in the air", "0.0500"),
    "MAJOR": ("any diameter, 4 decimals", "0.7500"),
    "MINOR": ("MAJOR less about 0.07", "0.6800"),
    "CLEAR": ("MAJOR plus 0.25", "1.0000"),
}


def filled(program: str) -> str:
    for name, (_, example) in VARIABLES.items():
        program = program.replace(f"<{name}>", example)
    if "<" in program:
        raise SystemExit(f"a variable has no example in {program.splitlines()[0]}")
    return program


# ----------------------------------------------------------------------------- what is measured

# (name, what, with what). The nominal size is read from the G-code that comes back, not written here.
TURNED_MEASURED = (
    ("threaded diameter", "the diameter the thread goes on. **Before the thread is cut**: the thread takes it away",
     "micrometer, at the lathe"),
    ("large diameter, front", "in front of the groove", "micrometer or comparator"),
    ("large diameter, behind", "behind the groove", "micrometer or comparator"),
    ("groove floor", "its diameter", "comparator"),
    ("groove width", "wall to wall", "comparator"),
    ("groove front wall", "from the faced end", "comparator"),
    ("shoulder", "the shoulder behind the thread, from the faced end", "comparator"),
    ("centre of the face", "flat, a mark or a pip; a pip's height and width", "by eye; drop gauge"),
)
THREAD_MEASURED = (
    ("thread", "within its class, as last time", "comparator"),
    ("last tool mark", "from the faced end to where the thread's last mark ends", "comparator"),
    ("crests", "any scratch along them, from the way back", "by eye"),
)


# The fork's machine settings that an answer goes into, as FreeCAD's machine editor labels them.
PULL_OUT, PAST_END = SETTINGS = ("Outside threads: pull-out (in)", "Thread passes run past Z END")


# ----------------------------------------------------------------------------- checklist

def table(head, rows) -> str:
    """A Markdown table with its columns in line."""
    rows = [tuple(str(cell) for cell in row) for row in rows]
    widths = [max(len(row[column]) for row in (head, *rows)) for column in range(len(head))]

    def line(cells) -> str:
        return "| " + " | ".join(cell.ljust(width) for cell, width in zip(cells, widths, strict=True)) + " |"

    return "\n".join([line(head), "|" + "|".join("-" * (width + 2) for width in widths) + "|", *map(line, rows)])


def write_down(*items: str) -> str:
    """A test's results: the list that closes its section."""
    return "**Write down:**\n\n" + "\n".join(
        textwrap.fill(item, 118, initial_indent="- ", subsequent_indent="  ") for item in items)


MEASURE = ("Measure", "What", "With")
RPM = {name: f"{rpm} RPM" + ("" if name == "threading" else f" and {feed} in/rev") for name, (rpm, feed) in SPEEDS.items()}
TEST_TABLE = table(("Test", "File", "What it settles", "Send back"), TESTS)
SKETCH_TABLE = table(("Dimension", "As saved", "What"), [(f"`{name}`", f"{size:.4f}", what) for name, size, what in SKETCH])
VARIABLE_TABLE = table(("Variable", "What", "In round 5"),
                       [(f"`<{name}>`", what, example) for name, (what, example) in VARIABLES.items()])
LEFT_HAND_TABLE = table(
    ("DRO at the end of", "The control knows the tip is on the tailstock side", "It takes the tool for a right-hand one"),
    [("the G40 cut", "X0.5 Z0.15", "X0.5 Z-0.35"), ("the G42 cut", "X1.0 Z-0.1", "X1.0 Z-0.6")])
ANSWER_TABLE = table(("Answer", "Setting", "Value"), [
    ("Deep thread, air: X on the way back", PULL_OUT, "(X - XM) / 2, rounded down"),
    ("Deep thread, air: Z on a deep pass is the file's ZE", PAST_END, "off")])

# What each test's results are, under the test's name or the part of it that is run.
DOWN = {
    "Long thread, measured": write_down(
        "from the program: its G138 lines (they should differ in ZE only), and the Z where the turning of each section "
        "stopped",
        "the **last** thread: its last groove at full depth and its last tool mark, each from the front face",
        "the width of the groove at the crests, in the **first** section and in the **last**",
        "where a partial thread ended and the next one took over: seen, felt, or nothing"),
    "Threading tool, measured": write_down(
        "**d:** from the flat you touch to the centre of the tip. The addon calls it the tool's reach",
        "**w** and **h**; you had about 0.11 and 0.125",
        "whether the flat you touch is on the insert or on the holder, and anything of the tool that is nearer the chuck "
        "than that flat",
        "whether the tip is in the middle of the tooth"),
    "Parting blade depth": write_down("how deep the blade can cut"),
    "Holder codes": write_down(
        "the code stamped on each turning holder: VNMG right-hand and left-hand, WNMG right-hand and left-hand",
        "the code on a boring bar, if you have one",
        "the code on each insert's box"),
    "Tool types": write_down(
        "the 13 tool types: number and name",
        "the type T3, the threading tool, is set as",
        "for the threading type: where the picture puts **SET Z** (the tool's left side, its tip or its right side), and "
        "SET X",
        "the same for a left-hand turning type, and its number, if there is one"),
    "In FreeCAD": write_down(
        "what you changed in the file: dimensions, the stock, tool numbers and sizes, the thread",
        "the bar: its diameter, and the steel if you know it",
        "whether the job, a Tool Controller and an operation open by double-click: the file was made by a script",
        "whether a path still shows a line from X0 Z0, and whether the Post Process dialog still says the job has not "
        "been post-processed. Both should be gone",
        "anything refused, or odd"),
    "Deep thread, air run": write_down(
        "its PT4 text: four events",
        "on opening: the number of events, the last event's type and X, the # PASSES the THREAD shows",
        "X on the way back, early and near the end of it",
        "the passes counted, and X on the first pass",
        "Z where a deep pass stops going toward the chuck"),
    "Left-hand thread by REV": write_down(
        "whether it runs, or the message it stops with",
        "whether the carriage goes toward the chuck during a pass"),
    "Thread away from the chuck": write_down(
        "the values you filled in",
        "whether it opens, and the Z BEGIN and Z END it shows",
        "whether the carriage moves away from the chuck while it cuts",
        "whether X gets larger at the end of a pass, before the tool goes back",
        "any message"),
    "Turned part": write_down(
        f"`{TURNED_PART}` as you ran it, pasted",
        "T2 and the blade in the tool table: type and R",
        "each measurement of the table"),
    "Tool change watched": write_down(
        "whether the carriage went to REF POSN before it stopped",
        "X and Z on the DRO there, with T2, before you change the tool",
        "X and Z with the blade loaded, before it moves, and whether the carriage moved in between",
        "the REF POSN numbers as they are entered at the control"),
    "Deep thread, cut": write_down(
        f"`{DEEP_THREAD}` as you ran it, pasted",
        "the threading tool: its type in the tool table, the Z you set when its flat touched, the Width set in FreeCAD",
        "each measurement of the table"),
    "Tap cycle opened": write_down(
        "the tool number you filled in",
        "whether it opens, and how many events it has",
        "whether one of them is a TAP, and if so its Z RAPID, Z END, PITCH and RPM"),
    "Tap event typed in": write_down(
        "its PT4 text: one event",
        "anything else the event asked for, such as the hand",
        "whether Z slows down with the spindle",
        "at Z-0.5: the spindle reverses by itself, stops, or keeps turning",
        "whether Z goes back at feed or at rapid"),
    "Drill cycle, each peck type": write_down(
        "the tool number you filled in",
        "its PT4 text",
        "on opening: the number of events, whether one is a DRILL, and its Z RAPID, Z END, # PECKS and feed",
        "the peck type you found set",
        "for each of VARIABLE, FIXED and CHIP BREAK: Z at each turn back, the Z the tool comes back out to after the first "
        "peck, and about the Z where the crawl starts"),
    "Drill cycle, deeper hole": write_down("Z at every turn back: eight of them"),
    "Drill cycle from G130, opened": write_down(
        "whether it opens, and whether its event is a DRILL",
        "its # PECKS, Z RAPID and Z END"),
    "Pecks as moves": write_down(
        "the tool number you filled in",
        "whether it opens, and how many events it has",
        "whether it runs to the end, or the message it stops with",
        "whether it crawls on those two stretches only",
        "whether it pauses between one move and the next"),
    "Left-hand tool in the air": write_down(
        "the tool type you set: its number, and whether it is a left-hand type or the ordinary one",
        "X and Z at the end of the G40 cut",
        "X and Z at the end of the G42 cut"),
}

CHECKLIST = f"""\
# Machine tests, round {ROUND} (print this)

Generated by `generate.py`. In order of what the answers are worth. **At the bench** and **At the control** cut
nothing: do those even if nothing else. Then one part from the bar you find: you fit `turned_part.FCStd` to it and post
two files, **{TURNED_PART}** (the turned part) and **{DEEP_THREAD}** (the deep thread), and fill in the small ones in
`usb/`. Control in INCH mode, files opened with Open As CAM.

A test takes G-code to the lathe and brings back a PT4 or a measured part. Each test ends in a list, **Write down**:
that is its result. A posted file is pasted as you ran it: its numbers are what the measurements are held against. A
PT4 only where a list asks for one; each should be five events or fewer.

{TEST_TABLE}

## At the bench: the long thread, the threading tool, the blade, the holders

**Long thread, measured.** The part and the program of the long thread you cut. Measure on the comparator, from the
front face of the part. The first section was cut by every thread, after every tool change: is the groove wider there?

{DOWN["Long thread, measured"]}

**Threading tool, measured.** As it sits in its holder, seen from above. Z is along the bed:

```
     chuck  <----  Z  ---->  tailstock

     flat you touch on the face of the stock
       |
       |<------- d ------->|
       |_____          ____________   body of the insert, or the holder
             \\        /
              \\      /      h: from the tip up to the body
               \\    /
                \\__/  tip
             |<- w ->|       w: the tooth's width where it meets the body
```

{DOWN["Threading tool, measured"]}

**Parting blade depth.** The groove of the turned part is cut no deeper than this. The blade's width is
{BLADE_MM / 25.4:.4f} ({BLADE_MM} mm) by the insert's code.

{DOWN["Parting blade depth"]}

**Holder codes.**

{DOWN["Holder codes"]}

## At the control, nothing running: tool types

**Tool types.** SET UP, TOOL SET UP, a tool number that is not in use, SET NEW. Read, do not SET.

{DOWN["Tool types"]}

## In FreeCAD: fit the job to the bar, then post

Restart it first if the addon changed. Open `machine-tests/turned_part.FCStd` and save it under another name. It holds
the part, the job with a round stock, three tools and the five operations, computed for a {BAR} bar. Change what the
bar and your tools ask for.

**The part.** The Body's sketch `Profile` is fully constrained: double-click a dimension and type. A diameter is held
as a radius, so type it as `{THREAD} in / 2`.

{SKETCH_TABLE}

- For a smaller part start with the smallest diameter, for a larger one with the largest: no diameter may pass its
  neighbour on the way.
- The large diameter at least 0.03 under the bar, so that it cleans up.
- The threaded diameter is the blank of the thread you pick, a little under its size: {THREAD} for 3/4. The Turn Thread
  panel names the limits when the face is outside them.
- The groove wider than the blade, and no deeper than the blade cuts.

**The stock.** Job, Stock: Radius is half the bar, Height the part's `Length` plus what you face off. As saved:
{BAR / 2:g} in and {FACING - BACK:g} in, {FACING} to face off. A typed stock does not follow the part.

**The tools.** T2 is a VNMG with a 0.8 mm nose, T4 a Grooving bit {BLADE_MM} mm wide, T3 the threading bit, {TOOTH} in
wide with a tip of {TIP}. Give each Tool Controller the number its tool has in your tool table. Set the threading bit's
**Width** to twice the **d** you measured at the bench. The blade's number in the tool table gets **R 0**; touch off
its corner **nearest the chuck** in Z.

**Zero the threading tool the new way.** Touch its flat on the face of the stock as always, but set Z to **+d**, not 0:
the files are for the tool's tip now, and the tip is d in front of the face then. {DEEP_THREAD}'s header gives the
number, as `T3 ZERO: TOUCH ITS CHUCK SIDE ON THE FACE, SET Z +{TOOTH / 2:.4f}`. It must be your d.

**The operations** are there, in the order they are cut, with their faces picked: Turn Face, Turn Rough, Turn Finish
(every face but the groove and the back), Turn Groove, Turn Thread. The faces follow the sketch. Two things do not:

- **The thread.** As saved {PITCH} per inch, class 2A, **Passes {PASSES}**, Spring Passes 1; the size is the one nearest the
  face. Pick a pitch your insert cuts, 14 per inch or coarser: the test needs a thread deeper than 0.050.
- **Turn Thread's Axial Min,** {AXIAL_MIN} in: how far the tool may go, 0.2 in front of the shoulder. Type it again if the
  shoulder moves.

Speeds as tried: T2 {RPM["insert"]}, blade {RPM["blade"]}, thread {RPM["threading"]}. Use your own if you know
better.

**Recompute** the document once after your changes. An operation that cannot be cut says why in the report view.
Posting before the recompute is refused.

**Post twice, with every operation left on.** In the Post Process dialog tick all but Turn Thread for **{TURNED_PART}**,
and only Turn Thread for **{DEEP_THREAD}**. Do not switch operations off in the job: a thread is refused where the
bar has not been turned down for it.

{DEEP_THREAD}'s header must have the line `AIR RUN THIS THREAD FIRST: IT IS DEEPER THAN THE 0.0500 THE TOOL PULLS OUT`.
Without it the thread is too shallow for this test: pick a coarser pitch. Its G138 block has the numbers the air run
goes by: **XB**, the diameter threaded; **XM**, what it is cut to; **ZE**, where the tip stops; **NP**, the passes.

{DOWN["In FreeCAD"]}

## Air runs: the deep thread, and threads the other way

No part. Z 0 at least 2 in clear of the jaws. **Home** (REF POSN) well outside the bar in X and in front of it in Z:
the tool goes there in a straight line.

**Deep thread** (`{DEEP_THREAD}`).

1. Open it. Expected 4 events: POSITION, POSITION, **THREAD, POSITION**, the last with the X of the last G00 in the
   file, and the THREAD with the file's NP as # PASSES.
2. **Save it as PT4.** It says what follows the THREAD better than the screen does.
3. Run it with **TRAKing**: you turn the handwheel and the tool creeps through every move except the threading pass
   itself. On the **last** pass, while the tool goes back toward the tailstock, stop turning and read X. (Without
   TRAKing: feed override down to 10%, which slows rapids too, and press STOP during the way back.)
   - **XB or more:** it clears the thread. Cut it, under **Cut**.
   - **Less**, for instance XM + 0.100: it would drag back through the thread. **Do not cut the deep thread.**
   Read X early on the way back as well as near the end, if you can: it may change on the way.
4. In the same run, **count the passes**: NP and the spring pass, if it takes them all. And read X on the **first**
   pass. With passes of equal volume it is XB less (XB - XM) / the root of their number: a quarter of the way from XB
   to XM for 16 passes, a third for 8.
5. On a deep pass, read Z where the tool stops going toward the chuck: the file's ZE, or farther.

{DOWN["Deep thread, air run"]}

**Left-hand thread by REV.** Start `{DEEP_THREAD}` again and press **REV** instead of FWD when it asks for the tool.
If the carriage does not go toward the chuck during a pass, press STOP. Back to FWD afterwards. Never cut this way: it
needs a left-hand tool upside down.

{DOWN["Left-hand thread by REV"]}

**Thread away from the chuck** (`THRDAWAY`), the other way to a left-hand thread. Fill in the variables first; no `<`
may be left.

```
{THREAD_AWAY}
```

{VARIABLE_TABLE}

Expected {len(events(filled(THREAD_AWAY)))} events, the THREAD with Z BEGIN -0.5 and Z END 0.25.

{DOWN["Thread away from the chuck"]}

## Cut: the turned part, then the deep thread without taking the part out

**Turned part** (`{TURNED_PART}`). The bar out of the chuck by the part's length and room for the blade behind it.
Z ABS 0 is inside the end of the bar by what you face off: the stock's Height less the part's `Length`. An X limit
must allow X-0.15. LOOK at it, then run it with a low feed override at first. The groove's last pass takes 0.004
sideways along the floor: stop if your blade does not like it.

Measure these. The size each should be is in the file you paste.

{table(MEASURE, TURNED_MEASURED)}

{DOWN["Turned part"]}

**Tool change watched.** When `{TURNED_PART}` stops for the blade, read the DRO before you change the tool, and again
when the blade is loaded and before it moves.

{DOWN["Tool change watched"]}

**Deep thread** (`{DEEP_THREAD}`), only if it cleared in the air run, without taking the part out.

{table(MEASURE, THREAD_MEASURED)}

{DOWN["Deep thread, cut"]}

## Tapping, if there is time

No part. Z 0 at least 2 in clear of the jaws.

**Tap cycle opened** (`TAPOPEN`): open it, do not run it. Only `<TOOL>` to fill in.

```
{TAP_OPENED}
```

{DOWN["Tap cycle opened"]}

**Tap event typed in.** No tap in the tool post. An X limit must allow X0.

1. New program, one TAP event: Z RAPID 0.3, Z END -0.5, PITCH 0.02, RPM 300.
2. Save it as PT4.
3. Run it in FWD. Halfway to Z-0.5 turn the spindle override down to 50%, and watch Z.
4. Watch the spindle and Z at Z-0.5, and on the way back.

{DOWN["Tap event typed in"]}

## Drilling, if there is time

No part and no drill. Z 0 at least 2 in clear of the jaws. For the control's own drill cycle: the addon may only show
and simulate it as the control runs it, so it has to know how. Any tool in the post; `<TOOL>` is its number and
`<TOOL2>` the same in two digits. An X limit must allow X0. The feed is 1 in/min on purpose: a rapid is fast and a
feed crawls, so you can see which is which.

**Drill cycle, each peck type** (`DRILLG83`). From Z 0.1 to Z-0.5 in pecks of 0.2: with equal pecks it would turn
back at Z-0.1, Z-0.3 and Z-0.5.

```
{DRILL_CYCLE}
```

1. Open it, and **save it as PT4**.
2. With the highlight on # PECKS press HELP: it shows whether VARIABLE, FIXED or CHIP BREAK is set.
3. Set **VARIABLE**, then **FIXED**, then **CHIP BREAK**. With each:
   - run it with **TRAKing**. Read Z each time the tool turns back from the chuck, and the Z it comes back out to
     after the first peck;
   - run it again without TRAKing. After the first peck the tool comes out and goes back in fast, then crawls: read
     about the Z where the crawl starts.
4. Set the peck type back to what you found.

{DOWN["Drill cycle, each peck type"]}

**Drill cycle, deeper hole** (`DRILDEEP`). Only if VARIABLE did not turn back at Z-0.1, Z-0.3 and Z-0.5. The same
with Z-1.5: eight pecks. Set VARIABLE, run it with TRAKing, and set the peck type back.

{DOWN["Drill cycle, deeper hole"]}

**Drill cycle from G130, opened** (`DRILG130`): open it, do not run it. Expected: a DRILL with # PECKS 3, Z RAPID 0.1
and Z END -0.5.

```
{DRILL_G130}
```

{DOWN["Drill cycle from G130, opened"]}

## A hole as plain feeds, if there is time

No part and no drill. Z 0 at least 2 in clear of the jaws.

**Pecks as moves** (`PECKMOVE`). The addon would rather drill by plain feed moves, so that a hole is drilled the same
whatever peck type the control is set to. `<TOOL>` is a tool with **R 0** in the tool table: the blade's number will
do. An X limit must allow X0.

```
{PECKS_AS_MOVES}
```

Two pecks at X0. Fast down to Z0.05, a crawl to Z-0.3, fast back out to Z0.1. Fast down to Z-0.25, a crawl to Z-0.5,
fast back out. Fast is 20 in/min and the crawl 1 in/min.

1. Open it. Expected {len(events(filled(PECKS_AS_MOVES)))} events: six feeds and a POSITION.
2. Run it, without TRAKing.

{DOWN["Pecks as moves"]}

## A left-hand tool in the air, if there is time

No part and no tool. Z 0 at least 2 in clear of the jaws.

**Left-hand tool in the air** (`LEFTAIR`). For tools that cut away from the chuck: where does the control take the tip
of one to be? `<TOOL>` is a tool number that is not in use. In the tool table give it **R 0.25** and the left-hand
turning type you found under **Tool types**; if there is none, the ordinary turning type. An X limit must allow X0.4.

```
{LEFT_HAND_AIR}
```

Two cuts away from the chuck at X1.0, from Z-0.7 to Z-0.1, each followed by a move out to X1.6: the first with G40,
the second with G42. Expected {len(events(filled(LEFT_HAND_AIR)))} events.

Run it with **TRAKing**. At the end of each cut, when the tool stops going toward the tailstock and before it moves
out, read X and Z on the DRO.

{LEFT_HAND_TABLE}

{DOWN["Left-hand tool in the air"]}

## Answers that go straight into the addon

FreeCAD: Preferences, CAM, **Assets**, the TRAK TRL 1630SX, **Postprocessor** tab. Save, recompute the job, post again.

{ANSWER_TABLE}
"""


def main() -> None:
    if FORK_SETTINGS.exists():  # the checklist must name the settings as the editor does
        source = FORK_SETTINGS.read_text()
        missing = [label for label in SETTINGS if f'"{label}"' not in source]
        if missing:
            raise SystemExit(f"the fork has no setting called {', '.join(missing)}")
    long = [name for name in (*PROGRAMS, TURNED_PART, DEEP_THREAD) if len(name) > 8]
    if long:
        raise SystemExit(f"a file name of more than 8 letters: {', '.join(long)}")
    unknown = [file for _, file, _, _ in TESTS if file and file not in (*PROGRAMS, TURNED_PART, DEEP_THREAD)]
    if unknown or set(PROGRAMS) - {file for _, file, _, _ in TESTS}:
        raise SystemExit("the list of tests and the programs do not name the same files")
    missing = [name for name, *_ in TESTS if not any(part == name or part.startswith(name + ",") for part in DOWN)]
    unused = [part for part in DOWN if f'{{DOWN["{part}"]}}' not in Path(__file__).read_text()]
    if missing or unused:
        raise SystemExit(f"tests with nothing to write down: {missing}; lists that are not on the sheet: {unused}")
    if not (HERE / "turned_part.FCStd").exists():
        raise SystemExit("turned_part.FCStd is missing: run part.sh")
    USB.mkdir(exist_ok=True)
    for old in USB.iterdir():
        old.unlink()
    for name, text in PROGRAMS.items():
        filled(text)
        (USB / f"{name}.CAM").write_bytes((text.replace("\n", "\r\n") + "\r\n").encode("ascii"))
    (HERE / "CHECKLIST.md").write_text(CHECKLIST)
    print("wrote", ", ".join(sorted(p.name for p in USB.iterdir())), "and CHECKLIST.md")


if __name__ == "__main__":
    main()
