# Reproducing a print run

Use absolute paths for `REPO` (this checkout), `WORK` (scratch space) and
`CACHE` (page archives, the Flexible Pipes controller and OCR weights).
The [front page](../README.md) uses the default cache at `$REPO/cache`.
Supply `--cache "$CACHE"` before the subcommand for a shared cache.
The controller verifies the SHA-256 of each file before use and stops on
changed inputs. Large responses use 16 MiB ranges. New print and reading
jobs refuse existing output directories.

## What to test

| Check | Invocation |
| --- | --- |
| Native filter, incorrect inputs, both skew signs, hairlines, solids, spot bounds and the Standard Ebooks trial | `make -C "$REPO" check` |
| Real scans through Flexible Pipes, both models, repeated PDF, offline replay, damaged words and damaged raster | `python3 "$REPO/tests/pipeline.py" "$CACHE"` |
| Fast model on Ludy, checked against the recorded host hashes | `make -C "$REPO/benchmark/ludy" verify CACHE="$CACHE"` |
| Both models with the reviewed spot correction | `make -C "$REPO/benchmark/ludy" models CACHE="$CACHE"` |
| Check every PDF raster, box and effective resolution | `python3 "$REPO/tests/verify_print.py" "$WORK/print-ludy" "$WORK/print-cremona" "$WORK/print-thompson"` |
| Generate the four comparison sheets after the three print jobs | `python3 "$REPO/proof.py" "$CACHE" "$WORK" "$WORK/print-comparisons.pdf"` |

The filter reads one binary 8-bit PGM with LF separators and no comments.
For use outside these books, build `build/restore` with Make, feed it a PGM
on standard input, and collect stdout as PGM and stderr as measurements.
The first line gives paper level, four slope votes, rotation in degrees and
decision. The optional second gives the number of changed pixels for a spot.
`--keep-angle` disables deskew. Use `--spot x,y,width,height` only for
reviewed blank space. The book driver binds each correction to its JP2 hash.

The recorded build host used Debian x86-64, Python 3.12.16, ImageMagick
7.1.1-43 Q16, Tesseract 5.5.0 and Leptonica 1.84.1. PDF inspection uses
PyMuPDF 1.26.6. ReportLab builds just the comparison sheets. The local
Standard Ebooks benchmark needs Liberation Serif Regular, a C.UTF-8
locale and English Tesseract data. The real-page comparison additionally
needs unzip. Run the pipeline test first to populate the Ludy and model
cache. The benchmark Makefiles contain the font and data directory overrides.

`proof.py` reads the exact print rasters and archive members. It creates
reduced JPEG previews only inside the comparison sheets. To reproduce the
two README images, render pages 2 and 3 of that proof with `pdftoppm`,
single-file JPEG, scale-to 1250 and 1150, quality 87 and 84 respectively.

## OCR records

The [full Ludy reading run](../evidence/reading.tsv) used the fast English
model on the original grayscale scans. To replay an existing run, let
`PRIOR` name its directory and `DIGEST` be the previously recorded
SHA-256 of `model.tsv`. Run
`python3 "$REPO/book.py" read "$WORK/print-ludy" "$WORK/replay" --recorded "$PRIOR" --receipt "$DIGEST"`.
Replay needs a complete print job and the controller. It requires neither
the recognizer nor the model weights. If using the accompanying evidence
archive, extract it separately, use its `read-ludy` directory as `PRIOR`
and regenerate the print job from the source. The archive omits PDF files,
working rasters and weights.

Check `reading.sha256` and `print.sha256` for the derivatives. Reflow
writes the names and hashes of its two source dependencies, `reading.py`
and `zones.tsv`, alongside the output identities. The evidence archive
includes copies of those files. Runtime receipts can vary with paths and
software. For deterministic output compare the PDF, page rasters, word
data and XHTML themselves. Fresh recognition can differ across installations.

## SMS Book Reader

The generated catalog uses [this reader revision](https://github.com/Ashtray-Archer/sms-book-reader/tree/32b09746e03c2a45e6d7ffb48427be8ab4e76808)
and its [se-story parser](https://github.com/Ashtray-Archer/sms-book-reader/blob/32b09746e03c2a45e6d7ffb48427be8ab4e76808/internal/remote/se_story.go).
`books.json` points at the local preview address on port 8000. Nothing
starts a server. With the accompanying `books` subdirectory as a verified
cache the reader stays offline. The catalog pins the exact Git blob of
the XHTML, which has one section per scan.

In a disposable checkout of that revision, place
[forgotten_test.go](../tests/forgotten_test.go) under `internal/remote`.
With `READER` set to its absolute root, use
`env FORGOTTEN_CATALOG="$WORK/read-ludy/books.json" FORGOTTEN_XHTML="$WORK/read-ludy/ludy.xhtml" go -C "$READER" test -count=1 -run '^TestForgottenOffline$' -v ./internal/remote`.
The test refuses network requests and advances the actual reader until
the end of the text. The Ludy run used Go 1.23.12 and consumed 383,666
text bytes in 3,336 passages. No messages were sent.
