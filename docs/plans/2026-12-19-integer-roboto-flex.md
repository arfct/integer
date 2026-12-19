# Integer Roboto Flex and Integer Roboto Flex Compact

_Design note, 19 December 2026. Branch `integer-flex`._

Two families made with the Integer pipeline from a second source typeface, Roboto Flex 3.200 (OFL 1.1, vendored in `vendor/roboto-flex/` with its licence). They are for the type Facsimile prints on a thermal head: the status line at the top of a page and the text of a cover sheet. One font pixel is one printer dot.

## What was built

| Family | Source setting | Grids | Weights | woff2 | ttf |
| --- | --- | --- | --- | --- | --- |
| Integer Roboto Flex | `wdth` 100, `opsz` 8 to 32 by grid | 7 to 26 | Regular, Medium, Bold | 561,528 bytes | 2,867,552 bytes |
| Integer Roboto Flex Compact | `wdth` 38, `opsz` 30 | 7 to 26 | Regular, Medium, Bold | 459,612 bytes | 2,630,356 bytes |

The files are `build/roboto-flex/IntegerRobotoFlex-VF.woff2` and `build/roboto-flex-compact/IntegerRobotoFlexCompact-VF.woff2`. `build/` is not committed, as for Integer Sans. The README has the commands.

### Grids

Facsimile's sizes are set in dots of a 384-dot board: status line 17, value 15, message 13, table row 11, label, notice and caption 10. Scaled to the other heads and rounded down to a whole grid:

| Head | Room for a line | Status | Value | Message | Label |
| --- | --- | --- | --- | --- | --- |
| 192 (1x, reference only) | 184 | 8 | 8 | 7 | 7 |
| 360 | 344 | 15 | 14 | 12 | 9 |
| 384 (2x) | 368 | 17 | 15 | 13 | 10 |
| 512 | 490 | 22 | 20 | 17 | 13 |
| 576 (3x) | 552 | 25 | 22 | 20 | 15 |

The largest role is 25 rows at 576 and the smallest is 9 rows at 360, so 9 to 25 would do for the four heads that matter. The range built is 7 to 26: 7 and 8 are there so the 192 head can be rendered for reference, and 26 leaves one grid above the 576 status line. Nothing was changed to make 192 work. `scripts/sheets-roboto-flex.py` holds this table (`HEADS`).

### Weights

Each weight is a whole number of pixels of stem. Stem and bar (stem/bar) by grid:

| Grid | Flex Regular | Flex Medium | Flex Bold | Compact Regular | Compact Medium | Compact Bold |
| --- | --- | --- | --- | --- | --- | --- |
| 7 to 14 | 1/1 | 1/1 | 2/1 | 1/1 | 1/1 | 2/1 |
| 15 | 1/1 | 2/1 | 2/1 | 1/1 | 1/1 | 2/1 |
| 16 | 1/1 | 2/1 | 3/2 | 1/1 | 2/1 | 2/1 |
| 17, 18 | 1/1 | 2/1 | 3/2 | 1/1 | 2/1 | 3/2 |
| 19 | 2/1 | 2/1 | 3/2 | 1/1 | 2/1 | 3/2 |
| 20 to 22 | 2/1 | 2/1 | 3/2 | 2/1 (2/2 at 22) | 2/1 (2/2 at 22) | 3/2 |
| 23 | 2/1 | 2/1 | 4/2 | 2/1 | 2/1 | 3/2 |
| 24 | 2/1 | 3/2 | 4/2 | 2/2 | 2/2 | 4/2 |
| 25 | 2/1 | 3/2 | 4/3 | 2/1 | 2/1 | 4/2 |
| 26 | 2/1 | 3/2 | 4/2 | 2/2 | 3/2 | 4/2 |

- Medium is the same drawing as Regular at 7 to 14 and 19 to 23 in Integer Roboto Flex, and at 7 to 15 and 20 to 25 in Compact. Medium differs from Regular at 15 to 18 and 24 to 26 (Flex) and at 16 to 19 and 26 (Compact).
- Medium has the stem of Bold at 15 in Integer Roboto Flex and at 16 in Compact. The drawings still differ there, because Bold is rendered from a heavier instance.
- Light was not built. Regular is already one pixel of stem up to 18 rows (19 in Compact), so Light would be Regular at every grid the 2x head uses.
- At the 2x and 3x status grids (17 and 25) the three weights are three stems in Integer Roboto Flex (1, 2, 3 and 2, 3, 4). In Compact, 17 has three stems (1, 2, 3) and 25 has two (2, 2, 4).

### The Compact width

`wdth` 38 at `opsz` 30. Trials were rendered at `wdth` 25, 38, 50, 62 and 75, at `opsz` 14 and 30. The test was the status line `12 DEC 2026 09:14  FROM: MARGOT  +1 510 555 0188  P.01/03` at the status grid of each head. Width in dots, with the room in brackets:

