#!/usr/bin/env python3
"""Generate the current round's machine-test files and checklist.

    python3 machine-tests/generate.py

Writes (do not edit by hand):
    machine-tests/usb/*.CAM    copy to the USB stick folder lathe-tests
    machine-tests/CHECKLIST.md the printable run sheet, with the reply template

Programs already run are in machine-tests/results/roundN/.
Standard library only. Inch, 4 decimals, CR LF, X = diameter, Z0 = part face.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
USB = HERE / "usb"
POSTED = HERE / "posted"  # programs made by the TurningAddon fork: see posted.py
FORK_SETTINGS = HERE.parent.parent / "TurningAddon" / "protolathe" / "machine.py"
USB_FOLDER = "lathe-tests"
ROUND = 3


def f(v: float) -> str:
    text = f"{v:.4f}"
    return "0.0000" if text == "-0.0000" else text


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


# ----------------------------------------------------------------------------- programs

def d9() -> str:
    """The moves of D1 with no repeated coordinate and no repeated G00 or G01."""
    return "\n".join([
        "(D9 - MODAL BLOCKS, OPEN ONLY)", "G98 G40", "G20", "T11 M06", "G97 S500 M03",
        "G00 X1.8000 Z0.1000",
        "X1.0000",
        "G40 G01 X1.0000 Z-0.5000 F5.0",
        "X1.6000",
        "G00 X1.8000",
        "Z0.1000",
        "M30", "%"])


D3_NOSE = 0.0313  # the nose radius the expected sizes are worked out for
D3_G40 = (1.0, -0.9)  # the G40 band: diameter, Z of its shoulder
D3_G41 = (0.9, -0.5)  # the G41 band
D3_CHAMFER = 0.1  # 45 degrees, on the front of the G41 band


def d3() -> str:
    """One part that shows which of G40 and G41 cuts the programmed size.

    A G40 band behind a G41 band with a 45 degree chamfer, the last pass of both 0.0125 deep.
    Round 2 (C1) put them one nose radius apart, so at most one can be the programmed size. Every
    leg is longer than the nose radius, and the tool is off the part where compensation starts
    and ends.
    """
    lines = ["(D3 - G40 BAND AND G41 BAND, REAL CUT)", "G99 G40", "G20", "T10 M06", "G97 S600 M03",
             "G00 X1.5000 Z0.1000"]
    for dia, z in ((1.15, -0.88), (1.075, -0.89), (1.025, -0.895), D3_G40):
        lines += [f"G00 X{f(dia)} Z0.1000", f"G40 G01 X{f(dia)} Z{f(z)} F0.0040", f"G01 X1.5000 Z{f(z)}",
                  "G00 X1.5000 Z0.1000"]
    for dia, z, chamfer in ((0.95, -0.49, 0.0), (0.925, -0.495, 0.05), (*D3_G41, D3_CHAMFER)):
        if chamfer:  # the chamfer's line, carried on to Z0.1 in front of the part
            lines += [f"G00 X{f(dia - 2 * (chamfer + 0.1))} Z0.1000", f"G41 G01 X{f(dia)} Z{f(-chamfer)} F0.0040",
                      f"G01 X{f(dia)} Z{f(z)}"]
        else:
            lines += [f"G00 X{f(dia)} Z0.1000", f"G41 G01 X{f(dia)} Z{f(z)} F0.0040"]
        lines += [f"G01 X1.1000 Z{f(z)}", f"G40 G00 X1.5000 Z{f(z)}", "G00 X1.5000 Z0.1000"]
    return "\n".join(lines + ["M30", "%"])


def d3_sizes(g40_off: float, g41_off: float, chamfer: float, nose: float = D3_NOSE) -> str:
    """The sizes to expect: how many nose radii too deep each band is cut, and the chamfer's length."""
    (dia40, z40), (dia41, z41) = D3_G40, D3_G41
    return (f"{dia40 - 2 * g40_off * nose:.4f} | {-z40 + g40_off * nose:.4f} | {dia41 - 2 * g41_off * nose:.4f} | "
            f"{-z41 + g41_off * nose:.4f} | {chamfer:.4f}")


