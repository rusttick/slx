# ProtoTRAK SLX `.CAM` format and the conversational model

Sources:

- SWI manual 24494 v032117, sections 5, 7, 8, 10 and 12.12 (printed pp. 29–62, 69–73 and
  104–107). Text is in `reference/prototrak_trl_1630sx_manual.txt`; the G-code table is on PDF
  pages 110–111.
- Autodesk's "ProtoTRAK Turning" post, `downloads/autodesk/prototrak_turning.cps` (§5).
- SWI DXF Converter manual 23576 v051420, `downloads/swi/23576_manual.txt` (§7).

Markers used below:

- **[manual]**: quoted or closely paraphrased from the manual.
- **[autodesk]**: from the Autodesk post.
- **[inferred]**: my reading; needs testing.

## 1. The control's native model: events, not toolpaths

The ProtoTRAK is programmed with *part geometry*. The control computes the tool path itself.
**[manual §7.1, §8]** "By programming events, you tell the ProtoTRAK SLX what geometry you want
to end up with; it figures the tool path for you."

Event types relevant to FreeCAD, with their prompts:

- **POSN (Position):** X (diameter), Z, RPM, continue/pause, tool #. A rapid move.
- **DRILL:** Z rapid, Z end, RPM/SFM, feed, # pecks (variable, fixed or chip-break), tool #.
  X is always 0.
- **BORE:** X (diameter), Z rapid, Z final, speed, feed, tool #. It feeds to Z final, steps
  0.01" toward centre, then rapids out.
- **TURN:** X begin, Z begin, X end, Z end, chamfer/conrad to the next event, tool offset
  (1 = right, 2 = left, 0 = tool centre), speed, feed, tool #. Used for lines, tapers and faces.
- **ARC:** like TURN plus RADIUS (up to 800", given as a radius, not a centre) and DIRECTION
  (1 = CW, 2 = CCW, "looking down from the top").
- **CYCLE:** a header (X/Z begin, # passes or depth, approach X or Z, rough speed, feed and
  tool, finish cut, finish speed, feed and tool) followed by CYCLE TURN / CYCLE ARC events (the
  finished part) and CYCLE POSITION events (the stock outline), closed. The control generates
  roughing and finishing. Each cycle must be monotonic: "all features of the part must be
  entirely visible either in the X axis or Z axis".
- **THREAD (standard):** X begin (major diameter, also for ID threads), Z begin, X end, Z end
  (taper allowed), pitch, # passes or depth of pass, # spring passes, plunge angle (default
  29.5°), side (ID or OD), # starts (1–10), RPM only, tool #. The control computes the minor
  diameter from the pitch. Passes remove equal *volume*.
- **THREAD (custom, Advanced Features Option):** adds X MINOR BEGIN, for Acme, buttress and
  similar forms.
- **REPEAT:** repeats events N times with an X/Z offset (up to 99), or pastes from the clipboard.
- **GROOVE (OD/ID and face):** a parametric groove (X begin, Z1 to Z4, X end, top and bottom
  chamfer/conrad, rough and finish data).
- **TAP (Advanced Features Option):** Z rapid, Z end, pitch, RPM, tool #. Floating holder.

Concepts that matter for translation:

- **X is diameter** everywhere. +X is toward the operator; +Z is away from the chuck. **[§5.1]**
- **Absolute and incremental** values are chosen per entry. **[§5.2]**
- **Tool nose radius compensation is automatic** from the tool table radius and the event's tool
  offset (left/right). "Tool center may be programmed for special circumstances where you wish to
  ignore the effects of tool geometry and radius." **[§5.4, §5.5]**
- **Tool reference point:** tools are set by touching off at the SET X and SET Z tangent lines
  (manual figure on p. 70). This is the "imaginary tip", the same as the addon's **Tip Tangent**
  compensation origin. The run display shows this point (point X0, Z0 of §5.4). **[§10.2, §11.3]**
- **Connective events:** consecutive Turn and Arc events whose end and start coincide, with the
  same tool and offset, are cut continuously. Conrad (a tangent radius) and chamfer can only be
  programmed between connective events. **[§5.6–5.8]**
