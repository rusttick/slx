# Machine tests

A machine test takes **G-code to the lathe** and brings back **a PT4 or a measured part**. It asks what the control
does with a program. It does not ask how a model and a job become that program: that is the addon's own business, and
its tests are in the fork.

Each round is one visit to the lathe. What comes back for a test is the G-code as it was run, the PT4 if the test asks
for one (five events or fewer), and the measurements, as short text. Every answer becomes a desk test later.

A test is called by what it settles: **Deep thread**, **Tool types**, **Pecks as moves**. A file that goes to the
control has a name of 8 letters or fewer. The steps a test releases are named as `plan2.md` in the fork names them.

- `turned_part.FCStd`: the FreeCAD file for the tests that the addon posts: the part, its job, a round stock, the
  tools and the operations, computed and ready to post. Its sketch is fully constrained. The operator fits the sketch
  and the stock to the bar that is at hand, sets the tools, recomputes and posts.
- `part.py`, `part.sh`, `sizes.py`: what makes that file. `part.sh` runs `part.py` in FreeCAD's GUI off screen, since a
  job made without the GUI has no editors when it is opened. It writes the file only if the sketch is fully
  constrained and the job computes and posts, opens it again, and tries it on a smaller and a larger bar. `sizes.py`
  holds the part's sizes for it and for the sheet.
- `generate.py`: makes the checklist and the programs with `<VARIABLES>` to fill in. Edit it and re-run; don't edit
  the outputs. It gives no number that a posted file would hold: the sheet says where in the file to read it. It also
  holds a small model of the converter (which blocks become events), used for the event counts it expects.
- `usb/`: programs to fill in, then copy into the USB folder `lathe-tests`.
- `CHECKLIST.md`: the printable run sheet. It opens with the round's tests, what each settles and what to send back.
  Each test ends in its own list, **Write down**, which is its result; a cut lists its measurements by name. There is
  no reply form. It says which answers go straight into the addon's machine settings; `generate.py` checks that the
  fork still calls them that, and that every test has its list.
- `results/roundN/`: what came back, with `notes.md`. Files there keep the names they were run under; each
  `notes.md` says what a file was.

A program that was cut and measured to size becomes a golden file in the fork, at the desk: a job there is made to
post exactly that program, and from then on the fork must keep posting it. `NOTES.md` lists the golden files that wait
for a test.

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
