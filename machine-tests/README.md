# Machine tests

Each round answers a few questions with short text replies. Every answer becomes a desk test
later.

- `part.py`, `round6_part.FCStd`: the round's part, and a trial of the operations the checklist asks for.
- `generate.py`: makes the checklist and the programs with `<VARIABLES>` to fill in. Edit it and re-run; don't edit the outputs.
  It also holds a small model of the converter (which blocks become events), checked against
  rounds 1–5.
- `posted.py`, `posted/`: programs made by the TurningAddon fork itself, for a round that needs
  some: D10 and D13. Both are from before G40 after every pass was off; run `posted.py` again before using one.
- `usb/`: programs to fill in, then copy into the USB folder `lathe-tests`.
- `CHECKLIST.md`: the printable run sheet, ending in the reply template. It says which answers go straight into the
  addon's machine settings; `generate.py` checks that the fork still calls them that.
- `results/roundN/`: what came back, with `notes.md`.

## Round 2 (done)

Compensation, finishing file, shortest segment, G137, metric. Programs and results:
`results/round2/`.

## Round 3 (done)

D1, D2, D5 to D8, in the air. Results: `results/round3/`.

## Round 4 (done)

The operator's own programs, the first metal: a diameter, a face and two tapers to size, M00, short blocks.
Results: `results/round4/`. They answer D3 and D9, and most of D10.

## Round 5 (done)

Three programs posted by the addon from the operator's own parts, in 4140: a shoulder, arcs, a 3/4-20 thread that stops
in material. Results: `results/round5/`. They answer D12, D13 and D4's ring or fade.

## Round 6 (current)

First, with nothing cut: the long thread the operator cut by hand on 2026-12-18 and the threading tool, measured at
the bench, and the control's tool types read off its screen. Then one part in 4140, set up and posted by the operator
in FreeCAD as two files:

1. **R6A:** faced, roughed, finished on picked faces, a groove with the parting tool. The centre of the face, after the new way in.
2. **R6B:** a thread deeper than 0.050 that stops in material. Its PT4: what follows the THREAD. Air run by handwheel: does
   the tool clear the thread on its way back? Posted with 16 passes: does the control take them all? Then where the
   passes end.
3. **Left-hand threads**, in the air: R6B with the spindle in REV, and **D11**, a thread cut away from the chuck.
4. **Tapping:** **D14**, opened only, then a TAP event typed in and run in the air.

Waiting for the operator's stock sizes and tool list: **a bore** and **an inside thread**. The lathe is not set up for either.
