"""The turned part as turned_part.FCStd holds it: read by part.py, which builds it, and by generate.py, which describes it.

Inches. Standard library only. The operator fits the file to the bar at hand, so these are where it starts, not what is cut.
"""

BAR, FACING = 0.9, 0.02  # the bar's diameter, and what is faced off its end
THREAD, LARGE, FLOOR = 0.742, 0.85, 0.65  # diameters
CHAMFER, SHOULDER, BACK = 0.06, -0.9, -1.4  # Z from the front face
GROOVE = (-1.05, -1.3)  # its front and back wall
AXIAL_MIN = -0.7  # how far the threading tool may go: 0.2 in front of the shoulder
TOOTH = 0.11  # the threading insert's width, as the operator measured it
BLADE_MM = 2.2  # the A2 cut-off insert
TIP = 0.0025  # the threading insert's tip radius, a guess
PITCH, PASSES = 10, 16  # threads per inch

# RPM and inches per revolution, as the job was tried.
SPEEDS = {"insert": (1000, 0.005), "blade": (400, 0.002), "threading": (300, 0.005)}

# The sketch's dimensions: name, value, what it is. Diameters are held as radii.
SKETCH = (
    ("ThreadRadius", THREAD / 2, "half the diameter that is threaded"),
    ("ChamferAcross", CHAMFER, "the chamfer, on the radius"),
    ("ChamferAlong", CHAMFER, "the chamfer, along Z"),
    ("ShoulderFromFront", -SHOULDER, "the shoulder behind the thread, from the front face"),
    ("LargeRadius", LARGE / 2, "half the large diameter, the same on both sides of the groove"),
    ("GrooveFromFront", -GROOVE[0], "the groove's front wall, from the front face"),
    ("GrooveFloorRadius", FLOOR / 2, "half the diameter of the groove's floor"),
    ("GrooveWidth", GROOVE[0] - GROOVE[1], "the groove, wall to wall"),
    ("Length", -BACK, "the part, front face to back"),
)
