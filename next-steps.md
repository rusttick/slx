# Open questions and work plan

## 1. Before the machine session (pending the user's answers)

Clarifying questions for the test programs. They are asked in the conversation, and the answers
will be recorded here:

- Q1. Units mode at the control for the session (inch, metric, or both).
- Q2. Options active, if already known (Service Code 318): Advanced Features, DXF converter,
  others. Otherwise the checklist captures them as step S1.
- Q3. View-only tests (open, LOOK, TOOL PATH, event list), or also motion in air?
- Q4. Tools in the tool table for the session: numbers, types, and nose radii.
- Q5. File transfer (USB stick?), file naming, and how results come back (photos, saved
  `.PT4` files).
- Q6. Header comments in every file, or a comment-free baseline file first?
- Q7. Time available at the machine, which sets the priority order.
- Q8. Where the "blending" feature was seen, if remembered.

## 2. Machine session

Run `machine-tests/` in order and bring back `machine-tests/results/`.

## 3. After the session

1. Transcribe the results into `machine-tests/results/` and update:
   - prototrak-cam-format.md §6 (resolve contradictions);
   - pt4-format.md (grammar, if the `.PT4` samples are text);
   - machine-workflow.md (compensation ownership, header checklist).
2. Fix the dialect profile: arc direction, I scaling, comments, N numbers, SI encoding, thread
   cycle choice.
3. Set up the repository skeleton and test layers 1–4 (testing-strategy.md). The machine
   findings become the first converter-model tests.
4. Build the minimal vertical slice:
   - FreeCAD exact profile → feature model;
   - finish contour → event model;
   - `.CAM` emitter plus setup sheet;
   - one G137/G138 thread from a Hole or Helix.

   Verify it with golden files, then at the machine.
5. Decide on roughing (explicit passes, a separate roughing file, or `.PT4` CYCLE), based on
   what the `.PT4` samples show.
6. Later:
   - tool and material data (tool-data-standards.md);
   - feeds and speeds;
   - the accuracy and simulation programme.
