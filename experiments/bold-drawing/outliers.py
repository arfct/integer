"""Outliers in a Bold drawing: single pixels that stick out where the outline has no point.

    .venv/bin/python experiments/bold-drawing/outliers.py [label=GLYPHS_DIR ...] [--grids 7,...,24] [--set alnum|round] [--worst N]
    .venv/bin/python experiments/bold-drawing/outliers.py --angles

Definitions (all in whole pixels, on the final drawing).

nub    An ink pixel P and a direction d (up, down, left or right) such that
       the pixel next to P in direction d is empty, the two pixels beside P
       across d are empty, the pixel behind P is ink, and the two pixels
       beside that one are ink. P is then a run of one pixel lying on a run of
       at least three: one pixel out from an edge that is straight on both
       sides of it. This holds on the outer contour and inside a counter.
stair  An ink pixel P on an edge that steps one pixel at a time, where the
       step at P is one pixel long and the steps before and after it are two
       or more long (edge columns x+1, x+1, x, x-1, x-1 down the rows, and
       the seven mirror images and transposes of that), and neither of those
       is followed by another one-pixel step: 2 1 2 1 2 is an even pattern,
       3 1 2 is not. Stairs are not counted in the glyphs the importer redraws
       as straight diagonals (design.md section 7), whose steps that stage sets.
point  A corner of the hinted outline: an on-curve point where the direction
       of the outline turns by TURN (20) degrees or more. Over the letters and
       digits of the Bold instances at 7 to 24 rows, 6025 of 14977 on-curve
       points turn by under 15 degrees, 8 by 15 to 25 and 8944 by more
       (--angles prints this), so 20 separates smooth points from corners. Directions are taken
       along the control polygon, which is tangent to the curve at an
       on-curve point. The corner is mapped into the drawing's pixel grid.
outlier
       A nub or stair with no point within one pixel of it: no corner lies in
       the square that extends one pixel beyond P on every side.

clean() removes outlier nubs (not stairs) from a drawing; pen.py calls it.
This file's functions on bitmaps need nothing but Python; the report and
points_of() load lib.py, which runs the importer's stages.
"""
import math

TURN = 20.0
DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))
# The stair pattern for an edge facing left that steps left going down, as
# (dy, dx) offsets from P: these are ink, those are empty.
STAIR_INK = ((0, 0), (0, 1), (-1, 1), (-2, 1), (1, -1), (2, -1), (1, 0))
STAIR_EMPTY = ((0, -1), (-1, 0), (-2, 0), (1, -2), (2, -2))
SYMMETRIES = [(a, b, t) for a in (1, -1) for b in (1, -1) for t in (False, True)]


def to_ink(rows):
    return [[c == '#' or c is True for c in r] for r in rows]


def to_rows(ink):
    return [''.join('#' if v else '.' for v in r) for r in ink]


def _at(ink, y, x):
    return 0 <= y < len(ink) and 0 <= x < len(ink[y]) and ink[y][x]


def nubs(ink):
    """[(y, x, (dy, dx))]: the pixel and the direction it sticks out in."""
    out = []
    for y, row in enumerate(ink):
        for x, v in enumerate(row):
            if not v:
                continue
            for dy, dx in DIRS:
                sy, sx = dx, dy                       # across d
                by, bx = y - dy, x - dx               # behind P
                if (not _at(ink, y + dy, x + dx) and not _at(ink, y + sy, x + sx) and not _at(ink, y - sy, x - sx)
                        and _at(ink, by, bx) and _at(ink, by + sy, bx + sx) and _at(ink, by - sy, bx - sx)):
                    out.append((y, x, (dy, dx)))
                    break
    return out


def stairs(ink):
    """[(y, x)]: lone one-pixel steps between longer ones."""
    out = set()
    for y, row in enumerate(ink):
        for x, v in enumerate(row):
            if not v:
                continue
            for a, b, t in SYMMETRIES:
                f = (lambda dy, dx: (y + a * dx, x + b * dy)) if t else (lambda dy, dx: (y + a * dy, x + b * dx))
                on = lambda dy, dx: _at(ink, *f(dy, dx))
                if not all(on(*o) for o in STAIR_INK) or any(on(*o) for o in STAIR_EMPTY):
                    continue
                # Lone: the long step on either side is not followed by another one-pixel step.
                n = 1
                while on(n + 1, -1) and not on(n + 1, -2):
                    n += 1
                after = on(n + 1, -2) and not on(n + 1, -3) and on(n + 2, -3) and not on(n + 2, -2 - 2)
                n = 1
                while on(-n - 1, 1) and not on(-n - 1, 0):
                    n += 1
                before = on(-n - 1, 2) and not on(-n - 1, 1) and on(-n - 2, 3) and not on(-n - 2, 2)
                if not after and not before:
                    out.add((y, x))
                    break
    return sorted(out)