D4_MINOR = 0.9437 - 0.0722 + 2 * 0.002  # 1-12 UNF-3A: mid pitch diameter, a sharp V under it, a tip of R0.002


def d4(name: str = "D4", rpm: int = 300) -> str:
    """A 1-12 UNF-3A thread on a 1.0000 diameter that stops in solid material.

    A G138, as the TurningAddon fork posts a thread: the block the lathe accepted as C4 (no N
    numbers) with the minor diameter after Z BEGIN. The minor is for an insert with a tip of
    radius 0.002. D4B is the same at half the speed.
    """
    return "\n".join([
        f"({name} - THREAD ENDING IN MATERIAL, REAL CUT)", "G98 G40", "G20", "T12 M06", f"G97 S{rpm} M03",
        "G00 X1.2362 Z0.2500",
        f"G138 XB+1.0000A ZB+0.2500A XM+{f(D4_MINOR)}A XE+1.0000A ZE-0.5000A PI0.0833 NP08 SP01 A29.500 SI1 ST01 "
        f"S{rpm:04d} T12",
        "G00 X1.2362 Z0.2500",
        "M30", "%"])


def d11() -> str:
    """D4's thread cut from the chuck end toward the tailstock, in air: a left-hand thread with the spindle forward."""
    return "\n".join([
        "(D11 - THREAD AWAY FROM THE CHUCK, AIR RUN, NO PART)", "G98 G40", "G20", "T12 M06", "G97 S300 M03",
        "G00 X1.2362 Z-0.5000",
        f"G138 XB+1.0000A ZB-0.5000A XM+{f(D4_MINOR)}A XE+1.0000A ZE+0.2500A PI0.0833 NP04 SP00 A29.500 SI1 ST01 "
        "S0300 T12",
        "G00 X1.2362 Z0.2500",
        "M30", "%"])


D3_ROWS = "\n".join(f"| {name} | {sizes} |" for name, sizes in (
    ("A: G41 cuts the programmed size", d3_sizes(1, 0, D3_CHAMFER)),
    ("B: G40 cuts the programmed size", d3_sizes(0, -1, D3_CHAMFER - D3_NOSE)),
    ("C: both do, and R is ignored", d3_sizes(0, 0, D3_CHAMFER - (2 - math.sqrt(2)) * D3_NOSE))))
D3, D4, D4B, D9, D11 = d3(), d4(), d4("D4B", 150), d9(), d11()
D10 = (POSTED / "D10.CAM").read_bytes().decode("ascii").replace("\r\n", "\n").rstrip("\n")
D10_READS = re.search(r"DRO MUST READ (X\S+ Z[\d.]+\d)", D10).group(1)
# The first roughing cut: a G41 block with its X left out, and its feed said earlier.
D10_CUT = next(n for n, line in events(D10) if "G41 G01 Z" in line)
D10_X, D10_Z = re.search(r"G00 (X[\d.]+)\nN\d+ G41 G01 (Z-[\d.]+)\n", D10).groups()
D10_FEED = re.search(r"F([\d.]+)", D10).group(1)
D4_PASSES = [1.0 - (1.0 - D4_MINOR) * math.sqrt(n / 8) for n in range(1, 9)]
D4_DEPTH = (1.0 - D4_MINOR) / 2
D4_MARK = 0.5 + (D4_DEPTH + 0.002) * math.tan(math.radians(30))  # Z END and the insert's flank
D4_MARK_OVERRUN = D4_MARK + D4_DEPTH * math.tan(math.radians(29.5))


# The fork's machine settings that an answer goes into, as FreeCAD's machine editor labels them.
BY, FOLLOWS, CHECK, SHORTEST, PULL_OUT, PAST_END, IN_MATERIAL = SETTINGS = (
    "Nose radius applied by", "G40 follows", "Radius check at tool changes", "Shortest segment (in)",
    "Outside threads: pull-out (in)", "Thread passes run past Z END", "Thread ending in material")


# ----------------------------------------------------------------------------- checklist

