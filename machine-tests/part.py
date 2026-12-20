"""Make the round's FreeCAD file: the part with its job, stock, tools and operations, ready to post.

    machine-tests/part.sh

Writes machine-tests/turned_part.FCStd. At the lathe the operator opens it, fits the sketch and the stock to the bar
that is at hand, sets the tools, recomputes and posts. Nothing else of this script is needed there.

It has to run in FreeCAD's GUI, which part.sh starts off screen: a job made without the GUI has no editors on its
job, Tool Controllers and operations when it is opened. Run with freecadcmd it tries everything and saves nothing.
The fork is expected beside this repository, in ../TurningAddon, and installed in FreeCAD.

The sketch is fully constrained, or no file is written. What it tries is written to the file REPORT names, or printed.
"""

import os
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORK = HERE.parent.parent / "TurningAddon"
sys.path[:0] = [str(FORK / "tests" / folder) for folder in ("freecad", "protolathe", "fixtures")]

os.environ["PARTS"] = "none"  # make_parts builds the fork's fixtures when it is imported: none of them

import FreeCAD  # noqa: E402
import make_parts  # noqa: E402
import Path.Main.Job as PathJob  # noqa: E402
import Sketcher  # noqa: E402
from jobs import MACHINE, add_tool, shipped_machine  # noqa: E402
from Path.Post.Processor import PostProcessorFactory  # noqa: E402

from PathTurnScripts import (  # noqa: E402
    PathTurnFace, PathTurnFinish, PathTurnGroove, PathTurnRough, PathTurnStock, PathTurnThread)
from PathTurnScripts.PathTurnBase import ensure_turning_spindle_properties  # noqa: E402
from protolathe.converter import events  # noqa: E402

sys.path.insert(0, str(HERE))
from sizes import (  # noqa: E402
    AXIAL_MIN, BACK, BAR, BLADE_MM, CHAMFER, FACING, FLOOR, GROOVE, LARGE, PASSES, PITCH, SHOULDER, SKETCH, SPEEDS, THREAD,
    TIP, TOOTH)

IN = 25.4
NAME = "turned_part"
ORIGIN = None  # in a dimension: the sketch's origin, on the axis at the front face

# Point n is where line n starts; line n ends on point n + 1, and the last line is the axis.
PROFILE = [(0, 0), (THREAD / 2 - CHAMFER, 0), (THREAD / 2, -CHAMFER), (THREAD / 2, SHOULDER), (LARGE / 2, SHOULDER),
           (LARGE / 2, GROOVE[0]), (FLOOR / 2, GROOVE[0]), (FLOOR / 2, GROOVE[1]), (LARGE / 2, GROOVE[1]),
           (LARGE / 2, BACK), (0, BACK)]

# The sketch's dimensions: (name, X or Z, from point, to point). Each is the distance the profile has there, and
# the one sizes.py lists under that name.
DIMENSIONS = [
    ("ThreadRadius", "X", ORIGIN, 2), ("ChamferAcross", "X", 1, 2), ("ChamferAlong", "Z", 2, 1),
    ("ShoulderFromFront", "Z", 3, ORIGIN), ("LargeRadius", "X", ORIGIN, 4), ("GrooveFromFront", "Z", 5, ORIGIN),
    ("GrooveFloorRadius", "X", ORIGIN, 6), ("GrooveWidth", "Z", 7, 6), ("Length", "Z", 9, ORIGIN)]
IN_LINE = [(5, 8)]  # points held one above the other: the large diameter is one size on both sides of the groove

# Other bars the saved job is tried on: sizes typed into the sketch in this order, the stock, threads per inch.
# The order matters: no diameter may pass its neighbour on the way.
TRIALS = {
    "a 0.625 bar": ([("GrooveFloorRadius", 0.21), ("ThreadRadius", 0.25), ("LargeRadius", 0.29)], 0.625, 13),
    "a 1.25 bar": ([("LargeRadius", 0.6), ("ThreadRadius", 0.5), ("GrooveFloorRadius", 0.5)], 1.25, 12)}

