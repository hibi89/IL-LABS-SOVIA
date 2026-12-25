from unittest import TestCase
from examples.client import preview
from sovia_ml import analyze
from tests.test_engine import example


class PreviewTests(TestCase):
    def test_revision_changed_during_request(self):
        payload = example("cognizant")
        current = payload.copy()

        def late(req):
            current["revision"] += 1
            return analyze(req)

        self.assertEqual(preview(payload, lambda: current, late), {"state": "stale"})

    def test_no_estimate_on_failure(self):
        payload = example("twin")

        def down(req):
            raise TimeoutError

        for transport in (down, lambda _: {}, lambda _: None):
            self.assertEqual(preview(payload, lambda: payload, transport), {"state": "unavailable"})
        payload["data"]["history"] = []
        self.assertEqual(preview(payload, lambda: payload, analyze), {"state": "insufficient_history"})

    def test_current(self):
        payload = example("cognizant")
        self.assertEqual(preview(payload, lambda: payload, analyze), {"state": "estimated", "forecast": 120})
