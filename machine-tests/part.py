"""Build the round's part and try its operations, so that what CHECKLIST.md asks for is known to work.

    <FreeCAD's freecadcmd> machine-tests/part.py

Writes machine-tests/round6_part.FCStd: the body alone, for the operator to set up in FreeCAD. The job made from it here
only prints what generate.py and the checklist rest on; its tools' sizes are guesses. The fork is expected beside
this repository, in ../TurningAddon, and installed in FreeCAD.
"""

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORK = HERE.parent.parent / "TurningAddon"
sys.path[:0] = [str(FORK / "tests" / folder) for folder in ("freecad", "protolathe", "fixtures")]

os.environ["PARTS"] = "none"  # make_parts builds the fork's fixtures when it is imported: none of them

import FreeCAD  # noqa: E402
import make_parts  # noqa: E402
import Part  # noqa: E402
import Path.Main.Job as PathJob  # noqa: E402
from jobs import MACHINE, add_tool, shipped_machine  # noqa: E402
from Path.Post.Processor import PostProcessorFactory  # noqa: E402

from PathTurnScripts import (  # noqa: E402
    PathTurnFace, PathTurnFinish, PathTurnGroove, PathTurnRough, PathTurnStock, PathTurnThread)
from PathTurnScripts.PathTurnBase import ensure_turning_spindle_properties  # noqa: E402
from protolathe.converter import events  # noqa: E402

IN = 25.4
BAR, FACING = 0.9, 0.02
THREAD, LARGE, FLOOR = 0.742, 0.85, 0.65  # diameters
CHAMFER, SHOULDER, BACK = 0.06, -0.9, -1.4
GROOVE = (-1.05, -1.3)
AXIAL_MIN = -0.7  # how far the threading tool may go: 0.2 in front of the shoulder
TOOTH = 0.11  # the threading insert's width, as the operator measured it

PROFILE = [(0, 0), (THREAD / 2 - CHAMFER, 0), (THREAD / 2, -CHAMFER), (THREAD / 2, SHOULDER), (LARGE / 2, SHOULDER),
           (LARGE / 2, GROOVE[0]), (FLOOR / 2, GROOVE[0]), (FLOOR / 2, GROOVE[1]), (LARGE / 2, GROOVE[1]),
           (LARGE / 2, BACK), (0, BACK)]


def build():
    document = FreeCAD.newDocument("round6_part")
    outline = make_parts.Profile(*PROFILE[0])
    for point in PROFILE[1:]:
        outline.line(*point)
    make_parts.revolve(document, make_parts.new_body(document), outline)
    make_parts.HERE = str(HERE)
    make_parts.save(document, "round6_part")
    return document


def faces(body, wanted):
    """Names of the faces whose (smallest, largest radius, back, front) in inches satisfy `wanted`."""
    found = []
    for number, face in enumerate(body.Shape.Faces, 1):
        radii = [(v.X ** 2 + v.Y ** 2) ** 0.5 / IN for v in face.Vertexes]
        depths = [v.Z / IN for v in face.Vertexes]
        if wanted(min(radii), max(radii), min(depths), max(depths)):
            found.append(f"Face{number}")
    return found


def post(job, operations):
    processor = PostProcessorFactory.get_post_processor({"job": job, "operations": operations}, "prototrak")
    processor._machine = shipped_machine()
    ((_, text),) = processor.export2()
    return text.replace("\r\n", "\n")


def main(tpi, width=0.0866, tip=0.0025):
    document = FreeCAD.getDocument("round6_part") if "round6_part" in FreeCAD.listDocuments() else build()
    job = PathJob.Create("Job", [document.Body], None)
    job.Machine = MACHINE
    insert = add_tool(job, bit="vnmg_mvjnr", number=2)
    PathTurnStock.give_round_stock(job)
    job.Stock.Radius, job.Stock.Height = BAR / 2 * IN, (FACING - BACK) * IN
    blade = add_tool(job, bit="grooving", number=4, Width=width * IN)
    threading = add_tool(job, bit="threading", number=3, TipRadius=tip * IN, Width=TOOTH * IN)
    document.recompute()
    body = job.Model.Group[0]

    def add(module, tool):
        operation = module.Create(module.__name__.rsplit("PathTurn", 1)[-1], parentJob=job)
        operation.ToolController = tool
        return operation

    face, rough = add(PathTurnFace, insert), add(PathTurnRough, insert)
    finish, groove, thread = add(PathTurnFinish, insert), add(PathTurnGroove, blade), add(PathTurnThread, threading)
    for tool, rpm, feed in ((insert, 1000, 0.005), (blade, 400, 0.002), (threading, 300, 0.005)):
        ensure_turning_spindle_properties(tool, face)
        tool.SpindleSpeed, tool.TurnFeedMode, tool.TurnFeedPerRev = rpm, "Per revolution", feed * IN
    in_groove = lambda low, high, back, front: back > GROOVE[1] - 1e-6 and front < GROOVE[0] + 1e-6  # noqa: E731
    for name in faces(body, lambda *at: not in_groove(*at) and at[3] > BACK + 1e-6):
        finish.Proxy.addBase(finish, body, name)
    groove.Proxy.addBase(groove, body, *faces(body, lambda *at: in_groove(*at) and abs(at[1] - FLOOR / 2) < 1e-6))
    thread.Proxy.addBase(thread, body, *faces(body, lambda *at: abs(at[0] - THREAD / 2) < 1e-6 and at[1] - at[0] < 1e-6))
    thread.Proxy.setThread(thread, "Imperial", IN / tpi, fit="2A")
    thread.SpringPasses, thread.Passes = 1, 16
    thread.setExpression("FinalDepth", None)
    thread.FinalDepth = AXIAL_MIN * IN
    for operation in (face, rough, finish, groove, thread):
        operation.Proxy.execute(operation)
        if hasattr(operation, "NotReached"):
            print("=", operation.Label, "not reached:", repr(operation.NotReached))
    print("= finish faces", finish.Base[0][1], "depths of cut", rough.PassOffset, "thread", thread.Proxy.face_summary(thread))
    files = {"R6A": post(job, [face, rough, finish, groove]), "R6B": post(job, [thread])}
    for name, text in files.items():
        found = events(text)
        print(f"= {name}: {len(found)} events, {[event.kind for event in found][-8:]}")
    return files


if True:  # freecadcmd does not call a script __main__
    out = Path(os.environ["OUT"]) if "OUT" in os.environ else None
    for tpi in (10, 12):
        for name, text in main(tpi).items():
            if out:
                (out / f"{name}_{tpi}.txt").write_text(text)
