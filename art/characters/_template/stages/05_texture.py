"""Stage 05 - procedural textures for a humanoid character (base colour and ORM per texture set).

    npm run char -- <character> --stage 05

Everything is generated here from our own noise functions and the stage 04 bakes; nothing is
painted from or projected out of the reference sheets.

Pass 05a:
  1. Per texture set (skin, cloth, gear) on the shared "atlas" UVs, at 2048 (the shipping size):
       - the current material colours (09's base colour bake: MPFB CC0 skin, flat gear colours)
       - rest-pose world position (float, so 3D noise has no UV seams) and a material ID
       - AO and curvature from the stage 04 masters
  2. A generic multi-tone camouflage (our own design: tan ground, sand, brown and olive
     patches, small dark blots, light specks) on the shirt, pants, carrier and helmet cover,
     in 3D noise on the rest position, so it runs across seams.
  3. Weathering in linear colour: cavity dirt from AO; fading and fraying on convex edges
     from curvature; a dust coat on the gear; mud rising from the boots (dense to the ankle,
     patchy to the knee); dirt smudges on the forearms; stubble on the lower face.
  4. Roughness per material with fabric, dust, mud and edge-polish variation; metalness 0
     (all hardware is polymer). Packed as ORM: R = AO, G = roughness, B = metalness.
  5. Output: textures_master/<set>_basecolor.png (RGBA, alpha for brows, lashes and hair
     cards) and textures_master/<set>_orm.png. Stage 09 uses them in place of its placeholder
     bake. Review renders with the textures applied: renders/05a_*.png.

Output: textures_master/*_basecolor.png, *_orm.png, renders/05a_*.png, renders/05_texture_report.json
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import hair_detail as HD  # noqa: E402
import skin_detail as SD  # noqa: E402
import skin_layout as SL  # noqa: E402
import class_wear as CW  # noqa: E402
import common as C  # noqa: E402

_spec = importlib.util.spec_from_file_location("lod09", HERE / "09_lod_export.py")
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)          # helpers only: 09 runs main() under __main__

PASS = "05c"
TEX = 2048
MASTER = C.ASSET_DIR / "textures_master"

# roughness per material (metalness is 0 everywhere: buckles, mags and the holster are polymer)
ROUGH = {
    "body.body": 0.70, "body.low-poly": 0.08, "body.eyebrow001": 0.60, "body.eyelashes01": 0.60, "M_hair": 0.80,
    "M_clothing": 0.93, "M_carrier": 0.86, "M_pouch": 0.86, "M_webbing": 0.86, "M_patch": 0.97,
    "M_helmet": 0.82, "M_hardware": 0.55, "M_sole": 0.88, "M_boot": 0.80, "M_glove": 0.68,
    "M_glove_guard": 0.55, "M_headset": 0.55, "M_holster": 0.45, "M_padcap": 0.62, "M_magazine": 0.45,
}
SKIN_GAIN = 2.2
BOOT = tuple(x * 1.25 for x in C.OUTFIT["colors"]["leather"]) if C.REBEL else (0.30, 0.235, 0.175)
BROW = tuple(C.CHARACTER["look"]["brow_srgb"])               # sRGB brows (character.json)
SKIN_TARGET = tuple(C.CHARACTER["look"]["skin_target_srgb"])  # sRGB mean of the skin (character.json)
ROUGH.update({"M_rebel_jacket": 0.94, "M_rebel_trousers": 0.93, "M_rebel_under": 0.95, "M_rebel_wrap": 0.95, "M_rebel_accent": 0.92, "M_rebel_gear": 0.88,
              "M_rebel_canvas": 0.92, "M_rebel_leather": 0.66, "M_rebel_helmet": 0.74, "M_rebel_metal": 0.45, "M_rebel_glass": 0.10})
ROUGH.update({"M_rebel_steel": 0.50, "M_rebel_rust": 0.82, "M_rebel_charge": 0.90, "M_rebel_hide": 0.68, "M_rebel_wire": 0.55, "M_rebel_pack": 0.60,
              "M_rebel_packtop": 0.60, "M_rebel_packmark": 0.60, "M_rebel_white": 0.85, "M_rebel_bag": 0.92, "M_rebel_strap": 0.70, "M_rebel_black": 0.55,
              "M_rebel_green": 0.92, "M_rebel_field": 0.88, "M_rebel_cross": 0.88})
ROUGH.update({"M_iron_carrier": 0.90, "M_iron_bag": 0.91, "M_iron_strap": 0.90, "M_iron_helmet": 0.72, "M_iron_field": 0.88, "M_iron_cross": 0.88,
              "M_iron_marker": 0.88, "M_iron_black": 0.55, "M_iron_lamp": 0.12, "M_iron_glass": 0.14, "M_iron_screen": 0.16, "M_iron_brass": 0.42, "M_iron_toolhide": 0.72,
              "M_iron_net": 0.95, "M_iron_leaf": 0.95, "M_iron_leafdark": 0.95, "M_iron_twig": 0.95, "M_rebel_brass": 0.42, "M_rebel_lens": 0.14})
IRON_CLASS = C.IRON and C.OUTFIT.get("class") in ("support", "engineer", "recon")      # the medic shipped before the wear layer
# Rebel outfits: plain dyed cloth, coloured in character.json (outfit.colors).
DYED = {"M_rebel_jacket", "M_rebel_trousers", "M_rebel_under", "M_rebel_wrap", "M_rebel_accent"}
CAMO = {"M_clothing", "M_carrier", "M_helmet", "M_pouch"}
NYLON = {"M_pouch", "M_webbing", "M_patch", "M_carrier", "M_rebel_gear", "M_rebel_canvas", "M_rebel_charge", "M_rebel_bag", "M_rebel_green", "M_iron_carrier", "M_iron_bag", "M_iron_strap"}
HARD = {"M_hardware", "M_holster", "M_padcap", "M_magazine", "M_headset", "M_glove_guard", "M_rebel_metal", "M_rebel_black", "M_iron_black"}

# camouflage, wear and hair colours (sRGB): character.json "palette"
PAL = {k: tuple(v) for k, v in C.CHARACTER["palette"].items()}
if C.REBEL:
    PAL["coyote"] = tuple(x * 1.3 for x in C.OUTFIT["colors"]["gear"])      # webbing in the outfit's own colour

# Hairline height (z, m) by azimuth around the ear axis: the same table 03_gear.py cuts the hair shell
# with (HAIRLINE, ear centre y from the 03 report).
HAIRLINE = [tuple(h) for h in C.CHARACTER["look"]["hairline"]["heights"]]   # character.json
EAR_Y = C.CHARACTER["look"]["hairline"]["ear_y"]


def hairline_height(p):
    ph = np.abs(np.degrees(np.arctan2(p[:, 0], -(p[:, 1] - EAR_Y))))
    a = np.array([h[0] for h in HAIRLINE], np.float32)
    zs = np.array([h[1] for h in HAIRLINE], np.float32)
    i = np.clip(np.searchsorted(a, ph) - 1, 0, len(a) - 2)
    t = np.clip((ph - a[i]) / (a[i + 1] - a[i]), 0, 1)
    t = t * t * (3 - 2 * t)
    return zs[i] + (zs[i + 1] - zs[i]) * t


def lin(c):
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = t[..., None] if np.ndim(t) == np.ndim(a) - 1 else t
    return a + (b - a) * t


# ------------------------------------------------------------------ 3D value noise
def _hash(ix, iy, iz, seed):
    n = ix * 374761393 + iy * 668265263 + iz * 1274126177 + seed * 1442695041
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    return (n & 0xFFFF).astype(np.float32) / 65535.0


def vnoise(p, seed):
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    x, y, z = i[:, 0], i[:, 1], i[:, 2]
    fx, fy, fz = f[:, 0], f[:, 1], f[:, 2]
    out = 0.0
    for dx in (0, 1):
        wx = fx if dx else 1 - fx
        for dy in (0, 1):
            wy = fy if dy else 1 - fy
            for dz in (0, 1):
                wz = fz if dz else 1 - fz
                out = out + _hash(x + dx, y + dy, z + dz, seed) * wx * wy * wz
    return out


def fbm(p, freq, seed, octaves=4, stretch=(1.0, 1.0, 1.0)):
    q = p * np.asarray(stretch, np.float32) * freq
    tot, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        tot = tot + vnoise(q * (2.0 ** o), seed + o * 17) * amp
        norm += amp
        amp *= 0.5
    return tot / norm


# ------------------------------------------------------------------ bakes
def emit_bake(objs, label, color_of):
    """Bake an emission colour per material (a constant or world position) into a float image."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.device = "CPU"
    img = bpy.data.images.new(label, TEX, TEX, alpha=True, float_buffer=True)
    img.generated_color = (0, 0, 0, 0)
    mats = sorted({s.material for o in objs for s in o.material_slots if s.material}, key=lambda m: m.name)
    undo = []
    for m in mats:
        nt = m.node_tree
        out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL" and x.is_active_output)
        old = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
        em = nt.nodes.new("ShaderNodeEmission")
        added = [em]
        c = color_of(m)
        if c == "position":
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            nt.links.new(geo.outputs["Position"], em.inputs["Color"])
            added.append(geo)
        else:
            em.inputs["Color"].default_value = (*c, 1.0)
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img
        nt.nodes.active = tn
        added.append(tn)
        undo.append((nt, out, old, added))
    for o in objs:
        o.data.uv_layers.active = o.data.uv_layers["atlas"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type="EMIT", margin=0, use_clear=True, target="IMAGE_TEXTURES")
    px = np.array(img.pixels[:], np.float32).reshape(TEX, TEX, 4)
    for nt, out, old, added in undo:
        if old is not None:
            nt.links.new(old, out.inputs["Surface"])
        for n in added:
            nt.nodes.remove(n)
    bpy.data.images.remove(img)
    return px



