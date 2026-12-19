"""Erosion against the outline's own area: a replacement for the importer's thin().

thin() calls a pixel surplus when its horizontal run is longer than the stem
k (where the vertical run is the longer of the two) or its vertical run is
longer than the bar h (otherwise). Where a stroke turns, both runs are longer
than the stroke is thick, so the turn is eroded until connection stops it.

Here a run is compared with what the outline covers along it. Before anything
is removed, every horizontal run of the 1-bit render gets a budget: the sum of
the grayscale coverage over the run and the partly covered pixels beyond its
two ends, rounded to whole pixels. Every vertical run gets one the same way.
A pixel on the edge of the ink ends a horizontal run (paper to its left or
right), a vertical run (paper above or below), or both. It may be dropped
only if every run it ends is longer than its budget. k and h are not used.

The other conditions are thin()'s: least coverage first, never a fully
covered pixel, never a stroke end, never a pixel whose removal splits its
neighbours into two groups, and whole mirror orbits for a mirrored glyph.
"""
import math


def budgets(ink, cover):
    """(row budget, column budget) per ink pixel of the 1-bit render."""
    hgt, wid = len(ink), len(ink[0]) if ink else 0
    rowb = [[0] * wid for _ in range(hgt)]
    colb = [[0] * wid for _ in range(hgt)]

    def fringe(get, inked, i, step, n):
        """Coverage of the paper beyond a run's end, up to the next ink or clear
        pixel. Paper that lies between two runs is shared half each."""
        s = 0.0
        while 0 <= i < n and not inked(i) and get(i) > 0:
            s += get(i)
            i += step
        return s / 2 if 0 <= i < n and inked(i) else s

    def line(get, inked, n, put):
        i = 0
        while i < n:
            if not inked(i):
                i += 1
                continue
            a = i
            while i < n and inked(i):
                i += 1
            area = sum(get(j) for j in range(a, i)) + fringe(get, inked, a - 1, -1, n) + fringe(get, inked, i, 1, n)
            b = max(1, math.floor(area + 0.5))
            for j in range(a, i):
                put(j, b)

    for y in range(hgt):
        line(lambda x: cover[y][x], lambda x: ink[y][x], wid, lambda x, b: rowb[y].__setitem__(x, b))
    for x in range(wid):
        line(lambda y: cover[y][x], lambda y: ink[y][x], hgt, lambda y, b: colb[y].__setitem__(x, b))
    return rowb, colb


def thin(rows, cover, k=1, h=1, limit=0.95, orbit=None):
    hgt, wid = len(rows), len(rows[0]) if rows else 0
    ink = [[c == '#' for c in r] for r in rows]
    rowb, colb = budgets(ink, cover)

    def on(y, x):
        return 0 <= y < hgt and 0 <= x < wid and ink[y][x]

    def neighbours(y, x):
        return [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and on(y + dy, x + dx)]

    def run(y, x, dy, dx):
        n = 1
        for sgn in (1, -1):
            yy, xx = y + sgn * dy, x + sgn * dx
            while on(yy, xx):
                n += 1
                yy, xx = yy + sgn * dy, xx + sgn * dx
        return n

    def one_group(ns):
        groups = []
        for n in ns:
            hit = [gi for gi, grp in enumerate(groups) if any(abs(n[0] - m[0]) <= 1 and abs(n[1] - m[1]) <= 1 for m in grp)]
            groups = [grp for gi, grp in enumerate(groups) if gi not in hit] + [[n] + [m for gi in hit for m in groups[gi]]]
        return len(groups) == 1

    def removable(y, x, group=((),)):
        ns = neighbours(y, x)
        if len(ns) < 2:
            return False                      # a stroke end
        ends_row = not on(y, x - 1) or not on(y, x + 1)
        ends_col = not on(y - 1, x) or not on(y + 1, x)
        if not ends_row and not ends_col:
            return False                      # interior
        if ends_row:
            rh = run(y, x, 0, 1)
            same = sum(1 for py, px in group if py == y and px != x and abs(px - x) < rh)
            if rh - same <= rowb[y][x]:
                return False                  # the row is no longer than the outline covers
        if ends_col:
            rv = run(y, x, 1, 0)
            same = sum(1 for py, px in group if px == x and py != y and abs(py - y) < rv)
            if rv - same <= colb[y][x]:
                return False                  # nor the column
        return one_group(ns)

    def joined(y, x):
        return one_group(neighbours(y, x))

    changed = True
    while changed:
        changed = False
        cands = sorted(((cover[y][x], y, x) for y in range(hgt) for x in range(wid)
                        if ink[y][x] and cover[y][x] < limit), key=lambda t: t[0])
        for c, y, x in cands:
            if not ink[y][x]:
                continue
            o = orbit(y, x) if orbit else [(y, x)]
            if all(ink[py][px] and removable(py, px, o) for py, px in o):
                done = []
                for py, px in o:
                    if done and not joined(py, px):
                        break
                    ink[py][px] = False
                    done.append((py, px))
                if len(done) < len(o):
                    for py, px in done:
                        ink[py][px] = True
                    continue
                changed = True
    return [''.join('#' if v else '.' for v in r) for r in ink]
