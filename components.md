# Software components and their relationships

## Data flow

```
 FreeCAD document
   Part / PartDesign solid (often a Revolution of a sketch), PartDesign Hole thread props
        │
        ▼
 FreeCAD CAM Job ── Stock, Model, SetupSheet, ToolControllers, Machine (optional, new style)
        │
        ▼
 TurningAddon operation (Path::FeaturePython, proxy in PathTurnScripts/*)
   1. PathTurnAddonHelpers.getPartOutline(): section solid on XZ plane → lines/arcs
   2. → liblathe.base.Segment list (X = radius, Z = axial, arcs as bulge)
   3. build liblathe op (RoughOP / ProfileOP / ThreadOP / DrillOP / ChamferOP / PartoffOP)
   4. op.getGCode() → liblathe Command list (G0/G1/G2/G3/G33/G18/G90/G8)
   5. → Path.Command list stored in obj.Path (X still = radius, mm)
   6. CSS wrapper inserts G96/G97 if enabled
        │
        ▼
 FreeCAD post-processor (Path/Post/Processor.py PostProcessor subclass, or legacy script)
   postables = Job ops + tool controllers, each wrapping a *copy* of obj.Path
   and holding `source` = the live operation object
        │
        ▼
 .CAM text file  ──USB / network──►  ProtoTRAK SLX "Open As" CAM converter
                                       → "neutral run engine" → .PT4 events (editable)
```

## FreeCAD CAM (downloads/FreeCAD/src/Mod/CAM)

- **Path model.** `Path.Command(name, {param: float})` plus `Annotations`. Coordinates are always
  in internal units (mm). In `CAM/App/Command.cpp`:
  - `Parameters` is a `std::map<std::string, double>`. The constructor accepts names with more
    than one letter, such as `{"XB": 1.0, "PI": 0.1}`.
  - The map keeps keys in sorted order, so output order is alphabetical.
  - `setFromGCode()` reads one letter per word and throws "Badly formatted GCode argument" on
    two consecutive letters, so `G137 XB+1.0000A` cannot be parsed.
  - Values are doubles only, so the ProtoTRAK `A`/`I` (absolute/incremental) suffixes cannot
    live in a parameter.
- **GCode-description.md** lists the command vocabulary FreeCAD officially uses: G0 to G3,
  G40 to G44, G54 to G59, the G73/G81 to G83 drill cycles, G90/G91, G98/G99, M0 to M6. There is
  nothing lathe-specific in it: no G18 semantics, no G33, G76, G96 or G97.
- **New-style post framework.** `Path/Post/Processor.py` (4390 lines) is the `PostProcessor`
  base class with per-command hooks: `_convert_rapid_move`, `_convert_linear_move`,
  `_convert_arc_move`, `_convert_drill_cycle`, `_convert_tool_change`, `_convert_spindle_command`,
  `_convert_generic_command`, and others. Supporting modules are `PostList.py` (ordering,
  `Postable` wrapper), `UtilsArguments.py`, `UtilsParse.py` and `UtilsExport.py`.
  `WrapperPost` runs old-style `*_legacy_post.py` scripts.
  - A `Postable` holds a copy of the path, and also `source`, the original operation object. A
    post can therefore read operation properties such as `Pitch`, `MinDiameter` and
    `SpringPasses`, not just the command stream.
  - Commands carrying the `as-is` annotation are emitted verbatim. Commands not in
    `SUPPORTED_COMMANDS` are refused unless annotated.
  - **Arc plane handling** (`_convert_move`, around line 4025): the post drops the arc-centre
    word that is normal to the active plane (K for G17, J for G18, I for G19). The plane
    defaults to G17 and only changes when a G17/G18/G19 appears in the path. See audit.md
    finding A4.
- **Machine model.** `Machine/models/machine.py` has an `"xz"` machine type
  (`_initialize_lathe_config`: linear X and Z, no rotaries), output units (metric or imperial),
  and toolheads with `max_rpm`. The addon reads these for CSS limits and imperial checks.
- **Existing posts.** `Path/Post/scripts/` holds 49 scripts. None is lathe-specific; only
  `linuxcnc_post.py` mentions G18/G33.1, and only for rigid tapping. Smallest new-style
  examples: `masso_g3_post.py` (111 lines) and `generic_post.py` (122 lines).
- **Thread data.** `CAM/Data/Threads/*.csv` holds ISO metric 4g6g/6g/6H and UN 2A/3A/2B/3B
  tables. The addon's `Data/thread_dimensions.json` says it was restructured from these.