def bake_skin_ao(objs, report):
    """Skin AO without the removable gear (review 05b-6). Stage 04 baked the skin AO with the helmet
    and headset as occluders, so the chin strap and ear cup left a stair-stepped shadow band down the
    cheek and neck that stays when the helmet comes off. A texture cannot follow a removable item, so
    the skin is baked here with only the clothing and the fixed gear as occluders (as in 04
    otherwise: 64 samples, the body mesh alone, world AO distance). Returns the AO map and the names
    of the body's materials (whose texels it replaces)."""
    body = next(o for o in objs if o.name == "body_game")
    removable = [o.name for o in objs if L.node_of(o.name) in ("helmet", "headset")]
    keep = {o.name for o in objs if L.tex_set(o.name) != "skin" and o.name not in removable} | {body.name}
    hidden = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.name not in keep]
    for o in hidden:
        o.hide_render = True
    report["skin_ao"] = {"occluders_hidden": sorted(n for n in removable)}
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    b = sc.render.bake
    b.use_selected_to_active = False
    b.margin, b.margin_type, b.use_clear = 16, "EXTEND", True
    img = bpy.data.images.new("skin_ao_bare", TEX, TEX, alpha=True, float_buffer=True)
    img.generated_color = (1, 1, 1, 0)
    undo = []
    for slot in body.material_slots:
        nt = slot.material.node_tree
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img
        nt.nodes.active = tn
        undo.append((nt, tn))
    body.data.uv_layers.active = body.data.uv_layers["atlas"]
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    t0 = __import__("time").time()
    bpy.ops.object.bake(type="AO", target="IMAGE_TEXTURES")
    report["skin_ao"]["seconds"] = round(__import__("time").time() - t0, 1)
    ao = np.array(img.pixels[:], np.float32).reshape(TEX, TEX, 4)[..., 0].copy()
    for nt, tn in undo:
        nt.nodes.remove(tn)
    bpy.data.images.remove(img)
    for o in hidden:
        o.hide_render = False
    return ao, {s.material.name for s in body.material_slots}

def load_master(name, kind):
    p = MASTER / f"{name}_{kind}.png"
    if not p.exists():
        return None
    im = bpy.data.images.load(str(p))
    im.colorspace_settings.name = "Non-Color"
    im.scale(TEX, TEX)
    a = np.array(im.pixels[:], np.float32).reshape(TEX, TEX, 4)[..., 0]
    bpy.data.images.remove(im)
    return a


def save_png(name, rgba, srgb_space):
    img = bpy.data.images.new(name, TEX, TEX, alpha=True)
    img.colorspace_settings.name = "sRGB" if srgb_space else "Non-Color"
    img.pixels[:] = np.ascontiguousarray(rgba, np.float32).ravel()
    img.filepath_raw = str(MASTER / f"{name}.png")
    img.file_format = "PNG"
    img.save()
    return img


# ------------------------------------------------------------------ surface relief (template 1.5)
def load_normal(name):
    im = bpy.data.images.load(str(MASTER / f"{name}_normal.png"))
    im.colorspace_settings.name = "Non-Color"
    im.scale(TEX, TEX)
    a = np.array(im.pixels[:], np.float32).reshape(TEX, TEX, 4)[..., :3] * 2 - 1
    bpy.data.images.remove(im)
    return a


def relief_normal(name, height, pos, filled, limit=0.9, soft=None):
    """Add a height field (metres, one value per texel) to the baked tangent-space normal map.
    The slope along U and V is the height step divided by the surface distance between texels, taken
    from the rest positions, so relief has its true depth on every island. soft: how much of the baked slope to keep."""
    n = load_normal(name)
    if soft is not None:
        n[..., :2] *= soft[..., None]
        n[..., 2] = np.sqrt(np.clip(1 - n[..., 0] ** 2 - n[..., 1] ** 2, 0.0025, 1))
    slopes = []
    for axis in (1, 0):                                         # U, then V
        a, b = np.roll(height, -1, axis), np.roll(height, 1, axis)
        pa, pb = np.roll(pos, -1, axis), np.roll(pos, 1, axis)
        dist = np.linalg.norm(pa - pb, axis=2)
        ok = filled & np.roll(filled, -1, axis) & np.roll(filled, 1, axis) & (dist > 1e-5) & (dist < 0.008)
        slopes.append(np.where(ok, np.clip((a - b) / np.maximum(dist, 1e-5), -limit, limit), 0.0))
    z = np.maximum(n[..., 2], 0.05)
    out = np.stack([n[..., 0] / z - slopes[0], n[..., 1] / z - slopes[1], np.ones_like(z)], axis=2)
    out /= np.linalg.norm(out, axis=2, keepdims=True)
    rgba = np.ones((TEX, TEX, 4), np.float32)
    rgba[..., :3] = out * 0.5 + 0.5
    rgba[~filled, :3] = n[~filled] * 0.5 + 0.5
    save_png(f"{name}_normal_detail", rgba, False)


def gauss(x, s):
    return np.exp(-(x / s) ** 2)


# ------------------------------------------------------------------ texture synthesis
def REPORT_PACK():
    """Where stage 03 put the pack of cigarettes, if the outfit has one."""
    f = C.ASSET_DIR / "renders" / "03_gear_report.json"
    return json.loads(f.read_text()).get("cigarette_pack") if f.exists() else None


FONT = {"V": (17, 17, 17, 17, 17, 10, 4), "O": (14, 17, 17, 17, 17, 17, 14), "S": (15, 16, 16, 14, 1, 1, 30), "T": (31, 4, 4, 4, 4, 4, 4),
        "R": (30, 17, 17, 30, 20, 18, 17), "E": (31, 16, 16, 30, 16, 16, 31), "L": (16, 16, 16, 16, 16, 16, 31)}      # rows of 5 dots, top first


