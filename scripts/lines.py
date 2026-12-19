"""Set lines of text from the glyph sources and save them as a 1-bit PNG.

    python scripts/lines.py --out sheet.png [--scale 4] [--width 0] ROW [ROW ...]

A ROW is `glyphs-dir:grid:weight:text`, for example
`glyphs/roboto-flex:17:regular:TO FROM RE`. The sheet stacks the rows, each under a
caption set in Integer Sans 10 Regular that names the directory, grid, weight
and the line's width in pixels. Drawings come from <weight>.txt with
<weight>.overrides.txt on top, the same pixels the build packs and check.py
compares the font with, so a sheet shows what the font renders at that size.
The picture is black and white only and is enlarged by whole pixels (nearest
neighbour). --width draws a tick at that many pixels on each row, to show the
room a line has to fit.

Other scripts import `Face` and `sheet` from here.
"""
import argparse
import os
import re

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')


def parse(path):
    text = open(path).read()
    meta = dict(re.findall(r'^# (\w+): (\S+)', text, flags=re.M))
    text = re.sub(r'^# .*\n?|^#\n', '', text, flags=re.M)
    glyphs = {}
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = [l for l in block.split('\n') if l]
        if lines[0].startswith('name:'):
            f = {k.strip(): v.strip() for k, v in (l.split(':', 1) for l in lines)}
            cur = {'name': f['name'], 'advance': int(f['advance']), 'left': int(f.get('left', 0)), 'rows': []}
            for u in f.get('unicode', '').split():
                glyphs[int(u[2:], 16)] = cur
        else:
            cur['rows'] = lines
    return meta, glyphs


class Face:
    """One grid and weight of a family: the drawings, by codepoint."""

    def __init__(self, directory, grid, weight, overrides=True):
        path = os.path.join(directory, str(grid), weight + '.txt')
        meta, self.glyphs = parse(path)
        over = path[:-4] + '.overrides.txt'
        if overrides and os.path.exists(over):
            self.glyphs.update(parse(over)[1])
        self.grid = int(meta['grid'])
        self.descent = int(meta['descent'])
        self.top = int(meta['ascent']) + int(meta.get('above', 0))
        self.height = self.top + self.descent

    def width(self, text):
        return sum(self.glyphs[ord(c)]['advance'] for c in text if ord(c) in self.glyphs)

    def ink(self, text, x0=0):
        """{(x, y)} of the line's ink; y counts down from the top of the box."""
        out, x = set(), x0
        for c in text:
            g = self.glyphs.get(ord(c))
            if not g:
                continue
            for i, row in enumerate(g['rows']):
                for j, ch in enumerate(row):
                    if ch == '#':
                        out.add((x + g['left'] + j, i))
            x += g['advance']
        return out


def sheet(rows, out, scale=4, tick=0, caption=True, pad=4):
    """rows: [(Face, text, caption text or None)]. Saves a mode '1' PNG; returns its size."""
    cap = Face(os.path.join(ROOT, 'glyphs'), 10, 'regular') if caption else None
    placed, y, wide = [], pad, 0
    for face, text, label in rows:
        if cap and label:
            placed.append((cap.ink(label, pad), y, None))
            wide = max(wide, cap.width(label) + 2 * pad)
            y += cap.height + 1
        if face is not None:
            ink = face.ink(text, pad)
            if tick:
                ink |= {(pad + tick, i) for i in range(face.height)}
            placed.append((ink, y, face))
            wide = max(wide, max((x for x, _ in ink), default=0) + 1 + pad)
            y += face.height + pad
    im = Image.new('1', (wide, y), 1)
    px = im.load()
    for ink, top, _ in placed:
        for x, i in ink:
            if 0 <= x < wide and 0 <= top + i < y:
                px[x, top + i] = 0
    im = im.resize((wide * scale, y * scale), Image.NEAREST)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    im.save(out)
    return im.size


if __name__ == '__main__':
    args = argparse.ArgumentParser()
    args.add_argument('rows', nargs='+')
    args.add_argument('--out', required=True)
    args.add_argument('--scale', type=int, default=4)
    args.add_argument('--width', type=int, default=0)
    opt = args.parse_args()
    rows = []
    for r in opt.rows:
        d, grid, weight, text = r.split(':', 3)
        face = Face(d, int(grid), weight)
        rows.append((face, text, f'{d} {grid} {weight}: {face.width(text)} px'))
    print(opt.out, sheet(rows, opt.out, opt.scale, opt.width))
