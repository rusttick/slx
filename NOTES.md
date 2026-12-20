# Working notes (state on 2026-12-20)

For picking the work up. The design is `../TurningAddon/SLX.md`; the manual steps are
`../TurningAddon/INSTALL.md`. This file holds what neither of those says.

## Where things stand

The fork can take a turned PartDesign body to a `.CAM` program from FreeCAD's GUI: job, turning
tool, Turn Face, Turn Rough, Turn Groove, Turn Finish, Turn Thread, Turn Long Thread, Post Process. Done and tested:

- `protolathe/` core: contour, arcs (120° limit, short-segment merge), rounding, clip, offset,
  profile, threads (G137), cam writer, converter model, machine profile.
- Section adapter, Turn Finish (outside contour, Front post), reach check through LibLathe.
- Turn Finish takes faces: those and no others, or with none the whole outside, the front face included. The
  geometry is `protolathe/faces.py`; what each cut does on its way in and out is in SLX.md §3. Golden
  `finish_faces.CAM`. `FinishProgram` is version 3, a list of cuts; the post reads 1 and 2 too.
- Everything a nosed insert cuts is posted as part geometry with G41/G42: the file reads as the sizes cut.
  Turn Rough and Turn Face are planned in `protolathe/rough.py` (a height over Z, filled in where the insert
  cannot follow) and stored as `CutProgram`; `PathTurnCuts.py` is what they share. LibLathe only checks them.
- Turn Groove: from the groove's floor face, `protolathe/groove.py`, posted by the insert's chuck-side corner with
  G40 and R 0. Rough leaves a groove with a Turn Groove alone. In a bore it is planned on the
  mirror image. No face grooves.
- Radius check after each tool change (`check` in `cam.py`, `_radius_check` in the post): G40 to a round DRO
  reading, then M00. Not for threads and drills. Machine setting, off: the user leaves R to the operator, and the DRO
  did not show the expected numbers at the stop (why is not known, and nobody is looking).
- G40 after every pass (`g40_every_pass`): off, proven in metal. One G40 follows a run of cuts by one tool on one side
  (`_stays_on` in `cam.py`). On is for a control that applies the offset to rapids. The one setting that is also in the Post Process dialog: `per_post` in
  `machine.py` gives it FreeCAD's scope "job".
- Profile and Chamfer are off the toolbar and not posted for a nosed tool. Drill and Part-off post as their path;
  looked at once, no test.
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
  G137 is not written; G92 is the fallback, the machine setting Thread cycle.
  Its speed page has the RPM and no feed. SLX.md §6.
- Thread limits come from formulas, not a table: `protolathe/thread_limits.py` gives the
  limits of any Unified (ASME B1.1) or ISO metric (ISO 965-1) thread, external and internal,
  with the standards' classes, and of special ones (UNS on nine pitches; ISO by the formulas
  its tables came from).
- Fed approach: a rapid into a cut stops one nose radius plus 1 mm (the machine setting Fed approach) short
  and the rest is fed.
- Post processor `prototrak`, machine definition, VNMG-in-MVJNR tool preset, 35° insert shape.
- WNMG-in-MWLNR tool preset and the trigon insert shape, `Iso_W`. The preset is a 080408 (1/2 in
  circle, 0.8 mm nose).
- Left-hand presets, VNMG-in-MVJNL (Rotation 110.5°) and WNMG-in-MWLNL (135°): the right-hand ones in a mirror,
  180° less their Rotation. They are tools only. Turn Finish refuses one ("cannot reach the contour … Check the
  tool's rotation"). Turn Rough does not always: on `c2_profile` it planned passes toward the chuck with the
  left-hand VNMG, 62 commands and no warning, and refused the WNMG for a rapid through material. Nothing in the
  fork knows a tool's hand.
- A turning tool's Tool Controller has one editor (`PathTurnControllerGui.py`), opened from the job
  tree, the job editor or an operation's Tool tab. It shows only the fields its operations use and
  writes on OK. The Tool tab picks a Tool Controller, shows its settings and warnings, and can copy
  it for one operation. `PathTurnController.py` is the logic. Milling tools keep FreeCAD's editor.
- Who applies the nose radius is a machine setting: the control (G41/G42), or FreeCAD, which writes the path of the
  point G40 follows (`_tool_path` in `cam.py`). Stored operations and what is shown are the same either way. Golden
  `c2_profile_tip.CAM`.
- How far a thread pulls out is two machine settings, outside and inside. A deeper thread gets an "air run first" line
  in the header and on the panel.
- What is open about the control is a setting in FreeCAD's machine editor: `Machine.editable()` in
  `protolathe/machine.py`, offered by the post's `get_property_schema`. Operations read it with
  `PathTurnBase.control_profile`. The shipped definition holds none, so defaults come from the fork.
- The simulator's turning profile engine and the stock guide cut threads as rings (`thread_rings` in
  `PathTurnSimulation/dexel/motion.py`). The grid engine leaves them out: 2.8 million triangles.
- The simulator's default engine is the turning profile engine (`DEFAULT_ENGINE` in `PathSimGui.py`), not the first file
  listed, which on Windows is the grid: 271 ms a mesh against 3, 26 times the triangles. If it is still slow on the other
  computers: fewer sides to the solid (`maxSegments`).
- Turn Finish feeds in along Z from in front of the stock when it starts at the front (`led_in_from_the_front` in `faces.py`), and along X when
  a limit starts it part way. Before 2026-12-17 its rapid ended on the surface: under G40 with the nose's centre there, one radius into the
  part. Such operations must be recomputed. `tests/freecad/test_way_in.py` checks every rapid of the posted file.
- Default stock: a cylinder exactly round the body (`PathTurnStock.py`), put in when a lathe is chosen in the job editor, once. It follows
  the body until it is given a size. The outer limit of Face, Rough, Finish and Part-off follows the stock the same way
  (`followStockDiameter`). An operation made before 2026-12-17 keeps the limit it has, from the display mesh: in round 5 a fillet up to 0.88
  ended at X0.8777, probably for that reason. Reset its Radial Max or make it again.
- Panels show a field only where it does something. A thread's path has the operation's Passes; its
  Pass Offset is gone.
