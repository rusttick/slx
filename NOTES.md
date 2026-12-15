# Working notes (state at the end of 2026-12-14)

For picking the work up. The design is `../TurningAddon/SLX.md`; the manual steps are
`../TurningAddon/INSTALL.md`. This file holds what neither of those says.

## Where things stand

The fork can take a turned PartDesign body to a `.CAM` program from FreeCAD's GUI: job, turning
tool, Rough, Turn Finish, Turn Thread, Post Process. Done and tested:

- `protolathe/` core: contour, arcs (120° limit, short-segment merge), rounding, clip, offset,
  profile, threads (G137), cam writer, converter model, machine profile.
- Section adapter, Turn Finish (outside contour, Front post), reach check through LibLathe.
- Roughing and grooving: the post writes the path of the addon's Rough and Profile operations
  with G40 (`Passes` in `cam.py`). Tested: Rough toward the chuck, Rough Radial (facing), a
  thread relief with the grooving tool, Profile. Drill and Part-off post the same way; looked
  at once, no test.
- Thread with no relief: Ends In Material on the Thread operation. The check lets the insert
  cut its own run-out and refuses a thread too close to a shoulder. Fixture `thread_shoulder`.
- Bore finishing: Turn Finish has a Mode. Internal cuts the bore's contour with G42, in and out
  along Z. `protolathe/bore.py` is the geometry, `PathTurnBore.py` the checks: the insert against
  the near wall and the far side, and the bar against its Smallest Bore, a number on the Tool
  Controller. Tool preset "CCMT in SCLCR bar". Golden `bushing_bore.CAM`.
- Internal threads: the Thread operation takes a bore face. The bore is XM and the class gives XB;
  G138 with SI0. A through bore is threaded RunOut pitches (1) past the back. The fork makes its
  own passes and checks, since LibLathe threads outsides only. Golden `thread_id.CAM`.
- Every thread is cut on a face: the Thread operation takes one cylinder face (Thread
  Face page, or select the face before starting Turn Thread) and is refused without one. Start
  and final depth come from the model (`threaded_length` and `stroke` in
  `protolathe/threads.py`) and follow it; a typed depth replaces them. The end is the middle
  of a relief, kept clear of a shoulder behind it.
- Every thread has a class and is posted as G138: XB is the face, the major diameter, and XM
  the minor the insert's tip is cut to, which is the middle of the class's pitch diameter less
  0.866 pitch plus twice the tool's TipRadius (`cut_diameter`). The panel has size (nearest
  the face unless chosen), pitch, and class (2A or 6g unless chosen); a typed size or pitch
  makes a special thread, which still has a class. A face outside the class's major limits
  warns, names them and posts. Custom is a typed pitch and minor diameter. The header carries
  the thread, both diameters, the tip radius and the class's major and pitch diameter limits.
  G137 is not written; G92 is the fallback, switched by `thread_cycle` in the machine profile.
  Its speed page has the RPM and no feed. SLX.md §6.
- Thread limits come from formulas, not a table: `protolathe/thread_limits.py` gives the
  limits of any Unified (ASME B1.1) or ISO metric (ISO 965-1) thread, external and internal,
  with the standards' classes, and of special ones (UNS on nine pitches; ISO by the formulas
  its tables came from).
- Fed approach: a rapid into a cut stops one nose radius plus 1 mm (`FEED_IN` in the post) short
  and the rest is fed.
- Post processor `prototrak`, machine definition, VNMG-in-MVJNR tool preset, 35° insert shape.
- WNMG-in-MWLNR tool preset and the trigon insert shape, `Iso_W`. The preset is a 080408 (1/2 in
  circle, 0.8 mm nose).
- Turning Speed and Feed page holds every speed and feed; post and simulator read it.
- Panel help: `PathTurnHelp.py` holds every tooltip and the text and diagram at the bottom of each
  tab; `PathTurnHelpGui.py` shows them. Diagrams are SVG files in `Gui/Resources/Diagrams`. Turn
  Finish has Lead-in and Lead-out fields. Turn Finish and the Speed and Feed page have their own icons.
- Fixes to upstream bugs met on the way: job editor Setup Sheet page, shallow ToolBit load,
  stock a few microns off axis, surface speed refused on an inch machine.