| Head (room) | Grid | Flex Regular | Compact Regular | Compact Medium | Compact Bold |
| --- | --- | --- | --- | --- | --- |
| 360 (344) | 15 | 432 | 332 | 332 | 380 |
| 384 (368) | 17 | 474 | 359 | 411 | 454 |
| 512 (490) | 22 | 608 | 471 | 471 | 532 |
| 576 (552) | 25 | 671 | 531 | 531 | 638 |

- 38 is the widest setting tried at which the Regular line fits. At 17 rows the line is 337 dots at `wdth` 25, 359 at 38, 376 at 50, 390 at 62 and 419 at 75, against 368 of room. The widest that fits was taken because it has the widest counters.
- `opsz` 30 is used at every grid because the source's small optical sizes widen the letters and the spacing, which undoes the condensing: at `opsz` 14 the same line at 17 rows is 449 dots at `wdth` 38 and 446 at `wdth` 25.
- The trials were rendered before the legibility rules below were added, at grids 10, 13, 15, 17, 20, 22 and 26. `wdth` 38 was then rendered in full.
- Integer Roboto Flex (normal width) does not fit the status line at any head. It is for labels, notices, values and the message.
- Compact Bold fits the status line only at a smaller grid: 13 at 384 (348 dots) and 21 at 576 (520 dots).

## Symmetry

**Cause.** The importer mirrors a fixed list of glyphs (`SYM_LR`, `SYM_TB`) so both sides of a symmetric letter take the same staircase. The list was written for Inter and was applied without looking at the source. It includes `l`, `i`, `0` and `8`. A source that draws one of them lopsided had it folded onto itself. This is what the first trial showed with Roboto Mono: `l` lost its tail and gained a second top serif (it read as a serifed capital `I`), `i` gained a second serif, and the slash of the zero became a cross or a bar.

**Fix, at the rule.** `symmetric()` in `scripts/import-source.py` checks every listed glyph against the source before it is mirrored. The instance is rendered unhinted at 256 px per em, before the warp. A glyph is mirrored only if no part of the difference between it and its mirror image is wider than half the stem, or 0.04 em where the stem is lighter than 0.08 em. A tail, a one-sided serif and a slash are whole strokes and fail at every weight. Optical corrections in a symmetric letter (the bar of `H` above the middle, the legs of a heavy `A`) measured 0.031 em at most and pass. `--no-guard` gives the old behaviour for comparison.

**What changed.**

- Roboto Mono (trial only, not shipped): `l`, `i`, `0`, `î`, `ï` are no longer mirrored at any of the 9 grids and 3 weights tried, and `Ï` at 3 of them. See `symmetry-mono-trial.png`.
- Roboto Flex, both widths: no listed glyph fails the guard. With and without the guard the files are identical at grids 10, 13, 15, 17, 20, 22 and 25 in all three weights (`cmp`). See `symmetry-roboto-flex.png` and `symmetry-roboto-flex-compact.png`.
- Integer Sans: no glyph fails the guard. See the next section.

**Audit.** The capital `L`, `7`, `J`, `G`, `R`, `K`, `Q`, `4`, `Z`, `z`, `S`, `N` and `Ø` are on neither list and were never mirrored. The derivation rules (`d` from `b`, `p` and `q` from `b`, `h` and `u` from `n`, accented letters from their base) were already checked against the source per grid and weight and are unchanged. The slashed capital `Ø` of Roboto Flex has a steep slash that stays inside the bowl; that is the source's drawing.

If the `L` and the struck zero Nicholas saw were in Integer Sans or Integer Roboto Flex and not in the Roboto Mono trial, this fix does not touch them, and the glyph and size are needed to find the cause.

## Changes to Integer Sans

- Drawings: none. All 126 files under `glyphs/<grid>/` were regenerated with the new importer (416 s). Each differs from `main` in one line, the header, which now names `scripts/import-source.py`. No glyph at any grid or weight changed (compared glyph by glyph: rows, advance and left offset).
- Font: `build/IntegerSans-VF.ttf` built from this branch differs from the build of `main` only in the `head` table (the timestamps).
- `symmetry-sans.png` sets the before and after rows side by side. They are identical.
- `check.py` without `--reading` is unchanged in what it fails, except that the crossbar test now asks for a bar of 2 pixels, not 3, on a letter under 5 pixels wide. Integer Sans and Integer Sans Display pass as before.
- `check.py --reading` on Integer Sans reports 55 size and weight pairs with look-alike drawings or touching digits. Nothing was changed for them. The flag is off by default.

## Legibility for print

Rules in the importer, switched on per source (`ascender`, `gap` in `SOURCES`) or applied to every source where the render needs them:

