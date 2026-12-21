"""Builds the Emkay Brick as an LDraw model, step by step.

Grid: the foot is 16 studs wide (x 0-15, left to right seen from the front)
and 18 studs deep (z 0-17, front to back). Heights are counted in plates
(1 plate = 3.2 mm, 1 brick = 3 plates) from the table up.

  python3 tools/build_model.py            -> model/*.ldr and model/*.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import ldraw  # noqa: E402

W, D = 16, 18

# LDraw colour numbers
WHITE, BLACK, DARK, LIGHT, CLEAR = 15, 0, 72, 71, 47
COLOURS = {WHITE: "White", BLACK: "Black", DARK: "Dark Bluish Grey",
           LIGHT: "Light Bluish Grey", CLEAR: "Trans-Clear"}

# What each part is called in the part list
BRICK, PLATE, TILE = 3, 1, 1


def _ybox(part):
    ys = [p[1] for p in ldraw.points(part)]
    return min(ys), max(ys)


def height(part):
    """Height in plates, studs on top not counted."""
    lo, hi = _ybox(part)
    return int((hi - lo) // 8)


class Model:
    def __init__(self, name, w=None, d=None, info=None, props=()):
        self.name = name
        self.W, self.D = w or W, d or D
        self.info = info or {}
        self.props = list(props)
        self.steps = [[]]
        self.notes = [None]
        self.used = set()  # (x, z, plate level) cells taken

    def add(self, part, colour, x0, z0, level, rot=0):
        """Put a part with its front-left corner on cell (x0, z0), bottom at level."""
        part = part if part.endswith(".dat") else part + ".dat"
        w, d, mx, mz = ldraw.footprint(part, rot)
        h = height(part)
        for x in range(x0, x0 + w):
            for z in range(z0, z0 + d):
                if not (0 <= x < self.W and 0 <= z < self.D):
                    raise ValueError(f"{part} outside the grid at {x},{z}")
                for y in range(level, level + h):
                    if (x, z, y) in self.used:
                        raise ValueError(f"{part} collides at {x},{z},{y}")
                    self.used.add((x, z, y))
        X = x0 * 20 - self.W * 10 - mx
        Z = z0 * 20 - self.D * 10 - mz
        Y = -level * 8 - _ybox(part)[1]   # bottom of the part on the level
        self.steps[-1].append((part, colour, X, Y, Z, rot))

    def prop(self, name, X, Y, Z):
        """A stand-in (the screen) that is drawn but never counted as a part."""
        self.steps[-1].append((name, 16, X, Y, Z, 0))

    def step(self, note=None):
        if self.steps[-1]:
            self.steps.append([])
            self.notes.append(None)
        self.notes[-1] = note

    def mirror(self, part, colour, x0, z0, level, rot=0):
        """The part and its mirror image on the right-hand side."""
        w = ldraw.footprint(part + ".dat", rot)[0]
        self.add(part, colour, x0, z0, level, rot)
        self.add(part, colour, self.W - x0 - w, z0, level, rot)

    def fill(self, cells, colour, level, pieces):
        """Cover a set of cells with pieces, biggest first."""
        todo = set(cells)
        for z in range(self.D):
            for x in range(self.W):
                if (x, z) not in todo:
                    continue
                for part, rot in pieces:
                    w, d = ldraw.footprint(part + ".dat", rot)[:2]
                    need = {(x + i, z + j) for i in range(w) for j in range(d)}
                    if need <= todo:
                        self.add(part, colour, x, z, level, rot)
                        todo -= need
                        break
                else:
                    raise ValueError(f"cannot fill {x},{z}")

    def write(self, folder):
        os.makedirs(folder, exist_ok=True)
        lines = [f"0 {self.name}", f"0 Name: {self.name}.ldr",
                 "0 Author: Andreas Lorensen", "0 !LICENSE CERN-OHL-P-2.0", ""]
        steps = [s for s in self.steps if s]
        for s in steps:
            for part, colour, X, Y, Z, rot in s:
                m = " ".join(str(v) for v in ldraw.ROT[rot])
                lines.append(f"1 {colour} {X:g} {Y:g} {Z:g} {m} {part}")
            lines.append("0 STEP")
        main = [f"0 FILE {self.name}.ldr"] + lines
        with open(os.path.join(folder, self.name + ".mpd"), "w") as f:
            f.write("\n".join(main + [""] + self.props) + "\n")
        data = []
        for s, note in zip(self.steps, self.notes):
            if not s:
                continue
            count = {}
            for part, colour, *_ in s:
                if part.startswith("emkay-"):
                    continue
                count[(part, colour)] = count.get((part, colour), 0) + 1
            data.append({"note": note, "parts": [
                {"part": p[:-4], "colour": c, "colour_name": COLOURS[c],
                 "name": ldraw.title(p), "count": n}
                for (p, c), n in sorted(count.items())]})
        with open(os.path.join(folder, self.name + ".json"), "w") as f:
            json.dump({"name": self.name, "info": self.info, "steps": data}, f,
                      indent=1)
        return len(data)


# ---------------------------------------------------------------- the foot

TOWER_Z = 12            # the screen tower stands on rows 12-17
HOLES = {(x, z) for x in (4, 5, 10, 11) for z in (3, 4, 9, 10)}  # microphones
CABLE = {(x, z) for x in range(6, 10) for z in (14, 15)}          # cables up


def wall_level(k):
    return 1 + 3 * (k - 1)


def foot(m):
    m.notes[0] = "base"
    for z in (0, 6, 12):
        m.add("3027", DARK, 0, z, 0)

    front = {1: [("3008", 0), ("3008", 8)],
             2: [("3622", 1), ("3633", 4), ("3633", 8), ("3622", 12)],
             3: [("3010", 0), ("3633", 4), ("3633", 8), ("3010", 12)],
             4: [("3009", 1), ("3008", 7)],
             5: [("3008", 0), ("3008", 8)]}
    back = {1: [("3622", 0), ("3010", 3), ("3010", 9), ("3622", 13)],
            2: [("3009", 1), ("3009", 9)],
            3: [("3008", 0), ("3008", 8)],
            4: [("3009", 1), ("3008", 7)],
            5: [("3008", 0), ("3008", 8)]}
    for k in range(1, 6):
        m.step("usb" if k == 1 else None)
        y = wall_level(k)
        for part, x in front[k]:
            m.add(part, BLACK if part == "3633" else WHITE, x, 0, y)
        for part, x in back[k]:
            m.add(part, WHITE, x, D - 1, y)
        if k % 2:
            for z in (1, 9):
                m.mirror("3008", WHITE, 0, z, y, 90)
        else:
            for z in (0, 6, 12):
                m.mirror("3009", WHITE, 0, z, y, 90)

    # four round towers carry the microphone board
    m.step("electronics")
    for z in (3, 10):
        for k in range(4):
            m.mirror("3941", LIGHT, 3, z, 1 + 3 * k)
        m.mirror("4032a", LIGHT, 3, z, 13)
    m.step()

    # the deck: plates first, then tiles across the seams
    window = {(x, z) for x in range(1, 15) for z in range(1, 11)} - HOLES
    plates = {(x, z) for x in range(W) for z in range(D)} - HOLES - CABLE
    p_white = [("3460", 0), ("3460", 90), ("3034", 0), ("3666", 90),
               ("3020", 0), ("3020", 90), ("3710", 0), ("3710", 90),
               ("3022", 0), ("3023b", 0), ("3023b", 90), ("3024", 0)]
    p_clear = [("3020", 0), ("3020", 90), ("3022", 0), ("3710", 0),
               ("3710", 90), ("3023b", 0), ("3023b", 90), ("3024", 0)]
    m.fill(plates - window, WHITE, 16, p_white)
    m.step()
    m.fill(window, CLEAR, 16, p_clear)
    m.step()

    tiles = {(x, z) for x in range(W) for z in range(TOWER_Z)} - HOLES
    glass = {(x, z) for x in range(2, 14) for z in range(2, TOWER_Z)} - HOLES
    t_white = [("4162", 0), ("4162", 90), ("6636", 90), ("2431", 90),
               ("6636", 0), ("2431", 0), ("3068b", 0), ("3069b", 0),
               ("3069b", 90), ("3070b", 0)]
    t_clear = [("87079", 90), ("87079", 0), ("3068b", 0), ("2431", 90),
               ("2431", 0), ("3069b", 90), ("3069b", 0), ("3070b", 0)]
    m.fill(tiles - glass, WHITE, 17, t_white)
    m.step()
    m.fill(glass, CLEAR, 17, t_clear)
    m.step()


# --------------------------------------------------------------- the tower

def tower(m, layers=15):
    z0, zb = TOWER_Z, D - 1
    for k in range(1, layers + 1):
        y = 17 + 3 * (k - 1)
        if k == layers:
            m.step("screen")
            # front of the screen against the lips, bottom on the deck
            m.prop("emkay-screen-5in.dat", 0, -17 * 8, (z0 + 1) * 20 - D * 10)
        if k in (1, layers):
            for x in (0, 8):
                m.add("3008", BLACK, x, z0, y)
                m.add("3008", BLACK, x, zb, y)
            m.mirror("3001", BLACK, 0, z0 + 1, y, 90)
        elif k % 2:
            m.mirror("3622", BLACK, 0, z0, y)
            m.mirror("3001", BLACK, 0, z0 + 1, y, 90)
            m.mirror("3622", BLACK, 0, zb, y)
        else:
            m.mirror("3009", BLACK, 0, z0, y, 90)
            m.mirror("3010", BLACK, 1, z0 + 1, y, 90)
            m.mirror("3004", BLACK, 1, z0, y)
            if k == 8:
                m.add("3009", BLACK, 1, zb, y)
                m.add("3004", BLACK, 7, zb, y)
                m.add("3009", BLACK, 9, zb, y)
            else:
                m.mirror("3004", BLACK, 1, zb, y)
        m.step()
    top = 17 + 3 * layers
    m.add("3027", BLACK, 0, z0, top)
    m.step()
    # a soft top: curved slopes along the front and back edges
    for x in range(W):
        m.add("11477", BLACK, x, z0, top + 1, 0)
        m.add("11477", BLACK, x, D - 2, top + 1, 180)
    for x in (0, 8):
        m.add("3034", BLACK, x, z0 + 2, top + 1)
    m.step()
    for x in (0, 4, 8, 12):
        m.add("87079", BLACK, x, z0 + 2, top + 2)
    m.step()


# ------------------------------------------------------------ stand-ins

def _ring(cx, cy, r0, r1, a0, a1, colour, n=32, z=-1):
    """Part of a ring in the screen's plane (x right, y down), angles in degrees."""
    import math
    out = []
    for i in range(n):
        t0 = math.radians(a0 + (a1 - a0) * i / n)
        t1 = math.radians(a0 + (a1 - a0) * (i + 1) / n)
        pts = [(cx + r * math.cos(t), cy + r * math.sin(t))
               for r, t in ((r0, t0), (r1, t0), (r1, t1), (r0, t1))]
        out.append(f"4 {colour} " + " ".join(f"{x:.2f} {y:.2f} {z}" for x, y in pts))
    return out


