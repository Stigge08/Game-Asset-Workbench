"""Meadow: turf with thatch, clover and bare soil. Shared code: art/ground/_template/ground.py."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_template"))
from ground import *

N = 1024 if PREVIEW else 1536
S = SPEC["seed"]
humps = field(N, 3.2, 3, 24, S + 1)
clods = field(N, 2.2, 20, 160, S + 2)
grit = field(N, 1.0, 120, 500, S + 3)
relief = SPEC["reliefMetres"]
H = relief * (0.20 * humps + 0.085 * clods + 0.034 * grit)
# Vegetation cover: broken up from 4 cycles per tile, so no single bare patch marks the repeat.
cover = field(N, 0.7, 7, 40, S + 4)
kind = field(N, 0.9, 6, 30, S + 5)
damp = field(N, 2.0, 4, 60, S + 6)
lush = field(N, 0.3, 6, 15, S + 7)                          # 20-50 cm areas: lush turf against dry mat, evenly spread



def pick(n, weight):
    """n positions, density following weight(xy) in 0..1."""
    out = np.zeros((0, 2))
    while len(out) < n:
        p = rng.random((n * 2, 2)) * T
        out = np.vstack([out, p[rng.random(len(p)) < weight(p)]])
    return out[:n]


def strips(name, xy, length, width, azim, pitch0, bend, lift, base, tip, rough, seg=6, fold=0.25, die=0.0):
    """Tapered blades that start at pitch0 above the ground and bend over; three vertices across give a midrib."""
    n = len(xy)
    s = np.linspace(0, 1, seg)
    pitch = pitch0[:, None] - bend[:, None] * s[None]
    dl = length[:, None] / (seg - 1)
    run = np.concatenate([np.zeros((n, 1)), np.cumsum(np.cos(pitch[:, :-1]) * dl, 1)], 1)
    rise = np.concatenate([np.zeros((n, 1)), np.cumsum(np.sin(pitch[:, :-1]) * dl, 1)], 1)
    az = azim[:, None] + rng.normal(0, 0.35, n)[:, None] * s[None]
    cx = xy[:, None, 0] + np.cos(az) * run
    cy = xy[:, None, 1] + np.sin(az) * run
    g = sample(H, np.stack([cx.ravel(), cy.ravel()], 1)).reshape(n, seg)
    z = np.maximum(sample(H, xy)[:, None] + rise, g + lift[:, None])
    w = width[:, None] * 0.5 * np.where(s < 0.35, 0.75 + 0.7 * s, 1.0 - (np.maximum(s - 0.35, 0) / 0.65) ** 1.7 * 0.94)[None]
    side = np.array([-1, 0, 1.0])
    roll = rng.normal(0, 0.45, n)[:, None, None]
    off = w[:, :, None] * side
    V = np.empty((n, seg, 3, 3))
    V[..., 0] = cx[:, :, None] - np.sin(az)[:, :, None] * off * np.cos(roll)
    V[..., 1] = cy[:, :, None] + np.cos(az)[:, :, None] * off * np.cos(roll)
    V[..., 2] = z[:, :, None] + np.abs(off) * fold + off * np.sin(roll)
    k = (s ** 0.8)[None, :, None, None]
    C = np.broadcast_to(base[:, None, None] * (1 - k) + tip[:, None, None] * k, V.shape).copy()
    C[:, :, 1] *= 1.14
    if die:                                                  # brown tips on a share of the blades
        b = (rng.random(n) < die) * rng.uniform(.3, 1, n); C[:, -2:] = C[:, -2:] * (1 - b[:, None, None, None]) + np.array([.190, .140, .070]) * b[:, None, None, None]
    rough = np.repeat(rough + rng.normal(0, .05, n), seg * 3)
    make(name, V.reshape(-1, 3), quads=grid_quads(seg, 3, n), col=C.reshape(-1, 3), rough=rough)


def jitter(rgb, n, v=0.16, h=0.05):
    return np.array(rgb)[None] * np.exp(rng.normal(0, v, (n, 1)) + rng.normal(0, h, (n, 3)))


# ---- soil ----------------------------------------------------------------------------------
M = N + 1
u = np.arange(M) / N * T
X, Y = np.meshgrid(u, u)
wrap = lambda g: np.pad(g, ((0, 1), (0, 1)), mode="wrap")
hi = wrap(clods * 0.6 + grit * 0.5)
wet = smooth(-1.0, 1.4, wrap(damp))[..., None]
dry, moist = np.array([0.098, 0.070, 0.046]), np.array([0.050, 0.035, 0.023])
soil = (dry * (1 - wet) + moist * wet) * np.exp(0.24 * hi)[..., None]
moss = smooth(-0.5, 0.9, 0.8 * wrap(clods) + 0.45 * wrap(grit) - 0.5 * wrap(kind))[..., None] * 0.80
soil = soil * (1 - moss) + np.array([0.040, 0.078, 0.013]) * moss
make("soil", np.stack([X, Y, wrap(H)], -1).reshape(-1, 3), quads=grid_quads(M, M, 1), col=soil.reshape(-1, 3),
     rough=(0.93 - 0.13 * wet[..., 0]).ravel())

# ---- scatter -------------------------------------------------------------------------------
C = SPEC["counts"]
veg = lambda p: 0.22 + 0.78 * smooth(-1.7, 0.2, sample(cover, p))

n = C["crumbs"]                                              # crumbs and pebbles: squashed low-poly stones
STONE_LIFT = -0.12
def stones(name, n, size, weight, col, rough):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1)
    o = bpy.context.object
    bv = np.array([v.co for v in o.data.vertices]); bt = np.array([p.vertices for p in o.data.polygons])
    bpy.data.objects.remove(o)
    xy = pick(n, weight)
    # Lumpy: push vertices along random planes so no two outlines match.
    d = rng.normal(size=(n, 7, 3)); d /= np.linalg.norm(d, axis=2, keepdims=True)
    lim = rng.uniform(0.48, 0.92, (n, 7))
    V = np.broadcast_to(bv, (n, *bv.shape)).copy()
    for i in range(7):
        over = np.maximum((V * d[:, i][:, None]).sum(2) - lim[:, i][:, None], 0)
        V -= over[..., None] * d[:, i][:, None]
    V *= (size[:, None] * np.stack([rng.uniform(.8, 1.25, n), rng.uniform(.65, 1, n), rng.uniform(.45, .8, n)], 1))[:, None]
    q = rng.random(n) * 2 * math.pi; c, s = np.cos(q)[:, None], np.sin(q)[:, None]
    P = np.stack([V[..., 0] * c - V[..., 1] * s + xy[:, :1], V[..., 0] * s + V[..., 1] * c + xy[:, 1:],
                  V[..., 2] + (sample(H, xy) + size * STONE_LIFT)[:, None]], -1)
    K = np.repeat(col, len(bv), 0) * np.exp(0.10 * np.random.default_rng(1).standard_normal((n * len(bv), 1)))
    make(name, P.reshape(-1, 3), tris=(bt[None] + (np.arange(n) * len(bv))[:, None, None]).reshape(-1, 3), col=K, rough=rough)

bare = lambda p: 1.0 - 0.75 * smooth(-0.9, 0.3, sample(cover, p))
stones("crumbs", n, rng.lognormal(math.log(0.0034), 0.42, n), bare, jitter([0.115, 0.080, 0.052], n, 0.22), 0.93)
n = C["pebbles"]
stones("pebbles", n, np.clip(rng.lognormal(math.log(0.0068), 0.42, n), 0.003, 0.019), bare, jitter([0.098, 0.078, 0.056], n, 0.26), 0.84)

n = C["thatch"]                                              # dead stems lying on the soil
xy = pick(n, lambda p: 0.25 + 0.75 * smooth(-1.3, 0.2, sample(cover, p)))
straw = jitter([0.170, 0.132, 0.072], n, 0.30, 0.05)
old = rng.random(n) < 0.55
dryness = np.exp(-0.09 * np.clip(sample(lush, xy), -1.8, 1.8))[:, None]; straw = np.minimum(straw * dryness, [0.225, 0.175, 0.098])      # no straw bright enough to be a landmark
straw[old] = jitter([0.098, 0.073, 0.044], int(old.sum()), 0.22)
strips("thatch", xy, rng.uniform(0.025, 0.095, n), rng.lognormal(math.log(0.0024), 0.38, n), rng.random(n) * 2 * math.pi,
       np.where(old, 0.0, rng.uniform(0.0, 0.22, n)), rng.uniform(0, 0.3, n), np.where(old, rng.uniform(-0.0008, 0.0014, n), rng.uniform(0.0006, 0.006, n)), straw * 0.85, straw, 0.84, seg=5)

n = C["clover"]                                              # three notched leaflets with a pale chevron
xy = pick(n, lambda p: 0.02 + 0.98 * smooth(0.35, 1.25, sample(kind, p)) * veg(p))
# Each leaflet: a stalk point and four rings of seven points, so the chevron and the midrib fold are real vertices.
ring, arc = np.array([.30, .52, .72, 1.0]), np.linspace(-1, 1, 7)
size = np.clip(rng.lognormal(math.log(0.0088), 0.36, n), 0.004, 0.016); hgt = rng.uniform(0.018, 0.046, n); az = rng.random(n) * 6.283
base = jitter([0.054, 0.090, 0.021], n, 0.15, 0.05)
yellowed = rng.random(n) < 0.06; base[yellowed] = jitter([0.105, 0.112, 0.036], int(yellowed.sum()), 0.2)
notch = 1 - 0.13 * np.exp(-(arc / 0.22) ** 2)
spread = np.array([.50, .62, .66, .56])[:, None] * arc[None]                    # half-angle of each ring: narrow enough to part the leaflets
rr = ring[:, None] * np.where(np.arange(4)[:, None] == 3, notch, 1) * (1 - 0.10 * arc[None] ** 2)
lx, ly = np.r_[0.06, (rr * np.cos(spread * 1.35)).ravel()], np.r_[0, (rr * np.sin(spread * 1.35)).ravel()]
fold = np.r_[0, np.broadcast_to(np.abs(arc), (4, 7)).ravel()] * np.hypot(lx, ly)
chev = np.r_[0, (np.array([.0, .40, .80, .0])[:, None] * np.clip(1.15 - np.abs(arc), 0, 1)[None]).ravel()]
shade = np.r_[0.8, (np.array([.9, .97, 1, .60])[:, None] * np.where(np.abs(arc) < .1, 1.22, 1)[None]).ravel()]
Q = 29; V = np.empty((n, 3, Q, 3)); K = np.empty((n, 3, Q, 3)); tilt = rng.normal(0, 0.30, (n, 2))
for j in range(3):
    ang = az + j * 2.094 + rng.normal(0, .14, n); sz = size * rng.uniform(.82, 1.1, n)
    dx = (np.cos(ang)[:, None] * lx - np.sin(ang)[:, None] * ly) * sz[:, None]; dy = (np.sin(ang)[:, None] * lx + np.cos(ang)[:, None] * ly) * sz[:, None]
    V[:, j, :, 0], V[:, j, :, 1] = xy[:, :1] + dx, xy[:, 1:] + dy
    V[:, j, :, 2] = (sample(H, xy) + hgt)[:, None] + tilt[:, :1] * dx + tilt[:, 1:] * dy + fold * sz[:, None] * rng.uniform(.1, .45, n)[:, None]
    K[:, j] = base[:, None] * (shade[None, :, None] * np.exp(rng.normal(0, .07, n))[:, None, None]) * (1 - chev[None, :, None]) + np.array([.150, .175, .085]) * chev[None, :, None] * np.exp(rng.normal(0, .15, n))[:, None, None]
ft = [[0, 1 + i, 2 + i] for i in range(6)]
for r_ in range(3):
    for i in range(6):
        a_ = 1 + r_ * 7 + i; ft += [[a_, a_ + 7, a_ + 8], [a_, a_ + 8, a_ + 1]]
ft = np.array(ft)
make("clover", V.reshape(-1, 3), tris=(ft[None] + (np.arange(n * 3) * Q)[:, None, None]).reshape(-1, 3), col=K.reshape(-1, 3), rough=np.repeat(rng.uniform(.58, .76, n), 3 * Q))

n = C["rosettes"]                                            # broad-leaved rosettes (plantain, dandelion)
for kind_, per, wide_, long_, share in (("plantain", 7, (0.012, 0.024), (0.028, 0.062), .5), ("yarrow", 11, (0.004, 0.008), (0.03, 0.075), .5)):
    q = int(n * share); cxy = pick(q, veg); m = q * per
    leaf = np.repeat(jitter([0.070, 0.096, 0.032], q, 0.11), per, 0) * np.exp(rng.normal(0, 0.15, (m, 1)))
    keep = rng.random(m) < .8; sel = lambda v: v[keep]
    strips(kind_, np.repeat(cxy, per, 0)[keep] + rng.normal(0, .003, (int(keep.sum()), 2)), sel(np.repeat(rng.uniform(*long_, q), per) * rng.uniform(0.45, 1.2, m)), sel(np.repeat(rng.uniform(*wide_, q), per) * rng.uniform(.75, 1.15, m)),
           sel(np.repeat(rng.random(q) * 6.283, per) + np.tile(np.arange(per), q) * 2.4 + rng.normal(0, .45, m)), sel(rng.uniform(0.1, 0.8, m)), sel(rng.uniform(0.3, 1.3, m)),
           sel(rng.uniform(.001, .005, m)), leaf[keep] * 1.2, leaf[keep], 0.66, seg=8, fold=0.16)

n = C["blades"]                                              # living grass in tufts, leaning with its tuft
tufts = pick(n // 18, veg)
ti = rng.integers(0, len(tufts), n)
big = np.clip(rng.lognormal(0, .35, len(tufts)), .5, 2)[ti]; off_ = rng.normal(0, 0.009, (n, 2)) * big[:, None]; xy = tufts[ti] + off_
out_ = np.arctan2(off_[:, 1], off_[:, 0]) + rng.normal(0, .5, n)                 # blades fan out from their tuft
az = np.where(rng.random(n) < 0.25, (rng.random(len(tufts)) * 6.283)[ti] + rng.normal(0, 0.6, n), out_)
wet_ = np.clip(sample(lush, tufts), -1.8, 1.8)[ti]; tone = np.exp(rng.normal(0, 0.13, len(tufts)))[ti][:, None] * np.exp(-0.05 * wet_)[:, None] * np.exp(wet_[:, None] * np.array([-.07, .01, -.04]))
tipc = jitter([0.070, 0.124, 0.027], n, 0.18, 0.06) * tone
yel = rng.random(n) < 0.08 * np.exp(-0.55 * wet_)
tipc[yel] = jitter([0.215, 0.185, 0.080], int(yel.sum()), 0.2)
strips("blades", xy, rng.lognormal(math.log(0.042), 0.42, n) * big ** .5, np.clip(rng.lognormal(math.log(0.0028), 0.36, n), .0014, .0062), az, rng.uniform(0.35, 1.25, n),
       rng.uniform(0.5, 1.5, n), rng.uniform(0.001, 0.012, n), tipc * np.array([1.2, 1.0, 1.0]) * 0.72, tipc, 0.68, seg=7, fold=0.16, die=0.30)

finish()
