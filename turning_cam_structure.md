# How turning CAM is structured, and how nose radius is handled

Researched 2026-12-15 to check the fork's plan against common practice. Numbers in brackets are
sources, listed at the end. "Ours" is the plan for the TurningAddon fork.

## Summary

| Question | Common practice | Ours |
|---|---|---|
| Operations | Face, contour (rough and finish), groove, thread, cut off | The same |
| Finishing | Program the part, G41/G42 in the control. Compensating in the CAM software is the other common way | The same |
| Roughing | No compensation in the control during the passes | **Different:** G41/G42, because G40 on this control does not mean what it means elsewhere |
| Recesses while roughing | A choice the programmer makes | **Different:** always, with limits |
| Checking the radius | Graphics and a first article. No per-tool check found | **Ours alone** |

The structure is not a reinvention: it is the one the ISO standard and the CAM systems use. The one
real departure is roughing with compensation. It comes from this control.

## 1. Operations

**Standard.** ISO 14649-12, process data for turning, lists these operations [1]:

| ISO operation | Split into | Ours |
|---|---|---|
| Facing | rough, finish | Turn Face |
| Contouring | rough, finish | Rough, Turn Finish |
| Grooving | rough, finish, cutting in | Turn Groove, Part-off |
| Threading | rough, finish | Turn Thread |
| Knurling | | none |

Only its table of contents was read; the text is not free.

**CAM.** Fusion has Face, Profile Roughing, Profile Finishing, Groove (also roughing, finishing and
single), Thread, Chamfer and Part as separate strategies [2]. Inventor CAM keeps roughing and finishing
in one Profile strategy with a switch [3].

**Controls.** Fanuc and Haas have separate cycles for turning (G71), facing (G72), finishing (G70),
grooving (G74, G75) and threading (G76) [4][5].

**Cutting tools.** Sandvik's three basic areas are longitudinal turning, profile turning and face
turning [6].

**This control.** The manual's sample program is: face with one TURN event, rough and finish with a
CYCLE, drill, bore, thread [7, §13].

**What follows:**

- A separate Turn Face is right.
- Removing Profile is right: contour finishing is Turn Finish.
- Front to back (toward the chuck) is the usual default. Others offer back to front as an option [2][3].

## 2. Nose radius: what the numbers in a program mean

The tool is touched off at its tangent lines. Their crossing is the *imaginary tool tip*, a point that is
not on the insert. Fanuc, Haas, LinuxCNC and this control's DRO all use it [4][5][7][8].

With no compensation, on a straight cut along X or Z the tip and the cut coincide, so the programmed
diameter is the diameter cut. On tapers and arcs they do not, and the part comes out wrong [4][5][7][8].

Two ways to correct tapers and arcs:

| | In the CAM software | In the control (G41/G42) |
|---|---|---|
| File holds | the tool's path | the part's edge |
| Reads like the drawing | straight cuts only, if it is the tip's path | everywhere |
| New insert radius | post again | change the tool table |
| Wrong radius in the tool table | no effect | tapers and arcs wrong |
| Called | "In computer" [3] | "In control" [3] |

Both are normal; no standard was found that prefers one. Haas calls G41/G42 "the preferred method because
it makes program problems easier to detect and resolve" [5, p. 67].

## 3. This control is different under G40

| Control | Point that follows the program under G40 |
|---|---|
| Fanuc, Haas, LinuxCNC | the imaginary tip: diameters read true [4][5][8] |
| ProtoTRAK SLX, R in the tool table | **the centre of the nose**: the tip cuts R deeper in X and Z (machine test D1) |
| Fanuc, tip number 0 | the centre of the nose [4, §6.3.4] |
| ProtoTRAK SLX, R = 0 | the tip, since it is the same point |

**The manual does not say this.** It comes from the DRO in an air run, machine test D1. Metal agrees: G41 cuts
to size (round 4), and G40 runs one R deeper than G41 (round 2). The manual offers tool centre only "for special circumstances where you wish to ignore the effects of tool
geometry and radius" [7, §5.5]. Its sample program faces toward X0 with the offset set to **Right**, which is
G42 [7, §13 step 4].