- **Thread metadata in models.** A PartDesign `Hole` carries `Threaded`, `ModelThread`,
  `CosmeticThread`, `ThreadType`, `ThreadSize`, `ThreadClass`, `ThreadFit` and
  `ThreadDirection`. That covers *internal* threads, including one on the lathe axis.
- **Helical features.** PartDesign `AdditiveHelix` / `SubtractiveHelix` (`FeatureHelix.cpp`)
  carry `Pitch`, `Height`, `Turns`, `Angle` (taper), `Growth`, `LeftHanded`, `Reversed`, `Mode`,
  `Axis` and `Outside`. The swept profile sketch gives the thread form. Together these describe
  external threads of any form, multi-start threads (as several helices), and general helices
  such as ball-screw grooves. Part `Helix` + sweep is the Part-workbench equivalent. There is no
  dedicated external-thread feature in PartDesign.

## TurningAddon v6.1 (downloads/TurningAddon/)

The lathe operations for FreeCAD CAM. Its rule in `.github/instructions/contribution.instructions.md`
is "All operations must use LibLathe to generate G-code." That rule matters for any change that
wants operations to emit semantic commands directly.

- `PathTurnBase.ObjectOp`: shared operation base. It validates containment and
  MinDiameter/MaxDiameter, then builds the LibLathe `Tool` from the ToolBit shape's XZ section
  (`getToolSegments`), choosing NEAR or FAR from ToolPost Front or Rear. For a Rear post it
  reflects the outline to negative X. It also applies the CSS spindle mode.
- `PathTurnAddonHelpers.getPartOutline()` (and `getInternalOutline()` for bores) sections the
  model on the XZ plane:
  1. Exact section: OCC section edges that are `Part.Line` or `Part.Circle` are kept exactly and
     arcs become bulge segments. **Arcs are intact at this stage.**
  2. Native profile: B-spline section edges are approximated by bi-arcs (`toBiArcs` at
     tolerance/8 = 0.00125 mm), then offset outward by tolerance/2 and arc-fitted with
     `Path.Area`.
  3. Fallback: a radial mesh envelope (deflection 0.01/8 or 0.01/32 mm), simplified, offset
     outward by 4 × deflection, then arc-fitted.

  Every candidate must pass `profileContainsModel()`, which revolves the profile and checks
  that it fully contains the solid. Default tolerance is `PROFILE_APPROXIMATION_TOLERANCE`
  = 0.01 mm.
