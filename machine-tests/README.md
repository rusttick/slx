# Machine tests

Each round answers a few questions with short text replies. Every answer becomes a desk test
later.

- `generate.py`: makes the current round's files. Edit it and re-run; don't edit the outputs.
  It also holds a small model of the converter (which blocks become events), checked against
  rounds 1–5.
- `posted.py`, `posted/`: programs made by the TurningAddon fork itself, for a round that needs
  some: D10 and D13. Both are from before G40 after every pass was off; run `posted.py` again before using one.
- `usb/`: copy into the USB folder `lathe-tests`.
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

## Round 6 (not ready)

1. **D4, D4B:** a thread deeper than 0.050 that stops in solid material. Air run first: does the tool clear the thread on its
   way back? Then where the passes end. To be made again for the bar at hand.
2. **Left-hand threads**, in the air: D4 again with the spindle in REV, and **D11**, a thread cut away from the chuck.
   Which of the two can the control run?
3. **Tapping:** **D14**, opened only: does G84 make a TAP event? Then a TAP event typed in and run in the air: does the
   feed follow the spindle, who reverses it, and what does the event look like in a `.PT4` file?
4. **A groove** with the parting tool, and the centre of the front face once Turn Finish has its new way in: no file yet.

Waiting for the operator's stock sizes and tool list: **a bore** and **an inside thread**. The lathe is not set up for either.