def lettering(text, u, v):
    """True where the points (u to the right, v up, 0 to 1 over the whole text) lie on a letter."""
    n = len(text)
    c = np.floor(u * n).astype(int)
    i, j = np.floor((u * n - c) * 6 - 0.5).astype(int), 6 - np.floor(v * 7).astype(int)
    ok = (c >= 0) & (c < n) & (i >= 0) & (i < 5) & (j >= 0) & (j < 7)
    rows = np.array([FONT[ch] for ch in text])
    return ok & ((rows[np.clip(c, 0, n - 1), np.clip(j, 0, 6)] >> (4 - np.clip(i, 0, 4))) & 1).astype(bool)


def camo(p):
    """Generic multi-tone camouflage in linear colour, for points p (N, 3) in metres."""
    P = {k: lin(v) for k, v in PAL.items()}
    c = np.broadcast_to(P["ground"], p.shape).copy()
    s = (1.0, 1.0, 1.7)                                    # patches wider than tall, as on the sheet
    c = mix(c, P["sand"], sstep(0.600, 0.612, fbm(p, 27.0, 11, stretch=s)))
    c = mix(c, P["olive"], sstep(0.530, 0.542, fbm(p, 30.0, 23, stretch=s)))
    c = mix(c, P["brown"], sstep(0.520, 0.532, fbm(p, 32.0, 37, stretch=s)))
    c = mix(c, P["dark"], sstep(0.665, 0.675, fbm(p, 30.0, 51, 3, stretch=s)))       # small dark blots (review 05c-1: no lines)
    c = mix(c, P["speck"], sstep(0.72, 0.745, fbm(p, 32.0, 83, 2)) * 0.6)
    return c


