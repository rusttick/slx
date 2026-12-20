# Machine tests

Each round is one visit to the lathe. It answers a few questions with short text replies, and every answer becomes
a desk test later.

A test is called by what it settles: **Deep thread**, **Tool types**, **Pecks as moves**. A file that goes to the
control has a name of 8 letters or fewer. The steps a test releases are named as `plan2.md` in the fork names them.

- `part.py`, `test_part.FCStd`: the part the operator sets up in FreeCAD, and a trial of the operations the
  checklist asks for.
- `generate.py`: makes the checklist and the programs with `<VARIABLES>` to fill in. Edit it and re-run; don't edit
  the outputs. It also holds a small model of the converter (which blocks become events), checked against rounds 1–5.
- `usb/`: programs to fill in, then copy into the USB folder `lathe-tests`.
- `CHECKLIST.md`: the printable run sheet. It opens with the round's tests and what each settles, and ends in the
  reply template. It says which answers go straight into the addon's machine settings; `generate.py` checks that the
  fork still calls them that.
- `posted.py`, `posted/`: two programs posted by the fork itself for an earlier round, a whole stud (`STUD`) and a
  profile with arcs (`ARCPROF`). Both are from before G40 after every pass was off; run `posted.py` again before
  using one.
- `results/roundN/`: what came back, with `notes.md`. Files there keep the names they were run under; each
  `notes.md` says what a file was.

## This round: round 6

In the order of the sheet. The last three were added as air runs "if there is time".

| Test | Kind | Releases |
|---|---|---|
| Long thread, measured | bench | Turn Long Thread's rule for where sections end |
| Threading tool, measured | bench | **Tool research**; the threading ToolBit's Width |
| Parting blade depth | bench | **Tool research**; the groove of the turned part |
| Holder codes | bench | **Tool research** |
| Tool types | read at the control | **Left-hand tool setting** |
| Turned part | cut, posted from FreeCAD | the way into a face; Turn Groove's first cut |
| Tool change watched | watched during the turned part | **Drill and REF POSN in the header** |
| Deep thread | opened, air run, cut | two machine settings; what follows a thread, which **Thread stores its program** rewrites |
| Left-hand thread by REV | air run | left-hand threads |
| Thread away from the chuck | air run | left-hand threads |
| Tap cycle opened, Tap event typed in | opened; air run | tapping |
| Drill cycle, each peck type | opened, air run | **Drill cycle model** |
| Drill cycle, deeper hole | air run, only if VARIABLE's pecks are not equal | **Drill cycle model** |
| Drill cycle from G130, opened | opened | **Cycle as the operation's choice** |
| Pecks as moves | air run | **Peck planner** |
| Left-hand tool in the air | air run | **Left-hand tool setting** |

## Waiting

No program is written for these yet.

| Test | Kind | Waits for | Releases |
|---|---|---|---|
| Left-hand back shoulder | cut, from a file written by hand | **Tool types** and **Left-hand tool in the air**; a left-hand tool set at the lathe | **Turn Rough, left-hand** |
| First left-hand part | cut, posted | **Turn Finish, left-hand** is built | left-hand cuts trusted; the Z MOD |
| Posted hole | air run, then drilled, posted | **Turn Peck Drill** and **Drill and REF POSN in the header** are built | Turn Peck Drill trusted |
| Cycle hole beside its simulation | air run, then drilled, posted | **Cycle as the operation's choice** is built | the cycle's simulation trusted |
| First bore, First inside thread | cut, posted | the operator's stock sizes and tool list | bores and inside threads trusted |
| Thread fade at half the RPM | cut | **Deep thread** is cut | threads as a helix in the simulator |

## Earlier rounds

| Round | What was run | What it showed |
|---|---|---|
| 2 | Compensation, a finishing file, short segments, a G137 thread, a metric file. Opened, some air run | G41 is the left of the travel; the shortest segment; G21 switches the control |
| 3 | G40 with a nose radius, short segments under G41, a posted finish with a G138 thread, an inside thread, a long file, line feeds alone. In the air | G40 follows the nose's centre; an inside thread pulls out toward the axis |
| 4 | The operator's own programs, the first metal: a diameter, a face, two tapers, M00, short blocks | G41 and G42 cut the programmed size |
| 5 | Three programs posted by the addon from the operator's own parts, in 4140: a shoulder, arcs, a 3/4-20 thread that stops in material | no G40 between passes; arcs to size; a thread with no relief fades out |
