"""weapon.launcher_generic: generic, unbranded shoulder-fired tube launcher blockout (heavy slot).

Run: npm run blender -- art/weapons/launcher_generic/scripts/build.py

Proportions follow the stowed-launcher reference sheet (a single olive tube carried diagonally
on the back, larger end caps at both ends); dimensions are typical of an 84 mm class tube with
no specific product: length 1.00 m, tube 8.4 cm, end caps 11 cm. Rear pistol grip with trigger
housing, front grip for the support hand, folding sight on the left, shoulder contact under the
tube behind the grip. Single shot: no magazine.
"""
import math
import sys
from pathlib import Path

ASSET = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ASSET.parent / "_shared"))
import weapon_lib as WL  # noqa: E402

GRIP_ANGLE = 18.0
AXIS = 0.098            # tube axis above the grip centre
R = 0.042


def main():
    w = WL.Weapon("launcher_generic", ASSET)
    w.material("metal", (0.05, 0.05, 0.045), 0.55, 0.3)
    w.material("polymer", (0.17, 0.18, 0.11), 0.7)      # olive drab tube (reference sheet)
    w.tube("tube", (-0.50, AXIS), (0.34, AXIS), R, R - 0.004, "polymer", segs=24)
    w.tube("cap_front", (0.34, AXIS), (0.40, AXIS), 0.055, 0.046, "metal", segs=24)
    w.tube("cap_rear", (-0.60, AXIS), (-0.50, AXIS), 0.056, 0.047, "metal", segs=24)
    for i, f in enumerate((-0.35, 0.05, 0.25)):
        w.tube(f"band_{i}", (f, AXIS), (f + 0.025, AXIS), R + 0.004, R - 0.001, "metal", segs=24)
    w.box("grip_housing", (0.015, 0.058), (0.090, 0.030, 0.030), "metal", bevel=0.003)
    w.box("pistol_grip", (0.0, 0.0), (0.034, 0.100, 0.030), "metal", bevel=0.004, tilt_deg=GRIP_ANGLE)
    w.box("trigger", (0.040, 0.028), (0.008, 0.022, 0.008), "metal", bevel=0.0)
    w.box("front_grip", (0.220, 0.020), (0.032, 0.080, 0.030), "metal", bevel=0.004, tilt_deg=8.0)
    w.box("front_grip_mount", (0.220, 0.058), (0.050, 0.020, 0.030), "metal", bevel=0.002)
    w.box("sight", (0.030, AXIS + 0.030, 0.050), (0.060, 0.050, 0.014), "metal", bevel=0.002)
    w.box("shoulder_pad", (-0.120, AXIS - R - 0.008), (0.120, 0.016, 0.040), "metal", bevel=0.003)

    w.node("muzzle", (0.40, AXIS))
    w.node("support_hand", (0.220, 0.020))
    w.node("stock_butt", (-0.120, AXIS - R - 0.016))      # shoulder contact under the tube
    w.node("sight", (0.000, AXIS + 0.045, 0.050))

    b = w.bounds()
    tris = w.triangles()
    w.render("launcher_generic_blockout")
    w.save()
    w.export_glb(tex=1024)
    w.manifest("weapon.launcher_generic", "0.1.0", "heavy", {
        "envelope": b,
        "referenceDimensions": {"gripAngleDeg": GRIP_ANGLE, "tubeAxisAboveGripM": AXIS, "tubeDiameterM": 2 * R,
                                "lengthM": 1.0, "singleShot": True},
        "nodeFrames": w.node_frames(), "triangles": tris})
    print(f"[launcher_generic] tris {tris} bounds {b}", flush=True)


main()
