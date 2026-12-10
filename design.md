# Design

## 1. Decisions

- Geometry comes from a section of the solid on the XZ plane, as in the TurningAddon. Fillets
  and chamfers are ordinary arcs and lines; no feature intent is recovered.
- Output is `.CAM` G-code only. Roughing and finishing are separate files.
- Finishing output is **part geometry** with G41/G42; the control applies the nose radius once.
  FreeCAD displays and simulates the nose-radius path.
- FreeCAD writes only the tool number (`Tn M06`). The user keeps the lathe tool table in step with
  FreeCAD. The file's header comments and a printed setup sheet state each tool's nose radius.
- Geometry other than lines and circles is approximated within a tolerance set on the operation.
- Machine facts are settings in a machine profile. Machine tests change values, not the plan.

## 2. Where the code lives

Everything is in this repository, as our own FreeCAD addon. **FreeCAD, the TurningAddon and
LibLathe are used unchanged**; they are dependencies.

```
src/protolathe/        plain Python, no FreeCAD import
  contour.py           Line / Arc model, mm, double precision
  rounding.py          round vertices once, refit arc centres, I/K
  arcs.py              direction, 180° split, reachability checks, biarc fitting
  threads.py           standard thread tables (lookup by type, size, class) and G137 words
  offset.py            exact offset of lines and arcs (display path)
  profile.py           machine profile: settings, values, sources
  cam.py               .CAM writer, header comments
  setup_sheet.py       printed sheet: XZ drawing with N numbers, block table, tool list
  converter.py         model of the control's .CAM → event conversion
freecad/               the FreeCAD addon
  Init.py              registers the post folder (Path.Preferences.addAddonPostPath)
  adapter.py           solid → exact contour, via the TurningAddon's getSectionProfile()
  finish_op.py         "ProtoTRAK Finish" operation (FeaturePython)
  lathe_thread.py      "Lathe Thread" annotation on a cylindrical face (FeaturePython)
  thread_op.py         "ProtoTRAK Thread" operation
  post/prototrak_post.py   new-style PostProcessor subclass
tests/                 unit, property, golden, converter, FreeCAD integration
machine-tests/         lathe rounds and results
```

Dependencies, pinned: FreeCAD 27.1.0dev, TurningAddon 6.1, LibLathe 0.6.1. Python 3.13, as in
FreeCAD's pixi build; pytest, hypothesis, ruff.

## 3. Data flow

- **Finishing.** `adapter.py` takes the exact section from `getSectionProfile()` (in
  `PathTurnAddonHelpers.py`), not `getRotationalProfile()`, which quietly falls back to
  approximations. Edges that aren't lines or circles go through biarc fitting. The Finish
  operation clips the contour to its limits, runs the reachability checks, and stores two
  things: the contour (for the post) and a display path offset by the nose radius (`obj.Path`,
  with G18). The post reads the contour through `Postable.source` and ignores `obj.Path`.
- **Roughing.** The TurningAddon's Rough operation, unchanged (LibLathe passes). The post
  writes its path with G40 and merges segments below the minimum length.
- **Threads.** The Thread operation collects the thread specs in the model (§5) and the post
  writes one G137 for each.
- **Drill, bore:** G83 and G85, later.

## 4. Arcs

1. **Direction from geometry.** Compute the turn from centre, start and end in the lathe XZ
   frame and apply the profile rule: G02 is clockwise seen from above, with +X toward the
   viewer's feet and +Z to the right. On an OD a convex corner is G02, a concave fillet G03.
   FreeCAD's and LibLathe's orientation flags are never used.
2. **Round once, then fit.** Round every vertex to 4 decimals (3 in mm). Recompute each arc's
   centre on the perpendicular bisector of its rounded chord, keeping the model radius. Write
   I and K (radius increments) from the rounded start. Neighbouring blocks share identical
   endpoints, so the control's events are connective.
3. **No arc over 180°.** The ARC event stores end point, radius and direction only, so longer
   arcs are split, at quadrant points.
4. **Reachability.** Refuse a concave arc whose radius is smaller than the nose radius, naming
   the edge. An arc shorter than the minimum segment becomes a line or merges with its
   neighbour.
5. **Other curves → biarcs** within the operation's tolerance: fewer events than lines,
   tangent joins, nothing below the minimum segment. The header states the tolerance.
