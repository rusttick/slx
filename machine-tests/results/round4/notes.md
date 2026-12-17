# Round 4

The operator's own programs, reported 2026-12-16. The first metal. T2, nose 0.0314 to 0.0315, G41 and G42
applied by the control. Files as sent, without block numbers.

| File | What it cut | Result |
|---|---|---|
| OD.CAM | a skim at X0.85, G41, about 1 in long | 0.850 |
| FACE.CAM | a face at Z-0.005 toward the centre, G42 | as expected |
| TAPER45.CAM | a 45 degree taper up to X0.8, after roughing | to spec |
| TAPER30.CAM | a 30 degree taper up to X0.8, after roughing | correct |

## What they show

- **G41 cuts the programmed diameter.** Under the other two readings it would be 0.913 (G41 oversize by 2R), or the
  tapers would be 0.037 (45 degrees) and 0.027 (30 degrees) oversize (R ignored). This is D3's row A.
- **G40 is not for cutting with a radius in the tool table.** Not cut, but C1 put G40 one R deeper than G41, so its
  diameters come out 2R small.
- **G42 faces toward the centre at the programmed Z.** With G40 it would have gone R deeper.
- **X or Z may be left out beside G41 and G42,** and G00 and G01 may be left out when they repeat.
- **M00 stops and asks for GO.** A comment in its block is shown there: `N0`, a space and 15 characters.

- **The DRO shows the size being cut during a G41 or G42 cut.**
- **At an M00 stop the DRO never showed the expected coordinates.** What it did show, and at which program's stop, is not
  recorded. Until it is, a wrong reading there does not mean that R in the tool table is wrong.

- **The addon's Turn Rough works at the lathe.**

Not reported: whether the face had a pip.
