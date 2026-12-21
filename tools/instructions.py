"""Renders the steps and parts with LeoCAD and lays out the building
instructions as a PDF, in the style of a LEGO® booklet.

  .venv/bin/python tools/instructions.py model/emkay-brick-pi5-5in.mpd

Needs LeoCAD (leocad, or the org.leocad.LeoCAD flatpak) and the LDraw
library in ~/ldraw (or $LDRAWDIR).
"""
import json
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

sys.path.insert(0, os.path.dirname(__file__))
import ldraw  # noqa: E402

LDRAW = ldraw.LDRAW
BRICKLINK = {15: ("White", 1), 0: ("Black", 11), 72: ("Dark Bluish Gray", 85),
             71: ("Light Bluish Gray", 86), 47: ("Trans-Clear", 12)}
BLUE = HexColor("#0b5cad")
NOTES = {
    "base": "Three 6×16 plates make the floor.",
    "usb": "Leave the 2-stud gap in the back wall: the USB-C cable comes in here.",
    "electronics": ("Speaker behind the grille. Lay the XVF3800 board on the four "
                    "round towers, LEDs up, with a microphone under each hole. "
                    "USB-C cables go up through the hole at the back."),
    "screen": ("Slide the screen in from the top, Raspberry Pi on its back, "
               "cables down through the hole in the deck. Then close the top."),
    "base_phone": "Two plates make the floor.",
    "cable": "Leave the 2-stud gap in the back wall: the cable comes out here.",
    "hole": "Leave the 4×2 hole: the phone's plug goes down here.",
    "phone": ("Plug the angled cable into the phone, put the plug down through "
              "the hole, and stand the phone in the slot, leaning on the back."),
}


def leocad():
    if shutil.which("leocad"):
        return ["leocad"]
    return ["flatpak", "run", "org.leocad.LeoCAD"]


def render(model, out, *, step=None, last=None, size=900, angles=(25, -30)):
    cmd = leocad() + ["-l", LDRAW, model, "-i", out, "-w", str(size),
                      "-h", str(size), "--camera-angles", str(angles[0]),
                      str(angles[1]), "--aa-samples", "4", "--orthographic",
                      "--zplanes", "1", "100000"]
    if step:
        cmd += ["-f", str(step), "-t", str(last or step), "--highlight",
                "--highlight-color", "#FFFFB000"]
    subprocess.run(cmd, check=True, capture_output=True)


def whiten(im):
    """If LeoCAD drew on another colour than white, flood the background white.
    Strict: dark parts can be shaded close to LeoCAD's dark grey."""
    for xy in ((0, 0), (im.width - 1, 0), (0, im.height - 1),
               (im.width - 1, im.height - 1)):
        if im.getpixel(xy) != (255, 255, 255):
            ImageDraw.floodfill(im, xy, (255, 255, 255), thresh=4)
    return im


def trim(path, pad=20):
    im = whiten(Image.open(path).convert("RGB"))
    bg = Image.new("RGB", im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).getbbox()
    if box:
        box = (max(0, box[0] - pad), max(0, box[1] - pad),
               min(im.width, box[2] + pad), min(im.height, box[3] + pad))
        im = im.crop(box)
    im.save(path)
    return im.size


CALLOUT = (223, 238, 252)


def on_colour(path, colour):
    """A copy of a part picture with its white background in another colour."""
    im = Image.open(path).convert("RGB")
    for xy in ((0, 0), (im.width - 1, 0), (0, im.height - 1),
               (im.width - 1, im.height - 1)):
        if im.getpixel(xy) == (255, 255, 255):
            ImageDraw.floodfill(im, xy, colour, thresh=10)
    out = path[:-4] + "_c.png"
    im.save(out)
    return out


def part_pictures(data, folder):
    os.makedirs(folder, exist_ok=True)
    seen = {}
    for s in data["steps"]:
        for p in s["parts"]:
            key = f'{p["part"]}_{p["colour"]}'
            if key in seen:
                continue
            ldr = os.path.join(folder, key + ".ldr")
            png = os.path.join(folder, key + ".png")
            if not os.path.exists(png):
                with open(ldr, "w") as f:
                    f.write(f'1 {p["colour"]} 0 0 0 1 0 0 0 1 0 0 0 1 {p["part"]}.dat\n')
                render(ldr, png, size=300, angles=(30, -40))
                trim(png, pad=6)
                on_colour(png, CALLOUT)
            seen[key] = png
    return seen