G41/G42 on straight cuts gives here what G40 gives on other lathes: the number in the file is the size cut,
whatever R is.

## 4. Roughing

**Common practice is no compensation in the control during roughing passes:**

- Autodesk: control compensation "is only done on finishing passes" [3].
- Haas: the finishing and rough finishing passes of G71 and G72 use it, the roughing passes do not. G73 uses
  it on all passes [5, p. 81].
- Fanuc 6T: it is cancelled while G71 to G73 rough [4, §6.3.5].
- Exception: FeatureCAM offers it separately for rough, semi-finish and finish [9].

Others lose little by this: their roughing still reads in true diameters, and the finish pass corrects the rest.
Here G40 would put every roughing diameter off by twice R.

**Ours:** roughing passes as surfaces, with G41 toward the chuck (G42 in a bore) and G42 for facing toward the
centre. The departure is deliberate, and FeatureCAM shows that it is not unheard of. It works only if:

- **Approach and departure are at least R long, with the tool clear of the part** [5, p. 70]. The start of a pass
  is not protected from a wrong R.
- **Compensation is cancelled (G40) before the tool goes back,** on a control that applies it to rapids. Haas asks for a departure move after *each*
  compensated path, as long as the nose radius or longer and off the part [5, p. 70]. Fanuc and Haas both say a program must end
  with it cancelled, or the tool stops one R from where it was sent [4, §6.4.2; 5, p. 64]. The geometry behind it: left and
  right go by the direction of travel. The side that keeps the nose off the part on the cut puts it R *closer* on the
  way back and on the way in to the next pass. On the ProtoTRAK a rapid becomes a POSITION event, which has no
  tool offset, so there is nothing to cancel: parts cut with one G40 after the last pass came out to size (round 5).
- **No inside corner is tighter than R.** Fanuc stops with an alarm [4]. Here compensation failed on segments of
  0.0002 in (round 2).

**Other rules found:**

- Nose radius no larger than the depth of cut [6b]. Rough could warn.
- Facing to the centre must leave no pip. Without compensation, LinuxCNC says go past centre by at least R [8].
  With G42, ending at X0 as the manual's sample does should put the nose centre on the axis.

## 5. Recesses

| System | How it decides |
|---|---|
| Fusion | Choose axial, radial or both undercuts, or none [2b] |
| Inventor CAM | Don't allow, radial, axial, or both [3] |
| Fanuc, Haas | G71 Type I has no recesses, Type II has; chosen by how the program is written [4][5] |
| ProtoTRAK CYCLE | Anything visible from one side. "Leave it to you to judge" whether the tool fits [7, §8.6] |

Always entering recesses is therefore not the norm. The choice exists mostly because the tool may not fit, or
because a grooving tool comes later. Ours can do without it if Rough:

- checks the fit itself, and lists what it could not reach;
- skips a groove that has a Turn Groove operation;
- keeps the insert's trailing edge **at least 2° clear** of the part, Sandvik's free cutting angle [6];
- ramps in instead of plunging straight in;
- is never used for facing.

Inventor CAM likewise can drop unreachable passes and leave the material for a later operation [3].

## 6. Grooves and threads

Fanuc and Haas ignore nose compensation in their grooving and threading cycles (G74 to G76, G92) [4][5]. Our
exceptions match: the grooving tool has R 0 and is programmed by its corner, and threads use the control's
own event. Whether R affects a THREAD event on the ProtoTRAK is not documented.

The manual's sample cuts a 1-8 inside thread 0.0625 in deep per side [7, §13 step 8], deeper than the 0.050 in
pull-out. That suggests the tool does clear such a thread, but round 3's inside thread in the air pointed the other way. The air
run of the lathe test Deep thread is still needed.

## 7. Checking the radius

What others do: check the geometry in graphics, then run and measure a first article [5, p. 70]. Nothing like a
DRO check at each tool change was found.

What this control shows [7, §10.3, §10.6]:

