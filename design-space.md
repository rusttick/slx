# Design space and draft architecture (from scratch)

Status: **draft, pending machine data.** Decisions D1–D8 are in README.md. Items marked
**(T0n)** depend on the machine test of that number in `machine-tests/README.md`.

## 1. Fixed by decisions

- Exact geometry from model to file: lines and arcs, double precision, rounded once at emission
  (D3). There is no polyline stage and no arc fitting anywhere.
- Feature semantics travel as features. A thread becomes G137/G138. A drilled hole becomes
  G83/G130. A bore becomes G85 where it fits.
- Programs are built to be audited at the control: few events, readable coordinates, and header
  comments that state every required conversational setting (D5).
- Local first; split into upstream-friendly pieces later (D2).
- Inch and metric output; every thread form the control supports.

## 2. Open choices and the information that settles them

- **Who owns nose-radius compensation.**
  - Control-side: emit finished geometry with G41/G42; R comes from the tool table. This gives
    the fewest events, and output coordinates equal drawing coordinates.
  - FreeCAD-side: emit a pre-compensated path with G40 and R neutralised. Analytic offsets of
    lines and arcs are still exact arcs, so this also has no polylines.
  - Settled by **CT05**: how the converter maps G40/G41/G42 to the event tool offset, and whether
    R is applied under G40.
  - Leaning toward control-side, because the program then reads like the drawing.
- **Roughing.** `.CAM` cannot create CYCLE events. Options:
  - Explicit passes from FreeCAD. These are exact (pass lines intersected with lines and arcs)
    but give many events. Mitigate with grouping and comments.
  - Finishing only, with the roughing CYCLE programmed at the control. This conflicts with "no
    editing at the machine".
  - `.PT4` generation, which gives a real CYCLE event. Settled by **PT1–PT4** (pt4-format.md).
  - A separate roughing program file, so the audit of the finish program stays short.
- **Thread cycle.** G137 (the control computes the minor diameter from pitch; form assumed),
  G138 (FreeCAD supplies the minor diameter; Advanced Features Option), or G92 (explicit passes,
  fixed defaults).
  - Settled by: options present (Service Code 318); SI/SP/XE behaviour (**CT06–CT08**); the minor
    diameter the control computes for a given pitch under G137 (**CT06**).
- **Arc direction and I scaling.** These are emitter settings, not design choices. Settled by
  **CT03/CT04**.

## 3. Draft architecture

Five layers. The core (layers B–E) does not import FreeCAD, so it can be tested with plain
pytest (testing-strategy.md).

```
 A  FreeCAD adapter        model → exact features        (FreeCAD API, thin)
 B  Feature model (IR-1)   profiles, threads, holes, grooves, stock, tools
 C  Planners               features + tools → process plan
 D  Event model (IR-2)     ProtoTRAK-shaped events: POSN TURN ARC DRILL BORE THREAD TOOL STOP
 E  Emitters / checkers    .CAM text, setup sheet, FreeCAD Path (display), later .PT4
```

- **A. FreeCAD adapter.**
  - Exact XZ meridian profile of the solid, in double precision. Lines and circles only.
    Anything else (B-spline, ellipse) is reported as unsupported and never approximated
    silently.
  - Thread intent from a PartDesign Hole (size, class, fit, direction, depth) and from
    PartDesign Helix (pitch, height, turns, taper angle, hand, profile sketch).
  - Stock, Job origin, ToolControllers (number, insert, nose radius, post side), units.

  The TurningAddon's `getRotationalProfile` exact path is a starting point to reuse. Its
  approximate fallbacks are not.
- **B. Feature model (IR-1).** Plain data classes: `Contour` (ordered Line/Arc, OD or ID),
  `Thread` (form, major, minor, pitch, starts, hand, Z begin/end, taper, internal/external),
  `Hole` (diameter, depth, tip), `Bore`, `Groove`, `Stock`, `Tool` (ISO 1832 code, nose radius,
  orientation, ProtoTRAK type 1–13). Units are mm internally; values are exact as modelled.
