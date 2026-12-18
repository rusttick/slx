# The ProtoTRAK SLX event model and the `.CAM` format

Sources: SWI manual 24494 (sections 5, 7, 8, 10, 12.12; text in
`downloads/prototrak_trl_1630sx_manual.txt`), Autodesk's "ProtoTRAK Turning" post
(`downloads/autodesk/prototrak_turning.cps`), and machine session 1
(`machine-tests/results/round1/`, `round2/`, `round3/`). Unconfirmed items are marked *(untested)*.

## 1. Events

The control is programmed with part geometry; it computes the tool path. Event types:

- **POSITION:** rapid to X, Z. RPM, continue/pause, tool.
- **TURN:** line from X/Z begin to X/Z end; chamfer or Conrad to the next event; tool offset
  (0 centre, 1 right, 2 left, "looking along the direction of tool motion"); speed; feed; tool.
- **ARC:** like TURN plus radius (no centre) and direction (1 CW, 2 CCW, seen from above).
- **CYCLE:** header plus CYCLE TURN/ARC (finished part) and CYCLE POSITION (stock) events; the
  control roughs and finishes. Must be monotonic in X or Z.
- **THREAD:** standard (minor diameter computed from pitch) or custom (X minor given). Taper,
  OD/ID, 1–10 starts, passes of equal volume, spring passes, plunge angle (default 29.5°). RPM
  only.
- **DRILL** (pecks: variable, fixed or chip-break), **BORE**, **GROOVE**, **TAP**, **REPEAT**.

Rules that matter for translation:

- X is a diameter. +X toward the operator, +Z away from the chuck.
- Nose-radius compensation is the control's, from the tool table radius and the event's tool
  offset.
- **Connective events:** TURN/ARC events whose end and begin coincide, with the same tool and
  offset, are cut as one motion. Conrad and chamfer exist only between connective events, as an
  attribute of the first one. Endpoints must therefore be identical after rounding.
- Advanced Features (active on this machine) adds CSS, feed per rev, custom thread, tap, event
  comments, spreadsheet edit and Verify Part.
- No blending or corner-tolerance setting exists. Service code 129 "arc accuracy" is the
  maximum arc following error, 0.0001–0.01 in (0 = off). This machine: 0.005014 in.

## 2. File types

- `.PT4`: native event program, plain text (pt4-format.md).
- `.CAM`: G-code converted into events when opened. One-way.
- `.LX2`, `.DXF` (converter option, installed): also open.

## 3. `.CAM`: what is known

Confirmed at the machine:

- **G00 before a G01 makes no event**: it becomes the TURN's begin point. A G00 not followed by
  a feed becomes a POSITION. M30, `%`, G20, T M06 and S make no event.
- **G01 → TURN, G02 → ARC dir 1, G03 → ARC dir 2.** On this lathe a convex OD corner, cut
  from the face toward the chuck, is **G02**; a concave fillet is **G03**.
- **I is a radius increment** (incremental from the arc start, like K).
- **G40 → CENTER, G41 → LEFT, G42 → RIGHT.** An OD cut toward the chuck, tool outside, is
  **G41**. RIGHT and LEFT each move the tool by R from the CENTER position.
- **Under G40 the centre of the nose follows the programmed path.** The control still uses R: with
  R 0.25 the DRO, which shows the tip, read 0.25 deeper in X and in Z than with R 0 (air run). The events and
  LOOK show the programmed numbers.
- **G41 and G42 cut the programmed size**: a diameter, a face, 45 and 30 degree tapers (round 4, metal), arcs
  both ways (round 5, metal).
- **A POSITION event has no tool offset** (manual 8.1; no such field in CT03AIN.PT4), so a rapid needs no G40
  before it, and one G41 holds for all the passes after it (round 5, metal).
