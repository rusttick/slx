# Audit: where resolution, arcs and intent are lost

This audits the *existing* FreeCAD CAM + TurningAddon + LibLathe pipeline. Decision D3 (README)
abandons that pipeline as the output path. This document stays as the record of why, and as a
checklist of pitfalls the new design must avoid, notably A4, A5, A6, T1 and U1–U3.

## 1. The translation chain today

Each step lists what is preserved and what is lost. Line references are to the trees in this
directory.

1. **FreeCAD solid → XZ section.** `downloads/TurningAddon/PathTurnScripts/PathTurnAddonHelpers.py`,
   `getRotationalProfile()`.
   - The exact path keeps OCC `Line` and `Circle` edges exactly, converting arcs to bulge
     segments (`getSegmentsFromEdges`). Lines and arcs survive here.
   - B-spline edges are replaced by bi-arcs at 0.00125 mm, then the whole profile is offset
     outward by 0.005 mm. The mesh fallback adds 4 × deflection of outward margin. These are
     conservative, *outward-biased* approximations, used only when the exact path fails.
   - Intent lost: the section is a bare outline. Which faces are threads, which bores came from
     a Hole feature, and which fillets were design fillets is all gone.
2. **Section → LibLathe `Segment`.** `liblathe/base/point.h`, `segment.h`: X, Z and bulge are
   **float32**. That is about 7 significant digits: around 1e-5 mm at 100 mm, which is
   harmless. However the internal-mode frame `X' = R − X` (`op/base.py _get_internal_gcode`)
   moves coordinates far from zero before reflecting back, which costs a little more.
3. **Defeature / reachable profile.** `SegmentGroup.defeatureWithSamples`. The tool footprint is
   sampled along the profile at `defeatureResolution = 0.01 mm`. **The output is points, so arcs
   are gone from here on.**
4. **Offset (stock-to-leave, finish passes, rough boundary).** `SegmentGroup::offset()`: a signed
   distance field sampled by quadtree, greedy point ordering, then RDP simplification. Chords are
   certified within `offsetTolerance = 0.05 mm`; ProfileOP aligns entries at 0.01 mm.
   `ARCHITECTURE.md`: "output is a polyline: original arcs are not retained". **This is the root
   cause of "no G02/G03".** Even the final profile pass, at zero extra offset, goes through
   `offset(stock_to_leave)`.
5. **Routing → commands.** `liblathe/gcode/path.py`. G2/G3 *would* be emitted for any segment
   with bulge ≠ 0, but after steps 3–4 only ChamferOP still carries bulges. The output is a
   tool-reference path, already compensated for the insert outline (step 7). X is a signed
   radius in mm.
6. **Addon → Path.** `PathTurnBase` copies the commands one for one into `obj.Path`. ThreadOP's
   G33 becomes `G1 ... K<pitch>`. A G40 is added before threads. G96/G97 are added for CSS.
7. **Compensation semantics.** The ToolBit `Compensation` origin (Tip Tangent by default) is
   built into the insert outline that LibLathe sweeps. The path positions that reference point
   along the offset of the part. This is "CAM-side compensation", and it reaches the control as
   G40-style coordinates.
8. **Post (does not exist yet for ProtoTRAK).** It would need to:
   - convert radius to diameter (and maybe I);
   - convert mm to inch at 4 decimals;
   - convert mm/min to ipm;
   - handle the sign of X for Rear tools;
   - manage plane state (see A4);
   - format words (decimal point mandatory, `%` at the end).
9. **ProtoTRAK converter.** `.CAM` → "neutral run engine" → events. One event per move
   [inferred]. The control then applies its *own* nose compensation according to the tool
   offset and tool-table radius. See finding A6.

Accumulated geometric error on a finish contour: the dominant terms are the 0.01 mm defeature
sampling and the polyline offset certified to 0.05 mm. In inch that is 0.0004" to 0.002" per
side, and up to about 0.004" on diameter. That is 10× to 40× coarser than the 0.0001" the
control accepts, and comparable to the tolerances a lathe user expects on fits.