- Limits from the model: the Containment arrows take a selected point, edge or face (`PathTurnSnap.py`), each the end
  that faces it. The number is copied and does not follow the model. Turn Face and Turn Rough keep to
  limits; Turn Finish takes faces, and its limits hold on top.
- Panel help: `PathTurnHelp.py` holds every tooltip and the text and diagram at the bottom of each
  tab; `PathTurnHelpGui.py` shows them. Diagrams are SVG files in `Gui/Resources/Diagrams`. Turn
  Finish has Lead-in and Lead-out fields.
- Fixes to upstream bugs met on the way: job editor Setup Sheet page, shallow ToolBit load,
  stock a few microns off axis, surface speed refused on an inch machine, the toolbit outline drawn
  white on white (Windows).
- The post follows FreeCAD's Duplicate Commands and Duplicate Parameters. The shipped machine repeats G00 and G01 and
  leaves out what else has not changed: X and Z, also beside G41 and G42, the feed, the compensation, a rapid to
  where the tool is. SLX.md §9. The events are the same either way, and parts have been cut with both left out.
- FreeCAD's check before posting warns of a turning tool only for settings its operations use
  (`check_before_posting` in `PathTurnController.py`).

Checks, all passing when last run, from the fork root:

    .venv/bin/pytest                                              505 desk tests
    <freecadcmd> tests/freecad/run.py                             330 FreeCAD tests
    <FreeCAD's python> -m unittest tests.simulation.test_turning_profile_engine      6 tests; it needs numpy
    .venv/bin/python -m unittest tests.test_spindle_gui tests.test_spindle_commands \
        tests.simulation.test_seek tests.simulation.test_motion \
        tests.test_toolbit_shape_compat tests.test_tool_library_adapter      105 upstream tests
    .venv/bin/ruff check protolathe tests/protolathe tests/freecad posts Tools/make_shapes.py \
        PathTurnScripts/PathTurnSection.py PathTurnScripts/PathTurnFinish*.py \
        PathTurnScripts/PathTurnBore.py PathTurnScripts/PathTurnHelp*.py PathTurnScripts/PathTurnCuts.py \
        PathTurnScripts/PathTurnFace*.py PathTurnScripts/PathTurnGroove*.py PathTurnScripts/PathTurnRough.py \
        PathTurnScripts/PathTurnMachine*.py PathTurnScripts/PathTurnStock.py \
        PathTurnScripts/PathTurnChain.py PathTurnScripts/PathTurnJobGui.py PathTurnScripts/PathTurnLongThread*.py

I never run git. What is committed in either repository is unknown to me; each reply listed the
files its step left uncommitted.

## Refactor and FreeCAD versions

The architecture is `doc/design2.md` in the fork and the order of work `doc/plan2.md`. Its stages are named: Guard rails,
The tool (insert and holder with a maximum depth of cut), The frame, The chuck (a revolved body with its front on
the stock's back end), Left-hand tools, The live centre (a revolved body the user copies and changes), One program,
Layers, Peck drilling (any time after The tool). Every step and every lathe test has a name too, the same in plan2.md and in
`machine-tests/`; nothing is called by a letter and number any more (user, 2026-12-20). `doc/audit.md` in the fork lists what is
open in the two documents, each problem under a name, for the user to settle. Nothing of the plan is built. The first step is
Refuse left-hand inserts. Tool research is a holder
and a depth of cut for each of the 22 shipped tools, which wants the codes off the user's holders and bar. Decided by
the user on 2026-12-19: a tool with no maximum depth of cut is refused; the chuck is at the stock's back end, no
stick-out number; it is a revolved body like the centre, shipped as a cylinder 16 in across and 6 in long, and every
lathe job has one; the centre comes after left-hand tools; nothing old is kept working: no old stored format, class path or
property name is held for saved documents, and Profile and Chamfer go in the step Profile and Chamfer removed. Drilling: the user has one
holder with a drill chuck and hundreds of drills. Decided by the user on 2026-12-20, and in design2.md §5, §6, §8, §9,
§11 and §17: a drill is three numbers on its Tool Controller (diameter, point angle, flute length), a tool number being
one drill; the flute length is all the addon knows of how deep it may go, measured from the stock's Z max; its outline
is worked out from the numbers and the ToolBit's shape is only its picture; a drill cuts stock only; nothing is typed
for where a hole starts; the front plane is the job's Safe Height Offset in front of the stock's Z max, and every peck
comes back to it; one cut is a peck as deep as the hole; a hole is posted as moves or as the control's G83, the
operation's choice, and the panel shows the numbers the choice uses; as moves it is Z alone at X0, every move a feed and
never a rapid: traverse feed down to the stand-off short of the stock left or of the last cut, cutting feed for the
peck, traverse feed back out; X moves only between operations; REF POSN is about the tool's tip and the work only;
through holes are allowed, and the chuck's model has a bore the size of the stock; no needle check on the axis; no
extra M00 at a tool change. The control's cycle must be shown and simulated as the control runs it (user, 2026-12-20): the manual's 8.2 gives the DRILL event (rapid to X0 and Z RAPID, pecks, out to Z RAPID after each, or about 0.020 with Chip Break; the peck type is set at the control and stays), and round 6's drill-cycle tests ask for the rest: what a G83 and a G130 open as, the Z of each peck for each type, and where the rapid back in stops. plan2.md's Drill cycle model and Cycle as the operation's choice wait for that. Out of scope by the user's word (§17): form drills, a dwell, what holds a drill, what is
in the chuck's bore, the tool post and what carries it. Written in from my proposals and not yet confirmed: the names
traverse feed and stand-off; the traverse feed going to the stand-off short of the stock on the first peck too. Open by the user's word: the tailstock's body
(design2.md §16), and how a boring bar leaves a bore, to be talked through after drilling. Pecks are posted
as moves, since the control's peck style (variable, fixed, chip break) is set at the lathe and not by the file. `mid-development-architecture-review.md` holds what was found in the code and
everything about stable FreeCAD beside the weekly builds (its section 5); where its order of work differs, plan2.md
counts. Until Stale-settings refusal is built, a job must be recomputed after a change in the machine editor: the post writes the old
program without a warning.

## The auto job (evaluated 2026-12-20, nothing built, nothing decided)

The idea: a job made with all its operations, stopping only for a conflict or for what the model does not say. It was
written up as `doc/autojob.md` in the fork, which is not there any more (looked for on 2026-12-20). Neither design2.md
nor plan2.md was changed for it.

## Left-hand tools: how one is set at the lathe

The user will set a left-hand tool as the mirror image of a right-hand one: its tailstock side touched on a surface
that faces the chuck, such as a block held flat against the faced end. The addon never uses the touched point; the
control must know the nose is on that side. If the control has no left-hand tool type, Z entered as minus twice the
nose radius should make up for it: worked out on paper, not run. The lathe's manual (10.2) shows SET X and SET Z in a
picture for each of the 13 tool types and names only type 1, the right-hand turn/face tool; 10.2.1 says to cut a
test part and correct with X MOD and Z MOD. Other controls do the same with a tip direction number (Haas, LinuxCNC).

## Stock passed from operation to operation (TASKS.md 28, built 2026-12-17, not committed)

The stock one operation leaves is the stock the next one starts from, and any valid body can be the job's stock.
The design is in SLX.md §3, "Stock from operation to operation"; what the user has to know is in INSTALL.md §6 and §9.

- `protolathe/stock.py`: an outline as pieces for the engine (`outside`), what is left as cells a planner can ask
  (`Stock`), a hole seen as the outside of a part (`Hollow`), an insert drawn smaller (`shrunk`).
- `PathTurnStockPreview.py`: `StockBefore(operation)`, `stock_polygon`, `shape_outline`, `rapids_through`.
- `PathTurnChain.py`: the marks `TurnCut` and `TurnStockFrom`, touching the later operations, the watcher of job changes.
- Rough and Face plan from it; a bore is roughed from the hole that is there (`hole_for` in `PathTurnBore.py`);
  Finish and Groove find their way in from it; every operation's rapids are held against it (`check_rapids`).
- The post refuses an operation that is out of date and writes `STOCK AT THE START: …` as the header's second line.

The work is in seven patches in `downloads/stock-chain-steps/` (not in git), one per step, in order: the stock from
any body, the stock before an operation, Rough and Face, the bore, ways in and the rapid check, the post, the
documents. Applied in order to the fork as it was before, with `patch -p1`, they give the fork as it is now. The
step 3 patch also holds a correction to step 2 (a pass that starts behind cut material is fed in from outside the
stock, not brought down by rapid).

What changed in posted programs, with FreeCAD's default box as stock (the tests' jobs):

