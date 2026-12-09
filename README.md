# FreeCAD CAM → ProtoTRAK TRL 1630SX: research and design workspace

This directory holds the source code, reference material, analysis and design notes for producing
programs for a TRAK TRL 1630SX lathe (ProtoTRAK SLX control) from FreeCAD.

The work is done on a home workstation. The lathe and its shop computer are elsewhere. Everything
here is derived from the source trees and documents in this directory. Nothing comes from any
FreeCAD installed on this computer.

## Documents

Read them in this order:

1. [README.md](README.md): this file. Intent, goals, decisions, versions and the directory map.
2. [components.md](components.md): the software components and how they relate.
3. [prototrak-cam-format.md](prototrak-cam-format.md): what the control accepts in a `.CAM` file.
   Sources are the manual and the Autodesk "ProtoTRAK Turning" post, with their contradictions
   listed. Includes the blending/transition research.
4. [pt4-format.md](pt4-format.md): what is known about the native `.PT4` format (not much), and
   how to learn it from the machine.
5. [machine-workflow.md](machine-workflow.md): how coordinates, tools and verification work on
   the ProtoTRAK, and how a FreeCAD program should line up with them.
6. [audit.md](audit.md): where the existing FreeCAD/TurningAddon/LibLathe pipeline loses
   resolution, arcs and intent. Kept for reference; that pipeline is being abandoned (decision
   D3).
7. [design-space.md](design-space.md): the from-scratch design. Options, trade-offs, and a draft
   architecture pending machine data.
8. [tool-data-standards.md](tool-data-standards.md): standards for insert, tool, material and
   cutting-data records (ISO 13399/GTC, ISO 1832, ISO 513, VDI 3323), and how FreeCAD's data
   models compare.
9. [testing-strategy.md](testing-strategy.md): recommended test architecture, from unit tests to
   tests at the machine.
10. [next-steps.md](next-steps.md): open questions and the work plan.
11. [machine-tests/README.md](machine-tests/README.md): the programs to run at the lathe, and how
    to report results.

## Intent

The brief in `instructions.md`, restated with the user's later answers folded in:

- **Goal:** produce good, readable `.CAM` programs for the 1630SX from FreeCAD. The control
  converts a `.CAM` file into its own conversational *events*, which are reviewed at the machine
  before running.
- **Primary quality criterion:** translate geometry as directly as possible.
  - An arc in the model arrives as one ARC event.
  - A thread defined in FreeCAD arrives as one Thread event (G137 or G138), not as a list of
    passes.
  - No chains of translation layers that each lose resolution or intent.
- **Threads:** G137/G138 from FreeCAD thread definitions. Eventually every thread form, including
  general helices (ball screws, screw-compressor rotors). Those cases may fall outside the
  control's thread events; document them as they come up.
- **Units:** inch and metric.
- **Feature coverage:** use every feature of the lathe that FreeCAD can drive: drill, bore,
  groove and tap events, CSS, IPR feeds, tool numbers, and the control's own nose-radius
  compensation.
- **The program explains itself:** the post writes comments listing every setting that must be
  made conversationally at the control before running: tool table entries, home position,
  absolute zero, options, max RPM.
- **Later:** high-accuracy, repeatable machining, using simulation of the machine and cutting
  dynamics. Tool data from insert manufacturers (Kennametal, Iscar and others), detailed alloy
  materials, and generated feeds and speeds.

### Goals (confirmed by the user)

- **Auditability and verification come first; editing at the machine is secondary.** The user
  does not edit programs on the lathe. They audit and then run or veto, using LOOK and reading
  the event list for critical coordinate values. A program that converts into hundreds of tiny
  Turn events fails, because it cannot be audited. Suggestions to improve this verification
  workflow are welcome.
- **Preserve dimensional intent.** Diameters, lengths and radii keep the precision of the model
  (4 decimals in inch, 3 in mm on this control). They are never re-derived from sampled
  polylines.
- **Use the control's semantics where they exist:** Thread, Drill, Bore and Arc events, and
  tool-offset compensation. This also covers learning how the control's tool table and tool
  attributes should be used, so coordinates are not redefined over and over, and how they line
  up with FreeCAD. See machine-workflow.md.
