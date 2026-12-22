"""weapon.grenade_generic: generic fragmentation hand grenade blockout (grenade slot).

Run: npm run blender -- art/weapons/grenade_generic/scripts/build.py

Body 6.4 cm wide and 9 cm tall with the fuze, safety lever (spoon) along the body and a pull
ring. The grip node is the body centre. The fuze points along grip up (out of the top of the
fist, between thumb and index), so a hand on socket_hand_r holds it as a grenade is held; the
lever lies along the fingers. 0.1.2: built along forward, then turned fuze-up (08b reach search:
the stowed grenade must be taken with the fingers wrapping it against the body).
"""
import sys
from pathlib import Path

ASSET = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ASSET.parent / "_shared"))
import weapon_lib as WL  # noqa: E402


def main():
    w = WL.Weapon("grenade_generic", ASSET)
    w.material("metal", (0.20, 0.21, 0.15), 0.7, 0.1)
    w.material("polymer", (0.06, 0.06, 0.055), 0.5, 0.6)
    # Weapon space here: fwd = fuze axis (top of the grenade).
    w.sphere("body", (0.0, 0.0), 0.032, scale=(1.12, 1.0, 1.0), segs=16)
    w.cyl("fuze", (0.034, 0.0), (0.052, 0.0), 0.011, "polymer", segs=12)
    w.box("lever", (0.014, -0.034), (0.060, 0.005, 0.016), "polymer", bevel=0.001)   # spoon along the body
    w.cyl("pin_ring", (0.046, 0.010, 0.014), (0.046, 0.010, 0.018), 0.011, "polymer", segs=12, r2=0.011, cap=False)
    w.node("fuze", (0.052, 0.0))
    # Turn everything about the left axis so the fuze (built along forward) points up.
    import bpy
    from mathutils import Matrix
    turn = Matrix.Rotation(1.5707963, 4, "X").inverted()       # Blender -Y (fwd) -> +Z (up)
    for o in bpy.data.objects:
        if o.parent is w.root and o is not w.nodes["grip"]:
            o.matrix_world = turn @ o.matrix_world
    b = w.bounds()
    tris = w.triangles()
    w.render("grenade_generic_blockout")
    w.save()
    w.export_glb(tex=1024)
    w.manifest("weapon.grenade_generic", "0.1.2", "grenade", {
        "envelope": b, "nodeFrames": w.node_frames(), "triangles": tris})
    print(f"[grenade_generic] tris {tris} bounds {b}", flush=True)


main()