CHECKLIST = f"""\
# Machine round {ROUND} checklist, what is left (print this)

Generated by `generate.py`. Copy `machine-tests/usb/*.CAM` into the USB folder `{USB_FOLDER}`.
Control in INCH mode. Open each file with Open As CAM. Fill in the reply template at the end.

- D9 is only opened. D10 is opened and its first moves run in the air. D11 is an air
  run. D3, D4 and D4B cut metal, after an air
  run.
- Short of time: D3 alone. Every turning file rests on it.
- **Into a setting** under a test says which answers go straight into the addon, and where. Section 7 says how.
  Every other answer needs a change to the addon first.

## 1. D3: which of G40 and G41 cuts the programmed size (the most important test)

```
{D3}
```

Expected {len(events(D3))} events. One part: a band cut with G40 (1.0000 diameter, shoulder at 0.9000) and in front
of it a band cut with G41 (0.9000 diameter, shoulder at 0.5000) with a 0.1000 x 45 degree chamfer.

Setup:

1. Aluminium or plastic bar, 1.25 to 1.30 in diameter, at least 1.5 in sticking out of the chuck. No
   tailstock.
2. T10: a right-hand turning tool. Use an insert with a 1/32 nose if you can. In the tool table check
   its TYPE (1, right-hand turn/face), RADIUS (.0313 for a 1/32 nose) and that X MOD and Z MOD are 0.
   Write all of them down.
3. DRO mode, tool 10: face the end by hand, then Z ABS SET 0 there. Take a skim cut along the OD by
   hand, measure that diameter with a micrometer, then X ABS SET to the measured value.
4. Check S600 and F.004 per rev suit the material; change them in the events if not. Do not change X
   or Z.
5. First run it in the air: move Z ABS 0 at least 2 in away from the part, run, then set Z back by
   touching the face again. X on the DRO must not go below 0.45 (the last pass starts near 0.5), nor Z
   below -0.95.
6. Cut it with the feed override low. Single step the first pass.

**Measure before taking the part out, all from the faced end:** both diameters with a micrometer, both
shoulders and the length of the chamfer (faced end to its outer edge) with a caliper.

Sizes to expect with RADIUS {D3_NOSE} in the tool table. With another RADIUS the G40 diameter in row A is
1.0000 less twice it:

| | G40 diameter | G40 shoulder | G41 diameter | G41 shoulder | Chamfer |
|---|---|---|---|---|---|
{D3_ROWS}

A is what rounds 2 and 3 point to. C goes against round 2. Diameters within 0.003 and lengths within 0.008
of a row count as that row. Anything else: send the numbers, cut nothing more with G41 or G40.

**Into a setting:**

- Row A: nothing to change.
- Row B or C: **{BY}**: FreeCAD, and **{FOLLOWS}**: Tool tip. Both, or the sizes are wrong.
- No row: no setting helps. Post nothing for cutting.

## 2. D9: short blocks (open only)

```
{D9}
```

D1's moves with nothing repeated: no X or Z that stays the same, no second G00 or G01 in a row.
Open it. Does it open with {len(events(D9))} events, as D1 did, and does LOOK show the same step?

**Into a setting:** both yes: **Duplicate Commands** off, on the Options tab. Otherwise leave it on.

## 3. D10: a whole part from the fork (open, look, step the first moves in the air)

Not cut: D3 comes first. A 1-8 stud: face, rough, groove, finish, thread, with three tools. New to the
control: M00, and roughing as G41 passes.

1. Open it. Expected {len(events(D10))} events. Any message word for word. Then look at event {D10_CUT}, the first roughing cut:
   TOOL OFFSET LEFT, X BEGIN and X END both {D10_X[1:]}, Z END {D10_Z[1:]}, feed {D10_FEED} per rev. The file leaves out
   what has not changed, also beside G41, which this control has not been shown yet.
2. LOOK: roughing lines at the diameters they cut, a groove, the chamfered outline.
3. TOOL PATH: does it draw without an error? With R .0315 the path should run .03 beside the lines.
4. No part in the chuck. T10's RADIUS at .0315. Run in single step up to the first stop only. Does it stop and
   ask for GO? The DRO should read **{D10_READS}**, within 0.001.
5. Stop the program, set T10's RADIUS to .0157 and do step 4 again: X should read about 0.031 higher and Z
   0.016 higher. Put the radius back.

**Into a setting:**

- It does not stop, or the DRO reads the same with both radii: **{CHECK}**: off.
- It does not open, or event {D10_CUT} has other numbers: **Duplicate Parameters** on, on the Options tab. Every block is
  then written in full.
- Opening or TOOL PATH gives Warning 5664, tool compensation failed: **{SHORTEST}**: 0.001.
- Any other message or reading: no setting. Send it word for word.

## 4. D4: a thread that stops in solid material (no relief)

```
{D4}
```

Expected {len(events(D4))} events: POSITION, THREAD. A 1-12 UNF-3A thread from Z0.25 to Z-0.5 on a
1.0000 diameter, 8 passes and a spring pass at 300 RPM. The questions: what the control leaves
where the thread stops, a ring cut all the way round or a groove that fades out; and whether it
cuts to the minor diameter the file gives, {f(D4_MINOR)}.

**Air run it first, with no part in the chuck.** This thread is {D4_DEPTH:.3f} deep and the manual has the tool
pull out only 0.050. On the last pass read X on the DRO while the tool goes back along Z:

- above 1.0000: it clears the thread. Go on and cut.
- about {D4_MINOR + 0.1:.3f}: it would drag back through the thread. Do not cut D4 or D4B; report the X.

Setup:

1. A bar turned to 1.0000 diameter for at least 0.8 from its end, Z 0 on the end. Turn it by hand. For
   another diameter set X BEGIN and X END in the THREAD event to it, and change X MINOR by the same amount
   as X BEGIN.
2. T12: the threading tool, set up in the tool table. If its insert does not cut 12 threads per
   inch, change PITCH in the THREAD event; note the pitch used.
   X MINOR {f(D4_MINOR)} suits an insert with a tip of radius 0.002. For a blunter one add twice
   its tip radius, less 0.004, to X MINOR in the event; note the value used.

Run it, watching the DRO and the end of each pass. Then look at the end of the thread:

1. X on the DRO during every pass, in order. Only the first and the last if it goes too fast to
   write down. Expected: {" ".join(f"{x:.3f}" for x in D4_PASSES)}.
2. At the end of a pass, does the tool pull out at once, or sit there for a moment first?
3. RING: a groove of full depth goes all the way round where the thread stops. FADE: the groove
   gets shallower and vanishes. Which is it, and over how much of a turn does it vanish (1/4,
   1/2, 1, more)?
4. Measure from the end of the bar to the farthest tool mark. About {D4_MARK:.3f} means every pass
   stopped at Z END; about {D4_MARK_OVERRUN:.3f} means the deepest passes ran past it.

Then D4B: the same thread at 150 RPM instead of 300, on another bar turned to the same diameter
at least 0.6 long. Look at points 2 to 4 again. If the fade covers about half as much of a turn as
it did, the tool takes the same time to pull out at any speed, and other speeds can be predicted.
If it covers the same part of a turn, it follows the spindle.

**Into a setting:**

- X of the air run: **{PULL_OUT}**: take X MINOR from it and halve the rest, rounded down. With X MINOR
  {f(D4_MINOR)}, {D4_MINOR + 0.1:.4f} gives 0.0500, which is what it is now, and 1.1000 gives {math.floor((1.1 - D4_MINOR) / 2 * 1e4) / 1e4:.4f}. A deeper
  thread is then marked "air run this thread first" in its file. If the tool drags, that mark is all the addon
  does: cut no thread that has it.
- Last mark at about {D4_MARK:.3f}: **{PAST_END}**: off. At {D4_MARK_OVERRUN:.3f}, or between: leave it on.
- RING or FADE: **{IN_MATERIAL}**: Leaves a ring, or Fades out. It changes what the addon tells you, not
  the cut: with RING the control cannot make a thread that must fade out.

No setting: a last pass that does not reach X MINOR, the pause at the end of a pass, the depth of each pass, and
all of D4B.

## 5. D11: a thread cut away from the chuck (air run, no part)

```
{D11}
```

For left-hand threads, which the fork cannot make yet. With the spindle forward, a thread cut from the chuck
end toward the tailstock is left-handed. Expected {len(events(D11))} events. Z 0 at least 1.5 in clear of the jaws, no part, spindle
FWD, feed override low. Does it open with Z BEGIN -0.5 and Z END 0.25? While it cuts, does the carriage move
away from the chuck? At the end of a pass, does X get larger before the tool goes back?

No setting: left-hand threads have to be built first, whatever the answer.

## 6. Information

The Save As list of formats. No setting.

## 7. After the visit: putting answers into the addon

1. FreeCAD: Preferences, CAM, **Assets**. Select the TRAK TRL 1630SX and edit it.
2. The settings are on the **Postprocessor** tab; the two Duplicate ones are on the **Options** tab. Change only what a
   test above names. A changed setting is marked and has a Reset.
3. Save. Open the job, **recompute** it, and post again: a file posted before does not change.
4. Read the new file's header.

| Test | Answer | Setting | Value |
|---|---|---|---|
| D3 | row B or C | {BY} | FreeCAD |
| | | {FOLLOWS} | Tool tip |
| D9 | opens, same step | Duplicate Commands (Options tab) | off |
| D10 | does not open, or event {D10_CUT} is wrong | Duplicate Parameters (Options tab) | on |
| D10 | no stop, or the same DRO with both radii | {CHECK} | off |
| D10 | Warning 5664 | {SHORTEST} | 0.001 |
| D4 air run | X on the way back | {PULL_OUT} | (X - X MINOR) / 2 |
| D4 | last mark about {D4_MARK:.3f} | {PAST_END} | off |
| D4 | RING or FADE | {IN_MATERIAL} | Leaves a ring, Fades out |

## Reply template

```
D9: opens=_ events=__ LOOK_same=_
D3: type=__ R=______ material=________ skim_OD=______ events=__
    G40: diameter=______ shoulder=______   G41: diameter=______ shoulder=______ chamfer=______
D10: opens=_ events=___ event{D10_CUT}_ok=_ LOOK_ok=_ TOOL_PATH_ok=_ message=________________
    stops_for_GO=_  DRO=X______ Z______   with R .0157: X______ Z______
D11: opens=_ Z_BEGIN=______ Z_END=______ cuts_away_from_chuck=_ pulls_out_to_larger_X=_ message=____________
D4 air run: last pass goes back at X=______
D4: pitch=______ X_MINOR=______ X=_____ _____ _____ _____ _____ _____ _____ _____ spring=_____
    pulls_out_at_once=_  end=RING/FADE over ____ turn  last_mark=______
D4B (150 RPM): pulls_out_at_once=_  end=RING/FADE over ____ turn  last_mark=______
SaveAs=________________
```
"""


def write(path: Path, text: str) -> None:
    path.write_bytes((text.replace("\n", "\r\n") + "\r\n").encode("ascii"))


def main() -> None:
    if FORK_SETTINGS.exists():  # the checklist must name the settings as the editor does
        source = FORK_SETTINGS.read_text()
        missing = [label for label in SETTINGS if f'"{label}"' not in source]
        if missing:
            raise SystemExit(f"the fork has no setting called {', '.join(missing)}")
    USB.mkdir(exist_ok=True)
    for old in USB.iterdir():
        old.unlink()
    for name, text in (("D3", D3), ("D4", D4), ("D4B", D4B), ("D9", D9), ("D11", D11)):
        write(USB / f"{name}.CAM", text)
    (USB / "D10.CAM").write_bytes((POSTED / "D10.CAM").read_bytes())
    (HERE / "CHECKLIST.md").write_text(CHECKLIST)
    print("wrote", ", ".join(sorted(p.name for p in USB.iterdir())), "and CHECKLIST.md")


if __name__ == "__main__":
    main()
