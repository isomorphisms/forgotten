"""Run the real controller, model and print stages against the pinned cache."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as XML

from verify_print import verify

ROOT = Path(__file__).resolve().parents[1]


def run(cache, *args, failure=None):
    command = [sys.executable, ROOT/"book.py", "--cache", cache, *args]
    result = subprocess.run(command,capture_output=True,text=True)
    if failure:
        assert result.returncode != 0 and failure in result.stderr, (result.stdout,result.stderr)
        return
    assert result.returncode == 0, (result.stdout,result.stderr)
    receipt, = Path(args[2]).glob("runs/*/receipt.json")
    report = json.loads(receipt.read_bytes())
    assert report["status"]=="PASS" and not report["qualified_operation"]


def test(cache, root):
    printed = root/"print"
    second = root/"again"
    for job in (printed,second):
        run(cache,"print","ludy",job,"--leaves","15,121")
        verify(job)
    for file in ("source.tsv","pages.tsv","ludy.pdf"):
        assert (printed/file).read_bytes()==(second/file).read_bytes()
    for model, source in (("fast","original"), ("best","restored")):
        output = root/model
        run(cache,"read",printed,output,"--input",source,"--model",model)
        text = (output/"ludy.xhtml").read_bytes()
        sections = XML.fromstring(text).findall(".//{*}section")
        assert [s.get("id") for s in sections]==["ludy-1","ludy-2"]
        assert b"Figure 22. See scan 121" in text
        assert b"Zeuner" in text
        catalog, = json.loads((output/"books.json").read_bytes())
        expected = hashlib.sha1(f"blob {len(text)}\0".encode()+text).hexdigest()
        assert expected == catalog["source_git_blob_sha1"]
        assert (output/"books"/f"ludy-{expected}.txt").read_bytes()==text
        runner_cache = root/("runner-"+model)
        runner_cache.mkdir()
        shutil.copyfile(cache/"run-pipeline-legacy.py",runner_cache/"run-pipeline-legacy.py")
        receipt = hashlib.sha256((output/"model.tsv").read_bytes()).hexdigest()
        replay = root/(model+"-replay")
        arguments = ("--recorded",output,"--receipt",receipt)
        run(runner_cache,"read",printed,replay,*arguments)
        for filename in ("ludy.xhtml","joins.tsv","review.tsv","books.json"):
            assert (replay/filename).read_bytes()==(output/filename).read_bytes()
        assert list(runner_cache.iterdir()) == [runner_cache/"run-pipeline-legacy.py"]
        with (output/"words/ludy-0121.tsv").open("ab") as f:
            f.write(b"changed")
        bad = root/(model+"-bad")
        run(runner_cache,"read",printed,bad,*arguments, failure="changed OCR")
        assert not (bad/"ludy.xhtml").exists()
        print(model, source, "recorded replay identical, altered words rejected")
    with (printed/"pixels/ludy-0015.z").open("ab") as f:
        f.write(b"changed")
    run(cache,"read",printed,root/"broken",failure="changed pixels")
    print("altered image rejected")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit("supply a cache directory and run without -O")
    with TemporaryDirectory() as directory:
        test(Path(sys.argv[1]).resolve(),Path(directory))
