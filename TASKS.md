# Build list, 2026-12-19

With a radius in the tool table G40 follows the nose centre, and G41/G42 cut the programmed size: proven in metal
for diameters, faces, tapers and arcs (`turning_baseline.md`).

| # | Task | State |
|---|---|---|
| 1 | Post: passes as the part's edge with G41/G42, approach and departure of at least R | built |
| 2 | Rough: toward the chuck only, passes at round diameters from the stock, Enter Recesses (on), ramped entry | built |
| 3 | Rough: skip grooves that have a Turn Groove, list what it cannot reach | built |
| 4 | Turn Face: G42 toward the centre | built |
| 5 | Turn Groove: from a face, G40, R 0, chuck-side corner | built |
| 6 | Radius check at each tool change, a machine setting, off by default | built |
| 7 | Reach: 2 degree free cutting angle; say that the holder is not checked; warn when nose radius exceeds depth of cut | built |
| 8 | Profile and Chamfer off the toolbar and menu | built |
| 9 | Panels, help, icons, registration | built, opened off screen |
| 10 | Tests, docs, golden files | done |
| 11 | A posted program for the next visit | done |
| 12 | G40 and the sense of left and right as machine settings | done |
| 13 | Grooves in a bore | done |
| 16 | The machine editor explains itself | done |
| 17 | Limits from any point, edge or face | done |
| 18 | Turn Finish: exactly the faces picked, or the whole outside as now | done |
| 20 | Header warning for outside threads deeper than the pull-out, a machine setting | done |
| 22 | Nose radius applied by the control or by FreeCAD, a machine setting | done |
| 24 | The default stock: a cylinder exactly round the body, which follows it until it is edited | done |
| 25 | Turn Finish from the front face: start clear of the face and feed in | built; a cut will show whether the mark is gone |
| 21 | The move after a thread: straight out beside the stock | built; the event list has to show it |
| 26 | Round 6: cuts for the bar and tools at hand, a groove with the parting tool | written; with the user |
| 27 | Round 6: a bore and an inside thread | waits for the user's stock sizes and tool list |
| 19 | Live centre: keep every operation and the radius check clear of it | after the chuck and whole toolholders are modelled |
| 14 | Left-hand tools, cutting away from the chuck | can start; needs a lathe test of G42 away from the chuck; the tools are at hand |
| 39 | Tool presets: VNMG in MVJNL, WNMG in MWLNL | built; the codes are taken, not read off the holders; no operation cuts with them, and Turn Rough does not refuse them |
| 15 | Left-hand threads | after the lathe tests Left-hand thread by REV and Thread away from the chuck |
| 23 | G40 after every pass: a machine setting, also in the Post Process dialog, off by default | done |
| 28 | Stock passed on: every operation starts from what the ones before it leave; any body as stock | built; opened only by script; nothing cut |
| 29 | A path is drawn from its own first move, not from the origin; no "not posted" note in the Post Process dialog | built; seen off screen only |
| 30 | Tool presets: A2 cut-off 2.2 mm, NTK3R threading | built; the blade's reach and the NTK3R's shape are not known |
| 32 | Turn Long Thread: rough, finish and thread a section at a time | built; opened only by script; the user cut one by hand, not with the operation |
| 34 | A laydown threading insert as a shape of its own, with four catalogue inserts | built; sizes are a catalogue's |
| 35 | Tool outlines with shoulders: the stock between operations, the rapid check, the simulator | built; the simulator's view not seen |
| 36 | Turn Thread from its limits alone: several faces, no Ends In Material, one check, the tool's reach, zeroing in the header | built; nothing cut with it; round 6 runs on it |
| 37 | The insert against the thread: a full profile's pitch, a tooth too short | built |
| 38 | A shape for the user's own threading insert | waits for the bench measurements of round 6 |
| 33 | Knurling by cutting: any pattern | not started; see below |

Not built: the holder in the checks (the panels say so), grooves in a face, a last roughing pass along
the contour.

## 33. Knurling by cutting

A cut knurl is threads: a diamond is a right-hand and a left-hand thread of many starts on one diameter, a straight
knurl a groove along Z at many angles of the spindle. The control's THREAD event has # STARTS, 1 to 10 in a G138.

Waits for:

- left-hand threads (15), so for round 6's Left-hand thread by REV and Thread away from the chuck;
- more starts than ten: whether a thread begun at another Z BEGIN, by a part of the pitch, falls between the others.
  A lathe test;
- a lead of many times the groove's width: how fast the slide may go at the lowest spindle speed, 150 RPM;
- from the user: which patterns, how deep, and the tool.
