# Coordinates, tools and verification on the ProtoTRAK

Sources: manual §5.9, §6.10, §10.2–10.8, §11.2. Shop procedure for the tool table:
tool-library-procedure.md.

## 1. The control's model

- **One absolute reference (ABS 0)**, set in DRO mode by calling a tool number, touching a known
  surface and ABS SET. No work coordinate systems. X zero is the spindle centreline (needed for
  CSS); Z zero is any face. All references are lost at power-off.
- **Tool table** (SET UP, TOOL SET UP), tools 1–99: type 1–13, X and Z offsets, nose radius R,
  XMOD and ZMOD. The offsets are **relative between tools**: every tool must be set against the
  same ABS reference. Tool data is not saved with programs; SAVE TOOLS keeps it over power-off.
- **Re-zeroing:** once tools are set, ABS SET with any one set tool moves the reference for all.
- **Home (REF POSN)** is measured from ABS 0, so it moves with it. Soft limits live there too.
- **Max RPM** is set at the control and caps CSS; no file word sets it.

## 2. Adding or resetting a tool

The proposed steps are right. Manual §10.2.2:

1. Load a tool that is already set. In DRO mode call **its** number.
2. Touch (or test-cut and measure) a known diameter: X, ABS SET. Touch a face: Z, ABS SET.
   This makes the current reference correct for the existing tools.
3. Load the new tool. In SET UP, TOOL SET UP, set it: X on a measured diameter, Z on the same
   face as step 2. Do not ABS SET in DRO between steps 2 and 3.
4. SAVE TOOLS.

Skipping steps 1–2 puts the new tool out of step with the others whenever the reference has
changed since they were set: after power-up, or after anyone set ABS with a different tool
called. That can't be seen on the screen, so always do steps 1–2. The opposite mistake is
worse: ABS SET in DRO with the *new* (unset) tool number moves the reference for every tool.

## 3. Lining FreeCAD up

1. **Program zero = ABS 0:** X0 on the spindle axis, Z0 at the face the operator will touch.
   +X toward the operator, +Z away from the chuck.
2. **Tool numbers are a contract.** FreeCAD writes only `Tn M06`. The user keeps the lathe's
   tool table (type, R) in step with FreeCAD's tools; the header lists the R each tool needs.
3. **Nose compensation happens once.** Finishing: part geometry with G41/G42, and the control
   applies R. Roughing: FreeCAD's tip-tangent path with G40, and the control applies nothing.
   Which code is "outside" on an OD, and whether G40 really ignores R: test C3.
4. **Header comments** state every setting the program assumes: units, ABS 0 and how to set it,
   home, max RPM, tool list, stock.

## 4. Verification (audit, then run or veto)

- Few events, one per model edge, so event numbers are predictable and the list can be checked
  against a printed setup sheet (XZ drawing with event numbers plus an event table).
- Critical diameters and shoulders come straight from model dimensions and read like the
  drawing.
- LOOK, TOOL PATH and VERIFY PART with the stock defined. Single-step the first run.
- First article: set Z zero with extra clearance and run in air with feed override.
