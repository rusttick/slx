# Design

## 1. Decisions this design follows

- Geometry comes from a section of the solid on the XZ plane, as the TurningAddon does. No
  feature intent (fillets, chamfers) is recovered.
- Output is `.CAM` G-code only. Roughing and finishing are separate files.
- Finishing output is the **part geometry**, with G41/G42 (D13). The control applies the nose
  radius once. FreeCAD shows and simulates the nose-radius path.
- FreeCAD supplies only the tool number (`Tn M06`); the user keeps the lathe tool table in step
  with FreeCAD. Header comments state the nose radius each tool must have.
- Geometry that isn't a line or circle is approximated with a configurable tolerance.

## 2. Why LibLathe outputs no arcs

LibLathe never decided against arcs; its tool-path engine simply cannot produce them:

- **Finishing contour (defeature).** `SegmentGroup::defeatureWithSamples` steps along Z every
  0.01 mm and moves the whole insert outline outward by 0.005 mm until it no longer collides
  with the part. The tool-reference positions found are points. They are then simplified with
  Ramer-Douglas-Peucker into a polyline.
- **Offsets (stock to leave, finish passes, roughing boundary).** `SegmentGroup::offset` samples a
  signed distance field on a quadtree and orders the points greedily into a polyline, certified
  to 0.05 mm.
- Its ARCHITECTURE.md states the trade-off: one method handles any insert shape, grooving,
  undercuts and concave regions with no special cases, but "output is a polyline: original arcs
  are not retained". It lists arc-preserving methods (Minkowski/envelope construction, analytic
  offsets with trimming) as alternatives, not plans. No open issue or rejected pull request
  about arc output exists (GitHub, checked 2026-12-09). Arcs survive only where no offset is
  taken, as in ChamferOP.
- Geometry is float32 (about 1e-5 mm at 100 mm): not the limiting factor.

## 3. Should arcs be added to LibLathe?

**Not for this project's output.** The control compensates, so the finishing file is the part
contour itself, which the section already gives exactly. LibLathe's compensated path is needed
only for display, where a polyline is fine. Making LibLathe's engine arc-exact would mean
replacing sampling with analytic Minkowski sums of arbitrary insert outlines against lines and
arcs: the hard problem its author chose to avoid, in the native C++ core, upstream.

**A small, upstream-friendly change does make sense:** an "uncompensated contour" output for
ProfileOP.

- Use the existing defeature as a check, not as the output. Where the reachable contour matches
  the part offset by the tool within tolerance, emit the part's own segments (G1/G2/G3) for that
  stretch. Where it doesn't (the insert can't reach, such as an undercut or an inside radius
  smaller than the nose), fail with the location, or fall back to the sampled path, as a
  setting.
- The routing, containment, leads and sweep checks stay as they are. G41/G42 are added by the
  post.
- It benefits every control that compensates, not only the ProtoTRAK. It touches mostly Python
  (`op/profile.py`, `gcode/path.py`), not the C++ core.
- The output changes meaning: part geometry instead of a tool-reference path. That breaks the
  addon's assumption that every Path is a tool path, so it needs the author's agreement. Raise it
  as an issue first. If it isn't accepted, the same logic lives in our own operation.

Roughing passes stay LibLathe tool-reference paths. They are straight passes plus a
profile-following clean-up, where a polyline costs little.

## 4. Compensation (D13)

- **Finishing:** emit the part contour with G41 or G42 so the control applies R from its tool
  table. FreeCAD displays and simulates the same contour offset by the ToolBit's nose radius, to
  the Tip Tangent point (the control's SET X / SET Z reference). Both come from one contour, so
  they can't disagree, except through R itself. The header comment prints
  `T10 TYPE 1 R0.0313 OFFSET LEFT`, and the operator checks it against the tool table.
- **Roughing:** emit LibLathe's tool-reference path with G40 (tool offset 0, "tool centre",
  where the control ignores R). The ToolBit's compensation reference must be Tip Tangent. That
  is compensation done once, by FreeCAD.
- To confirm: which of G41/G42 is outside on an OD, and that R is really ignored under G40.
  Machine test C1.
- **Showing it in FreeCAD:** keep the modelled insert. The operation stores two things: the
  part contour (what the post writes) and the compensated path (`obj.Path`, for display and
  simulation). The post reads the contour through `Postable.source` and ignores `obj.Path` for
  finishing operations.

## 5. Architecture

```
 A  FreeCAD adapter   section of the solid → exact lines and arcs (TurningAddon code)
 B  Contour model     ordered Line/Arc, mm, double precision
 C  Operations        finish: contour clip + reachability check; rough: LibLathe passes;
                      drill (G83), bore (G85), thread (G137/G138)
 D  Emitter           .CAM writer + header comments; tessellation of non-arc geometry
```

- **Rounding:** round the vertex chain once (4 decimals inch, 3 mm), then derive I/K from the
  rounded endpoints, so connective events stay connective.
- **Arcs:** G02 is a convex OD corner on this control; I and K are radius increments from the
  start. One block per model edge.
- **Non-arc geometry** (B-splines, ellipses): approximate within a tolerance set on the
  operation, preferably with arcs (biarcs: fewer events, tangent), else lines. Respect the
  control's minimum segment length (test C3). The header comment states that the file holds
  an approximation, and its tolerance.
- **Arc centre word:** the ProtoTRAK post writes moves itself, so FreeCAD's generic move
  conversion, which drops K under its default G17, is never used.
- **Units:** inch first. Metric and G21 handling: test C5, later.
- **Where it lives:** a standalone addon (operations plus post) that imports the TurningAddon's
  section code and LibLathe. Upstream pieces later: the section code, the contour mode in
  LibLathe, the post.

## 6. Tests

Every fact from the machine becomes a desk test.

1. Unit tests (pytest, no FreeCAD): contour rounding and arc centres, offsets, number format.
2. Property tests (Hypothesis): random line/arc contours stay connected and arc-consistent after
   rounding; re-reading the `.CAM` gives the same events.
3. Golden files: reference parts → committed `.CAM` and header; diffs reviewed.
4. A small model of the converter (G-code → events), with cases from `machine-tests/results/`.
5. FreeCAD integration (FreeCADCmd, few): `.FCStd` fixtures → contour → `.CAM`.

Layout: `src/protolathe/` (B–D), `freecad/` (A, operations, post), `tests/`. Python 3.13, as in
FreeCAD's pixi build; pytest, hypothesis, ruff.

## 7. Later

Tool and material data (tool-data-standards.md); accuracy calibration with measured parts.
