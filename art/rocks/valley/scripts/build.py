"""Grey bedded valley rock: three boulders, three stones and one outcrop for the foot of the cliffs."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_template"))
from rock import *


def block(v):
    """A piece that broke off along its beds and joints and came to rest tilted. The spec gives its proportions and what broke off."""
    w, d, h = v["size"]; s = max(w, d, h); r = np.random.default_rng(v["seed"]); R = turned(*v["tilt"]); c = (0, 0, h * v.get("centre", .30))
    a, b, t = v["block"][0] / 2, v["block"][1] / 2, v["block"][2] / 2; k = s * v.get("wear", .012); skew = lambda m=.13: r.uniform(-m, m)
    planes = [((skew(.05), skew(.05), 1), t), ((skew(.07), skew(.07), -1), t)]
    planes += [((1, skew(), skew()), a), ((-1, skew(), skew()), a), ((skew(), 1, skew()), b), ((skew(), -1, skew()), b)]
    for n, reach in v["broken"]:                                                  # corners that broke away; reach 1 only touches the corner of the box
        planes.append((n, reach * float(np.abs(np.array(n) / np.linalg.norm(n) * [a, b, t]).sum())))

    def f(p):
        p = [p[0] - c[0], p[1] - c[1], p[2] - c[2]]; q = [R[i][0] * p[0] + R[i][1] * p[1] + R[i][2] * p[2] for i in range(3)]
        q = [x + noise(q, s * .5, v["seed"] + i) * s * .012 for i, x in enumerate(q)]; o = cuts(q, planes, k)
        for n, reach, up in v.get("steps", []):                                    # a slab missing on one side: down to a bed, back to a joint
            m = np.array(n, float) / np.linalg.norm(n); side = q[0] * m[0] + q[1] * m[1] - reach * (a * abs(m[0]) + b * abs(m[1])) + noise(q, s * .3, v["seed"] + 20) * s * .02
            o = smax(o, -smax(-side, -(q[2] - up * t), k), k)
        layers, _ = beds(q, s * v["bed"], s * .013, v["seed"] + 7, groove=.6, tilt=(0, 0)); chips = np.maximum(noise(q, s * .16, v["seed"] + 11) - .45, 0) * s * .03
        return o + layers * np.clip(noise(q, s * .6, v["seed"] + 9) + .6, 0, 1) + chips + noise(q, s * .09, v["seed"] + 12) * s * .004
    return f


def outcrop(v):
    """Upright joints split the rock into columns of unlike width, height and reach; each steps back from bed to bed. The front is -y."""
    w, d, h = v["size"]; r = np.random.default_rng(v["seed"]); cols = []
    for row, count in ((0, 6), (1, 5)):                                           # tall ones behind, lower ones in front
        edge = np.cumsum(np.concatenate([[0], r.uniform(.8, 1.5, count)])); edge = edge / edge[-1] * w * (.94 if row == 0 else .80) - w * (.47 if row == 0 else .42)
        for i in range(count):
            mid = (edge[i] + edge[i + 1]) / 2; low = min(1, abs(mid + .7) / (w / 2)); tall = h * ((.44, .76, .83, .93, .85, .38)[i] if row == 0 else (1 - .62 * low ** 1.4) * (.30, .66, .42, .80, .24)[i])
            front = (-.9 + r.uniform(-.5, .5) if row == 0 else -d / 2 + r.uniform(.1, 1.5)) + 1.2 * low ** 2
            cols.append((edge[i] - .14, edge[i + 1] + .14, tall, front, r.uniform(-.07, .07), r.uniform(-.07, .07), r.uniform(.05, .22), r.uniform(-.06, .26), int(r.integers(1000))))

    planes = np.array([.5, 1.5, 2.3, 3.4, 4.3, 5.4]); shift = np.array([0, .13, -.09, .15, -.05, .09, -.05])

    ridge = lambda x: h * .70 * (1 - .55 * np.clip(abs(x + .5) / (w / 2), 0, 1.2) ** 2)  # top of the core along the outcrop

    def far():
        """The core as a strip of seven cross-sections, and six open boxes for the columns that rise above it: 100 triangles."""
        verts, faces = [], []
        for x0, x1, tall, front, la, lb, lean, slope, seed in sorted(cols, key=lambda c: -(c[1] - c[0]) * (c[2] - ridge((c[0] + c[1]) / 2)))[:6]:
            step = tall * (lean * .5 + .18); back = d / 2 - .1; n = len(verts); lift = lambda x, y: tall - slope * (x - x0) + y * .10 + x * .14 + y * .06
            low = [(x0 - .55, front), (x1 + .55, front), (x1 + .55, back), (x0 - .55, back)]; top = [(x0 + .05, front + step), (x1 - .05, front + step), (x1 - .05, back - .5), (x0 + .05, back - .5)]
            verts += [(x, y, -v["baseDepth"]) for x, y in low] + [(x, y, lift(x, y)) for x, y in top]
            faces += [(n + a, n + (a + 1) % 4, n + 4 + (a + 1) % 4, n + 4 + a) for a in range(4)] + [(n + 4, n + 5, n + 6, n + 7)]
        n = len(verts)
        for x in np.linspace(-w * .47 - .1, w * .47 - .1, 7):
            top = ridge(x) + .14 * x; front = -1.75 + 1.1 * min(abs(x + .5) / (w / 2), 1.2) ** 2
            verts += [(x, front - 1, -v["baseDepth"]), (x, front + top * .13 + .1, top), (x, d / 2 - .1 - top * .10, top), (x, d / 2 - .1, -v["baseDepth"])]
        for i in range(n, n + 24, 4): faces += [(i + a, i + 4 + a, i + 5 + a, i + 1 + a) for a in range(3)]
        return verts, [], faces + [(n, n + 1, n + 2, n + 3), (n + 27, n + 26, n + 25, n + 24)]

    def f(p):
        p = [x + noise(p, 2.6, v["seed"] + i) * .16 for i, x in enumerate(p)]; x, y, z = p; dip = z - x * .14 - y * .06; o = None
        x = x + shift[np.searchsorted(planes, dip)]                                # blocks slid along beds that run through the whole rock, so no joint runs top to bottom
        for x0, x1, tall, front, la, lb, lean, slope, seed in cols:
            q = np.random.default_rng(seed); cut = np.cumsum(q.uniform(.55, 1.5, 14)) - 1.6; bed = np.searchsorted(cut, dip); near = np.minimum(abs(dip - cut[np.clip(bed, 0, 13)]), abs(dip - cut[np.clip(bed - 1, 0, 13)]))
            back = (np.cumsum(q.uniform(0, .42, 15)) + q.uniform(-.10, .16, 15))[bed]                                # ledges: each bed lies a little further back
            face = front + np.maximum(z, 0) * lean * .5 + back - y + .10 * np.exp(-(near / .07) ** 2)
            wide = np.array([.62, .46, .55, .20, .16, .14, .14])[np.searchsorted(planes, dip)]      # beds run on across the joints, least at the top
            c = smax(smax(x0 - wide + z * la - x, x - x1 - wide - z * lb, .05), smax(face, dip - tall + slope * (x - x0) - y * .10 + .10 * noise(p, 1.1, seed), .06), .05)
            c = smax(c, (x - x1) * .55 + (dip - tall) + .28 if seed % 2 else (x0 - x) * .5 + (dip - tall) + .25, .04)      # one top corner has gone
            o = c if o is None else np.minimum(o, c)
        # A solid core close behind the face, stepped along the same beds: joints stay shallow and beds run across them.
        ledge = np.array([-.35, .15, -.12, .22, .05, .35, .5])[np.searchsorted(planes, dip)]; low = np.clip(abs(x + .5) / (w / 2), 0, 1.2)
        core = smax(smax(-1.75 + np.maximum(z, 0) * .13 + ledge + 1.1 * low ** 2 - y, dip - h * .70 * (1 - .55 * low ** 2) + .2 * noise(p, 1.3, v["seed"] + 31), .06), abs(x + .1) - w * .47, .06)
        o = np.minimum(o, core); o = smax(o, y - d / 2 + np.maximum(z, 0) * .10, .3); chips = np.maximum(noise(p, .55, v["seed"] + 11) - .4, 0) * .16
        return o + chips + noise(p, .26, v["seed"] + 12) * .022
    f.far = far
    return f


build({"boulder": block, "stone": block, "cliff": outcrop})
