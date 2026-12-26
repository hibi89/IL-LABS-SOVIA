"""A contrast for one built-in practice example cannot replace the standard result."""
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from sovia_ml import Invalid
from sovia_ml.practice import END
from sovia_ml.review_cli import main
from sovia_ml.studio import session
from sovia_ml.support import SelectionEvidence, practice_case


class AdditionalPractice(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=practice_case()
        cls.report,cls.planner=session(cls.data,END)
        cls.items=json.loads((Path(__file__).resolve().parents[1]/"examples/workload/sparse.json").read_bytes())

    def setUp(self):
        self.trial=SelectionEvidence(self.report,self.planner,self.data)

    def test_normal_result_stays_abstained(self):
        before=deepcopy(self.report)
        inputs=deepcopy(self.items)
        blocked=self.planner.batch(inputs)
        self.assertIsNone(blocked["total"])
        self.assertEqual(blocked["blocked"],{"2":"sparse_combination"})
        trial=self.trial.compare(inputs)
        self.assertEqual(trial["status"],"example_only")
        self.assertAlmostEqual(trial["simulated_minutes"],1051.5355)
        self.assertEqual(trial["type_reference_minutes"],1460)
        self.assertEqual(trial["extra_if_eight_minutes_later"],160)
        self.assertEqual(trial["affected"],20)
        self.assertEqual(trial["details"][0]["train"],4)
        self.assertEqual(trial["details"][0]["selection"],4)
        self.assertEqual(self.planner.batch(inputs),blocked)
        self.assertEqual(self.items,inputs)
        self.assertEqual(self.report,before)
        self.assertNotIn("research_comparison",self.report)

    def test_every_row_required(self):
        for change in [dict(lines=99),dict(kind="k999"),dict(exceptions=40)]:
            items=self.items+[dict(self.items[0],**change)]
            self.assertIsNone(self.trial.compare(items))
        self.assertIsNone(self.trial.compare(self.items[:1]))
        self.assertEqual(self.trial.compare(self.items[1:])["simulated_minutes"],76.9763)
        with self.assertRaises(Invalid):
            self.trial.compare([dict(self.items[0],quantity=1001)])

    def test_insufficient_or_harmful_selection_cannot_unlock_a_prediction(self):
        for rows in ([],[(1,0,1,10)],[(1,0,6,7)]*3,[(1,0,1,.4)]*8,[(12,0,1,3)]*8):
            self.trial.neighbors["k002"]=rows
            self.assertIsNone(self.trial.compare(self.items))

    def test_observed_sources_out_of_scope(self):
        for source in ["observed","unspecified"]:
            with self.assertRaisesRegex(Invalid,"practice_only"):
                SelectionEvidence(dict(self.report,source=source),self.planner,self.data)

    def test_cli_requires_built_in_selector(self):
        for option in ("--example","--csv"):
            with patch("sys.stdout",new_callable=StringIO) as out:
                with patch("sys.stdin") as reader:
                    reader.buffer.read.return_value=self.data
                    code=main([option,"sparse" if option=="--example" else "-","--as-of",str(END),
                               "--plan","k002","1","0","20"])
                    record=json.loads(out.getvalue())
            self.assertEqual(code,0)
            self.assertEqual(record["scenario"]["status"],"abstained")
            self.assertIsNone(record["scenario"]["total"])
            self.assertEqual("research_comparison" in record,option=="--example")

    def test_frozen_counts(self):
        v=json.loads((Path(__file__).resolve().parents[1]/"docs/ML-SUPPORT-RESULTS.json").read_bytes())
        self.assertEqual(v["held"],{"noise":0,"missing":0,"delay":0})
        for mode in ("linear","nonlinear"):
            item=v[mode]
            self.assertEqual(item["n"],160)
            self.assertTrue(all(item["gates"].values()))
            self.assertEqual(item["changed"]["after"],item["changed"]["before"])
            self.assertGreater(item["grid"]["shifted_under"],.95)
