"""No network, models, or book downloads required for these checks."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from book import acquire, table


def filter_page(pgm, *options, success=True):
    result = subprocess.run([ROOT/"build/restore", *options], input=pgm, capture_output=True)
    if (result.returncode == 0) != success:
        raise AssertionError(result.stderr)
    return result.stdout, result.stderr.decode().splitlines()


def page(rows):
    return f"P5\n{len(rows[0])} {len(rows)}\n255\n".encode()+b"".join(map(bytes,rows))


class Print(unittest.TestCase):
    def test_ruler_and_punctuation(self):
        # Single-pixel hairlines, two dashes, a decimal, a prime, a solid fill.
        rows = [[178+x//16 for x in range(480)] for _ in range(480)]
        for i in range(10,470):
            rows[210][i] = 45
            rows[i][i] = min(85,rows[i][i])
        for i in (110,140):
            rows[20][i:i+15] = [110]*15
        rows[22][100] = rows[18][103] = rows[17][104] = 25
        for row in rows[250:450]:
            row[10:210] = [0]*200
        output, status = filter_page(page(rows))
        self.assertEqual(status[0].split("\t")[3], "kept")
        pixels = output.split(b"\n",3)[3]
        self.assertEqual(len(pixels),480*480)
        self.assertTrue(all(pixels[i*480+i] < 150 for i in range(10,470)))
        self.assertTrue(all(pixels[210*480+i] < 90 for i in range(10,470)))
        self.assertEqual(pixels[20*480+130],255)
        for y,x in [(20,111),(20,150),(22,100),(18,103),(17,104)]:
            self.assertLess(pixels[480*y+x],200)
        self.assertEqual(pixels[350*480+95],0)
        self.assertEqual(pixels[0],255)

    def test_both_slopes_preserve_corners(self):
        for sign in (-1,1):
            rows = [[192]*900 for _ in range(1000)]
            for y in range(25,976,25):
                for x in range(40,860):
                    if x%16<10:
                        v = y+sign*((x-450)//40)
                        for k in range(6):
                            rows[v+k][x]=15
            for y in (0,994):
                for line in rows[y:y+6]:
                    line[:6]=line[-6:]=[0]*6
            output, log = filter_page(page(rows))
            self.assertAlmostEqual(float(log[0].split("\t")[2]),-1.43*sign,delta=0.18)
            _, size, _, pixels = output.split(b"\n",3)
            w, h = map(int,size.split())
            self.assertGreater(w,900)
            self.assertGreater(h,1000)
            for y in (0,h-35):
                for x in (0,w-35):
                    self.assertGreater(sum(pixels[j*w+i] < 40 for j in range(y,y+35)
                                           for i in range(x,x+35)), 15)
            # Independent residual slope check at two ends of the middle line.
            centers = []
            for x in (100,w-100):
                ink = [y for y in range(h//2-8,h//2+10)
                       if min(pixels[y*w+x:y*w+x+16]) < 90]
                self.assertTrue(ink)
                centers.append(sum(ink)/len(ink))
            self.assertLess(abs(centers[0]-centers[1]),3)

    def test_reviewed_rectangle(self):
        rows = [[190]*40 for _ in range(40)]
        rows[10][10] = rows[11][10] = rows[20][20] = 0
        original = page(rows)
        corrected, log = filter_page(original, "--spot", "5,5,10,10")
        self.assertEqual(log[1],"2")
        self.assertEqual(corrected.split(b"\n",3)[3][20*40+20],0)
        for box in ("10,10,5,5","25,25,10,10","30,30,15,15","0,0,6,6junk"):
            filter_page(original,"--spot",box,success=False)

    def test_invalid_and_blank(self):
        blank = page([[255]*32]*32)
        dark = page([[31]*32]*32)
        self.assertEqual(filter_page(blank)[0],blank)
        self.assertEqual(filter_page(dark)[0],dark)
        for invalid in (blank[:-1], blank+b"x", b"P5\n99999 99999\n255\n",
                        b"P5\n1 1\n65535\n0",b"P5\n1 1\n25\n0"):
            filter_page(invalid,success=False)

    def test_reject_changed_input_and_bad_page_lists(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for entry in table(ROOT/"sources.tsv"):
                path = root/entry["file"]
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b"bad")
                with self.assertRaises(ValueError):
                    acquire(root,entry["file"])
            for leaves in ("0","225","2,1","3,3","2-1","1-999999999"):
                command = [sys.executable,ROOT/"book.py","print","ludy",root/"out","--leaves",leaves]
                self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
                self.assertFalse((root/"out").exists())


if __name__ == "__main__":
    unittest.main()