- Operations, the LibLathe op each uses, and what it emits:
  - `PathTurnRough` → `RoughOP`: axial or radial passes; G0/G1 only.
  - `PathTurnProfile` → `ProfileOP`: finish contours; in practice G0/G1 only (polyline).
  - `PathTurnChamfer` → `ChamferOP`: chamfer passes. The part arcs are passed through, so
    G2/G3 are possible here.
  - `PathTurnDrill` → `DrillOP`: centreline drilling, emitted as explicit G0/G1 pecks. No G83.
  - `PathTurnThread` → `ThreadOP`: external, straight, single-start only. LibLathe's G33 is
    rewritten as **G1 with a K word**, and a G40 is prepended. ("TODO: Emit G33 directly once
    FreeCAD's path display and simulation support it.") The README says threading "does not
    currently produce valid G-code (#65)".
  - `PathTurnPartoff` → `PartoffOP`: radial plunge through the kerf.
- Thread properties on the operation: `ThreadStandard` (Custom/Metric/Imperial), `ThreadSize`,
  `ThreadClass`, `Pitch`, `SpringPasses`, `PassOffset` (radial infeed per pass), and
  Min/MaxDiameter. With a standard selected, Min/Max are set to the **midpoint of the class
  tolerance band** for minor and major diameter.
- `PathTurnSpindle.spindle_commands()` emits `G96 S<m/min> D<maxrpm>` then `G97 S<rpm>`. It
  **refuses CSS when the machine output is imperial**, because S would be read as ft/min.
- Tool library (`PathTurnToolLibrary/`): ISO insert shapes C, D, M, S and T, plus grooving,
  threading, drill and custom shapes. Each ToolBit has `ToolPost` (Front/Rear), `Mode`
  (external/internal) and `Compensation`. The `Compensation` reference point is one of: Tip
  Tangent (default), Tip, Tip centre, or Insert centre. It is the origin baked into the outline
  that LibLathe positions, so **LibLathe paths are already nose-compensated** for the chosen
  reference point. It is not G41/G42.
- Simulation (`PathTurnSimulation/`), containment, stock preview: these are UI and verification
  only, and do not affect output.

## LibLathe 0.6.1 (downloads/liblathe-main)

A Python library with a C++ geometry core (pybind11; `liblathe/base/*.cpp`). It is published on
PyPI as `liblathe` 0.6.1. Same author as the addon.

- Geometry: `Point` stores **float32** X/Z. `Segment` holds start, end and a float bulge (arc =
  bulge ≠ 0). `SegmentGroup` handles offset, defeature, sweep validation and intersection.
  - `SegmentGroup::offset()` uses a signed distance field sampled by an adaptive quadtree, then
    orders points greedily and simplifies them with Ramer-Douglas-Peucker. `ARCHITECTURE.md`
    states: "output is a polyline: original arcs are not retained". `offsetTolerance = 0.05f`
    mm; contours whose chords cannot be certified within it are rejected.
  - Defeature ("reachable profile") samples the tool footprint along the profile at
    `defeatureResolution = 0.01` mm.
  - `ProfileOP` uses `_OFFSET_RESOLUTION = 0.01` mm.
- Ops (`liblathe/op/`): `base.py` (lifecycle, NEAR/FAR reflection, the internal-mode frame
  `X' = R − X`), `rough.py`, `profile.py`, `reachable_profile.py`, `chamfer.py`, `drill.py`,
  `partoff.py`, `thread.py`.
- G-code (`liblathe/gcode/`): `path.py` routes approaches and retracts and turns segments into
  commands. A bulge > 0 becomes G3, otherwise G2. The centre is given as incremental `I`
  (radial) and `K` (axial). `command.py` handles rapid optimisation.
- Coordinate contract: X is a **signed radius** (negative for FAR/Rear). LibLathe emits no G18
  (except in ThreadOP), no units, no diameter mode, and no tool or spindle words.
- `ThreadOP`: emits `G18 G90 G8`, then for each pass `G0` to depth at ZMax, `G33 X Z K<pitch>`,
  then a G0 retract. Infeed is radial only, with an equal radial step (`pass_offset`) and the
  last step shortened. The operation's own data (crest radius, root radius, Z start and end,
  pitch, spring passes) is exactly what a G137 or G138 needs, but it is flattened into passes.

## ProtoTRAK SLX control (on the TRL 1630SX)

See prototrak-cam-format.md. In short, it accepts three kinds of program file:

- `.PT4`: the native event program. Its file format is not documented in the manual.
- `.CAM`: a Fanuc-6T-like G-code subset. It is converted on open into editable events, and only
  "convertible" codes survive.
- `.gcd`: G-code run directly. It is mentioned once in the manual (USB drive note, p. 16), with
  no format given.

Optional converters exist: a DXF/DWG converter (paid option) and converters for other CNC
brands. They are visible under Service Code 318 and in the Open As list.

## Reference post-processors from other CAM systems (downloads/)

- **Autodesk "ProtoTRAK Turning"** (`downloads/autodesk/prototrak_turning.cps`, Fusion/HSM post,
  JavaScript, 1841 lines, revision dated 2026-11-24, vendor field "Southwestern Industries").
  - Writes `.cam` files.
  - It is the most authoritative example of a `.CAM` file that actually works, short of the
    machine itself. Its conventions are summarised in prototrak-cam-format.md §4.
  - It is a toolpath post: Fusion computes the passes, and the post maps G41/G42, G83, G85 and
    G92/G138/G76.
- **HSMWorks "Generic ProtoTRAK GCD"** (`downloads/github/prototrak.cps`, 2011). This is a
  post writing `.gcd` files. It appears to be a mill post (work planes, datum shifts, XYZ). It shows that `.gcd` is a separate G-code dialect. It is
  useful only as a historical reference.

## Relationships that constrain the design

- The addon must use LibLathe for G-code. So any change to *what* geometry reaches the post
  (arcs, semantic cycles) means changing LibLathe, relaxing the addon's rule, or bypassing
  operation output in the post.
- A post sees the command stream *and* the operation object (`Postable.source`), so it can
  replace a whole operation's output with a semantic cycle built from operation properties.
  This is how G137 could be generated without changing LibLathe.
- The ProtoTRAK converter is a black box between the `.CAM` file and the events the operator
  edits. Its mapping rules (which G-code becomes which event, arc direction, compensation) are
  only partly documented and must be tested on the machine.
- The addon (author dubstar-04), LibLathe (same author) and FreeCAD CAM are separate upstream
  projects. A ProtoTRAK post could live in FreeCAD core, the addon, or a user macro directory.