- **LOOK:** the programmed shape only.
- **TOOL PATH:** the centre of the tool. Under G41/G42 the gap to the part is R, so a large error shows. Under G40
  there is no gap, so nothing shows.
- **VERIFY PART:** a solid simulation. Whether it uses R is not documented.

The DRO check is therefore our own idea. It is off by default: operators do not expect the stop, and the readout did not
show the expected numbers there. TOOL PATH and a first article are the checks.

## 8. What changes in the plan

Confirmed: separate Turn Face, Rough, Turn Finish, Turn Groove and Turn Thread; no Profile; part geometry with
G41/G42 for finishing; R 0 for grooving tools.

Added by this research:

1. **2° free cutting angle** in the reach check. It now only keeps the insert 0.01 mm off the part.
2. **Toolholder clearance.** Fusion lets the user set it for the holder and the insert [10]; the fork checks the
   insert only. Until it does, the panel says so.
3. **Approach and departure of at least R** as a rule the post enforces for every compensated pass.
4. **Warn when the nose radius is larger than the depth of cut.**

Still a choice: always entering recesses, or a visible option as others have. Section 5 gives the conditions.

**Fanuc 6T.** The same surfaces serve both machines. On the 6T straight roughing cuts also read true with G40,
as long as the tool offsets are set to the imaginary tip.

## What was not verified

- Mastercam and SolidWorks CAM: no manual could be read.
- Forum threads on compensating in CAM or in the control: the pages were blocked. Search summaries show
  machinists on both sides; nothing here rests on them.
- ISO 6983, the G-code standard: not free, and not read.
- How often shops use each method: no figures found.

## Sources

1. ISO 14649-12:2005, [table of contents](https://www.din.de/de/mitwirken/normenausschuesse/nwm/veroeffentlichungen/wdc-beuth:din21:87276702/toc-9704646/download), §4.4.5.
2. Autodesk Fusion, [turning operations](https://help.autodesk.com/cloudhelp/ENU/Fusion-CAM/files/MFG-TURN-OPERATIONS-OVERVIEW.htm)
   and [finishing](https://help.autodesk.com/cloudhelp/ENU/Fusion-CAM/files/TURN-FINISH-READ.htm); (b) [profile roughing](https://help.autodesk.com/cloudhelp/ENU/Fusion-CAM/files/TURN-ROUGH-READ.htm).
3. Autodesk Inventor CAM 2020, [Turning Profile](https://help.autodesk.com/cloudhelp/2020/ENU/INVCAM/files/GUID-6A54BF40-3B1F-4072-9F19-03030AAF1AF7.htm)
   and [Turning Face](https://help.autodesk.com/cloudhelp/2020/ENU/INVCAM/files/GUID-623D42AA-0EC3-4786-A12D-F554C8A7AAB9.htm).
4. Fanuc 6T-Model B operator's manual, B-54024E/01, §6.3 and §7.2 (`downloads/fanuc-6t/`).
5. Haas, [Lathe Programming](https://www.productivity.com/wp-content/uploads/2022/08/Haas-Lathe-Programming-8-2022.pdf), 2022, pp. 66–82.
6. Sandvik Coromant, [external turning](https://www.sandvik.coromant.com/en-us/knowledge/general-turning/external-turning);
   (b) [choosing an insert](https://www.sandvik.coromant.com/en-us/knowledge/general-turning/how-to-choose-correct-turning-insert).
7. SWI 24494, ProtoTRAK SLX manual, §5.4, §5.5, §6.11, §8.6, §10.3, §10.6, §13 (`downloads/`).
8. LinuxCNC, [lathe user information](https://www.linuxcnc.org/docs/html/lathe/lathe-user.html).
9. Autodesk FeatureCAM 2025, [Turn/Bore page](https://help.autodesk.com/cloudhelp/2025/ENU/FCAM/files/GUID-BA0ECAB1-0709-469E-B6FA-ADA214343EB7.htm).
10. Autodesk Fusion, [profile finishing](https://help.autodesk.com/cloudhelp/ENU/Fusion-CAM/files/TURN-FINISH-READ.htm), "Holder and insert clearance".
