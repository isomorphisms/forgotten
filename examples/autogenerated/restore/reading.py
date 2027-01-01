"""Model stage, recorded replay, and a reading copy with links to the scan."""
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path
import hashlib
import json
import re
import shutil
from collections import Counter
import subprocess
import sys
import zlib

from book import ROOT, EDITIONS, MODELS, acquire, digest, require, sha, table
from pages import DECODE, inputs, compressed_page

OPTIONS = ["-l","eng","--oem","1","--psm","3","--dpi","500","-c","tessedit_create_tsv=1"]


def raster(printed, row):
    header = f"P5\n{row['width']} {row['height']}\n255\n".encode()
    data = header + zlib.decompress(compressed_page(printed, row))
    require(sha(data) == row["pgm_sha256"], "raster mismatch")
    return data


def recognize(job, cache, printed, pages, settings):
    model = MODELS[settings["model"]]
    weights = acquire(cache, model["file"])
    original = settings["input"] == "original"
    engine = Path(shutil.which("tesseract")).resolve()
    version = subprocess.check_output([engine, "--version"], text=True, stderr=subprocess.STDOUT)
    (job/"engine.txt").write_text(version)
    args = [engine,"stdin","stdout","--tessdata-dir",weights.parent,*OPTIONS]
    with (job/"settings.tsv").open("x") as target:
        for key, value in [("engine",digest(engine)), ("engine.txt",digest(job/"engine.txt")),
                           ("model",model["revision"]), ("input",settings["input"]),
                           ("eng.traineddata",digest(weights)), ("OMP_THREAD_LIMIT",1),
                           ("argv"," ".join(map(str,args))), ("driver",digest(Path(__file__)))]:
            print(key, value, sep="\t", file=target)

    def infer(pair):
        row, source = pair
        name = row["page"]
        if original:
            require(source[0] == name, "wrong original page")
            data = subprocess.run(DECODE, input=source[2], check=True, stdout=subprocess.PIPE).stdout
            require(sha(data) == row["raw_pgm_sha256"], "original raster changed")
        else:
            data = raster(printed,row)
        result = subprocess.run(args, input=data, capture_output=True)
        log = job/"words"/(name+".stderr")
        log.write_bytes(result.stderr)
        require(result.returncode == 0, f"{name}: {result.stderr!r}")
        require(result.stdout.startswith(b"level\tpage_num\tblock_num\t"), "expected word boxes")
        (job/"words"/(name+".tsv")).write_bytes(result.stdout)
        return (name, sha(data), digest(job/"settings.tsv"), result.returncode,
                sha(result.stdout), sha(result.stderr))

    with ThreadPoolExecutor(int(settings["workers"])) as pool, (job/"model.tsv").open("x") as out:
        print("page\tpgm_sha256\tsettings_sha256\texit\twords_sha256\tstderr_sha256",file=out)
        from itertools import islice
        scan_settings = {r["key"]:r["value"] for r in table(printed/"job.tsv")}
        scans = inputs(printed, cache, scan_settings) if original else [None]*len(pages)
        pairs = zip(pages, scans, strict=True)
        while batch := list(islice(pairs, 2*int(settings["workers"]))):
            for result in pool.map(infer, batch):
                print(*result, sep="\t", file=out, flush=True)
    print(digest(job/"model.tsv"))


def verify(job, printed, pages):
    records = table(job/"model.tsv")
    require(len(records)==len(pages)>0, "incomplete OCR")
    identity = digest(job/"settings.tsv")
    config = dict(line.split("\t",1) for line in (job/"settings.tsv").read_text().splitlines())
    require(config["input"] in ("original","restored"), "bad recognition input")
    require(config["engine.txt"] == digest(job/"engine.txt"), "changed engine identity")
    field = "raw_pgm_sha256" if config["input"] == "original" else "pgm_sha256"
    for row, record in zip(pages,records,strict=True):
        name = row["page"]
        require((record["page"],record["pgm_sha256"],record["settings_sha256"],record["exit"])
                == (name,row[field],identity,"0"), f"wrong model binding for {name}")
        require(digest(job/"words"/(name+".tsv")) == record["words_sha256"] and
                digest(job/"words"/(name+".stderr")) == record["stderr_sha256"], f"changed OCR for {name}")
        raster(printed,row)


def replay(job, printed, pages, settings):
    source = Path(settings["recorded"])
    require(digest(source/"model.tsv")==settings["receipt"], "wrong replay receipt")
    for name in ("model.tsv","settings.tsv","engine.txt"):
        shutil.copyfile(source/name,job/name)
    for page in pages:
        for suffix in (".tsv",".stderr"):
            name = page["page"]+suffix
            shutil.copyfile(source/"words"/name,job/"words"/name)
    require(digest(job/"model.tsv")==settings["receipt"], "receipt changed while copying")
    verify(job, printed, pages)
    print(digest(job/"model.tsv"))


ZONES = {r["page"]: r for r in table(ROOT/"zones.tsv")}


