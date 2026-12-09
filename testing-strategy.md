# Testing strategy (recommendations)

The user asked for recommendations on how to architect testing. Principle: **every fact learned
at the machine becomes an automated test at the desk**, so the machine is visited to learn, not
to debug.

## 1. Layers

From fastest to slowest:

1. **Pure unit tests (pytest, no FreeCAD).** The core layers B–E (design-space.md §3) import no
   FreeCAD, so they run in plain Python 3.13 in seconds:
   - geometry: line/arc intersection, analytic offsets, arc-centre consistency after rounding;
   - insert-code parsing (ISO 1832, ANSI B212.4);
   - thread parameter derivation;
   - unit conversion and number formatting.
2. **Property-based tests (Hypothesis).** These generate random valid contours (chains of
   lines and tangent or non-tangent arcs) and check invariants:
   - the emitted chain is connected after rounding;
   - every arc's start and end radii agree within a set limit;
   - there are no zero-length events;
   - all coordinates are in range;
   - re-parsing the `.CAM` file reproduces the event model.

   This catches the rounding and connectivity bugs that LOOK would otherwise find at the
   machine.
3. **Golden-file tests.** For a set of reference parts (the machine-test programs among them),
   the emitted `.CAM` and setup sheet are committed. Any change in output shows as a reviewable
   text diff. Update the goldens deliberately, never automatically.
4. **Converter model tests.** A small Python model of the ProtoTRAK `.CAM` converter predicts
   which events a file produces. Each machine finding becomes a test case with its evidence:
   the `.CAM` file, plus a photo, transcription or saved `.PT4` of the resulting events. The
   evidence lives in `machine-tests/results/`. Encode the dialect findings (arc direction, I
   scaling, SI encoding, comment tolerance) both as dialect-profile values and as these tests.
5. **FreeCAD integration tests.** Run headless with FreeCADCmd in the pixi-built FreeCAD, using
   FreeCAD's own `CAMTests` pattern (see `CAMTests/PostTestMocks.py` and `TestFanucPost.py` in
   the source tree). They cover:
   - model → features extraction on small `.FCStd` fixtures (a shaft with fillets, a bore, a
     Hole thread, a Helix thread);
   - the post path through `Postable.source`.

   Keep these few and focused: they are slow and need the full build.
6. **Machine acceptance tests.** The `machine-tests/` programs, run at the control in a fixed
   order with a results template: LOOK, TOOL PATH, event list, and saving as `.PT4`. These are
   rerun when the control software or dialect profile changes.
7. **Metrology tests (later).** Cut reference parts and measure them. Results feed the accuracy
   and simulation work (design-space.md §5).

## 2. Repository layout (proposal)

```
prototrak-lathe/
  src/protolathe/         core library: geometry, features, planners, events, emitters
  freecad/                thin adapter + FreeCAD operations + ProtoTRAK post script
  tests/unit/             layer 1–2
  tests/golden/           layer 3 (inputs + expected outputs)
  tests/converter/        layer 4 (cases reference machine-tests/results/*)
  tests/freecad/          layer 5 (run under FreeCADCmd)
  machine-tests/          layer 6 programs, checklist, results/
```

## 3. Tooling

- Python 3.13, matching FreeCAD's pixi environment.
- pytest, hypothesis, and ruff for lint.
- One command runs layers 1–4 (`pytest`). A second command runs layer 5 under FreeCADCmd.
- The test-program generator for `machine-tests/` is itself code under test. The `.CAM` files
  are generated from a script, not hand-typed, so they are reproducible and their header
  comments are consistent.
