# The native `.PT4` program format

## What is known

There is no published `.PT4` specification, schema or grammar. Searches on 2026-12-08 found
none, from SWI or anyone else. Everything known:

- **The SLX lathe manual [24494 §12, §12.9, §12.10]:**
  - `.PT4` is the native format of the SL, SLX and VL controls (VL is a mill), and the default
    for Open As and Save As.
  - All files open as `.PT4`; other formats go through a converter ("first translating the file
    into a neutral run engine, then from neutral to the desired file format ... think of
    conversions as being only one way").
  - `.LX2` and `.LX3` are older formats.
  - "Tool types, offsets, radii, and modifiers are not saved with the program" (§10.7). Tool
    data is saved separately with SAVE TOOLS, so a `.PT4` refers to tools by number only.
- **The SWI DXF Converter manual [23576]:**
  - The converter produces `.PT4` programs on the control or on the offline software.
  - Sample files live under `C:\PT4\DXF Samples\Lathe Samples`, and a `PROGRAMS` folder sits
    inside the `PT4` directory on the control.
  - The installed software directories are named PT4, PT4SX or PT7.
- **Search-engine summaries of forum posts (unverified, pages not readable):**
  - A machinist who wrote a post-processor reportedly described `.PT4` as "a list of text
    records", "not difficult to understand", and "not documented by Prototrak so I had to
    reverse engineer it".
  - Other users asked Autodesk for a `.PT4` post for older controls without a `.CAM` converter
    ([Autodesk forum: ProtoTrak SMX PT4 extension files][f1]). No public answer was visible.
  - A file-conversion site says `.PT4` uses "closed, undocumented data structures" ([convert.guru
    PT4 page][f2]). That is generic marketing text and not evidence either way.

[f1]: https://forums.autodesk.com/t5/fusion-manufacture-forum/prototrak-smx-pt4-extension-files/td-p/7842475
[f2]: https://convert.guru/pt4-converter

## Why it matters

`.PT4` is the only file route to CYCLE, GROOVE, TAP and REPEAT events, and to Conrad/Chamfer
attributes. If the format is plain text records with one record per event, the project could
emit native programs directly:

- roughing as a CYCLE (the control's own roughing, one header plus the finished contour);
- fillets and chamfers as attributes;
- grooves as GROOVE events;
- event comments.

That would be the most direct possible translation, and the easiest to audit at the control.

Risks:

- The format is undocumented and may change between software versions.
- A malformed file could load with wrong values rather than fail. Any `.PT4` emitter needs a
  round-trip check at the control: open, LOOK, compare with an independent rendering.

## How to learn it (machine tests PT1–PT4)

These are in section PT of `machine-tests/CHECKLIST.md`:

1. **Hand-programmed programs with distinctive values**, saved as `.PT4`, so that fields can be
   found in the file:
   - PT1: POSN, TURN with Conrad, TURN with chamfer, ARC;
   - PT2: standard and custom threads, outside and inside;
   - PT3: the manual's sample program, including a CYCLE;
   - PT4: GROOVE, REPEAT, TAP.
2. **Each program saved again in every other Save As format.** If one of them is a G-code or CAM
   format, it shows SWI's own event-to-G-code mapping, including how Conrad is written.
3. **PT1 re-saved in metric mode**, to see whether `.PT4` stores units.
4. **Every converted `.CAM` test file also saved as `.PT4`** (procedure step P8). This gives
   `.CAM` → event → `.PT4` triples for comparison.

Once samples exist, this document will hold the record grammar, with each field traced to a
sample file under `machine-tests/results/`.
