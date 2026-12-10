# The ProtoTRAK SLX event model and the `.CAM` format

Sources: SWI manual 24494 (sections 5, 7, 8, 10, 12.12; text in
`downloads/prototrak_trl_1630sx_manual.txt`), Autodesk's "ProtoTRAK Turning" post
(`downloads/autodesk/prototrak_turning.cps`), and machine session 1
(`machine-tests/results/round1/`). Unconfirmed items are marked *(untested)*.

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
- No blending or corner-tolerance setting exists in the manual. Service code 129 "arc accuracy"
  exists; its meaning is not yet known.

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
- With no G41/G42 the tool offset is 0 (centre). F is in/min under the default G98.
- Accepted without error: comments (also lower case, also before `%`), a leading `%`, `O`
  numbers, G80, G96, G99.
- Comments appear as event comments prefixed with `N` and the block number (`N0` without N
  numbers) *(probable)*.

From the manual and the Autodesk post, *(untested)*:

- Decimal point mandatory. 4 decimals inch, 3 mm. `%` ends the file.
- T1–T99 with M06; no T0101. Offsets, modifiers and home come from the control.
- G98 feed per min (0.1–99.9 in/min); G99 per rev (0.001–0.099 in/rev). G96/G97 CSS.
- G83 peck drill, G85 bore, G92 simple thread (one X per pass; angle, spring and starts fixed).
- G130 legacy peck drill: `G130 ZB+0.1000A ZE-1.0000I NP04 T05 S0600 RV0.004`.
- G137 standard thread:
  `G137 XB+1.0000A ZB+0.2500A XE+1.0000A ZE-1.0000A PI0.1250 NP08 SP01 A29.500 SI1 ST01 S0300 T12`
  (SI1 outside, SI0 inside per the table and the Autodesk post; the event prompt says 1 ID,
  2 OD). G138 custom thread adds `XM` (minor diameter). Machine test C4.
- G41/G42 → tool offset, and whether R is ignored under G40: test C1.
- Shortest accepted segment: test C3. Metric file in inch mode: test C5.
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
tool numbers, the control's nose-radius compensation, and event comments. Precision is the same
(0.0001 in; 0.001 mm). Neither format carries tool data.
