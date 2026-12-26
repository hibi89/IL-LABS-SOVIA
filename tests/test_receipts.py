from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from io import StringIO
import json
import csv

from benchmarks.receipts import sample, encode
from sovia_ml import Invalid
from sovia_ml.intake import reconcile, readiness, ReceiptMismatch
from sovia_ml.practice import BEGIN, END, example, date_time
from sovia_ml.review_cli import main
from sovia_ml.studio import analyze_csv


def decode(raw):
    return list(csv.reader(StringIO(raw.decode("utf-8-sig"))))


def pairs():
    raw=example()
    rows=decode(raw)
    ledger=encode(rows,8)
    yield "same",raw,END,None,ledger
    yield "shuffled",raw,END,None,encode([rows[0],*rows[:0:-1]],8)
    translated=[["exceptions","lines","kind","at","group","source","policy","org"]]
    translated.extend([*r[7:4:-1],str(BEGIN+i*3600),r[3],"synthetic",r[1],r[0]]
                      for i,r in enumerate(rows[1:]))
    yield "translated",raw,END,None,encode(translated).decode("utf-8-sig").encode("cp949")
    yield "missing",encode(rows[:470]),END,None,ledger
    yield "extra",raw,END,None,encode(rows[:470],8)
    yield "duplicated",raw,END,None,encode(rows+[rows[1]],8)
    yield "with_truth",raw,END,None,raw
    yield "empty",raw,END,None,b""
    yield "bad_header",raw,END,None,b"customer,secret"
    yield "unspecified",encode([r[3:] for r in rows]),END,None,ledger
    yield "no_seen",raw,BEGIN,None,ledger
    yield "only_future",raw,BEGIN+520*3600,None,encode(rows[:521],8)
    yield "small",encode(rows[:6]),END,None,encode(rows[:6],8)
    yield "mismatch_first",encode(rows[:6]),END,None,ledger
    yield "all_outcomes_pending",encode([rows[0]]+[r[:8]+["",""] for r in rows[1:]]),END,None,ledger
    for index,value in enumerate(("tenant2","p2","실측","other",date_time(BEGIN+1),"기타","8888","")):
        modified=decode(raw)
        if index<=2:
            for r in modified[1:]:
                r[index]=value
        else:
            modified[1][index]=value
        yield "change_"+str(index),raw,END,None,encode(modified,8)
    yield "renamed_types",raw,END,None,ledger.replace("일반".encode(),b"NEW_TYPE")
    yield "wrong_org_in_middle",raw,END,None,ledger.replace(b"demo,p1",b"org2,p1",1)
    yield "different_time",raw,END,None,ledger.replace(b"09:00:00",b"09:00:01",1)


class Receipts(TestCase):
    def test_order_encoding_and_cutoff(self):
        for name,raw,now,cuts,ledger in pairs():
            if name not in {"same","shuffled","translated","only_future","all_outcomes_pending"}:
                continue
            with self.subTest(name=name):
                result=analyze_csv(raw,now,cuts,receipts=ledger)
                summary=result.pop("receipts")
                self.assertEqual(summary["status"],"matched")
                self.assertEqual(summary["matched"],520 if name=="only_future" else 600)
                self.assertEqual(result,analyze_csv(raw,now,cuts))
                self.assertNotIn("demo",json.dumps(summary))

    def test_bad_receipts_never_fit(self):
        with patch("sovia_ml.studio.ReviewModels",side_effect=AssertionError("attempted model fit")):
            for name,raw,now,cuts,ledger in pairs():
                if name in {"same","shuffled","translated","only_future","all_outcomes_pending"}:
                    continue
                with self.subTest(name=name):
                    with self.assertRaises(Invalid):
                        analyze_csv(raw,now,cuts,receipts=ledger)
                    if name in ("renamed_types","change_3","change_4","change_5","change_6","change_7"):
                        result=reconcile(raw,ledger,now)
                        self.assertEqual(result["expected"],result["received"])
                        self.assertEqual(result["status"],"mismatch")
                        if name=="change_3":
                            self.assertEqual((result["missing"],result["extra"]),(1,1))
                        else:
                            self.assertGreater(result["changed"],0)

    def test_unobservable_omission_and_pending(self):
        raw,ledger,gap=sample(22101,"both")
        self.assertLess(gap,-.5)
        self.assertEqual(reconcile(raw,ledger,END)["matched"],582)
        raw2,ledger2,_=sample(22101,"high")
        self.assertEqual(raw,raw2)
        with self.assertRaises(ReceiptMismatch) as err:
            readiness(raw2,END,receipts=ledger2)
        self.assertEqual(err.exception.summary["missing"],18)
        with self.assertRaisesRegex(Invalid,"ledger/receipt_headers"):
            readiness(raw,END,receipts=raw)

    def test_short_file_check(self):
        raw,ledger,_=sample(22101,"clean")
        data=readiness(raw,BEGIN+10*3600,receipts=ledger)
        self.assertEqual(data["receipts"]["matched"],10)
        self.assertEqual(data["needed"],230)
        self.assertNotIn("estimate",data)

    def test_cli_stops_on_mismatch_without_exposing_the_ledger(self):
        raw,ledger,_=sample(22101,"high")
        with TemporaryDirectory() as folder:
            a,b=(Path(folder)/p for p in ("a.csv","b.csv"))
            a.write_bytes(raw)
            b.write_bytes(ledger)
            for option in [[],["--check"],["--plan","k001","15","2","12"]]:
                with patch("sys.stdout",new_callable=StringIO) as out:
                    code=main(["--csv",str(a),"--receipts",str(b),"--as-of",str(END)]+option)
                    value=json.loads(out.getvalue())
                self.assertEqual(code,2)
                self.assertEqual(set(value),{"error","receipts","deployment"})
                self.assertEqual(value["error"],"receipt_mismatch")
                self.assertEqual(value["receipts"]["missing"],18)
                for word in ("r0001","demo","일반","a.csv","b.csv","scenario"):
                    self.assertNotIn(word,json.dumps(value,ensure_ascii=False))