## 2. Findings

### Geometry and arcs

- **A1. Arcs are lost inside LibLathe, not in the addon or FreeCAD.** The addon delivers exact
  arcs (step 1). Defeature and offset (steps 3–4) replace them with point sequences. The fix
  location is LibLathe's offset/defeature architecture, or a path around it. A post cannot
  recover true arcs except by arc-fitting the polyline, which would be one more lossy layer.
- **A2. Polyline output multiplies events.** Each chord becomes one TURN event after conversion
  [inferred]. Fillets, radii and tapers become event lists. Conrad, chamfer and arc editing at
  the machine stop working for that geometry.
- **A3. The offset tolerance is large relative to the control's resolution.** 0.05 mm offset
  certification against 0.0001" (0.00254 mm) output resolution.
- **A4. Arc centre words would be dropped by FreeCAD's new-style post.** Rough and Profile never
  emit G18. `Processor._convert_move` drops the centre word normal to the active plane, which
  defaults to G17, so it drops **K**. Any G2/G3 from Chamfer (or a future arc-preserving
  LibLathe) would lose K unless a G18 precedes it or the ProtoTRAK post overrides this. ThreadOP
  emits G18, which would then stay modal in the post's machine state for later operations, so
  behaviour changes with operation order.
- **A5. Arc direction convention is unverified end to end.** LibLathe emits G3 for bulge > 0.
  The addon's comment says LibLathe's positive bulge is "clockwise in XZ". FreeCAD's model Y axis
  and the machine's Y (which points down for a front-post lathe with +X toward the operator)
  differ. The ProtoTRAK ARC direction is defined "looking down from the top". There are three
  sign conventions to reconcile and no test yet.

### Compensation

- **A6. Risk of double nose-radius compensation.** FreeCAD/LibLathe paths are already
  compensated for the chosen reference point. The ProtoTRAK applies its own compensation from
  tool offset left/right and the tool-table radius R. If the converter maps G40 to "tool centre"
  and that disables compensation, the two agree only if the addon's reference point is **Tip
  Tangent**, which matches SET X / SET Z touch-off. With any other addon reference point, or with
  G41/G42 output, the result is wrong by up to the nose radius. An unverified forum report says a
  ProtoTRAK part was only on size after R was set to 0.
- **A7. The opposite strategy is possible but unsupported.** Emitting the *finished part
  geometry* with G41/G42 and letting the control compensate would make the `.CAM` file nearly
  identical to hand-programmed events. Nothing in the addon or LibLathe can output uncompensated
  part geometry today, because every op routes through the insert sweep.

### Threads

- **T1. The addon's thread output is not valid G-code** (README, issue #65). It emits
  `G1 X Z K<pitch>` in place of G33. Neither form is convertible on the ProtoTRAK; G33 is not in
  the list. A `.CAM` file posted today would produce ordinary feeds at the programmed feed rate.
  That is a crash or scrap risk if not filtered out.
- **T2. All the G137/G138 information exists, just not in the command stream.** The operation
  object has `Pitch`, `MaxDiameter` (major), `MinDiameter` (minor), `StartDepth`/`FinalDepth`
  (Z begin/end) via containment, `SpringPasses`, `PassOffset`, ToolController (tool number, RPM)
  and ToolPost. A post can read these through `Postable.source`.
