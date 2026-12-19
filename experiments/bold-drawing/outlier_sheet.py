"""Sheets with the outliers marked, from finished glyph files.

    .venv/bin/python experiments/bold-drawing/outlier_sheet.py OUT.png label=GLYPHS_DIR ... [--grids 10,12,...] [--set round|alnum]

One band per grid, one line per glyphs directory. Outlier nubs are red,
outlier stairs orange (definitions in outliers.py). 3x nearest neighbour."""
import argparse
import os
import string
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import outliers
import sheet

NUB, STAIR = (230, 0, 0), (255, 150, 0)
ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('dirs', nargs='+')
ap.add_argument('--grids', default='10,12,14,16,20,24')
ap.add_argument('--set', default='round', choices=('round', 'alnum'))
ap.add_argument('--scale', type=int, default=3)
a = ap.parse_args()
chars = lib.ROUND if a.set == 'round' else list(string.ascii_letters + string.digits)
bands, marks = [], {}
for grid in [int(g) for g in a.grids.split(',')]:
    inst = lib.instance(grid)
    band = f'{grid} k{inst.stem + inst.smear} h{inst.bar}'
    lines = []
    for d in a.dirs:
        label, path = d.split('=', 1)
        _, glyphs = lib.parse(os.path.join(path, str(grid), 'bold.txt'))
        drawn = [glyphs[lib.name_of(ch)] for ch in chars]
        top = min(y for g in drawn for y, r in enumerate(g) if '#' in r)
        bottom = max(y for g in drawn for y, r in enumerate(g) if '#' in r)
        n_nub = n_stair = 0
        for n, (ch, rows) in enumerate(zip(chars, drawn)):
            found = outliers.glyph_outliers(rows, inst, ch, lib)[0]
            n_nub += sum(k == 'nub' for k, _, _ in found)
            n_stair += sum(k == 'stair' for k, _, _ in found)
            marks[band, label, n] = {(y - top, x): NUB if kind == 'nub' else STAIR for kind, y, x in found}
        lines.append((label, [g[top:bottom + 1] for g in drawn]))
        print(band, label, 'nubs', n_nub, 'stairs', n_stair)
    bands.append((band, lines))
print(a.out, sheet.sheet(bands, a.out, scale=a.scale, marks=marks))
