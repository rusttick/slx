# Round 5

Run 2026-12-17 by the operator: D12 opened, then three programs posted by the addon from the operator's own parts, with
G40 after every pass off. The bar is 0.9 in 4140. T2, nose 0.0315, G41. Files as sent, without block numbers.

| File | What it cut | Result |
|---|---|---|
| D12 | opened | 9 events; 2, 3, 6 and 7 are all LEFT. The DRO changed too fast to read |
| SHOULDER.CAM | roughing in 11 passes to a shoulder, one G41, one G40 | 0.25 diameter, 0.25 long, as programmed |
| ARCS.CAM | rough and finish: a 0.2 corner (G02), a 0.24 fillet (G03) | both to spec; a small mark in the centre of the end |
| THREAD.CAM | rough, finish and a 3/4-20 UNEF-2A thread that stops in plain bar | within the class on every measure |

The thread was measured on a 50x optical comparator. The threading insert's tip radius, 0.0025, is a guess: there is no
data sheet for it.

## What they show

- **No G40 is needed between passes.** Every pass after the first has rapids before it and no new G41, and the last one
  cut to size.
- **Arcs come out to size,** G02 and G03, under G41.
- **G138 cuts a thread to size.** X MINOR as the addon works it out (0.6757) gave the right pitch diameter.
- **A thread that stops in material fades out.** It keeps its shape and the minor diameter grows until the depth is 0. No
  ring.
- **The mark in the centre:** much smaller than 0.1 in across, not measured. ARCS.CAM rapids to X-0.0787 Z0.0000 before it
  feeds outward. If the nose centre goes there, the insert is 0.028 into the part and would leave a mark 0.14
  across. Seen: smaller. So the cause is not proven.

Not reported: the end of the thread measured from the end of the bar, so whether passes run past Z END is open. The
thread is 0.035 deep, less than the 0.050 pull-out, so it says nothing about deeper ones. D4, D4B, D11, D14 and the TAP
event were not run.
