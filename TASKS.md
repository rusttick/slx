# Build list, 2026-12-17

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
| 14 | Left-hand tools, cutting away from the chuck | can start; needs a lathe test of G42 away from the chuck |
| 15 | Left-hand threads | after R6B in REV and D11 |
| 23 | G40 after every pass: a machine setting, also in the Post Process dialog, off by default | done |
| 28 | Stock passed on: every operation starts from what the ones before it leave; any body as stock | built; opened only by script; nothing cut |

Not built: the holder in the checks (the panels say so), grooves in a face, a last roughing pass along
the contour.
