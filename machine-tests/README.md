# Machine tests

Each round answers a few questions with short text replies. Every answer becomes a desk test
later.

- `generate.py`: makes the current round's files. Edit it and re-run; don't edit the outputs.
  It also holds a small model of the converter (which blocks become events), checked against
  rounds 1–2.
- `usb/`: copy into the USB folder `lathe-tests`.
- `CHECKLIST.md`: the printable run sheet, ending in the reply template.
- `results/roundN/`: what came back, with `notes.md`.

## Round 2 (done)

Compensation, finishing file, shortest segment, G137, metric. Programs and results:
`results/round2/`.

## Round 3 (current, in run order; confirms settings, doesn't block development)

1. **D1:** the G40 step air-run with T11 at R 0 and then R .25: does CENTER use R?
2. **D2:** tiny convex corner breaks of 0.001, 0.0008, 0.0005 and 0.0003 in under G41: the
   shortest segment. The failing event number identifies the length.
3. **D3:** a real finishing cut, two G41 passes to 1.0000 diameter with a shoulder at 0.7500,
   the insert's true R in the table; measured.
4. **D4:** a 1-12 thread on D3's part that stops in solid material, 0.25 short of the shoulder,
   with no relief: does the control leave a ring where the thread stops, or a groove that fades
   out? Also whether passes cut at a plunge angle run past Z END. Can be run on its own.
5. The Save As list.
