# Turning baseline: what is expected, and what this lathe does

The fork writes what the baseline says. Where a test shows this lathe doing something else, the
difference becomes a named setting in the fork's machine profile (`protolathe/machine.py`), with the test
that proved it.

**Where a rule comes from**, first match wins:

1. **ISO:** 14649-12 for the operations; 6983 for G-code. 6983 is not free and has not been read: no rule
   below claims it.
2. **Common practice:** what the Fanuc 6T, Haas and LinuxCNC documents agree on.
3. **SWI:** the ProtoTRAK SLX manual, for what the control accepts and for its own codes.

Page numbers and links are in [turning_cam_structure.md](turning_cam_structure.md).

**How well a result is known:** *opened* (the control converted it), *air* (run with no part), *metal* (cut and
measured). A rule about size counts as proven only in **metal**.

## Nose radius

| Rule | From | This lathe | Known from | Next test |
|---|---|---|---|---|
| The tool is touched off, and the DRO reads, at its tangent lines | common, SWI | matches: a tool touched off so cuts to size | metal, round 4: the DRO showed the size while cutting | |
| G41: tool left of the path, G42: right, looking along the travel | common | matches | air, C1 | |
| OD toward the chuck is G42, a bore G41 | Fanuc, Haas | **differs: mirrored.** OD is G41, a face toward the centre G42. A bore is G42 by the same rule, not tried | metal, round 4 | a bore |
| G41/G42: the file holds the part's edge and the control applies R | common | matches: diameter, face, 45 and 30 degree tapers, arcs both ways | metal, rounds 4 and 5 | |
| G40: the tip follows the file, so straight cuts read true | common | **differs:** the nose centre does, as on a Fanuc with tip number 0 | air, D1; follows from G41 cutting to size, since C1 has the two R apart | |
| Compensation starts and ends with the tool off the part, on a move of at least R | Haas | kept to in every cut so far; not known what happens otherwise | metal, round 4 | keep to it |
| An inside corner tighter than R is refused | Fanuc | similar: very short segments fail | air, C3, D2 | |
| R has no effect on grooving and threading cycles | Fanuc, Haas | not known | | later |

G40 and G41 cannot both read true here: C1 measured them R apart.

## Motion and numbers

| Rule | From | This lathe | Known from | Next test |
|---|---|---|---|---|
| X is a diameter | common, SWI | matches | metal, round 4 | |
| G20 inch, G21 mm | common | matches | opened, C5 | |
| I and K run from the arc's start to its centre; I is a radius | common, SWI | matches | opened, CT03AIN | |
| A convex OD corner toward the chuck is G03 | Fanuc | **differs: mirrored.** It is G02 | opened, CT03AIN, C2 | |
| An X or Z that does not change may be left out | common, SWI | matches, also beside G41 and G42 | metal, round 4 | |
| A G00 or G01 that repeats may be left out | common, SWI | matches | metal, round 4 | |
| G40 before the rapid after a compensated cut | Haas, Fanuc | **differs:** not needed. A POSITION event has no tool offset | metal, round 5; manual 8.1 | |
| G96/G97 surface speed or RPM, G98/G99 feed per minute or per rev | Fanuc, SWI | matches | opened, C2 | |
| G50 sets the highest RPM | Fanuc | **differs:** ignored, set it at the control | manual | |
| M00 stops until GO | common, SWI | matches. It shows 15 characters of its block's comment | metal, round 4 | |
| A tool is `T0101` | Fanuc, Haas | **differs:** `T1 M06` | opened | |

## Cycles

| Rule | From | This lathe | Known from | Next test |
|---|---|---|---|---|
| G71, G72, G70 rough and finish from one contour | Fanuc, Haas | **differs:** not in a `.CAM` file | manual | |
| G74, G75 cut grooves | Fanuc, Haas | **differs:** not in a `.CAM` file | manual | |
| G92 threads, one X a pass | Fanuc, SWI | not known | | only if G138 fails |
| G76 threads in one block | Fanuc, Haas | **differs:** G138 is SWI's own. It cut a 3/4-20 2A to size; with no relief the thread fades out | metal, round 5 | |
| The tool clears the thread on its way back | common | not known for a thread deeper than 0.050 | air, round 3's inside thread | the lathe test Deep thread, air run |

## Operations

Face, rough, finish, groove, thread and part off, as ISO 14649-12 divides them, each its own operation in the
fork.

## Where the fork assumes more than is proven

| The fork | Assumes | Settled by |
|---|---|---|
| Radius check (off): G40 sends the nose centre to the point | D1, in the air. **In doubt:** the DRO at an M00 never showed what was expected (round 4) | nothing planned |
| Anything in a bore | G42 toward the chuck, the mirror image of G41 | a bored part |
| Groove: the corner with G40 and R 0 | nothing | a first groove, with the parting tool |
| A rapid that ends on the start of a G41 cut | nothing: the fork keeps it clear of the part whether the nose's centre goes there or the nose beside the cut. ARCS.CAM's was not, and left a small mark (round 5) | the same part cut again |

Owners of this control on Autodesk's forum describe the same as D1: "When I remove the radius of the tools, setting
them to zero, it machines on size", with the events at tool centre, and "it tries to add compensation all the
time". Read in search excerpts only; the pages refuse automated readers:
[SLX lathe](https://forums.autodesk.com/t5/hsm-post-processor-forum/prototrak-slx-lathe-xyz-machine-tools/td-p/6101136),
[SLX post](https://forums.autodesk.com/t5/fusion-360-manufacture/prototrak-slx-lathe-post/td-p/6796019/page/2).

**Posted outside turning, tapers, arcs and a fine outside thread are proven.** Bores, grooves, inside threads and threads deeper
than 0.050 are each a test cut the first time.

## Rules for a test

- One question, or several that cannot hide each other.
- The sizes to expect are worked out and written down first, for each possible answer.
- Compare features cut in one setup, with one tool and the same last depth of cut.
- Record the tool type, R, X MOD, Z MOD, material and the measured skim diameter.
- Air run first. Measure before the part leaves the chuck.
- A result that fits no expected row stops the work that rests on it.