def synth(name, objs, report):
    base_img, cover = L.bake_set(name, objs)             # current colours, dilated (alpha for skin)
    base = np.array(base_img.pixels[:], np.float32).reshape(TEX, TEX, 4)
    bpy.data.images.remove(base_img)
    mats = sorted({s.material.name for o in objs for s in o.material_slots if s.material})
    mid_of = {m: i + 1 for i, m in enumerate(mats)}
    ids = emit_bake(objs, f"{name}_id", lambda m: (mid_of[m.name] / 64.0, 0.0, 0.0))
    pos = emit_bake(objs, f"{name}_pos", lambda m: "position")
    filled = ids[..., 3] > 0.5
    mid = np.rint(ids[..., 0] * 64.0).astype(np.int32)
    ao = load_master(name, "ao")
    ao = np.ones((TEX, TEX), np.float32) if ao is None else ao
    if name == "skin":
        bare_ao, body_mats = bake_skin_ao(objs + [o for o in L.shipped() if o not in objs], report)
        body_px = np.isin(np.array([""] + mats)[mid], list(body_mats)) & filled
        report["skin_ao"]["texels"] = int(body_px.sum())
        report["skin_ao"]["mean_before_after"] = [round(float(ao[body_px].mean()), 3), round(float(bare_ao[body_px].mean()), 3)]
        ao = np.where(body_px, bare_ao, ao)
    curv = load_master(name, "curvature")
    curv = np.full((TEX, TEX), 0.5, np.float32) if curv is None else curv
    report.setdefault("curvature_range", {})[name] = [round(float(np.percentile(curv[filled], q)), 3) for q in (5, 50, 95)]

    sel = filled
    opaque = None
    thin = None
    p = pos[sel][:, :3]
    m = mid[sel]
    rgb = base[sel][:, :3]
    col = lin(rgb)                                 # Blender's pixels API holds the stored (sRGB) values: decode
    a = ao[sel]
    cv = curv[sel]
    rough = np.zeros(len(p), np.float32)
    names = np.array([""] + mats)[m].astype("U40")
    relief = np.zeros(len(p), np.float32)          # metres, added to the normal map
    if name == "gear" and (MASTER / "gear_detailid.png").exists():
        did = load_master("gear", "detailid")[sel]
        for mn, v in (("M_webbing", 0.25), ("M_hardware", 0.50), ("M_patch", 0.75)):
            if C.IRON and mn == "M_patch":              # no loop panel on the plate
                continue
            names[np.abs(did - v) < 0.10] = mn
    for mn in sorted(set(names)):
        rough[names == mn] = ROUGH.get(mn, 0.7)
    is_ = lambda group: np.isin(names, list(group))   # noqa: E731
    P = {k: lin(v) for k, v in PAL.items()}
    z = p[:, 2]
    n_fine = fbm(p, 60.0, 101, 2)
    n_mid = fbm(p, 9.0, 131, 3)

    # 2. camouflage
    cm = is_(CAMO)
    if cm.any():
        col[cm] = camo(p[cm])
    dyed = is_(DYED)
    coat = is_({"M_rebel_jacket"})                          # from the spec, so a new colour needs only this stage
    if coat.any():
        col[coat] = lin(tuple(C.OUTFIT["colors"]["jacket"]))
    if dyed.any():                                          # sun-bleached on top, uneven dye, darker where it is damp
        up_ = sstep(1.25, 1.62, z)
        wide_ = np.where(is_({"M_rebel_trousers"}), 0.08, 0.30) if C.OUTFIT.get("class") else 0.30
        col[dyed] = (col * (1.0 + wide_ * (fbm(p, 4.5, 401, 3) - 0.5) + 0.16 * (fbm(p, 19.0, 403, 3) - 0.5) + 0.10 * up_)[:, None])[dyed]
        cm = cm | dyed
    shell_ = is_({"M_iron_helmet"})
    if shell_.any():                                        # matt sand paint, rubbed at the edges
        tone_ = 1.0 + 0.16 * (fbm(p, 14.0, 431, 4) - 0.5) + 0.10 * (fbm(p, 90.0, 433, 2) - 0.5)
        rub = sstep(0.66, 0.72, fbm(p, 70.0, 435, 3)) * sstep(0.50, 0.62, fbm(p, 9.0, 437, 2))
        if C.OUTFIT.get("class") == "support":              # the heavy one wears the side's camouflage
            col[shell_] = mix(camo(p[shell_]) * 0.92, col[shell_], 0.16)
        col[shell_] = mix(col * tone_[:, None], col * 0.70, rub * 0.7)[shell_]
        relief += np.where(shell_, 0.00012 * (fbm(p, 300.0, 439, 1) - 0.5), 0.0)
    net_ = is_({"M_iron_net"})
    if net_.any():                                          # garnish netting: broad blots under a knotted diamond mesh
        blot_ = fbm(p, 9.5, 461, 3)
        c_ = mix(col, np.broadcast_to(lin((0.33, 0.235, 0.145)), col.shape), sstep(0.53, 0.56, blot_))
        c_ = mix(c_, np.broadcast_to(lin((0.55, 0.455, 0.30)), col.shape), sstep(0.60, 0.63, fbm(p, 12.0, 463, 3)))
        c_ = mix(c_, np.broadcast_to(lin((0.22, 0.165, 0.11)), col.shape), sstep(0.645, 0.665, fbm(p, 15.0, 465, 3)))
        q_ = p - np.array((0.0, -0.025, 1.62), np.float32)
        far_ = np.linalg.norm(q_, axis=1)
        turn_ = np.arctan2(q_[:, 0], -q_[:, 1])
        k_ = turn_ / (2 * np.pi) * 40                       # whole meshes round the neck
        mesh_ = np.maximum(*(gauss(((k_ + s_ * far_ / 0.030) % 1.0) - 0.5, 0.060) for s_ in (1, -1)))
        c_ = c_ * (1.0 - 0.62 * mesh_)[:, None]
        col[net_] = c_[net_]
        relief += np.where(net_, 0.0009 * mesh_, 0.0)
    strips_ = is_({"M_iron_leaf", "M_iron_leafdark", "M_iron_twig"})
    if strips_.any():
        col[strips_] = (col * (0.62 + 0.76 * fbm(p, 34.0, 467, 2))[:, None])[strips_]
    brass_ = is_({"M_iron_brass", "M_rebel_brass"})
    if brass_.any():                                        # handled cartridges: tarnished, no two alike
        col[brass_] = (col * (0.72 + 0.56 * fbm(p, 70.0, 469, 2))[:, None])[brass_]
    paint = is_({"M_rebel_helmet"})
    if paint.any():                                         # old steel: brushed-on paint over a darker coat, chipped to bare metal
        old = sstep(0.50, 0.60, fbm(p, 15.0, 411, 4))
        chip = np.maximum(sstep(0.69, 0.71, fbm(p, 85.0, 413, 3)) * sstep(0.45, 0.60, fbm(p, 11.0, 415, 2)),
                          sstep(np.percentile(cv, 93), np.percentile(cv, 98), cv) * sstep(0.40, 0.52, fbm(p, 60.0, 417, 3)))
        rust = sstep(0.58, 0.70, fbm(p, 26.0, 419, 4)) * 0.55
        c_ = mix(col, col * 0.66, old * 0.7)
        c_ = mix(c_, np.broadcast_to(lin((0.33, 0.20, 0.125)), c_.shape), rust * 0.6)
        c_ = mix(c_, np.broadcast_to(lin((0.27, 0.255, 0.24)), c_.shape), chip)
        col[paint] = c_[paint]
        rough[paint] = (rough + 0.12 * rust - 0.14 * chip)[paint]
        relief += np.where(paint, -0.00022 * chip + 0.00016 * (fbm(p, 120.0, 421, 2) - 0.5), 0.0)
    steel, rusty = is_({"M_rebel_steel"}), is_({"M_rebel_rust"})
    if steel.any():                                         # scrap: rolled steel, scratched, rust creeping in from the edges and the bolts
        edge_ = sstep(np.percentile(cv, 88), np.percentile(cv, 97), cv)
        old = np.clip(sstep(0.56, 0.70, fbm(p, 21.0, 441, 4)) + 0.6 * edge_ * sstep(0.42, 0.58, fbm(p, 40.0, 443, 3)), 0, 1)
        scr_ = sstep(0.71, 0.75, fbm(p * np.array((0.35, 1.0, 1.6), np.float32), 150.0, 445, 2)) * sstep(0.42, 0.58, fbm(p, 12.0, 447, 2))
        c_ = col * (0.86 + 0.30 * fbm(p, 9.0, 449, 3))[:, None]
        c_ = mix(c_, np.broadcast_to(lin((0.31, 0.185, 0.115)), c_.shape), old * 0.75)
        c_ = mix(c_, np.broadcast_to(lin((0.62, 0.61, 0.59)), c_.shape), np.maximum(scr_, 0.5 * edge_ * (1 - old)) * 0.8)
        col[steel] = c_[steel]
        rough[steel] = (rough + 0.30 * old - 0.10 * scr_)[steel]
        relief += np.where(steel, 0.00018 * old * fbm(p, 210.0, 451, 2) - 0.00012 * scr_, 0.0)
    if rusty.any():                                         # a plate that has lain outdoors: orange-brown scale, darker pits, a rest of paint
        t_ = fbm(p, 30.0, 453, 4)
        c_ = col * (0.70 + 0.62 * t_)[:, None]
        c_ = mix(c_, np.broadcast_to(lin((0.215, 0.135, 0.10)), c_.shape), sstep(0.58, 0.68, fbm(p, 55.0, 455, 3)) * 0.7)
        c_ = mix(c_, np.broadcast_to(lin((0.33, 0.35, 0.34)), c_.shape), sstep(0.60, 0.63, fbm(p, 13.0, 457, 4)) * 0.75)
        c_ = mix(c_, np.broadcast_to(lin((0.52, 0.47, 0.42)), c_.shape), sstep(np.percentile(cv, 93), np.percentile(cv, 98), cv) * 0.45)
        col[rusty] = c_[rusty]
        relief += np.where(rusty, 0.00030 * (fbm(p, 120.0, 459, 3) - 0.5), 0.0)
    pack_ = REPORT_PACK()
    if name == "gear" and pack_:                            # the brand on the cigarettes, an invented one
        q = p - np.array(pack_["o"], np.float32) - np.array((0, 0, SL.floor_lift()), np.float32)      # measured before stage 06 raised him
        x_, y_, d_ = (q @ np.array(pack_[k], np.float32) for k in ("s", "u", "n"))
        front = is_({"M_rebel_packtop"}) & (d_ > pack_["d"] * 0.7)
        ink = lettering("VOSTREL", x_ / (pack_["w"] * 0.88) + 0.5, (y_ + 0.0015) / 0.0115 + 0.5) & front
        col[ink] = lin((0.86, 0.83, 0.74))
    gear_camo = is_({"M_carrier", "M_pouch"})              # coyote nylon with a faint print
    if gear_camo.any():
        col[gear_camo] = mix(np.broadcast_to(P["coyote"], (gear_camo.sum(), 3)), col[gear_camo], 0.42)
    web = is_({"M_webbing"})
    col[web] = np.broadcast_to(P["coyote"] * 0.62, (web.sum(), 3))                  # webbing: darker than the pouches
    leg_strap = web & (z < 0.90)                             # holster and knee-pad straps: near black, as on the sheet
    knee_strap = web & (z < 0.64)                            # knee pads: coyote elastic; holster: matte black
    col[leg_strap] = np.broadcast_to(lin((0.14, 0.13, 0.12)), (leg_strap.sum(), 3))
    col[knee_strap] = np.broadcast_to(lin((0.37, 0.30, 0.21)), (knee_strap.sum(), 3))
    rough[leg_strap] = 0.93
    patch_ = is_({"M_patch"})
    col[patch_] = np.broadcast_to(P["coyote"] * 0.92, (patch_.sum(), 3)) * 0.80 * (0.75 + 0.5 * fbm(p[patch_], 420.0, 311, 1))[:, None]
    dark = is_({"M_hardware", "M_holster", "M_magazine"})
    col[dark] = np.minimum(col[dark], lin((0.155, 0.148, 0.137)))   # black polymer, albedo ~0.03
    boot = is_({"M_boot"})
    col[boot] = mix(col[boot], np.broadcast_to(lin(BOOT), (boot.sum(), 3)), 0.92)
    for sx in (-1, 1):                                       # boots: darker reinforced toe cap and heel counter
        b_ = boot & (np.sign(p[:, 0]) == sx)
        if b_.any():
            y_ = p[b_, 1] - np.percentile(p[b_, 1], 2)      # from the toe tip backwards
            ln = np.percentile(p[b_, 1], 98) - np.percentile(p[b_, 1], 2)
            zb = z[b_]
            toe = sstep(0.076, 0.072, y_ + 0.25 * np.maximum(zb - 0.06, 0)) * sstep(0.110, 0.100, zb)
            heel = sstep(ln - 0.066, ln - 0.062, y_ - 0.12 * zb) * sstep(0.125, 0.118, zb)
            cuffb = sstep(0.196, 0.202, zb)
            col[b_] = col[b_] * (1.0 - 0.34 * np.maximum(np.maximum(toe, heel), cuffb))[:, None]
            for q_ in (y_ + 0.25 * np.maximum(zb - 0.06, 0) - 0.074, (y_ - 0.12 * zb) - (ln - 0.064)):    # seams
                seam_ = gauss(q_, 0.0013) * sstep(0.115, 0.105, zb)
                col[b_] = col[b_] * (1.0 - 0.55 * seam_)[:, None]
    sole = is_({"M_sole"})
    col[sole] = np.broadcast_to(lin((0.15, 0.125, 0.10)), (sole.sum(), 3))

    if name != "skin":
        lo_c, hi_c = np.percentile(cv, 80), np.percentile(cv, 97)   # the gear bake leans convex
        edge = sstep(lo_c, max(hi_c, lo_c + 0.02), cv)          # convex edges
        cav = sstep(0.85, 0.35, a)                      # occluded folds and gaps
        # Concave detail from the high-poly bake (seams, webbing edges, flap gaps) collects dirt.
        crease = sstep(np.percentile(cv, 22), np.percentile(cv, 3), cv)
        depth = np.full(len(p), 0.66, np.float32)
        if C.REBEL:                                     # plain cloth: soft shading in the folds, no drawn lines
            soft_crease = np.clip((np.percentile(cv, 35) - cv) / max(np.percentile(cv, 35) - np.percentile(cv, 0.5), 0.02), 0, 1)
            crease, depth = np.where(dyed, soft_crease, crease), np.where(dyed, 0.20 if C.OUTFIT.get("class") else 0.34, 0.50)
            if C.OUTFIT.get("class"):                   # the folds are in the shape and in the AO map already: painted on top they read as blotches
                cav = np.where(dyed, cav * 0.30, cav)
        if IRON_CLASS:                                  # straps lie close over other gear: its shadow baked into them reads as smears
            flat_ = is_({"M_iron_strap"})
            depth, cav = np.where(flat_, 0.12, depth), np.where(flat_, cav * 0.15, cav)
        col = col * (1.0 - depth * crease)[:, None]
        # Relief too fine for the high mesh. The atlas has about 1 mm per texel, so this is the
        # coarse grid of ripstop cloth and the grain of heavy nylon, not single threads.
        fab_c, fab_n = is_({"M_clothing", "M_helmet"} | DYED), is_(NYLON)
        rip = np.maximum.reduce([gauss(((p[:, k] * 165.0) % 1.0) - 0.5, 0.16) for k in (0, 2)])
        relief += np.where(fab_c, 0.00008 * rip + 0.00022 * (fbm(p, 230.0, 321, 2) - 0.5), 0.0)
        relief += np.where(fab_n, 0.00034 * (fbm(p, 330.0, 323, 2) - 0.5), 0.0)
        col = col * (1.0 + np.where(fab_c, 0.10 * (rip - 0.4), 0.0) + np.where(fab_c | fab_n, 0.22 * (fbm(p, 380.0, 325, 1) - 0.5), 0.0))[:, None]
        leather = is_({"M_boot", "M_glove", "M_rebel_leather", "M_rebel_hide", "M_rebel_strap", "M_iron_toolhide"})
        grain_l = fbm(p, 150.0, 327, 3)
        relief += np.where(leather, 0.00050 * (grain_l - 0.5) - 0.0005 * sstep(0.035, 0.0, np.abs(fbm(p, 42.0, 329, 2) - 0.5)), 0.0)
        relief += np.where(is_(HARD), 0.00012 * (fbm(p, 420.0, 331, 1) - 0.5), 0.0)
        # 3a. cavity dirt
        col = mix(col, col * (P["dirt"] / P["dust"]) * 0.6, np.clip(cav * 1.2, 0, 1))
        # grime where the body rubs and kneels: knees, seat, elbows, hems, chest front
        y, ax = p[:, 1], np.abs(p[:, 0])
        zone = np.maximum.reduce([
            sstep(0.06, 0.0, np.abs(z - 0.52)) * sstep(0.0, -0.06, y),            # knees (front)
            sstep(0.08, 0.0, np.abs(z - 0.92)) * sstep(0.0, 0.08, y),             # seat
            sstep(0.06, 0.0, np.abs(ax - 0.47)) * sstep(0.08, 0.0, np.abs(z - 1.18)),  # elbows (A-pose)
            sstep(0.30, 0.16, z),                                                  # hems
            sstep(0.10, 0.0, np.abs(z - 1.30)) * sstep(-0.05, -0.12, y) * 0.6,    # chest front
        ])
        grime = zone * sstep(0.35, 0.65, fbm(p, 6.0, 141, 4))
        col = mix(col, np.broadcast_to(P["dirt"], col.shape), grime * (np.where(z > 0.75, 0.25, 0.60) if C.REBEL else 0.70))
        # low-frequency brown wash on the seat, thighs and elbows
        wash = np.maximum.reduce([sstep(0.20, 0.0, np.abs(z - 0.80)) * 0.8,
                                  sstep(0.08, 0.0, np.abs(ax - 0.47)) * sstep(0.12, 0.0, np.abs(z - 1.18))])
        col = mix(col, col * lin((0.62, 0.52, 0.40)) / lin((0.80, 0.80, 0.80)), wash * sstep(0.3, 0.7, fbm(p, 2.5, 143, 3)) * ((0.0 if C.OUTFIT.get("class") else 0.15) if C.REBEL else 0.5))
        # 3b. edge fading: fabric bleaches and frays, hard plastic scuffs lighter
        fab = is_(CAMO | NYLON | DYED | {"M_glove", "M_rebel_leather"})
        lum = (col @ np.array([0.2126, 0.7152, 0.0722], np.float32))[:, None]
        faded = mix(col, lum * P["sand"] / P["sand"].mean(), 0.6) * 1.25
        faded[dyed] = (mix(col, np.repeat(lum, 3, 1), 0.30) * 1.45)[dyed]      # dyed cloth goes pale, not tan
        col[fab] = mix(col[fab], faded[fab], edge[fab] * (0.35 + 0.35 * n_fine[fab]))
        hd = is_(HARD)
        scuff = edge * sstep(0.45, 0.6, n_fine)
        soft_ = np.where(is_({"M_padcap"}), 0.55, 0.22)          # moulded polymer greys at the edges; it does not shine
        col[hd] = mix(col[hd], np.broadcast_to(lin((0.31, 0.29, 0.26)), col[hd].shape), (scuff * soft_)[hd])
        cap = is_({"M_padcap"})
        col[cap] = np.broadcast_to(lin((0.200, 0.178, 0.150) if C.REBEL else (0.314, 0.280, 0.215)), (cap.sum(), 3)) * (0.80 + 0.40 * fbm(p[cap], 34.0, 361, 3))[:, None]
        scr = sstep(0.70, 0.74, fbm(p, 210.0, 363, 2, stretch=(1.0, 1.0, 0.12))) * edge.clip(0.25, 1.0)          # vertical scrapes
        col[cap] = mix(col[cap], np.broadcast_to(lin((0.300, 0.272, 0.235) if C.REBEL else (0.46, 0.42, 0.34)), (cap.sum(), 3)), (scr * 0.55 + scuff * 0.45)[cap])
        # 3c. dust coat on everything but the camo print (it already reads dusty), patchy
        dust = 0.10 + 0.18 * sstep(0.4, 0.7, n_mid)
        dust = np.where(cm, dust * 0.4, np.where(hd, dust * 0.45, dust))
        dust = np.where(is_({"M_padcap"}), 0.14 + 0.34 * sstep(0.35, 0.65, fbm(p, 26.0, 145, 3)), dust)      # knees meet the ground
        dust = np.where(is_({"M_boot"}), 0.10 + 0.16 * sstep(0.30, 0.06, z), dust)
        dust = np.where(leg_strap & ~knee_strap, 0.05, dust)
        dust = np.where(is_({"M_rebel_glass", "M_rebel_lens", "M_iron_glass", "M_iron_screen"}), 0.10 * sstep(0.5, 0.7, n_mid), dust)
        marks = is_({"M_rebel_field", "M_rebel_cross", "M_iron_field", "M_iron_cross", "M_iron_marker", "M_iron_lamp"})       # the signs stay readable
        dust = np.where(marks, 0.05 + 0.12 * sstep(0.5, 0.75, n_mid), np.where(is_({"M_iron_helmet"}), dust * 0.6, dust))
        if C.REBEL:                                     # the set colours stay readable
            dust = dust * 0.45
            low = sstep(0.90, 0.74, z + 0.10 * (fbm(p, 14.0, 195, 4) - 0.5)) * sstep(0.30, 0.70, fbm(p, 31.0, 197, 4))
            dust = np.where(coat & (np.abs(p[:, 0]) < 0.30), np.maximum(dust, 0.34 * low), dust)       # the hem of a smock drags
            rough = np.where(is_({"M_padcap"}), np.maximum(rough, 0.86), rough)
        col = mix(col, np.broadcast_to(P["dust"], col.shape), dust)
        rough = rough + 0.06 * dust
        # 3d. mud from the boots up: dense to the ankle, patchy splashes to the knee
        patch = fbm(p, 7.0, 151, 4)
        level = sstep(0.62, 0.05, z) * 0.9 + is_({"M_sole", "M_boot"}) * 0.35
        edge_z = 0.20 + 0.12 * fbm(p, 9.0, 157, 3)                       # ragged upper edge of the caked mud
        clump = sstep(0.40, 0.56, fbm(p, 38.0, 158, 3))                  # small chunky clumps, not smooth blobs
        mud = sstep(edge_z + 0.006, edge_z - 0.006, z) * mix(clump, np.ones_like(clump), sstep(0.10, 0.02, z))
        blot = sstep(0.58, 0.62, fbm(p, 5.0, 159, 3)) * sstep(0.45, 0.28, z) * clump  # broken splotches up the shin
        mud = np.maximum(mud, blot * 0.9)
        mud = np.maximum(mud, sstep(0.60, 0.48, patch - (level - 0.5) * 0.7) * sstep(0.60, 0.25, z) * 0.7)
        splat = sstep(0.74, 0.76, fbm(p, 45.0, 163, 2)) * sstep(0.62, 0.20, z)
        mud = np.clip(np.maximum(mud, splat * 0.9), 0, 1)
        dry = sstep(0.52, 0.60, fbm(p, 40.0, 171, 3)) * sstep(0.02, 0.12, z)   # crust flecks; wet at the welt
        # Boots stay plain leather (review 05c-1: wet and dry blots read as camouflage): one dried
        # tone that thins out from the welt upwards.
        bt = is_({"M_boot"})
        # Solid to about 7 cm, breaking up into crusts by 14 cm, flecks above (review 05c-2: no gradation).
        ragged = z + 0.060 * (fbm(p, 24.0, 173, 4) - 0.5) + (0.030 if C.REBEL else 0.0)
        crust = sstep(0.47, 0.55, fbm(p, 52.0, 175, 4))
        cake = np.maximum(sstep(0.080, 0.062, ragged), sstep(0.150, 0.080, ragged) * crust)
        cake = np.maximum(cake, (0.45 if C.REBEL else 0.85) * sstep(0.66, 0.70, fbm(p, 60.0, 177, 3)) * sstep(0.23, 0.12, z))
        mud = np.where(bt, np.clip(cake, 0, 1) * (0.80 + 0.20 * fbm(p, 90.0, 179, 2)), mud)
        dry = np.where(bt, 0.55 + 0.55 * (fbm(p, 34.0, 187, 3) - 0.35), dry)
        # On the cloth: brown dust with broken edges, never a grey stain over the print.
        cloth_mud = (cm | is_({"M_rebel_gear", "M_rebel_canvas"})) & (z > 0.10)      # wraps of any colour too
        mud = np.where(cloth_mud, mud * 0.50 * sstep(0.44, 0.56, fbm(p, 70.0, 189, 3)), mud)
        if C.REBEL:
            # Dried dust that thins out up the shin, with soft edges. The noise is turned off the axes:
            # thresholded on them, its lattice showed as a checkerboard above the ankles.
            q = p @ np.array([[0.36, 0.48, -0.80], [-0.80, 0.60, 0.0], [0.48, 0.64, 0.60]], np.float32)
            rise = sstep(0.46, 0.16, z + 0.20 * (fbm(q, 8.0, 191, 3) - 0.5))
            mud = np.where(cloth_mud, rise * (0.12 + 0.50 * sstep(0.30, 0.72, fbm(q, 27.0, 193, 5))), mud)
        dry = np.where(cloth_mud, 1.0, dry)
        mcol = mix(np.broadcast_to(P["mud_wet"], col.shape), np.broadcast_to(P["mud_dry"], col.shape), dry)
        mcol[cloth_mud] = lin((0.45, 0.37, 0.27))
        mcol[bt] = mix(np.broadcast_to(lin((0.33, 0.265, 0.195)), (bt.sum(), 3)), np.broadcast_to(lin((0.50, 0.425, 0.325)), (bt.sum(), 3)), dry[bt])
        if C.REBEL:
            mcol = mcol * np.where(bt, 0.62, 0.85)[:, None]
        col = mix(col, mcol, mud * (np.where(bt, 0.80, 0.97) if C.REBEL else 0.97))
        rough = mix(rough, 0.55 + 0.42 * dry, mud)                       # wet mud glistens, dry crust is chalky
        gl = is_({"M_glove", "M_glove_guard"})
        col[gl] = mix(col[gl], np.broadcast_to(lin((0.150, 0.130, 0.112)), (gl.sum(), 3)), 0.94)        # palm: dark worn leather
        for sx in (-1, 1):                                       # back of the hand: coyote stretch fabric
            h = (names == "M_glove") & (np.sign(p[:, 0]) == sx)
            if h.any():
                q = p[h] - p[h].mean(0)
                if C.REBEL:                                  # plain leather all round
                    col[h] = mix(col[h], lin(tuple(x * 1.35 for x in C.OUTFIT["colors"]["leather"]))[None, :] * (0.8 + 0.4 * fbm(p[h], 90.0, 185, 2))[:, None], 0.75)
                    continue
                back = sstep(-0.002, 0.004, q[:, 0] * sx * 0.62 + q[:, 2] * 0.78 + 0.010 * (fbm(p[h], 60.0, 183, 2) - 0.5))
                weave = 0.80 + 0.40 * fbm(p[h], 360.0, 185, 1)
                col[h] = mix(col[h], lin((0.315, 0.250, 0.175))[None, :] * weave[:, None], back * 0.92)
                rough[h] = mix(rough[h], 0.90, back)
        col[gl] = mix(col[gl], np.broadcast_to(P["grime"], (gl.sum(), 3)),
                      sstep(0.40, 0.65, fbm(p[gl], 12.0, 181, 3)) * 0.35 + cav[gl] * 0.3)
        gg = is_({"M_glove_guard"})                              # moulded knuckles: near black, dull
        col[gg] = np.broadcast_to(lin((0.155, 0.137, 0.118)), (gg.sum(), 3)) * (0.85 + 0.3 * fbm(p[gg], 80.0, 191, 2))[:, None]
        rough[gg] = 0.58
        for s_ in ("l", "r") if C.OUTFIT.get("class") != "recon" else ():      # plain loop field on each sleeve pocket (no insignia); under the recon's net only slivers would show
            o_ = bpy.data.objects.get(f"pocket_sleeve_{s_}_low")
            if o_ is None:
                continue
            q_ = np.array([tuple(o_.matrix_world @ v.co) for v in o_.data.vertices], np.float32)
            c_ = q_.mean(0)
            ev, ax_ = np.linalg.eigh(np.cov((q_ - c_).T))       # thickness, width, length of the pocket
            loc = (p - c_) @ ax_
            half_ = np.abs((q_ - c_) @ ax_).max(0)
            hw, hl = min(0.040, half_[1] * 0.80), min(0.045, half_[2] * 0.66)
            side_ = np.abs(loc[:, 0]) < half_[0] + 0.012
            box_ = np.maximum(np.abs(loc[:, 1]) / hw, np.abs(loc[:, 2]) / hl)
            fld = side_ & (box_ < 1.0) & cm
            if C.IRON:                                           # the side's small blue mark
                fld = side_ & (box_ < 0.72) & cm
                rear = 1.0 if ax_[1, 1] > 0 else -1.0            # and on round the arm, so that it shows from behind
                turn_ = loc[:, 1] * rear
                fld |= (np.abs(loc[:, 2]) < hl * 0.72) & (turn_ > 0) & (turn_ < hw * 0.72 + 0.045) & (np.linalg.norm(p - c_, axis=1) < 0.115) & cm & (np.sign(p[:, 0]) == np.sign(c_[0]))
            col[fld] = np.broadcast_to(lin(tuple(C.OUTFIT["colors"]["marker"]) if C.IRON else (0.47, 0.395, 0.275)), (fld.sum(), 3)) * (0.72 + 0.5 * fbm(p[fld], 420.0, 311, 1))[:, None]
            brd = side_ & (np.abs(box_ - (0.72 if C.IRON else 1.0)) < 0.05) & cm
            col[brd] = col[brd] * 0.55
            rough[fld] = 0.96
            relief += np.where(fld, 0.0006, 0.0)
            report.setdefault("sleeve_patch_texels", {})[s_ + "_" + name] = int(fld.sum())
        if C.REBEL and C.OUTFIT.get("class"):
            CW.paint(sys.modules[__name__], p, names, col, rough, relief, cv, a, sel, SL.floor_lift(), C.OUTFIT)
            if pack_:                                              # the print lies over the wear, a little rubbed
                col[ink] = mix(col[ink], np.broadcast_to(lin((0.80, 0.77, 0.68)), col[ink].shape), 0.85)
                report["brand_texels"] = int(ink.sum())
        if IRON_CLASS:
            CW.paint_iron(sys.modules[__name__], p, names, col, rough, relief, cv, a, sel, SL.floor_lift(), C.OUTFIT)
        relief += 0.0011 * mud * (0.35 + 0.65 * fbm(p, 95.0, 333, 3))          # caked mud stands proud
        report.setdefault("mud_cover", {})[name] = round(float((mud > 0.3).mean()), 3)
    else:
        # 3e. skin: forearm grime, stubble, slight AO darkening; roughness variation
        body = names == "body.body"
        # MPFB's tone mix leaves the CC0 skin very dark (mean albedo ~0.05); lift it to a weathered tan
        lum = (col[body] @ np.array([0.2126, 0.7152, 0.0722], np.float32))[:, None]
        col[body] = mix(col[body] * SKIN_GAIN, lum * SKIN_GAIN, 0.2)
        # Pass 05b: set the mean to a light sun-tanned tone. The gain alone left sRGB (0.53, 0.36, 0.29),
        # which reads dark red-brown under the game lighting (ACES, sun 2.2), not as the reference's
        # weathered white man. Variation and the darkening below are kept relative to this mean.
        report["skin_mean_before_srgb"] = [round(float(x), 3) for x in srgb(col[body].mean(0))]
        col[body] = np.clip(col[body] * (lin(SKIN_TARGET) / col[body].mean(0)), 0, 1)
        col[body] = mix(col[body], col[body] * 0.85, sstep(0.9, 0.5, a[body]) * 0.5)
        arm = body & (np.abs(p[:, 0]) > 0.30) & (z < 1.42)
        hair_arm = sstep(0.60, 0.72, fbm(p, 420.0, 341, 2, stretch=(0.22, 1.0, 0.45))) * 0.22
        col[arm] = col[arm] * (1.0 - hair_arm[arm])[:, None]
        grime = sstep(0.48, 0.62, fbm(p, 8.0, 191, 4)) * 0.6
        col[arm] = mix(col[arm], np.broadcast_to(lin((0.33, 0.25, 0.185)), col[arm].shape), grime[arm])
        col[arm] = col[arm] * (0.90 - 0.12 * sstep(0.50, 0.62, np.abs(p[arm, 0])))[:, None]
        # Template 1.6: head, eyes and hair are painted by skin_detail.py in the face frame (mm).
        origin = SL.face_frame()
        pal = {**C.CHARACTER["palette"], "brow": BROW}
        mm = np.where(filled[..., None], (pos[..., :3] - origin.astype(np.float32)) * 1000.0, 0.0).astype(np.float32)
        surf = SD.Surface(mm, filled)
        over = p[:, 2] - SL.floor_lift() - hairline_height(p)
        report["face"] = SD.paint_head(surf, sel, body, a, col, rough, relief, over, {**C.CHARACTER["face"], "cropped": C.REBEL}, pal, SKIN_TARGET)
        SD.paint_eyes(surf, sel, names == "body.low-poly", col, rough, C.CHARACTER["face"],
                      C.CHARACTER["look"].get("iris_srgb", (0.25, 0.155, 0.09)))
        hair = names == "M_hair"
        HD_S = HD.settings(C.CHARACTER["look"])
        if hair.any():                                     # the shell under the strips: dark roots with single hairs
            col[hair] = np.broadcast_to(P["hair"] * 0.50, (hair.sum(), 3)) * (0.6 + 0.8 * fbm(p[hair], 300.0, 241, 2))[:, None]
            dens = np.zeros((TEX, TEX), np.float32)
            dens[sel] = hair
            cov, tone = surf.hairs(dens, 60, 14.0, lambda q, n: HD.flow(q, n, HD_S), np.random.default_rng(9), spread=0.22)
            k_, t_ = cov[sel][hair], tone[sel][hair]
            col[hair] = mix(col[hair], P["hair"][None, :] * (0.55 + 1.3 * t_)[:, None], k_ * 0.85)
            relief[hair] = 0.00012 * k_
            rough[hair] = 0.97                                  # hair does not mirror the sky
        lash = np.char.startswith(names, "body.eyelashes")
        brow = np.char.startswith(names, "body.eyebrow")
        hairy = lash | brow
        col[lash] = np.broadcast_to(P["hair"] * 0.45, (lash.sum(), 3))
        thin = np.ones(len(p), np.float32)
        lash_a = SD.paint_lashes(surf, sel, lash, C.CHARACTER["face"])
        # Only brows and lashes are cut out by alpha. Body, hair and eyes are opaque: a soft alpha at
        # UV seams cut thin holes along the jaw and neck that showed the dark inside.
        opaque = ~hairy
        ez_ = p[:, 2] - origin[2]
        facem = body & (ez_ > -0.11) & (p[:, 1] < origin[1] + 0.03) & (over < -0.01)
        report["skin_regions_srgb"] = {"face": [round(float(x), 3) for x in srgb(col[facem].mean(0))],
                                       "forearms": [round(float(x), 3) for x in srgb(col[arm].mean(0))] if arm.any() else None}
    rough = rough + (n_fine - 0.5) * 0.06

    # write back, dilate into the empty texels
    out = base.copy()
    out[sel, :3] = srgb(col)                       # and encode again: pixels are written as stored
    if opaque is not None:
        full = np.zeros((TEX, TEX), bool)
        full[sel] = opaque
        out[full, 3] = 1.0                         # dilated below, so the gutters around them are opaque too
        a_scaled = np.clip(out[sel, 3] * thin, 0, 1)
        if lash.any():
            a_scaled[lash] = lash_a
        out[sel, 3] = a_scaled
    orm = np.zeros((TEX, TEX, 4), np.float32)
    orm[..., 3] = 1.0
    orm[..., 0] = ao
    orm[sel, 1] = np.clip(rough, 0.04, 1.0)
    soft = None
    if C.REBEL and C.OUTFIT.get("class") and name != "skin":     # the folds of the trousers read as damp stains: half as deep
        legs_ = np.zeros((TEX, TEX), bool)
        legs_[sel] = names == "M_rebel_trousers"
        soft = np.where(legs_, 0.55, 1.0).astype(np.float32)
        orm[..., 0] = np.where(legs_, 1 - 0.55 * (1 - orm[..., 0]), orm[..., 0])
    bared = ("M_rebel_jacket", "M_rebel_under") if C.REBEL and C.OUTFIT.get("class") else \
        ("M_clothing", "M_iron_carrier", "M_iron_strap", "M_iron_net", "M_iron_leaf", "M_iron_leafdark", "M_iron_twig") if C.OUTFIT.get("class") == "recon" else ()
    if bared and name != "skin":                   # baked with the arms at rest: a raised arm or a lifted net bares cloth that would stay black
        coat_ = np.zeros((TEX, TEX), bool)
        coat_[sel] = np.isin(names, bared)
        orm[..., 0] = np.where(coat_, 0.34 + 0.66 * orm[..., 0], orm[..., 0])
    hmap = np.zeros((TEX, TEX), np.float32)
    hmap[sel] = relief
    if name == "skin":                             # hair and brow strips: painted strand sheet
        ro_, ao_, rgb_, al_ = orm[..., 1], orm[..., 0], out[..., :3], out[..., 3]
        cell = SD.paint_strips(rgb_, al_, hmap, ro_, ao_, lin(PAL["hair"]), TEX, lin(BROW))
        out[cell][..., :3] = srgb(out[cell][..., :3])
        filled = filled.copy()
        filled[cell] = True
    out = L.dilate(out, filled, steps=16)
    orm = L.dilate(orm, filled, steps=16)
    orm[..., 1] = np.where(orm[..., 1] > 0, orm[..., 1], float(np.median(rough)))   # gutters: no glossy seams in mips
    orm[..., 3] = 1.0
    save_png(f"{name}_basecolor", out, True)
    save_png(f"{name}_orm", orm, False)
    if name == "skin":
        # The sheet has no single place in space: give its texels the size they have on a strip.
        yy, xx = np.mgrid[0:cell[0].stop - cell[0].start, 0:cell[1].stop - cell[1].start].astype(np.float32)
        pos[cell[0], cell[1], :3] = np.stack([xx * 0.00022, yy * 0.00009, xx * 0], 2)
    relief_normal(name, hmap, pos[..., :3], filled, soft=soft)
    report.setdefault("material_mean_srgb", {}).update(
        {mn: [round(float(x), 2) for x in srgb(col[names == mn]).mean(0)] for mn in sorted(set(names))})
    report.setdefault("material_z", {}).update(
        {mn: [round(float(np.percentile(z[names == mn], q)), 2) for q in (5, 95)] for mn in sorted(set(names))})
    report.setdefault("sets", {})[name] = {
        "coverage": cover, "materials": mats,
        "roughness_mean": round(float(np.clip(rough, 0.04, 1).mean()), 3),
        "basecolor_mean_srgb": [round(float(x), 3) for x in srgb(col).mean(0)],
    }
    C.log("textured", name, report["sets"][name])


