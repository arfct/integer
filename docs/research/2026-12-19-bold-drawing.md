# Bold strokes where the curve turns

2026-12-19. Research on branch `bold-drawing`. Nothing under `glyphs/` changed and the importer's default output is unchanged. The importer gained one flag, `--erosion`, whose default leaves the output as it was. Code, numbers and pictures are in `experiments/bold-drawing/`.

The report this answers: "the horizontal doubling generally works but breaks down near changes in curvature, where it sticks out further." The question with it: is a vector intermediate (offset or warp the outline, then compute pixel fills) the right approach, or something else.

## Finding

The uneven turns are made by the erosion pass, `thin()` in `scripts/import-source.py`, and not by the weight selection, the warp or the hinter. The hinted render that goes into `thin()` has even turns at most sizes. `thin()` then removes pixels at the turn that the outline covers by 0.75 or more, and leaves the pixels next to them.

Two properties of `thin()` cause it:

1. The surplus test, `steep = rv >= rh` followed by `rh > k if steep else rv > h` (in `removable`). It reads the stroke's direction from the two run lengths through the pixel. Where a bowl turns from its side into its crown, both runs pass through more than one stroke: the horizontal run takes in the crown, the vertical run takes in the shoulder below. Both come out longer than the stroke is thick, so the pixel is called surplus whichever way it is classified. The test keeps firing along the crown until only connection stops it.
2. The candidate limit, `cover[y][x] < limit` with `limit=0.95`. A pixel the outline covers by 0.95 or more is never removed. At a turn the corner pixel of the hinted render is often fully covered, while the ends of the crown above it are at 0.5 to 0.9. The crown ends go and the corner stays, so the corner is what sticks out.

The effect grows with the difference between stem and bar. With stem 2 and bar 1 (Bold at 8 to 13 rows) the crown of a round letter is eroded to a point. With stem 2 and bar 2 (14 to 16 rows) the crown loses its ends and the corner row below stays full width.

A vector intermediate is already what the pipeline has, and adding more of it does not address this. The weight is chosen in vector space so the stem is a whole number of pixels, the outline is warped onto the rows, and the bar is fitted with `embolden_y`. The defect appears after that, in the step from a filled outline to a stroke of fixed pixel thickness. Whatever is done to the outline, that step still needs a rule for which pixels at a turn belong to the stroke. The prototype here changes that rule.

## Cases

All from the importer's own Bold instance. `hinted` is the 1-bit render before erosion, `now` is after `thin()`, which is what `glyphs/` holds for these glyphs (checked for all 20 study glyphs on 7 grids; the only differences are `d` and `q` at 12 rows, which are derived from other drawings later in the importer).

`o` at 12 rows, stem 2, bar 1. Coverage of the top row is 0.01 0.50 0.89 1.00 0.89 0.50 0.01.

```
hinted    now       pen
.#####.   ...#...   ..###..
###.###   .##.##.   .##.##.
##...##   ##...##   ##...##
```

`thin()` removes the two pixels at 0.50 and then the two at 0.89, because each has a vertical run of 2 (itself and the shoulder pixel under it) against a bar of 1. The crown is one pixel wide and the two-pixel shoulders stand out on either side of it.

`o` at 16 rows, stem 2, bar 2. Coverage of the top row is 0.00 0.22 0.75 0.97 0.97 0.75 0.22 0.00, of the second row 0.18 0.97 1.00 1.00 1.00 1.00 0.97 0.18.

```
hinted     now        pen
..####..   ...##...   ..####..
.######.   .######.   .######.
###..###   .##..##.   ###..###
##....##   ##....##   ##....##
```

`thin()` removes the crown ends at 0.75 (vertical run 3 against a bar of 2). The corners of the second row are at 0.97, above the limit, and stay. The outer width goes 2, 6, 6, 8 down the rows where the hinted render goes 4, 6, 8.

Outer width of `o` on its top rows:

