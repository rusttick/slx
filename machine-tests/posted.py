"""Post the round's programs that must come from the TurningAddon fork itself.

    <FreeCAD's freecadcmd> machine-tests/posted.py

Writes machine-tests/posted/*.CAM exactly as the fork's post processor returns them. The fork
is expected beside this repository, in ../TurningAddon, and installed in FreeCAD. Run it again
when the fork's output changes, then run generate.py.

STUD     a whole stud, fixture thread_od: face, rough, groove, finish and a 1-8 UNC-2A thread.
ARCPROF  fixture c2_profile with the tool that has cut so far, T2 with a 0.8 mm nose: face, rough and finish.
         Both kinds of arc and a face cut from the centre out.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORK = HERE.parent.parent / "TurningAddon"
OUT = HERE / "posted"
sys.path[:0] = [str(FORK / "tests" / "freecad"), str(FORK / "tests" / "protolathe")]

import FreeCAD  # noqa: E402
import Part  # noqa: E402
from jobs import MACHINE, add_tool, make_job, open_fixture, set_limit, shipped_machine  # noqa: E402
from Path.Post.Processor import PostProcessorFactory  # noqa: E402

from PathTurnScripts import (  # noqa: E402
    PathTurnFace, PathTurnFinish, PathTurnGroove, PathTurnRough, PathTurnThread)

IN = 25.4


def cylinder(shape, radius):
    """Name of the cylinder face of that radius."""
    return next(f"Face{i}" for i, face in enumerate(shape.Faces, 1)
                if isinstance(face.Surface, Part.Cylinder) and abs(face.Surface.Radius - radius) < 1e-6)


def stud():
    document = open_fixture("thread_od")
    job, _ = make_job(document)
    job.Machine = MACHINE
    turning = add_tool(job, bit="vnmg_mvjnr", number=10)
    grooving = add_tool(job, bit="grooving", number=13)
    threading = add_tool(job, bit="threading", number=12, TipRadius=0.4)  # mm: an insert made for 8 TPI
    model = job.Model.Group[0]

    def add(module, tool):
        operation = module.Create(module.__name__.rsplit("PathTurn", 1)[-1], parentJob=job)
        operation.ToolController = tool
        return operation

    face, rough = add(PathTurnFace, turning), add(PathTurnRough, turning)
    groove, finish, thread = add(PathTurnGroove, grooving), add(PathTurnFinish, turning), add(PathTurnThread, threading)
    groove.Proxy.addBase(groove, model, cylinder(model.Shape, 0.41 * IN))
    set_limit(finish, "FinalDepth", -1.0 * IN)
    face.Proxy.execute(face)  # gives the tools their turning settings
    for tool, feed in ((turning, 0.006), (grooving, 0.002)):
        from PathTurnScripts.PathTurnBase import ensure_turning_spindle_properties
        ensure_turning_spindle_properties(tool, face)
        tool.SpindleSpeed, tool.TurnFeedMode, tool.TurnFeedPerRev = 600, "Per revolution", feed * IN
    threading.SpindleSpeed = 300
    thread.SpringPasses = 1
    thread.Proxy.addBase(thread, model, cylinder(model.Shape, 0.9905 / 2 * IN))
    thread.Proxy.setThread(thread, "Imperial", IN / 8, fit="2A")
    operations = [face, rough, groove, finish, thread]
    for operation in operations:
        operation.Proxy.execute(operation)
    processor = PostProcessorFactory.get_post_processor({"job": job, "operations": operations}, "prototrak")
    processor._machine = shipped_machine()
    ((_, text),) = processor.export2()
    FreeCAD.closeDocument(document.Name)
    return text


def arc_profile():
    from PathTurnScripts.PathTurnBase import ensure_turning_spindle_properties

    document = open_fixture("c2_profile")
    job, _ = make_job(document)
    job.Machine = MACHINE
    tool = add_tool(job, bit="vnmg_mvjnr", number=2)
    operations = []
    for module in (PathTurnFace, PathTurnRough, PathTurnFinish):
        operation = module.Create(module.__name__.rsplit("PathTurn", 1)[-1], parentJob=job)
        operation.ToolController = tool
        operations.append(operation)
    operations[0].Proxy.execute(operations[0])  # gives the tool its turning settings
    ensure_turning_spindle_properties(tool, operations[0])
    tool.SpindleSpeed, tool.TurnFeedMode, tool.TurnFeedPerRev = 1000, "Per revolution", 0.005 * IN
    for operation in operations:
        operation.Proxy.execute(operation)
    box = job.Stock.Shape.BoundBox
    print(f"ARCPROF stock: diameter {box.XLength / IN:.4f}, Z {box.ZMin / IN:.4f} to {box.ZMax / IN:.4f}")
    print("ARCPROF not reached:", repr(operations[1].NotReached))
    processor = PostProcessorFactory.get_post_processor({"job": job, "operations": operations}, "prototrak")
    processor._machine = shipped_machine()
    ((_, text),) = processor.export2()
    FreeCAD.closeDocument(document.Name)
    return text


OUT.mkdir(exist_ok=True)
(OUT / "STUD.CAM").write_bytes(stud().encode("ascii"))
(OUT / "ARCPROF.CAM").write_bytes(arc_profile().encode("ascii"))
print("wrote", ", ".join(sorted(path.name for path in OUT.iterdir())), flush=True)