# ------------------------------------------------------------------ review
def preview_materials(objs):
    """Swap each shipped mesh to a preview material built from the new maps (as 09 exports them)."""
    mats = {}
    for s in C.SETS:
        m = bpy.data.materials.new(f"P_{s}")
        m.use_nodes = True
        nt = m.node_tree
        bsdf = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
        uv = nt.nodes.new("ShaderNodeUVMap")
        uv.uv_map = "atlas"

        def tex(kind, non_color):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(str(MASTER / f"{s}_{kind}.png"))
            if non_color:
                t.image.colorspace_settings.name = "Non-Color"
            nt.links.new(uv.outputs[0], t.inputs["Vector"])
            return t
        b = tex("basecolor", False)
        nt.links.new(b.outputs["Color"], bsdf.inputs["Base Color"])
        if s == "skin":
            nt.links.new(b.outputs["Alpha"], bsdf.inputs["Alpha"])
        o = tex("orm", True)
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(o.outputs["Color"], sep.inputs[0])
        nt.links.new(sep.outputs[1], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs[2], bsdf.inputs["Metallic"])
        n = tex("normal_detail", True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.uv_map = "atlas"
        nt.links.new(n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
        mats[s] = m
    for o in objs:
        m = mats[L.tex_set(o.name)]
        o.data.materials.clear()
        o.data.materials.append(m)


def review_renders(objs, report):
    preview_materials(objs)
    hide = [o.name for o in objs if o.name == "hair" and "hair_helmet" in bpy.data.objects]           # helmet on: the shipped default
    paths = C.render_views(f"{PASS}_tex", views=("front", "left", "back", "three_quarter"), hide=hide,
                           engine="CYCLES" if os.environ.get("CYCLES") else "BLENDER_EEVEE")
    C.contact_sheet(paths, f"{PASS}_tex")
    # close-ups: head and boots
    hx, hy, hz = report["head_ref"]
    head = C.render_views(f"{PASS}_head", views=("front", "three_quarter"), hide=hide, res=(720, 720),
                          frame=(hz - 0.16, hz + 0.26))
    boots = C.render_views(f"{PASS}_legs", views=("front", "three_quarter"), hide=hide, res=(720, 720),
                           frame=(-0.05, 0.75))
    torso = C.render_views(f"{PASS}_torso", views=("front", "back"), hide=hide, res=(720, 720),
                           frame=(0.85, 1.65))
    C.contact_sheet(head + boots + torso, f"{PASS}_detail")
    # bare head (helmet, headset and the pressed hair removed, the bare-head hair shown), as the
    # workbench's "Removable gear worn" switch and the game show it
    gear = [o.name for o in bpy.data.objects if o.type == "MESH" and not o.hide_render
            and any(k in o.name.lower() for k in ("helmet", "headset", "chin", "nvg", "shroud"))]
    report["bare_head_hidden"] = gear
    bare = C.render_views(f"{PASS}_bare_head", views=("front", "three_quarter", "left", "back"), hide=gear,
                          res=(720, 720), frame=(hz - 0.16, hz + 0.20))
    C.contact_sheet(bare, f"{PASS}_bare_head")


# ------------------------------------------------------------------ main
def main():
    C.load_stage(C.animated_stage())
    report = {"stage": "05_texture", "pass": PASS, "size": TEX}
    rig = bpy.data.objects["rig"]
    rig.data.pose_position = "REST"
    if rig.animation_data:
        rig.animation_data.action = None
    bpy.context.scene.frame_set(0)
    hb = rig.data.bones["head"]
    report["head_ref"] = [round(float(v), 4) for v in rig.matrix_world @ hb.head_local]
    objs = L.shipped()
    for o in objs:
        o.hide_render = False
    MASTER.mkdir(parents=True, exist_ok=True)
    only = os.environ.get("ONLY")
    for s in C.SETS:
        if only and s not in only.split(","):
            continue
        if C.SKIN_FROM and s == "skin":
            C.shared_skin()
            continue
        synth(s, [o for o in objs if L.tex_set(o.name) == s], report)
    C.write_report("05_texture_report", report)
    review_renders(objs, report)


if __name__ == "__main__":
    main()
