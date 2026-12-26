import csv
import io
from unittest import TestCase
from unittest.mock import patch
from sovia_ml import Invalid
from sovia_ml.intake import csv_rows,timestamp,KOREAN,LIMIT
from sovia_ml.practice import example,END,BEGIN
from sovia_ml.studio import analyze_csv,partition


def records(mode="linear"):
    return list(csv.reader(io.StringIO(example(mode).decode("utf-8-sig"))))


def encode(rows,encoding="utf-8"):
    out = io.StringIO()
    csv.writer(out).writerows(rows)
    return out.getvalue().encode(encoding)


class Intake(TestCase):
    def test_bilingual_and_time(self):
        data = records()
        rows,full = csv_rows(encode(data,"cp949"))
        self.assertEqual(rows[0]["at"],BEGIN)
        self.assertTrue(full)
        short = [r[3:] for r in data]
        rows,full = csv_rows(encode(short))
        self.assertEqual(len(rows),600)
        self.assertFalse(full)
        self.assertEqual(timestamp("2026-01-01T00:00:00Z"),timestamp("2026-01-01 09:00"))
        self.assertEqual(timestamp("2026-01-01T09:00:00+09:00"),BEGIN)
        for value in ("2026-02-29T01:00:00Z","01/01/2026","2027-01-01 24:50","0"):
            with self.assertRaises(Invalid):
                timestamp(value)

    def test_no_extra_columns(self):
        for raw in (b"",b"0"*(LIMIT+1),b"a,b",b"\x00\x00",b'"unterminated',
                    encode([KOREAN+("private text",)]),encode([KOREAN,KOREAN[:-1]])):
            with self.assertRaises(Invalid):
                csv_rows(raw)

    def test_scope_and_validation(self):
        for index,value in [(0,"other"),(1,"p2"),(2,"observed"),(3,"r0000"),(4,"bad"),
                            (5,"<script>"),(6,"-1"),(7,"=B1"),(8,"N/A"),(9,"10")]:
            data = records()
            data[2][index] = value
            with self.assertRaises(Invalid) as exc:
                csv_rows(encode(data))
            self.assertTrue(str(exc.exception).endswith(":3"),(index,str(exc.exception)))

    def test_grouped_time_and_minimum(self):
        rows,_ = csv_rows(example())
        for i in range(292,306):
            rows[i]["at"] = rows[300]["at"]
        _,a,b,_ = partition(rows,END)
        self.assertEqual(len(a),292)
        self.assertLess(a[-1]["at"],b[0]["at"])
        with self.assertRaisesRegex(Invalid,"need_240"):
            partition(rows[:239],END)
        with self.assertRaisesRegex(Invalid,"invalid_cuts"):
            partition(rows,END,(END,BEGIN))


class Studio(TestCase):
    def test_expected_behavior(self):
        for name,choice,display in [("linear","lad","preview"),("nonlinear","forest","preview"),
                                    ("noise","by_kind","hold"),("delay","lad","hold"),
                                    ("missing","lad","hold")]:
            with self.subTest(name=name):
                r = analyze_csv(example(name),END)
                self.assertEqual((r["chosen"],r["display"]),(choice,display))
                self.assertEqual(r["deployment"],"hold")
                self.assertEqual(r["independent_review"],"NOT_RUN")
                self.assertIsNone(r["net_benefit"])
                self.assertEqual(sum(t["pending"]+t["completed"] for t in r["timeline"]),180)
                self.assertNotIn("r0001",str(r))
                self.assertNotIn("특별",str(r))

    def test_time_travel(self):
        data = records()
        for i,t in [(10,BEGIN+300*3600),(310,BEGIN+420*3600),(500,END)]:
            data[i][-2:] = ["20",str(t)]
        original = analyze_csv(encode(data),END)
        data[10][-2] = "400"
        data[500][-2] = "400"
        later=analyze_csv(encode(data),END,original["cuts"])
        self.assertNotEqual(later["history"],original["history"])
        self.assertEqual(original,dict(later,history=original["history"]))
        data[10][-2]="20"
        self.assertEqual(original,analyze_csv(encode(data),END))
        data[310][-2] = "90000"
        # A result arriving at the evaluation boundary cannot change selection.
        latest=analyze_csv(encode(data),END)
        self.assertEqual(original,dict(latest,history=original["history"]))
        for r in data[421:]:
            if r[-2]:
                r[-2] = "90000"
        changed = analyze_csv(encode(data),END)
        self.assertEqual(changed["chosen"],original["chosen"])
        self.assertEqual(changed["development"],original["development"])
        self.assertEqual(changed["display"],"hold")

    def test_never_hide_pending(self):
        data = records()
        for row in data[421:]:
            row[-2:] = ["",""]
        r = analyze_csv(encode(data),END)
        self.assertEqual(r["feedback"]["status"],"incomplete")
        self.assertEqual(r["evaluation"]["lad"]["pending"],180)
        self.assertIsNone(r["comparisons"]["by_kind"]["interval"])
        self.assertEqual(r["display"],"hold")

    def test_new_kinds_and_shift(self):
        data = records()
        for row in data[421:]:
            row[5] = "새유형"
        r = analyze_csv(encode(data),END)
        self.assertEqual(r["evaluation"]["lad"]["reasons"],{"new_kind":180})
        self.assertIn("fallback_excess",r["issues"])
        with patch("sovia_ml.studio.MedianForest",side_effect=RuntimeError):
            r = analyze_csv(example("nonlinear"),END)
            self.assertEqual(r["evaluation"]["forest"]["fallback"],180)
            self.assertNotEqual(r["chosen"],"forest")

    def test_future_rows_and_sorting(self):
        data = records()
        now = BEGIN+500*3600
        base = analyze_csv(encode(data),now)
        self.assertEqual(base["excluded_future"],100)
        self.assertEqual(base,analyze_csv(encode([data[0]]+list(reversed(data[1:]))),now))
        limited = analyze_csv(encode(data[:501]),now)
        self.assertEqual(base,dict(limited,excluded_future=100))