def emkay_face(cx, cy, width):
    """Emkay's face from ovos-gui-web's emkay pack: two big lens eyes, white
    above and grey below, and a thick smile with round ends. Sizes are parts
    of the face's width, measured from the pack (480 wide)."""
    out = []
    ex, er = 0.234 * width, 0.18 * width        # eye centres and outer radius
    ey = cy - 0.17 * width
    for x in (cx - ex, cx + ex):
        out += _ring(x, ey, 0.54 * er, er, 180, 360, 15)   # upper half: white
        out += _ring(x, ey, 0.54 * er, er, 0, 180, 72)     # lower half: grey
    # the smile: a thick arc, the middle lower than the ends
    import math
    w, sag, t = 0.6 * width, 0.19 * 0.6 * width, 0.1 * width
    R = (w * w / 4 + sag * sag) / (2 * sag)
    half = math.degrees(math.asin(w / 2 / R))
    my = cy + 0.265 * width                      # middle of the smile's line
    centre = my - R
    out += _ring(cx, centre, R - t / 2, R + t / 2, 90 - half, 90 + half, 15, n=40)
    for sgn in (-1, 1):                          # round ends
        a = math.radians(90 + sgn * half)
        out += _ring(cx + R * math.cos(a), centre + R * math.sin(a), 0, t / 2,
                     0, 360, 15, n=16, z=-1.2)
    return out


