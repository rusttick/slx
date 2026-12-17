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
ROUND = 5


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

def d12() -> str:
    """Two cuts with G41 and nothing that cancels it: does this control need the G40 before a rapid?

    A POSITION event has no tool offset (round 1, CT03AIN.PT4; manual 8.1), so once the file is events
    nothing should be left to cancel. The second cut does not say G41 again. The first and the last
    event are the same point, so the DRO shows whether the rapids moved the tool over.
    """
    return "\n".join([
        "(D12 - NO G40 AFTER A CUT, AIR RUN, NO PART)", "G99 G40", "G20", "T2 M06", "G97 S1000 M03",
        "G00 X1.5000 Z0.1000",
        "G00 X1.0000",
        "G41 G01 Z-0.5000 F0.0050",
        "G01 X1.2000",
        "G00 X1.5000 Z-0.4000",
        "G00 Z0.1000",
        "G00 X0.9000",
        "G01 Z-0.4000",
        "G01 X1.1000",
        "G00 X1.5000 Z-0.3000",
        "G00 Z0.1000",
        "M30", "%"])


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


def d14() -> str:
    """G84, which the manual does not list: does the converter make a TAP event of it?

    G83's layout (manual 12.12.2), with the feed of a 0.05 pitch at 300 RPM. The PITCH the event shows
    says how F was read: 0.05 as a feed, 15 as the pitch.
    """
    return "\n".join([
        "(D14 - G84, OPEN ONLY, DO NOT RUN)", "G98 G40", "G20", "T12 M06", "G97 S300 M03",
        "G00 X0.0000 Z0.3000",
        "G84 Z-0.5000 R0.3000 F15.0",
        "G80",
        "G00 X0.0000 Z1.0000",
        "M30", "%"])


D4, D4B, D11, D12, D14 = d4(), d4("D4B", 150), d11(), d12(), d14()
D13 = (POSTED / "D13.CAM").read_text(encoding="ascii").replace("\r\n", "\n").strip()
T2_NOSE = float(re.search(r"T2 NOSE R([\d.]+)", D13).group(1))
D12_RAPID = f"X{f(1.5 - 2 * T2_NOSE)} Z{f(0.1 - T2_NOSE)}"  # the tip, with the nose centre at X1.5 Z0.1
D4_PASSES = [1.0 - (1.0 - D4_MINOR) * math.sqrt(n / 8) for n in range(1, 9)]
D4_DEPTH = (1.0 - D4_MINOR) / 2
D4_MARK = 0.5 + (D4_DEPTH + 0.002) * math.tan(math.radians(30))  # Z END and the insert's flank
D4_MARK_OVERRUN = D4_MARK + D4_DEPTH * math.tan(math.radians(29.5))


# The fork's machine settings that an answer goes into, as FreeCAD's machine editor labels them.
EVERY_PASS, SHORTEST, PULL_OUT, PAST_END, IN_MATERIAL = SETTINGS = (
    "G40 after every pass", "Shortest segment (in)",
    "Outside threads: pull-out (in)", "Thread passes run past Z END", "Thread ending in material")


# ----------------------------------------------------------------------------- checklist