def turns(outline):
    """[(x, y, degrees)] for every on-curve point of a FreeType outline, in
    pixels with y up: how far the outline's direction turns there."""
    out, start = [], 0
    pts, tags = outline.points, outline.tags
    for end in outline.contours:
        idx = list(range(start, end + 1))
        start = end + 1
        # Drop repeated positions so every neighbour gives a direction.
        ring = [i for n, i in enumerate(idx) if pts[i] != pts[idx[n - 1]]]
        if len(ring) < 3:
            continue
        for n, i in enumerate(ring):
            if not tags[i] & 1:
                continue
            (px, py), (x, y), (nx, ny) = pts[ring[n - 1]], pts[i], pts[ring[(n + 1) % len(ring)]]
            a = math.atan2(y - py, x - px)
            b = math.atan2(ny - y, nx - x)
            d = abs(math.degrees(b - a)) % 360
            out.append((x / 64.0, y / 64.0, min(d, 360 - d)))
    return out


def corners(outline, left, top, turn=TURN):
    """The outline's points in bitmap coordinates (x right, y down, the pixel
    at column x and row y covers x..x+1 by y..y+1) for a bitmap whose top left
    is at (left, top)."""
    return [(x - left, top - y) for x, y, d in turns(outline) if d >= turn]


def at_point(y, x, points, reach=1.0):
    return any(x - reach <= px <= x + 1 + reach and y - reach <= py <= y + 1 + reach for px, py in points)


def outliers(rows, points, with_stairs=True):
    """[(kind, y, x)] for the nubs and stairs with no point within a pixel."""
    ink = to_ink(rows)
    found = [('nub', y, x) for y, x, _ in nubs(ink) if not at_point(y, x, points)]
    taken = {(y, x) for _, y, x in found}
    return found + [] if not with_stairs else found + [('stair', y, x) for y, x in stairs(ink) if (y, x) not in taken and not at_point(y, x, points)]


def pieces(ink):
    """(8-connected groups of ink, 4-connected groups of paper including the outside)."""
    h, w = len(ink), len(ink[0]) if ink else 0
    pad = [[False] * (w + 2)] + [[False] + list(r) + [False] for r in ink] + [[False] * (w + 2)]
    seen = [[False] * (w + 2) for _ in range(h + 2)]
    counts = [0, 0]
    for y0 in range(h + 2):
        for x0 in range(w + 2):
            if seen[y0][x0]:
                continue
            v = pad[y0][x0]
            counts[0 if v else 1] += 1
            seen[y0][x0] = True
            todo = [(y0, x0)]
            while todo:
                y, x = todo.pop()
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if (dy or dx) and (v or not (dy and dx)):
                            yy, xx = y + dy, x + dx
                            if 0 <= yy < h + 2 and 0 <= xx < w + 2 and not seen[yy][xx] and pad[yy][xx] == v:
                                seen[yy][xx] = True
                                todo.append((yy, xx))
    return tuple(counts)


def _run(ink, y, x, dy, dx):
    n = 1
    for s in (1, -1):
        yy, xx = y + s * dy, x + s * dx
        while _at(ink, yy, xx):
            n += 1
            yy, xx = yy + s * dy, xx + s * dx
    return n


def clean(rows, points, k, h, orbit=None):
    """Remove the outlier nubs. A nub goes only if the run through it along
    its direction stays at least h (up, down) or k (left, right) pixels long,
    and the drawing keeps its number of pieces and of counters. With orbit
    (a mirrored glyph) a nub goes together with its mirror images, and only
    if each of them is an outlier nub that may go."""
    ink = to_ink(rows)
    refused = set()
    while True:
        found = {(y, x): d for y, x, d in nubs(ink)}
        for (y, x), d in sorted(found.items()):
            group = [p for p in (orbit(y, x) if orbit else [(y, x)]) if _at(ink, *p)]
            if (y, x) in refused or (y, x) not in group:
                continue
            ok = all(p in found and not at_point(p[0], p[1], points)
                     and _run(ink, p[0], p[1], *found[p]) - 1 >= (h if found[p][0] else k) for p in group)
            if ok:
                before = pieces(ink)
                for py, px in group:
                    ink[py][px] = False
                if pieces(ink) == before:
                    break
                for py, px in group:
                    ink[py][px] = True
            refused.update(group)
        else:
            return to_rows(ink)


# ---- the report -----------------------------------------------------------------

def points_of(inst, ch, lib):
    """The corners of the hinted outline of one glyph, in the coordinates of lib.hinted()'s rows."""
    face = lib.face_of(inst)
    flags = lib.freetype.FT_LOAD_TARGET_MONO | lib.freetype.FT_LOAD_FORCE_AUTOHINT
    rows, _, left, top, _ = lib.hinted(inst, ch)
    face.load_char(ch, flags)
    return rows, corners(face.glyph.outline, left, top)