def stand_in(name, title, w, h, t, aw, ah):
    """A screen or a phone that is drawn but not counted: a black slab with
    Emkay's face, drawn as plain geometry (no textures).
    Sizes in mm; the origin is the bottom of the front face."""
    k = 2.5                       # LDU per mm
    W2, H, T = w * k / 2, h * k, t * k
    AW, AH = aw * k, ah * k
    top = -(H + AH) / 2           # top of the picture, centred on the slab
    out = [f"0 FILE {name}", f"0 {title} stand-in", "0 !LDRAW_ORG Unofficial_Part",
           f"4 0 {-W2:g} 0 0 {W2:g} 0 0 {W2:g} {-H:g} 0 {-W2:g} {-H:g} 0",
           f"4 0 {-W2:g} 0 {T:g} {-W2:g} {-H:g} {T:g} {W2:g} {-H:g} {T:g} {W2:g} 0 {T:g}",
           f"4 0 {-W2:g} {-H:g} 0 {W2:g} {-H:g} 0 {W2:g} {-H:g} {T:g} {-W2:g} {-H:g} {T:g}",
           f"4 0 {-W2:g} 0 0 {-W2:g} 0 {T:g} {-W2:g} {-H:g} {T:g} {-W2:g} {-H:g} 0",
           f"4 0 {W2:g} 0 0 {W2:g} {-H:g} 0 {W2:g} {-H:g} {T:g} {W2:g} 0 {T:g}"]
    out += emkay_face(0, top + AH / 2, AW)
    return out + [""]


