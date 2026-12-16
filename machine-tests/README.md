# Machine tests

Each round answers a few questions with short text replies. Every answer becomes a desk test
later.

- `generate.py`: makes the current round's files. Edit it and re-run; don't edit the outputs.
  It also holds a small model of the converter (which blocks become events), checked against
  rounds 1–3.
- `posted.py`, `posted/`: programs made by the TurningAddon fork itself, for a round that needs
  some: D10.
- `usb/`: copy into the USB folder `lathe-tests`.
- `CHECKLIST.md`: the printable run sheet, ending in the reply template. It says which answers go straight into the
  addon's machine settings; `generate.py` checks that the fork still calls them that.
- `results/roundN/`: what came back, with `notes.md`.

## Round 2 (done)

Compensation, finishing file, shortest segment, G137, metric. Programs and results:
`results/round2/`.

## Round 3 (current)

Done: D1, D2, D5, D6, D7, D8. Results: `results/round3/`. Left, in run order:

1. **D3:** one part with a band cut with G40, a band cut with G41 and a chamfer: which of the two cuts the
   programmed size? The first metal. Every turning file rests on it.
2. **D9:** open a file that repeats neither coordinates nor G00 and G01.
3. **D10:** a whole part from the fork: open it, look at it, and step to the first radius check in the air.
4. **D4:** a 1-12 thread on a 1.0000 bar that stops in solid material with no relief. Air run first:
   does the tool clear the thread on its way back? Then: a ring or a groove that fades out, X on
   every pass, and whether passes at a plunge angle run past Z END. D4B is the same at 150 RPM.
5. **D11:** a thread cut away from the chuck, in the air: can the control cut left-hand threads?
6. The Save As list.
