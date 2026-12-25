"""Where the slates lie. Shared by the baked surfaces and by the modelled blocks, so every modelled slate shows its own picture.

16 courses fill the 3 m tile. A roof block takes 8 of them (1.5 m in plan, 1.83 m along the slope), so the courses run on
from block to block. Shingles use the same slabs, each split into two or three.
"""
import random

COURSES, TILE = 16, 3.0


def layout(seed=77):
    """Per course a list of slabs: x (left edge, m), w, lift at the left and right lower corner (m), drop of its left and right lower corner (m; a few have slipped, a few have lost a corner), splits (0 to 1)."""
    r = random.Random(seed); out = []
    def far(a, b, gap):
        return all(min(abs(p - q), TILE - abs(p - q)) > gap for p in a for q in b)
    for c in range(COURSES):
        near = [out[k] for k in ({c - 1} | ({c - 7} if c == 7 else set()) | ({c - 8} if c == 8 else set()) | ({0} if c == 15 else set())) if 0 <= k < c]
        while True:
            w = [r.uniform(.21, .40) for _ in range(10)]; k = TILE / sum(w); w = [v * k for v in w]; x = r.uniform(0, .3); e = []
            for v in w:
                e.append(x % TILE); x += v
            if min(w) > .19 and far(e, [s["x"] for n in near for s in n], .028):
                break
        out.append([dict(x=a, w=b, lift=(r.uniform(.017, .029), r.uniform(.017, .029)), drop=(r.uniform(0, .014),) * 2, splits=[r.uniform(.42, .58)] if b < .29 else [r.uniform(.28, .38), r.uniform(.62, .72)]) for a, b in zip(e, w)])
    r = random.Random(seed + 1)                            # its own stream, so the baked pattern does not depend on it
    for slabs in out:
        for s in slabs:
            k = r.random(); a, t = r.uniform(-.002, .016), r.uniform(-.008, .008); s["drop"] = (a + t, a - t)
            if k < .09:                                    # slipped, hanging a little askew
                a, t = r.uniform(.030, .065), r.uniform(-.022, .022); s["drop"] = (a + t, a - t)
            elif k < .125:                                  # a corner has broken off
                a = -r.uniform(.020, .080); t = r.uniform(-.018, .012); s["drop"] = (a, t) if r.random() < .5 else (t, a)
    return out