# Touch Display 2, 5": 91.46 x 143.4 x 8 mm, picture 62.1 x 110.4 mm
SCREEN_5 = stand_in("emkay-screen-5in.dat", "Touch Display 2 (5 inch)",
                    91.46, 143.4, 8, 62.1, 110.4)
# a typical phone: 75 x 155 x 9 mm, almost all screen
PHONE = stand_in("emkay-phone.dat", "Phone", 75, 155, 9, 69, 149)

PI_INFO = {
    "title": "Emkay Brick",
    "subtitle": "Raspberry Pi 5 · Touch Display 2 (5″) · XVF3800",
    "needs": ["Raspberry Pi 5, 2 GB (1 GB works, 2 GB recommended)",
              "Raspberry Pi Touch Display 2, 5″, with the Pi mounted on its back",
              "ReSpeaker XMOS XVF3800 USB 4-mic array (the board without case)",
              "Speaker, 4 Ω 3–5 W, about 40 mm, on the board's speaker connector",
              "USB-C cable from the board to the Pi, as short as you can find",
              "Raspberry Pi 27 W USB-C power supply",
              "microSD card with Emkay (see emkay-bootable)"],
}

PHONE_INFO = {
    "title": "Emkay Brick for a phone",
    "subtitle": "An old phone with Emkay in the browser",
    "needs": ["An old phone – any width; up to 16 mm thick, case included",
              "Emkay in the phone's browser: emkay.ai",
              "An angled (90°) charging cable for the phone – the plug goes "
              "down into the foot, and a straight plug is too long",
              "A USB power supply"],
}