| rows | stem, bar | hinted | now | pen |
|---|---|---|---|---|
| 8 | 2, 1 | 3 5 5 | 3 5 5 | 3 5 5 |
| 10 | 2, 1 | 4 6 6 | 2 6 6 | 4 6 6 |
| 12 | 2, 1 | 5 7 7 | 1 5 7 | 3 5 7 |
| 13 | 2, 1 | 5 7 7 | 1 5 7 | 3 5 7 |
| 14 | 2, 2 | 3 5 7 | 3 5 7 | 3 5 7 |
| 16 | 2, 2 | 4 6 8 | 2 6 6 8 | 4 6 8 |
| 18 | 3, 2 | 4 8 8 10 | 2 6 8 10 | 4 8 8 10 |
| 20 | 3, 2 | 5 9 9 11 | 3 7 9 11 | 5 9 9 11 |
| 22 | 3, 2 | 5 7 9 11 | 3 7 9 11 | 5 7 9 11 |
| 24 | 4, 3 | 5 9 11 11 13 | 3 7 9 11 13 | 5 9 11 11 13 |

The study glyphs where `thin()` drops the most well-covered pixels (coverage 0.75 or more) and leaves the most pixels its own rule calls surplus, from `metrics.py --worst`: at 24 rows `8` (4 dropped, 22 left), `S` (6, 16), `e` (10, 11), `o` (12, 8), `5` (6, 14), `9` (5, 15); at 20 rows `8` (10, 8), `S` (6, 12), `6` (6, 8), `3` (7, 6). By eye the damage is worst at 10 to 16 rows, where each dropped pixel is a larger share of the letter.

![Regular and Bold as committed](../../experiments/bold-drawing/img/bold-committed.png)

## Approaches compared

All start from the same Bold instance and differ only in how the outline becomes pixels.

**Vector fill, no erosion.** The outline filled at pixel centres without hinting (`fill`), and the hinted 1-bit render (`hint`). This is what an offset outline would end in if the offset is exact, since the instance already has the target stem. Without hinting, stems land on k or k+1 pixels depending on where they fall on the grid; with hinting the stems and bars are exact and the curves carry rows one longer than the stem. No offsetting, skeleton or medial-axis code was written; the reasoning for not going further is under Finding.

**Area budget erosion** (`budget.py`). Each row and column run of the hinted render gets a budget, the outline's area along it rounded to whole pixels, and an edge pixel may go only while every run it ends is over budget. It uses no k or h. It removes little: ink stays within 2.5% of the outline's area, and rows one longer than the stem remain.

**Pen erosion** (`pen.py`), the prototype. A stroke is defined as what a rectangular pen, k wide and h tall, inks when moved along a one-pixel line. Step 1 finds every position where the whole pen lies on ink of the hinted render. Step 2 thins those positions to a pixel-perfect line with the importer's own `thin()` at k = h = 1, taking a position's coverage as the mean coverage under the pen. Step 3 inks what the pen covers from the line. Ink the pen cannot reach from any position (a part thinner than the pen) is kept. A pixel is therefore surplus only if the pen explains it from some position and from no position on the line. Nothing is added to the hinted render.

Sums over the 20 study glyphs (o e a s c g b d p q S C G O 2 3 5 6 8 9), from `metrics.py`. `ratio` is ink over the outline's area. `over` counts edge pixels that the importer's rule calls surplus. `lost` counts pixels of the hinted render with coverage 0.75 or more that the variant removed. `apex` is the summed difference, over the round-topped glyphs, between the ink on the top row and the outline's coverage of that row.

