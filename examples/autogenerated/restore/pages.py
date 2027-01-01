"""Page identity, JP2 decoding, native filter and lossless PDF binding."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from itertools import islice
import platform
import shutil
import subprocess
import sys
from zipfile import ZipFile
import zlib

from book import EDITIONS, ROOT, PROGRAMS, acquire, digest, require, sha, table

FILTER = ROOT/"build/restore"
DECODE = ["magick", "jp2:-", "-colorspace", "Gray", "-depth", "8", "pgm:-"]
SPOTS = {r["page"]:r for r in table(ROOT/"spots.tsv")}
DRAWINGS = ("cremona-174.jp2", "thompson-143.jp2")


def inputs(job, cache, settings):
    book = settings["edition"]
    if book in EDITIONS:
        prefix = EDITIONS[book]["archive"]
        archive = acquire(cache, book+".zip")
        with ZipFile(archive) as scans:
            for number in map(int, settings["leaves"].split(",")):
                name = f"{prefix}_jp2/{prefix}_{number:04d}.jp2"
                yield f"{book}-{number:04d}", name, scans.read(name)
    else:
        for name in DRAWINGS:
            book, number = Path(name).stem.split("-")
            yield f"{book}-{int(number):04d}", name, acquire(cache, name).read_bytes()


def verify(job, cache, settings):
    with (job/"source.tsv").open("x") as target:
        print("page\tmember\tsha256", file=target)
        for page, member, data in inputs(job, cache, settings):
            print(page, member, sha(data), sep="\t", file=target)
    print(digest(job/"source.tsv"))


def restore(item):
    job, settings, expected, (page, member, data) = item
    require((page,member,sha(data)) == tuple(expected.values()), "source changed")
    raw = subprocess.run(DECODE, input=data, stdout=subprocess.PIPE, check=True).stdout
    options = ["--compact"] if settings["depth"] == "4" else []
    if settings["spots"] == "reviewed" and page in SPOTS:
        spot = SPOTS[page]
        require(sha(data) == spot["jp2_sha256"], "annotation for different scan")
        options.extend(["--spot", ",".join(spot[k] for k in ("x","y","width","height"))])
    filtered = subprocess.run([FILTER,*options], input=raw, capture_output=True)
    require(filtered.returncode == 0, f"{page}: {filtered.stderr!r}")
    header, size, scale, pixels = filtered.stdout.split(b"\n", 3)
    width, height = map(int, size.split())
    require(header == b"P5" and scale == b"255" and len(pixels) == width*height, "bad PGM")
    compressed = zlib.compress(pixels, 6)
    (job/"pixels"/(page+".z")).write_bytes(compressed)
    stats, *changes = filtered.stderr.decode().splitlines()
    return (page, width, height, stats, int(changes[0]) if changes else 0, sha(raw),
            sha(filtered.stdout), sha(compressed))


def restore_pages(job, cache, settings):
    (job/"pixels").mkdir()
    with (job/"runtime.tsv").open("x") as log:
        print("component\tidentity", file=log)
        for path in (FILTER, PROGRAMS/"restore.c", Path(__file__), ROOT/"book.py",
                     ROOT/"sources.tsv", ROOT/"editions.tsv", ROOT/"spots.tsv", Path(shutil.which("magick")).resolve()):
            print(path.name, digest(path), sep="\t", file=log)
        version = subprocess.check_output(["magick", "-version"], text=True).splitlines()
        print("decoder", version[0], sep="\t", file=log)
        print("argv", " ".join(DECODE), sep="\t", file=log)
        print("python", platform.python_version(), sep="\t", file=log)
        print("zlib", zlib.ZLIB_RUNTIME_VERSION, sep="\t", file=log)
        print("source.tsv", digest(job/"source.tsv"), sep="\t", file=log)
    # Only a small batch of original JP2s and decompressed pages lives in memory.
    workers = int(settings["workers"])
    records = table(job/"source.tsv")
    pairs = zip(records, inputs(job, cache, settings), strict=True)
    with ThreadPoolExecutor(workers) as pool, (job/"pages.tsv").open("x") as manifest:
        print("page\twidth\theight\tpaper\tband_votes\trotation_deg\tdecision\tspot_pixels\traw_pgm_sha256\tpgm_sha256\tflate_sha256", file=manifest)
        while batch := list(islice(pairs, workers*2)):
            for row in pool.map(restore, [(job, settings, a, b) for a,b in batch]):
                print(*row, sep="\t", file=manifest, flush=True)
    print(digest(job/"runtime.tsv"), digest(job/"pages.tsv"))


def compressed_page(job, row):
    data = (job/"pixels"/(row["page"]+".z")).read_bytes()
    require(sha(data) == row["flate_sha256"], f"changed pixels: {row['page']}")
    return data


def bind(job, cache, settings):
    # Emit each already compressed grayscale raster once. No PDF writer dates,
    # JPEG artifacts, symbol dictionary, cropping, or OCR substitution.
    pages = table(job/"pages.tsv")
    require([p["page"] for p in pages] == [p["page"] for p in table(job/"source.tsv")],
            "changed page sequence")
    path = job/(settings["edition"]+".pdf")
    with path.open("xb") as out:
        offsets = [0]

        def obj(spec, stream=None):
            offsets.append(out.tell())
            if stream is not None:
                spec += f" /Length {len(stream)}"
            out.write(f"{len(offsets)-1} 0 obj\n<< {spec} >>\n".encode())
            if stream is not None:
                out.write(b"stream\n" + stream + b"\nendstream\n")
            out.write(b"endobj\n")

        out.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        obj("/Type /Catalog /Pages 2 0 R")
        kids = " ".join(f"{3+3*i} 0 R" for i in range(len(pages)))
        obj(f"/Type /Pages /Count {len(pages)} /Kids [{kids}] /MediaBox [0 0 432 648]")
        for i, page in enumerate(pages):
            image_id = 4+3*i
            obj(f"/Type /Page /Parent 2 0 R /Resources << /XObject << /Scan {image_id} 0 R >> >> "
                f"/Contents {image_id+1} 0 R")
            w, h = int(page["width"]), int(page["height"])
            obj(f"/Type /XObject /Subtype /Image /Width {w} /Height {h} "
                "/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode",
                compressed_page(job, page))
            # Preserve native 500 ppi or reduce uniformly to fit a 5 × 8 inch box.
            scale = min(72/500, 360/w, 576/h)
            x = (432-w*scale)/2 + (5 if i%2 == 0 else -5)
            y = (648-h*scale)/2
            obj("", f"q {w*scale:.6f} 0 0 {h*scale:.6f} {x:.6f} {y:.6f} cm /Scan Do Q".encode())
        start = out.tell()
        out.write(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
        for offset in offsets[1:]:
            out.write(f"{offset:010d} 00000 n \n".encode())
        out.write(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    with (job/"print.sha256").open("x") as report:
        for entry in ("job.tsv","source.tsv","runtime.tsv","pages.tsv",path.name):
            print(digest(job/entry), entry, sep="  ", file=report)
    print((job/"print.sha256").read_text())


if __name__ == "__main__":
    stage, output, directory = sys.argv[1:]
    target = Path(output)
    options = {r["key"]:r["value"] for r in table(target/"job.tsv")}
    {"verify-source":verify, "restore":restore_pages, "print":bind}[stage](target, Path(directory), options)