def paragraphs(words, review, page, vocabulary, joins):
    zone = ZONES.get(page)
    referenced = False
    groups = {}
    for word in table(words):
        if word["level"] != "5" or not word["text"].strip():
            continue
        if zone:
            center = int(word["top"]) + int(word["height"])//2
            if center >= int(zone["top"]) and not referenced:
                groups[("figure","-")] = {1:["["+zone["label"]+"]"]}
                referenced = True
            if int(zone["top"]) <= center < int(zone["bottom"]):
                continue
        key = word["block_num"], word["par_num"], referenced
        groups.setdefault(key,{}).setdefault(word["line_num"],[]).append(word["text"])
        if float(word["conf"]) < 70:
            print(page, *(word[k] for k in ("left","top","width","height","conf","text")),
                  file=review,sep="\t")
    if zone and not referenced:
        groups[("figure","-")] = {1:["["+zone["label"]+"]"]}
    for group in groups.values():
        # Only join when the same book attests the unbroken form twice
        # and never attests it as a single hyphenated token.
        result = ""
        for line in group.values():
            if result.endswith("-"):
                left = re.search(r"([A-Za-z]+)-$", result)
                right = re.match(r"[a-z]+", line[0])
                if left and right:
                    broken = (left[1]+"-"+right[0]).lower()
                    whole = broken.replace("-","")
                    if vocabulary[whole] >= 2 and not vocabulary[broken]:
                        print(page, broken, whole, vocabulary[whole], sep="\t",file=joins)
                        result = result[:-1]
            elif result:
                result += " "
            result += " ".join(line)
        yield result


def reflow(job, printed, pages):
    verify(job, printed, pages)
    book = next(r["value"] for r in table(printed/"job.tsv") if r["key"]=="edition")
    edition = EDITIONS.get(book)
    title = edition["title"] if edition else "Cremona and Thompson"
    lines = ['<!DOCTYPE html>', '<html xmlns="http://www.w3.org/1999/xhtml" lang="en">',
             '<head><meta charset="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/>',
             f'<title>{title} · OCR draft</title>',
             '<style>body{margin:2em auto;padding:0 5%;max-width:38em;font:1.2em/1.5 Georgia,serif;color:#252722;background:#fffef7}h1,h2,header{font-family:system-ui,sans-serif}h2{font-size:.85em;border-top:1px solid #a29170;padding-top:1em;margin-top:3em}a{color:#146369}p{overflow-wrap:anywhere}</style></head>',
             f'<body><header><h1>{title}</h1>Uncorrected OCR. Check dimensions, formulas and drawings against the linked scan.</header>',
             f'<article id="{book}">']
    vocabulary = Counter()
    for index, page_row in enumerate(pages, 1):
        for w in table(job/"words"/(page_row["page"]+".tsv")):
            if w["level"] == "5" and float(w["conf"]) >= 85:
                vocabulary[w["text"].strip(".,:;!?()").lower()] += 1
    if book == "ludy":
        landmarks = {"ludy-0015":"Indicators", "ludy-0105":"Valve gears", "ludy-0121":"Zeuner diagram"}
        links = [f'<a href="#ludy-{i}">{landmarks[r["page"]]}</a>' for i,r in enumerate(pages,1) if r["page"] in landmarks]
        if links:
            lines.insert(-1,'<nav>'+' · '.join(links)+'</nav>')
    with (job/"review.tsv").open("x") as review, (job/"joins.tsv").open("x") as joins:
        print("page\tbroken\tjoined\tevidence_count", file=joins)
        print("page\tleft\ttop\twidth\theight\tconfidence\tword",file=review)
        for number,row in enumerate(pages,1):
            page = row["page"]
            lines.append(f'<section id="{book}-{number}">')
            label = f"Scan {int(page.split('-')[-1])}" if edition else page
            lines.append(f'<h2><a href="{book}.pdf#page={number}">{label}</a></h2>')
            text = list(paragraphs(job/"words"/(page+".tsv"),review,page,vocabulary,joins))
            for p in text or ["[No text recognized. See the scan.]"]:
                lines.append(f'<p>{escape(p)}</p>')
            lines.append('</section>')
    lines.append('</article></body></html>')
    data = ("\n".join(lines)+"\n").encode()
    require(len(data) <= 4*1024*1024, "exceeds reader source limit")
    (job/(book+".xhtml")).write_bytes(data)
    if edition:
        # External schema and Git blob identity used by SMS Book Reader.
        blob = hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()
        (job/"books").mkdir()
        (job/"books"/f"{book}-{blob}.txt").write_bytes(data)
        catalog = [dict(id=book,title=title,author=edition["author"],aliases=[],
                        opening_label=book.title()+" (OCR draft)",format="se-story",start_after=book,
                        source_git_blob_sha1=blob,source_url=f"http://127.0.0.1:8000/{book}.xhtml",
                        source_page="https://archive.org/details/"+edition["archive"])]
        (job/"books.json").write_text(json.dumps(catalog,indent=2)+"\n")
    with (job/"reading.sha256").open("x") as out:
        for path in sorted(job.iterdir()):
            if path.is_file() and path.name not in ("reading.sha256","job.tsv"):
                print(digest(path),path.name,sep="  ",file=out)
        print(digest(ROOT/"zones.tsv"),"zones.tsv",sep="  ",file=out)
        print(digest(Path(__file__)),"reading.py",sep="  ",file=out)
    print((job/"reading.sha256").read_text())


if __name__ == "__main__":
    operation, destination, directory = sys.argv[1:]
    job = Path(destination)
    settings = {r["key"]:r["value"] for r in table(job/"job.tsv")}
    printed = Path(settings["printed"])
    require((printed/"print.sha256").is_file(), "incomplete print job")
    for name in ("pages.tsv","source.tsv","job.tsv"):
        require(f"{digest(printed/name)}  {name}" in (printed/"print.sha256").read_text().splitlines(),
                f"changed print receipt: {name}")
    pages = table(printed/"pages.tsv")
    require([p["page"] for p in pages] == [p["page"] for p in table(printed/"source.tsv")],
            "changed page order")
    if operation == "reflow":
        reflow(job, printed, pages)
    else:
        (job/"words").mkdir()
        if operation == "infer":
            recognize(job,Path(directory),printed,pages,settings)
        elif operation == "replay":
            replay(job,printed,pages,settings)
        else:
            raise ValueError(operation)
