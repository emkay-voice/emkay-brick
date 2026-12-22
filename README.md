# <img src='https://raw.githubusercontent.com/emkay-voice/design/main/icons/emkay-brick.png' card_color='#000000' width='50' height='50' style='vertical-align:bottom'/> Emkay Brick

> **Concept** – an idea being tried out: designed and drawn, not yet built with real bricks.
> It may change a lot. Part counts and the fit of the screen and the board are still to be
> checked by hand.

An [Emkay](https://emkay.ai) you build yourself, from LEGO® bricks: a white foot with a speaker
grille and a glass deck over the microphones, and a black tower that holds the screen. Every piece
has its part number, and the building instructions are a booklet, step by step, like the ones in a
LEGO box.

![Emkay Brick](images/emkay-brick-pi5-5in.png)

## What goes inside

The same parts as [Emkay Reference](https://github.com/emkay-voice/emkay-reference/tree/main/emkay)
– nothing is made for it:

- Raspberry Pi 5, 2 GB (1 GB works, 2 GB recommended)
- Raspberry Pi Touch Display 2, 5″, with the Pi on its back
- ReSpeaker XMOS XVF3800 USB 4-mic array, the board without a case (99 mm round)
- A speaker, 4 Ω 3–5 W, about 40 mm, on the board's speaker connector
- A short USB-C cable from the board to the Pi, and the Raspberry Pi 27 W power supply
- A microSD card with [emkay-bootable](https://github.com/emkay-voice/emkay-bootable)

## How it fits together

- **The foot** (16 × 18 studs, 128 × 144 mm) is five bricks high and hollow. The speaker sits
  behind the black lattice grille in front. The round mic board lies on four round towers just
  under the deck, LEDs up.
- **The deck** is two layers: plates, then tiles across the seams. Over the board it is
  trans-clear, so the board's LED ring shines through. There are four holes, one over each
  microphone.
- **The tower** stands at the back of the deck, 15 bricks high. The screen slides in from the top
  and sits behind a one-stud lip. The Pi sits on its back, with the cables going down through a
  hole in the deck. The top is rounded with curved slopes.
- **The cable** comes in through a 2-stud gap at the bottom of the back wall.

The XVF3800 board is too wide to lie in the tower, which is why it lies in the foot, and why the
foot is deep. It also keeps a tall screen from tipping over.

## Build it

- The building instructions (PDF), with the full parts list at the back – part number, colour
  and how many: [Raspberry Pi and screen](instructions/emkay-brick-pi5-5in.pdf),
  [phone](instructions/emkay-brick-phone.pdf).
- [The model](model/emkay-brick-pi5-5in.mpd) as LDraw, to open in
  [LeoCAD](https://www.leocad.org), BrickLink Studio or LDView, and to import a parts list into
  BrickLink or Rebrickable.
- [model/emkay-brick-pi5-5in.json](model/emkay-brick-pi5-5in.json): the parts, step by step, for
  programs – for example the Bricks and Build Buddy skills.

The part numbers are LDraw's; they are the same as BrickLink's for every piece used here. The
colours are given by name (White, Black, Dark Bluish Gray, Light Bluish Gray, Trans-Clear).

## Variants

| Variant | Status |
|---|---|
| Raspberry Pi 5 + Touch Display 2, 5″ | drawn – 284 pieces, [instructions](instructions/emkay-brick-pi5-5in.pdf) |
| An old phone | drawn – 111 pieces, [instructions](instructions/emkay-brick-phone.pdf), see below |
| Touch Display 2, 7″ | planned: a 20-stud foot and tower |

### For an old phone

![Emkay Brick for a phone](images/emkay-brick-phone.png)

A phone has its own microphones and speaker, so the foot only has to hold it and lead the cable
away: 12 × 10 studs (96 × 80 mm), two bricks high. The phone stands in a slot behind a low lip
and leans on a back rest. The sides of the slot are open, so a phone of any width fits; up to
16 mm thick with its case. Its plug goes down through a hole in the deck – use an angled (90°)
cable – and the cable leaves through the back. Emkay runs in the phone's browser.

### Other screens

A different screen width means moving the tower's sides: one stud is 8 mm, and a jumper plate
takes half a stud.

## How it is made

The model is not drawn by hand: [tools/build_model.py](tools/build_model.py) places every brick
on a stud grid, checks that no two bricks take the same place, and writes the LDraw file with
one step per layer. [tools/instructions.py](tools/instructions.py) renders each step and each
part with LeoCAD and lays out the booklet. To build it again:

```sh
python3 tools/build_model.py
python3 -m venv .venv && .venv/bin/pip install reportlab pillow
.venv/bin/python tools/instructions.py model/emkay-brick-pi5-5in.mpd
```

It needs LeoCAD and the [LDraw parts library](https://library.ldraw.org) in `~/ldraw`. You don't
have to: when `tools/` changes on main, GitHub Actions builds the models and the PDFs on a virtual
screen and commits them.

## Questions and ideas

Ask, share an idea or show what you built in [Emkay's discussions](https://github.com/orgs/emkay-voice/discussions) – reading needs no account. Something that doesn't fit goes in this repo's [issues](https://github.com/emkay-voice/emkay-brick/issues).

## License

The model, the tools and the instructions are [CERN-OHL-P-2.0](LICENSE), like Emkay Reference:
build it, change it and share it. Built on Emkay and OpenVoiceOS – emkay.ai.

Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
LEGO® is a trademark of the LEGO Group, which does not sponsor, authorize or endorse this project.
Raspberry Pi is a trademark of Raspberry Pi Ltd; other product names belong to their owners.
