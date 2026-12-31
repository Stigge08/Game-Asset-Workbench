"""Steering wheel shared by the vehicles that have one, on the bone `steering_wheel`."""
import math

from mathutils import Matrix, Vector

import vehicle_lib as VL


def wheel(v, STEER, COLUMN):
    """STEER is the centre of the rim, COLUMN the direction (fwd, up) square to it."""
    q = Vector((0, 0, 1)).rotation_difference(VL.W(*COLUMN).normalized()).to_matrix().to_4x4()
    turn = lambda o: (o.data.transform(Matrix.Translation(VL.W(*STEER)) @ q), o)[1]      # noqa: E731
    turn(v.ring("steering_rim", (0, 0, 0), 0.19, 0.0145, "up", "steering_wheel", "rubber", 28, 8))
    for i, a in enumerate((0, 180, 270)):                                              # left, right, bottom
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        for o in (-0.014, 0.014):
            turn(v.pipe(f"steering_spoke_{i}{o}", [(s_ * 0.045 + c * o, -0.022, c * 0.045 - s_ * o), (s_ * 0.110 + c * o, -0.012, c * 0.110 - s_ * o), (s_ * 0.184 + c * o * 0.7, 0, c * 0.184 - s_ * o * 0.7)], 0.0055, "steering_wheel", "dark", 7))
    turn(v.turned("steering_hub", (0, -0.045, 0), [(0.032, -0.02), (0.050, 0), (0.054, 0.022), (0.048, 0.034), (0.030, 0.038), (0, 0.039)], (0, 1, 0), "steering_wheel", "dark", 24))
