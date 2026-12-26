from copy import deepcopy
import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from benchmarks.cohort import example
from ml_bridge.audit import audit


class FeedbackReader(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen=example()

    def setUp(self):
        self.data=deepcopy(self.frozen)

    def test_read_only(self):
        output=audit(self.data)
        self.assertEqual(output["status"],"review")
        self.assertEqual(output["verification"],"unknown")
        self.assertEqual(output["deployment"],"hold")
        self.assertAlmostEqual(output["feedback"]["delta_mae"],8)
        self.assertEqual(self.data,self.frozen)
        self.assertNotIn("demo",json.dumps(output))
        self.assertNotIn("example",json.dumps(output))
        for r in self.data["confirmed"]:
            r["minutes"]=14
        self.assertEqual(audit(self.data)["status"],"no_alert")

    def test_pending_without_false_normal(self):
        self.data["confirmed"]=[]
        out=audit(self.data)
        self.assertIn(out["status"],("review","incomplete"))
        self.assertIsNone(out["feedback"]["recent"]["mae"])
        self.assertEqual(out["feedback"]["recent"]["pending"],60)

    def test_selective_loss_is_not_a_clean_delivery_record(self):
        # Perfectly matched synthetic outcomes for the records that arrived.
        # Eight missing in the slowest mature quarter are easy to miss overall.
        for i,(item,truth) in enumerate(zip(self.data["deliveries"],self.data["confirmed"])):
            item["prediction"]["estimate"]=truth["minutes"]=i+1
        self.assertEqual(audit(self.data)["status"],"no_alert")
        for truth in self.data["confirmed"][185:193]:
            truth["available_at"]=self.data["as_of"]
        result=audit(self.data)
        self.assertEqual(result["feedback"]["status"],"no_alert")
        self.assertEqual(result["safeguards"]["reasons"],["selective_missing"])
        self.assertEqual(result["status"],"review")
        self.assertEqual(result["verification"],"unknown")
        self.assertEqual(result["deployment"],"hold")
        for truth in self.data["confirmed"][185:193]:
            truth["minutes"]+=70
        self.assertEqual(result,audit(self.data))

    def test_duplicate_and_conflict(self):
        copy=deepcopy(self.data["deliveries"][0])
        copy["received_at"]+=900
        self.data["deliveries"].insert(0,copy)
        self.assertEqual(audit(self.data)["duplicates"],1)
        copy["prediction"]["estimate"]=0
        with self.assertRaises(ValueError):
            audit(self.data)

    def test_ineligible_arrivals(self):
        for delta in (300,900):
            data=deepcopy(self.data)
            delivery=data["deliveries"][0]
            delivery["received_at"]=delivery["prediction"]["observed_at"]+delta
            self.assertEqual(audit(data)["late"],1)
        self.data["deliveries"].pop()
        result=audit(self.data)
        self.assertEqual(result["status"],"unknown")
        self.assertNotIn("feedback",result)

    def test_scope_ledger(self):
        for k in ("tenant_alias","policy_version","source_kind","build_ref","model_version","schema_version"):
            data=deepcopy(self.data)
            data["deliveries"][0]["prediction"][k]="other"
            with self.assertRaises(ValueError):
                audit(data)
        self.data["confirmed"].append(self.data["confirmed"][0])
        with self.assertRaises(ValueError):
            audit(self.data)

    def test_cutoff(self):
        for i,cut in [(65,"boundary"),(188,"as_of")]:
            self.data["confirmed"][i]["available_at"]=self.data[cut]
        expected=audit(self.data)
        for i in (65,188):
            self.data["confirmed"][i]["minutes"]=9999
        self.assertEqual(expected,audit(self.data))

    def test_cli(self):
        with TemporaryDirectory() as folder:
            path=Path(folder)/"audit.json"
            def replay():
                path.write_text(json.dumps(self.data),encoding="utf8")
                return run([sys.executable,"-m","ml_bridge","audit",str(path)],
                           capture_output=True,timeout=20)
            good=replay()
            self.assertEqual(json.loads(good.stdout),audit(self.data))
            self.assertEqual(good.returncode,0)
            self.data["expected"][0]["private"]="test-private"
            error=replay()
            self.assertEqual(error.returncode,2)
            self.assertNotIn("private",str(error.stdout))
            self.assertEqual(json.loads(error.stdout)["status"],"quarantined")