- **XMOD/ZMOD** per tool for size tweaks. The manual's finish-cut technique uses a Repeat event
  with a second tool number carrying a different MOD. **[§8.11, §10.2]**
- **Tool types 1–13:** RH turn/face, LH turn/face, bore, back bore, drill, cutoff, thread OD,
  thread ID, button, OD groove, ID groove, tapping, face groove. **[p. 70]**
- **Tool change:** single-tool setup rapids home, stops the spindle and prompts. Gang and
  indexer setups need options. **[§10.8, §11.12]**
- **Advanced Features Option** is needed for: CSS, IPR feed, custom thread, tap, gang tooling,
  event comments, spreadsheet edit, clipboard, run-time estimate. Check it with Service Code 318.
  **[§3.1.2]**

## 2. File types

- `.PT4`: native SLX program. Default for Open As and Save As. Its format is **not documented**.
- `.LX2` / `.LX3`: older ProtoTRAK formats, converted automatically on open.
- `.CAM`: G-code that the CAM converter turns into events when the file is opened. "Program
  conversions take place by first translating the file into a neutral run engine, then from
  neutral to the desired file format ... think of conversions as being only one way." **[§12.9]**
- `.gcd`: G-code program file, run without conversion **[inferred]**. Mentioned only in the USB
  note on p. 16.
- DXF/DWG: a paid converter option. It chains geometry into events at the machine. **[§3.1.5]**

## 3. `.CAM` post requirements [manual §12.12.1, pp. 104–105]

- Similar to a Fanuc 6T post.
- No start character is needed. **`%` is required at end of file**; anything after it is ignored.
- Before or on the first move of an operation: tool number, feed rate, spindle speed and tool
  offset.
- End of block is LF or CR/LF; the table says CR+LF. A semicolon is optional.
- Coordinate words: X, Z, I, L, K. ("L" is listed with no further explanation.)
- Ranges: inch −99.9999 to +99.9999; mm −999.99 to "+99.999" (the latter is probably a typo).
- Number format: inch `999.9999`, metric `9999.999`. **A decimal point is mandatory**; `2.` is
  fine.
- Rapids and linear moves may be modal or non-modal. "All information is modal."
- **Arcs: I and K are the centre, incremental from the arc start. R is not allowed.** Whether I
  is in radius or diameter is **not stated**.
- Tools: `T1`–`T99` with `M06`. Combined tool and offset numbers (`T0101`) are not allowed. Tool
  offsets, modifiers and home positions come from the control and are ignored in G-code.
- Feed: G98 (per minute) at 0.1–99.9 ipm or 2.5–2500 mm/min. G99 (per rev) only with the
  Advanced Features Option, at 0.001–0.099 ipr or 0.025–2.5 mm/rev; otherwise the post must
  convert it to per-minute.
- Spindle: G96/G97 only with the Advanced Features Option.
- **X is programmed as diameter.**
- File name: `.CAM` extension, up to 20 alphanumeric characters.

## 4. Convertible codes [manual §12.12.2 table, pp. 106–107]

"G Codes that are not on the list below have no correspondent operation in the ProtoTRAK events
and will be ignored when the program is converted."

- `G00 X Z`: rapid.
- `G01 X Z F`: line; F in ipm.
- `G02` / `G03 X Z I K`: CW / CCW arc. "I & K define the X and Z centerpoints respectively,
  incremental from the starting point of the arc." Examples: `G02 X1. Z2. I0. K2.` and
  `G03 X2. Z0. I2. K0.`
- `G20` (default) / `G21`: inch / metric.
- `G40` (default) / `G41` / `G42`: cutter compensation cancel / left / right.
- `G80`: canned cycle cancel.
- `G83 Z Q R F`: peck drill. Z = final depth, R = rapid position, Q = peck depth.
- `G85 X Z R F`: boring cycle.
- `G92 X Z R F` followed by bare `X` lines: simple threading. Each X is one pass and the last X
  is the minor diameter. R = taper, incremental from the start X diameter. F = pitch. "It is
  recommended to have a G00 command prior to G92 to define starting X and Z." Angle, spring
  passes and starts **cannot** be set; the defaults are 29.5, 1 and 1. They can be edited after
  conversion. "For SLX only."
