#!/usr/bin/env python3
"""Render the FIRST NOTE badge presentation card (1024x1024 PNG).

Draws the entrant's Detail Passport "FIRST NOTE" badge stamp as a clean,
print-style card: a gold seal stamp reading FIRST NOTE, the entrant name
(nonicon), the Prelude Pass number (Melody No. 0007), and the personal
eight-note melody (C - D - E - G - F - E - D - C) on a treble staff.

Local build tool only: it uses Pillow and system fonts, which are NOT
available in the grader. The finished entry.png bytes are shipped in the
repository and main.py (standard library only) copies them to /output.

Deterministic: no randomness, no clock, no network. Rendering twice
produces byte-identical PNG bytes.
"""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

SIZE = 1024
SUPER = 2  # supersampling factor; the 2048 canvas is downsampled at the end

INK = (28, 38, 52)
INK_SOFT = (62, 70, 84)
GOLD = (172, 134, 48)
GOLD_LIGHT = (206, 174, 102)
GOLD_DARK = (141, 110, 42)
GOLD_DEEP = (148, 112, 38)
PAPER_HI = (252, 249, 241)
PAPER_LO = (243, 235, 214)
PANEL = (255, 253, 247)
PANEL_EDGE = (214, 204, 176)
MUTED = (108, 100, 84)
FAINT = (126, 118, 102)
IVORY = (253, 248, 236)

SERIF = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SERIF_REG = "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf"
SANS = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SYMBOL = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

MELODY = ["C", "D", "E", "G", "F", "E", "D", "C"]
MELODY_NO = "0007"
ENTRANT = "nonicon"

# Treble staff: five lines, 18 px apart. Bottom line is E4; one diatonic
# step is 9 px. C4 sits on a ledger line below the staff.
STAFF_TOP = 726
STAFF_GAP = 18
NOTE_Y = {"C": 816, "D": 807, "E": 798, "F": 789, "G": 780}


def font(path, size):
    return ImageFont.truetype(path, int(round(size * SUPER)))


def s(v):
    """Scale a logical (1024-space) coordinate to the working canvas."""
    return int(round(v * SUPER))


