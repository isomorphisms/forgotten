# Does cleanup improve recognition on Ludy?

On the opening page the character error stayed the same. Around the Zeuner
caption it increased. Keep the original available for OCR even when the
straightened page is preferable for print.

| Passage | Image | Character edits | Word edits |
| --- | --- | ---: | ---: |
| Leaf 15, entire page | Original grayscale | 4 / 1,988 | 3 / 340 |
| | Leveled, original angle | 9 / 1,988 | 5 / 340 |
| | Leveled and rotated +1.50° | 4 / 1,988 | 2 / 340 |
| Leaf 121, caption and following text | Original grayscale | 0 / 532 | 0 / 92 |
| | Leveled, angle unchanged | 3 / 532 | 2 / 92 |

On leaf 15, rotation after leveling recovered the omitted “it” in
“engineer, it enables him”. The final OCR still inserted a vertical bar
and a colon after “steam engine.” On leaf 121, cleanup introduced a
semicolon after “Analysis” and a stray opening quote before “The”.
These two samples measure recognition of text. They say little about the
rest of the book or the accuracy of the lines inside Figure 22.

## Reference

The two references were transcribed visually from L. V. Ludy’s
[*Steam Engine Indicators and Valve Gears* (1918)](https://archive.org/details/steamengineindic00ludy)
before running the comparison OCR on each passage. They are open to
correction. Leaf numbers identify the JPEG 2000 filenames in the archive.
Leaf 121 is printed page 17 of *Valve Gears*. Its sample starts at row
2,848 (zero-based), spans 950 rows at full width, and includes the
caption and eight following lines. Both versions are cropped after
processing the whole page. The test refuses to compare this rectangle
if the filter rotates that page.

The [shared scorer](../score.c) collapses whitespace and retains case,
punctuation and printed line-end hyphens. For example, “inter-” and
“pretation” count as two tokens. The comparison runs before text reflow.

## Replay

Use the cached `ludy.zip` and `eng.traineddata` named in
[sources.tsv](../../sources.tsv). With `REPO` and `CACHE` set to the absolute
paths of the checkout and cache, run
`make -C "$REPO/benchmark/ludy" verify CACHE="$CACHE"`.
It works offline. Dependencies are GNU Make, a C11 compiler, unzip,
sha256sum, awk, a C.UTF-8 locale, ImageMagick with JP2 and Tesseract.
The benchmark uses the same grayscale conversion and C program as the
print pipeline. All five OCR runs use English LSTM, segmentation mode 3,
500 dpi and a single thread.

`compare` verifies the archive, model, members and references, then
writes the images, transcripts, word boxes, runtime identities and
`scores.tsv` in `run/`. The additional `verify` step checks all 21
entries in [expected.sha256](expected.sha256). A repeat run matched
on Linux x86-64 with ImageMagick 7.1.1-43 Q16, Tesseract 5.5.0 and
Leptonica 1.84.1. The restored leaf 15 word boxes matched those in the
full book run byte for byte. Other builds may differ. Review the changed
outputs before updating the pinned expectations.

## Two English models

After populating both model caches with the pipeline test, run
`make -C "$REPO/benchmark/ludy" models CACHE="$CACHE"`. The additional
runs include the recorded 38 × 40 pixel spot correction on leaf 15.
The table shows character edits for the original and print versions.
The caption test measures the specified crop, not full-page recognition.

| Model | Introduction, original | Introduction, print | Caption, original | Caption, print |
| --- | ---: | ---: | ---: | ---: |
| fast | 4 | 4 | 0 | 3 |
| best | 6 | 3 | 0 | 2 |

The extra spot correction changed 294 pixels before rotation. The fast
model still made four character edits on the introduction. The larger
model had fewer errors on the print copy of the introduction and more on
the original. These two passages do not establish a whole-book winner.
[All measurements](../../evidence/ludy-ocr.tsv) include word errors.