# ---------------------------------------------------------- phone variant

def phone(m):
    """A small foot that only holds a phone: no board, no speaker.
    12 x 10 studs (96 x 80 mm). The sides of the slot are open, so a phone
    of any width fits; it leans on the back rest."""
    PW, PD = m.W, m.D
    hole = {(x, z) for x in range(4, 8) for z in (3, 4)}
    m.notes[0] = "base_phone"
    m.add("3028", DARK, 0, 0, 0)
    m.add("3029", DARK, 0, 6, 0)

    m.step("cable")
    for part, x in (("3009", 0), ("3009", 6)):
        m.add(part, WHITE, x, 0, 1)
    for part, x in (("3622", 0), ("3004", 3), ("3004", 7), ("3622", 9)):
        m.add(part, WHITE, x, PD - 1, 1)
    m.mirror("3008", WHITE, 0, 1, 1, 90)
    m.step()
    for part, x in (("3622", 1), ("3010", 4), ("3622", 8)):
        m.add(part, WHITE, x, 0, 4)
    for part, x in (("3010", 1), ("3010", 7)):
        m.add(part, WHITE, x, PD - 1, 4)
    m.mirror("3009", WHITE, 0, 0, 4, 90)
    m.mirror("3010", WHITE, 0, 6, 4, 90)

    m.step("hole")
    deck = {(x, z) for x in range(PW) for z in range(PD)} - hole
    m.fill(deck, WHITE, 7, [("3460", 0), ("3666", 0), ("3020", 0), ("3020", 90),
                            ("3710", 0), ("3710", 90), ("3022", 0), ("3023b", 0),
                            ("3023b", 90), ("3024", 0)])

    m.step()
    # the slot floor, and the lip that keeps the phone from sliding out
    slot = {(x, z) for x in range(PW) for z in (3, 4)} - hole
    m.fill(slot, WHITE, 8, [("6636", 0), ("2431", 0), ("3069b", 0), ("3070b", 0)])
    for x in (0, 6):
        m.add("3666", BLACK, x, 2, 8)
        m.add("3666", BLACK, x, 2, 9)
        m.add("6636", BLACK, x, 2, 10)
    m.step()
    for x in range(PW):
        m.add("11477", WHITE, x, 0, 8, 0)
        m.add("11477", WHITE, x, PD - 2, 8, 180)

    # the back rest, six bricks high
    for k in range(1, 7):
        m.step()
        y = 8 + 3 * (k - 1)
        if k % 2:
            for x in (0, 6):
                m.add("2456", BLACK, x, 5, y)
                m.add("3009", BLACK, x, 7, y)
        else:
            for x in (0, 4, 8):
                m.add("3001", BLACK, x, 5, y)
            for part, x in (("3622", 0), ("3009", 3), ("3622", 9)):
                m.add(part, BLACK, x, 7, y)
    m.step()
    for x in range(PW):
        m.add("11477", BLACK, x, 5, 26, 0)
    for x in (0, 6):
        m.add("6636", BLACK, x, 7, 26)

    m.step("phone")
    # the phone stands on the slot floor, its screen against the lip
    m.prop("emkay-phone.dat", 0, -9 * 8, 3 * 20 - PD * 10)


def main():
    out = os.path.join(os.path.dirname(__file__), "..", "model")
    m = Model("emkay-brick-pi5-5in", info=PI_INFO, props=SCREEN_5)
    foot(m)
    tower(m)
    print(m.name, m.write(out), "steps")
    m = Model("emkay-brick-phone", 12, 10, info=PHONE_INFO, props=PHONE)
    phone(m)
    print(m.name, m.write(out), "steps")


if __name__ == "__main__":
    main()
