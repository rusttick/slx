#!/usr/bin/env python3
"""Generate the current round's machine-test files and checklist.

    python3 machine-tests/generate.py

Writes (do not edit by hand):
    machine-tests/usb/*.CAM    programs with <VARIABLES> for the operator to fill in
    machine-tests/CHECKLIST.md the printable run sheet, with the reply template

What FreeCAD can post is not written here: the checklist says which operations to set up, on the part that
part.py builds and tries. Programs already run are in machine-tests/results/roundN/.
Standard library only. Inch, 4 decimals, CR LF, X = diameter, Z0 = part face.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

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

D11 = """\
(D11 - THREAD AWAY FROM THE CHUCK, AIR RUN, NO PART)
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
D14 = """\
(D14 - G84, OPEN ONLY, DO NOT RUN)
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

# name: (what it is, what goes there, as used in round 5)
VARIABLES = {
    "TOOL": ("the threading tool's number", "3"),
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


# ----------------------------------------------------------------------------- the thread of R6B

FACE, AXIAL_MIN, REACH = 0.742, 0.7, 0.055  # the part of part.py; half the 0.11 the threading tooth is wide
MINORS = {10: 0.5986, 12: 0.6243}  # what the addon posts for 3/4 in 2A and a tip of radius 0.0025: part.py prints it


def z_end(tpi: int) -> float:
    """Where the addon sends the tip: short of Axial Min by the tool's reach and by what the passes may run on."""
    depth = (FACE - MINORS[tpi]) / 2
    return AXIAL_MIN - REACH - depth * math.tan(math.radians(29.5))


def thread_row(tpi: int) -> str:
    minor = MINORS[tpi]
    depth = (FACE - minor) / 2
    mark = z_end(tpi) + (depth + 0.002) * math.tan(math.radians(30))  # Z END and the insert's flank
    overrun = mark + depth * math.tan(math.radians(29.5))
    return (f"| {tpi} | {minor:.4f} | {depth:.3f} | {minor + 0.1:.3f} | -{z_end(tpi):.4f} | {mark:.3f} | "
            f"{overrun:.3f} |")


PASSES = 16  # the manual allows 1 to 99 (8.7); the control has been seen to take 4 and 8


def first_pass(passes: int) -> str:
    """X of the first pass when the control takes that many of equal volume: for 10 per inch, then 12."""
    return " or ".join(f"{FACE - (FACE - minor) / math.sqrt(passes):.3f}" for minor in MINORS.values())


# The fork's machine settings that an answer goes into, as FreeCAD's machine editor labels them.
PULL_OUT, PAST_END = SETTINGS = ("Outside threads: pull-out (in)", "Thread passes run past Z END")


# ----------------------------------------------------------------------------- checklist

