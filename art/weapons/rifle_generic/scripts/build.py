"""weapon.rifle_generic: generic, unbranded carbine blockout (medium slot).

Run: npm run blender -- art/weapons/rifle_generic/scripts/build.py

Reference dimensions (typical 5.56 mm carbine with a 37 cm barrel; no specific product):
overall 84.5 cm with the stock in its middle position, length of pull 33 cm, pistol grip
raked 18 deg, bore 9.2 cm above the grip centre, red-dot sight line 15 cm above it.
The magazine leaves downward and slightly forward from its well; the charging handle slides
back 6 cm. Weapon space is (fwd, up, left) from the grip node (see weapon_lib).
"""
import math
import sys
from pathlib import Path

ASSET = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ASSET.parent / "_shared"))
import weapon_lib as WL  # noqa: E402

GRIP_ANGLE = 18.0
BORE = 0.092


def main():
    w = WL.Weapon("rifle_generic", ASSET)
    w.material("metal", (0.035, 0.035, 0.033), 0.45, 0.6)
    w.material("polymer", (0.10, 0.09, 0.07), 0.8)
    s, c = math.sin(math.radians(GRIP_ANGLE)), math.cos(math.radians(GRIP_ANGLE))

    # Pistol grip: handle centred on the grip node, top raked forward.
    w.box("pistol_grip", (0.0, 0.0), (0.033, 0.105, 0.030), "polymer", bevel=0.004, tilt_deg=GRIP_ANGLE)
    # Lower receiver, magazine well, trigger guard and trigger.
    w.box("lower_receiver", (0.060, 0.070), (0.200, 0.034, 0.030))
    w.box("magwell", (0.108, 0.040), (0.078, 0.048, 0.034))
    w.box("trigger_guard", (0.040, 0.040), (0.070, 0.005, 0.012), bevel=0.001)
    w.box("trigger", (0.036, 0.047), (0.006, 0.020, 0.006), bevel=0.0)
    # Upper receiver with a top rail, red-dot sight.
    w.box("upper_receiver", (0.070, 0.102), (0.220, 0.032, 0.028))
    w.box("top_rail", (0.120, 0.123), (0.320, 0.009, 0.022), bevel=0.001)
    w.box("optic_base", (0.070, 0.132), (0.050, 0.012, 0.030))
    w.cyl("optic_body", (0.040, 0.150), (0.100, 0.150), 0.019, segs=16)
    w.cyl("optic_lens", (0.098, 0.150), (0.101, 0.150), 0.016, "polymer", segs=16)
    # Handguard, barrel, front sight, muzzle device.
    w.cyl("handguard", (0.180, BORE), (0.430, BORE), 0.024, "metal", segs=8)
    w.cyl("barrel", (0.430, BORE), (0.515, BORE), 0.0095, segs=12)
    w.box("front_sight", (0.415, 0.130), (0.012, 0.022, 0.010), bevel=0.001)
    w.cyl("muzzle_device", (0.515, BORE), (0.545, BORE), 0.012, segs=12)
    # Buffer tube and stock.
    w.cyl("buffer_tube", (-0.040, BORE), (-0.215, BORE), 0.015, segs=12)
    w.box("stock", (-0.225, 0.078), (0.140, 0.088, 0.040), "polymer", bevel=0.004)
    w.box("butt_pad", (-0.292, 0.075), (0.008, 0.105, 0.042), "polymer", bevel=0.003)

    # Nodes (asset contract section 3 "Weapon nodes").
    w.node("muzzle", (0.545, BORE))
    w.node("support_hand", (0.300, BORE - 0.026))        # under the handguard; palm up
    w.node("stock_butt", (-0.296, 0.075))                # centre of the butt pad, on the shoulder
    w.node("sight", (0.100, 0.150))                      # sight line (eye looks along +fwd)
    w.node("magazine", (0.108, 0.020))                   # feed lips at the bottom of the well
    w.box("magazine_body", (0.112, -0.055), (0.068, 0.150, 0.024), "polymer", parent="magazine",
          bevel=0.003, tilt_deg=-12.0)
    w.box("magazine_base", (0.128, -0.132), (0.074, 0.010, 0.028), "polymer", parent="magazine", tilt_deg=-12.0)
    w.node("charging_handle", (-0.025, 0.112))
    w.box("charging_handle_t", (-0.030, 0.112), (0.022, 0.008, 0.050), parent="charging_handle", bevel=0.001)

    b = w.bounds()
    tris = w.triangles()
    w.render("rifle_generic_blockout")
    w.save()
    w.export_glb(tex=1024)
    frames = w.node_frames()
    w.manifest("weapon.rifle_generic", "0.1.0", "medium", {
        "envelope": b,
        "referenceDimensions": {"gripAngleDeg": GRIP_ANGLE, "boreAboveGripM": BORE,
                                "sightAboveGripM": 0.150, "lengthOfPullM": round(0.036 + 0.296, 3),
                                "magazineTravel": "out along -up, 12 deg forward of the well axis",
                                "chargingHandleTravelM": 0.06},
        "nodeFrames": frames,
        "triangles": tris})
    print(f"[rifle_generic] tris {tris} bounds {b}", flush=True)


main()