- Every file has the new header line. Nothing else changed in nine of the ten golden files.
- `thread_od_relief.CAM`: the groove's rapids between plunges are at X1.4075, 1 mm over the bar, not X1.9583.

With a round stock nothing changes for a job's first Turn Rough, or a first Turn Finish of the whole contour. What
changes is what comes after another operation: roughing after facing starts from the faced end, a second roughing
cuts what the first left, a groove plunges from the stock as it is. A Turn Finish of picked faces starts its way in
over the stock that is there, not over the part.

Round 6, tried with a copy of `machine-tests/part.py` against the fork before and after: the turned part has the same 55 events.
Its roughing and finishing start 0.020 in nearer, in front of the faced end (Z0.0710, not Z0.0909); three levels
of rapids move by 0.0002 in, because the bar's radius is now taken from its outline and not from its bounding box;
and it has the header line `(STOCK AT THE START: X0.900 ACROSS, ITS END AT Z0.020)`. The deep thread changes only by its header
line, `X0.850 ACROSS, ITS END AT Z0.000`. The stock in the header has one decimal fewer than a size that is cut.

Now refused, where it was posted before:

- Work in a bore whose hole is in neither the stock nor an earlier operation. A hole made by hand is a stock body
  with the hole in it, or Radial Min on a Turn Rough in Internal mode.
- An operation after one that has an error or was never computed.
- A rapid through material: a thread between two collars on a bar that was not turned, a finishing cut with
  several millimetres of bar still over where it ends.
- A job made before this: its operations have no marks. Recompute it.

Not exercised by hand: any of it in FreeCAD's GUI. Offscreen nothing was run either: the panels' code was not
changed, and the stock guide they show is the same function. Nothing planned from cut stock has been cut in metal.

Found on the way, and fixed:

- A thread in a bore crossed the part's face at the clearance alone; the insert reaches farther than that toward
  the chuck. It now crosses farther out by the insert's reach (`bore_cut` in `PathTurnThread.py`).
- Turn Finish retracted at the bounding box's radius, which is inside the corners of a square stock.

## A new job: its machine, its stock, its editor (built 2026-12-18, not committed)

A job has no machine until one is chosen in its editor, which starts on "(Legacy post-processor)". So a new job
had FreeCAD's box, on a third tab from the machine. Now, for a job made in FreeCAD's GUI:

- Where one machine is saved on the computer, the job is given it before its stock is made (`only_machine` and
  `new_job` in `PathTurnStock.py`, hooked on `ObjectJob.setupStock` with the GUI up only, so the tests' jobs are as
  they were). A mill is chosen as readily as a lathe.
- A lathe job gets its round stock there and then, with no box first: one whose machine is a lathe, also from a
  template, or one that can only become a lathe job, because every saved machine is a lathe (`only_lathes`). A
  stock from a template, or a default stock in FreeCAD's preferences, is left to FreeCAD.
- The job editor's tab with the machine, Output, comes first, and a job being made opens on it
  (`PathTurnJobGui.py`). FreeCAD's code names the tabs by number; those numbers still mean the same tabs.

The patch is `downloads/stock-chain-steps/step7_new_job.patch`.

Tried with FreeCAD's GUI off screen and this computer's one machine: a job made as the New Job command makes it has
the machine and `StockRoundBody`, exactly round the body, and one object named Stock. The editor, set up as for a
new job, has its tabs as Output, Setup, General, Tools, Workplan, Advanced and opens on Output with the machine
shown; set up for a job that is not new, it opens on Setup. Not seen: any of it by clicking.