- `G96` / `G97`: CSS on / off (Advanced Features Option).
- `G98` / `G99`: feed per minute / per revolution (G99 needs the Advanced Features Option).
- Legacy SWI codes:
  - `G130` peck drill:
    - Without Advanced Features: `G130 ZB+0.1000A ZE-1.0000I F5.0 NP04 T05;`
    - With Advanced Features: `G130 ZB+0.1000A ZE-1.0000I NP04 T05 S0600 RV0.004;`
    - Notes say "S or SS can be used". Words: ZB = Z begin, ZE = Z end, F = feed, NP = number of
      pecks, T = tool, SS = surface speed, S = RPM, RV = in/rev. The suffix `A` means absolute
      and `I` means incremental.
  - **`G137` standard threading cycle:**
    `G137 XB+1.0000A ZB+0.0000A XE+1.0000A ZE-2.0000A PI0.1 NP10 SP 01 A29.5 SI1 ST01 S1200 T01;`
    Words: XB/ZB = X/Z begin, XE/ZE = X/Z end, PI = pitch, NP = number of passes, SP = spring
    passes, A = plunge angle, SI = side ("0=inside, 1=outside"), ST = number of starts.
  - **`G138` custom threading cycle:** the same words plus `XM` (X minor begin):
    `G138 XB+1.0000A ZB+0.0000A XM+0.9250A XE+1.0000A ZE-2.0000A PI0.1 NP10 SP 01 A29.5 SI1 ST01 S1200 T01;`
- `M00` (stop, prompts GO), `M02`, `M05`, `M06` (`T1 M06`: home, spindle off, prompt), `M07`,
  `M09`, `M30`.

Not in the table: G18, G33, G76, G71/G72 (rough cycles), G84 (tap), G50 (max RPM), M03/M04,
comments, N line numbers, T0101-style words, R-format arcs. Codes not in the table are
"ignored". Comments and N numbers are probably tolerated, since the Autodesk post emits them
(§5). So there is **no `.CAM`
route to CYCLE, GROOVE, TAP or REPEAT events**, and none to a CSS maximum-RPM clamp.


## 5. What Autodesk's "ProtoTRAK Turning" post emits [autodesk]

`downloads/autodesk/prototrak_turning.cps`: revision 44252, dated 2026-11-24, vendor field
"Southwestern Industries", `extension = "cam"`. Autodesk maintains it in its post library, so it
reflects many users' experience with real `.cam` files. It is not an SWI specification, and
nothing guarantees each feature was tested on an SLX.

- **Diameter X.** `xFormat` uses `scale:2`, made negative for a FRONT tool post. Fusion's lathe
  frame has the front post at −X, so output diameters are positive toward the operator.
- **Arcs.**
  - `iFormat` uses `scale:1`, so **I is incremental radius** (not diameter). Its sign follows X.
  - K is unscaled.
  - Arcs are limited to the ZX plane, at most 180° per block, with radius 0.01–1000 mm; R
    format is optional and off by default.
  - `isReversed()` swaps G02/G03 for a FRONT post, because mirroring X reverses the sense.
  - A `reverseArcDirection` property exists to flip this again, which suggests some machines
    or setups needed it. Still test it (machine test CT03).
- **Compensation.** G41/G42 are written with the motion block, and swapped when `isReversed()`.
  The header writes `G98 G40`.
- **Numbers.** 4 decimals in inch, 3 in mm, with a decimal point always. Feed uses 4/5 decimals.
  `minimumChordLength` is 0.25 mm.
- **Comments.** `(UPPERCASE TEXT)`, filtered to the characters ` A-Z 0-9 . , = _ -`; parentheses
  are stripped from the text. Comments are written in the header, per operation, and at tool
  changes. So the converter probably tolerates comments; test CT00–CT02 confirms it.
- **Sequence numbers.** `N` numbers on every block by default (start 10, increment 1).
- **Program name.** Must be an integer (`programNameIsInteger`); it is written as a comment.
- **Header.** `(program comment)`, then `G98 G40`, then `G20` or `G21`.
- **Tool change** (manual tool post):
  `M00 (CHANGE TO T1 ON FRONT TOOL POST)`, then `T01 M06`, then the tool comment.
