# Keeping the lathe tool table right (shop procedure, print and post at the machine)

The ProtoTRAK stores where each tool tip is **relative to the other tools**. One wrong step by
one operator silently shifts every later part made with that tool. These rules keep the table
trustworthy when several people, some new, use the lathe.

## Roles

- **Tool keeper** (one or two trained people): the only ones who add tools, reset tools, change
  tool types or R, or press ERASE TABLE.
- **Operators:** load and run programs, set ABS 0 for their job, change an insert for an
  identical one, adjust XMOD/ZMOD for their job, and record it.

## Physical rules

- Each tool number is one physical holder. Label it with the number.
- A posted **tool list** shows each number: holder, insert code, nose radius, type, and the
  date it was last set.
- An insert may be swapped only for the same insert code (same nose radius) in the same holder.
  Anything else goes to the tool keeper.

## Every power-up or new job (operators)

1. Call a set tool by **its own number** in DRO mode. Never ABS SET with a tool number that
   isn't the tool in the post.
2. Touch the part face: Z, ABS SET. For X, touch or test-cut a measured diameter: X, ABS SET.
3. **Check with a second tool:** call its number, touch the same diameter or face. The DRO must
   read the known value within 0.001". If not, stop and call the tool keeper. Don't "fix" it
   with ABS SET.

## Adding or resetting a tool (tool keeper)

1. Re-establish ABS 0 with an existing set tool (steps 1–2 above).
2. Without touching ABS SET again, set the new tool in SET UP, TOOL SET UP: X on a measured
   diameter, Z on the same face. Enter R and the type.
3. Check it with the second-tool check above, using the new tool.
4. **SAVE TOOLS.** Update the tool list and the log.

## Modifiers (XMOD / ZMOD)

- For size corrections on the current job only. Write the tool, value and job in the log.
- Return them to the logged baseline (normally 0) at the end of the job, so the next operator
  starts clean.

## Log sheet (clipboard at the machine)

Date, name, tool number, what changed (insert, R, offsets, MOD), old and new values, SAVE TOOLS
done (Y/N). An empty log with a changed table means an unrecorded change: re-check that tool.

## Backup

- Weekly, and after every tool-keeper change, photograph or print SET UP, TOOL TABLE (all
  pages). If the control offers a tool-file save to USB (the manual lists "Tool library file
  save"), use it as well.

## Never

- ABS SET with an unset or wrong tool number called.
- ERASE TABLE, or SET NEW on a number in use, unless you are the tool keeper.
- Leave the machine after a tool change without SAVE TOOLS: tool data is lost at power-off.
