# Plan: a second machine, Fanuc 6T

Goal: the TurningAddon fork posts the same job for the ProtoTRAK SLX or for a lathe with a
Fanuc 6T control, chosen by the job's machine, with no setting of one leaking into the other.

## 1. Source

- SLX manual 12.12: "The ProtoTRAK uses a post-processor that is very similar to the Fanuc 6T",
  then its list of "modifications to a Fanuc 6 post-processor".
- **FANUC SYSTEM 6T-MODEL B Operator's Manual, B-54024E/01 (1983)**, 406 pages, in
  `downloads/fanuc-6t/` (not in git):
  - `B-54024E-01_fanuc_6t_model_b_operators_manual.pdf`: the scan, from
    `https://fanuc6.ru/index.php?page=dl_cnc_main`.
  - `fanuc_6t_ocr.pdf`: the same with a text layer. `fanuc_6t_model_b_operators_manual.txt`: the
    text alone, one form feed per page. OCR is rough in tables; figures need the PDF.
- Page numbers below are the manual's printed ones (PDF page minus 8).

## 2. What the 6T manual says

| Topic | Fanuc 6T-B | ProtoTRAK SLX `.CAM` |
|---|---|---|
| File | `%`, then `O` number 1–9999, blocks, `M30`, `%` (2.6, p. 30) | no start, `%` at the end |
| Block end | LF in ISO code, CR in EIA (2.1) | CR LF |
| Numbers | inch 4 decimals, mm 3; decimal point on X Z U W I K R E F only (2.3, 2.4) | same decimals |
| X | diameter; I, K, R and cycle depths are radius values (3.8, p. 40) | same |
| Tool call | `T0101`: tool and offset number in one word; offset 00 cancels (6.1.2) | `T1 M06` |
| Zero | `G50 X Z`, or set at the machine (5.10) | set at the control |
| Arcs | I, K from start to centre, or R up to 180°; I and K can give a full circle (5.5) | I, K only; 120° kept |
| Arc sense | convex OD corner toward the chuck is **G03** (5.5 figure, p. 55) | **G02** (round 1) |
| Compensation side | OD cut toward the chuck, tool at +X, is **G42** (6.3.4, p. 92–93) | **G41** (round 2) |
| Programmed point | the imaginary tool nose, number 1–8 in the offset table; 0 or 9 is the nose centre (6.3.1–6.3.2) | nose centre under G40 (round 3 D1) |
| Offset table | per offset: X, Z, nose radius, imaginary nose number (6.3.3) | number, type, radius |
| Feed | G98 per minute, G99 per revolution; inch 0.01 in/min, 0.0001 in/rev (2.3) | same codes; 0.1 in/min |
| Speed | G96 S surface speed, G97 S RPM; `G50 S` clamps the RPM (8.2) | same codes; G50 ignored |
| Thread | G32 one pass; G92 one pass with return; G76 the whole thread (5.7, 7.1.2, 7.2.7) | G137, G138 |
| Thread end | **chamfered**: the groove "gradually becomes shallower", 0.1 to 3.1 leads long by parameter (p. 140) | straight pull-out |
| Cycles | G71–G73 roughing (memory mode only, 7.2.8), G74 peck drill, G75 groove | none convert |

Notes:

- **Both senses are mirrored.** The 6T defines G02/G03 and G41/G42 in coordinates; the SLX
  defines them as the operator sees them from above a front tool post. One setting covers both.
- **Imaginary nose numbers** (p. 90–91), seen from the nose centre with X up and Z right:
  1 = +X +Z, 2 = +X −Z, 3 = −X −Z, 4 = −X +Z, 5 = +Z, 6 = +X, 7 = −Z, 8 = −X. An OD tool cutting
  toward the chuck is 3; a boring bar is 2.
- **G76** is `G76 X Z I K D F A` (p. 156): X the minor diameter, K the thread height and D the
  first depth as radius values, F the lead, A the tool angle from 80, 60, 55, 30, 29, 0. D takes
  no decimal point. Pass n is at depth D·√n. The finishing allowance, the shallowest cut and the
  chamfer length are parameters (settings 066, 068, 064). No word for spring passes or starts.
- **Thread chamfering** is what the shouldered thread needs: no relief, no ring. In G92 it is
  switched on by a signal from the machine, usually an M code the builder chose (p. 144).
- **Options.** Nose compensation, G70–G76, G90–G94, G96 and inch/metric switching are options
  on a 6T (G code table, p. 45–46). A given lathe may lack any of them.

## 3. What conflicts today

1. Turn Finish stores `G41` in the operation. Posted for a 6T it is the wrong side.
2. `protolathe/machine.py` has one profile, `SLX`. It is the writer's default and the Thread
   operation's run-out check imports it.
3. `protolathe/cam.py` writes the SLX layout only.
4. The post refuses a roughing path unless the tool is Tip centre. Right for the SLX; a 6T
   programs the imaginary nose.
5. Tests load one machine by name.

Nothing else is machine-specific: section, contour, offset, reach check, Rough, Profile, speed
and feed. FreeCAD finds each post through the job's machine definition, so two `.fcm` files with
two posts do not collide. FreeCAD's own `fanuc` post is for mills; the new one is `fanuc6t`.