CHECKLIST = f"""\
# Machine round {ROUND} (print this)

Generated by `generate.py`. In order of what the answers are worth. **Sections 1 and 2 cut nothing**: do those even
if nothing else. The addon changed on 2026-12-18: a threading tool is zeroed another way (section 3), and where a
thread ends is set another way. Then one part in 4140, 0.9 in bar,
2 in out of the chuck: you post two files from FreeCAD (R6A and R6B) and fill in two small ones (D11 and D14). Control
in INCH mode, files opened with Open As CAM.

## 1. At the bench: the long thread you cut, and the threading tool

**The part and the program of the long thread.** On the comparator, from the front face of the part:

- the last groove that is at full depth, and the last tool mark, of the **last** thread;
- the width of the groove at the crests in the **first** section and in the **last**: the first section was cut by
  every thread, after every tool change. Wider there, and by how much?
- where a partial thread ended and the next one took over: can it be seen or felt?

From the program: its G138 lines (they should differ in ZE only), and the Z where the turning of each section stopped.

**The threading tool**, as it sits in its holder, seen from above. Z is along the bed:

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

- **d:** from the flat you touch to the centre of the tip. The addon calls it the tool's reach.
- **w** and **h**; you had about 0.11 and 0.125.
- Is the flat you touch on the insert or on the holder? Is anything of the tool nearer the chuck than that flat?
- Is the tip in the middle of the tooth?

**The parting blade:** how deep it can cut. 0.1 is needed. Its width is 0.0866 (2.2 mm) by the insert's code.

## 2. At the control, nothing running: the tool types

SET UP, TOOL SET UP, a tool number that is not in use, SET NEW. Read, do not SET.

- The 13 tool types: number and name.
- The type T3, the threading tool, is set as.
- For the threading type, and for a left-hand turning tool if there is one: where does the picture put **SET Z**? At the
  tool's left side, at its tip, or at its right side? And SET X?

## 3. In FreeCAD

Restart it first: the addon has changed. Open `machine-tests/round6_part.FCStd` and save it under another name. The part is
1.4 long: a chamfer, 0.742 to thread, a shoulder at Z-0.900, then 0.850 with a groove 0.250 wide and 0.100 deep.

**Job** on the Body. Machine: TRAK TRL 1630SX. The stock should turn into a cylinder by itself. **Say if it does not.** Then set
Radius **0.45 in** and Height **1.42 in**: 0.02 to face off.

**Tools:** your T2, a Grooving bit with Width **2.2 mm**, and the threading bit of round 5 with its **Width** set to
twice the **d** of section 1 (0.11 in if the tip is in the middle of a 0.11 tooth). The blade's number in the tool
table gets **R 0**; touch off its corner **nearest the chuck** in Z.

**Zero the threading tool the new way.** Touch its flat on the face of the stock as always, but set Z to **+d**, not 0:
the files are for the tool's tip now, and the tip is d in front of the face then. R6B's header gives the number, as
`T3 ZERO: TOUCH ITS CHUCK SIDE ON THE FACE, SET Z +0.0550`. It must be your d.

**Operations, in this order.** Change only what is listed.

| Operation | Tool | Set |
|---|---|---|
| Turn Face | T2 | nothing |
| Turn Rough | T2 | nothing |
| Turn Finish | T2 | Faces: the front face, the chamfer, the 0.742, the shoulder, and the 0.850 on both sides of the groove. Not the groove, not the back |
| Turn Groove | blade | Face: the bottom of the groove |
| Turn Thread | threading | Face: the 0.742. Thread Size 3/4, Thread Pitch 10, class 2A. **Passes {PASSES}**, Spring Passes 1. Containment, Axial Min **-{AXIAL_MIN:g} in**: how far the tool may go. There is no Ends In Material box any more |

Speeds used when this was tried: T2 1000 RPM and 0.005 in/rev, blade 400 RPM and 0.002 in/rev, thread 300 RPM. Use your own
if you know better. Recompute Turn Rough after adding Turn Groove.

**Post twice, with every operation left on.** In the Post Process dialog tick all but Turn Thread for **R6A**, and only
Turn Thread for **R6B**. Do not switch operations off in the job: a thread is now refused where the bar has not been
turned down for it.

While FreeCAD is open: do the paths still show a line from X0 Z0? Does the Post Process dialog still say the job has not
been post-processed? Both should be gone.

Copy the number after `CUT TO X` from R6B's header: that is **M**. Its G138 block has the thread's **ZE**: the tool
stops at Z-{AXIAL_MIN:g}, and its tip short of that by d and by what the passes may run on.

| Threads per inch | M with a tip of 0.0025 | Depth | Pull-out as the manual has it: X | ZE with d = {REACH} | Last mark, passes stop at ZE | Last mark, passes run past it |
|---|---|---|---|---|---|---|
{thread_row(10)}
{thread_row(12)}

With another d the last three move by the difference.

## 4. Air runs, no part, Z 0 at least 2 in clear of the jaws

**Home** (REF POSN) well outside the bar in X and in front of it in Z: the tool goes there in a straight line.

**R6B, the deep thread.**

1. Open R6B. Expected 4 events: POSITION, POSITION, **THREAD, POSITION**. Is the last one there, with the X of the last G00
   in the file (1.1362)? Does the THREAD show # PASSES {PASSES}?
2. **Save it as PT4** and send the text. It is short, and it answers question 1 better than the screen does.
3. Run it with **TRAKing**: you turn the handwheel and the tool creeps through every move except the threading pass
   itself. On the **last** pass, while the tool goes back toward the tailstock, stop turning and read X. (Without
   TRAKing: feed override down to 10%, which slows rapids too, and press STOP during the way back.)
   - **0.742 or more:** it clears the thread. Cut it in section 5.
   - **Less**, for instance M + 0.100: it would drag back through the thread. **Do not cut R6B.** Send the X.
   Read X early on the way back as well as near the end, if you can: does it change on the way?
4. In the same run, **count the passes**: {PASSES + 1} with the spring pass, if it takes all {PASSES}. And read X on the **first**
   pass: {first_pass(PASSES)} (10 or 12 per inch) with {PASSES} passes, {first_pass(8)} if it took 8.
5. On a deep pass, read Z where the tool stops going toward the chuck: the file's ZE, or farther?

**R6B in REV.** For left-hand threads. Start R6B again and press **REV** instead of FWD when it asks for the tool. Does it run, or
stop with a message? Does the carriage go toward the chuck during a pass? If not, press STOP. Back to FWD afterwards. Never
cut this way: it needs a left-hand tool upside down.

**D11**, a thread cut away from the chuck, the other way to a left-hand thread. Fill in the variables first; no `<` may be left.

```
{D11}
```

| Variable | What | In round 5 |
|---|---|---|
{chr(10).join(f"| `<{name}>` | {what} | {example} |" for name, (what, example) in VARIABLES.items())}

Expected {len(events(filled(D11)))} events. Does it open with Z BEGIN -0.5 and Z END 0.25? Does the carriage move away from the chuck while it
cuts? At the end of a pass, does X get larger before the tool goes back?

## 5. Cut: R6A, then R6B without taking the part out

Bar 2 in out of the chuck. Z ABS 0 is **0.02 inside the end of the bar**. An X limit must allow X-0.15. LOOK at R6A, then run it
with a low feed override at first. The groove's last pass takes 0.004 sideways along the floor: stop if your blade does not like it.

Measure before it leaves the chuck:

- the 0.742 and the 0.850, on both sides of the groove
- the groove: bottom 0.650, width 0.250, front wall at Z-1.050
- **the centre of the front face:** flat, a mark or a pip? T2 now comes in another way than in round 5.

Then R6B, only if it cleared in section 4:

- the thread on the comparator, as last time
- from the front face to the **last tool mark**: the number
- any scratch along the crests, from the way back?

## 6. Tapping, if there is time: no part, Z 0 at least 2 in clear of the jaws

**D14: open it, do not run it.** Only `<TOOL>` to fill in. Is one of its events a TAP? If so, its Z RAPID, Z END, PITCH and RPM.

```
{D14}
```

**A TAP event, typed in.** No tap in the tool post. An X limit must allow X0.

1. New program, one TAP event: Z RAPID 0.3, Z END -0.5, PITCH 0.02, RPM 300. Does it ask for anything else, such as the hand?
2. Save it as PT4 and send the text.
3. Run it in FWD. Halfway to Z-0.5 turn the spindle override down to 50%. Does Z slow down too?
4. At Z-0.5 does the spindle reverse by itself, stop, or keep turning? Does Z go back at feed or at rapid?

## 7. Reply

```
long thread: G138 lines: ________________________________________________
             turning stopped at Z=______ ______ ______   last thread: full depth to Z=______ last mark Z=______
             groove at the crests: first section=______ last section=______   where threads met: SEEN/FELT/NOTHING
threading tool: d=______ w=______ h=______ flat on INSERT/HOLDER   nearer the chuck than the flat=________ tip in the middle=_
                Width set in FreeCAD=______   Z set at the control when the flat touched=______
blade: depth=______
tool types: 1=______ 2=______ 3=______ 4=______ 5=______ 6=______ 7=______ 8=______ 9=______ 10=______ 11=______
            12=______ 13=______   T3 is type __
            SET Z, threading type: LEFT SIDE/TIP/RIGHT SIDE  SET X=______   left-hand type __: SET Z=______ SET X=______
FreeCAD: stock a cylinder by itself=_  line from X0 Z0 gone=_  "not post-processed" gone=_  refused or odd: ____________
R6B: events=__ last event=POSITION/THREAD at X______   # PASSES=__   M=______ ZE=______   (+ the PT4 text)
R6B air: X on the way back=______ near the end of it=______   passes counted=__ first pass X=______ Z on a deep pass=______
R6B in REV: runs=_ toward_chuck=_ message=________
D11: opens=_ Z_BEGIN=______ Z_END=______ away_from_chuck=_ pulls_out_to_larger_X=_ message=________
R6A cut: 0.742=______ 0.850 front=______ behind=______ groove bottom=______ width=______ wall Z=______
         centre of the face=FLAT/MARK/PIP
R6B cut: thread in class=_ last mark=______ scratched crests=_
D14: opens=_ events=__ TAP=_ Z_RAPID=______ Z_END=______ PITCH=______ RPM=____
TAP typed in: asks_more=________ Z_slows=_ at_Z_END=REVERSES/STOPS/KEEPS ON Z_back=FEED/RAPID   (+ the PT4 text)
```

Paste R6A and R6B as posted too.

## 8. Answers that go straight into the addon

FreeCAD: Preferences, CAM, **Assets**, the TRAK TRL 1630SX, **Postprocessor** tab. Save, recompute the job, post again.

| Answer | Setting | Value |
|---|---|---|
| X on the way back | {PULL_OUT} | (X - M) / 2, rounded down |
| Z on a deep pass is ZE, or the last mark is the nearer to "stop at ZE" in the table | {PAST_END} | off |
"""


def main() -> None:
    if FORK_SETTINGS.exists():  # the checklist must name the settings as the editor does
        source = FORK_SETTINGS.read_text()
        missing = [label for label in SETTINGS if f'"{label}"' not in source]
        if missing:
            raise SystemExit(f"the fork has no setting called {', '.join(missing)}")
    USB.mkdir(exist_ok=True)
    for old in USB.iterdir():
        old.unlink()
    for name, text in (("D11", D11), ("D14", D14)):
        filled(text)
        (USB / f"{name}.CAM").write_bytes((text.replace("\n", "\r\n") + "\r\n").encode("ascii"))
    (HERE / "CHECKLIST.md").write_text(CHECKLIST)
    print("wrote", ", ".join(sorted(p.name for p in USB.iterdir())), "and CHECKLIST.md")


if __name__ == "__main__":
    main()