FreeCAD's own preference for a default stock (Preferences, CAM, Job Preferences) offers a cylinder of a typed
radius and height only, not one that fits the part.

`tests/freecad/run.py` now sets millimetres for its own run (`FreeCAD.Units.setSchema(0)`, not saved): six tests
read lengths in messages, and failed when the user's units were set to inches.

## Roughing that takes up where another left off (fixed 2026-12-18, not committed)

The user could not rough one stretch of a part and then a second that starts in it: "There is nothing to cut between
the limits." A roughing that starts part-way along, at its Axial Max, took solid bar to stand in front of its start
and went down a ramp through it; an insert that cannot ramp had no pass at all, and one that can left material
behind its start. Since the stock is passed on, what stands there is what the operation before left. `rough` in
`protolathe/rough.py` now asks the stock (`_ahead`, `_air`): where the nose has air to come down, from the fed
approach to two nose radii beyond it in front of the cut, the pass is fed straight down there, in front of the
operation's own limit if need be. Tried with a second roughing that overlaps the first by 3 mm, by 0.5 mm and not at
all, with the VNMG and the 80 degree insert: nothing is left, and no ridge where they meet.

Started in bar that nothing has cut, it is as before: down a ramp if the insert can, and otherwise refused, now
with "material stands in front of Axial Max … Move Axial Max forward". Only the nose's own width is asked about:
an insert whose body reaches forward over material still standing there is not seen.

The patch is `downloads/stock-chain-steps/step8_overlap.patch`. No golden program changed.

## Built on 2026-12-18 (not committed)

Ten patches in `downloads/stock-chain-steps/`, each on top of the one before, as `patch -p1` from the fork's root.
A patch holds no binary file: the laydown shape is beside them as `step16_Threading_Laydown.fcstd`, and
`freecadcmd Tools/make_shapes.py` with `SHAPES="Threading_Laydown"` makes it again.

| Patch | What |
|---|---|
| `step9_display` | A turning path is drawn from its own first move, not from X0 Z0. No "not post-processed" note in the Post Process dialog, for every job |
| `step10_tools` | Presets: A2 cut-off 2.2 mm, NTK3R threading |
| `step11_standing_stock` | A thread refused where stock stands in its way. Replaced by step 15's one check |
| `step12_long_thread` | Turn Long Thread |
| `step13_laydown_shape` | The laydown threading insert shape and four 16ER presets |
| `step14_shouldered_outlines` | The stock, the rapid check and the stock guide cut with any tool outline, as its convex pieces |
| `step15_thread_rule` | Turn Thread and Turn Long Thread from their limits alone |
| `step16_insert_checks_and_simulator` | A full profile's pitch, the insert against the thread, both simulator engines with any outline. Also a correction to step 14's `convex_pieces` (corners in one line) |
| `step17_documents` | INSTALL.md, README.md, SLX.md for all of it |
| `step18_header_lines` | The header says how to zero a threading tool once, and how far it goes for each thread |

**Where a thread ends** (SLX.md §6 has it all; `PathTurnThread.py`):

- The Thread Face tab takes several faces. The thread is cut on the largest cylinder among them (`faces`), in a bore
  on the smallest; the others stretch the limits.
- Axial Max and Axial Min are the front and the back of the selection until typed (`face_depths`, `limits`). Axial
  Min is how far the tool may go. A shoulder standing at the back: 0.1 mm in front of it. A through bore: the tip
  runs out by RunOut.
- The tip is sent to Axial Min plus the tool's `reach` toward the chuck plus the run-on the machine setting allows
  (`past_tip`, `stroke`). It starts the run-in in front of Axial Max.
- One check, `_check_way`: nothing above the thread face between Axial Min and the start, in the part (`standing`)
  or in the stock (`rises`, 0.5 mm). Then LibLathe's sweep of the insert, free to cut up to Axial Min (`_passes`).
- No Ends In Material, no relief looked for. `ends_in_material` only words the header and the panel.
- The post takes Z BEGIN and Z END from `stroke`, and writes how to zero the tool and how far it goes.

**Threading tools:**

- The tip is the reference. The reach comes from the shape: half the Width of the plain tooth, PDX of a laydown
  insert. The user touches the tool's chuck side on the face of the stock and enters Z = +reach at the control;
  the header gives the number. Until 2026-12-18 they entered 0, so every thread they cut ended and started one
  reach farther from the chuck than its file said.
- `tooth_height`: a thread deeper than the tooth is tall is refused, also for the plain triangle, whose top is its
  end. A laydown insert with FullProfilePitch cuts that pitch only; the panel and header say what major diameter
  its shoulders leave.
- The laydown shape (`build_laydown` in `Tools/make_shapes.py`): PDX, PDY and RE are Tungaloy's (TungThread
  catalogue, pages E010 and E016). ToothHeight is in no catalogue: where the flank meets the side face for a
  partial profile, the thread's depth for a full one. The tailstock side is the triangle's own edge, which stands
  nearer the part than the ground insert does.
- Not found: a drawing of Kennametal's Top Notch inserts (the NTK3R on order). Distributors' listings disagree.

**Tool outlines with shoulders:** `convex_pieces` in `protolathe/stock.py`; `tool_pieces` in
`PathTurnStockPreview.py` cuts with one piece after the other along the same move, and for the rapid check
shrinks each on the sides that are the outline's own. A convex outline is its own one piece and takes the code it
always took. The simulator's engines do the same (`pieces`).

**Turn Long Thread** (`PathTurnLongThread.py`, panel in `PathTurnLongThreadGui.py`): the operation is the last
thread; its steps are Turn Rough, Turn Finish and Turn Thread operations it keeps in the job before itself (`sync`),
and it refuses to run while they differ from its settings. A partial thread's Axial Min is its section's end plus
the corner the turning inserts leave (`corner`). What it posts for an M8 x 1.25 bolt in three sections, by the rule
of step 12, is `long_thread_example.CAM`; `threading_insert_shapes.png` shows the insert outlines.

**From the user, 2026-12-18:**

- A long thread in sections works on the lathe: cut with the build of 2026-12-17, the operations set up by hand,
  every thread in the groove of the one before across the tool changes. Not measured yet. It took long to set up.
