# Forgotten

Make a printable copy of an old technical book directly from its color page
scans. The print program straightens tilted pages, evens out yellowed paper
and keeps the fine lines of the drawings. A separate program produces a
reading copy with links back to the scans.

[**Ludy, scan 121**](https://upload.wikimedia.org/wikipedia/commons/9/9d/Steam_engine_indicators_and_valve_gears%3B_%28IA_steamengineindic00ludy%29.pdf#page=121)
shows the construction for Zeuner’s valve diagram. Compare the dashed lines
through the two valve circles, the arrowheads, and the subscripts on the
horizontal axis.

![Ludy’s Zeuner diagram on the archive scan and on the print copy](docs/zeuner.jpg)

## Books

| Scan set | Year | Pages | Pages straightened |
| --- | ---: | ---: | ---: |
| [L. V. Ludy, *Steam Engine Indicators and Valve Gears*](https://archive.org/details/steamengineindic00ludy) | 1918 | 224 | 4 |
| [Luigi Cremona, *Graphical Statics*, translated by Thomas Hudson Beare](https://archive.org/details/graphicalstatics00cremuoft) | 1890 | 244 | 11 |
| [Silvanus P. Thompson, *Dynamo-Electric Machinery*, second edition](https://archive.org/details/dynamoelectricma00thomrich) | 1886 | 562 | 8 |

Every book uses the Internet Archive’s processed 500 ppi JPEG 2000 scans.
The archive numbers put the shuffled files back in order. The 1,030 pages
include covers and blanks. The ten calibration targets stay out. The
[edition results](evidence/facsimiles.tsv) identify each PDF and its page
manifest by SHA-256. An independent PDF reader checked every raster against
the filter output and checked page size, resolution and placement. These are
digital proofs. A physical print test and full proofreading are still open.

## Run a job

Use a Linux host with Python 3.11 or later, Make, a C11 compiler, ImageMagick 7
with JPEG 2000 support, and Tesseract 5 for OCR. In these examples `REPO` is
the absolute path to the checkout and `WORK` is an absolute output directory.
Each job needs a new subdirectory. The default download cache is
`$REPO/cache`. Use `--cache` before the subcommand to choose a different one.

| Task | Command |
| --- | --- |
| Start with two engineering drawings, about 1.4 MB of source data | `python3 "$REPO/book.py" print samples "$WORK/samples"` |
| Ludy’s introduction and the Zeuner diagram | `python3 "$REPO/book.py" print ludy "$WORK/trial" --leaves 15,121` |
| All of Ludy | `python3 "$REPO/book.py" print ludy "$WORK/print-ludy"` |
| Both Cremona treatises | `python3 "$REPO/book.py" print cremona "$WORK/print-cremona"` |
| Thompson, with 16 levels of gray before rotation | `python3 "$REPO/book.py" print thompson "$WORK/print-thompson" --compact` |
| OCR on the original Ludy scans | `python3 "$REPO/book.py" read "$WORK/print-ludy" "$WORK/read-ludy"` |
| Compare a second model on the restored trial | `python3 "$REPO/book.py" read "$WORK/trial" "$WORK/alternative" --model best --input restored` |

Selecting leaves downloads the whole corresponding archive once. Ludy
requires 134 MB, Cremona 121 MB and Thompson 442 MB. Allow roughly 4 GB
for all three archives, compressed working rasters and PDFs combined.
[Source hashes and sizes](sources.tsv) pin the scans, controller and both
English OCR models. Cached files are rechecked before use.

Each print directory contains the named PDF, the per-page decisions
and hashes in `pages.tsv`, and `source.tsv` linking pages to archive members.
The 6 × 9 inch pages have alternating binding margins. Use actual size for
printing. Check the cover leaves before sending them to a printer. Several
are almost entirely black. Omit `--compact` for full grayscale on Thompson.
Use `--keep-spots` to compare the two annotated blemishes in the source.

## Which marks can be removed?

Cremona’s figure 7a has an irregular blot just below the dashed line from
7 to 6. The same page has small labels and line intersections that must
survive. A page-wide rule that throws away small dark objects can erase both.

![Cremona’s reciprocal figures and the isolated blot below the lower dashed line](docs/truss.jpg)

The [spot list](spots.tsv) describes this blot and one stain on Ludy’s
opening page. Each entry gives a reason, a fixed rectangle and the exact
source hash. The filter refuses an empty region or strong ink across its
boundary. Other dark marks remain unless individually reviewed.

## What the OCR tests showed

On a [damaged Standard Ebooks passage](benchmark/README.md), the fast
English model went from 16 character errors to 11 after cleanup. On
[Ludy’s introduction and a caption](benchmark/ludy/README.md), the result
depended on the page. The original Zeuner caption and following prose scored
zero errors out of 532 characters. Cleanup introduced three errors with the
fast model and two with the larger model. This is why the reading job defaults
to the original scans.

The reading job produces an uncorrected XHTML draft, an offline SMS Book
Reader catalog and cache, word boxes, a list of uncertain readings and a log
of joined words. Keep the PDF next to the XHTML to follow page links.
Equations and diagram labels still require the scan. The Ludy draft passed
through the [reader](https://github.com/Ashtray-Archer/sms-book-reader/tree/32b09746e03c2a45e6d7ffb48427be8ab4e76808)
in 3,336 passages without network access.

See [how to reproduce and test a job](docs/reproduction.md), the
[schematic cleanup and Flexible Pipes connections](docs/method.md) and
[earlier work on restoration](docs/prior-art.md).