def size_of(part):
    """How big a part looks next to the others: 1.0 for a 1x8 brick."""
    pts = ldraw.points(part + ".dat")
    ext = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
    return max(0.3, min(1.0, (sum(e * e for e in ext) ** 0.5) / 165))


def draw_image(c, path, x, y, w, h, scale=1.0):
    im = Image.open(path)
    k = min(w / im.width, h / im.height) * scale
    iw, ih = im.width * k, im.height * k
    c.drawImage(ImageReader(path), x + (w - iw) / 2, y + (h - ih) / 2, iw, ih)


def callout(c, parts, pics, x, top, maxw):
    """The box of parts for this step, top-left like a LEGO booklet."""
    cell, gap = 78, 8
    cols = max(1, min(len(parts), int(maxw // (cell + gap))))
    rows = (len(parts) + cols - 1) // cols
    w = cols * (cell + gap) + gap
    h = rows * (cell + 22) + gap
    c.setFillColor(HexColor("#dfeefc"))
    c.setStrokeColor(BLUE)
    c.roundRect(x, top - h, w, h, 8, fill=1, stroke=1)
    for i, p in enumerate(parts):
        cx = x + gap + (i % cols) * (cell + gap)
        cy = top - gap - (i // cols + 1) * (cell + 22) + 22
        draw_image(c, pics[f'{p["part"]}_{p["colour"]}'][:-4] + "_c.png", cx, cy + 4, cell,
                   cell - 14, size_of(p["part"]))
        c.setFillColor(HexColor("#000000"))
        c.setFont("Helvetica-Bold", 11)
        c.drawString(cx + 2, cy - 4, f'{p["count"]}x')
        c.setFont("Helvetica", 7)
        c.drawRightString(cx + cell, cy - 4, p["part"])
    return h


def footer(c, page, W):
    c.setFont("Helvetica", 8)
    c.setFillColor(HexColor("#666666"))
    c.drawString(30, 18, "Emkay Brick · built on Emkay and OpenVoiceOS · emkay.ai")
    c.drawRightString(W - 30, 18, str(page))


def wrap(c, text, x, y, width, font="Helvetica", size=11, leading=14):
    c.setFont(font, size)
    line = ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if c.stringWidth(trial, font, size) > width:
            c.drawString(x, y, line)
            y -= leading
            line = word
        else:
            line = trial
    if line:
        c.drawString(x, y, line)
    return y - leading


def split_stand_ins(mpd, folder):
    """LeoCAD frames a picture by the parts it knows from the library, and
    leaves out stand-ins kept inside the model file – so a tall phone gets
    cut off. Put the stand-ins into the library and render the main model."""
    files, cur = {}, None
    for line in open(mpd, encoding="utf-8"):
        if line.startswith("0 FILE "):
            cur = line[7:].strip()
            files[cur] = []
            continue
        files[cur].append(line)
    names = list(files)
    for n in names[1:]:
        with open(os.path.join(LDRAW, "parts", n), "w") as f:
            f.writelines(files[n])
    main = os.path.join(folder, names[0])
    with open(main, "w") as f:
        f.writelines(files[names[0]])
    return main


def main(model):
    name = os.path.splitext(os.path.basename(model))[0]
    root = os.path.join(os.path.dirname(model), "..")
    data = json.load(open(os.path.splitext(model)[0] + ".json"))
    work = os.path.join(root, "render", name)
    os.makedirs(os.path.join(work, "steps"), exist_ok=True)
    n = len(data["steps"])
    model = split_stand_ins(model, work)

    render(model, os.path.join(work, "steps", "step.png"), step=1, last=n)
    steps = []
    for i in range(1, n + 1):
        p = os.path.join(work, "steps", f"step{i:02d}.png")
        trim(p)
        steps.append(p)
    hero = os.path.join(work, "hero.png")
    render(model, hero, size=1400, angles=(15, -25))
    trim(hero, pad=30)
    os.makedirs(os.path.join(root, "images"), exist_ok=True)
    Image.open(hero).save(os.path.join(root, "images", name + ".png"))
    pics = part_pictures(data, os.path.join(root, "render", "parts"))

    out = os.path.join(root, "instructions", name + ".pdf")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    W, H = landscape(A4)
    c = canvas.Canvas(out, pagesize=(W, H))
    info = data.get("info", {})
    c.setTitle(f'{info.get("title", "Emkay Brick")} – building instructions')
    c.setAuthor("Andreas Lorensen")

    # cover
    total = sum(p["count"] for s in data["steps"] for p in s["parts"])
    draw_image(c, hero, W * 0.42, 40, W * 0.55, H - 80)
    c.setFillColor(BLUE)
    c.setFont("Helvetica-Bold", 44 if len(info.get("title", "")) < 14 else 34)
    c.drawString(40, H - 100, info.get("title", "Emkay Brick"))
    c.setFillColor(HexColor("#222222"))
    c.setFont("Helvetica", 16)
    c.drawString(42, H - 130, info.get("subtitle", ""))
    c.setFont("Helvetica-Bold", 22)
    c.drawString(42, H - 190, f"{total} pieces")
    c.setFont("Helvetica", 10)
    y = wrap(c, "A voice assistant with a screen, built from LEGO® bricks. "
             "Built on Emkay and OpenVoiceOS.", 42, H - 230, W * 0.36)
    wrap(c, "LEGO® is a trademark of the LEGO Group, which does not sponsor, "
         "authorize or endorse this project.", 42, 60, W * 0.36, size=8, leading=10)
    c.showPage()

    # what goes inside
    page = 2
    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(BLUE)
    c.drawString(40, H - 60, "You also need")
    c.setFillColor(HexColor("#222222"))
    y = H - 100
    for line in info.get("needs", []):
        c.setFont("Helvetica", 13)
        c.drawString(56, y, "•  " + line)
        y -= 24
    footer(c, page, W)
    c.showPage()

    for i, (s, img) in enumerate(zip(data["steps"], steps), start=1):
        page += 1
        c.setFillColor(HexColor("#000000"))
        c.setFont("Helvetica-Bold", 40)
        c.drawString(34, H - 64, str(i))
        h = callout(c, s["parts"], pics, 96, H - 26, W * 0.42) if s["parts"] else 0
        note = NOTES.get(s["note"] or "")
        img_top = H - 30
        if note:
            c.setFillColor(HexColor("#fff4d6"))
            c.setStrokeColor(HexColor("#e0a800"))
            c.roundRect(W * 0.55, H - 110, W * 0.42, 80, 8, fill=1, stroke=1)
            c.setFillColor(HexColor("#222222"))
            wrap(c, note, W * 0.55 + 12, H - 52, W * 0.42 - 24, size=10, leading=13)
            img_top = H - 120
        draw_image(c, img, 40, 40, W - 80, min(img_top, H - 40 - h) - 40)
        footer(c, page, W)
        c.showPage()

    # parts list
    page += 1
    total_parts = {}
    for s in data["steps"]:
        for p in s["parts"]:
            k = (p["part"], p["colour"])
            q = total_parts.setdefault(k, dict(p, count=0))
            q["count"] += p["count"]
    c.setFont("Helvetica-Bold", 22)
    c.setFillColor(BLUE)
    c.drawString(40, H - 50, "All the pieces")
    items = sorted(total_parts.values(), key=lambda p: (p["colour"], p["part"]))
    cols, cw, ch = 6, (W - 80) / 6, 92
    per_page = cols * int((H - 120) // ch)
    for i, p in enumerate(items):
        if i and i % per_page == 0:
            footer(c, page, W)
            c.showPage()
            page += 1
        j = i % per_page
        col, row = j % cols, j // cols
        x, y = 40 + col * cw, H - 80 - (row + 1) * ch
        draw_image(c, pics[f'{p["part"]}_{p["colour"]}'], x, y + 30, 60, 56,
                   size_of(p["part"]))
        c.setFillColor(HexColor("#000000"))
        c.setFont("Helvetica-Bold", 12)
        c.drawString(x + 66, y + 66, f'{p["count"]}x')
        c.setFont("Helvetica", 8)
        c.drawString(x + 66, y + 54, p["part"])
        c.drawString(x + 66, y + 44, BRICKLINK[p["colour"]][0])
        c.setFont("Helvetica", 6.5)
        c.drawString(x, y + 22, p["name"][:38])
    footer(c, page, W)
    c.showPage()
    c.save()
    print(out, page, "pages")


if __name__ == "__main__":
    main(sys.argv[1])