Checks, all passing when last run, from the fork root:

    .venv/bin/pytest                                              346 desk tests
    <freecadcmd> tests/freecad/run.py                             145 FreeCAD tests
    .venv/bin/python -m unittest tests.test_spindle_gui tests.test_spindle_commands \
        tests.simulation.test_seek tests.simulation.test_motion \
        tests.test_toolbit_shape_compat tests.test_tool_library_adapter      96 upstream tests
    .venv/bin/ruff check protolathe tests/protolathe tests/freecad posts Tools/make_shapes.py \
        PathTurnScripts/PathTurnSection.py PathTurnScripts/PathTurnFinish*.py \
        PathTurnScripts/PathTurnBore.py PathTurnScripts/PathTurnHelp*.py

I never run git. What is committed in either repository is unknown to me; each reply listed the
files its step left uncommitted.

## Never exercised by hand

Verified only headless or with FreeCAD's GUI run offscreen:

- The Turn Finish task panel, opened by clicking. (The user has since created a job, a tool
  and a Finish operation and posted, so most of the flow works.)
- The machine template route in Preferences, CAM, Assets (labels read from code).
- The simulator's animation. Only the speeds it computes were checked.
- A Rough operation made and posted through the GUI. Its task panel is upstream's.
- Ends In Material, set on the panel and posted through the GUI.
- The Thread Face page and the thread options, by clicking. Offscreen they work: the page takes
  one face and replaces it with the next, the selection filter passes outside cylinders only,
  the fields reach the operation, a typed size or pitch makes a special thread.
- Turn Finish in Internal mode and a thread on a bore, by clicking. Offscreen the panels work:
  Mode, Smallest Bore, Run-out, the bore's classes and limits, the typed major diameter.
- The tabs' help and the lead fields, by clicking. Offscreen they work in dark and light themes: the
  text and diagram follow Mode, Direction and the thread face, and stay last when the tool changes.
- Create ToolBit and Add to job in the Turning Tool Library, by me. The user did both.

## For the Windows 11 install test

- LibLathe 0.6.1 has a `cp313 win_amd64` wheel on PyPI.
- A symlink needs admin rights or developer mode; `mklink /J` (a junction) or a plain copy of the
  clone into `<data>\Mod\TurningAddon` also works. INSTALL.md says "link (or copy)".
- INSTALL.md gives only macOS paths for FreeCAD's Python and `freecadcmd`. Add the Windows ones
  once known.
- Line ends: on Windows FreeCAD's Post Process dialog writes CR LF by itself, so no conversion is
  needed there. The post hands the dialog plain line feeds for exactly that reason.
- The fixture and shape generators blank the author FreeCAD stamps into saved files. That was
  only tried on macOS.
- The machine must be added from the template once per computer (INSTALL.md step 5).

## Second machine: Fanuc 6T

`fanuc-6t-plan.md` is the plan; nothing of it is built. The 6T-Model B operator's manual
(B-54024E/01) and its OCR text are in `downloads/fanuc-6t/`, which git ignores. Start with the
plan's step 1, which changes no output. Its open decisions (section 7) are the user's.

## Open questions for the user

- The Tool Controller tab in an operation's panel edits the shared Tool Controller, as the Speed and
  Feed tab does. The user finds that unclear and leans toward removing the tab. To be decided first.
- Rear tool posts: wanted at all? Only for a second toolholder behind the spindle axis.
- Should the Turning Tool Library's New library offer to fill it with the bundled tools?
- `design.md` reappeared in this repository after it was moved to the fork as `SLX.md`. It is
  the older text. Delete it, or keep it?
- This repository's README still names the GitHub account in two places.
- Insert codes and holder codes of the tools actually used, for presets and fixtures.
- The boring and internal threading bars: insert codes, smallest bores, tip radius. A 1-8 2B needs a
  tip of 0.0105 in or less.
- The threading insert's tip radius. The bundled tool holds a 0.05 mm placeholder, and machine
  test D4's minor diameter is for a tip of radius 0.002 in.
- Is 1 mm the right fed approach for roughing, and should it be a setting of the operation?

## Next development steps, in order

1. The Tool Controller tab, as decided.
2. Sketch input. A sketch revolved in a Body already works; this is for a bare sketch.
3. Later: setup sheet, drill and bore cycles, feeds-and-speeds provider, a Thread
   operation filled from a PartDesign Hole.

Roughing and grooving files are not to be trusted at the lathe before round 3's D1 answer, nor
internal threads before D5 and D6. Round 3 cuts nothing inside: no G42 bore and no internal thread.
The first of each is a test cut.