6. **Display.** The nose-radius offset of an arc is a concentric arc, so the display path is
   exact too. If FreeCAD's viewer or simulator mishandles XZ arcs, polylines are acceptable for
   display only.
7. **Roughing** stays LibLathe polylines: straight passes plus a clean-up pass, where chords
   cost little.

To watch: after rounding, nearly tangent edges meet at tiny angles. If the control's
compensation rejects them as it rejects tiny segments, add a profile setting that snaps such
corners to exact tangency.

## 5. Threads

The model holds plain cylinders and a thread spec; the addon looks up every dimension. A
helical thread is never modelled: the section would cut through the teeth.

### Where the dimensions come from

`threads.py` reads the thread tables FreeCAD ships in `CAM/Data/Threads/`:

- UN (UNC, UNF and other Unified sizes): external 2A and 3A, internal 2B and 3B;
- ISO metric, coarse and fine: external 6g and 4g6g, internal 6H.

Each row gives the pitch (or TPI) and the major, pitch and minor diameter limits, for example
`1-8 2A: major 0.9980–0.9830, pitch 0.9168–0.9100, minor 0.8446–0.8330`. You pick type, size
and class from lists; nothing is typed in or looked up by hand.

- **Local additions:** `threads-local.csv` (same columns) adds sizes or forms the tables lack,
  such as 8-UN series or Acme. A local row overrides a FreeCAD row with the same name.
- **Data quality:** FreeCAD's tables come from published charts, and some columns are computed
  (`sources.txt` in that folder). Check the sizes you rely on against ASME B1.1 or ISO 965 once,
  and correct them in `threads-local.csv`.
- Anything else uses Custom: pitch, major, minor and flank angle entered on the spec.

### OD (external) thread workflow

1. **Model the blank.** In the revolve sketch, draw the threaded length as a plain cylinder at
   the nominal major diameter (1.000 for 1-8 UNC). Draw the lead-in chamfer and any relief
   groove as real geometry.
2. **Add the spec.** Select that cylindrical face, then Lathe Thread (our addon). In the task
   panel:
   - choose type, size and class (for example UNC, 1-8, 2A);
   - set starts (default 1);
   - the thread length defaults to the whole face, starting at its end away from the chuck;
     set a shorter length if needed.

   The panel shows what it looked up: pitch, major, pitch and minor limits, and the diameter
   the blank will be turned to. The Lathe Thread object sits in the tree next to the Body.
3. **In the CAM job:**
   - the Finish operation turns that face to the class's mid-tolerance major diameter
     (0.9905 for 1-8 2A), not the modelled 1.000, and says so in the header;
   - add a ProtoTRAK Thread operation: tool number, passes, spring passes, plunge angle
     (default 29.5°). It picks up every Lathe Thread in the model, or the ones selected.

### ID (internal) thread workflow