- **Spindle.**
  - `G96 S<sfm|smm> M03|M04` or `G97 S<rpm> M03|M04`.
  - There is no G50 max-RPM word; a `maximumSpindleSpeed` property only clamps RPM computed
    for CSS at the start.
  - M03/M04 are not in the convertible list; presumably they are ignored.
- **Feed mode.** G98/G99 per operation.
- **Drilling.** `G83 X Z R Q F` (deep drilling) and `G85 X Z R F` (boring). Other cycles are
  expanded into moves.
- **Threading.** A `threadCycleType` property chooses one of:
  - `G92 X Z [R] F<pitch>` per pass (the default);
  - **`G138`**, one block:
    `G138 XB<dia>A ZB<z>A XM<dia>A XE<dia>A ZE<z>A PI<pitch> NP<nn> SP<nn> A<angle> SI<0|1>
    ST<nn> S<rpm> T<nn>`:
    - XB/XM/XE are **diameters with an `A` suffix**; ZB/ZE also carry `A`.
    - **`SI1` = external, `SI0` = internal.**
    - NP, SP and ST are zero-padded to 2 digits with **no space** (`SP01`).
    - A has 3 decimals (`A29.500`).
    - XM = start diameter − 2 × thread depth (external).
    - NP is Fusion's number of step-downs; SP is its "null pass" count.
  - **G76** in Fanuc two-parameter form. G76 is *not* in the SLX manual's convertible list.
  - **G137 is not offered.** Only G138 (custom), which needs the Advanced Features Option.
- **End of program.** `M09`, `M30`, `%`.

## 6. Contradictions and gaps, with current status

1. **Thread SIDE encoding.**
   - The table says `SI` 0 = inside, 1 = outside.
   - The event prompts say 1 = ID, 2 = OD; the sample program says "Side 1 for inside".
   - The Autodesk post uses `SI1` external, `SI0` internal, agreeing with the table.

   *Likely resolved in favour of the table*; confirm with CT06.
2. **`SP 01` spacing.** The Autodesk post writes `SP01`. *Likely a manual typo*; confirm with CT06.
3. **XE absolute vs incremental.** The Autodesk post writes XE as an absolute diameter with
   `A`. *Use absolute.* Whether incremental (`I` suffix) works is untested, and not needed.
4. **I scaling.** The Autodesk post uses radius. *Likely radius*; confirm with CT04. An earlier
   unverified forum snippet ([Autodesk forum][af1]) claimed diameter; the post contradicts it.
5. **G02/G03 direction.** The manual's ARC event says CW/CCW "looking down from the top". With +X
   toward the operator and +Z right, the right-handed +Y points down, so ISO G02 (CW seen from
   +Y) looks CCW from above. The Autodesk post reverses for front posts and offers a toggle.
   *Unresolved until CT03.*
6. **Compensation mapping.** How G41/G42/G40 map to the event tool offset (right/left/centre),
   and whether tool-table R is applied under G40, is undocumented. An unverified forum snippet
   ([Autodesk forum][af2]) reports a part on size only after setting R = 0. *Unresolved until
   CT05.*
7. **Feed limits.** §5.10 says 0.1–100 ipm, the event prompts say 0.1–250 ipm, and the G98 note
   says 0.1–99.9 ipm. Keep within 0.1–99.9 ipm until tested.
8. **Section numbering** "13.12.2" inside 12.12: cosmetic.
9. **G92 vs G137/G138.** G92 cannot carry angle, spring passes or starts. G137 is undocumented
   by the Autodesk post. G138 needs the Advanced Features Option. Test all three (T05–T07).
10. **S vs SS** in G130: RPM vs surface speed. Threads are RPM only.
11. **Comments, N numbers, `;`:** not in the manual; the Autodesk post uses comments and N
    numbers. *Likely fine*; CT00–CT02 confirm.
12. **What G00/G01/G02 become.** Presumably POSN, TURN and ARC events, connective where endpoints
    coincide. *Unresolved until CT01.*
