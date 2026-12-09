# Coordinates, tools and verification on the ProtoTRAK, and how FreeCAD lines up

The user's observation: "This machine does not appear to have coordinate systems ... it looks
like there are only global machine coordinates." That is close.

The SLX has **no work coordinate systems** (no G54–G59; the `.CAM` notes say offsets "are
defined within the Prototrak control and are ignored through G-code"). It is also **not** working
in machine coordinates. It works with **one absolute reference (ABS 0) plus a table of relative
tool offsets.** Sources are manual §5.9, §6.10, §10.2–10.8 and §11.2.

## 1. The control's model

- **Absolute zero (ABS 0).**
  - Set in DRO mode: call up a tool number, touch a known surface, and ABS SET a value.
  - It is the only coordinate frame. Programs and `.CAM` files are written in it.
  - X is a diameter, with zero on the spindle centreline (needed for CSS, §7.6). Z zero is
    wherever you choose.
  - "All references are lost when the control is turned off" (§5.9). ABS 0 must be set again
    after power-up.
- **Tool table (Set-Up → Tool Set-Up, §10.2).** For each tool number 1–99:
  - type 1–13 (RH turn/face, LH turn/face, bore, back bore, drill, cutoff, thread OD, thread ID,
    button, OD groove, ID groove, tapping, face groove);
  - X and Z offsets, captured by touching SET X and SET Z with a known value;
  - nose radius R;
  - XMOD and ZMOD.

  The offsets are **relative between tools**. All tools must be set against the *same* absolute
  reference without changing it in between (§10.2, caution box). The tool type tells the control
  how to draw the tool, which side SET X/SET Z touch, and which way compensation goes.
- **Saving tools.** Tool data is **not** saved with programs. Press SAVE TOOLS after any change,
  or the data is lost at power-off (§10.7). Only one set of tool data exists per tool number.
- **Re-establishing zero (§10.2.2, §11.2).** Once the tools are set relative to each other,
  setting ABS 0 again with *any one* set tool moves the frame for *all* of them. This is the
  answer to "continuously redefining the coordinates": set the tool table once, save it, then
  per job touch off one tool on the part and ABS SET.
- **Home position (Set-Up → REF POSN, §10.4).**
  - Where each tool's tip goes for tool changes and at program start and end.
  - "These dimensions must always be from absolute zero." So **home moves when ABS 0 moves**.
    A Z zero at the part face puts home relative to the part.
  - Software limits are also in this screen. Leaving them on at 0 stops the program.
- **Tool groups (§10.8).** Single tool (manual change at home, the default after power-up and
  program load), gang tooling (Advanced Features), or indexer.
- **Max RPM (§6.7).** Set in Set-Up mode; it caps every programmed speed, including CSS. There
  is no `.CAM` word for it.

## 2. Lining FreeCAD up with it

1. **Program zero = ABS 0.** The FreeCAD Job origin must be the same physical point the operator
   will ABS SET:
   - X = 0 on the spindle axis;
   - Z = 0 at a chosen face, either the finished part face or a chuck-jaw step.

   The model's Z axis is the spindle axis with +Z away from the chuck; +X is toward the operator
   (the front tool side).
2. **Tool numbers are a contract.** Each FreeCAD ToolController number must equal the ProtoTRAK
   tool-table number. The ProtoTRAK type and nose radius must match the FreeCAD tool. The post
   writes the expected tool table into the header comments: number, type 1–13, insert code, nose
   radius, compensation side and orientation. The operator checks it against Set-Up → Tool
   Table.
3. **One owner of nose compensation.** Either the control (G41/G42 plus finished geometry, R in
   the tool table) or FreeCAD (G40 plus a pre-compensated path, R neutralised). Machine test CT05
   decides which works; the header comments then state the required R values.
4. **Header checklist.** The post writes, as comments, every conversational setting the program
   assumes:
   - units (inch or mm) and the Advanced Features Option if needed;
   - where ABS 0 is and how to set it (for example, "touch T1 on the faced end, ABS SET Z0");
   - recommended home position X/Z;
   - max RPM;
   - tool group mode (single);
   - the tool list from item 2;
   - stock size.

## 3. Suggested setup routine (to try, not yet proven on this machine)

1. **Once per tool installation:**
   - Pick a fixed Z reference, for example the chuck face or a jaw step. It doesn't change
     between jobs.
   - With that reference, set every tool (SET X on a measured diameter, SET Z on the reference)
     and enter R.
   - SAVE TOOLS. Back the tool file up to USB.
2. **Per job:**
   - Load the `.CAM` file and read the header comments.
   - Check the tool table against the listed tools.
   - Set ABS 0 Z as the header says, with any one set tool.
   - Set home and max RPM.
3. **Per part:** if Z zero is the part face, face the part, then touch off one tool and ABS SET
   Z0.
4. **Tweaks:** use XMOD/ZMOD for size corrections, not edits to the program.

## 4. Verification workflow (audit, then run or veto)

The user audits with LOOK and by reading the event list for critical coordinates. Suggested
improvements:

- **Predictable event numbering.** With exact geometry, one `.CAM` block becomes one event
  [inferred, CT01]. The post can then label each motion block with the event number it will
  become, and a short purpose, in a comment, for example `(E07 OD 1.5000 SHOULDER Z2.5000)`.
  The event list on the control can be checked line by line against the printout. CT01 confirms
  whether event numbers can be predicted.
- **Round numbers where the design has them.** Critical diameters and shoulders come straight
  from model dimensions. They are never derived from offsets, so they read as the drawing does
  (1.5000, not 1.4987).
- **A setup sheet from FreeCAD** (HTML or PDF) printed beside the machine:
  - the header checklist;
  - a scaled XZ drawing with event numbers;
  - an event table (type, begin, end, radius, tool, offset).

  It is compared with LOOK and LIST STEP (§7.10).
- **Use TOOL PATH and Verify Part** (§10.3, §10.6; Verify needs the Advanced Features Option),
  with DEFINE STOCK set to the stock in the header comments. Single-step on the first run.
- **First-article dry run.** Set ABS 0 Z with an extra offset (part clear of the tool) and run
  in TRAKing (if available) or CNC with feed override, before cutting.
