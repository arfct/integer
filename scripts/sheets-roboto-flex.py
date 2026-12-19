"""Draw the Facsimile sample sheets for Integer Roboto Flex and Integer Roboto Flex Compact.

    python scripts/sheets-roboto-flex.py [--out docs/plans/2026-12-19-integer-roboto-flex]

One sheet per print head and family: <dots>-<family>.png. A sheet sets, in
each weight, the status line, the cover labels, the two notices, a message
line and the two rows of look-alike characters, each at the grid its role
takes at that head (ROLES). One font pixel is one printer dot. The pictures
are black and white and enlarged by whole pixels (SCALE) with nearest
neighbour. The tick on each row is the room a line has at that head, in dots.
"""
import argparse
import os

from lines import Face, sheet, ROOT

# head dots -> (dots a line has, enlargement, {role: grid})
HEADS = {
    192: (184, 6, dict(status=8, label=7, message=7, value=8)),
    360: (344, 3, dict(status=15, label=9, message=12, value=14)),
    384: (368, 3, dict(status=17, label=10, message=13, value=15)),
    512: (490, 2, dict(status=22, label=13, message=17, value=20)),
    576: (552, 2, dict(status=25, label=15, message=20, value=22)),
}
FAMILIES = {'roboto-flex': 'Integer Roboto Flex', 'roboto-flex-compact': 'Integer Roboto Flex Compact'}
WEIGHTS = ('regular', 'medium', 'bold')
LINES = [
    ('status', '12 DEC 2026 09:14  FROM: MARGOT  +1 510 555 0188  P.01/03'),
    ('label', 'TO FROM RE URGENT MESSAGE'),
    ('label', 'READ AND KEEP'),
    ('label', 'NO REPLY NEEDED'),
    ('message', 'Margot, the signed copy is in the tray. Call me at 4.'),
    ('value', 'L 0 Ø 7 J G R K Q 4'),
    ('value', 'Il1 O0 S5 B8'),
]

args = argparse.ArgumentParser()
args.add_argument('--out', default=os.path.join(ROOT, 'docs', 'plans', '2026-12-19-integer-roboto-flex'))
opt = args.parse_args()
for dots, (room, scale, roles) in HEADS.items():
    for key, family in FAMILIES.items():
        rows = []
        for weight in WEIGHTS:
            for role, text in LINES:
                face = Face(os.path.join(ROOT, 'glyphs', key), roles[role], weight)
                w = face.width(text)
                fit = '' if role != 'status' else ', fits' if w <= room else f', {w - room} over'
                rows.append((face, text, f'{family} {roles[role]} {weight}, {role}: {w} of {room} dots{fit}'))
        path = os.path.join(opt.out, f'{dots}-{key}.png')
        print(path, sheet(rows, path, scale, room))