_report = open(os.environ["REPORT"], "w") if "REPORT" in os.environ else sys.stdout


def say(*words):
    print(*words, file=_report, flush=True)


# ----------------------------------------------------------------------------- the part

def constrain(sketch):
    """Hold every line of the profile and give it its dimensions. Raises unless nothing is left free."""
    last = len(PROFILE) - 1
    for line, (start, end) in enumerate(zip(PROFILE, PROFILE[1:] + PROFILE[:1], strict=True)):
        if start[1] == end[1]:
            sketch.addConstraint(Sketcher.Constraint("Horizontal", line))
        elif start[0] == end[0]:
            sketch.addConstraint(Sketcher.Constraint("Vertical", line))
    sketch.addConstraint(Sketcher.Constraint("Coincident", 0, 1, -1, 1))  # the front face's centre on the origin
    for first, second in IN_LINE:
        sketch.addConstraint(Sketcher.Constraint("Vertical", first, 1, second, 1))
    for name, axis, first, second in DIMENSIONS:
        coordinate = 0 if axis == "X" else 1
        ends = [(0.0, 0.0) if point is ORIGIN else PROFILE[point] for point in (first, second)]
        value = (ends[1][coordinate] - ends[0][coordinate]) * IN
        if value <= 0:
            raise ValueError(f"{name} must run from the smaller coordinate to the larger")
        if abs(value / IN - {known: size for known, size, _ in SKETCH}[name]) > 1e-9:
            raise ValueError(f"{name} is not the size sizes.py gives it")
        where = [(-1, 1) if point is ORIGIN else (min(point, last), 1) for point in (first, second)]
        index = sketch.addConstraint(Sketcher.Constraint("Distance" + ("X" if axis == "X" else "Y"), *where[0], *where[1], value))
        sketch.renameConstraint(index, name)
    free = sketch.solve()
    extra = [*getattr(sketch, "RedundantConstraints", []), *getattr(sketch, "ConflictingConstraints", [])]
    if free != 0 or extra:
        raise RuntimeError(f"the sketch is not fully constrained: {free} degrees of freedom, constraints over: {extra}")


def build(document):
    outline = make_parts.Profile(*PROFILE[0])
    for point in PROFILE[1:]:
        outline.line(*point)
    body = make_parts.new_body(document)
    make_parts.revolve(document, body, outline)
    constrain(document.getObject("Profile"))
    document.recompute()
    return body


# ----------------------------------------------------------------------------- the job

def faces(body, wanted):
    """Names of the faces whose (smallest, largest radius, back, front) in inches satisfy `wanted`."""
    found = []
    for number, face in enumerate(body.Shape.Faces, 1):
        radii = [(v.X ** 2 + v.Y ** 2) ** 0.5 / IN for v in face.Vertexes]
        depths = [v.Z / IN for v in face.Vertexes]
        if wanted(min(radii), max(radii), min(depths), max(depths)):
            found.append(f"Face{number}")
    return found


def remove_tool(document, controller):
    """Take a Tool Controller out of the document, with its ToolBit and everything that is drawn from."""
    parts = [controller, controller.Tool, *controller.Tool.OutListRecursive]
    names = [part.Name for part in parts]
    for body in [part for part in parts if part.TypeId == "PartDesign::Body"]:
        body.removeObjectsFromDocument()
    for name in names:
        if document.getObject(name) is not None:
            document.removeObject(name)


