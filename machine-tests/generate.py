#!/usr/bin/env python3
"""Generate the current round's machine-test files and checklist.

    python3 machine-tests/generate.py

Writes (do not edit by hand):
    machine-tests/usb/*.CAM    copy to the USB stick folder lathe-tests
    machine-tests/CHECKLIST.md the printable run sheet, with the reply template

Programs that must be the TurningAddon fork's own output are in machine-tests/posted/, made by
posted.py; they go to the USB folder byte for byte. Earlier rounds' programs are kept in
machine-tests/results/roundN/.
Standard library only. Inch, 4 decimals, CR LF, X = diameter, Z0 = part face.
"""

from __future__ import annotations

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
USB = HERE / "usb"
POSTED = HERE / "posted"
USB_FOLDER = "lathe-tests"
ROUND = 3


def f(v: float) -> str:
    text = f"{v:.4f}"
    return "0.0000" if text == "-0.0000" else text


# ----------------------------------------------------------------------------- converter model

MOTION = re.compile(r"\bG(13[78]|0?[0-3])\b")


def events(program: str) -> list[tuple[int, str]]:
    """Predict events (number, source line) as the control's .CAM converter makes them.

    Rules from rounds 1-2: G01/G02/G03 each make one event, and so does G137; G138 is taken to
    do the same. A G00 makes no event when the next motion block feeds (it becomes that event's
    begin point); otherwise, also before a thread, it makes a POSITION.
    """
    moves = [(int(m.group(1)), line) for line in program.splitlines()
             if (m := MOTION.search(line.split("(")[0]))]
    out = []
    for i, (g, line) in enumerate(moves):
        if g == 0 and i + 1 < len(moves) and moves[i + 1][0] in (1, 2, 3):
            continue
        out.append((len(out) + 1, line))
    return out


def event_of(program: str, marker: str) -> int:
    return next(n for n, line in events(program) if marker in line)


# ----------------------------------------------------------------------------- programs

def d1() -> str:
    """One OD step and shoulder under G40, run with T11 at R 0 and then R .25."""
    return "\n".join([
        "(D1 - G40 WITH R 0 AND R.25, AIR RUN)", "G98 G40", "G20", "T11 M06", "G97 S500 M03",
        "G00 X1.8000 Z0.1000",
        "G00 X1.0000 Z0.1000",
        "G40 G01 X1.0000 Z-0.5000 F5.0",
        "G01 X1.6000 Z-0.5000",
        "G00 X1.8000 Z-0.5000",
        "G00 X1.8000 Z0.1000",
        "M30", "%"])


D2_LENGTHS = (0.001, 0.0008, 0.0005, 0.0003)


def d2() -> str:
    """Tiny convex corner breaks under G41, one group per length, longest first.

    Each group: a long OD cut, then axial, 45-degree and radial segments of the group's length,
    then a long radial cut down. Every corner is convex, so only length can make it fail.
    """
    lines = ["(D2 - SHORTEST SEGMENT UNDER G41, AIR RUN)", "G98 G40", "G20", "T10 M06",
             "G97 S500 M03"]
    for k, length in enumerate(D2_LENGTHS):
        zs = -0.5 * k
        x, z = 1.0, zs - 0.2
        lines += [f"G00 X1.8000 Z{f(zs + 0.1)}",
                  f"G00 X1.0000 Z{f(zs + 0.1)}",
                  f"G41 G01 X1.0000 Z{f(z)} F5.0"]
        z -= length
        lines.append(f"G01 X{f(x)} Z{f(z)} (L{k + 1}A)")
        x, z = x - 2 * length, z - length
        lines.append(f"G01 X{f(x)} Z{f(z)} (L{k + 1}B)")
        x -= 2 * length
        lines.append(f"G01 X{f(x)} Z{f(z)} (L{k + 1}C)")
        lines += [f"G01 X0.8000 Z{f(z)}", f"G40 G00 X1.8000 Z{f(z)}"]
    return "\n".join(lines + ["G00 X1.8000 Z0.1000", "M30", "%"])


def d3() -> str:
    """A real finishing cut: two G41 passes to a 1.0000 diameter, shoulder at Z-0.7500."""
    lines = ["(D3 - REAL CUT, T10 TRUE NOSE RADIUS IN TOOL TABLE)", "G99 G40", "G20", "T10 M06",
             "G97 S600 M03", "G00 X1.3500 Z0.1000"]
    for dia in (1.05, 1.0):
        lines += [f"G00 X{f(dia)} Z0.1000",
                  f"G41 G01 X{f(dia)} Z-0.7500 F0.0040",
                  "G01 X1.3000 Z-0.7500",
                  "G40 G00 X1.3500 Z-0.7500",
                  "G00 X1.3500 Z0.1000"]
    return "\n".join(lines + ["M30", "%"])


D4_MINOR = 0.9437 - 0.0722 + 2 * 0.002  # 1-12 UNF-3A: mid pitch diameter, a sharp V under it, a tip of R0.002


