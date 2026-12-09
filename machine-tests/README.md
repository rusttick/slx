# Machine tests for the ProtoTRAK SLX `.CAM` converter

## Purpose

Learn exactly how this control turns `.CAM` G-code into conversational events, and capture
`.PT4` samples. Every result becomes an automated test at the desk (`../testing-strategy.md`), so
the software can be designed without guessing.

## Deliverables

- `generate.py`: the single source for everything below. Edit it, then run
  `python3 machine-tests/generate.py`. Never edit the generated files by hand.
- `cam/*.CAM`: 81 programs, inch (`…IN.CAM`) and metric (`…MM.CAM`) versions of each test.
  - The comment tests CT02A–D are inch only, because comments don't depend on units.
  - Each file except CT00A/B starts with comment lines giving its purpose, setup and what to
    record. Those comments use only the characters the Autodesk ProtoTRAK post allows (A–Z, 0–9,
    space, `. , = _ -`).
  - CT00A/B have no comments on purpose: they establish that the bare format opens.
- `CHECKLIST.md`: the printable run sheet:
  - **S**: survey the control, including a definitive check of which options are active;
  - **T**: set up test tools T10–T15;
  - **P**: the standard per-file procedure;
  - one section per test, with blanks to fill in;
  - **R**: the one OPTIONAL RUN;
  - **PT**: hand-programmed `.PT4` captures;
  - **Z**: restore the control afterwards.
- `LISTINGS.md`: every program line by line, for reading beside the control.
- `results/`: put photos, the saved `PTTESTS\OUT` files and any notes here after the session.

## Process

1. At home: copy `cam/` to the USB stick root as `PTTESTS`, create `PTTESTS\OUT`, and print
   `CHECKLIST.md` and `LISTINGS.md`.
2. At the control, follow `CHECKLIST.md` in order:
   1. S, then T;
   2. every test in INCH;
   3. every test in MM;
   4. CT12, then PT, then Z.
3. Back home: copy `PTTESTS\OUT` and the photos into `results/`. Transcription and conclusions
   happen here, then feed into the docs and the converter-model tests.

## Safety

Everything is view-only: open, preview, LOOK, TOOL PATH, save. No test needs the spindle, a
part, or any CNC or TRAKing motion. The only motion in the whole checklist is section R
(OPTIONAL RUN, an air run to see comments on the run screen). It is marked as such and is never
required.

## Test index

- **CT00 baseline:** bare minimum (A) and Autodesk-style preamble (B).
- **CT01 event mapping:** which events G00, G01, G02 and G03 become; N numbers; header comments;
  predicted event list.
- **CT02 comments:** where comments appear, which event they attach to, visible length
  (50- and 120-character rulers), and which characters survive. Also semicolon comments, nested
  parentheses and empty comments.
- **CT03 arc direction:** the same arcs written with ISO codes (A) and with the codes swapped (B).
- **CT04 arc I scaling and centre tolerance:** I as radius (A) or diameter (B), and centre errors
  of 0.0001/0.001/0.01 in (C–E).
- **CT05 compensation:** G40, G41, G42 with T10 (R 1/32"), and G40 with T11 (R 0).
- **CT06 G137:**
  - A: manual literal;
  - B: Autodesk style;
  - C, D: SI0 and SI2;
  - E: incremental XE;
  - F: two starts;
  - G: taper;
  - H: cutting toward +Z.
- **CT07 G138:** outside and inside (Advanced Features).
- **CT08 G92:** a pass-by-pass thread.
- **CT09 drill and bore:** G83 with and without X, G130 in both forms, G85.
- **CT10 housekeeping:**
  - A: S and F on their own lines;
  - B: two tools and M00;
  - C: LF line endings;
  - D: no `%`;
  - E: modal words;
  - F: G96/G99.
- **CT11 precision:** one decimal too many; no decimal point.
- **CT12 units:** a file's units differing from the control's mode; a file with no units word.
- **PT1–PT4:** hand-programmed events with known values (Conrad, chamfer, arc direction, threads,
  the manual's sample program, groove, repeat, tap), saved as `.PT4` and in every other Save As
  format.

Threads are 60°: 1.000-8 UNC in inch, M24×3 in metric.
