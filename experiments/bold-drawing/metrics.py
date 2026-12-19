"""Numbers for the Bold erosion variants.

    .venv/bin/python experiments/bold-drawing/metrics.py [--grids 8,10,...] [--set round|alnum] [--worst N]

Variants, all from the importer's own Bold instance (same weight, warp, bar):
  fill    the outline filled without hinting (pixel centres), no erosion
  hint    the hinted 1-bit render, no erosion
  now     the importer's erosion (thin)
  budget  erosion against row and column area (budget.py)
  pen     pen erosion (pen.py)

Columns, summed over the glyph set:
  ink      ink pixels
  ratio    ink divided by the outline's area in pixels (sum of grayscale coverage)
  over     edge pixels the design rule calls surplus: horizontal run over k where
           the vertical run is at least as long, else vertical run over h
  under    ink pixels on a vertical run of 2k or more whose horizontal run is under k
  lost     pixels of the hinted render with coverage 0.75 or more that the variant dropped
  apex     for the glyphs with a round top (o c e O C G 0 8 ...), the summed
           difference between the top row's ink and the outline's coverage of that row
"""
import argparse
import os
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import budget
import lib
import pen

freetype = lib.freetype
ROUND_TOP = set('oceOCGQ0689Sasgdq23')


def runs(ink, y, x):
    hgt, wid = len(ink), len(ink[0])
    out = []
    for dy, dx in ((0, 1), (1, 0)):
        n = 1
        for s in (1, -1):
            yy, xx = y + s * dy, x + s * dx
            while 0 <= yy < hgt and 0 <= xx < wid and ink[yy][xx]:
                n += 1
                yy, xx = yy + s * dy, xx + s * dx
        out.append(n)
    return out


def measure(rows, hint, cover, k, h, round_top):
    ink = [[c == '#' for c in r] for r in rows]
    hgt, wid = len(ink), len(ink[0]) if ink else 0
    m = dict(ink=0, area=0.0, over=0, under=0, lost=0, apex=0.0, worst=[])
    m['area'] = sum(map(sum, cover))
    for y in range(hgt):
        for x in range(wid):
            if not ink[y][x]:
                if hint[y][x] == '#' and cover[y][x] >= 0.75:
                    m['lost'] += 1
                    m['worst'].append(('lost', y, x))
                continue
            m['ink'] += 1
            rh, rv = runs(ink, y, x)
            edge = any(not (0 <= y + dy < hgt and 0 <= x + dx < wid and ink[y + dy][x + dx])
                       for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)))
            if edge and (rh > k if rv >= rh else rv > h):
                m['over'] += 1
                m['worst'].append(('over', y, x))
            if rv >= 2 * k and rh < k:
                m['under'] += 1
    if round_top:
        ys = [y for y in range(hgt) if any(ink[y])]
        hy = [y for y in range(hgt) if '#' in hint[y]]
        if ys and hy and ys[0] == hy[0]:
            m['apex'] = abs(sum(ink[ys[0]]) - sum(cover[ys[0]]))
        elif ys:
            m['apex'] = sum(cover[hy[0]])
    return m


def unhinted(inst, ch, like):
    """The outline filled at pixel centres without hinting, on the hinted render's box."""
    face = freetype.Face(inst.path)
    face.set_pixel_sizes(0, inst.grid)
    face.load_char(ch, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_TARGET_MONO)
    g = face.glyph
    g.render(freetype.FT_RENDER_MODE_MONO)
    return lib.imp['bitmap_rows'](g.bitmap)


def variants(inst, ch, pen_thin):
    hint, now, cover = lib.eroded(inst, ch)
    return hint, cover, {
        'fill': unhinted(inst, ch, hint),
        'hint': hint,
        'now': now,
        'budget': lib.eroded(inst, ch, thin=budget.thin)[1],
        'pen': lib.eroded(inst, ch, thin=pen_thin)[1],
    }


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--grids', default=','.join(map(str, lib.GRIDS)))
    ap.add_argument('--set', default='round', choices=('round', 'alnum'))
    ap.add_argument('--worst', type=int, default=0, help='list the N glyphs with most lost + over pixels in the importer erosion')
    a = ap.parse_args()
    chars = lib.ROUND if a.set == 'round' else list(string.ascii_letters + string.digits)
    pen_thin = pen.make(lib.imp['thin'], lib.imp['pieces'])
    names = ('fill', 'hint', 'now', 'budget', 'pen')
    worst = []
    print('grid  k h  variant   ink  ratio  over under  lost  apex')
    for grid in [int(g) for g in a.grids.split(',')]:
        inst = lib.instance(grid)
        tot = {n: dict(ink=0, area=0.0, over=0, under=0, lost=0, apex=0.0) for n in names}
        for ch in chars:
            hint, cover, vs = variants(inst, ch, pen_thin)
            for n in names:
                if n == 'fill':
                    # Own box: only the run counts and the ink are comparable.
                    m = measure(vs[n], vs[n], [[1.0 if c == '#' else 0.0 for c in r] for r in vs[n]], inst.stem, inst.bar, False)
                    m['area'] = sum(map(sum, cover))
                else:
                    m = measure(vs[n], hint, cover, inst.stem, inst.bar, ch in ROUND_TOP)
                for key in tot[n]:
                    tot[n][key] += m[key]
                if n == 'now':
                    worst.append((m['lost'] + m['over'], m['lost'], m['over'], grid, ch))
        for n in names:
            t = tot[n]
            print(f"{grid:4d}  {inst.stem} {inst.bar}  {n:7s} {t['ink']:5d}  {t['ink'] / t['area']:.3f} {t['over']:5d} {t['under']:5d} {t['lost']:5d} {t['apex']:5.1f}")
    if a.worst:
        print('\nimporter erosion, most lost + over pixels: total lost over grid glyph')
        for w in sorted(worst, reverse=True)[:a.worst]:
            print('  %3d %3d %3d  %2d %s' % w)
    print('pen fallbacks:', pen_thin.fallbacks)
