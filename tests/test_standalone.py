import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

from benchmarks.later import evaluate
from benchmarks.hidden_shift import diagnostic
from sovia_ml.__main__ import run
from standalone import build


class Independent(TestCase):
    def test_isolated_artifact(self):
        with TemporaryDirectory() as d:
            app = Path(d)/"offline.pyz"
            build(app)
            with self.assertRaises(FileExistsError):
                build(app)
            with ZipFile(app) as archive:
                self.assertFalse(any("bridge" in s or "server" in s for s in archive.namelist()))
            root = Path(__file__).resolve().parents[1]/"examples"
            for path in (root/"ops/nebius.json",root/"ops/boa.json",root/"ops/review.json",root/"twin.json"):
                data = path.read_bytes()
                out = subprocess.run([sys.executable,"-I","-S",str(app),"-"],cwd=d,
                                     input=data,capture_output=True,check=True)
                self.assertEqual(json.loads(out.stdout),run(data)[1])

    def test_periods(self):
        for seed,n in [(4211,0),(4212,60)]:
            row = evaluate(seed)
            self.assertEqual(row["evaluated"]+row["pending"],300)
            self.assertEqual(row["shifted"],n)
            self.assertEqual(row["recovered"],n)
            self.assertIsNone(row["net_benefit_currency"])
            self.assertEqual(row["deployment"],"hold")
            self.assertEqual(row["independent_review"],"NOT_RUN")

    def test_hidden_change(self):
        row = diagnostic()
        self.assertEqual(row["fallback"],0)
        self.assertGreater(row["delayed"]["under_by_over_5"],row["original"]["under_by_over_5"])