def align(rows, hint):
    """(dy, dx) to add to a position in `hint` to get the same place in `rows`:
    the ink boxes laid top left on top left, then moved by up to two pixels to
    where most ink agrees (a drawing is moved and can be grown by later stages)."""
    def box(r):
        ys = [y for y, line in enumerate(r) if '#' in line]
        xs = [x for line in r for x, c in enumerate(line) if c == '#']
        return (min(ys), min(xs)) if ys else (0, 0)
    (ry, rx), (hy, hx) = box(rows), box(hint)
    a = {(y, x) for y, line in enumerate(rows) for x, c in enumerate(line) if c == '#'}
    b = [(y, x) for y, line in enumerate(hint) for x, c in enumerate(line) if c == '#']
    best = None
    for sy in (0, -1, 1, -2, 2):
        for sx in (0, -1, 1, -2, 2):
            dy, dx = ry - hy + sy, rx - hx + sx
            score = (sum((y + dy, x + dx) in a for y, x in b), -abs(sy) - abs(sx))
            if best is None or score > best[0]:
                best = (score, dy, dx)
    return best[1], best[2]


def glyph_outliers(rows, inst, ch, lib):
    """Outliers of a finished drawing (rows as in a glyph file) against the hinted outline of ch."""
    hint, pts = points_of(inst, ch, lib)
    if not any('#' in r for r in rows):
        return [], []
    dy, dx = align(rows, hint)
    # A smeared drawing has every point at its place and at each place the smear moved it to.
    pts = [(x + dx + s, y + dy) for x, y in pts for s in range(inst.smear + 1)]
    return outliers(rows, pts, lib.name_of(ch) not in lib.imp['diagonals'].RECIPES), pts


def report(dirs, grids, chars, weight='bold', worst=0, out=print):
    """Counts per grid for each (label, glyphs directory); returns {label: {grid: {ch: [outliers]}}}."""
    import os
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lib
    res = {label: {} for label, _ in dirs}
    out('nubs+stairs with no point within a pixel, %s, %d glyphs' % (weight, len(chars)))
    out('grid  k h  ' + '  '.join('%12s' % label for label, _ in dirs))
    for grid in grids:
        inst = lib.instance(grid, weight)
        cells = []
        for label, path in dirs:
            _, glyphs = lib.parse(os.path.join(path, str(grid), weight + '.txt'))
            per = {}
            for ch in chars:
                rows = glyphs.get(lib.name_of(ch))
                if rows:
                    per[ch] = glyph_outliers(rows, inst, ch, lib)[0]
            res[label][grid] = per
            n = sum(kind == 'nub' for v in per.values() for kind, _, _ in v)
            s = sum(kind == 'stair' for v in per.values() for kind, _, _ in v)
            cells.append('%12s' % ('%d+%d' % (n, s)))
        out('%4d  %d %d  ' % (grid, inst.stem + inst.smear, inst.bar) + '  '.join(cells))
    out(' sum       ' + '  '.join('%12s' % ('%d+%d' % tuple(
        sum(kind == want for per in res[label].values() for v in per.values() for kind, _, _ in v)
        for want in ('nub', 'stair'))) for label, _ in dirs))
    if worst:
        for label, _ in dirs:
            rank = sorted(((len(v), grid, ch) for grid, per in res[label].items() for ch, v in per.items() if v), reverse=True)
            out('%s, most outliers (count grid glyph): ' % label + ', '.join('%d %d %s' % r for r in rank[:worst]))
            by = {}
            for n, grid, ch in rank:
                by[ch] = by.get(ch, 0) + n
            out('%s, by glyph over all grids: ' % label + ' '.join('%s %d' % (c, n) for c, n in sorted(by.items(), key=lambda i: -i[1])[:worst]))
    return res


if __name__ == '__main__':
    import argparse
    import os
    import string
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser()
    ap.add_argument('dirs', nargs='*', help='label=glyphs directory; default committed=glyphs/')
    ap.add_argument('--grids', default=','.join(map(str, range(7, 25))))
    ap.add_argument('--set', default='alnum', choices=('alnum', 'round'))
    ap.add_argument('--weight', default='bold')
    ap.add_argument('--worst', type=int, default=0)
    ap.add_argument('--angles', action='store_true', help='histogram of the turn at every on-curve point, hinted and unhinted')
    a = ap.parse_args()
    import lib
    grids = [int(g) for g in a.grids.split(',')]
    chars = lib.ROUND if a.set == 'round' else list(string.ascii_letters + string.digits)
    if a.angles:
        edges = (0, 1, 2, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 75, 90, 120, 181)
        for hinting in ('unhinted', 'hinted'):
            hist = [0] * (len(edges) - 1)
            for grid in grids:
                inst = lib.instance(grid, a.weight)
                face = lib.face_of(inst)
                for ch in chars:
                    face.load_char(ch, lib.freetype.FT_LOAD_NO_HINTING if hinting == 'unhinted'
                                   else lib.freetype.FT_LOAD_TARGET_MONO | lib.freetype.FT_LOAD_FORCE_AUTOHINT)
                    for _, _, d in turns(face.glyph.outline):
                        hist[max(i for i, e in enumerate(edges[:-1]) if d >= e)] += 1
            print(hinting, ' '.join('%d-%d:%d' % (edges[i], edges[i + 1], n) for i, n in enumerate(hist)))
    else:
        dirs = [d.split('=', 1) for d in a.dirs] or [['committed', os.path.join(lib.ROOT, 'glyphs')]]
        report(dirs, grids, chars, a.weight, a.worst)
