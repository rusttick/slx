"""Post the round's programs that must come from the TurningAddon fork itself.

    <FreeCAD's freecadcmd> machine-tests/posted.py

Writes machine-tests/posted/*.CAM exactly as the fork's post processor returns them. The fork
is expected beside this repository, in ../TurningAddon, and installed in FreeCAD. Run it again
when the fork's output changes, then run generate.py.

D5   Turn Finish and a Turn Thread, 1-8 UNC-2A on a face of fixture thread_od, with an R0.02
     fillet added between the lead-in chamfer and the thread blank. The thread is a G138.
D5A  the Turn Finish alone; D5B the Turn Thread alone; D5C the Turn Thread alone as a G92.
D7   the fork's golden roughing program for fixture c2_profile.
"""

import functools
import shutil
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

from PathTurnScripts import PathTurnFinish, PathTurnThread  # noqa: E402

IN = 25.4
BLANK = 0.9905 / 2 * IN  # radius of the thread blank


def circle(shape, radius, z):
    """Name of the circular edge at that radius and Z."""
    return next(f"Edge{i}" for i, edge in enumerate(shape.Edges, 1)
                if isinstance(edge.Curve, Part.Circle) and abs(edge.Curve.Radius - radius) < 1e-6
                and abs(edge.Curve.Center.z - z) < 1e-6)


def cylinder(shape, radius):
    """Name of the cylinder face of that radius."""
    return next(f"Face{i}" for i, face in enumerate(shape.Faces, 1)
                if isinstance(face.Surface, Part.Cylinder) and abs(face.Surface.Radius - radius) < 1e-6)


def post(job, operations, thread_cycle=None):
    """The program for those operations; with a thread cycle named, as a control taking that cycle would get it."""
    processor = PostProcessorFactory.get_post_processor({"job": job, "operations": operations}, "prototrak")
    processor._machine = shipped_machine()
    names = type(processor)._convert.__globals__  # the post's own module, which FreeCAD loads unregistered
    profile = names["Machine"]
    if thread_cycle:
        names["Machine"] = functools.partial(profile, thread_cycle=thread_cycle)
    try:
        ((_, text),) = processor.export2()
    finally:
        names["Machine"] = profile
    return text


def d5():
    document = open_fixture("thread_od")
    body, revolution = document.getObject("Body"), document.getObject("Revolution")
    fillet = body.newObject("PartDesign::Fillet", "Fillet")
    fillet.Base = (revolution, [circle(revolution.Shape, BLANK, -0.07 * IN)])
    fillet.Radius = 0.02 * IN
    document.recompute()

    job, turning = make_job(document)
    job.Machine = MACHINE
    finish = PathTurnFinish.Create("TurnFinish", parentJob=job)
    finish.ToolController = turning
    set_limit(finish, "FinalDepth", -1.0 * IN)
    finish.Proxy.execute(finish)
    turning.TurnFeedMode = "Per revolution"
    turning.TurnFeedPerRev = 0.004 * IN
    turning.TurnSpindleMode = "CSS"
    turning.TurnSurfaceSpeed = 120.0  # m/min
    turning.TurnMaxSpindleSpeed = 2500

    threading = add_tool(job, bit="threading", number=12, TipRadius=0.4)  # mm: an insert made for 8 TPI
    threading.SpindleSpeed = 300
    thread = PathTurnThread.Create("TurnThread", parentJob=job)
    thread.ToolController = threading
    thread.SpringPasses = 1
    model = job.Model.Group[0]
    thread.Proxy.addBase(thread, model, cylinder(model.Shape, BLANK))
    thread.Proxy.setThread(thread, "Imperial", IN / 8, fit="2A")
    thread.Proxy.execute(thread)

    programs = {"D5": post(job, [finish, thread]), "D5A": post(job, [finish]), "D5B": post(job, [thread]),
                "D5C": post(job, [thread], thread_cycle="G92")}
    FreeCAD.closeDocument(document.Name)
    return programs


OUT.mkdir(exist_ok=True)
for name, text in d5().items():
    (OUT / f"{name}.CAM").write_bytes(text.encode("ascii"))
shutil.copyfile(FORK / "tests" / "freecad" / "golden" / "c2_rough.CAM", OUT / "D7.CAM")
print("wrote", ", ".join(sorted(path.name for path in OUT.iterdir())), flush=True)
