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
- [design.md](design.md): LibLathe and arcs, compensation, architecture, tests.
- [tool-data-standards.md](tool-data-standards.md): insert, tool and material data (later).
- [machine-tests/](machine-tests/README.md): programs for the lathe and the results.
- `instructions.md`: the original brief.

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

- **D1.** Work from FreeCAD 27.1.0dev, TurningAddon 6.1 and LibLathe 0.6.1 source.
- **D2.** Local first; upstream pull requests later.
- **D3.** Exact lines and arcs end to end. LibLathe's polyline paths are used for roughing and
  display only.
- **D4.** Thread intent comes from PartDesign Hole and Helix.
- **D5.** Programs are built for verification at the machine.
- **D8.** No ProtoTRAK offline software; test on the control.
- **D10.** Machine tests are view-only, use tools T10 and up, and need only short text replies.
- **D11.** Output is `.CAM` G-code only. Roughing and finishing are separate files.
- **D12.** Geometry comes from a section of the solid, as the TurningAddon does. Fillets and
  chamfers are ordinary arcs and lines.
- **D13.** Finishing output is part geometry with G41/G42; the control applies the nose radius.
  FreeCAD displays and simulates the nose-radius path. Header comments state each tool's radius.
- **D14.** FreeCAD writes only the tool number. The user keeps the lathe tool table in step with
  FreeCAD.
- **D15.** Geometry other than lines and circles is approximated within a configurable
  tolerance.

## Status

- Round 1: the control has Advanced Features. `.CAM` mapping known for G00/G01/G02/G03. G02 is a
  convex OD corner. I is a radius increment. Details: `machine-tests/results/round1/notes.md`.
- Next: round 2 (`machine-tests/CHECKLIST.md`): comments, CSS and feed per rev, G137, G41/G42
  and G40, shortest segment, metric.
- Then:
  1. Record the answers as desk tests.
  2. Repository skeleton and tests (design.md §6).
  3. Minimal slice: FreeCAD section → contour → finishing `.CAM` with header, plus one G137
     thread. Golden files, then the machine.
  4. Roughing file from LibLathe passes.
  5. Raise the LibLathe contour-output idea with its author (design.md §3).

## Sources (not committed; `downloads/` is git-ignored)

- `downloads/FreeCAD/`: FreeCAD source, 27.1.0dev; CAM is in `src/Mod/CAM`.
- `downloads/TurningAddon/`: <https://github.com/dubstar-04/TurningAddon> v6.1.
- `downloads/liblathe-main/`: <https://github.com/dubstar-04/LibLathe> 0.6.1.
- `downloads/prototrak_trl_1630_sx_programming_manual.pdf` (SWI 24494 v032117; PDF page =
  printed page + 4) and its text `prototrak_trl_1630sx_manual.txt`.
- `downloads/autodesk/prototrak_turning.cps`: Autodesk "ProtoTRAK Turning" post, revision 44252,
  from <https://cam.autodesk.com/posts/post.php?name=prototrak+turning>.
- `downloads/swi/23576_manual.pdf`: SWI DXF Converter manual.
- `downloads/github/prototrak.cps`: 2011 HSMWorks ProtoTRAK GCD post (mill; history only).
