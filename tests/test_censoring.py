from dataclasses import replace
from unittest import TestCase
from benchmarks.censoring import sample
from sovia_ml.feedback import Point, selective_missing
from sovia_ml.practice import END
from sovia_ml.studio import analyze_csv


class SelectiveLoss(TestCase):
    def test_observable_boundary(self):
        uniform,a=sample(20100,"uniform")
        hidden,b=sample(20100,"unpredictable")
        self.assertEqual(uniform,hidden)
        self.assertNotEqual(a,b)
        self.assertEqual(analyze_csv(uniform,END),analyze_csv(hidden,END))

    def test_extremes(self):
        for mode,tail in [("hidden_low","low"),("hidden_high","high")]:
            raw,_=sample(20100,mode)
            r=analyze_csv(raw,END)
            self.assertIn("selective_missing",r["issues"])
            self.assertEqual(r["display"],"hold")
            g=r["safeguards"]["selection"]["groups"]
            self.assertIn(tail,[v["tail"] for v in g if v["flag"]])

    def test_no_signal_if_all_scores_equal(self):
        rows=[Point(("local","v","synthetic","job","m"),str(i),END-200000,20,20,
                    20 if i>20 else None,END-100000 if i>20 else None)
              for i in range(120)]
        same=selective_missing(rows,END)
        self.assertFalse(same["flag"])
        self.assertFalse(same["groups"])
        self.assertTrue(selective_missing([replace(r,estimate=i) for i,r in enumerate(rows)],END)["flag"])
        self.assertFalse(selective_missing([replace(r,estimate=i) for i,r in enumerate(rows)],END-150000)["flag"])