def d4() -> str:
    """A 1-12 UNF-3A thread on D3's 1.0000 diameter that stops in solid material, 0.25 short of the shoulder.

    A G138, as the TurningAddon fork posts a thread: the block the lathe accepted as C4 (no N
    numbers) with the minor diameter after Z BEGIN. The minor is for an insert with a tip of
    radius 0.002.
    """
    return "\n".join([
        "(D4 - THREAD ENDING IN MATERIAL, REAL CUT)", "G98 G40", "G20", "T12 M06", "G97 S300 M03",
        "G00 X1.2362 Z0.2500",
        f"G138 XB+1.0000A ZB+0.2500A XM+{f(D4_MINOR)}A XE+1.0000A ZE-0.5000A PI0.0833 NP08 SP01 A29.500 SI1 ST01 "
        "S0300 T12",
        "G00 X1.2362 Z0.2500",
        "M30", "%"])


def d6() -> str:
    """An inside 1-12 thread in air: what SI0 becomes, where its passes run and which way it pulls out.

    A G138 with the bore, 0.9100, as its minor diameter and 1.0000 as its major.
    """
    return "\n".join([
        "(D6 - INSIDE THREAD, AIR RUN, NO PART)", "G98 G40", "G20", "T12 M06", "G97 S300 M03",
        "G00 X0.7500 Z0.2500",
        "G138 XB+1.0000A ZB+0.2500A XM+0.9100A XE+1.0000A ZE-0.5000A PI0.0833 NP04 SP00 A29.500 SI0 ST01 S0300 T12",
        "G00 X0.7500 Z0.2500",
        "M30", "%"])


def posted(name: str) -> str:
    """A program the fork posted, as text with plain line ends."""
    return (POSTED / f"{name}.CAM").read_bytes().decode("ascii").replace("\r\n", "\n").rstrip("\n")


D1, D2, D3, D4, D6 = d1(), d2(), d3(), d4(), d6()
D5, D7 = posted("D5"), posted("D7")
D5_ARC = event_of(D5, "G02")
D5_THREAD = event_of(D5, "G138")


def d2_groups() -> str:
    rows = []
    for k, length in enumerate(D2_LENGTHS):
        first, last = event_of(D2, f"(L{k + 1}A)"), event_of(D2, f"(L{k + 1}C)")
        rows.append(f"    events {first:>2}-{last:<2}  segments {f(length)} in")
    return "\n".join(rows)


# ----------------------------------------------------------------------------- checklist

