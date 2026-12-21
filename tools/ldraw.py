"""Small LDraw helpers: find parts, measure them, place them on a stud grid.

Units: 1 stud = 20 LDU, a brick is 24 LDU tall, a plate 8 LDU.
LDraw's y axis points down, so "up" is negative y.
"""
import functools
import os

LDRAW = os.environ.get("LDRAWDIR", os.path.expanduser("~/ldraw"))
SEARCH = ["parts", "p", "parts/s", "p/48", "models"]

ROT = {
    0: (1, 0, 0, 0, 1, 0, 0, 0, 1),
    90: (0, 0, 1, 0, 1, 0, -1, 0, 0),
    180: (-1, 0, 0, 0, 1, 0, 0, 0, -1),
    270: (0, 0, -1, 0, 1, 0, 1, 0, 0),
}


def find(name):
    name = name.replace("\\", "/").lower()
    for d in SEARCH:
        p = os.path.join(LDRAW, d, name)
        if os.path.exists(p):
            return p
    return None


def title(part):
    with open(find(part), encoding="utf-8", errors="replace") as f:
        return f.readline()[2:].strip()


def _mul(m, v):
    return (m[0] * v[0] + m[1] * v[1] + m[2] * v[2],
            m[3] * v[0] + m[4] * v[1] + m[5] * v[2],
            m[6] * v[0] + m[7] * v[1] + m[8] * v[2])


@functools.lru_cache(maxsize=None)
def points(name):
    """All geometry points of a part, in the part's own coordinates."""
    path = find(name)
    if not path:
        return ()
    out = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            t = line.split()
            if not t:
                continue
            if t[0] == "1" and len(t) >= 15:
                x, y, z = map(float, t[2:5])
                m = tuple(map(float, t[5:14]))
                sub = " ".join(t[14:])
                for p in points(sub):
                    q = _mul(m, p)
                    out.append((q[0] + x, q[1] + y, q[2] + z))
            elif t[0] in ("3", "4"):
                v = list(map(float, t[2:]))
                for i in range(0, len(v) - 2, 3):
                    out.append(tuple(v[i:i + 3]))
    return tuple(out)


@functools.lru_cache(maxsize=None)
def footprint(part, rot=0):
    """(width_x, depth_z) in studs and the min x/z in LDU, after rotation."""
    pts = [_mul(ROT[rot], p) for p in points(part)]
    xs = [p[0] for p in pts]
    zs = [p[2] for p in pts]
    return (round((max(xs) - min(xs)) / 20), round((max(zs) - min(zs)) / 20),
            min(xs), min(zs))
