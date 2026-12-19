"""Shared helpers for the bold-drawing experiments.

Runs the importer's own functions (the source of scripts/import-source.py up
to its main loop, executed here) so that every stage is the importer's, and
loads the committed drawings. Nothing here writes to glyphs/.
"""
import collections
import ctypes
import os
import re
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SRC = os.path.join(ROOT, 'scripts', 'import-source.py')
GRIDS = (8, 10, 12, 14, 16, 20, 24)
ROUND = 'o e a s c g b d p q S C G O 2 3 5 6 8 9'.split()

_code = open(SRC).read()
_code = _code[:_code.index('tmp = tempfile.mkdtemp()')]
imp = {'__file__': SRC, '__name__': 'importer'}
_argv, sys.argv = sys.argv, [SRC]
exec(compile(_code, SRC, 'exec'), imp)
sys.argv = _argv
freetype = imp['freetype']
opt = imp['opt']
TMP = tempfile.mkdtemp(prefix='bold-drawing-')


def name_of(ch):
    return imp['names'][ord(ch)]


def parse(path):
    """A glyph file as (meta, {name: rows}); stem, bar and smear come from the header note."""
    text = open(path).read()
    meta = dict(re.findall(r'^# (\w+): (\S+)', text, flags=re.M))
    note = re.search(r'^# \((.*)\)\.', text, flags=re.M)
    meta['note'] = note.group(1) if note else ''
    for key in ('stem', 'bar', 'smear'):
        m = re.search(key + r' (\d+)', meta['note'])
        meta[key] = int(m.group(1)) if m else (0 if key == 'smear' else 1)
    glyphs, name, rows = {}, None, []
    for line in text.split('\n'):
        if line.startswith('name:'):
            if name:
                glyphs[name] = rows
            name, rows = line.split(': ')[1], []
        elif line and set(line) <= set('#.'):
            rows.append(line)
    if name:
        glyphs[name] = rows
    return meta, glyphs


def committed(grid, weight='bold'):
    return parse(os.path.join(ROOT, 'glyphs', str(grid), weight + '.txt'))


def crop(rows):
    """Rows cut to the ink box."""
    ys = [y for y, r in enumerate(rows) if '#' in r]
    if not ys:
        return []
    xs = [x for r in rows for x, c in enumerate(r) if c == '#']
    return [r[min(xs):max(xs) + 1] for r in rows[ys[0]:ys[-1] + 1]]


Instance = collections.namedtuple('Instance', 'grid weight path stem bar smear wght opsz m px')
_inst = {}


def instance(grid, weight='bold'):
    """The importer's instance for one grid and weight, warped and bar-fitted,
    saved as a font: the same steps as the importer's main loop."""
    if (grid, weight) in _inst:
        return _inst[grid, weight]
    S = imp['SRC']
    opsz = min(S['opsz'][1], max(S['opsz'][0], grid))
    d = imp['measure'](opsz)
    m = imp['grid_metrics'](grid, d)
    pts = imp['warp_map'](grid, m, d)
    unit = imp['UPM'] / grid
    px = imp['stem_targets'](grid)[weight]
    wght = imp['weight_for_stem'](px * unit, opsz)
    smear = max(0, px - round(imp['stem_of'](imp['instance'](opsz, imp['WMAX'])) / unit)) if wght == imp['WMAX'] else 0
    font = imp['instance'](opsz, wght)
    path = os.path.join(TMP, f'{grid}-{weight}.ttf')
    imp['warp_font'](font, pts)
    font.save(path)
    own = imp['bar_thickness'](imp['bitmap_rows_of_H'](path, grid))
    want = imp['bar_rows'](own, px - smear, m['x'], weight)
    for over in ((0, 0.2, 0.4, -0.2) if want != own else ()):
        font = imp['instance'](opsz, wght)
        imp['warp_font'](font, pts)
        imp['fit_bar'](font, grid, m, want + over)
        font.save(path)
        if imp['bar_thickness'](imp['bitmap_rows_of_H'](path, grid)) == want:
            break
    bar = imp['bar_thickness'](imp['bitmap_rows_of_H'](path, grid))
    _inst[grid, weight] = Instance(grid, weight, path, px - smear, bar, smear, wght, opsz, m, px)
    return _inst[grid, weight]


_faces = {}


def face_of(inst):
    if inst.path not in _faces:
        face = freetype.Face(inst.path)
        prop = imp['_XHeightProp'](ctypes.cast(face._FT_Face, ctypes.c_void_p).value, 0)
        freetype.raw.FT_Property_Set(freetype.get_handle(), b'autofitter', b'increase-x-height', ctypes.byref(prop))
        face.set_pixel_sizes(0, inst.grid)
        _faces[inst.path] = face
    return _faces[inst.path]


def hinted(inst, ch):
    """(rows, coverage, left, top, advance): the autohinted 1-bit render and the
    grayscale render of the same outline, as render_font starts from them."""
    face = face_of(inst)
    flags = freetype.FT_LOAD_TARGET_MONO | freetype.FT_LOAD_FORCE_AUTOHINT
    face.load_char(ch, flags)
    g = face.glyph
    g.render(freetype.FT_RENDER_MODE_MONO)
    rows, left, top = imp['bitmap_rows'](g.bitmap), g.bitmap_left, g.bitmap_top
    adv = (g.advance.x + 32) // 64
    face.load_char(ch, flags)
    g = face.glyph
    g.render(freetype.FT_RENDER_MODE_NORMAL)
    gray, gl, gt = imp['bitmap_rows'](g.bitmap), g.bitmap_left, g.bitmap_top
    cover = [[0.0] * len(rows[0]) for _ in rows]
    for y, r in enumerate(gray):
        for x, v in enumerate(r):
            yy, xx = y + (top - gt), x + (gl - left)
            if 0 <= yy < len(rows) and 0 <= xx < len(rows[0]):
                cover[yy][xx] = v / 255.0
    return rows, cover, left, top, adv


def mirrors_of(inst, ch):
    name = name_of(ch)
    return name in imp['SYM_LR'], name in imp['SYM_TB']


def eroded(inst, ch, thin=None):
    """The importer's render of one glyph up to the erosion (no redraw, no
    derivation): (hinted rows, eroded rows). `thin` replaces the importer's."""
    thin = thin or imp['thin']
    rows, cover, left, top, adv = hinted(inst, ch)
    if hasattr(thin, 'points'):
        import outliers
        thin.points = outliers.points_of(inst, ch, sys.modules[__name__])[1]
    lr, tb = mirrors_of(inst, ch)
    first = rows
    if lr or tb:
        orig = cover
        rows, cover, orbit = imp['symmetrize'](rows, cover, lr, tb, orig)
        first = rows
        rows = thin(rows, cover, k=inst.stem, h=inst.bar, orbit=orbit)
        rows, cover, orbit = imp['symmetrize'](rows, cover, lr, tb, orig)
        rows = thin(rows, cover, k=inst.stem, h=inst.bar, orbit=orbit)
    else:
        rows = thin(rows, cover, k=inst.stem, h=inst.bar)
    return first, rows, cover


def side(*blocks, gap='   '):
    """Text bitmaps set side by side."""
    h = max(len(b) for b in blocks)
    out = []
    for y in range(h):
        out.append(gap.join((b[y] if y < len(b) else '').ljust(len(b[0]) if b else 0) for b in blocks))
    return '\n'.join(out)