- Ends In Material worked in every use.
- Notes are to be discussed before anything is built from them.
- Round 6 has not been run. The sheet is for the build above: bench questions first, the turned part and the deep thread posted with the
  Post Process dialog's ticks, the threading ToolBit's Width from the measured tool, Z set to +reach, Axial Min
  -0.7 on the thread.

Not built: a shape for the user's own threading insert (waits for the test Threading tool, measured), left-hand tools and
their touch-off, internal and left-hand laydown presets, an operation for a form tool, knurling (TASKS.md 33).

## Never exercised by hand

Verified only headless or with FreeCAD's GUI run offscreen:

- The default stock, in the job editor. Offscreen it works: choosing the machine, typing a radius, opening and closing the editor
  without a change, refresh, undo.
- The Turn Finish task panel, opened by clicking. (The user has since created a job, a tool
  and a Finish operation and posted, so most of the flow works.)
- Turn Finish's Faces tab, by clicking in the 3D view. Offscreen it works: add, remove, remove all, a face that
  cannot be cut, and the line on the Operation tab that says what will be.
- The machine template route in Preferences, CAM, Assets (labels read from code).
- The simulator's animation. Only the speeds it computes were checked.
- Turn Face, Turn Rough and Turn Groove, by clicking. Offscreen their panels work: the fields, Enter Recesses,
  the groove's face page and summary, what was not reached.
- Ends In Material, set on the panel and posted through the GUI.
- The Thread Face page and the thread options, by clicking. Offscreen they work: the page takes
  one face and replaces it with the next, the selection filter passes outside cylinders only,
  the fields reach the operation, a typed size or pitch makes a special thread.
- Turn Finish in Internal mode and a thread on a bore, by clicking. Offscreen the panels work:
  Mode, Smallest Bore, Run-out, the bore's classes and limits, the typed major diameter.
- The tabs' help and the lead fields, by clicking. Offscreen they work in dark and light themes: the
  text and diagram follow Mode, Direction and the thread face, and stay last when the tool changes.
- The Tool tab and the Tool Controller editor, by clicking. Offscreen they work, Cancel, undo and a
  tool number in use included.
- Create ToolBit and Add to job in the Turning Tool Library, by me. The user did both.
- Turn Long Thread, by clicking. Offscreen its panel works: the fields, the two tool lists, the line that says where
  the sections end, the steps made and made again as Section length changes, a refusal shown in the panel, the steps
  under the operation in the tree and deleted with it. Not seen: Cancel, undo, a document saved and opened again.
- Turn Thread's Thread Face tab with several faces, by clicking. Offscreen: its three buttons and their tooltips, no
  Ends In Material box, the line that says how far the tool goes. Selecting from Python does not go through the
  selection filter.
- The laydown inserts in the Turning Tool Library's dialog, and a shouldered tool in the simulator's view. The
  engine's own test cuts with one.
- The path without its line from the origin, and the Post Process dialog without its note. Offscreen the view's
  points and the dialog's rows are right.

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

- Rear tool posts: wanted at all? Only for a second toolholder behind the spindle axis.
- Should the Turning Tool Library's New library offer to fill it with the bundled tools?
- `design.md` reappeared in this repository after it was moved to the fork as `SLX.md`. It is
  the older text. Delete it, or keep it?
- This repository's README still names the GitHub account in two places.
- The turning tools' codes, taken until the user reads them off the holders and boxes: VNMG 16 04 08 (VNMG 332; the
  0.8 mm nose is measured on T2) in MVJNR and MVJNL, WNMG 08 04 08 (WNMG 432; nothing measured) in MWLNR and MWLNL.
  The user has right-hand and left-hand holders for both inserts, bought as sets. Not known: that the holders are
  styles J and L, the shanks, the WNMG's size and nose.
- Insert and holder codes still missing: the threading insert in use (about 0.11 in wide,
  0.125 in deep, 60 degrees, tip radius 0.002 to 0.003 in). Known: parting blade Kennametal A3SSR-1204-13 with A2
  insert A2022N00CM02 (2.2 mm wide, 0.2 mm corners); threading insert on order NTK3R KCU25B (tip radius 0.075 mm, 10
  to 44 threads per inch).
- The parting blade's reach: the preset says 13 mm, from the "-13" of its code. Not found in a catalogue.
- The threading tool on its chuck side: how far from the tip's centre to the flat that is touched, and whether that
  flat is the insert's or the holder's (the test Threading tool, measured). The ToolBit's Width must be twice that, or the tool
  needs a shape of its own.
- Is the Width of the user's threading ToolBit still the bundled 8 mm?
- Knurling by cutting (TASKS.md 33): which patterns, and with which tool?
- The boring and internal threading bars: insert codes, smallest bores, tip radius. A 1-8 2B needs a
  tip of 0.0105 in or less.
- Is 1 mm the right fed approach for roughing? It is a machine setting.

## Next development steps, in order

Nothing in the fork is half done.

- **Round 6** is with the user (`machine-tests/CHECKLIST.md`). Its tests are named for what they settle, and the sheet opens with
  the list; `machine-tests/README.md` says which step of plan2.md each releases, and which tests wait. Programs written by hand
  have `<VARIABLES>` to fill in. Still owed by the user: stock dimensions and a tool list, for **a bore and an inside thread**.
  Do not write those tests before.
- **What a machine test is** (user, 2026-12-20): G-code to the lathe, a PT4 or a measured part back. It does not test how a
  model and a job become the G-code, and nothing but FreeCAD is run at work. The user pulls both repositories there (Windows)
  before a session, finds a bar in the scrap bin, larger or smaller than planned and of unknown annealed steel, touches off the
  tools, and only then fits the job and posts. Back come, typed by hand: the G-code as run, a PT4 where asked (five events or
  fewer), the measurements, and a few words on what was changed. Never a FreeCAD file. They measure with height and drop
  gauges on surface plates and an optical comparator; the sheet names each measurement.
