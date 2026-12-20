# TurningAddon: mid-development architecture review

State on 2026-12-17. Covers the fork in `../TurningAddon`: what its architecture is, what strains it, a target
for the refactor, and how to run on a stable FreeCAD while developing against the weekly builds. Nothing in the
fork was changed for this review.

## 1. Summary

1. **The core is sound. Keep it.** `protolathe/` (3,200 lines) has no FreeCAD in it, no import cycles, and 472
   passing desk tests. The trouble is in the 9,100 lines of `PathTurnScripts/` around it.
2. **The main fault is a missing layer.** Each operation plans, checks, stores and displays in its own way, and the
   post knows each one. There are three stored formats, and threads have none. Left-hand tools, a live centre,
   tapping and a Fanuc 6T would each have to be added in every one of those places.
3. **An out-of-date program posts without a warning** after a machine setting changes (§3.2). Until that is fixed,
   recompute the job after any change in the machine editor.
4. **The addon breaks on the current weekly FreeCAD.** With the CAM Python of weekly 2026.12.09, no turning tool can
   be created. There is one cause, and a small fix clears it (§5.1).
5. **There is a date.** FreeCAD branches 27.1 from its development line on 31 January 2027. Section 5 is worth doing
   before the refactor, and does not disturb the machine tests.
6. **Do now:** §6 stage 0. **Wait for the end of testing:** everything else.

## 2. The architecture as it is

| Part | Lines | What it is | State |
|---|---|---|---|
| `protolathe/` | 3,178 | Geometry, pass planning, threads, machine profile, `.CAM` writer | Good |
| `posts/prototrak_post.py` | 445 | Document operations to core operations, header notes, files | Does too much |
| `PathTurnScripts/` | 9,144 | Operations, panels, Tool Controller, stock, help, patches of FreeCAD | Tangled |
| `PathTurnSimulation/` | 3,450 | Simulator, two engines. Upstream's, lightly changed | Leave alone |
| `PathTurnToolLibrary/` | 1,580 | Tool library dialog over FreeCAD's assets. Upstream's, lightly changed | Leave alone |

How a cut reaches the lathe:

```
solid ─ PathTurnSection ─► exact contour ─► planner (protolathe) ─► passes
                                                                     │
                         LibLathe: can the insert get there? ◄───────┤
                                                                     ├─► Path: nose centre, for display and simulator
                                                                     └─► stored program (JSON on the operation)
                                                                               │
job's machine ─► Machine profile ───────────────────────────► post ─► cam.program() ─► .CAM
```

Good decisions, to carry over unchanged:

- The stored program is part geometry. Display and posting come from the same passes.
- Every machine fact is a setting with a source, and a machine test changes a value, not code.
- `converter.py`, a model of the control, reads the posted files back in the tests.
- A failed operation leaves nothing to post.
- Curves the control cannot cut are refused by name, never approximated.

## 3. What strains it

Ordered by how much each one costs the work still ahead.

### 3.1 No common form for "what this operation cuts"

| Operation | Stored as | Posted by |
|---|---|---|
| Finish | `FinishProgram`, version 3; 1 and 2 still read | `_finish` |
| Rough, Face | `CutProgram`, version 2 | `_cuts` |
| Groove | `GrooveProgram`, version 1 | `_groove` |
| Thread | nothing; its properties | `_thread`, which calls back into the operation and plans the way in itself |
| Drill, Part-off | nothing; its `Path` | `_passes` |

- The post picks the case with `hasattr` on property names.
- It never reads the version number, so a format it does not know is misread instead of refused.
- The way to an outside thread is planned in the post, so what is displayed is not what is posted.

### 3.2 A stored program can be out of date, and nothing says so

Operations read machine settings when they are computed (Fed approach, pull-out, infeed overrun). The post reads
the machine again when it posts. Tried on `c2_profile`: after Fed approach was changed in the machine, the post wrote
the old program again, with no warning. It also posted an operation that FreeCAD had marked as needing a recompute,
and FreeCAD does not recompute before posting. INSTALL.md says to recompute; no code checks it. **This is the one
finding that can reach the machine.**

### 3.3 Shared logic lives inside single operations