- **T3. Semantic gaps between the addon and G137/G138:**
  - Passes: the addon has a constant radial step; the ProtoTRAK has NP passes of equal volume.
    `NP` must be derived, and the cut differs.
  - Infeed: LibLathe is radial; the ProtoTRAK uses a plunge angle (`A`, default 29.5°,
    compound).
  - Internal threads: the addon thread op is external only; the ProtoTRAK supports both (SI).
  - Starts: the addon is single-start; the ProtoTRAK supports 1–10 (ST).
  - Taper: the addon is straight only; the ProtoTRAK allows XE ≠ XB.
  - Hand: neither specifies left-hand threads. The ProtoTRAK may handle them by Z direction or
    spindle direction (unknown).
  - Standard vs custom: G137 lets the control compute the minor diameter from pitch (form
    unknown, presumably 60°). G138 takes the minor explicitly. The addon sets Min/Max to the
    **mid-tolerance** values of the class (thread_dimensions.json), which is what you want to
    pass as XB and XM for G138.
  - X reference: the addon's crest and root are *tool-reference radii* at the insert's
    reference point. The ProtoTRAK wants *part* major and minor diameters, and the control knows
    the thread tool type (7 = OD, 8 = ID). If the addon's reference point is not the thread tip,
    the radii differ from the part diameters.
- **T4. Thread specifications in the model are only partly available.** PartDesign Hole has
  thread size, class, fit and direction for internal threads. External threads have no native
  feature. The addon's thread op asks the user to pick a standard, size and class rather than
  reading it from the model.
- **T5. Manual contradictions block a blind implementation** of G137: the SI encoding, the `SP`
  spacing, and XE absolute vs incremental. See prototrak-cam-format.md §5.

### Drilling, boring, cycles

- **D1. Drilling is emitted as explicit G0/G1 pecks**, not G83. The ProtoTRAK would get many
  POSN/TURN events instead of one DRILL event, losing peck editing at the machine. G83 and G130
  are convertible. The drill op knows the peck depth, retract mode and tip compensation.
- **D2. There is no Bore operation that maps to the BORE event.** Internal Rough/Profile produce
  polylines. G85 (boring cycle) is convertible but nothing emits it.
- **D3. No route to CYCLE, GROOVE, TAP or REPEAT events through `.CAM`.** Roughing will always
  arrive as explicit passes unless another channel is used (.PT4, DXF converter).

### Units, speeds, feeds

- **U1. CSS is refused for imperial output** (`PathTurnSpindle.py`): `S` would be read as SFM
  while FreeCAD holds m/min. A ProtoTRAK post in inch would need to convert surface speed to
  SFM, and the addon refuses before the post ever sees it. Separately, the `D` max-RPM word has
  no ProtoTRAK equivalent; max RPM is set in DRO mode (§6.7).
- **U2. Feed modes.** FreeCAD feeds are mm/min. The ProtoTRAK takes G98 ipm (0.1–99.9) or G99
  ipr only with Advanced Features. Feed per rev is the natural mode for turning. Nothing in the
  addon expresses it.
- **U3. Tool numbering.** FreeCAD ToolController numbers are free integers; the ProtoTRAK needs
  1–99, `T1 M06` format, and tool type and radius set at the machine. Nothing carries the
  ProtoTRAK tool type (1–13) from FreeCAD.

### Environment and process

- **E1. Version pins.** The addon needs FreeCAD 26.3 or later. The FreeCAD tree here is
  27.1.0dev. The addon imports `liblathe.op.*`, `liblathe.base.*` and `liblathe.tool.*`, which
  only exist in recent LibLathe (0.6.x).
- **E2. LibLathe has native C++ modules.** Any change to the offset engine requires rebuilding
  the pybind11 extension for FreeCAD's bundled Python. That is a build and distribution cost.
- **E3. Upstream policy.** The addon requires all operations to use LibLathe for G-code. Its
  README guideline also keeps G-code detail out of the UI.

### What works in our favour

- The exact XZ section with arcs is already computed (step 1) and cached.
- `Postable.source` gives a post full access to operation properties, so a post can emit
  semantic cycles without changing operations.
- `Path.Command` accepts multi-letter words, and posts can emit `as-is` text, so G137/G138 lines
  can be carried or generated.
- The `.CAM` converter's vocabulary is small and well defined. A test program can map it
  exhaustively in one session at the machine.