def make_job(document, body):
    """The job, its stock and tools, and the five operations in the order they are cut. With the GUI, their editors."""
    gui = FreeCAD.GuiUp
    FreeCAD.setActiveDocument(document.Name)
    if gui:
        import Path.Main.Gui.Job as JobGui
        import Path.Op.Gui.Base as PathOpGui
        import Path.Tool.Gui.Controller as ControllerGui

        from PathTurnScripts import (
            PathTurnFaceGui, PathTurnFinishGui, PathTurnGrooveGui, PathTurnRoughGui, PathTurnThreadGui)

        panels = {PathTurnFace: PathTurnFaceGui, PathTurnRough: PathTurnRoughGui, PathTurnFinish: PathTurnFinishGui,
                  PathTurnGroove: PathTurnGrooveGui, PathTurnThread: PathTurnThreadGui}
        job = JobGui.Create([body], openTaskPanel=False)
    else:
        job = PathJob.Create("Job", [body], None)
    for controller in list(job.Tools.Group):  # FreeCAD gives every job an endmill
        remove_tool(document, controller)
    job.Machine = MACHINE
    PathTurnStock.give_round_stock(job)
    job.Stock.Radius, job.Stock.Height = BAR / 2 * IN, (FACING - BACK) * IN

    def tool(**asked):
        controller = add_tool(job, **asked)
        if gui:
            ControllerGui.ViewProvider(controller.ViewObject)
        return controller

    # The operations are made while the job has one tool: with more, FreeCAD's GUI stops to ask which.
    insert = tool(bit="vnmg_mvjnr", number=2)
    document.recompute()
    made = []
    for module in (PathTurnFace, PathTurnRough, PathTurnFinish, PathTurnGroove, PathTurnThread):
        operation = module.Create(module.__name__.rsplit("PathTurn", 1)[-1], parentJob=job)
        operation.ToolController = insert
        if gui:
            operation.ViewObject.Proxy = PathOpGui.ViewProvider(operation.ViewObject, panels[module].Command.res)
            operation.ViewObject.Visibility = True
        made.append(operation)
    face, _, finish, groove, thread = made
    blade = tool(bit="grooving", number=4, Width=BLADE_MM)
    threading = tool(bit="threading", number=3, TipRadius=TIP * IN, Width=TOOTH * IN)
    groove.ToolController, thread.ToolController = blade, threading
    for controller, (rpm, feed) in zip((insert, blade, threading), SPEEDS.values(), strict=True):
        ensure_turning_spindle_properties(controller, face)
        controller.SpindleSpeed, controller.TurnFeedMode, controller.TurnFeedPerRev = rpm, "Per revolution", feed * IN
    document.recompute()
    model = job.Model.Group[0]

    def in_groove(low, high, back, front):
        return back > GROOVE[1] - 1e-6 and front < GROOVE[0] + 1e-6

    for name in faces(model, lambda *at: not in_groove(*at) and at[3] > BACK + 1e-6):
        finish.Proxy.addBase(finish, model, name)
    groove.Proxy.addBase(groove, model, *faces(model, lambda *at: in_groove(*at) and abs(at[1] - FLOOR / 2) < 1e-6))
    thread.Proxy.addBase(thread, model, *faces(model, lambda *at: abs(at[0] - THREAD / 2) < 1e-6 and at[1] - at[0] < 1e-6))
    thread.Proxy.setThread(thread, "Imperial", IN / PITCH, fit="2A")
    thread.SpringPasses, thread.Passes = 1, PASSES
    thread.setExpression("FinalDepth", None)
    thread.FinalDepth = AXIAL_MIN * IN
    return job, made


def compute(operations):
    """Run each operation in turn. What each one says: nothing, or why it was refused."""
    said = {}
    for operation in operations:
        try:
            operation.Proxy.execute(operation)
            said[operation.Label] = getattr(operation, "NotReached", "") and f"not reached: {operation.NotReached}"
        except Exception as error:  # noqa: BLE001  a refusal is what is being looked for
            said[operation.Label] = f"REFUSED: {error}"
    return said


def post(job, operations):
    processor = PostProcessorFactory.get_post_processor({"job": job, "operations": operations}, "prototrak")
    processor._machine = shipped_machine()
    ((_, text),) = processor.export2()
    return text


def files(job, operations):
    """The two files the sheet asks for, or why one cannot be posted."""
    out = {}
    for name, chosen in (("TURNPART", operations[:4]), ("DEEPTHRD", operations[4:])):
        try:
            out[name] = post(job, chosen)
        except Exception as error:  # noqa: BLE001
            out[name] = f"NOT POSTED: {error}"
    return out