| rows | k, h | variant | ink | ratio | over | lost | apex |
|---|---|---|---|---|---|---|---|
| 8 | 2, 1 | hint | 381 | 1.047 | 148 | 0 | 7.5 |
| | | now | 321 | 0.882 | 65 | 21 | 11.9 |
| | | budget | 364 | 1.000 | 137 | 2 | 6.6 |
| | | pen | 347 | 0.953 | 101 | 11 | 7.2 |
| 10 | 2, 1 | hint | 516 | 1.010 | 208 | 0 | 7.1 |
| | | now | 425 | 0.832 | 47 | 39 | 24.3 |
| | | budget | 501 | 0.980 | 174 | 1 | 7.0 |
| | | pen | 483 | 0.945 | 149 | 6 | 9.7 |
| 12 | 2, 1 | hint | 677 | 1.035 | 191 | 0 | 6.3 |
| | | now | 566 | 0.865 | 40 | 36 | 25.6 |
| | | budget | 660 | 1.009 | 152 | 1 | 5.1 |
| | | pen | 638 | 0.975 | 121 | 5 | 5.9 |
| 14 | 2, 2 | hint | 892 | 0.989 | 192 | 0 | 7.4 |
| | | now | 792 | 0.878 | 79 | 27 | 15.3 |
| | | budget | 879 | 0.975 | 169 | 0 | 6.1 |
| | | pen | 887 | 0.983 | 186 | 4 | 7.4 |
| 16 | 2, 2 | hint | 1093 | 1.011 | 308 | 0 | 5.4 |
| | | now | 974 | 0.901 | 100 | 19 | 12.3 |
| | | budget | 1076 | 0.996 | 286 | 3 | 4.6 |
| | | pen | 1088 | 1.007 | 300 | 0 | 5.4 |
| 20 | 3, 2 | hint | 1754 | 1.007 | 358 | 0 | 8.6 |
| | | now | 1543 | 0.886 | 138 | 75 | 27.4 |
| | | budget | 1729 | 0.993 | 340 | 2 | 6.7 |
| | | pen | 1746 | 1.003 | 341 | 0 | 8.6 |
| 24 | 4, 3 | hint | 2736 | 1.002 | 500 | 0 | 10.1 |
| | | now | 2505 | 0.917 | 245 | 86 | 25.3 |
| | | budget | 2700 | 0.988 | 455 | 11 | 9.8 |
| | | pen | 2736 | 1.002 | 500 | 0 | 10.1 |

The unhinted fill has `over` of 155, 248, 328, 188, 248, 508 and 496 on the same grids, higher than the hinted render on five of the seven.

What the numbers say:

- The current erosion removes 8% to 17% of the outline's area from these glyphs and drops 19 to 86 well-covered pixels per grid. It has the fewest pixels over its own rule, which is the thing it minimises.
- The pen erosion keeps ink within 5.5% of the outline's area and drops 0 to 11 well-covered pixels.
- With bar 1 (8 to 13 rows) the pen erosion removes a real amount: 34 of 381 pixels at 8 rows, 39 of 677 at 12. These are the rows of three beside a two-pixel stem.
- From 14 rows up the pen erosion removes almost nothing: 5 of 892 pixels at 14, 5 of 1093 at 16, 8 of 1754 at 20, 0 of 2736 at 24. The hinted render is already a pen sweep there. A rectangular pen k by h allows horizontal runs up to k + h - 1 on a 45 degree section, and that is what the hinter draws.
- `over` is defined by the rule under test and counts every such diagonal run, so it cannot rank the pen erosion fairly. It is in the table to show the size of the trade.

## Pictures