CHECKLIST = f"""\
# Machine round {ROUND} checklist (print this)

Generated by `generate.py`. Copy `machine-tests/usb/*.CAM` into the USB folder `{USB_FOLDER}`.
Control in INCH mode. Open each file with Open As CAM. Fill in the reply template at the end.

- No part in the chuck: D1, D2 and D6 are air runs (door closed, feed override low). D5, D7
  and D8 are only opened, not run.
- D3 and D4 cut metal. D4 can be run on its own.
- Threads need D5 and D4 most: every thread is now a G138, which the control has not seen yet.
  D1 decides whether roughing files can be trusted.

## 1. D1: does G40 use the nose radius?

```
{D1}
```

Expected {len(events(D1))} events. Air run it twice, both times with T11, marking the
cross-slide during the Z cut (event 2) as in round 2:

1. T11 RADIUS 0 (SET UP, TOOL TABLE). Run. Mark the cross-slide. Also note TOOL PATH.
2. T11 RADIUS .25. Run. Measure from the first mark: deeper into the part, farther away, or
   the same, and by how much. Does TOOL PATH draw the path differently from step 1?

The same position means G40 ignores R. A shift of .25 means G40 drives the nose centre along
the programmed line. Put T11 back afterwards.

## 2. D2: shortest segment under G41

```
{D2}
```

Four groups of tiny corner breaks, longest first. All corners are convex, so a failure is about
length only:

{d2_groups()}

Set T10's RADIUS to .0313 if it isn't already, and note the radius used. Air run. Record
whether it runs, or the exact warning text with its event number.

## 3. D5: a program as the fork posts it (open only)

```
{D5}
```

Posted by the TurningAddon fork: a finishing cut and a 1-8 UNC-2A thread whose diameter, start
and end came from the model's face. New to the control:

- G138, the custom thread, with an N number (event {D5_THREAD}). It gives the major diameter
  as X BEGIN and the minor as XM, so the program sets the thread's depth, not the control.
- A negative X: the face is entered from past centre.
- An arc whose I and K are rounded so its ends are not exactly the same distance from the
  centre (event {D5_ARC}).

Open it. Expected {len(events(D5))} events. Do not run it. Record whether it opens, the number
of events, any message word for word, and what the THREAD event shows for X MINOR (the file
says 0.8366).

Only if D5 does not open: open D5A (the finishing cut alone), D5B (the G138 thread alone) and
D5C (the same thread as a G92, one X for each pass) and record which of them open. For D5C
also record what kind of event the G92 becomes and its number of passes.

## 4. D6: an inside thread in air

```
{D6}
```

Expected 3 events: POSITION, THREAD, POSITION. No part in the chuck; Z 0 anywhere at least an
inch clear of the jaws. Any tool as T12. The file gives a bore of 0.9100 as the minor
diameter and 1.0000 as the major.

1. Open it. What does the THREAD event show for SIDE?
2. Air run it. Read X on the DRO during the first pass and during the last (fourth) pass. An
   inside thread should start near 0.91 and end at 1.0000.
3. At the end of a pass, does X pull out toward the centre (X gets smaller) or away from it?

## 5. D7: a long roughing program (open only)

The fork's roughing program for a small part: {len(D7.splitlines())} lines, expected {len(events(D7))} events. Open it.
Do not run it. Record whether it opens, the number of events, and roughly how many seconds
opening takes.

## 6. D8: line feeds only (open only)

D1 again, with each line ended by a line feed alone instead of carriage return and line feed.
Open it. Does it open with {len(events(D1))} events, as D1 did?

## 7. D3: a real finishing cut (compensation side and radius, measured)

```
{D3}
```

Setup:

1. Chuck stock at least 1.25 in diameter with at least 1.25 in sticking out.
2. T10: the real turning insert. In the tool table set its RADIUS to the insert's true nose
   radius (for example .0313 for a 1/32 nose).
3. DRO mode, tool 10: face the end by hand, then Z ABS SET 0 there. Take a skim cut along the
   OD by hand, measure that diameter, then X ABS SET to the measured value.
4. Check S600 and F.004 per rev suit your material; change them in the events if not.
5. Run with the feed override low, single step if you prefer.

Measure: the finished diameter (program 1.0000) and the shoulder's distance from the faced end
(program 0.7500).

## 8. D4: a thread that stops in solid material (no relief)

```
{D4}
```

Expected 3 events: POSITION, THREAD, POSITION. A 1-12 UNF-3A thread from Z0.25 to Z-0.5 on a
1.0000 diameter, 8 passes and a spring pass at 300 RPM, as a G138. Run it after D5 has shown
that the control opens a G138. The questions: what the control leaves where the thread stops,
a ring cut all the way round or a groove that fades out; and whether it cuts to the minor
diameter the file gives, {f(D4_MINOR)}.

Setup:

1. The part D3 leaves, still in the chuck with its X and Z zero: 1.0000 diameter, shoulder at
   Z-0.75. The thread stops 0.25 short of the shoulder. Without D3, use any bar with a turned
   diameter at least 0.6 long, Z 0 on its end, and set X BEGIN and X END in the THREAD event to
   that diameter.
2. T12: the threading tool, set up in the tool table. If its insert does not cut 12 threads per
   inch, change PITCH in the THREAD event; note the pitch used.
   X MINOR {f(D4_MINOR)} suits an insert with a tip of radius 0.002. For a blunter one add twice
   its tip radius, less 0.004, to X MINOR in the event; note the value used.
3. If the real part will be threaded at another RPM, set that RPM in the event and note it.

Run it, watching the DRO and the end of each pass. Then look at the end of the thread:

1. X on the DRO during the first pass and during the last pass. The last should be X MINOR.
2. At the end of a pass, does the tool pull out at once, or sit there for a moment first?
3. RING: a groove of full depth goes all the way round where the thread stops. FADE: the groove
   gets shallower and vanishes. Which is it, and over how much of a turn does it vanish (1/4,
   1/2, 1, more)?
4. Measure from the end of the bar to the farthest tool mark. About 0.53 means every pass
   stopped at Z END; about 0.56 means the deepest passes ran past it.

## 9. Information

The Save As list of formats.

## Reply template

```
D1: R0->R.25 shift=________ (deeper/farther/same, how much)  toolpath_changes=_
D2: R=______ runs=_ warning=________________ event=__
D5: opens=_ events=__ thread_X_MINOR=______ message=________________
    (if not: D5A opens=_ D5B opens=_ D5C opens=_ becomes=________ passes=__)
D6: opens=_ side=______ first_X=______ last_X=______ pulls_out=smaller/larger X
D7: opens=_ events=___ seconds=___
D8: opens=_ events=__
D3: R=______ OD=______ shoulder=______
D4: pitch=______ RPM=____ X_MINOR=______ first_X=______ last_X=______ pulls_out_at_once=_
    end=RING/FADE over ____ turn  last_mark=______
SaveAs=________________
```
"""


def write(path: Path, text: str) -> None:
    path.write_bytes((text.replace("\n", "\r\n") + "\r\n").encode("ascii"))


def main() -> None:
    USB.mkdir(exist_ok=True)
    for old in USB.iterdir():
        old.unlink()
    for name, text in (("D1", D1), ("D2", D2), ("D3", D3), ("D4", D4), ("D6", D6)):
        write(USB / f"{name}.CAM", text)
    for path in sorted(POSTED.glob("*.CAM")):
        (USB / path.name).write_bytes(path.read_bytes())
    (USB / "D8.CAM").write_bytes((D1 + "\n").encode("ascii"))
    (HERE / "CHECKLIST.md").write_text(CHECKLIST)
    print("wrote", ", ".join(sorted(p.name for p in USB.iterdir())), "and CHECKLIST.md")


if __name__ == "__main__":
    main()