- Nose radius, reach check, chording and conversion to LibLathe are in `PathTurnFinish.py`. Rough, Face, the
  Tool Controller, the helpers and the post all import them from there.
- The test for a threadable face is in `PathTurnThread.py`, and Groove uses it.
- Result: eight modules form one import cycle (`AddonHelpers, Base, Cuts, Drill, Finish, Groove, Rough, Thread`),
  held together by imports inside functions.
- There are two ways to get the profile of a part: the exact `turned_profile` for the new operations, and upstream's,
  which may approximate, for Part-off, outside threads, Profile, Chamfer and every operation's stock.

### 3.4 A bore is "the outside, mirrored", worked out four times

Finish, Rough, Groove and the bore checks each choose a span and mirror by hand, with left and right swapped in
each. Cutting away from the chuck is the same idea along Z. Done the present way, it doubles the cases in all four.

### 3.5 What a tool is gets guessed from its properties

`hasattr(tool, "Compensation")` means a turning insert, `"ProfileAngle"` a threading tool, neither a grooving
tool. That test appears in ten places, and the nose radius is worked out from the tool's shape in five. A holder, a
hand, or a tap has no place to go.

### 3.6 FreeCAD is patched in 13 places, all or nothing

| Replaced in FreeCAD | Why | From |
|---|---|---|
| `Selection.select` | Selection filters for turning | `PathTurnBaseGui.py` |
| Operation `ViewProvider.setEdit` | Refuse or replace an unsuitable tool | `PathTurnBaseGui.py` |
| Tool Controller dialog, its `setEdit`, `copyTC` | Our editor; keep turning settings in a copy | `PathTurnControllerGui.py` |
| `CAMSanity._toolData` (private) | No false warnings before posting | `PathTurnController.py` |
| `Stock.CreateCylinder`, job panel `machineChanged` | Round stock | `PathTurnStock.py` |
| Machine editor: one function and four methods | Explain the settings | `PathTurnMachineGui.py` |

They are applied while `PathTurnBaseGui.py` is imported, without checking that the name is still there. If FreeCAD
renames any one of them, the toolbar and every panel fail to load, though most of the 13 are conveniences.
The post also uses FreeCAD's private `_buildPostList`, `_bundle_applied`, `_dialog_handled` and `_machine`, and
Thread overrides LibLathe's private `_threaded_part`.

### 3.7 The machine profile does three jobs

`Machine` holds facts about the control, choices about the program, and the help text of FreeCAD's machine editor.
`SLX` is its default everywhere, and `cam.py` writes one dialect. `fanuc-6t-plan.md` steps 2 and 3 already say
what to do. The neutral tool side, from its step 1, is done.

### 3.8 Leftovers

- **Profile and Chamfer** are off the toolbar and cannot be posted for a nosed tool. Only they still need
  `getInternalOutline`, `getTipContainment` and LibLathe's profile and chamfer planners.
- **Rear tool post:** handled in the base class, refused by every operation that posts.
- **Dead code:** `spindle_commands`, `_apply_spindle_mode`, the LibLathe 0.0.8 check, the old ToolBit `Factory`
  branch. `converter.py` is used only by tests.
- **One panel file** holds every operation's fields and hides most of them.
- **Small helpers** (`translate`, `length`) are defined again in 14 modules.

### 3.9 Documents that disagree with the code

| Says | In fact |
|---|---|
| SLX.md §2: any LibLathe but 0.6.1 is refused at start-up | It is only printed |
| SLX.md §2: upstream files are edited only for registration and fixes | 37 upstream files differ; Thread and its panel are mostly rewritten |
| `.github/instructions`: all operations must use LibLathe for G-code; no tests for UI; README stays basic | The fork does the opposite by design. Coding assistants read this file |
| `package.xml`: upstream's name, version 6.1 and address | The Addon Manager knows an addon by its folder name, so it may offer upstream's update over the fork |

### 3.10 Gaps in the tests a refactor would lean on

- No golden file for Turn Face, Turn Groove, roughing a bore, Drill or Part-off.
- **The FreeCAD tests depend on this computer.** All 263 pass here. On a clean FreeCAD profile two fail: one needs
  the machine saved in your own folder (`test_machine`), one your number of decimals (`test_bore_thread`).
