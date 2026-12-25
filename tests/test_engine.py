import json
import random
import subprocess
import sys
import unittest
from pathlib import Path
from threading import Thread
from http.client import HTTPConnection

from sovia_ml import analyze, Invalid
from sovia_ml.__main__ import run
from sovia_ml.adapters import distinct
from sovia_ml.core import choose, predict, lag_knn
from sovia_ml.server import local_server

ROOT = Path(__file__).resolve().parents[1]


def example(profile):
    return json.loads((ROOT / "examples" / (profile + ".json")).read_bytes())


class Contract(unittest.TestCase):
    def test_all_seven(self):
        for name in ("cognizant", "nebius", "twilio", "machine-age", "arbitrum", "traceback", "twin"):
            with self.subTest(name=name):
                inp = example(name)
                snap = json.dumps(inp)
                out = analyze(inp)
                self.assertEqual(snap, json.dumps(inp))
                self.assertEqual(out, analyze(inp))
                self.assertTrue(out["advisory_only"])
                self.assertEqual(out["case_id"], inp["case_id"])
                self.assertEqual(out["revision"], inp["revision"])
                self.assertEqual(out["outlook"]["status"], "estimated")
                self.assertFalse(out["outlook"]["challenger"]["applied"])
                self.assertFalse({"approve", "execute", "retry"} & out.keys())
                self.assertEqual(out, run(snap.encode())[1])

    def test_supply(self):
        x = analyze(example("cognizant"))
        self.assertEqual(x["known_distinct"], dict(base=76, **{"voice-only": 76}, overlap=96, replacement=100))
        self.assertEqual(x["missing_c"], ["voice-only"])
        self.assertEqual(x["evidence_gap"]["base"], 24)
        self.assertEqual(x["outlook"]["forecast"], 120)
        self.assertEqual([s["point_gap"] for s in x["outlook"]["scenarios"]], [44,44,24,20])

    def test_intervals_against_enumeration(self):
        r = random.Random(17)
        for _ in range(500):
            spans = [sorted(r.sample(range(1,101), 2)) for _ in range(3)]
            self.assertEqual(distinct(spans), len({n for a,b in spans for n in range(a,b+1)}))
        self.assertEqual(distinct([[1, 10**9], [1, 1]]), 10**9)

    def test_policy(self):
        x = analyze(example("nebius"))
        self.assertEqual([p["reviews"] for p in x["replay"]], [1,2,3])
        self.assertEqual([p["delta_minutes"] for p in x["replay"]], [0,5,10])
        self.assertEqual(x["pending"], ["P5"])
        self.assertEqual(x["replay"][2]["matched"], ["P2", "P3", "P4"])
        self.assertEqual(len(x["outlook"]["scenarios"]), 1)

    def test_short_history_preserves_facts(self):
        req = example("cognizant")
        for weeks in (0, 1, 27, 28):
            req["data"]["history"] = example("cognizant")["data"]["history"][36-weeks:]
            result = analyze(req)
            self.assertEqual(result["known_distinct"]["base"], 76)
            self.assertEqual("forecast" in result["outlook"], weeks == 28)

    def test_reject_malformed_inputs(self):
        for key, value in (("profile","bad"), ("case_id","secret example"), ("schema","v2"),
                           ("revision",True), ("target_week","2026-12-20"), ("data",None)):
            r = example("twin")
            r[key] = value
            with self.assertRaises(Invalid):
                analyze(r)
        for val in (True, -1, 2.5, None, "0", 10**12):
            r = example("twin")
            r["data"]["history"][-1]["value"] = val
            with self.assertRaises(Invalid):
                analyze(r)
        for week in ("2026-12-21", "2026-12-07", "2026-12-12", "2026-02-30"):
            r = example("twin")
            r["data"]["history"][-1]["week"] = week
            with self.assertRaises(Invalid):
                analyze(r)

    def test_duplicate_and_bad_evidence(self):
        r = example("nebius")
        r["data"]["purchases"][-1]["id"] = "P1"
        with self.assertRaises(Invalid):
            analyze(r)
        for where, value in (("A", None), ("B", [10, 3]), ("A", [0, 3])):
            r = example("cognizant")
            r["data"]["base"][where] = value
            with self.assertRaises(Invalid):
                analyze(r)
        r = example("cognizant")
        r["data"]["alternatives"][0]["id"] = "base"
        with self.assertRaises(Invalid):
            analyze(r)

    def test_no_early_access_to_calibration(self):
        y = [7,20,15,2] * 10
        self.assertEqual(choose(y), choose(y[:-8]+[999]*8))
        self.assertEqual(lag_knn([9]*20), 9)
        self.assertEqual(choose([9]*30)[0], "mean4")
        self.assertEqual(choose(y)[0], "lag4")
        self.assertTrue(analyze(example("traceback"))["outlook"]["anomaly"]["flag"])

    def test_risk_monotonic(self):
        o = predict([9]*28, {"lower": 8, "match": 9, "extra": 10})
        self.assertEqual([x["exceedances"] for x in o["scenarios"]], [8,0,0])
        self.assertEqual(o["residuals"], [0]*8)
        self.assertFalse(o["anomaly"]["flag"])

    def test_cli(self):
        for raw, status in [(b'{"x":1,"x":2}',422), (b"[",400), (b"x"*65537,413),
                            (b'{"personal":"private-sample"}',422)]:
            code, err = run(raw)
            self.assertEqual(code,status)
            self.assertNotIn("private-sample", str(err))
        for data, code in [(b"{}",2), (json.dumps(example("twin")).encode(),0)]:
            p = subprocess.run([sys.executable,"-m","sovia_ml","-"], cwd=ROOT,
                               input=data,capture_output=True,timeout=10)
            self.assertEqual(p.returncode,code)
            self.assertEqual(json.loads(p.stdout),run(data)[1])

    def test_loopback(self):
        with local_server(0) as server:
            t = Thread(target=server.serve_forever, kwargs={"poll_interval":0.02}, daemon=True)
            t.start()
            try:
                for name in ("cognizant","nebius","machine-age","twilio","arbitrum","traceback","twin"):
                    req = example(name)
                    code, body = self.post(server, json.dumps(req))
                    self.assertEqual(code,200)
                    self.assertEqual(body,analyze(req))
                self.assertEqual(self.post(server, "{}", Origin="https://example.org")[0],403)
                self.assertEqual(self.post(server, "{}")[0],422)
                self.assertEqual(self.post(server, "bad")[0],400)
                self.assertEqual(self.post(server, "0"*65537)[0],413)
            finally:
                server.shutdown()
                t.join(2)

    def post(self, server, text, **headers):
        conn = HTTPConnection(*server.server_address,timeout=5)
        try:
            conn.request("POST", "/v1/analyze", body=text.encode(),
                         headers={"Content-Type":"application/json", **headers})
            resp = conn.getresponse()
            return resp.status, json.loads(resp.read())
        finally:
            conn.close()