## 4. Design

- **A machine is a profile plus a writer, chosen by the post.** Operations store geometry and
  intent; every G-code decision is made at posting.
- **Profiles.** `SLX` and `FANUC_6T` in `protolathe/machine.py`, found by post name. New settings,
  each with its source:
  - `seen_from_above`: SLX true, 6T false. Decides G02/G03 and G41/G42 together. Replaces
    `g02_is_clockwise`.
  - `programmed_point`: `nose centre` (SLX) or `imaginary nose` (6T).
  - `control_compensates`: true for both; false for a 6T without the option.
  - `tool_call`: `T{n} M06` (SLX), `T{n:02}{n:02}` (6T; one digit of offset by parameter T2D).
  - `maximum_arc_degrees`, `minimum_segment`: none for the 6T.
  - `thread_end`: `pull-out` (SLX) or `chamfer` with its length in leads (6T).
- **Finish** stores the side as `left` or `right` of the travel in the fork's own frame. Stored
  programs of version 1 (`G41`) read as `left`.
- **Roughing on a 6T.** The path is the nose centre, as now. The post shifts it by the nose
  radius toward the imaginary nose, so one Tip centre ToolBit serves both machines. The nose
  number comes from which way the insert points, and is printed in the header:
  `T0101 R0.0313 NOSE 3 G42 OD`.
- **Without the compensation option** Finish is posted as the nose-centre contour, shifted the
  same way. `offset.py` keeps arcs as arcs.
- **Threads on a 6T.** One G76: X from the operation's minor diameter, K from major and minor,
  D = (K − allowance) / √passes, A60 for a plunge angle near 30°, A0 for 0. The chamfer M code
  goes in the block before. Starts over 1 and spring passes are refused until a real control
  shows how it wants them.
- **Ends In Material** asks the profile how the thread ends. With `chamfer` the check keeps the
  pull-out rule, which needs more room and is therefore safe.
- **6T file layout.**

  ```
  %
  O0001 (C2 PROFILE)
  (INCH. T0101 R0.0313 NOSE 3 G42 OD)
  G20
  G50 S2500
  T0101
  G96 S400 M03
  G99
  G00 X-0.0787 Z0.1575
  G00 Z0.0000
  G42 G01 X0.0000 F0.0040
  G01 X0.6000
  G03 X1.0000 Z-0.2000 K-0.2000
  ...
  G40 G00 X1.8303 Z-1.2000
  T0100
  M30
  %
  ```

  Modal words left out or repeated, block numbers, the program number, the move to the
  tool-change position and the spindle M code are settings.

## 5. Steps

Each is one commit-sized step in the fork, with its checks. Steps 1 and 2 change no output.

1. **Machine facts leave the operations.** Neutral side in Finish; profile looked up by post
   name; no `SLX` defaults; the Thread check takes its profile from the job's machine.
   *Check:* every golden file unchanged; a version 1 Finish still posts.
2. **Shared post code.** The FreeCAD side of the post (operations to `Finish`, `Passes`,
   `Thread`; speed and feed; refusals) moves to `PathTurnScripts/PathTurnPost.py`; the SLX post
   becomes a subclass naming its profile and writer. Number formats, thinning, fed approach and
   arc preparation become shared by writers. *Check:* golden files unchanged.
3. **6T profile and writer**, Finish and Passes. *Check:* desk golden files for `c2` finish and
   rough; a reader model of the 6T (step 6) agrees with the operation's own path.
4. **6T post and machine definition.** `posts/fanuc6t_post.py`, `machines/Fanuc_6T_lathe.fcm`
   (generic travels and spindle, to be edited per lathe), INSTALL.md step 5 for either machine.
   *Check:* one job, never recomputed, posts through both machines to both golden sets.
5. **Threads.** G76, the chamfer M code, Ends In Material by profile. *Check:* golden files for
   `thread_od` and `thread_shoulder`.
6. **6T reader model** for tests, written from the manual alone as `converter.py` was from the
   lathe: arc sense, compensation side, imaginary nose, G76 passes. It turns a posted file back
   into a nose-centre path to compare with what FreeCAD shows.
7. **Docs.** A short `FANUC6T.md` in the fork beside `SLX.md`; NOTES.md here.

Later: G74 drilling, G75 grooves, G71 roughing in place of written-out passes.

## 6. What only a real lathe settles

No 6T has run a file. Until one does, the reader model is the only check, and it shares my
reading of the manual. Per lathe, from its builder's manual or its screen:

- Which options it has: nose compensation, G76, G96, inch input.
- T word: two digits of offset or one; turret positions.
- The thread-chamfer M code, and whether G76 needs it as G92 does.
- Parameters 064 (chamfer length), 066 (finishing allowance), 068 (shallowest cut).
- Where the turret goes for a tool change, and M03 or M04 for a right-hand tool.
- How programs get in: tape, RS-232 or a later add-on; file name and line ends follow from it.
- Rear turret or front tool post. The fork's Front post covers both: the geometry is the same.

## 7. Open decisions

- Is there a lathe behind this, or is the 6T file a neutral format for other software?
- Imaginary nose as the programmed point (proposed), or nose centre with number 0?
- Program number: fixed, or asked at posting?