def tell(what, said, posted):
    say(f"\n{what}")
    for label, words in said.items():
        say(f"  {label}: {words or 'computed'}")
    for name, text in posted.items():
        if text.startswith("NOT POSTED"):
            say(f"  {name}: {text}")
        else:
            kinds = [event.kind for event in events(text)]
            say(f"  {name}: {len(text.splitlines())} lines, {len(kinds)} events, the last {kinds[-3:]}")
            for line in text.splitlines():
                if line.startswith("(STOCK") or " G138 " in line:
                    say(f"    {line}")


# ----------------------------------------------------------------------------- tried on other bars

def picked(operation):
    """The radii and Z of the faces an operation was given, as the model has them now."""
    out = []
    for model, names in operation.Base:
        for name in names:
            box = model.Shape.getElement(name).BoundBox
            out.append((round(max(box.XMax, box.YMax) / IN, 4), round(box.ZMin / IN, 4), round(box.ZMax / IN, 4)))
    return out


def try_bar(document, job, operations, sizes, bar, pitch):
    """Type other sizes into the sketch and the stock, as the operator would, and compute and post again."""
    sketch, thread = document.getObject("Profile"), operations[-1]
    for name, radius in sizes:
        sketch.setDatum(name, FreeCAD.Units.Quantity(radius * IN, FreeCAD.Units.Length))
        document.recompute()
    if sketch.solve() != 0:
        raise RuntimeError("the sketch is no longer fully constrained")
    job.Stock.Radius = bar / 2 * IN
    thread.Proxy.setThread(thread, "Imperial", IN / pitch, size="", fit="2A")
    document.recompute()
    said = compute(operations)
    said["faces still picked"] = f"Finish {len(picked(operations[2]))}, Groove {picked(operations[3])}, Thread {picked(thread)}"
    return said, files(job, operations)


def main():
    gui = FreeCAD.GuiUp
    document = FreeCAD.newDocument(NAME, hidden=True) if gui else FreeCAD.newDocument(NAME)
    body = build(document)
    say(f"sketch: fully constrained, {len(DIMENSIONS)} dimensions:",
        ", ".join(f"{name} {document.Profile.getDatum(name).Value / IN:.4f}" for name, *_ in DIMENSIONS))
    job, operations = make_job(document, body)
    said = compute(operations)
    posted = files(job, operations)
    tell(f"as saved, a {BAR} bar", said, posted)
    if any(said.values()) or any(text.startswith("NOT POSTED") for text in posted.values()):
        raise RuntimeError("the job as saved does not compute and post: nothing written")
    if gui:
        make_parts.HERE = str(HERE)
        names = [job.Name, *(operation.Name for operation in operations)]
        path = make_parts.save(document, NAME)
        FreeCAD.closeDocument(document.Name)
        document = FreeCAD.openDocument(path, True)
        job, *operations = (document.getObject(name) for name in names)
        same = files(job, operations) == posted
        say(f"\nwrote {path}: opened again it posts {'the same two files' if same else 'SOMETHING ELSE'}")
        bare = [obj.Name for obj in (job, *job.Tools.Group, *operations) if not hasattr(obj.ViewObject.Proxy, "__class__")
                or isinstance(obj.ViewObject.Proxy, int)]
        say("editors attached to the job, its tools and operations:", "all" if not bare else f"MISSING on {bare}")
        say("tools:", ", ".join(f"T{controller.ToolNumber} {controller.Tool.Label}" for controller in job.Tools.Group))
    else:
        say("\nno GUI: nothing written. Run part.sh")
    for what, trial in TRIALS.items():
        tell(f"tried on {what}", *try_bar(document, job, operations, *trial))
    FreeCAD.closeDocument(document.Name)


try:
    main()
except Exception:  # noqa: BLE001  FreeCAD's GUI would show it in a window nobody sees
    say(traceback.format_exc())
say("done")
