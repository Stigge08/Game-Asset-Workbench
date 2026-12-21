"""weapon.pistol_generic: generic, unbranded 9 mm service pistol blockout (light slot).

Run: npm run blender -- art/weapons/pistol_generic/scripts/build.py

Reference dimensions (typical polymer-frame service pistol; no specific product): length
18.5 cm, height 13.5 cm with the magazine, width 3 cm, grip raked 18 deg, bore 5 cm above the
grip centre. The magazine leaves down the grip axis; the slide travels back 7 cm.
"""
import math
import sys
from pathlib import Path

ASSET = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ASSET.parent / "_shared"))
import weapon_lib as WL  # noqa: E402

GRIP_ANGLE = 18.0
BORE = 0.050


def main():
    w = WL.Weapon("pistol_generic", ASSET)
    w.material("metal", (0.035, 0.035, 0.034), 0.45, 0.6)
    w.material("polymer", (0.045, 0.043, 0.040), 0.75)
    s, c = math.sin(math.radians(GRIP_ANGLE)), math.cos(math.radians(GRIP_ANGLE))
    axis = (s, c)                                           # handle axis (fwd, up), bottom -> top

    w.box("grip_frame", (0.0, 0.0), (0.032, 0.095, 0.029), "polymer", bevel=0.004, tilt_deg=GRIP_ANGLE)
    w.box("frame", (0.055, 0.031), (0.150, 0.020, 0.025), "polymer", bevel=0.003)
    w.box("trigger_guard", (0.042, 0.012), (0.048, 0.006, 0.012), "polymer", bevel=0.001)
    w.box("trigger", (0.030, 0.020), (0.006, 0.018, 0.006), "polymer", bevel=0.0)
    w.box("beavertail", (-0.026, 0.036), (0.018, 0.010, 0.026), "polymer", bevel=0.002)

    w.node("slide", (0.0475, 0.0575))
    w.box("slide_body", (0.0475, 0.0575), (0.185, 0.031, 0.024), parent="slide", bevel=0.003)
    w.box("sight_front", (0.130, 0.076), (0.006, 0.006, 0.004), parent="slide", bevel=0.0)
    w.box("sight_rear", (-0.035, 0.076), (0.008, 0.007, 0.018), parent="slide", bevel=0.0)

    w.node("muzzle", (0.140, BORE))
    w.node("sight", (-0.040, 0.079))
    # Support hand: thumbs-forward two-handed grip, the left palm on the grip's left side.
    w.node("support_hand", (0.004, -0.004, 0.030))
    # Magazine: frame at the bottom of the grip, its up along the grip axis (inserted upward).
    bottom = (-axis[0] * 0.050, -axis[1] * 0.050)
    w.node("magazine", bottom, fwd=(c, -s, 0), up=(s, c, 0))
    inside = (bottom[0] + axis[0] * 0.042, bottom[1] + axis[1] * 0.042)
    w.box("magazine_body", inside, (0.024, 0.088, 0.021), "metal", parent="magazine", bevel=0.001, tilt_deg=GRIP_ANGLE)
    pad = (bottom[0] - axis[0] * 0.004, bottom[1] - axis[1] * 0.004)
    w.box("magazine_base", pad, (0.036, 0.008, 0.030), "polymer", parent="magazine", bevel=0.002, tilt_deg=GRIP_ANGLE)

    b = w.bounds()
    tris = w.triangles()
    w.render("pistol_generic_blockout")
    w.save()
    w.export_glb(tex=1024)
    w.manifest("weapon.pistol_generic", "0.1.0", "light", {
        "envelope": b,
        "referenceDimensions": {"gripAngleDeg": GRIP_ANGLE, "boreAboveGripM": BORE, "slideTravelM": 0.07,
                                "magazineTravel": "out along the grip axis (-up of the magazine node)"},
        "nodeFrames": w.node_frames(), "triangles": tris})
    print(f"[pistol_generic] tris {tris} bounds {b}", flush=True)


main()
