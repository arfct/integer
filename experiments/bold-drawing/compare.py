"""Before and after sheets for the Bold of the study glyphs.

    .venv/bin/python experiments/bold-drawing/compare.py OUTDIR [--scale 3]

Per grid three lines: the importer's erosion (which is what glyphs/ holds for
these glyphs; the script checks it), the hinted render before any erosion, and
the pen erosion. Writes bold-committed.png (Regular and Bold as glyphs/ holds them), bold-before-after.png, bold-diff.png (pen erosion with
pixels it keeps that the importer drops in green, the reverse in pink) and one
sheet per grid at a larger scale."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import pen
import sheet

ap = argparse.ArgumentParser()
ap.add_argument('out')
ap.add_argument('--scale', type=int, default=3)
ap.add_argument('--grids', default=','.join(map(str, lib.GRIDS)))
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
grids = [int(g) for g in a.grids.split(',')]
pen_thin = pen.make(lib.imp['thin'], lib.imp['pieces'])

bands, diffs, differs = [], [], []
for grid in grids:
    inst = lib.instance(grid)
    _, glyphs = lib.committed(grid)
    before, hinted, after = [], [], []
    for ch in lib.ROUND:
        h, e, _ = lib.eroded(inst, ch)
        _, p, _ = lib.eroded(inst, ch, thin=pen_thin)
        if lib.crop(e) != lib.crop(glyphs[lib.name_of(ch)]):
            differs.append((grid, ch))
        before.append(e), hinted.append(h), after.append(p)
    tag = f'{grid} k{inst.stem} h{inst.bar}'
    bands.append((tag, [('now', before), ('hint', hinted), ('pen', after)]))
    diffs.append((tag, [('now', before), ('pen', after)]))
    print(tag, 'changed glyphs:', sum(b != p for b, p in zip(before, after)), 'of', len(before))
print('erosion differs from glyphs/ (overrides, derivation or smear):', differs or 'nowhere')
print('pen fallbacks to the importer erosion:', pen_thin.fallbacks)
# What glyphs/ holds: Regular above Bold, cut to the rows that carry ink.
held = []
for grid in grids:
    lines = []
    for weight in ('regular', 'bold'):
        meta, glyphs = lib.committed(grid, weight)
        drawn = [glyphs[lib.name_of(ch)] for ch in lib.ROUND]
        ys = [y for g in drawn for y, r in enumerate(g) if '#' in r]
        lines.append((f"{weight} k{meta['stem']} h{meta['bar']}", [g[min(ys):max(ys) + 1] for g in drawn]))
    held.append((str(grid), lines))
print('bold-committed.png', sheet.sheet(held, os.path.join(a.out, 'bold-committed.png'), scale=a.scale, gap=0))
for name, data, diff in (('bold-before-after.png', bands, False), ('bold-diff.png', diffs, True)):
    print(name, sheet.sheet(data, os.path.join(a.out, name), scale=a.scale, diff=diff))
