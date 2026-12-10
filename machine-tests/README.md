# Machine tests

Each round answers a few questions with short text replies. Every answer becomes a desk test
later.

- `generate.py`: makes everything below. Edit it and re-run; don't edit the outputs.
- `usb/`: copy into the USB folder `lathe-tests`.
- `CHECKLIST.md`: the printable run sheet, ending in the reply template.
- `results/roundN/`: what came back, with `notes.md`.

## Round 2 (next), in run order

1. **C1:** G40, G42, G41 on the same step with T11 at R .25: the offset mapping, and whether R
   is ignored under G40.
2. **C2:** the finishing file: where comments go and how many characters show, G96/G99 fields,
   G42, the corrected arc codes.
3. **C3:** the shortest line segment the converter accepts.
4. **C4:** a G137 thread line.
5. Service code 129 and the Save As list.
6. **C5 (optional):** a metric file opened in inch mode.