- **Keep FreeCAD as the source of truth** for geometry and tooling.
- **Tolerance matters.** Once basic operation is confirmed, accuracy work follows.

## Decisions

- **D1. Software versions.** Work from the source in this directory, chosen for being current:
  - FreeCAD: development tree, version.json 27.1.0dev, built with its `pixi` tasks (Python 3.13).
  - TurningAddon: v6.1, and LibLathe: 0.6.1. Both are kept for reference and for parts worth
    reusing (profile extraction, tool library UI). Neither is required by the new design (D3).

  The user will install whatever is chosen on the shop computer. Pull requests to the upstream
  authors may come later, but working software comes first.
- **D2. Local first.** No upstream review cycle for now. Later, refactor into a series of small
  changes likely to be accepted upstream (FreeCAD CAM, TurningAddon, LibLathe).
- **D3. Start the design from scratch.** Abandon the pipeline that emits many small G1 moves and
  then tries to guess which of them were meant to be G2/G3. Geometry stays exact (lines and arcs)
  from the model to the `.CAM` file.
- **D4. Use FreeCAD's existing thread modelling tools** as the source of thread intent: the
  PartDesign Hole thread properties and PartDesign Helix features. Document cases that fall
  outside them for later.
- **D5. Verification at the machine, not editing.** Programs are designed to be read on the
  control: few events, round critical coordinates, and header comments.
- **D6. Gather machine data before designing the emitter in detail.** No more time on the old
  pipeline. The next deliverable is the machine test set.
- **D7. Testing strategy matters.** Recommendations are in testing-strategy.md and will be
  updated as the design firms up.
- **D8. No ProtoTRAK offline software.** PT4OL needs old Windows developer tools, so everything
  that depends on the converter is tested on the machine itself.

## Directory map

- `FreeCAD/`: FreeCAD source tree (version.json says 27.1.0dev). CAM is in
  `FreeCAD/src/Mod/CAM`.
- `TurningAddon/`: dubstar-04's Turning Addon v6.1 (requires FreeCAD 26.3 or later, plus
  LibLathe).
- `downloads/`: copies of external material, each fetched on 2026-12-08:
  - `liblathe-main/`: LibLathe 0.6.1 source from GitHub `dubstar-04/LibLathe`, main branch;
    `liblathe-main.tar.gz` is the archive.
  - `autodesk/prototrak_turning.cps`: Autodesk's "ProtoTRAK Turning" post (vendor field
    "Southwestern Industries", revision 44252, dated 2026-11-24), extracted from
    <https://cam.autodesk.com/posts/post.php?name=prototrak+turning>.
    `prototrak_turning_page.html` is the page it came from.
  - `github/prototrak.cps`: an old (2011) HSMWorks "Generic ProtoTRAK GCD" post, from
    <https://github.com/mtwebster/hsmworks-posts/blob/master/unused/prototrak.cps>.
  - `swi/23576_manual.pdf`: SWI "The ProtoTRAK DXF Converter Operating Manual", P/N 23576,
    version 051420, from
    <https://www.southwesternindustries.com/media/manuals/23576_manual.pdf>.
    `23576_manual.txt` is its text.
- `reference/prototrak_trl_1630sx_manual.txt`: text of the lathe manual. Tables are scrambled
  in the text; check the PDF for those.
- `prototrak_trl_1630_sx_programming_manual.pdf`: SWI document 24494, version 032117. Page
  numbers in these notes are the printed numbers; the PDF page is the printed page plus 4.
- `machine-tests/`: the programs and checklist for the lathe.
- `instructions.md`: the original brief.

## Status

- Round 1: research, audit, analysis.
- Round 2 (this one):
  - folded in the user's decisions;
  - found the Autodesk ProtoTRAK Turning post, which resolves several manual ambiguities;
  - researched `.PT4`, blending, and tool data standards;
  - started the machine test set.

No code has been changed in `FreeCAD/` or `TurningAddon/`.
