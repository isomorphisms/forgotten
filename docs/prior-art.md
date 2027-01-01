# Cleaning technical books

An isolated dot can be dust, a decimal point, a pivot or a wire junction. A fine diagonal can be the line a reader needs to extend with a ruler. Keep the scan and judge the print copy and the OCR separately. The references below suggest comparisons for these books.

## What to compare

- **Tilt.** [Leptonica’s skew estimator](https://github.com/DanBloomberg/leptonica/blob/55fc4df6e9f354ef4cfcbc935ba113a23f76c477/src/skew.c#L60-L94) scores candidate angles by the changes in ink count between neighboring rows. A long inclined rule can win that vote on a plate. Check agreement across several strips of prose. Leave ambiguous plates for review.
- **Shading and smudges.** [Leptonica’s background maps](https://github.com/DanBloomberg/leptonica/blob/55fc4df6e9f354ef4cfcbc935ba113a23f76c477/src/adaptmap.c#L101-L126) allow an image mask to exclude drawings from the paper estimate ([two-clause BSD license](https://github.com/DanBloomberg/leptonica/blob/55fc4df6e9f354ef4cfcbc935ba113a23f76c477/leptonica-license.txt)). This addresses broad shading. Where a dark smear joins a letter, check another scan of the same edition before inferring missing strokes.
- **Small marks.** [ScanTailor OCR](https://www.scantailorocr.eu/manual/steps/output/) lets an operator preserve grayscale picture zones and preview what despeckling would remove. [OCRmyPDF](https://ocrmypdf.readthedocs.io/en/stable/cookbook.html#image-processing) can apply unpaper to the OCR copy alone. For print, avoid [lossy JBIG2 symbol substitution](https://ocrmypdf.readthedocs.io/en/stable/jbig2.html), which can change a digit even when the OCR is correct.

## Model comparisons

Use the same pages, engine and segmentation settings on the original and cleaned copies. Tesseract’s [English integer LSTM](https://github.com/tesseract-ocr/tessdata_fast/blob/88169441a5a6de8aa40939d709b3db1ab4270774/eng.traineddata) is a small baseline. Its 4,113,088 bytes have SHA-256 `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2`. The [floating-point model](https://github.com/tesseract-ocr/tessdata_best) is a [slower comparison](https://tesseract-ocr.github.io/tessdoc/Data-Files.html). Both model sets use Apache-2.0. Retain [word boxes and confidence in TSV](https://tesseract-ocr.github.io/tessdoc/Command-Line-Usage.html#tsv-output) so a suspect reading leads back to the page.

For learned restoration, [DocRes](https://github.com/ZZZHANG-jx/DocRes#inference) supports a separate shadow-removal pass. Compare this first, with geometry fixed. Its code is MIT licensed. The authors link two external checkpoints whose redistribution terms need separate verification. Keep any such trial output separate from print masters.

## Acceptance sample

Hold out a prose page, a dimensioned drawing and a faint or stained page from each edition. Transcribe the same passages independently and count character edits per reference character. Report errors in numbers, signs, primes and units separately. On registered crops, check Ludy’s pivot centers and dashed arcs, Cremona’s intersections and parallel lines, and dynamo winding connections and polarity marks. Compare at the intended paper size. Higher OCR confidence alone cannot establish that a diagram survived.