## Machine tests still owed

Round 3 (`machine-tests/CHECKLIST.md`) has not been run. It holds every open question about the
control that the fork's current and next steps rest on:

- D1: does CENTER (G40) use R? Roughing and grooving files wait for it.
- D2: the shortest segment under G41.
- D3: a real finishing cut, measured.
- D4: a 1-12 UNF-3A thread, as G138, that stops in material. RING or FADE where it stops: the
  user's part needs FADE (no relief, and no ring of thread depth round the part); RING means
  the control cannot make it. Whether passes at a plunge angle run past Z END
  (`thread_infeed_overruns`, assumed true). X on the last pass: whether the control cuts to XM.
- D5: a program posted by the fork opens: a G138 with an N number, negative X, an arc with
  rounded I and K. Its thread is one cut on a face. If it does not open, D5C is the same
  thread as G92; `thread_cycle` in `protolathe/machine.py` then becomes "G92".
- D6: an inside thread in air, as G138 with SI0: what the event shows, whether the passes run
  from XM out to XB, which way the tool pulls out. The fork's internal threads assume SIDE inside, XM to XB, and
  pulling out toward the axis. Pulling out the other way would hit the part: no fix in the post.
- D7: the 155-line roughing program opens, and how fast.
- D8: a file with line feeds only opens. If so, INSTALL.md's conversion step can go.

`machine-tests/posted.py` makes D5 and D7 from the fork; run it again if the fork's output
changes. Not asked: an arc of exactly 180° (the fork never writes one).

## Things learned the hard way

- **Restart FreeCAD after the fork changes.** It reloads the post file on every post but keeps
  imported modules, and a half-updated addon fails oddly.
- **FreeCAD's GUI can be driven offscreen** for checks: run the app's `MacOS/FreeCAD` binary with
  `QT_QPA_PLATFORM=offscreen`, `-u` and `-s` pointing at copies of the user's config files, and a
  script that writes its findings to a file. Widgets and commands work; anything that opens a 3D
  view or a modal dialog hangs, so give it a timeout and kill only that process.
- **Bounding boxes lie in the GUI.** `Shape.BoundBox` comes from the display mesh there and is
  lopsided by microns on round parts; headless it is exact. Use `optimalBoundingBox(False, False)`.
- **LibLathe is single precision** and reads contact as a collision. Limits come from the
  operation's properties, not its bound box; the reach check holds the insert 0.01 mm off.
- **A length or angle default must be a Quantity**, or the job editor's Setup Sheet page breaks.
- **FreeCAD loads library tools "shallow"**, from their parameters without the shape file.
- **Saving a document stamps the author** from preferences and leaves a `.FCBak` beside it.
- **Tests must not depend on the user's saved machine.** They load the fork's own file.
- **FreeCAD's B-spline fillets** are exact arcs only at the surface seam; elsewhere within
  0.00003 mm. Recognition tolerance is 0.0001 mm for that reason.
- **LibLathe closes a contour toward the axis**, so a bore's contour means its air, not its wall.
  The bore checks mirror it, x to span - x.
- **A final depth at the edge of a square relief** touches the relief's near wall, which faces the
  chuck. `without_undercut_end` drops it.
- **A bore is for the size about 0.98 pitch above it**, the middle of 2B and 6H, not 1.08 as on the
  basic profile: bores are made oversize.
- **Until a face is picked Turn Thread takes a tool of either Mode**, or a job with only an internal
  one cannot create the operation.
- **A thread stroke must end in a relief** wide enough for the insert's flanks, or LibLathe's own
  check refuses the Thread operation and the post will not post it.
- **The room a thread face keeps from a shoulder is exact**: with 0 mm added the check refuses
  it as contact, with 0.03 mm it passes; `SHOULDER_ROOM` adds 0.1 mm.
- **The middle of a relief is not always safe**: on `thread_od` the insert's flank would touch
  the shoulder behind the relief if the deepest passes overrun Z END as assumed, so the face
  gives Z-1.2074, not the middle at Z-1.2213. With a plunge angle of 0, or once D4 shows no
  overrun (`thread_infeed_overruns`), it is the middle. A final depth typed by hand has no such
  check. The numbers were for a thread cut to the basic minor diameter; with a class and a
  0.4 mm tip the end is Z-1.1991.
