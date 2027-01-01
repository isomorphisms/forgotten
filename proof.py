"""Make a four-sheet visual proof from the archive members and print rasters."""
from io import BytesIO
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
import zlib

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from book import acquire, require, sha, table

SHEETS = [
    ("ludy", 15, "Steam engine indicators", "Ludy   /   1918",
     "Compare the title baseline and the dark spot above the word “although” at right."),
    ("ludy", 121, "Zeuner’s valve diagram", "Ludy   /   1918",
     "Follow the dashed projections, arrowheads and small subscripts around the crank circle."),
    ("cremona", 174, "Reciprocal figures", "Cremona   /   1890",
     "The blot below the dashed line from 7 to 6 is gone. The line and the joint labels remain."),
    ("thompson", 143, "Two Gramme machines", "Thompson   /   1886",
     "Compare the winding lines on the arch and the fine hatching under each base.")
]


def preview(codec, data):
    encoded = subprocess.check_output(["magick", codec+":-", "-resize", "1200x1820>",
                                       "-strip", "-quality", "91", "jpeg:-"], input=data)
    return ImageReader(BytesIO(encoded))


def render(cache, directory, target):
    require(not target.exists(), "choose a new output path")
    page = Canvas(str(target),pagesize=(792,720),invariant=1,pageCompression=1)
    page.setTitle("Forgotten | Four print comparisons")
    page.setAuthor("Forgotten")
    for index,(book,number,title,author,caption) in enumerate(SHEETS,1):
        job = directory/("print-"+book)
        key = f"{book}-{number:04d}"
        source, = [r for r in table(job/"source.tsv") if r["page"]==key]
        row, = [r for r in table(job/"pages.tsv") if r["page"]==key]
        with ZipFile(acquire(cache,book+".zip")) as archive:
            original = archive.read(source["member"])
        require(sha(original) == source["sha256"],"wrong source")
        raster = f"P5\n{row['width']} {row['height']}\n255\n".encode()
        raster += zlib.decompress((job/"pixels"/(key+".z")).read_bytes())
        require(sha(raster)==row["pgm_sha256"], "wrong print pixels")
        page.setFillColorRGB(.07,.20,.21)
        page.setFont("Times-Bold",26)
        page.drawString(29,677,title)
        page.setFont("Helvetica",11)
        page.drawRightString(763,680,f"{author}     /     Scan {number}      ·      {index} of 4")
        page.setLineWidth(.6)
        page.setStrokeColorRGB(.25,.41,.41)
        page.line(29,665,763,665)
        rotation = float(row["rotation_deg"])
        action = f"Rotated {rotation:+.2f}°" if rotation else "Angle retained"
        if int(row["spot_pixels"]):
            action += "   /   One stain removed"
        labels = ["Archive scan", "Print copy"]
        for i, image in enumerate((preview("jp2",original),preview("pgm",raster))):
            x = 29+i*375
            page.setFont("Helvetica-Bold",12)
            page.drawString(x,644,labels[i])
            page.setFont("Helvetica",9)
            page.drawRightString(x+359,644,action if i else "Color JPEG 2000")
            page.setStrokeColorRGB(.78,.79,.75)
            page.rect(x,59,359,574)
            page.drawImage(image,x+1,60,width=357,height=572,preserveAspectRatio=True,anchor="c")
        page.setFont("Helvetica",12)
        page.drawString(29,34,caption)
        page.setFont("Helvetica",9)
        page.setFillColorRGB(.34,.36,.36)
        page.drawString(29,18,"Reduced previews. Use the separate 500 ppi facsimiles for printing.")
        page.showPage()
    page.save()


if __name__ == "__main__":
    render(*map(Path,sys.argv[1:]))
