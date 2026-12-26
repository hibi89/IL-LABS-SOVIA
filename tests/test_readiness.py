from unittest import TestCase
from sovia_ml import Invalid
from sovia_ml.intake import readiness
from sovia_ml.practice import BEGIN, END, example


class Readiness(TestCase):
    def test_short_upload(self):
        short=b"\n".join(example().splitlines()[:41])
        summary=readiness(short,END)
        self.assertEqual(summary["needed"],200)
        self.assertEqual(summary["rows"],40)
        self.assertEqual(summary["completed"]+summary["pending"],40)
        self.assertEqual(summary["deployment"],"hold")
        self.assertNotIn("estimate",summary)

    def test_before_first_event(self):
        summary=readiness(example(),BEGIN)
        self.assertEqual(summary["completed"],0)
        self.assertEqual(summary["excluded_future"],600)
        with self.assertRaises(Invalid):
            readiness(b"personal,names",BEGIN)