- **M00** stops and asks for GO, showing 15 characters of the comment in its block.
- **Shortest segment:** 0.0003 in ran under G41 round outside corners with R 0.0313. 0.0002 in fails with any
  R > 0 ("Warning 5664 … Mill to mill tool compensation failed"). Keep segments ≥ 0.0005 in.
- **Comments:** each event's comment field shows the block's N number (`N0` without one), then
  the comment text, cut to 9 characters in all (`N70 FACE `). Comments not on a motion block
  are not shown. So N numbers tie each event to its line in the file; the text itself is
  barely visible.
- **G96 S400 → SURFACE SPEED 400; G99 F0.005 → FEED PER REV 0.0050.** F is in/min under G98.
- **G137** `XB+1.0000A ZB+0.2500A XE+1.0000A ZE-1.0000A PI0.1250 NP08 SP01 A29.500 SI1 ST01
  S0300 T12` → THREAD, side OUTSIDE (SI1 = outside), pitch 0.125, 1 start.
- **G138** with `XM` → custom THREAD with that X MINOR, also with an N number. SI0 → INSIDE: passes
  go from XM out to XB and the tool pulls out toward the axis. Outside, a 3/4-20 came out to size, and where it stops in
  plain bar it fades out with no ring (round 5, metal). `NP` is 1–99 by the manual (8.7); 4 and 8 have been seen to run.
- **A G00 after a thread makes no event** when it goes back to where the G00 before the thread went.
- **Repeated coordinates may be left out** of G00 and G01 blocks, also beside G41 and G42, and so may a repeated
  G00 or G01.
- **Line ends:** carriage return and line feed, or a line feed alone.
- A negative X, and an arc whose I and K are rounded, open. 155 lines (125 events) open at once.
- **G21 switches the control to mm** (status line and DRO) and converts correctly. G20/G21
  must always be written.
- Accepted without error: lower-case comments, comments before `%`, a leading `%`, `O`
  numbers, G80.

From the manual and the Autodesk post, *(untested)*:

- Decimal point mandatory. 4 decimals inch, 3 mm. `%` ends the file.
- T1–T99 with M06; no T0101. Offsets, modifiers and home come from the control.
- Feed limits: 0.1–99.9 in/min; 0.001–0.099 in/rev.
- G83 peck drill, G85 bore, G92 simple thread (one X per pass; angle, spring and starts fixed).
- G130 legacy peck drill: `G130 ZB+0.1000A ZE-1.0000I NP04 T05 S0600 RV0.004`.
- How far a thread pass pulls out: the manual says 0.050 in. Measured from the pass, that does not
  clear a thread deeper than 0.050.
- Everything else is ignored, including G50 (max RPM). No `.CAM` route to CYCLE, GROOVE, TAP,
  REPEAT, Conrad or chamfer.

## 4. What `.CAM` costs (compared with writing `.PT4`)

The output is `.CAM` (D11): it is G-code like the rest of the shop's machines, documented by
SWI, and readable by any G-code viewer. What that gives up:

- **CYCLE roughing.** Roughing arrives as explicit passes: many events. It goes in its own file,
  so the finishing program stays short to audit. The control can't re-plan roughing at the
  machine, which isn't wanted anyway.
- **GROOVE.** Grooves arrive as plunges and finish passes: several events per groove, no single
  editable groove.
- **TAP.** No convertible tapping code (G84 is not on the list). Tapping is programmed at the
  control or done by hand.
- **REPEAT.** Repeated features arrive written out in full.
- **Conrad and chamfer.** Fillets and chamfers arrive as their own ARC and TURN events: one more
  event each, same geometry.
- **Max RPM.** G50 is ignored, so under CSS the RPM cap must be set at the control. The header
  comment says so, and the operator must do it.
- **Home position.** Not settable from the file. Header comment.

Not lost: arcs, threads (G137/G138), drilling (G83/G130), boring (G85), CSS and feed per rev,
tool numbers and the control's nose-radius compensation. Event comments show
only 9 characters. Precision is the same
(0.0001 in; 0.001 mm). Neither format carries tool data.
