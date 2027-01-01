"""Independently read every PDF object and verify its placement and raster."""
import csv
import hashlib
from pathlib import Path
import sys

import pymupdf


def verify(job):
    manifest = list(csv.DictReader((job/"pages.tsv").open(), delimiter="\t"))
    source = list(csv.DictReader((job/"source.tsv").open(), delimiter="\t"))
    pdf, = job.glob("*.pdf")
    with pymupdf.open(pdf) as document:
        assert len(document) == len(manifest) == len(source) > 0
        for number, (page, row, original) in enumerate(zip(document, manifest, source, strict=True),1):
            assert page.rect == pymupdf.Rect(0,0,432,648)
            assert row["page"] == original["page"]
            image, = page.get_images()
            xref = image[0]
            data = document.xref_stream(xref)
            width, height = int(row["width"]), int(row["height"])
            assert image[2:6] == (width, height, 8, "DeviceGray")
            assert len(data)==width*height
            header = f"P5\n{width} {height}\n255\n".encode()
            assert hashlib.sha256(header+data).hexdigest() == row["pgm_sha256"], number
            rect, = page.get_image_rects(xref)
            assert page.rect.contains(rect) and rect.width > 0 and rect.height > 0
            assert abs(rect.width/rect.height-width/height)<0.00001
            assert min(width*72/rect.width,height*72/rect.height)>499.99
            assert (rect.x0 > 35 if number%2 else rect.x1 < 397)
    print(pdf.name, len(manifest), "grayscale pages match the PGM hashes and fit at 500 ppi or higher")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv)<2:
        raise SystemExit("run without -O and provide print job directories")
    for directory in sys.argv[1:]:
        verify(Path(directory))