CHECKLIST = f"""\
# Machine round {ROUND} checklist (print this)

Generated by `generate.py`. Copy `machine-tests/usb/*.CAM` into the USB folder `{USB_FOLDER}`.
Control in INCH mode. Open each file with Open As CAM. Fill in the reply template at the end.

- D12, D11, D4 in REV and the TAP event run in the air. D14 is only opened. D13, D4 and D4B cut metal, after an air run.
- Short of time: D12 and D13, then D4's air run in FWD and in REV.
- **Into a setting** under a test says which answers go straight into the addon, and where. Section 7 says how.
  Every other answer needs a change to the addon first.

## 1. D12: is G40 needed before a rapid? (air run, no part)

```
{D12}
```

T2 with RADIUS {T2_NOSE} in the tool table. Two cuts with G41 and no G40 after them.

1. Open it. Expected {len(events(D12))} events. Are events 2, 3, 6 and 7 all TOOL OFFSET LEFT?
2. No part, Z 0 at least 1 in clear of the jaws. Single step. Read the DRO at the end of event 1, halfway through
   event 2, and at the end of event {len(events(D12))}. Expected: **{D12_RAPID}**, then X1.0000, then the first one again.

**Into a setting:**

- All LEFT, and the last reading is the first one: rapids take no offset. **{EVERY_PASS}**: off.
- The last reading is not the first: a rapid keeps the offset. Leave it on.
- Event 6 is not LEFT: the offset has to be said again for each cut. Leave it on; the addon needs a change first.

## 2. D13: rough and finish a part with arcs (cut)

Posted by the addon for T2, nose {T2_NOSE}: face, rough to 0.0098 over, finish. Straight cuts and tapers are proven. New:
arcs both ways and a face cut from the centre out.

1. Aluminium or plastic bar, 1.5 to 1.6 in diameter, at least 1.75 in out of the chuck. Z ABS 0 is 0.04 inside the
   end of the bar: the program faces that much off. An X limit must allow X -0.15.
2. Open it. Expected {len(events(D13))} events. LOOK: a rounded front corner and a fillet up to the large diameter.
3. Air run it first.
4. Cut it, feed override low at first.

**Measure before it leaves the chuck:** the small diameter, 1.0000, and the large one, 1.4000. Both radii are 0.2000:
does a gauge fit the corner and the fillet? Is there a pip in the middle of the face? Any step where a straight
meets an arc?

**Into a setting:**

- Opening or running it gives Warning 5664, tool compensation failed: **{SHORTEST}**: 0.001.
- Any other message or size: no setting. Send it word for word.

## 3. D4: a thread that stops in solid material (no relief)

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

## 4. D4 in REV: the same thread with the spindle in reverse (air run, no part)

For left-hand threads, which the fork cannot make yet. In reverse, a thread cut toward the chuck is left-handed. Do it
right after D4's air run: the same file and tool, **no part in the chuck**, Z 0 at least 1.5 in clear of the jaws,
tailstock well back, feed override low.

1. Start D4 again. When the control asks for the tool, press **REV** instead of FWD, then GO.
2. Does it run, or stop with a message? Does the carriage move toward the chuck during a pass? If it goes the other
   way, press STOP and report that.
3. Read the DRO at the end of the last pass. Expected, as in FWD: X{f(D4_MINOR)} Z-0.5000.

Press FWD again for the next program. Do not cut with the spindle in REV: it needs a left-hand tool, upside down.

No setting: left-hand threads have to be built first, whatever the answer.

## 5. D11: a thread cut away from the chuck (air run, no part)

```
{D11}
```

The other way to a left-hand thread. With the spindle forward, a thread cut from the chuck
end toward the tailstock is left-handed. Expected {len(events(D11))} events. Z 0 at least 1.5 in clear of the jaws, no part, spindle
FWD, feed override low. Does it open with Z BEGIN -0.5 and Z END 0.25? While it cuts, does the carriage move
away from the chuck? At the end of a pass, does X get larger before the tool goes back?

No setting: left-hand threads have to be built first, whatever the answer.

## 6. Tapping (one file to open, one event typed in and run in the air)

The fork cannot tap yet. Do not put a tap in: the manual wants a floating tap holder for this event (8.10).

**D14: open it, do not run it.**

```
{D14}
```

How many events, and is one of them a TAP? If so, note its Z RAPID, Z END, PITCH and RPM.

**The TAP event, typed in.** No part, no tap, Z 0 at least 1.5 in clear of the jaws. An X limit must allow X0.

1. New program with one TAP event: Z RAPID 0.3, Z END -0.5, PITCH 0.02, RPM 300, TOOL # 12. Does it ask for anything
   else, such as right or left hand?
2. Save it as PT4 and send the file's text: it is short.
3. Run it with the spindle in FWD. About halfway to Z-0.5 turn the spindle override down to 50%. Does Z slow down too?
   If not, the feed does not follow the spindle.
4. At Z-0.5, does the spindle reverse by itself, stop, or keep turning forward? Does Z go back at the same feed, or at
   rapid? If it waits, note the message.

No setting: tapping has to be built first.

## 7. After the visit: putting answers into the addon

1. FreeCAD: Preferences, CAM, **Assets**. Select the TRAK TRL 1630SX and edit it.
2. The settings are on the **Postprocessor** tab. {EVERY_PASS} is on the Post Process dialog's Options tab as
   well, for one file. Change only what a test above names. A changed setting is marked and has a Reset.
3. Save. Open the job, **recompute** it, and post again: a file posted before does not change.
4. Read the new file's header.

| Test | Answer | Setting | Value |
|---|---|---|---|
| D12 | all LEFT, the same DRO at the first and last event | {EVERY_PASS} | off |
| D13 | Warning 5664 | {SHORTEST} | 0.001 |
| D4 air run | X on the way back | {PULL_OUT} | (X - X MINOR) / 2 |
| D4 | last mark about {D4_MARK:.3f} | {PAST_END} | off |
| D4 | RING or FADE | {IN_MATERIAL} | Leaves a ring, Fades out |

## Reply template

```
D12: opens=_ events=__ 2,3,6,7_LEFT=_  DRO event 1: X______ Z______  mid event 2: X______  last event: X______ Z______
D13: opens=_ events=__ message=________________
     small=______ large=______ corner_fits=_ fillet_fits=_ pip=_ steps=_
D11: opens=_ Z_BEGIN=______ Z_END=______ cuts_away_from_chuck=_ pulls_out_to_larger_X=_ message=____________
D4 air run: last pass goes back at X=______
D4 in REV: runs=_ toward_chuck=_ end of last pass: X______ Z______ message=____________
D4: pitch=______ X_MINOR=______ X=_____ _____ _____ _____ _____ _____ _____ _____ spring=_____
    pulls_out_at_once=_  end=RING/FADE over ____ turn  last_mark=______
D4B (150 RPM): pulls_out_at_once=_  end=RING/FADE over ____ turn  last_mark=______
D14: opens=_ events=__ TAP=_ Z_RAPID=______ Z_END=______ PITCH=______ RPM=____
TAP typed in: asks_more=____________ Z_slows_with_spindle=_ at_Z_END spindle=REVERSES/STOPS/KEEPS ON
     Z_back=FEED/RAPID message=____________   (and the PT4 file's text)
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
    for name, text in (("D4", D4), ("D4B", D4B), ("D11", D11), ("D12", D12), ("D14", D14)):
        write(USB / f"{name}.CAM", text)
    (USB / "D13.CAM").write_bytes((POSTED / "D13.CAM").read_bytes())
    (HERE / "CHECKLIST.md").write_text(CHECKLIST)
    print("wrote", ", ".join(sorted(p.name for p in USB.iterdir())), "and CHECKLIST.md")


if __name__ == "__main__":
    main()