13. **Arc consistency tolerance.** How far the start and end radii about the I/K centre may
    disagree after rounding before the control rejects or alters the arc. Undocumented; CT04 probes
    it.

[af1]: https://forums.autodesk.com/t5/fusion-manufacture/prototrak-turn-lathe-post-processor/m-p/6656830
[af2]: https://forums.autodesk.com/t5/fusion-360-manufacture/miscommunication-from-post-processor-to-lathe-controller/td-p/11520939

The forum pages refuse automated fetching (HTTP 403); those two claims come from search-engine
summaries only.

## 7. Blending and transitions between turning events

The user recalled "some concept of configurable blending or transitioning between turning
events", and later confirmed that **Conrad** is what they had in mind. What the available
documents show:

- **No blending, look-ahead, smoothing or corner-tolerance setting** appears in the SLX lathe
  manual. A search of the text for blend, smooth, transition, look ahead, accel, corner and
  tolerance found none. No web source mentions one for the SLX lathe.
- **Connective events [manual §5.6].** Consecutive TURN/ARC events whose end and start points
  coincide, with the same tool number and tool offset, are cut as one continuous motion. This is
  the control's notion of "transition": with compensation active, it computes the offset path
  through the shared corner. Non-connective events get a rapid in between.
- **Conrad [§5.7].** A tangent radius *inserted* between two connective events, as an attribute
  of the first event. Rules from the manual:
  - It is ignored on inside corners when smaller than the tool radius.
  - It must be smaller than either adjacent line length plus the nose radius.
- **Chamfer [§5.8].** A chamfer inserted between two connective events, also an attribute of the
  first event.
- **DXF converter gap tolerance [DXF manual §4.4].** The default is 0.005" / 0.15 mm. It
  "automatically stretch[es] lines an amount that is within the tolerance in order to make them
  connect". Splines and polylines "will cause the converter to break these entities down into
  lines and arcs". It is a geometry-repair tolerance, not motion blending, and it can shift
  geometry: "It is possible to slightly shift geometry when gaps are closed."

Assessment for this project:

- Because of D3 (exact lines and arcs end to end), there is nothing to blend and no polyline to
  smooth. No blending feature should be used to repair geometry.
- **Connectivity does matter.** After rounding to 4 or 3 decimals, consecutive events must share
  *identical* endpoint coordinates. Arcs must stay consistent with their I/K centre. Otherwise the
  control may treat the events as non-connective (an inserted rapid, broken compensation) or
  reject the arc. The emitter must round the vertex chain once, then derive arc centres from the
  rounded endpoints. CT01/CT04 measure the control's behaviour.
- **Conrad and chamfer** would let a model fillet or chamfer appear as an attribute instead of an
  extra event. That makes programs shorter and easier to audit. But no `.CAM` code is documented
  for them, so they are reachable only through `.PT4` generation. Ignore them for `.CAM`;
  revisit them if `.PT4` becomes feasible.
- **Unknown machine settings.** Check at the control whether anything like this exists in SYS →
  Options On/Off (Service Code 334), the Service Code list, or the Set-Up mode screens. The
  machine-tests checklist asks for photos of those screens.

## 8. Implications for translation

- A `.CAM` file can produce these events: POSN, TURN, ARC, DRILL (G83/G130), BORE (G85), THREAD
  (G92/G137/G138), and tool-offset state (G41/G42, mapping pending T04).
- The control is a geometry-plus-compensation machine. Sending finished-part geometry with
  G41/G42, and letting the control apply nose radius compensation, gives the fewest events and
  the most readable program. The alternative is a pre-compensated path with G40, which needs
  tool-table R neutralised.
- One G01/G02 becomes one event [inferred]. Programs must therefore be built from exact geometry,
  never from chords.
- Roughing cannot become a CYCLE event through `.CAM`. It must be explicit passes, or programmed
  at the machine, or produced by `.PT4` generation. See design-space.md.
- Output resolution (0.0001" on diameter, 0.00127 mm on radius) is finer than anything the
  geometry will lose if the emitter works in double precision from exact geometry.