- **The job file**: `machine-tests/turned_part.FCStd` holds the part, the job, a round stock, T2, T4 and T3 and the five
  operations, computed. `machine-tests/part.sh` makes it (`part.py` in FreeCAD's GUI off screen; sizes in `sizes.py`) and tries
  it: opened again it posts the same two files, and with a 0.625 and a 1.25 bar typed into the sketch and the stock every
  operation computes, posts and keeps its faces. Its sketch is fully constrained, nine named dimensions, diameters as radii.
  Not seen: the file opened by clicking. The sheet asks. Every later test that the addon posts gets such a file.
- The sheet gives no number that a posted file would hold (the thread's XM, ZE, the last G00): the user changes the part, so
  it says where in the file to read each one.
- Added to the sheet on 2026-12-20, not seen by the user at the lathe yet: Holder codes, Tool change watched, every peck type
  run the same way, and three air runs "if there is time": Drill cycle, deeper hole (`DRILDEEP`), Pecks as moves (`PECKMOVE`),
  Left-hand tool in the air (`LEFTAIR`). The expected DRO numbers of the last are worked out on paper from round 3's reading
  of G40 with a nose radius.

A live centre, the chuck and the toolholders wait for each other: the user wants no live centre until the chuck and
the whole holders are modelled. With a centre in, today: keep Radius check at tool changes off, select faces in
Turn Finish so that the front face is left alone, and use no Turn Face.

- The holder in the checks, a pass along the contour after roughing (tapers and arcs are left in steps now).
   The user also asks for: left-hand tools, cutting away from the chuck, for Rough and Finish (the planner on the part turned end
   for end; the tip is on the +Z side, so the radius check and the tool type differ; needs a lathe test of the
   compensation; the tools are at hand and have presets; first a refusal, since Turn Rough now takes one toward
   the chuck); left-hand threads. Two ways. Spindle in REV, cut toward the chuck by a left-hand tool
   upside down: the path, the checks and Ends In Material stay as they are; waits for the test Left-hand thread by REV. Or spindle forward, cut
   from the chuck end: waits for the test Thread away from the chuck, and needs a relief at the chuck end to start in. The first if the control runs it.
   The operator's key sets the direction (manual 4.12), not the file, so a file for REV needs a stop that says so.
   Tapping: the TAP event is for a floating holder (manual 8.10) and no listed code makes one; waits for the tests Tap cycle opened
   and Tap event typed in.
- After the deep thread is cut: threads as a helix in the simulator, with the measured end of a pass. Needs stock
   that varies round the spindle (a radius per angle and Z over the thread; a prototype cut one in
   0.13 s), a mesh that is not a revolved profile, and machine settings for the pause at the end of a
   pass, the pull-out speed and the control's pass depths. The run-out check then uses the same.
- Sketch input. A sketch revolved in a Body already works; this is for a bare sketch.
- Later: setup sheet, drill and bore cycles, feeds-and-speeds provider, a Thread
   operation filled from a PartDesign Hole.

Cut to size so far: a diameter, a face, 45 and 30 degree tapers (round 4), a shoulder, arcs both ways, a 3/4-20 2A thread that
fades out in material (round 5). Bores, grooves, inside threads and threads deeper than 0.035 have not been cut. The first of each kind is a test cut.

## Golden files

A golden file is a posted program kept in the fork, which a test must reproduce byte for byte: 10 in
`tests/freecad/golden`, 2 in `tests/protolathe/golden`. `thread_od_relief.CAM` is a Turn Groove alone, whatever
design2.md's table says. None exists for Turn Face, roughing a bore, a groove in a bore, Turn Long Thread, Part-off,
Drill, or a part with more than two operations. `c2_profile_tip.CAM` is for a control where G40 follows the tip; this
lathe's case, the nose centre's path, has none, and plan2.md's left-hand fallback rests on it.

**From a cut program to a golden file**, at the desk, when a test comes back measured to size: copy the G-code as run into
the fork's `tests/protolathe/machine/`, as rounds 2 and 3 are (round 5's SHOULDER, ARCS and THREAD are not there yet);
rebuild the part from it (a posted file holds the sizes that are cut, and its header the stock and the tools) as a fixture;
make a job that posts those blocks exactly. Blocks are held to the cut file; header comments are an ordinary golden file,
changed after a review. The user agreed to that split on 2026-12-20. Such a file is not rewritten by `UPDATE_GOLDEN`: if
the fork stops posting it, the code is fixed or the part is cut again.

Golden files that wait for a lathe test:

| Golden file | Waits for |
|---|---|
| Turn Face alone; a square groove with the blade; the turned part as cut (face, rough, finish on faces, groove) | **Turned part** |
| The deep thread. The five thread files there are change too if passes stop at Z END, the pull-out is another number or the way out of a thread changes | **Deep thread** |
| Turn Long Thread | **Long thread, measured** |
| Threads with the user's own tool: the header's zero line is for the bundled tooth | **Threading tool, measured** |
| Part-off with the real blade's reach | **Parting blade depth** |
| Turn Rough and Turn Finish, left-hand, on a mirrored fixture; the header's line for setting the tool | **Tool types**, **Left-hand tool in the air**, **Left-hand back shoulder** |
| A hole as moves, blind and through; its header lines | **Pecks as moves**, **Tool change watched** |
| A hole as the control's cycle, one file a choice | **Drill cycle, each peck type**, **Drill cycle from G130, opened** |
| Tapping; left-hand threads | **Tap cycle opened**, **Tap event typed in**; **Left-hand thread by REV**, **Thread away from the chuck** |
| `bushing_bore.CAM` and `thread_id.CAM` held as cut | **First bore**, **First inside thread** (not written yet) |

Could be made today, proposed and not decided: roughing a bore and a groove in a bore (both guard The frame), Part-off,
a finish as the nose centre's path, a whole stud on `thread_od` (face, rough, groove, finish, thread; three tools). No
Drill file: Turn Peck Drill replaces the operation.

Proposed for the fork's tests, not decided: one `golden()` helper and one folder (there are two, with different rules),
`UPDATE_GOLDEN` taking a file's name; each file graded desk, opened, air or metal; one `post()` helper for the four lines
that 17 test files repeat; golden jobs with a round bar, the real presets and a roughing before the finish (audit.md's
fixture step), before files are added; files named for what they guard.

## Machine tests still owed

Results so far are in `machine-tests/results/round3/notes.md`, `round4/notes.md` and `round5/notes.md`. Left in `machine-tests/CHECKLIST.md`:

- Turned part: one part faced, roughed, finished on picked faces and grooved with the parting tool. Is the mark in the centre of the face gone?
- Deep thread, saved as PT4: is there a POSITION after the THREAD (below)?
- Deep thread, air run by handwheel (TRAKing): how far a pass pulls out. The manual says 0.050 in; round 3's inside thread in the air fits 0.050 from the pass.
  If so, a thread deeper than that (coarser than about 15 per inch) is dragged through on the way back.
  Then the post must refuse it or find another cycle: now it only warns.
- Deep thread, opened and air run: whether the control takes 16 passes. The manual allows 1 to 99 (8.7) and 4 and 8 have been seen.
  The user cut an M8 with 16 and saw chips like those of 8; with passes of equal volume that is also what 16 would give
  (the first pass 0.71 as deep, later chips as wide and half as thick). The event's # PASSES, a count and the X of
  the first pass tell.
- Deep thread, cut: whether passes at a plunge angle run past Z END (`thread_infeed_overruns`, assumed true).
- Left-hand thread by REV and Thread away from the chuck, in the air: which way the control can cut a left-hand thread. If REV runs, a cut still has to show
  that the passes fall in one groove.
- Tap cycle opened: whether G84 makes a TAP event. Tap event typed in: a TAP event, run in the air and saved as PT4: whether its feed
  follows the spindle, who reverses the spindle, and its record in the file.
- Long thread, measured, at the bench: the long thread the user cut by hand on 2026-12-18. Where its last
  thread ends against its Z END, and whether the groove is wider in the first section than in the last.
- Threading tool, measured: its flat-to-tip distance, tooth width and height. Parting blade depth. Holder codes. Tool types:
  the control's 13 tool types, and where its pictures put SET Z for a threading tool and a left-hand tool.
- The drill-cycle tests, Pecks as moves, Tool change watched and Left-hand tool in the air: see `machine-tests/README.md`.
- In no file: a bore (G42 toward the chuck) and an inside thread, see Next development steps. Whether the end of a thread pass takes a time or a
  part of a turn: the waiting test Thread fade at half the RPM, the deep thread cut again at half the RPM, the fades compared.

After a thread the tool is at the major diameter at Z BEGIN, and a G00 back to where the G00 before it went makes no event (round 3, a posted finish and G138 thread opened). The
post now goes straight out beside the stock instead (`_around_to_thread`), which is another place. Round 6 asks: is the event after THREAD a POSITION with the X of the last G00? If it is not there, the
control drops every G00 after a thread, and the next move is a diagonal from the thread. Drawn by the model only
(`tests/freecad/test_after_thread.py`).

Which answers are machine settings is in `machine-tests/CHECKLIST.md`, under Answers that go straight into the addon. Once an answer
is in, put it in the fork's profile as well: the default, its source, and `known`, which the machine editor shows. Then
tick the feature in the fork's README, under Status, if nothing about it is open any more. Not asked: an arc of exactly 180° (the
fork never writes one).

