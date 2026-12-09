# Machine tests for the ProtoTRAK SLX `.CAM` converter

**Status: DRAFT.** The test list below is proposed. The `.CAM` files will be generated once the
clarifying questions in `../next-steps.md` §1 are answered.

## Purpose

Learn exactly how this control turns `.CAM` G-code into conversational events, and capture
`.PT4` samples. Every result becomes an automated test at the desk (`../testing-strategy.md`), so
the software can be designed without guessing.

## Deliverables in this folder

- `README.md`: this file. Process, safety, test list, and how to report results.
- `CHECKLIST.md` (to be written): a one-page printable run sheet with a tick box and a notes
  line per test.
- `T00_*.CAM` … `T11_*.CAM` (to be written): one small program per question. Each file starts
  with comment lines stating its purpose, setup, what to look at, and what to record. The
  exception is the baseline T00, which has no comments; its instructions are in the checklist.
- `results/` (filled in at and after the session):
  - photos named `T03_events.jpg`, `T03_look.jpg`, and so on;
  - saved `.PT4` files;
  - `notes.md`.

## Safety

All `.CAM` tests are **view-only**: open the file, use LOOK, TOOL PATH and the event list, then
save. Nothing is run in CNC or TRAKing mode unless a test says so explicitly. All coordinates are
kept small and positive in Z, away from the chuck, in case one is ever run in air.

## Process at the control

1. **S1 – survey the control (no files needed).** Photograph:
   - the software version (boot screen or SYS);
   - Service Code 318 (options in black = active);
   - SYS → Options On/Off (Service Code 334);
   - the Open As and Save As format lists;
   - any setting that looks like blending, smoothing or tolerance;
   - Set-Up → Tool Table;
   - Set-Up → REF POSN.
2. **For each `.CAM` test:**
   1. Program In/Out → Open, Open As = CAM (or the matching type), and open the file.
   2. Note any error message word for word.
   3. Program mode: page through the events and photograph each event screen, or the event
      list.
   4. LOOK, then LIST STEP; photograph.
   5. Set-Up → TOOL PATH; photograph.
   6. Program In/Out → Save as `.PT4`, named like the test (for example `T03.PT4`).
3. **P1–P3 `.PT4` capture** (see `../pt4-format.md`):
   - Hand-program a few small event programs with distinctive values, save each as `.PT4`, and
     also in every other Save As format offered.
4. Copy `results/` back here.

## Proposed tests

- **T00 baseline.** Minimal program: units, one rapid, three lines, end, `%`. No comments, no N
  numbers. Does the converter accept the bare minimum?
- **T01 event mapping, comments, N numbers.** A connected chain of G00, G01 and G02/G03 with
  header comments and N numbers. Records:
  - how many events, of which types;
  - whether they are connective;
  - whether comments and N numbers are accepted;
  - whether event numbers are predictable.
- **T02 arc direction.** Quarter arcs, convex and concave on the OD, each written with G02 and
  with G03. Records the ARC event DIRECTION field against the LOOK drawing.
- **T03 I scaling and arc consistency.**
  - The same arc with I as a radius increment and as a diameter increment.
  - Arcs whose centre is deliberately off by 0.0001", 0.001" and 0.01" (radius mismatch).
  - Records which are accepted, and the RADIUS the event shows.
- **T04 compensation.** One contour under G40, G41 and G42. Records the TOOL OFFSET field of
  each event, and the TOOL PATH with a tool of known R.
- **T05 G137.** Straight OD thread with variants:
  - `SI0` / `SI1` / `SI2`;
  - `SP01` vs `SP 01`;
  - XE absolute.

  Records the SIDE, SPRING, X END and computed minor-diameter fields.
- **T06 G138.** As T05 plus XM. Requires the Advanced Features Option.
- **T07 G92.** A multi-pass simple thread, for comparison.
- **T08 drill and bore.** G83 vs G130 → DRILL event (peck mode, count); G85 → BORE event.
- **T09 housekeeping.**
  - G96/G97/G98/G99, and S and F on their own line vs on the move line.
  - `T1 M06` vs `T01 M06`; M00 with a comment.
  - LF vs CR/LF line endings.
  - A file with no `%`.
- **T10 precision.** Coordinates with 4 and with 5 decimals, and a value without a decimal
  point.
- **T11 metric.** T01 and T02 repeated in G21.
- **P1–P3 `.PT4` capture.** Described in `../pt4-format.md`.

## Reporting

Put everything in `results/`. A quick photo of each screen is enough; transcription happens
here. Note anything surprising in `results/notes.md` with the test ID.
