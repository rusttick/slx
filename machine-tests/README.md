# Machine tests

Each round answers a few questions with short text replies. Every answer becomes a desk test
later.

- `generate.py`: makes the current round's files. Edit it and re-run; don't edit the outputs.
  It also holds a small model of the converter (which blocks become events), checked against
  rounds 1–2.
- `posted.py`, `posted/`: the programs that must be the TurningAddon fork's own output. Run
  `posted.py` with FreeCAD's `freecadcmd` when the fork's output changes, then `generate.py`.
- `usb/`: copy into the USB folder `lathe-tests`.
- `CHECKLIST.md`: the printable run sheet, ending in the reply template.
- `results/roundN/`: what came back, with `notes.md`.

## Round 2 (done)

Compensation, finishing file, shortest segment, G137, metric. Programs and results:
`results/round2/`.

## Round 3 (current, in run order; confirms settings, doesn't block development)

No part in the chuck:

1. **D1:** the G40 step air-run with T11 at R 0 and then R .25: does CENTER use R? Decides
   whether roughing and grooving files can be trusted.
2. **D2:** tiny convex corner breaks of 0.001, 0.0008, 0.0005 and 0.0003 in under G41: the
   shortest segment. The failing event number identifies the length.
3. **D5:** open a program the fork posted, a finishing cut and a thread from a face: a G138
   with an N number, a negative X, an arc with rounded I and K. D5A, D5B and D5C (the thread
   as a G92) only if it does not open.
4. **D6:** an inside thread (G138 with SI0) in air: the side the event shows, X on the first
   and last pass, which way it pulls out. For internal threads.
5. **D7:** open the fork's roughing program of 155 lines: does it open, how fast?
6. **D8:** open D1 with line feeds only: can files skip the line-end conversion?

Cutting metal:

7. **D3:** a real finishing cut, two G41 passes to 1.0000 diameter with a shoulder at 0.7500,
   the insert's true R in the table; measured.
8. **D4:** a 1-12 thread on D3's part that stops in solid material, 0.25 short of the shoulder,
   with no relief: does the control leave a ring where the thread stops, or a groove that fades
   out? It is a G138: X on the first and last pass shows whether the control cuts to the
   minor diameter the file gives. Also whether passes cut at a plunge angle run past Z END.
   Run it after D5 has shown that a G138 opens.
9. The Save As list.

Threads need D5 and D4 most: every thread the fork posts is now a G138, which the control has
not seen yet.