## Known bug, not being worked on

FreeCAD crashed once (2026-12-15 20:42, macOS) while the containment box was in use: a mouse move in the 3D view reached
an object already destroyed (`SoAction::traverse` under `SoHandleEventAction::beginTraversal`). Suspect: the box's
draggable edges, `PathTurnContainment.py`, unchanged from upstream. Not the cause: a handle destroyed while it holds the
mouse; Coin lets go of it, tried in pivy. Not tried: a click on a handle without a drag, and the box rebuilt or the
panel closed during a drag. The user does not want time spent on it.

## Things learned the hard way

- **FreeCAD's path view starts every path at its StartPosition**, a view property, X0 Y0 Z0. The Python view
  provider's `updateData` runs before the view redraws, so setting it there for "Path" is in time.
- **A Python view provider is attached only once it has a Proxy.** Before that its scene graph is empty.
- **Roughing stops with the insert's tip at Axial Min; finishing stops its nose's centre there**, one nose radius
  farther. In bar that still stands, a Turn Finish to the same depth as the Turn Rough before it cuts into the bar
  and is refused for its way out.
- **A rapid cuts nothing in the stock model.** What a finishing cut's way out shaves off stays there: the 0.25 mm
  that roughing left on a shoulder, above the shoulder's top.
- **`Stock.outer` over a stretch counts a cell that only touches its end**: just in front of a wall it gives the
  wall's height. `rises` asks a millionth inside.
- **A new operation takes the tool of the one before it in the job**, so one made from code needs its Tool
  Controller set afterwards. `Create` adds to `FreeCAD.ActiveDocument` unless it is given the object.
- **An operation that owns others**: a link list to them makes FreeCAD compute them first, `claimChildren` on the
  view provider shows them under it, and they stay in the job's Operations too, where the stock chain and the post
  find them.

- **FreeCAD's job editor names its tabs by number** (`setCurrentIndex(1)`, `tabPageChanged(0)`). To move one, give
  the form its own `setCurrentIndex` that goes by the page, and translate the number in `tabPageChanged`.
- **A new job's stock is made in `ObjectJob.setupStock`**, the last step of making it, after a template is read.
  That step runs for new jobs only.
- **`FreeCAD.Units.setSchema` lasts for the session** and is not written to the preferences.
- **The job editor can be built off screen without showing it**: `TaskPanel(job.ViewObject, True)` and
  `setupUi("Stock")` on a job in a hidden document.

- **LibLathe's stock engine starts from one convex outline** and holds any shape after that. A move that goes
  nowhere removes exactly its polygon, so any outline is its bounding box with the outside pieces cut off.
- **The engine leaves needles** where two cuts meet: cells a ten-millionth of a millimetre thin, as tall as the
  stock. `Stock` drops cells thinner than 0.0001 mm, or a question about a stretch of Z finds a wall.
- **A drilled hole ends in a cone.** Roughing a bore from it is refused where the cone is narrower than the tool.
- **An insert leaves the wall at the end of a cut leaning** by its end clearance. Going straight out, it rubs that
  wall. The rapid check draws the insert 0.3 mm smaller so as not to count that.