class Card:
    def __init__(self):
        self.img = Image.new("RGB", (SIZE * SUPER, SIZE * SUPER), PAPER_HI)
        self.d = ImageDraw.Draw(self.img, "RGBA")

    # -- primitives (logical coordinates) ---------------------------------
    def rect(self, x0, y0, x1, y1, fill):
        self.d.rectangle([s(x0), s(y0), s(x1), s(y1)], fill=fill)

    def line(self, x0, y0, x1, y1, fill, width=1):
        self.d.line([s(x0), s(y0), s(x1), s(y1)], fill=fill,
                    width=max(1, s(width)))

    def ellipse(self, cx, cy, rx, ry, fill, outline=None, width=1):
        self.d.ellipse([s(cx - rx), s(cy - ry), s(cx + rx), s(cy + ry)],
                       fill=fill, outline=outline,
                       width=max(1, s(width)))

    def disc(self, cx, cy, r, fill):
        self.ellipse(cx, cy, r, r, fill)

    def circle_outline(self, cx, cy, r, fill, width=1):
        self.d.ellipse([s(cx - r), s(cy - r), s(cx + r), s(cy + r)],
                       outline=fill, width=max(1, s(width)))

    def polygon(self, points, fill):
        self.d.polygon([(s(x), s(y)) for x, y in points], fill=fill)

    def round_rect(self, x0, y0, x1, y1, radius, fill=None, outline=None,
                   width=1):
        self.d.rounded_rectangle(
            [s(x0), s(y0), s(x1), s(y1)], radius=s(radius),
            fill=fill, outline=outline, width=max(1, s(width)))

    def diamond(self, cx, cy, size, fill):
        self.polygon([(cx, cy - size), (cx + size, cy), (cx, cy + size),
                      (cx - size, cy)], fill)

    # -- text --------------------------------------------------------------
    def text_width(self, text, fnt, tracking=0.0):
        total = 0.0
        for ch in text:
            total += self.d.textlength(ch, font=fnt) / SUPER + tracking
        return total - tracking if text else 0.0

    def text(self, cx, top, text, fnt, fill, tracking=0.0):
        """Draw text centred on cx; top is the top of the text box."""
        width = self.text_width(text, fnt, tracking)
        x = cx - width / 2.0
        for ch in text:
            self.d.text((s(x), s(top)), ch, font=fnt, fill=fill)
            x += self.d.textlength(ch, font=fnt) / SUPER + tracking

    def text_centred(self, cx, cy, text, fnt, fill, tracking=0.0):
        """Draw text centred on (cx, cy) using its true glyph box."""
        bbox = self.d.textbbox((0, 0), text, font=fnt)
        width = (bbox[2] - bbox[0]) / SUPER
        height = (bbox[3] - bbox[1]) / SUPER
        # Account for tracking in the horizontal centring.
        width += tracking * (len(text) - 1)
        x = cx - width / 2.0 - bbox[0] / SUPER
        y = cy - height / 2.0 - bbox[1] / SUPER
        for ch in text:
            self.d.text((s(x), s(y)), ch, font=fnt, fill=fill)
            x += self.d.textlength(ch, font=fnt) / SUPER + tracking

    def note_head(self, cx, cy, rx=15, ry=10.5, angle=-16):
        """A tilted quarter-note head, drawn on a temp layer and rotated."""
        pad = 12
        w, h = s(2 * rx + 2 * pad), s(2 * ry + 2 * pad)
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.ellipse([s(pad), s(pad), s(pad + 2 * rx), s(pad + 2 * ry)],
                   fill=INK + (255,))
        layer = layer.rotate(angle, resample=Image.BICUBIC,
                             expand=False, center=(w / 2, h / 2))
        self.img.paste(layer, (s(cx) - w // 2, s(cy) - h // 2), layer)

    # -- the card ------------------------------------------------------------
    def draw(self):
        # Paper background: soft vertical gradient, 48 bands.
        bands = 48
        for i in range(bands):
            t = i / (bands - 1)
            color = tuple(int(PAPER_HI[c] + (PAPER_LO[c] - PAPER_HI[c]) * t)
                          for c in range(3))
            self.rect(0, i * SIZE / bands, SIZE, (i + 1) * SIZE / bands,
                      color)

        # Double gold frame.
        self.round_rect(24, 24, 1000, 1000, 6, outline=GOLD, width=3)
        self.round_rect(33, 33, 991, 991, 4, outline=GOLD_LIGHT, width=1)

        # Header.
        self.text(512, 56, "SYMPHONY PRELUDE", font(SERIF, 30), INK,
                  tracking=12)
        self.line(392, 108, 492, 108, GOLD_LIGHT, 2)
        self.line(532, 108, 632, 108, GOLD_LIGHT, 2)
        self.diamond(512, 108, 5, GOLD)

        # Title.
        self.text(512, 124, "FIRST NOTE", font(SERIF, 76), INK, tracking=6)
        self.text(512, 214, "DETAIL PASSPORT  ·  BADGE PRESENTATION",
                  font(SERIF_REG, 17), MUTED, tracking=4)

        self.draw_stamp(512, 392, 128)

        # Entrant name.
        self.text(512, 538, "ENTRANT", font(SERIF, 15), MUTED, tracking=8)
        self.text(512, 558, ENTRANT, font(SERIF, 48), INK, tracking=2)

        # Prelude Pass number badge.
        self.round_rect(332, 622, 692, 668, 23, fill=PANEL, outline=GOLD,
                        width=3)
        self.text(512, 632, "MELODY NO. " + MELODY_NO, font(SERIF, 27),
                  INK, tracking=3)

        self.draw_staff_panel()
        self.draw_footer()

    def draw_stamp(self, cx, cy, radius):
        """The FIRST NOTE badge stamp: a serrated gold seal."""
        import math
        teeth = 72
        outer = []
        for i in range(teeth):
            angle = 2 * math.pi * i / teeth
            r = radius if i % 2 == 0 else radius - 8
            outer.append((cx + r * math.cos(angle),
                          cy + r * math.sin(angle)))
        self.polygon(outer, GOLD)
        # Soft inner shading ring.
        self.disc(cx, cy, radius - 12, GOLD_DEEP)
        self.disc(cx, cy, radius - 16, GOLD)
        self.circle_outline(cx, cy, radius - 22, IVORY, 3)

        # Small caps above and below the seal's words.
        self.text_centred(cx, cy - 76, "SYMPHONY", font(SERIF, 16), IVORY,
                          tracking=6)
        self.text_centred(cx, cy - 26, "FIRST", font(SERIF, 50), IVORY,
                          tracking=4)
        self.text_centred(cx, cy + 30, "NOTE", font(SERIF, 50), IVORY,
                          tracking=4)
        self.text_centred(cx, cy + 74, "SOUNDCHECK", font(SERIF, 13), IVORY,
                          tracking=5)

    def draw_staff_panel(self):
        x0, y0, x1, y1 = 72, 686, 952, 920
        self.rect(x0, y0, x1, y1, PANEL)
        self.round_rect(x0, y0, x1, y1, 4, outline=PANEL_EDGE, width=1)

        staff_left, staff_right = 176, 904
        for i in range(5):
            y = STAFF_TOP + i * STAFF_GAP
            self.line(staff_left, y, staff_right, y, INK_SOFT, 2)

        # Barlines: thin at the start, light-heavy at the end.
        self.line(staff_left, STAFF_TOP, staff_left,
                  STAFF_TOP + 4 * STAFF_GAP, INK, 2)
        self.line(staff_right - 6, STAFF_TOP, staff_right - 6,
                  STAFF_TOP + 4 * STAFF_GAP, INK, 2)
        self.line(staff_right - 1, STAFF_TOP, staff_right - 1,
                  STAFF_TOP + 4 * STAFF_GAP, INK, 5)

        # Decorative beamed eighth notes in the left margin.
        self.beamed_notes(104, 756)

        note_xs = [268 + i * 80 for i in range(8)]
        for index, (name, nx) in enumerate(zip(MELODY, note_xs), start=1):
            ny = NOTE_Y[name]
            if name == "C":
                # Ledger line through middle C.
                self.line(nx - 24, ny, nx + 24, ny, INK_SOFT, 2)
            self.note_head(nx, ny)
            # Stem up from the right side of the head.
            self.line(nx + 13, ny - 3, nx + 13, ny - 59, INK, 3)
            # Index number above the stem tip.
            self.text(nx + 13, ny - 88, str(index), font(SERIF, 15),
                      GOLD_DARK, tracking=1)

        # Note names below the staff.
        for name, nx in zip(MELODY, note_xs):
            self.text(nx, 824, name, font(SERIF, 32), INK, tracking=2)

        # The melody again as one legible line of text.
        self.text(512, 872, "  ·  ".join(MELODY), font(SERIF, 21),
                  GOLD_DARK, tracking=4)

    def beamed_notes(self, x, y):
        """Two beamed eighth notes as a small decorative motif."""
        self.note_head(x, y, rx=13, ry=9)
        self.line(x + 11, y - 3, x + 11, y - 50, INK, 3)
        self.note_head(x + 42, y - 7, rx=13, ry=9)
        self.line(x + 53, y - 10, x + 53, y - 57, INK, 3)
        self.line(x + 11, y - 50, x + 53, y - 57, INK, 5)
        self.line(x + 11, y - 39, x + 53, y - 46, INK, 5)

    def draw_footer(self):
        self.line(452, 946, 500, 946, GOLD_LIGHT, 2)
        self.line(524, 946, 572, 946, GOLD_LIGHT, 2)
        self.diamond(512, 946, 5, GOLD)
        self.text(512, 958, "EIGHT NOTES · ONE MELODY · PRELUDE PASS",
                  font(SERIF, 18), MUTED, tracking=4)

    def save(self, path):
        out = self.img.resize((SIZE, SIZE), Image.LANCZOS)
        out.save(path, format="PNG")
        return path


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    card = Card()
    card.draw()
    card.save(out_path)
    size = os.path.getsize(out_path)
    print(f"Wrote {out_path}: {size} bytes, {SIZE}x{SIZE}")


if __name__ == "__main__":
    main()
