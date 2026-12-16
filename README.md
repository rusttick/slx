# FreeCAD → ProtoTRAK TRL 1630SX (SLX control)

Producing auditable lathe programs for a TRAK TRL 1630SX from FreeCAD. Programs reach the
lathe by USB stick; results come back as short text.

## Documents

- [README.md](README.md): goals, decisions, status.
- [prototrak-cam-format.md](prototrak-cam-format.md): the control's events and the `.CAM`
  format.
- [pt4-format.md](pt4-format.md): the native `.PT4` format (reference only).
- [machine-workflow.md](machine-workflow.md): coordinates, tool table, verification.
- [tool-library-procedure.md](tool-library-procedure.md): shop rules for the tool table, to
  post at the machine.
- [SLX.md](../TurningAddon/SLX.md), in the fork: architecture, contour and arcs, reach check,
  threads, compensation, preview, tests.
- [tool-data-standards.md](tool-data-standards.md): insert, tool and material data (later).
- [turning_baseline.md](turning_baseline.md): the rules the fork follows, where each comes from, and
  whether this lathe has been shown to follow it.
- [turning_cam_structure.md](turning_cam_structure.md): how other CAM systems and controls structure
  turning and handle nose radius, with sources.
- [machine-tests/](machine-tests/README.md): programs for the lathe and the results.
- `instructions.md`: the original brief.

The code is a fork of the TurningAddon in `../TurningAddon` (github `rusttick/TurningAddon`,
branch `slx`). This repository holds the docs and the machine tests.

## Goals

- Geometry goes to the control as directly as possible: one model arc becomes one ARC event, one
  thread becomes one THREAD event, never a list of chords.
- Programs are audited, not edited, at the machine: few events, drawing dimensions, and header
  comments that state every setting the program needs (tools and radii, ABS 0, home, max RPM).
- Use the control's own features where `.CAM` reaches them: threads, drill, bore, CSS, feed per
  rev, nose-radius compensation.
- FreeCAD is the source of truth for geometry. Inch first; metric later.
- Later: accuracy work, vendor tool data, feeds and speeds.

## Decisions

- **D1.** Targets: FreeCAD 26.3.0, TurningAddon 6.1 (forked), LibLathe 0.6.1.
- **D2.** The code is a fork of the TurningAddon: one addon to install. Upstream files are
  edited as little as possible; fixes are offered upstream.
- **D3.** Exact lines and arcs end to end. LibLathe's polyline paths are used for roughing,
  grooving and the reach check.
- **D4.** A thread is a Thread operation's spec on a plain cylinder; a helix is never
  modelled. The model is what gets cut: no operation changes a modelled diameter.
- **D5.** Programs are built for verification at the machine.
- **D8.** No ProtoTRAK offline software; test on the control.
- **D10.** Machine tests are view-only, use tools T10 and up, and need only short text replies.
- **D11.** Output is `.CAM` G-code only. Roughing and finishing are separate files.
- **D12.** Geometry comes from a half-plane section of the solid, OD and ID together. Fillets
  and chamfers are ordinary arcs and lines.
- **D13.** Finishing output is part geometry with G41 (OD) or G42 (ID); the control applies the
  nose radius. FreeCAD displays and simulates the nose-centre path. Header comments and the
  setup sheet state each tool's radius.
- **D14.** FreeCAD writes only the tool number. The user keeps the lathe tool table in step with
  FreeCAD.
- **D15.** Parts are lines, arcs and threads. B-spline edges that are exact lines or arcs
  (FreeCAD's fillets and chamfers on cones) are recognised; any other curve is refused.
- **D16.** The lathe knows a tool's number, type and nose radius only. The insert's shape
  lives in the FreeCAD ToolBit; FreeCAD checks what the insert can reach and simulates the cut.
- **D17.** Feeds and speeds will come from an insert and material database, as a provider for
  FreeCAD's feeds-and-speeds resolver (later).

## Status

- Round 1: `.CAM` mapping for G00/G01/G02/G03; G02 is a convex OD corner; I is a radius.
- Round 2: G41 = LEFT = outside on an OD; G40 still applies R; comments show 9 characters with
  the N number; CSS, feed per rev, G137 and G21 work; segments of 0.0002 in fail compensation.
- Round 3 so far: G40 keeps the nose centre on the path, G138 opens, inside threads pull out toward
  the axis, line feeds alone are accepted, long files open at once.
- Results: `machine-tests/results/round1/`, `round2/`, `round3/`.
- Development (does not wait for the machine):
  1. In the fork: the `protolathe` package and desk tests, starting from rounds 1–2
     (SLX.md §2, §11).
  2. Minimal slice: section → contour → Finish operation → finishing `.CAM` with header and
     setup sheet, plus one G137 thread. Golden files.
  3. Reach check and simulation of the Finish operation.
  4. Roughing and grooving files from the addon's operations.
- Left of round 3 (`machine-tests/CHECKLIST.md`): a real finishing cut, and a thread that ends in
  material.

## Sources (not committed; `downloads/` is git-ignored)

- `downloads/FreeCAD/`: FreeCAD source, 27.1.0dev, for reading; CAM is in `src/Mod/CAM`. The
  installed FreeCAD is 26.3.0.
- `downloads/TurningAddon/`: upstream <https://github.com/dubstar-04/TurningAddon> v6.1, for
  comparison with the fork.
- `downloads/liblathe-main/`: <https://github.com/dubstar-04/LibLathe> 0.6.1.
- `downloads/prototrak_trl_1630_sx_programming_manual.pdf` (SWI 24494 v032117; PDF page =
  printed page + 4) and its text `prototrak_trl_1630sx_manual.txt`.
- `downloads/autodesk/prototrak_turning.cps`: Autodesk "ProtoTRAK Turning" post, revision 44252,
  from <https://cam.autodesk.com/posts/post.php?name=prototrak+turning>.
- `downloads/swi/23576_manual.pdf`: SWI DXF Converter manual.
- `downloads/autodesk/tooling-schema/`: Autodesk's Fusion tool library schema and samples, from
  <https://cam.autodesk.com/hsmtools> (turning tools with cutting-data presets).
- `downloads/github/prototrak.cps`: 2011 HSMWorks ProtoTRAK GCD post (mill; history only).
