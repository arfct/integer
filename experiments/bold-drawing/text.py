"""A line of text from two builds of the font, one above the other per size.

    .venv/bin/python experiments/bold-drawing/text.py BEFORE.ttf AFTER.ttf OUT.png [--weight 800] [--scale 3]

Each font is build.py's variable font; the lines are set at the exact sizes
without hinting or smoothing, then enlarged with nearest-neighbour sampling."""
import argparse

import freetype
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument('before')
ap.add_argument('after')
ap.add_argument('out')
ap.add_argument('--weight', type=float, default=800)
ap.add_argument('--scale', type=int, default=3)
ap.add_argument('--sizes', default='8,10,12,14,16,20,24')
ap.add_argument('--text', default='Hamburgefonstiv aeosc bdpqg SCGO 0235689 &@')
a = ap.parse_args()
FLAGS = freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_TARGET_MONO


def line(face, size):
    face.set_var_design_coords((float(size), a.weight))
    face.set_pixel_sizes(0, size)
    asc, height = size + 2, size * 2 - size // 3
    img = Image.new('L', (size * len(a.text), height), 255)
    x = 2
    for ch in a.text:
        face.load_char(ch, FLAGS)
        g, b = face.glyph, face.glyph.bitmap
        for r in range(b.rows):
            for c in range(b.width):
                if b.buffer[r * b.pitch + c // 8] & (0x80 >> (c % 8)):
                    img.putpixel((x + g.bitmap_left + c, asc - g.bitmap_top + r), 0)
        x += g.advance.x >> 6
    return img.crop((0, 0, x + 2, height))


faces = [('now', freetype.Face(a.before)), ('pen', freetype.Face(a.after))]
lines = [(f'{s} {tag}', line(face, s)) for s in map(int, a.sizes.split(',')) for tag, face in faces]
W = max(i.width for _, i in lines) + 24
H = sum(i.height for _, i in lines)
out = Image.new('L', (W, H), 255)
y, marks = 0, []
for label, img in lines:
    out.paste(img, (24, y))
    marks.append((y, label))
    y += img.height
out = out.resize((W * a.scale, H * a.scale), Image.NEAREST)
d = ImageDraw.Draw(out)
for y, label in marks:
    d.text((2, y * a.scale + 2), label, fill=120)
out.save(a.out)
print(a.out, out.size)