Three lines per grid: `now` (the importer's erosion), `hint` (no erosion), `pen`. 3x, nearest neighbour.

![before and after](../../experiments/bold-drawing/img/bold-before-after.png)

Pen erosion against the importer's: green is ink the pen erosion keeps and `thin()` drops, pink the reverse.

![difference](../../experiments/bold-drawing/img/bold-diff.png)

A line of Bold text from two full builds, the committed drawings above the `--erosion pen` drawings (with the outlier fix of the section below).

![Bold text](../../experiments/bold-drawing/img/bold-text.png)

What I saw in them. At 12, 14 and 16 rows the round letters in the pen lines have flat crowns and even shoulders, and the `now` lines have pointed or stepped ones; this is clear at 1x in the text sheet as well. At 10 rows the pen line is better in o, c, e, 0, 6, 8, 9 and still rough in s and S. At 8 rows both are rough; there are too few pixels for a two-pixel stroke to turn. At 20 and 24 rows the two are close. The pen line is heavier and its bowls are squarer, the `now` line is lighter with narrower crowns. I do not see a clear winner at 20 and 24.

## What was verified

- `compare.py` reproduces the importer's erosion and matches `glyphs/` for the 20 study glyphs on grids 8, 10, 12, 14, 16, 20 and 24, except `d` and `q` at 12 rows (derived later).
- The importer without the flag writes the same files as `glyphs/` for grids 7 to 24 (run to a scratch directory and compared file by file).
- The importer with `--erosion pen` ran for grids 7 to 24, all three weights. `build.py` built a variable font from that output and `check.py` reported `all exact` on it. The same build and check on the default output also reported `all exact`.
- With the flag, Bold changes at every grid from 8 to 24, Regular at 17 to 24 and Light at 23 and 24 (the instances with a stem of two or more; Bold at 7 rows is a one-pixel stem smeared right, so it is unchanged). One-pixel instances go through `thin()` as before and are unchanged.
- Over letters and digits (62 glyphs, 7 grids) the pen erosion fell back to `thin()` for 5 glyphs because its result had a different number of pieces than the hinted render.

## What was not verified

- Grids 25 to 48 and the Roboto Flex sources were not run, with or without the flag.
- Letters outside the study set were not looked at one by one. The text sheet shows a sample. The diagonal letters are redrawn after erosion either way, and the redraw reads stroke ends from the eroded drawing, so their result can differ; it was not compared.
- Regular at 17 to 24 rows changes with the flag and gets heavier (`img/regular-text.png`). That was not evaluated.
- `check.py --reading`, accents and the derivation stage were not checked against the new drawings beyond the build passing.
- Whether the turn the report describes is the pointed crown, the corner left beside it, or both. Both come from the same two lines of `thin()`.
- No pen other than a rectangle was tried. A pen with cut corners would shorten the diagonal runs at 17 rows and up, where the rectangle changes nothing.

## Recommendation

Do not build a new vector stage. Change the erosion rule.

For instances with stem 2, which is Bold from 8 to 16 rows, switch to the pen erosion. It fixes the crowns at 10 to 16 rows, where the defect is most visible, and does no harm at 8. The step to take is to look at the full specimen built with `--erosion pen` at those sizes, then make it the default for stem 2 and regenerate.

For stem 3 and up (Bold from 17 rows) the pen erosion is the hinted render with almost nothing removed. It keeps the crowns full and leaves square corners; the current erosion rounds the corners and narrows the crowns. This is a choice to make by eye from the sheets. If neither is acceptable, the next thing to try is a pen with cut corners in `pen.py`.

Independently of the pen, the 0.95 limit in `thin()` is the reason a corner survives beside an eroded crown. If `thin()` stays for the larger sizes, ordering the removals so that a crown end is not removed while a fully covered corner beside it remains would be a smaller change worth testing.

## Outliers

Added after review. The rule from the review: "For bold watch for outliers: single pixel additions that are not on a point." The pictures and tables above this section, except the two text sheets, were made before this rule and show the pen erosion without the fix described here (`--erosion pen-raw`).

### Definition

All of it is in whole pixels on the finished drawing. The code is `experiments/bold-drawing/outliers.py`.

- **Nub.** An ink pixel P and a direction (up, down, left or right) such that the pixel next to P in that direction is empty, the two pixels beside P across that direction are empty, the pixel behind P is ink, and the two pixels beside that one are ink. P is a run of one pixel lying on a run of three or more: one pixel out from an edge that is straight on both sides of it. The same test finds nubs on the outer contour and inside a counter.
- **Stair.** An ink pixel P on an edge that steps one pixel at a time, where the step at P is one pixel long and the steps before and after it are two or more long, and neither of those is followed by another one-pixel step. Steps of 2 1 2 1 2 are an even pattern and are not counted; 3 1 2 is counted. Stairs are not counted in the glyphs the importer redraws as straight diagonals (design.md section 7), because that stage sets their steps.
- **Point.** An on-curve point of the hinted outline where the outline's direction turns by 20 degrees or more, mapped into the drawing's pixel grid. The threshold comes from the outlines: over the letters and digits of the Bold instances at 7 to 24 rows, 6025 of 14977 on-curve points turn by under 15 degrees, 8 by 15 to 25 degrees and 8944 by 25 degrees or more (`outliers.py --angles`). The unhinted outlines have the same gap. In the cases printed and read (a, e, s, S, C, G, c), stroke ends and the joins of bowls and stems are above it.
- **Outlier.** A nub or stair with no point within one pixel: no point lies in the 3 by 3 pixel square centred on P.

For a finished drawing the points are placed by laying the hinted render's ink box on the drawing's and moving it by up to two pixels to where most ink agrees, since later stages move and grow drawings. For the smeared Bold at 7 rows each point also counts one pixel to its right.

One shape this definition does not cover: a crown one pixel wide that touches the rest of the letter only at its corners (the `o` at 12 rows after `thin()`, under Cases). It is not a pixel on a straight edge, and removing it would open the counter.

### The fix

`outliers.clean()`, called at the end of the pen erosion. It removes an outlier nub if three things hold: the run through the nub along its direction stays at least h pixels long (a nub pointing up or down) or k pixels long (left or right); the drawing keeps its number of pieces; and it keeps its number of counters. In a mirrored glyph a nub goes together with its mirror images, and only if each of them may go. It repeats until nothing more goes. Stairs are counted and not changed: removing the pixel of a lone step makes a step of two pixels, which is not clearly better, and the right repair depends on the curve.

`--erosion pen` now includes the fix. `--erosion pen-raw` is the pen erosion without it. The default, `runs`, is unchanged.

### Counts

Bold, letters and digits (62 glyphs), finished drawings, written as nubs + stairs. `thin` is `glyphs/` as committed.

| rows | k, h | thin | pen-raw | pen |
|---|---|---|---|---|
| 7 | 2, 1 | 4 + 0 | 4 + 0 | 4 + 0 |
| 8 | 2, 1 | 3 + 0 | 3 + 0 | 1 + 0 |
| 9 | 2, 1 | 2 + 0 | 3 + 0 | 3 + 0 |
| 10 | 2, 1 | 2 + 0 | 4 + 0 | 4 + 0 |
| 11 | 2, 1 | 3 + 0 | 4 + 0 | 3 + 0 |
| 12 | 2, 1 | 0 + 1 | 0 + 1 | 0 + 1 |
| 13 | 2, 1 | 1 + 0 | 1 + 0 | 0 + 0 |
| 14 | 2, 2 | 0 + 1 | 2 + 1 | 0 + 1 |
| 15 | 2, 2 | 0 + 2 | 0 + 0 | 0 + 0 |
| 16 | 2, 2 | 0 + 5 | 0 + 3 | 0 + 3 |
| 17 | 3, 2 | 9 + 18 | 9 + 3 | 1 + 3 |
| 18 | 3, 2 | 0 + 18 | 0 + 4 | 0 + 4 |
| 19 | 3, 2 | 0 + 17 | 1 + 8 | 1 + 8 |
| 20 | 3, 2 | 1 + 14 | 1 + 11 | 1 + 11 |
| 21 | 3, 2 | 1 + 17 | 0 + 9 | 0 + 9 |
| 22 | 3, 2 | 1 + 20 | 0 + 5 | 0 + 5 |
| 23 | 3, 2 | 1 + 17 | 2 + 3 | 2 + 3 |
| 24 | 4, 3 | 1 + 15 | 0 + 8 | 0 + 8 |
| sum | | 29 + 145 | 34 + 56 | 20 + 56 |

Glyphs with the most outliers over all grids. thin: C 17, O 12, G 12, S 11, R 10, c 9, 3 9, 0 8, Q 8, 8 8, 5 8. pen: 8 10, S 9, 3 8, C 8, 4 6, 0 4, O 4, c 4, a 4. Single worst drawings in pen: 0 at 24 rows and O at 20 rows with 4 each, 8 at 19 and 21 rows with 3 each.

The 20 nubs left in the pen column, looked at one by one:

- 4 are at 7 rows (P, S, 2, 9). That instance has a one-pixel stem and is smeared right, so it goes through `thin()` and the fix never runs on it.
- 12 are refused by the thickness condition: S at 8 rows; a, s, S at 9; a, s and 8 (two) at 10; a, s, S at 11; a at 17. Each is the side of a small bowl that is one row tall and exactly k wide with the nub. Removing the nub would leave the side k - 1 wide.
- 4 are refused by the pieces and counters conditions, because the pixel is the only link between two parts: the top of the diagonal of 4 at 19, 20 and 23 rows, which touches the top of the stem at a corner (removing it opens the counter), and the top of the tail of Q at 23 rows, which touches the bowl at a corner.

The fix changes 44 pixels in 33 Bold glyphs over the whole character set at 7 to 24 rows (18 of them at 17 rows), 12 pixels in Regular (17, 22 and 24 rows) and 5 in Light (24 rows).

### Findings

- Nubs are rare in every drawing: 29 in 1116 committed Bold drawings. `thin()` and the pen erosion make about the same number, nine each at 17 rows. The fix removes every nub its three conditions allow.
- Most outliers are stairs, and there the pen erosion has 56 against 145 for `thin()`. From 17 rows up `thin()` leaves 14 to 20 lone steps per grid, mostly at the turns of C, O, G, S, 0 and c, which is the defect of the original report seen by this measure.
- The 12 nubs kept by the thickness condition are a conflict between two rules: no single pixel off a point, and no stroke under k. The fix sides with the stem. If the other choice is wanted for bowls one row tall, it is one condition in `clean()`.

Red is an outlier nub, orange an outlier stair. Three lines per grid: `thin`, `pen-raw`, `pen`. 3x, nearest neighbour.

![outliers, study glyphs](../../experiments/bold-drawing/img/outliers-study.png)

Letters and digits at 8, 10, 12, 14, 16, 17, 20 and 24 rows: `img/outliers-alnum.png`.

### Verified for this section

- The importer without a flag still writes the files in `glyphs/` byte for byte, all three weights, grids 7 to 24 (run to a scratch directory and compared with `cmp`).
- The importer ran with `--erosion pen-raw` and with `--erosion pen` on grids 7 to 24. `build.py` built the font from the `pen` output and `check.py --outliers` reported `all exact`, followed by the pen column above.
- `check.py` on the committed build still reports `all exact`.
- The counts in the table come from the three glyph directories through one command, `outliers.py committed=glyphs pen-raw=DIR pen=DIR --worst 14`.
- The 20 remaining nubs were printed and read one by one.

### Not verified for this section

- Whether each counted stair looks wrong. The S spine and similar curves with an inflection can have a lone step for a geometric reason; the count does not tell these apart.
- Glyphs other than letters and digits. Accented letters are composed after the erosion and their marks move, so the point positions would not line up.
- Notches (a single missing pixel in a straight edge) are not counted. The rule speaks of additions.
- Grids above 24 and the Roboto Flex sources.
- The placement of points on finished drawings is by best overlap, not carried through the importer's stages. A drawing a later stage reshapes a lot could have its points off by a pixel.

## Files

- `experiments/bold-drawing/lib.py`: runs the importer's own stages for one instance and glyph; reads `glyphs/`.
- `experiments/bold-drawing/pen.py`: the pen erosion, same signature as `thin()`.
- `experiments/bold-drawing/budget.py`: the area budget erosion.
- `experiments/bold-drawing/metrics.py`: the tables above. `--set alnum` for letters and digits, `--worst N` for the list of cases.
- `experiments/bold-drawing/compare.py`, `sheet.py`: the glyph sheets. `text.py`: the text sheets from two built fonts.
- `experiments/bold-drawing/outliers.py`: the outlier definitions, the detector, the fix (`clean`) and the report. `outlier_sheet.py`: the sheets with outliers marked.
- `scripts/import-source.py`: `--erosion pen` loads `pen.py` in place of `thin()` for strokes thicker than one pixel and removes outlier nubs; `--erosion pen-raw` does the first only. Default `runs`.
- `scripts/check.py`: `--outliers` prints the outlier report for Bold up to 24 rows after the usual check. It does not change the exit status. Inter sources only.

To reproduce:

```
.venv/bin/python experiments/bold-drawing/metrics.py --worst 25
.venv/bin/python experiments/bold-drawing/compare.py experiments/bold-drawing/img
.venv/bin/python scripts/import-source.py --erosion pen --grids 7,8,...,24 --out /some/dir
.venv/bin/python scripts/build.py --glyphs /some/dir --out /some/build
.venv/bin/python scripts/check.py --font /some/build/IntegerSans-VF.ttf --glyphs /some/dir --outliers
.venv/bin/python experiments/bold-drawing/outliers.py committed=glyphs pen-raw=/raw/dir pen=/some/dir --worst 14
.venv/bin/python experiments/bold-drawing/outlier_sheet.py out.png thin=glyphs pen-raw=/raw/dir pen=/some/dir
```
