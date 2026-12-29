"""Weight for the clips (template 1.5): mass that starts late, runs on and settles.

The keys say where the body and the weapon go. This module adds what their mass does on the way:

- inertia: a damped spring rides on every track. It follows steady motion exactly, trails when the
  motion starts, runs past when it stops and settles. The trunk is stiff, the head and the arms are
  looser, and a launcher is far slower than a pistol.
- reaction: a weapon that is swung or caught pushes the body the other way, in proportion to its mass.
- impact: the trunk, shoulders and head give after each footfall.

Every offset is zero, at rest, at both ends of a one-shot clip and wherever a hand meets a socket, so
clip joins, contacts, markers and lengths stay as authored. Style reference only: a grounded,
physical look; no captured or extracted motion."""
from __future__ import annotations

import math

STEP = 1 / 120
BODY = {                     # natural frequency (rad/s), damping, share of the error used, limit
    "twist": (15.0, 0.55, 0.50, 4.0), "flex": (15.0, 0.55, 0.50, 4.0), "lean": (15.0, 0.55, 0.50, 3.0),
    "neck": (14.0, 0.60, 0.40, 3.0), "head_x": (14.0, 0.60, 0.40, 4.0), "head_y": (14.0, 0.60, 0.40, 3.0),
    "head_z": (13.0, 0.60, 0.40, 5.0), "clav_l": (14.0, 0.60, 0.40, 2.0), "clav_r": (14.0, 0.60, 0.40, 2.0),
    "arm_l": (11.0, 0.50, 0.45, (3.0, 8.0, 7.0, 0.0)), "arm_r": (11.0, 0.50, 0.45, (3.0, 8.0, 7.0, 0.0))}
# Per weapon slot: spring, limits (m, deg) and how hard the body feels it.
WEAPON = {"light": dict(w=25.0, z=0.62, pos=0.010, rot=3.0, push=0.10),
          "medium": dict(w=17.0, z=0.55, pos=0.016, rot=3.5, push=0.28),
          "heavy": dict(w=12.0, z=0.55, pos=0.030, rot=5.0, push=0.45),
          "grenade": dict(w=26.0, z=0.65, pos=0.008, rot=3.0, push=0.08),
          "tool": dict(w=24.0, z=0.62, pos=0.010, rot=3.0, push=0.10), "charge": dict(w=18.0, z=0.60, pos=0.012, rot=3.0, push=0.20)}
# Living hold in the aim and ready loops: sag of the muzzle and drift, growing with the mass.
HOLD = {"light": (0.0012, 0.25), "medium": (0.0022, 0.45), "heavy": (0.0045, 0.90), "grenade": (0.0, 0.0), "tool": (0.0014, 0.30), "charge": (0.0025, 0.35)}


def ease(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * t * (t * (6 * t - 15) + 10)


def soft(v, limit):
    return limit * math.tanh(v / limit) if limit > 0 else 0.0


def spring(track, w, z, loop=False):
    """Offset of a damped mass from its track (list of vectors, one per STEP)."""
    n, m = len(track), len(track[0])
    x, v = list(track[0]), [0.0] * m
    out = [None] * n
    for lap in range(3 if loop else 1):
        for i in range(n):
            j = (i + 1) % (n - 1) if loop else min(i + 1, n - 1)
            p, q = track[i], track[j]
            out[i] = tuple(x[c] - p[c] for c in range(m))
            for c in range(m):
                a = w * w * (p[c] - x[c]) + 2 * z * w * ((q[c] - p[c]) / STEP - v[c])
                v[c] += a * STEP
                x[c] += v[c] * STEP
            if loop and i == n - 1:
                x = [a + b for a, b in zip(track[0], out[i])]
    return out


def at(samples, t):
    f = max(0.0, min(len(samples) - 1.0, t / STEP))
    i = min(int(f), len(samples) - 2)
    return tuple(a + (b - a) * (f - i) for a, b in zip(samples[i], samples[i + 1]))


def ends(t, T, loop=False, rise=0.10, fall=0.22):
    return 1.0 if loop else ease(0.0, rise, t) * ease(T, T - fall, t)


def body_tracks(sample, T, loop=False):
    """Springs of the body parameters over a clip; sample(t) gives the keyed parameters."""
    n = max(2, int(round(T / STEP)) + 1)
    bs = [sample(i * STEP) for i in range(n)]
    out = {}
    for k, (w, z, share, limit) in BODY.items():
        if k not in bs[0]:
            continue
        tup = isinstance(bs[0][k], tuple)
        vals = [b[k] if tup else (b[k],) for b in bs]
        if max(max(v) - min(v) for v in zip(*vals)) < 1e-6:
            continue
        lim = limit if isinstance(limit, tuple) else (limit,) * len(vals[0])
        out[k] = (tup, [tuple(soft(c * share, l) for c, l in zip(e, lim)) for e in spring(vals, w, z, loop)])
    drop = [(b["pelvis"][2] + (b["G"][5] if "G" in b else 0.0),) for b in bs]
    out["_drop"] = (True, spring(drop, 14.0, 0.6, loop))
    return out


def body_with(tracks, b, t, gate):
    """The keyed parameters b plus their inertia, and the give of the trunk when the hips stop a fall."""
    b = dict(b)
    for k, (tup, s) in tracks.items():
        e = at(s, t)
        if k == "_drop":
            give = -e[0] * gate
            b["flex"] += soft(give * 70.0, 5.0)
            b["head_x"] += soft(give * 45.0, 4.0)
            b["clav_l"] -= soft(give * 40.0, 3.0)
            b["clav_r"] -= soft(give * 40.0, 3.0)
        elif tup:
            b[k] = tuple(a + c * gate for a, c in zip(b[k], e))
        else:
            b[k] += e[0] * gate
    return b


def impact(ph, strikes, period, reverse_from=None):
    """0..1 give after each footfall: peaks about 0.07 s after contact, gone within 0.3 s. A gait
    that is exported in reverse passes its stance share, so the give follows its own contact."""
    total = 0.0
    for s in strikes:
        x = ((ph - s) % 1.0) * period if reverse_from is None else ((s + reverse_from - ph) % 1.0) * period
        q = x / 0.07
        total += q * q * math.exp(2.0 * (1.0 - q))
    return min(1.0, total)
