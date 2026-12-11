# Working notes (state at the end of 2026-12-11)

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
- Thread with no relief: Ends In Material on the Thread operation (property editor). The check
  lets the insert cut its own run-out and refuses a thread too close to a shoulder. Fixture
  `thread_shoulder`.
- Fed approach: a rapid into a cut stops one nose radius plus 1 mm (`FEED_IN` in the post) short
  and the rest is fed.
- Post processor `prototrak`, machine definition, VNMG-in-MVJNR tool preset, 35° insert shape.
- Turning Speed and Feed page holds every speed and feed; post and simulator read it.
- Fixes to upstream bugs met on the way: job editor Setup Sheet page, shallow ToolBit load,
  stock a few microns off axis, surface speed refused on an inch machine.

Checks, all passing when last run, from the fork root:

    .venv/bin/pytest                                              292 desk tests
    <freecadcmd> tests/freecad/run.py                             77 FreeCAD tests
    .venv/bin/python -m unittest tests.test_spindle_gui tests.test_spindle_commands \
        tests.simulation.test_seek tests.simulation.test_motion \
        tests.test_toolbit_shape_compat tests.test_tool_library_adapter      95 upstream tests
    .venv/bin/ruff check protolathe tests/protolathe tests/freecad posts Tools/make_shapes.py \
        PathTurnScripts/PathTurnSection.py PathTurnScripts/PathTurnFinish*.py

I never run git. What is committed in either repository is unknown to me; each reply listed the
files its step left uncommitted.

## Never exercised by hand

Verified only headless or with FreeCAD's GUI run offscreen:

- The Turn Finish task panel, opened by clicking. (The user has since created a job, a tool
  and a Finish operation and posted, so most of the flow works.)
- The machine template route in Preferences, CAM, Assets (labels read from code).
- The simulator's animation. Only the speeds it computes were checked.
- A Rough operation made and posted through the GUI. Its task panel is upstream's.
- Ends In Material, set in the property editor and posted through the GUI.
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

## Open questions for the user

- W (trigon) insert shape: not built. It needs a new parametric sketch; C is the stand-in.
- Should the Turning Tool Library's New library offer to fill it with the bundled tools?
- `design.md` reappeared in this repository after it was moved to the fork as `SLX.md`. It is
  the older text. Delete it, or keep it?
- This repository's README still names the GitHub account in two places.
- Insert codes and holder codes of the tools actually used, for presets and fixtures.
- Is 1 mm the right fed approach for roughing, and should it be a setting of the operation?

## Next development steps, in order

1. Bores: finish the inside contour with G42 and boring tools; internal threads and the 6H, 2B,
   3B classes.
2. Polish: lead-in and lead-out fields in the task panel, proper icons (Turn Finish uses a copy
   of the Profile icon), Rear tool posts, the thread-diameter check against class limits.
3. Sketch input.
4. Later: setup sheet, drill and bore cycles, G138, feeds-and-speeds provider.

Roughing and grooving files are not to be trusted at the lathe before round 3's D1 answer.

## Machine tests still owed

Round 3 (`machine-tests/CHECKLIST.md`) has not been run: D1 G40 with R, D2 shortest segment, D3
real cut, D4 a thread that stops in material. D4 decides two things:

- RING or FADE where the thread stops. The user's part needs FADE: no relief, and no ring of
  thread depth round the part. RING means G137 cannot make it.
- Whether passes at a plunge angle run past Z END: `thread_infeed_overruns` in the machine
  profile, now assumed true.

Candidates for the next round, best taken from a posted file of a real part:

- An arc whose I and K do not land on the last decimal.
- A G137 block with an N number.
- A negative X: the lead-in of a face starts past centre.
- A file with line feeds only, if avoiding the conversion on macOS matters.
- An arc of exactly 180°, to see what the control does with it (the fork never writes one).
- A posted roughing file of a real part, about 150 events: does the control open it, and how
  long does that take?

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
- **A thread stroke must end in a relief** wide enough for the insert's flanks, or LibLathe's own
  check refuses the Thread operation and the post will not post it.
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
