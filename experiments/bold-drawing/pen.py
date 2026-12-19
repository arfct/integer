"""Pen erosion: a replacement for the importer's thin() on strokes thicker than one pixel.

A stroke of the instance is what a rectangular pen, k pixels wide and h pixels
tall, inks when it is moved along a one-pixel line. The hinted render is
eroded to that:

1. Fit. Find every position where the whole pen lies on ink of the hinted
   render (the position is the pen's top left pixel). Along a stem that is
   exactly k wide the positions form one column, along a bar exactly h tall
   one row. Where a curve is thicker than the pen they form a band two or
   more pixels wide.
2. Line. Thin the positions to a pixel-perfect one-pixel line with the
   importer's own thin() at k = h = 1. A position's coverage is the mean
   grayscale coverage of the pixels under the pen there, so the positions
   where the pen lies least on the outline go first, and positions on a
   snapped stem or bar (mean coverage 0.95 or more) are never candidates.
3. Sweep. Ink every pixel the pen covers from a position on the line. Ink of
   the hinted render that the pen could not reach from any position of step 1
   (a part thinner than the pen: a tapered end, a thin joint) is kept as it is.

A pixel of the hinted render is therefore surplus only if the pen reaches it
from a fitting position and from no position on the line. Nothing is added to
the hinted render. If the result has a different number of pieces than the
hinted render, the importer's thin() is used for that glyph instead.
"""
import outliers


def fit(ink, k, h):
    hgt, wid = len(ink), len(ink[0]) if ink else 0
    return [[y + h <= hgt and x + k <= wid and all(ink[y + dy][x + dx] for dy in range(h) for dx in range(k))
             for x in range(wid)] for y in range(hgt)]


def sweep(pos, k, h):
    hgt, wid = len(pos), len(pos[0]) if pos else 0
    out = [[False] * wid for _ in range(hgt)]
    for y in range(hgt):
        for x in range(wid):
            if pos[y][x]:
                for dy in range(h):
                    for dx in range(k):
                        out[y + dy][x + dx] = True
    return out


def stages(rows, cover, k, h, base, limit=0.95):
    """(fitting positions, line, result) as lists of text rows."""
    hgt, wid = len(rows), len(rows[0]) if rows else 0
    ink = [[c == '#' for c in r] for r in rows]
    pos = fit(ink, k, h)
    mean = [[sum(cover[y + dy][x + dx] for dy in range(h) for dx in range(k)) / (k * h) if pos[y][x] else 0.0
             for x in range(wid)] for y in range(hgt)]
    text = lambda grid: [''.join('#' if v else '.' for v in r) for r in grid]
    line = base(text(pos), mean, k=1, h=1, limit=limit)
    reach, kept = sweep(pos, k, h), sweep([[c == '#' for c in r] for r in line], k, h)
    out = [[ink[y][x] and (kept[y][x] or not reach[y][x]) for x in range(wid)] for y in range(hgt)]
    return text(pos), line, text(out)


def make(base, pieces, fix=False):
    """thin(rows, cover, k, h, limit, orbit) with the importer's signature.

    With fix, single pixels that stick out where the outline has no point are
    removed from the result (outliers.clean). The caller sets thin.points to
    the corners of the glyph's hinted outline, in the bitmap's coordinates,
    before each call; with thin.points None nothing is removed."""
    def thin(rows, cover, k=1, h=1, limit=0.95, orbit=None):
        if k == 1 and h == 1:
            return base(rows, cover, k=k, h=h, limit=limit, orbit=orbit)
        out = stages(rows, cover, k, h, base, limit)[2]
        if orbit:
            # A mirrored glyph: a pixel stays if any of its mirror images stays.
            grid = [[c == '#' for c in r] for r in out]
            for y, r in enumerate(out):
                for x, c in enumerate(r):
                    if c == '#':
                        for py, px in orbit(y, x):
                            if rows[py][px] == '#':
                                grid[py][px] = True
            out = [''.join('#' if v else '.' for v in r) for r in grid]
        if pieces(out) != pieces(rows):
            thin.fallbacks += 1
            out = base(rows, cover, k=k, h=h, limit=limit, orbit=orbit)
        if fix and thin.points is not None:
            cleaned = outliers.clean(out, thin.points, k, h, orbit)
            thin.removed += sum(a != b for r, q in zip(out, cleaned) for a, b in zip(r, q))
            out = cleaned
        return out
    thin.fallbacks = 0
    thin.removed = 0
    thin.points = None
    return thin