- **A Thread operation saved with a size and class keeps those two properties**, hidden and
  unused. It is refused until it is given a face.
- **A sharp insert cuts under the class's minor diameter**: the root is where the pitch diameter
  puts it, so a tip smaller than the thread form's root radius goes deeper. With the bundled
  0.05 mm tip a 1-8 UNC-2A is cut to 0.8091, and the fixture's 0.82 relief is no relief. The
  tests give the tool 0.4 mm for 8 threads per inch and 0.25 mm for 12.
- **An editable list emits `activated`, not `currentIndexChanged`,** when the entry a typed
  value replaced is chosen again.
- **FreeCAD loads a post's module without registering it** in `sys.modules`. Its globals are
  reached through a method: `type(processor)._convert.__globals__`.
- **The turning panels' selection filter passes hole-like faces only** (`TURNGate`). Turn Thread
  has its own, `ThreadFaceGate` in `PathTurnBaseGui.py`.
- **Two tool controllers in a job make FreeCAD's GUI ask which to use** when an operation is
  created: a modal dialog, which hangs an offscreen check. Give the job one.
- **Rebuilding a sketch's geometry breaks a face link**; moving its points does not. A broken
  link stops the operation with a base geometry error.
- **`moveGeometry` is the sketch method** in FreeCAD 26.3; `movePoint` is gone.
- **FreeCAD's CAM thread tables have wrong rows**: 16 of about 600, listed with their faults in
  `tests/freecad/test_thread_limits.py`. They also mix two conventions for an external inch
  thread's minor diameter.
- **Printed Unified tables differ by one in the last place** from any single rounding rule.
  Rounding the allowance and tolerances to four places before making the limits matches most.
- **ISO 965's tables are not the formulas rounded to the nearest preferred number** (major
  tolerance at pitch 4, the g deviation at 0.75). The grade 6 tables are held as printed.
- The fixture `thread_od` was changed on 2026-12-10 (relief three pitches wide, shoulder X1.25).
- **LibLathe ends its rapids on the stock**: the reference point lands on the stock's face or
  diameter, so a Tip centre nose is one radius into it. The post's fed approach covers this.
- **LibLathe's passes run to the back of the stock** unless the operation's final depth stops
  them. Nothing knows about the chuck.
- **Stock To Leave is approximate**: on `c2_profile` LibLathe comes 0.02 mm closer than asked.
- **The addon's Profile operation stops its face pass one nose radius from centre** with a Tip
  centre tool, which leaves a pip. Turn Finish does not.
- **LibLathe's geometry classes are compiled.** `dir()` and `__doc__` in `freecadcmd` show their
  methods; `isInside`, `sdv` and `validateToolSweeps` are the useful ones. The run-out check
  overrides `ThreadOP._threaded_part`, a private method of the pinned 0.6.1.
- **FreeCAD's Copy of a Tool Controller drops the addon's properties**: speed mode, surface speed,
  feed per revolution, RPM limit and smallest bore go back to their defaults.
- **An offscreen panel needs `ViewProvider(vobj, Command.res)` and its `panel` set**, or changes to the
  operation never reach the pages.
- **A wrapped label's height for a width is never less than its minimum height.** Set that to 0 first.
- **A sketch's arcs can solve to a negative radius** when a driven size moves them far. `Iso_W`'s
  sketch holds sharp corners only and a PartDesign fillet rounds them.
- **`SHAPES="Iso_W"` rebuilds one insert shape**, leaving the other `.fcstd` files untouched.
- **`PARTS="name"` rebuilds one fixture**, leaving the other `.FCStd` files untouched.
- **A pitch is written to four decimals**: 12 threads per inch goes out as PI0.0833.
- **`UPDATE_GOLDEN=1` rewrites every golden file.** Copy `tests/freecad/golden` aside first and
  compare afterwards; the helper refuses text without the control's line ends.

## On this computer

- The fork is linked into FreeCAD 26.3's `Mod` folder; LibLathe 0.6.1 is in
  `AdditionalPythonPackages/py313`.
- A copy of the machine definition sits in FreeCAD's `CamAssets/Machines`. It matched the fork's
  when last refreshed; refresh it only if it is still unedited (`cmp` it first).
- The user's tool library holds one turning tool, "VNMG in MVJNR", made through the dialog.
- `.venv` in the fork has pytest, hypothesis and ruff.