- **C. Planners.**
  - Finish contour: an ordered TURN/ARC event chain along the part contour.
  - Roughing: pass lines intersected with the stock and the offset contour (analytic
    line/arc offset and trimming), or one of the other roughing options above.
  - Thread: G137/G138 parameters, with pass count NP from a target first-pass depth.
  - Drill/bore: one cycle each.
  - Feeds and speeds: from the tool and material data (tool-data-standards.md); placeholder
    values first.
- **D. Event model (IR-2).** One record per expected control event, carrying event number,
  tool, offset side, speeds and feeds. This is what gets audited. It mirrors the control's
  conversational model (prototrak-cam-format.md §1), so a future `.PT4` emitter is a second
  serialiser of the same records.
- **E. Emitters and checkers.**
  - `.CAM` dialect writer, driven by a *dialect profile* whose settings come from machine tests:
    arc direction, I scaling, SI encoding, comment policy, N numbers, decimals.
  - Setup-sheet writer (HTML: checklist, XZ drawing, event table).
  - FreeCAD Path writer, for display and simulation inside FreeCAD. It emits G18 explicitly and
    radius X.
  - A `.CAM` re-parser that predicts the events the control will create, used in tests and as a
    pre-flight check: connectivity, arc consistency, ranges, feed limits.

**How it sits inside FreeCAD.** New operation types (FeaturePython) store IR-1/IR-2 on the
document object and also write a Path for display. A new-style ProtoTRAK post reads those
records via `Postable.source` and ignores the Path commands. This reuses the Job, ToolController,
post selection and export UI, without depending on LibLathe or on the Path vocabulary for G137.
A FreeCADCmd command-line entry point can post a `.FCStd` file without the GUI.

## 4. Threads: what the control can and cannot do

- **Can, with G137/G138:**
  - straight or tapered (XE ≠ XB);
  - OD or ID (SI);
  - 1–10 starts (ST);
  - any pitch;
  - plunge angle A, which sets flank infeed for V forms;
  - the form itself comes from the tool.
- **What that covers:** V forms (UN, ISO metric, Whitworth with the right tool), Acme and
  trapezoidal, buttress (with the angle chosen for the leading flank), square (A = 0), and
  pipe-taper threads.
- **Thread hand:** not a G137/G138 word. Left-hand threads presumably come from cutting toward
  +Z (ZE > ZB) or from spindle direction. A machine question.
- **Outside the thread events:**
  - Ball-screw grooves with a gothic-arch profile: possible with a full-form tool and A = 0,
    within the control's synchronisation. Lead accuracy is the question.
  - Variable-pitch helices.
  - Screw-compressor rotors: these need a rotary axis or a whirling attachment. Not this
    machine.

  These cases are documented here for later.
- **FreeCAD sources.** A Hole gives internal threads with size and class. A Helix plus profile
  sketch gives everything else. Mapping a Helix to G138: major and minor diameters from the
  profile extents, pitch from `Pitch`, taper from `Angle`, hand from `LeftHanded`, starts from
  the number of equally spaced helix features.

## 5. Accuracy path (after basic operation works)

1. Exact geometry and double precision remove CAM-side error. Output resolution is
   0.0001" / 0.001 mm.
2. Calibrate the control: tool offsets, R, XMOD/ZMOD, and backlash. Measure with test parts.
3. Model cutting dynamics: deflection from cutting force (k_c1.1, m_c in FreeCAD's Machinability
   material model), tool wear and thermal effects. Use them to predict and compensate.
   Simulation work starts here, informed by measured parts.

## 6. Reuse map

- **Reuse:**
  - FreeCAD Job/ToolController/post UI;
  - the new-style `PostProcessor` base;
  - the TurningAddon exact-section code (as reference);
  - CAM `Data/Threads` tables and the addon's `thread_dimensions.json`;
  - the Material `Machinability` model.
- **Do not reuse:**
  - LibLathe offset and defeature (polyline by design);
  - the addon's G1-with-K threading.
- **Learn from:** the Autodesk ProtoTRAK Turning post (formats, G138 layout, tool-change idiom).
