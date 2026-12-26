import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from benchmarks.fixtures import fixture
from ml_bridge.export import prediction
from ml_bridge.reader import inspect, load, FIELDS

ROOT = Path(__file__).resolve().parents[1]


class FileExchange(TestCase):
    def setUp(self):
        self.request = fixture("nebius")
        self.expected = load(ROOT/"examples/ops/expected.json")
        self.args = ("event85","replay1","b14125f")
        self.record = prediction(self.request,*self.args)
        self.now = self.request["now"]

    def read(self,*records):
        return inspect(list(records),self.expected,self.now)

    def test_prediction_only(self):
        self.assertEqual(set(self.record),set(FIELDS))
        self.assertEqual(self.read(self.record)["status"],"preview")
        for key in ("training","outcome","group","kind","verdict","mandatory","approval"):
            self.assertNotIn(key,self.record)
        with self.assertRaises(ValueError):
            prediction(fixture("machine-age"),*self.args)

    def test_idempotent_and_conflicting_delivery(self):
        a = self.record
        b = dict(a,estimate=0)
        self.assertEqual(self.read(a,a)["duplicates"],1)
        for order in [(a,b),(b,a),(a,b,a)]:
            self.assertEqual(self.read(*order)["status"],"conflict")
            self.assertIsNone(self.read(*order)["estimate"])

    def test_unsupported_or_mixed(self):
        bad = dict(event_id="other",run_id="other",case_id="other",tenant_alias="other",
                   source_kind="observed",input_version=2,policy_version="p2",build_ref="next",
                   model_version="ops-2",schema_version="verdict/1",target="risk",
                   unit="hours",observed_at=self.now,feature_cutoff=self.now,
                   expires_at=self.now+1000,baseline=True,estimate=float("nan"),
                   abstain_reason="private",extra=1)
        for key,value in bad.items():
            with self.subTest(key=key):
                result = self.read(self.record,dict(self.record,**{key:value}))
                self.assertEqual(result["status"],"quarantined")
                self.assertIsNone(result["estimate"])
                self.assertNotIn("private",str(result))

    def test_missing_late_and_abstained(self):
        self.assertEqual(self.read()["status"],"unknown")
        off = prediction(dict(self.request,enabled=False),*self.args)
        self.assertEqual(self.read(off)["status"],"abstained")
        self.assertIsNone(off["estimate"])
        self.assertIsNotNone(off["baseline"])
        for now in (off["observed_at"]-1,off["expires_at"]):
            out = inspect([self.record],self.expected,now)
            self.assertEqual(out["status"],"stale")
            self.assertIsNone(out["baseline"])
        with self.assertRaises(ValueError):
            prediction(dict(self.request,now=off["expires_at"]),*self.args)

    def test_inverted_preview_never_confirms(self):
        for records in ([],[self.record],[dict(self.record,estimate=0)]):
            out = self.read(*records)
            self.assertTrue(out["advisory_only"])
            self.assertEqual((out["verification"],out["deployment"]),("unknown","hold"))

    def test_cli_and_reader_without_engine(self):
        with TemporaryDirectory() as d:
            dst = Path(d)/"event.json"
            args = [sys.executable,"-m","ml_bridge","emit","examples/ops/nebius.json",*self.args,str(dst)]
            subprocess.run(args,cwd=ROOT,check=True)
            first = dst.read_bytes()
            self.assertEqual(subprocess.run(args,cwd=ROOT,capture_output=True).returncode,2)
            self.assertEqual(dst.read_bytes(),first)
            pkg = Path(d)/"ml_bridge"
            pkg.mkdir()
            for name in ("__init__.py","__main__.py","reader.py"):
                copyfile(ROOT/"ml_bridge"/name,pkg/name)
            args = [sys.executable,"-E","-S","-m","ml_bridge","read",
                    str(ROOT/"examples/ops/expected.json"),str(self.now),str(dst)]
            result = subprocess.run(args,cwd=d,capture_output=True,check=True)
            self.assertEqual(json.loads(result.stdout),self.read(self.record))
            dup = Path(d)/"dup.json"
            dup.write_text('{"estimate":1,"estimate":2}')
            self.assertEqual(subprocess.run(args+[str(dup)],cwd=d,capture_output=True).returncode,2)
