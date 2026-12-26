"""Exercise receipt equality, abstention and metadata using only the isolated artifact."""
import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from benchmarks.receipts import sample
from sovia_ml.practice import END
from standalone import build


class ReceiptArtifact(TestCase):
    def test_offline_preflight_and_plan(self):
        with TemporaryDirectory() as d:
            target=Path(d)
            application=target/"isolated.pyz"
            build(application)
            data,ledger,_=sample(22107,"clean")
            (target/"receipts.csv").write_bytes(ledger)
            (target/"reviews.csv").write_bytes(data)
            command=[sys.executable,"-I","-S",str(application),"review","--csv","reviews.csv",
                     "--receipts","receipts.csv","--as-of",str(END)]
            def invoke(extra,code):
                result=run(command+extra,cwd=d,capture_output=True)
                self.assertEqual(result.returncode,code)
                self.assertFalse(result.stderr)
                for value in (b"r0002",b"demo,p1",b"receipts.csv",b"reviews.csv"):
                    self.assertNotIn(value,result.stdout)
                summary=json.loads(result.stdout)
                self.assertEqual(summary["deployment"],"hold")
                return summary
            check=invoke(["--check"],0)
            self.assertEqual(check["receipts"]["matched"],600)
            self.assertNotIn("chosen",check)
            planned=invoke(["--plan","k001","15","2","6"],0)
            self.assertEqual(planned["scenario"]["quantity"],6)
            self.assertEqual(planned["scenario"]["status"],"preview")
            self.assertEqual(planned["receipts"],check["receipts"])
            data,_,_=sample(22107,"high")
            (target/"reviews.csv").write_bytes(data)
            rejected=invoke(["--plan","k001","15","2","6"],2)
            self.assertEqual(rejected["receipts"]["missing"],18)
            self.assertNotIn("scenario",rejected)
            self.assertNotIn("chosen",rejected)
