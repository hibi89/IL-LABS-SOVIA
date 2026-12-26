from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
from unittest import TestCase
from sovia_ml import Invalid
from sovia_ml.studio import session
from sovia_ml.practice import example, END


class Aggregate(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report,cls.m=session(example(),END)

    def setUp(self):
        self.one=dict(kind="k001",lines=15,exceptions=2,quantity=30)
        self.two=dict(kind="k002",lines=16,exceptions=3,quantity=70)

    def test_all_or_none(self):
        r=self.m.batch([self.one,self.two])
        self.assertEqual(r["status"],"preview")
        self.assertAlmostEqual(r["total"],sum(self.m.estimate(**o)["total"] for o in [self.one,self.two]))
        self.assertEqual(r["quantity"],100)
        self.two["lines"]=9875
        v=self.m.batch([self.one,self.two])
        self.assertIsNone(v["total"])
        self.assertIsNone(v["baseline_total"])
        self.assertEqual(v["blocked"],{"2":"outside_type_range"})

    def test_invalid_requests(self):
        for bad in [[],[self.one]*101,[self.one]*40,[dict(self.one,quantity=False)],
                    [dict(self.one,personal="x")],[dict(self.one,kind="__proto__")]]:
            with self.assertRaises(Invalid):
                self.m.batch(bad)

    def test_cli(self):
        with TemporaryDirectory() as d:
            file=Path(d)/"plans.json"
            file.write_text(json.dumps([self.one,self.two]))
            cmd=[sys.executable,"-m","sovia_ml.review_cli","--example","linear","--batch",str(file)]
            p=subprocess.run(cmd,capture_output=True,check=True)
            self.assertEqual(json.loads(p.stdout)["scenario"],self.m.batch([self.one,self.two]))
            file.write_text('[{"kind":"k001","kind":"k002"}]')
            p=subprocess.run(cmd,capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertEqual(json.loads(p.stdout)["deployment"],"hold")
