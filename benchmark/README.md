# Does cleanup make the text easier to recognize?

The first paragraph of Arthur Conan Doyle’s *A Scandal in Bohemia* supplies
known text. The benchmark typesets 206 words, rotates the page by +2.2°,
blurs it, reduces contrast and draws two translucent smudges. Tesseract
reads four versions of that same page with the English model, one thread,
and page segmentation mode 6.

| Image | Character edits / 1,145 | Word edits / 206 |
| --- | ---: | ---: |
| Typeset | 0 (0%) | 0 (0%) |
| Damaged | 16 (1.40%) | 6 (2.91%) |
| Leveled, original angle | 12 (1.05%) | 4 (1.94%) |
| Leveled and rotated −2.25° | 11 (0.96%) | 3 (1.46%) |

The improvement came mostly from leveling. Both smudged regions still
contain errors. For example, the last version reads “false position” as
“falsoPeetton”. This single synthetic page cannot establish recovery on
Ludy, preservation of fine lines or print quality.

## Replay

From a checkout at an absolute path stored in `REPO`, build with
`make -C "$REPO" build/restore` and run
`make -C "$REPO/benchmark" compare`. The `check` target runs the baseline
without the restorer. Requirements are GNU Make, a C11 compiler, C.UTF-8,
ImageMagick, Liberation Serif Regular, Tesseract with English data and
standard Unix utilities. Set `MAGICK`, `FONT` and `TESSDATA` explicitly if
the installation differs from the Makefile. No source download is needed.

Inspect `run/scores.tsv`, the paired images and OCR transcripts,
`run/input-output.sha256`, and `run/runtime.txt`. The scorer counts
Levenshtein edits over Unicode code points and whitespace-separated words.
It trims and collapses whitespace, retaining punctuation and case. Inputs
are limited to 16,384 normalized code points per page. A self-comparison
must give zero, changing the “l” of Sherlock to “1” must give one of
each edit, and a blank transcript must give 100% of both. The clean
fixture must stay within 5% character error and 10% word error. Candidate
scores are measurements, with no assumption of improvement.

Two runs on Linux x86-64 gave identical input and output hashes, including
all images, transcripts and scores. Reproduction on other builds can vary.

| Item | Version or SHA-256 |
| --- | --- |
| ImageMagick | 7.1.1-43 Q16 |
| Tesseract | 5.5.0 with Leptonica 1.84.1 |
| eng.traineddata | `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2` |
| LiberationSerif-Regular.ttf | `9caef765d2e891c10dd73658894f01e660fe0c1c83e0bda7d6edf561d8f623d4` |
| Damaged PGM | `30887eb8adb7d40b8dbbb68e6627f0eb259d55f80995f528f6292d0760a85018` |
| Restored PGM | `104907333157ffd9e9da13f4d2023374936d0843c6eec42147ae3ba29e7192ff` |

## Source and rights

The [SMS Book Reader catalog](https://github.com/Ashtray-Archer/sms-book-reader/blob/32b09746e03c2a45e6d7ffb48427be8ab4e76808/cmd/remote-reader/books.json)
entry `holmes` pins the [Standard Ebooks chapter](https://github.com/standardebooks/arthur-conan-doyle_the-adventures-of-sherlock-holmes/blob/c01033faf1a518ce2d24cc1bfa0f7b96c6a370a4/src/epub/text/a-scandal-in-bohemia.xhtml#L13).
The [colophon](https://github.com/standardebooks/arthur-conan-doyle_the-adventures-of-sherlock-holmes/blob/c01033faf1a518ce2d24cc1bfa0f7b96c6a370a4/src/epub/text/colophon.xhtml)
dates the collection to 1892. [The edition’s license](https://github.com/standardebooks/arthur-conan-doyle_the-adventures-of-sherlock-holmes/blob/c01033faf1a518ce2d24cc1bfa0f7b96c6a370a4/LICENSE.md)
identifies the source as believed to be in the US public domain and dedicates
editorial contributions under CC0 1.0.

The upstream XHTML matched the catalog Git blob
`34a97fe3a74a668b7fb28a954734e60e921bf6cc`. The fixture keeps line 13,
removes the paragraph and emphasis tags and strips U+2060 as in
[the reader](https://github.com/Ashtray-Archer/sms-book-reader/blob/32b09746e03c2a45e6d7ffb48427be8ab4e76808/internal/remote/se_story.go).
To verify against a local copy of that exact chapter, set `SOURCE` to
its absolute path and run `make -C "$REPO/benchmark" verify-source SOURCE="$SOURCE"`.
