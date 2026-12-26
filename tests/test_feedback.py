from dataclasses import replace
from unittest import TestCase
from benchmarks.feedback import events, change, BOUNDARY, END
from sovia_ml import Invalid
from sovia_ml.feedback import monitor, interval, DAY


class DelayedObservations(TestCase):
    def setUp(self):
        self.events = events(6155)

    def score(self, points):
        return monitor(points,BOUNDARY,END)

    def test_hidden_change_and_recovery(self):
        healthy = self.score(self.events)
        self.assertEqual(healthy["status"], "no_alert")
        altered = change(self.events,"delay")
        report = self.score(altered)
        self.assertEqual(report["status"], "review")
        self.assertIn("higher_error",report["reasons"])
        self.assertIn("more_underestimates",report["reasons"])
        self.assertGreater(report["mae_interval"][0],0)
        self.assertEqual(report["deployment"],"hold")
        self.assertEqual(healthy,self.score(list(reversed(self.events))))
        self.assertNotIn("demo",str(report))

    def test_right_censoring(self):
        points = self.events.copy()
        for i in (60,170):
            cut = BOUNDARY if i==60 else END
            points[i] = replace(points[i],actual=0,available=cut)
        first = self.score(points)
        for i in (60,170):
            points[i] = replace(points[i],actual=99999)
        self.assertEqual(first,self.score(points))
        for i in (60,170):
            points[i] = replace(points[i],actual=None,available=None)
        self.assertEqual(first,self.score(points))
        self.assertEqual(first["recent"]["immature"],23)
        self.assertEqual(first["recent"]["to_at"],END-DAY)

    def test_sparse_and_missing(self):
        self.assertEqual(self.score([])["status"],"insufficient")
        r = self.score(change(self.events,"missing"))
        self.assertEqual(r["status"],"incomplete")
        self.assertIsNone(r["delta_mae"])
        self.assertGreater(r["recent"]["pending"],12)
        clean = [replace(p,available=p.at,actual=20) for p in self.events]
        for i in range(140,152):
            clean[i] = replace(clean[i],available=None,actual=None)
        self.assertEqual(self.score(clean)["status"],"no_alert")
        clean[152] = replace(clean[152],actual=None,available=None)
        self.assertEqual(self.score(clean)["status"],"incomplete")

    def test_guards(self):
        p = self.events[0]
        with self.assertRaises(Invalid):
            self.score(self.events+[p])
        with self.assertRaises(Invalid):
            self.score(self.events[1:]+[replace(p,scope=("other",*p.scope[1:]))])
        for edit in (dict(actual=float("nan"),available=p.at),dict(estimate=True),
                     dict(actual=0,available=None),dict(key="private text"),
                     dict(available=p.at-1),dict(estimate=3,fallback=True)):
            with self.assertRaises(Invalid):
                replace(p,**edit)
        self.assertEqual(interval([1]*47,[2]*59),[-1,-1])
        self.assertEqual(interval([1]*61),[1,1])