- **FreeCAD recomputes operations in the order they were made**, not the job's. An operation touched while a
  recompute runs is taken in the same recompute only if it was made later; otherwise in the next one.
- **A path saved and opened again comes back rounded.** Cuts are compared within 0.00001 mm, and named, so that a
  job does not look changed after it is opened.
- **Tests that finish, groove or thread only** need a stock that is already turned or bored: `turned`,
  `bore_the_stock` and `solid_bar` in `tests/freecad/jobs.py`. `make_job` bores the stock of a model with a bore.
- **A number in a refusal follows the user's decimals.** Match it loosely in a test.

- **Importing `tests/fixtures/make_parts.py` rebuilds every fixture.** Set `PARTS=none` in the environment first, as `part.py` does.
- **A job made without the GUI has no editors when it is opened in it**: job, Tool Controllers and operations cannot be
  opened. Make it with the GUI up: `Path.Main.Gui.Job.Create(bodies, openTaskPanel=False)`, `ControllerGui.ViewProvider(vobj)`
  for a Tool Controller, and `vobj.Proxy = PathOpGui.ViewProvider(vobj, <its Gui module>.Command.res)` for an operation; that
  last class does not set itself as the proxy. `machine-tests/part.py` does all three.
- **FreeCAD asks whether to save a changed document when its window closes**, in a dialog nobody sees off screen. Close
  every document first.
- **Every job is given a 5 mm endmill.** `remove_tool` in `machine-tests/part.py` takes it out with all it is drawn from.
- **One document recompute is enough** after the sketch or the stock changes: every operation follows, picked faces
  included, and a post before it is refused.
- **A sketch dimension across the axis of a revolved profile is a radius.** FreeCAD's dimension box takes `0.742 in / 2`.
- **Restart FreeCAD after the fork changes.** It reloads the post file on every post but keeps
  imported modules, and a half-updated addon fails oddly.
- **FreeCAD's GUI can be driven offscreen** for checks: run the app's `MacOS/FreeCAD` binary with
  `QT_QPA_PLATFORM=offscreen`, `-u` and `-s` pointing at copies of the user's config files, and a
  script that writes its findings to a file. Widgets and commands work; anything that opens a 3D
  view or a modal dialog hangs, so give it a timeout and kill only that process. The script must end in
  `.FCMacro` (a `.py` opens in the editor) and its document must be made with `hidden=True`. A task panel needs a
  `buttonBox` before `setupUi`.
- **A shape's BoundBox can be 1.5 mm too wide headless as well**, on spline faces (`c2_profile`, `cone_dressups`).
- **Bounding boxes lie in the GUI.** `Shape.BoundBox` comes from the display mesh there and is
  lopsided by microns on round parts; headless it is exact on cylinders. Use `optimalBoundingBox(False, False)`.
- **A reach check needs its own path**, not the posted one moved off the surface: the insert must be held off the
  wall beside the end of a cut too. Turn Finish plans its cuts twice, the second time for a nose 0.01 mm larger.
- **Neighbouring faces on one line or circle are one segment** of `turned_profile`. Ask for `joined=False` to tell
  them apart.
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
  gives Z-1.2074, not the middle at Z-1.2213. With a plunge angle of 0, or once the deep thread shows no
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
- **FreeCAD's selection filter for turning passes hole-like faces only** (`TURNGate`). Ours are in
  `PathTurnBaseGui.py`: `SnapGate` lets anything through that can set a limit, `ThreadFaceGate` and `GrooveFaceGate`
  their faces. Selecting from Python does not go through a filter, so a check that does it proves nothing about
  clicking.
- **FreeCAD gives a new operation the tool of the one before it**, suited or not, and raises
  `PathNoTCExistsException` when the first operation has none that suits. `isToolSupported` decides; each operation names
  the kind it needs in `tool_needed`, and `stockCheckedFactory` refuses with that. A threading tool is one with a
  `ProfileAngle`, a turning insert one with a `Compensation`.
- **A turning insert's TipRadius is a catalogue entry** ("04 - 0.4 mm"), a threading tool's a length.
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
- **LibLathe ends its rapids on the limits** it is given, with the nose touching the stock. The post's
  fed approach keeps clear of it.
- **LibLathe's passes run to the back of the stock** unless the operation's final depth stops
  them. Nothing knows about the chuck.
- **Stock To Leave is approximate**: on `c2_profile` LibLathe comes 0.02 mm closer than asked.
- **The addon's Profile operation stops its face pass one nose radius from centre** with a Tip
  centre tool, which leaves a pip. Turn Finish does not.
- **LibLathe's geometry classes are compiled.** `dir()` and `__doc__` in `freecadcmd` show their
  methods; `isInside`, `sdv` and `validateToolSweeps` are the useful ones. The run-out check
  overrides `ThreadOP._threaded_part`, a private method of the pinned 0.6.1.
- **FreeCAD's `copyTC` drops the addon's properties**. The addon wraps it, and `PathTurnController.copy`
  does the same headless.
- **An operation panel is one undo step**: cancelling it also takes back a Tool Controller edited or
  copied from it, even after OK in the editor.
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

- **FreeCAD shows every saved lathe's Type as Custom Machine.** Choosing a type wipes the axes.
- **A wrapped Qt slot must not take `*args`**: Qt then hands it the signal's value, and FreeCAD's method refuses it.
- **Posting writes every setting's value into the machine in memory**, not to its file.
- **FreeCAD's panel pages set `title` themselves**, over a class attribute of that name. Ours is `page_title`.
- **Lint the files listed above only.** `ruff check --fix tests` rewrites upstream's test files.

## On this computer

- The fork is linked into FreeCAD 26.3's `Mod` folder; LibLathe 0.6.1 is in
  `AdditionalPythonPackages/py313`.
- A copy of the machine definition sits in FreeCAD's `CamAssets/Machines`. It matched the fork's
  when last refreshed; refresh it only if it is still unedited (`cmp` it first).
- The user's tool library holds one turning tool, "VNMG in MVJNR", made through the dialog.
- `.venv` in the fork has pytest, hypothesis and ruff.
