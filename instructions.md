

in the cwd:
 - the full freecad repository
 - the turning addon repository
 - the prototrak trl 1630sx lathe programming manual


I have been fighting to get freecad cam to produce good, readable, gcode for the 1630sx lathe.
I am using the ".cam" format that converts gcode into conversational elements so they can be previewed and edited in the conversational UI before running.
I hit a wall when liblathe would not output g02 g03 commands from curves in the model.
I would also like it to craft the g137, g138  legacy SWI threading cycles from thread specifications in freecad.
It would be great if all of the supported features of the lathe could be leveraged from freecad cam.

Aim for the most direct translation of geometry into the .cam format for this lathe.
avoid multiple translation layers that degrade reaolution and accuracy with each step.

I do not think it can all be acomplished in a single cam post processing file.

audit all of this.

clarify the intent and goals.

summarize all the software components and their relationships.

Do not dive directly into proposing solutions yet. I want an analysis of what is possible and the info required to make design tradeoffs.

no git commands.

write markdown in the current working directory.
aim for 80 to 120 character lines, but do not do extra work for formatting and don't bother going back to audit line length.
avoid tables, but sometimes tables are needed. if they are, keep tables narrow and use footnotes or a descriptive paragraph below if needed.
if you need to download something to read it, save it here so I can read it too.

do not use your memory for data that would also help me or future readers/contributors understand what is going on in this directory. write it down where we can read it too.

Perform an initial round of research, write some docs, and then summarize next steps.