- **Bar of `G`.** Where the render leaves no bar (a run of 3 pixels on an interior row; 2 on grids up to 9 rows or a letter under 5 wide), the bar is drawn on the top row of the stroke that closes the lower right. Changed: Flex 8 and 12 (Regular, Medium); Compact 7, 9, 12, 13, 14 (Regular, Medium), 17 (all three), 19 (Bold). Compact 10 Bold is an override.
- **Flag of `1`.** A flag that the thinning broke from the stem is redrawn as one stroke. Changed: Flex 9 to 14 and others, 15 instances; Compact 11 instances.
- **`l` and `I`.** Roboto Flex draws both as a plain bar and tells them apart by height. Its ascender is under one row above the capitals at these sizes, and the hinter rounded `l` down to the cap row at some. `b d h k l` are drawn up to the ascender row, one row above the capitals, at every grid. Changed: Flex 20 to 22 Bold and 24 to 26 Medium and Bold; Compact 11 Bold, 17 all weights, 19 to 26 Bold. `l` is one row taller than `I` at every grid. `1` has its flag.
- **Digits.** Every letter and digit keeps one clear column at its right. No two digits touch at any grid or weight of either family, corners included.
- **`0` and `O`, `5` and `S`, `8` and `B`.** They differ at every grid from 7 to 26 in both families. The zero is narrower than the `O`.

Hand fixes, in `glyphs/roboto-flex-compact/<grid>/<weight>.overrides.txt` (Integer Roboto Flex has none):

| Grid | Weight | Glyphs | Why |
| --- | --- | --- | --- |
| 7 | Regular, Medium | `A f t 0` | crossbars; the zero square to differ from `O` |
| 7 | Bold | `0` | to differ from `O` |
| 8 | Regular, Medium | `A` | crossbar |
| 9 | Regular, Medium | `A e` | crossbar, bar |
| 9, 11 | Bold | `N M` | the diagonal of `N` and the apex of `M` had filled in; both read as `H` |
| 10 | Regular, Medium | `A 0` | crossbar; the zero a pixel narrower |
| 10 | Bold | `A G N M` | counter, crossbar, bar; `N M` as at 9 and 11 |

## Check

`scripts/check.py` after the last build:

- Integer Sans: all exact. Integer Sans Display: all exact.
- Integer Roboto Flex with `--reading`: all exact (60 size and weight pairs).
- Integer Roboto Flex Compact with `--reading`: all exact (60 size and weight pairs).

## Sample sheets

In `docs/plans/2026-12-19-integer-roboto-flex/`, drawn from the glyph files with overrides applied, black and white, enlarged by whole pixels with nearest neighbour (6 times at 192, 3 at 360 and 384, 2 at 512 and 576). The tick on each row is the room a line has.

- `<head>-roboto-flex.png` and `<head>-roboto-flex-compact.png` for heads 192, 360, 384, 512, 576: the status line, the labels `TO FROM RE URGENT MESSAGE`, `READ AND KEEP`, `NO REPLY NEEDED`, a message line, `L 0 Ø 7 J G R K Q 4` and `Il1 O0 S5 B8`, each in Regular, Medium and Bold at the grid its role takes at that head.
- `symmetry-roboto-flex.png`, `symmetry-roboto-flex-compact.png`, `symmetry-sans.png`: the two test rows without the guard and with it, at grids 10, 15, 17, 22 and 25.
- `symmetry-mono-trial.png`: the same for the Roboto Mono trial, where the guard changes `l`, `0` and `i`.
- `legibility-roboto-flex.png`, `legibility-roboto-flex-compact.png`: before and after the `G`, `1`, ascender and digit rules, at grids 10, 13, 17 and 25.

## What the sheets show

- 384 and 576: Compact Regular sets the status line inside the room and every character reads. Integer Roboto Flex Bold sets the labels at 10 and 15 rows and reads.
- 384, Compact Bold at 10 rows: reads after the `N` and `M` overrides, but the counters are one pixel. Integer Roboto Flex Bold is the better label face at 10 rows; the three labels are 180, 91 and 103 dots wide in it.
- 192: at 7 rows the labels are legible in Regular in both families and heavy in Bold. The status line at 8 rows does not fit (233 dots in Compact Regular against 184). This head was not tuned.

## Decisions left open

1. Which face sets the labels at 2x: Integer Roboto Flex Bold (recommended) or Compact Bold.
2. Whether `l` should get a tail, or the zero a slash or dot, as an alternate. `l` and `I` now differ by one row of height only. That is the source's design, and a value such as `Il1` still needs care.
3. Whether Medium is worth keeping. It differs from Regular at 7 of 20 grids in Integer Roboto Flex and 5 of 20 in Compact.
4. Whether to commit the woff2 files or add the two families to the Pages build. Neither was done: `build/` is ignored and the workflow is unchanged.
5. Whether the range should end at 25, the largest grid in use.

## Not verified

- The two fonts were checked with FreeType through `check.py` only. They were not loaded in Chromium or WebKit in this pass, and `preview/roboto-flex.html` was not opened in a browser. The first trial (normal width, grids 7 to 24) was exact in both engines.
- Nothing was printed. The sheets are renders of the glyph files, not paper.
- The Facsimile forms were not changed and do not load these fonts yet.
- The named instances in `fvar` sit at the weight step, not the CSS value (Medium at 450 and Bold at 650 here; Regular at 300 and Bold at 600 in Integer Sans on `main`). CSS `font-weight` 400, 500 and 700 select the right drawings. Not fixed.
