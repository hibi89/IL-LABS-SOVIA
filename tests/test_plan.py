from unittest import TestCase

from benchmarks.sentinels import AS_OF, perturb
from sovia_ml import Invalid
from sovia_ml.practice import example, END
from sovia_ml.studio import session, analyze_csv
from sovia_ml.feedback import Point, tail


class Prospective(TestCase):
    def test_uses_only_evaluated_method(self):
        for mode,name in [("linear","lad"),("nonlinear","forest")]:
            r,m = session(example(mode), END)
            p = m.estimate("k001",15,2,19)
            self.assertEqual(p["status"],"preview")
            self.assertEqual(p["method"],name)
            self.assertGreaterEqual(p["support"],5)
            self.assertGreaterEqual(p["calibration"],30)
            self.assertLessEqual(p["single_span"][0],p["estimate"])
            self.assertGreaterEqual(p["single_span"][1],p["estimate"])
            self.assertAlmostEqual(p["total"],19*p["estimate"])
            self.assertEqual(p["single_span"],m.estimate("k001",15,2)["single_span"])
            self.assertTrue(p["advisory_only"])
            self.assertEqual(p["deployment"],"hold")
            self.assertIsNone(m.estimate("k001",0,0)["estimate"])
            self.assertIsNone(m.estimate("k001",15,77)["estimate"])
            self.assertIsNone(m.estimate("new",15,2)["estimate"])
            with self.assertRaises(Invalid):
                m.estimate("k001",True,1)
            with self.assertRaises(Invalid):
                m.estimate("k001",15,2,1001)

    def test_no_approval_or_prediction_after_hold(self):
        for case in ("noise","missing","delay"):
            r,m = session(example(case),END)
            self.assertEqual(r["display"],"hold")
            r.update(display="preview")
            p=m.estimate("k001",15,2,50)
            self.assertIsNone(p["estimate"])
            self.assertEqual(p["reason"],"analysis_hold")
            self.assertIsNone(p["single_span"])
            self.assertIsNone(p["total"])

    def test_recent_events(self):
        for case,why in [("latest_delay","recent_spike"),("kind_missing","type_incomplete"),
                         ("latest_missing","recent_unresolved"),("kind_outside","type_incomplete")]:
            r = analyze_csv(perturb(case,14102),AS_OF)
            self.assertEqual(r["display"],"hold")
            self.assertIn(why,r["safeguards"]["reasons"])
        tied = [Point(("demo","p1","synthetic","review","x"),f"g{i}",100,1,1,1,200)
                for i in range(30)]
        self.assertEqual(len(tail(tied)),30)
