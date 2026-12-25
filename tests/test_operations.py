import json
from copy import deepcopy
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from benchmarks.fixtures import batch, fixture
from benchmarks.guard import choose
from benchmarks.operations import START, rank, sample, split, evaluate
from sovia_ml import advise, current, review_impact, Invalid
from sovia_ml.__main__ import run
from sovia_ml.server import local_server


class Operations(TestCase):
    def setUp(self):
        self.r = fixture("nebius")

    def test_examples(self):
        for name, request in [("boa",fixture("machine-age")), ("nebius",self.r), ("review",batch())]:
            raw = Path(f"examples/ops/{name}.json").read_bytes()
            self.assertEqual(json.loads(raw), request)
            status, data = run(raw)
            self.assertEqual(status, 200)
            self.assertTrue(data["advisory_only"])
            self.assertEqual(data["deployment"], "hold")
            self.assertEqual(run(raw,"/v1/analyze")[0],422)
            if name != "review":
                self.assertIsNone(data["reason"])
                self.assertGreater(data["candidate"], 0)

    def test_isolation_and_late_outcomes(self):
        r = self.r
        expected = advise(r)
        for k,v in (("org","other"),("policy","next"),("source","observed")):
            r["training"].extend([dict(a, **{k:v},outcome=900,available_at=a["at"]) for a in r["training"][:60]])
        at = r["case"]["at"]
        r["training"].append(dict(r["case"],group="late",at=at-60,available_at=at,outcome=999))
        r["training"].append(dict(r["case"],group="pending",at=at-60,available_at=None,outcome=None))
        r["training"].reverse()
        self.assertEqual(advise(r),expected)
        r["case"]["org"] = "other"
        with self.assertRaises(Invalid):
            advise(r)

    def test_stale(self):
        c = self.r["case"]
        result = advise(self.r)
        self.assertTrue(current(result,c,c["at"]))
        self.assertFalse(current(result,c,c["at"]+900))
        for k,v in [("policy","p2"),("revision",2),("org","x"),("source","observed")]:
            self.assertFalse(current(result,dict(c,**{k:v}),c["at"]))
        self.assertIsNone(advise(dict(self.r,now=c["at"]+900))["baseline"])

    def test_fallback(self):
        r = self.r
        for change, why in [({"lines":None},"missing_feature"), ({"kind":"novel"},"new_kind"),
                            ({"lines":9999},"outside_training_range"), ({"group":"g3"},"seen_group")]:
            out = advise(dict(r,case=dict(r["case"],**change)))
            self.assertEqual(out["reason"],why)
            self.assertIsNone(out["candidate"])
            self.assertIsNotNone(out["baseline"])
        self.assertEqual(advise(dict(r,training=[]))["baseline"],5)
        with patch("sovia_ml.operations.Estimator", side_effect=RuntimeError):
            self.assertEqual(advise(r)["reason"],"fit_failed")
            self.assertEqual(advise(dict(r,enabled=False))["reason"],"disabled")
            self.assertEqual(advise(dict(r,version="old"))["reason"],"version_mismatch")
        with patch("sovia_ml.models.Estimator.score",return_value=float("nan")):
            self.assertEqual(advise(r)["reason"],"model_failure")

    def test_boa(self):
        r = fixture("machine-age")
        r["case"].update(queue=4,remaining_minutes=20)
        for row in r["training"]:
            if row["available_at"] is not None:
                row["outcome"] = 0
        self.assertEqual(advise(r)["baseline"],1)
        self.assertEqual(advise(r)["reason"],"insufficient_classes")
        r["case"]["queue"] = None
        self.assertIsNone(advise(r)["baseline"])

    def test_closed_contract(self):
        for task in ("traceback","twin"):
            with self.assertRaisesRegex(Invalid,"offline_only"):
                advise(fixture(task))
        for change in ({"outcome":0},{"lines":True},{"raw_text":"x"}):
            with self.assertRaises(Invalid):
                advise(dict(self.r,case=dict(self.r["case"],**change)))

    def test_review(self):
        r = batch()
        original = deepcopy(r)
        rows = review_impact(r)["comparisons"]
        self.assertEqual(r,original)
        self.assertEqual([a["reviews"] for a in rows],[1,2,3])
        self.assertEqual([a["delta_minutes"]["fixed5"] for a in rows],[0,5,10])
        self.assertGreater(rows[2]["delta_minutes"]["shadow"],0)
        last = review_impact(dict(r,enabled=False))["comparisons"][-1]
        self.assertEqual(last["minutes"]["by_kind"],last["minutes"]["shadow"])
        self.assertEqual(last["fallback"],{"disabled":3})
        with self.assertRaisesRegex(Invalid,"expired"):
            review_impact(dict(r,now=r["now"]+900))
        r["cases"].append(r["cases"][0])
        with self.assertRaisesRegex(Invalid,"duplicate"):
            review_impact(r)

    def test_loopback(self):
        with local_server(0) as server:
            thread = Thread(target=server.serve_forever,args=(.02,),daemon=True)
            thread.start()
            try:
                for route, data in [("/v2/advise",self.r),("/v2/review",batch())]:
                    conn = HTTPConnection("127.0.0.1",server.server_port,timeout=4)
                    raw = json.dumps(data).encode()
                    conn.request("POST",route,raw,{"Content-Type":"application/json"})
                    response = conn.getresponse()
                    self.assertEqual(response.status,200)
                    self.assertEqual(json.load(response),run(raw)[1])
                    conn.close()
            finally:
                server.shutdown()
                thread.join()

    def test_split(self):
        scope,rows = sample("nebius")
        parts,n = split(rows,scope,*(START+3600*i for i in [300,400,500]))
        self.assertEqual(n,2)
        self.assertEqual(len({r["group"] for p in parts for r in p}),498)

    def test_ranking_and_guard(self):
        items = list(enumerate([{"candidate":v} for v in [.1,None,.9]]))
        self.assertEqual([i for i,_ in rank(items,2)],[2,1])
        self.assertIsNone(choose([(1,1,.1),(0,0,.9)]))
        self.assertIsNone(choose([(1,0,.9)]))

    def test_protocol(self):
        for task,passed in [("nebius",True),("machine-age",False)]:
            result = evaluate(task,76)
            self.assertEqual(result["evaluated"]+result["pending"],100)
            self.assertEqual(result["simulation_pass"],passed)
            self.assertEqual(result["deployment"],"hold")