- Nothing automatic covers the 13 patches: `freecadcmd` has no GUI.

## 4. Target

### 4.1 Layers

Each may import only what is below it. A desk test can enforce that.

```
panels            PathTurn*Gui, help                                    Qt
operations        PathTurnFinish, Rough, …: properties, face selection   FreeCAD documents
────────────────────────────────────────────────────────────────────────
post              one shared base; a small class for each control
host              every patch and private name of FreeCAD, in one place
kernel            solid → contour; LibLathe sweeps; ToolBit → Tool
────────────────────────────────────────────────────────────────────────
protolathe        geometry │ planners │ program │ controls (slx, fanuc6t)   no FreeCAD, no LibLathe
```

### 4.2 Five changes that carry the rest

1. **One program format.** Every operation stores one `TurnProgram`: a list of `Cut` (part geometry and side),
   `Moves` (a path that is already the tool's), `Thread`, and later `Tap` and `Stop`, plus facts for the header.
   `cam.py` already has the first three as `Finish`, `Passes` and `Thread`; move them to `protolathe/program.py` with
   their JSON. The post's five cases become one. An unknown version is refused.
2. **The program knows what it was made from.** It holds the machine settings the operation read and the tool's
   nose radius. The post compares them with the present ones and refuses, naming what changed (§3.2).
3. **A `Tool` value object**, made once from the ToolBit: kind, nose, reach angles, hand, post, inside or
   outside, smallest bore, outline, and later the holder's outline. Operations ask it, not the ToolBit.
4. **A `Frame`** that maps the part to the one case the planners know: outside, toward the chuck. A bore flips X; a
   left-hand tool flips Z; the compensation side follows from the flips. Planners, checks and programs go through
   it, so left-hand work is a frame, not a second set of code.
5. **A `host` package** with a table of patches: what is replaced, why, and what is lost without it. Each is
   checked and applied on its own; one that does not fit is reported and skipped. Only a missing post or ToolBit
   interface stops the addon.

A planned operation then has one shape, written once: select → section → frame → plan → check → store → display. Finish, Rough, Face, Groove and Thread supply only the select and plan steps.

### 4.3 What the coming features need from it

| Feature | Goes in |
|---|---|
| Left-hand tools | `Frame` flip in Z, `Tool.hand` |
| Left-hand threads | `Thread.hand`; a `Stop` that says REV, if the lathe test Left-hand thread by REV shows REV works |
| Holder, chuck, live centre | More outlines in the one check step |
| Tapping | `Tap` in the program, written by the control's writer |
| Fanuc 6T | A second writer and profile; no operation changes |

### 4.4 What must not move

FreeCAD writes class paths and property names into saved documents, so these are a file format:

- `PathTurnScripts.PathTurnFinish.ObjectTurnFinish` and the other operations, their panel modules,
  `PathTurnToolBit.ToolBitTurningCustom`, and `PathTurnStock.StockRoundBody`.
- Property names, `Turn…` on the Tool Controller included, and the machine settings' names in saved machines.

Keep those modules as thin shells over the new layers. Before starting, save one document from today's version
with every operation in it, as a fixture that must still open and post.

### 4.5 Not proposed

- **A rewrite.** The geometry and the facts from the lathe are the value here, and they are in good shape.
- **Refactoring the simulator or the tool library.** They are separate and work.
- **Dropping LibLathe.** Its sweep check is good. Put it behind `kernel`, and stop planning passes with it as
  operations move over.
- **Staying mergeable with upstream.** The operations have gone too far for that. Treat upstream as a source of
  fixes to copy by hand, for the simulator and the tool library. Yours to confirm (§7).

## 5. Stable FreeCAD and the weekly builds

### 5.1 Where things are

- **Stable is 26.3.0**, which is installed. **Development is `main`**, now 27.1dev, published as a weekly build.
  Its tags are weekly; there are none for nightly builds. `downloads/FreeCAD` is the source of weekly 2026.12.09.
- **Three releases a year:** YY.1 branches on 31 January, YY.2 on 31 May, YY.3 on 30 September. 26.3 took about
  nine weeks from branch to release, so expect 27.1 in March or April 2027.
- Both use Python 3.13, so the same LibLathe package fits both.

What was tested: the 263 FreeCAD tests, on a clean profile, on the 26.3.0 program.

| CAM Python | Fork as it is | With the fix below, in a scratch copy |
|---|---|---|
| 26.3.0 | 261 pass, 2 fail (§3.10) | the same |
| weekly 2026.12.09 | **215 errors, one cause** | 261 pass, the same 2 fail; golden files identical |

- **Cause:** FreeCAD now adds `Units` to a ToolBit's parameters while creating it, and
  `ToolBitShapeTurningCustom.set_parameter` raises an error on any name the shape does not define.
- **Fix tried:** let FreeCAD's own names (`Units`, `ToolHolder`, `Stickout`) pass there. It works on both versions.
- **Not covered:** the weekly's compiled parts and everything in the GUI. The names the patches
  replace all still exist in the weekly's source. Only a real weekly build shows the rest.
- **Tool holders:** 27.1 gives every ToolBit a `ToolHolder` and a `Stickout`. Its holders are outlines revolved
  about the tool's axis: right for a mill, wrong for a lathe toolholder. Model ours separately, under other
  property names.

### 5.2 The rule

**One branch of the addon supports two FreeCADs: the current stable release and the weekly.** No second branch
while one can serve both. Today that costs a few lines.

- **Ask what FreeCAD can do, not which version it is:** `hasattr`, not `if version >= 27.1`. A weekly's version
  number does not say which changes are in it.
- **Differences live in `host` and nowhere else**, each with a note saying which version makes it unnecessary.
- **Stable decides.** Code that works only on the weekly does not go in the main branch.
- **When 27.1 is out:** install it, run the tests, move the shop over, then drop 26.3 and its notes together.
- **If one branch cannot serve both:** tag the last version that works on the old one, make a branch
  `freecad-26.3` from it with `<freecadmax>26.3.99</freecadmax>` in `package.xml`, and give it only fixes that affect
  what is cut.

FreeCAD itself skips an addon whose `freecadmin` and `freecadmax` do not fit. Leave `freecadmax` out on the main
branch, or the weekly will not load it. If the fork is ever listed in the Addon Manager, the index takes a
version range for each branch and offers each user the one that fits.

### 5.3 Two installations side by side

FreeCAD keeps a separate data folder for each version (`v26-3`, and so `v27-1`), so they do not share settings,
tools, machines or addons.

| | Shop | Development |
|---|---|---|
| FreeCAD | 26.3.0, `FreeCAD.app` | weekly, installed under another name, such as `FreeCAD-weekly.app` |
| `Mod/TurningAddon` links to | a second checkout, at a **tag** | the working checkout |
| LibLathe 0.6.1 | in `v26-3/AdditionalPythonPackages/py313` | in `v27-1/AdditionalPythonPackages/py313` |
| Machine, tools | added once | added once |
| Used for | programs that cut metal | trying changes |

- The link in `v26-3/Mod` points at the working checkout now, so an unfinished edit can reach a posted program. The
  second checkout ends that, and matters more than the weekly does. To make it, from the fork:

      git tag shop-2026-12-17
      git worktree add ../TurningAddon-shop shop-2026-12-17

  Then point the link at `../TurningAddon-shop`. Move to a newer tag only between jobs.
- **Open copies of parts in the weekly.** It adds properties to tools when it opens them, and a document saved there
  is not promised to open in 26.3.

### 5.4 Checks

| Check | Runs on | When | Finds |
|---|---|---|---|
| Desk tests | no FreeCAD | every commit | errors in geometry and the writer |
| FreeCAD tests, clean profile | stable | every commit | what would reach the lathe |
| The same | weekly | once a week | changes in FreeCAD, while they are small |
| **Contract test** (new) | both | with the above | names we patch or use that are gone; lists them all at once |
| **Panel test** (new) | both, GUI offscreen | before a tag | patches that apply but no longer work |

- **Clean profile:** set `FREECAD_USER_HOME` to an empty folder that has links to the addon and to LibLathe. It also
  keeps the tests out of your own tools and machines.
- **The release gate:** the golden `.CAM` files must be the same from both FreeCADs. Different output from one
  job is a defect, whichever version is at fault.
- **Early warning without a weekly build:** the FreeCAD tests can run on 26.3 with a newer source tree's
  `src/Mod/CAM` first on Python's path. That is how the `Units` error was found, in about a minute.
- **On GitHub:** the desk tests can run there today. The FreeCAD tests can once they pass on a clean profile,
  as a required job on stable and a weekly one on `main` that only reports.

### 5.5 Calendar for 27.1

| When | Do |
|---|---|
| Before 31 January | Fix `Units`. Contract test. Run on a real weekly once. Report to FreeCAD anything that is its fault: it is easiest to get changed before the branch |
| First release candidate | Full tests and the panel test on it. Post one real job from both and compare |
| 27.1.0 | Install beside 26.3. Air-run one program posted from it, then move the shop |
| After a round of parts | Set `freecadmin` to 27.1.0, drop what only 26.3 needed, start on 27.2dev |

## 6. Order of work

Each step is one commit, and every golden file stays the same unless the step says otherwise.

**Stage 0: now, beside the machine tests.** Adds checks; changes no program.

1. Let FreeCAD's own ToolBit parameters pass (§5.1).
2. Make the two tests independent of the user's profile.
3. Golden files for Turn Face, Turn Groove, roughing a bore, Drill and Part-off.
4. Contract test for every FreeCAD and LibLathe name in §3.6.
5. Correct the documents in §3.9; refuse a wrong LibLathe, as SLX.md says.
6. The shop checkout at a tag (§5.3). Yours to do: it needs git.

**Stage 1: foundations,** when testing is finished.

7. The fixture document with every operation (§4.4).
8. `host`: move the patches there, each applied on its own.
9. `kernel`: nose radius, sweeps and LibLathe conversion out of Finish and Bore. The import cycle ends here. Add
   the test for layers.
10. `Tool`.

**Stage 2: one program.**

11. `TurnProgram` for Finish, Rough, Face and Groove. Old stored formats are still read.
12. Thread stores one too, with its way in and out. Its displayed path changes to match what is posted.
13. Drill and Part-off store `Moves`.
14. The post refuses an out-of-date program.
15. Split the post into a shared base and the SLX class; split `Machine` into facts, choices and help text.

**Stage 3: one way to plan.**

16. `Frame`. Move Finish, Rough, Groove and the bore checks to it, one at a time.
17. The shared operation sequence (§4.2).
18. Remove Profile, Chamfer, the rear post and the dead code. Move `converter.py` to the tests.

Then left-hand tools, the holder and the 6T, each into its place.

**Two cautions about the order:**

- **Left-hand tools** are on the feature list to build before the refactor. Built now, they go into four mirrored
  copies that step 16 then removes. The lathe test needs only a program written by hand, so test the compensation
  that way and build the feature after step 16.
- **Step 14** closes the one gap that can reach the machine. Until then, recompute the job after any change in the
  machine editor. I would not wait: a small check, refusing an operation that needs a recompute or whose machine
  settings have changed, can go in right after round 6.

After stages 2 and 3, cut one known part again before trusting the result. Identical golden files make a change
unlikely, not impossible.

## 7. Decisions for you

1. **Upstream:** stop merging, and copy fixes by hand? Proposed: yes.
2. **Name:** give the fork its own package and folder name? Proposed: yes, in stage 1, so that the Addon Manager
   cannot confuse the two. The module names must stay (§4.4), so only one could still be installed.
3. **Old documents:** does anything you keep use Profile or Chamfer? If not, they can go in step 18.
4. **Rear tool post:** wanted at all? Proposed: remove it.
5. **Out-of-date programs:** a small check right after round 6, or wait for step 14? Proposed: after round 6.

## Sources

- Fork, FreeCAD 26.3.0 and the weekly 2026.12.09 source: read, and run as described in §5.1.
- [FreeCAD's new versioning scheme and development cycle](https://www.freecad.org/news/new-freecad-versioning-scheme-and-development-cycle/):
  branch dates and version numbers.
- [Addon compatibility guide](https://www.freecad.org/dev/academy/guides/compatibility/) and
  [addon manifest](https://www.freecad.org/dev/academy/topics/manifest/): `freecadmin`, `freecadmax`, branches by version.