1. **Through a PartDesign Hole (preferred).** Put a Hole on the spindle axis. Threaded on,
   Model thread **off** (cosmetic, FreeCAD's default). Choose type, size and class from the
   Hole's own lists, plus depth and thread depth. FreeCAD cuts the bore at the tap-drill
   diameter. The addon reads the Hole's properties directly; no extra object is needed.
2. **Any other bore** (from a revolve or a pocket, or a size the Hole lacks): model the bore as
   a plain cylinder at the nominal minor diameter and add a Lathe Thread to its face, as for an
   OD. The addon sees from the face that it is internal.
3. **In the CAM job:** the Finish operation bores that face to the class's mid-tolerance minor
   diameter (0.8775 for 1-8 2B), not the tap-drill size. Then a ProtoTRAK Thread operation as
   for an OD.

The addon refuses, with a message naming the feature: a Hole or thread face off the spindle
axis, Model thread on, a left-hand thread, or a spec it can't find in the tables.

### What reaches the file

`G137 XB XE` major diameter (for internal threads too, per the manual), `ZB` the thread's start
plus three pitches of approach, `ZE` its end, `PI` pitch, `NP`/`SP` from the operation, `A`
plunge angle, `SI1` outside / `SI0` inside, `ST` starts, `S` RPM, `T` tool. G137 takes no minor
diameter (the control computes it), so class fit relies on the major diameter, XMOD and a gauge.
G138, which sets the minor explicitly, is for later. The setup sheet lists each thread's pitch
diameter limits, for checking with wires or a gauge.

## 6. Compensation

The control maps G40 → CENTER, G41 → LEFT, G42 → RIGHT. LEFT and RIGHT move the tool by R either
side of CENTER, and compensation still runs under CENTER when R > 0: CENTER most likely puts
the nose centre on the programmed path.

- **Finishing:** G41 for OD work toward the chuck, G42 for ID work toward the chuck. The
  header comment prints, for example, `T10 TYPE 1 R0.0313 G41 OD`; the operator checks it
  against the tool table.
- **Roughing:** G40, with the ToolBit's compensation reference set to **Tip centre**, so
  FreeCAD's path is the nose-centre path the control expects. Compensation happens once, in
  FreeCAD.
- FreeCAD keeps the modelled insert, so display and simulation show the real tool path.
- The only way the two can disagree is R itself: FreeCAD's ToolBit against the lathe's table.

## 7. Machine profile (current values)

- Units word: always G20 or G21; G21 switches the control to mm (round 2).
- Decimals: 4 inch, 3 mm, decimal point always (manual).
- G00 followed by a feed makes no event; it becomes that event's begin point (round 1).
- Arcs: G02 = clockwise seen from above, operator at the bottom (round 1). I and K are radius
  increments (round 1). Largest arc per block: 180°.
- Compensation: OD G41, ID G42 (round 2; ID by symmetry). Roughing G40 with Tip centre (round
  2; round 3 D1).
- Minimum segment: 0.001 in (round 2; round 3 D2).
- Comments: 9 visible characters including the block's N number (round 2). N numbers on every
  motion block.
- Speed and feed: G96 S (surface speed), G97 S (RPM), G99 F (per rev), G98 F (per min)
  (round 2). Feed limits 0.1–99.9 in/min, 0.001–0.099 in/rev (manual).
- Threads: G137, SI1 outside (round 2); SI0 inside (manual). Right-hand only until tested.
- Arc following error (service code 129): 0.005014 in. For accuracy work, not the emitter.

## 8. LibLathe and arcs

LibLathe never decided against arcs; its engine cannot produce them. The finishing path comes
from stepping the whole insert outline along the part every 0.01 mm until it stops colliding,
and offsets come from sampling a distance field. Both yield points, simplified into polylines
(certified to 0.05 mm). Its ARCHITECTURE.md accepts this ("original arcs are not retained") in
exchange for one method that handles any insert shape, grooving and undercuts. It lists
arc-preserving methods only as alternatives. No open issue or rejected pull request asks for
arcs.

Nothing in LibLathe needs to change for this project. An optional upstream contribution: a
ProfileOP option that outputs the part contour (G1/G2/G3) wherever its collision check shows
the insert can reach, and fails with the location where it can't. It is mostly Python
(`op/profile.py`, `gcode/path.py`) and helps any control that compensates. It changes what an
operation's path means, so raise it as an issue with the author first.

## 9. Tests

Every fact from the machine becomes a desk test.

1. Unit tests: rounding and arc refit, direction, splitting, offsets, number format.
2. Property tests (Hypothesis): random line/arc contours stay connected and arc-consistent after
   rounding; no segment below the minimum; re-reading the `.CAM` gives the same events.
3. Golden files: reference parts → committed `.CAM`, header and setup sheet; diffs reviewed.
4. Converter model: cases from `machine-tests/results/` (event counts and numbers, offsets,
   arc directions).
5. FreeCAD integration (FreeCADCmd, few): `.FCStd` fixtures → contour → `.CAM`. This also
   catches changes to the TurningAddon functions we call.

## 10. Risks

- We call TurningAddon internals (`getSectionProfile`, `getSegmentsFromEdges`). Pinned
  versions and test 5 catch changes; later, ask upstream for an exact-only section function.
- FreeCAD's display of XZ arcs is unverified (§4, rule 6).
- Thread tables: FreeCAD's Hole uses its own built-in size list, and the CAM tables are a
  separate source. A Hole size with no matching table row is refused rather than guessed. Data
  quality as in §5.
- If R differs between FreeCAD and the lathe, display and output disagree silently. The header
  and setup sheet are the only guard.

## 11. Later

Drill and bore cycles, G138, metric output, tool and material data (tool-data-standards.md),
accuracy calibration with measured parts.
