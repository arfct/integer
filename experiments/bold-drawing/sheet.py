"""Comparison sheets: one band per grid, the study glyphs side by side, one
line per variant. Drawn at one image pixel per font pixel, then enlarged with
nearest-neighbour sampling (3x by default)."""
from PIL import Image, ImageDraw

INK, PAPER, ADDED, REMOVED, LABEL = (0, 0, 0), (255, 255, 255), (0, 150, 70), (235, 120, 150), (120, 120, 120)


def sheet(bands, path, scale=3, diff=False, gap=2, marks=None):
    """bands: [(label, [(variant label, [rows per glyph])])]. With diff, every
    variant after the first is coloured against the first: green added, pink
    removed (drawings are compared in the same box, top left aligned).
    marks: {(band label, variant label, glyph index): {(y, x): colour}}, painted last."""
    margin = 30
    lines = []
    for label, variants in bands:
        for i, (vlabel, glyphs) in enumerate(variants):
            h = max((len(g) for g in glyphs), default=0)
            w = sum((len(g[0]) if g else 0) + gap for g in glyphs)
            img = Image.new('RGB', (margin + w + gap, h + 3), PAPER)
            x = margin
            for n, g in enumerate(glyphs):
                ref = variants[0][1][n] if diff and i else None
                for y, row in enumerate(g):
                    for dx, c in enumerate(row):
                        was = ref is not None and y < len(ref) and dx < len(ref[y]) and ref[y][dx] == '#'
                        if c == '#':
                            img.putpixel((x + dx, y + 1), ADDED if ref is not None and not was else INK)
                        elif was:
                            img.putpixel((x + dx, y + 1), REMOVED)
                for (my, mx), colour in ((marks or {}).get((label, vlabel, n)) or {}).items():
                    img.putpixel((x + mx, my + 1), colour)
                x += (len(g[0]) if g else 0) + gap
            lines.append((f'{label} {vlabel}', img))
    W = max(i.width for _, i in lines)
    H = sum(i.height for _, i in lines)
    out = Image.new('RGB', (W, H), PAPER)
    y, marks = 0, []
    for label, img in lines:
        out.paste(img, (0, y))
        marks.append((y, label))
        y += img.height
    out = out.resize((W * scale, H * scale), Image.NEAREST)
    d = ImageDraw.Draw(out)
    for y, label in marks:
        d.text((2, y * scale + 2), label, fill=LABEL)
    out.save(path)
    return out.size
