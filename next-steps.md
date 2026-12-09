# Open questions and work plan

## 1. Answers recorded before the first machine session

- **Units:** both. FreeCAD and the control support both, so every test runs in inch and in
  metric (decision D9).
- **Options:** unknown. The checklist's section S includes a definitive check: the Service Code
  318 screen, Options On/Off, and functional signs such as the RPM/SURFACE SPEED prompt, the
  EVENT COMMENTS prompt, the VERIFY PART key and the ACAD DXF entry.
- **Motion:** tests are view-only. Any motion is marked OPTIONAL RUN (decision D10).
- **Tools:** test tools are T10 and up, with explicit setup steps in the checklist.
- **Comments:** instructions in header comments are fine. CT02 measures which comments reach the
  UI and how many characters show, so comments can carry real information later.
- **Time:** as long as it takes.
- **Threads:** any normal 60° thread. 1.000-8 UNC and M24×3 are used.
- **Transfer:** USB stick only. There is no network port on the lathe.
- **Blending:** the feature remembered was Conrad (prototrak-cam-format.md §7).

## 2. Machine session

Follow `machine-tests/CHECKLIST.md`. Bring back `PTTESTS\OUT` and the photos into
`machine-tests/results/`.

## 3. After the session

1. Transcribe the results into `machine-tests/results/` and update:
   - prototrak-cam-format.md §6 (resolve contradictions);
   - pt4-format.md (grammar, if the `.PT4` samples are text);
   - machine-workflow.md (compensation ownership, header checklist, comment design).
2. Fix the dialect profile:
   - arc direction, I scaling, SI encoding;
   - comment policy and the visible comment length;
   - N numbers;
   - thread cycle choice;
   - unit handling.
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
