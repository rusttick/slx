# Machine tests

Each round answers a few questions with short text replies. Every answer becomes a desk test
later.

- `generate.py`: makes everything below. Edit it and re-run; don't edit the outputs.
- `usb/`: copy into the USB folder `lathe-tests`.
- `CHECKLIST.md`: the printable run sheet, ending in the reply template.
- `results/roundN/`: what came back, with `notes.md`.

## Round 2 (next)

- **C1:** comments with N numbers, G96/G99 fields, G42, the corrected arc codes.
- **C2:** a G137 thread line.
- **C3:** G40, G42, G41 on the same step with a large nose radius: the offset mapping, and
  whether R is ignored under G40.
- **C4:** the shortest line segment the converter accepts.
- **C5 (optional):** a metric file opened in inch mode.
