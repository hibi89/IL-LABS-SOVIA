"""Bounded review CSV reader. Errors never interpolate user data."""
import csv
from datetime import datetime, timezone, timedelta
from io import StringIO
import re

from .core import Invalid, check, label, count
from .operations import MAX_TIME

LIMIT = 1048576
MAX_ROWS = 4096
BASE = ("group","at","kind","lines","exceptions","outcome","available_at")
SCOPE = ("org","policy","source")
HEADERS = SCOPE+BASE
KOREAN = ("조직","정책","출처","사건번호","접수일시","업무유형","항목수","예외수","처리분","결과시각")
NAMES = dict(zip(KOREAN,HEADERS))
KST = timezone(timedelta(hours=9))


def timestamp(raw):
    if re.fullmatch("[0-9]{1,10}",raw):
        value = int(raw)
    else:
        check(re.fullmatch(r"\d{4}-\d{2}-\d{2}[T ]\d\d:\d\d(?::\d\d)?(?:Z|[+-](?:0\d|1[0-3]):[0-5]\d|[+-]14:00)?",raw,re.ASCII),
              "invalid_time")
        try:
            instant = datetime.fromisoformat(raw)
            if instant.tzinfo is None:
                instant = instant.replace(tzinfo=KST)
            value = int(instant.timestamp())
        except (ValueError, OverflowError, OSError):
            raise Invalid("invalid_time") from None
    return count(value,1,MAX_TIME)


def number(text):
    if not text:
        return None
    check(re.fullmatch("[0-9]{1,7}",text),"invalid_count")
    return count(int(text),0,1000000)


def _parse(raw, receipt=False):
    check(type(raw) is bytes and 0 < len(raw) <= LIMIT,"csv_size")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        try:
            text = raw.decode("cp949")
        except UnicodeError:
            raise Invalid("csv_encoding") from None
    check("\x00" not in text,"invalid_csv")
    reader = csv.reader(StringIO(text,newline=""),strict=True)
    try:
        headers = [NAMES.get(k.strip(),k.strip()) for k in next(reader,[])]
        if receipt:
            check(set(headers)==set(HEADERS[:-2]) and len(headers)==8,"receipt_headers")
        else:
            check(set(headers) in (set(BASE),set(HEADERS)) and len(headers)==len(set(headers)),
                  "csv_headers")
        full = "org" in headers
        rows, seen, scope = [], set(), None
        for cells in reader:
            if not cells:
                continue
            check(len(rows)<MAX_ROWS,"csv_too_many")
            try:
                check(len(cells)==len(headers),"csv_width")
                m = dict(zip(headers,(v.strip() for v in cells)))
                source = {"모의":"synthetic","실측":"observed"}.get(m.get("source"),m.get("source","synthetic"))
                check(source in ("synthetic","observed"),"invalid_source")
                context = label(m.get("org","local")),label(m.get("policy","demo")),source
                if scope is None:
                    scope = context
                check(scope == context,"scope_mismatch")
                group = label(m["group"])
                check(group not in seen,"repeated_group")
                seen.add(group)
                check(re.fullmatch(r"[A-Za-z0-9가-힣_-]{1,32}",m["kind"]),"invalid_kind")
                at = timestamp(m["at"])
                actual = number(m.get("outcome",""))
                available = timestamp(m["available_at"]) if m.get("available_at") else None
                check((actual is None)==(available is None),"unpaired_truth")
                check(available is None or available>=at,"early_truth")
                rows.append(dict(org=scope[0],policy=scope[1],source=source,task="nebius",
                                 group=group,case_id=group,revision=1,at=at,kind=m["kind"],
                                 lines=number(m["lines"]),exceptions=number(m["exceptions"]),
                                 outcome=actual,available_at=available))
            except Invalid as ex:
                raise Invalid(f"{ex}:{reader.line_num}") from None
    except csv.Error:
        raise Invalid("invalid_csv") from None
    check(rows,"no_cases")
    return rows, full


def _pseudonyms(rows):
    # Number aliases by first occurrence in chronological order. The engine and
    # report never receive the uploaded type text, even for unseen future types.
    aliases = {}
    rows.sort(key=lambda r:(r["at"],r["group"]))
    for r in rows:
        r["kind"] = aliases.setdefault(r["kind"],f"k{len(aliases)+1:03d}")
    return rows


def csv_rows(raw):
    rows,full=_parse(raw)
    return _pseudonyms(rows),full


class ReceiptMismatch(Invalid):
    """Only bounded aggregate counts are available to the caller."""

    def __init__(self, summary):
        super().__init__("receipt_mismatch")
        self.summary=summary


def _compare(rows,full,receipts,as_of):
    count(as_of,1,MAX_TIME)
    check(full,"receipt_scope_required")
    try:
        expected,_=_parse(receipts,receipt=True)
    except Invalid as exc:
        raise Invalid("ledger/"+str(exc)) from None
    check(all(rows[0][k]==expected[0][k] for k in SCOPE),"receipt_scope")
    # Compare original fields before assigning local aliases. Exclude all outcomes.
    fields=("at","kind","lines","exceptions")
    def inputs(values):
        return {r["group"]:tuple(r[k] for k in fields) for r in values if r["at"]<as_of}
    a,b=inputs(expected),inputs(rows)
    check(a or b,"receipt_empty")
    shared=a.keys() & b.keys()
    changed=sum(a[k]!=b[k] for k in shared)
    missing=len(a)-len(shared)
    extra=len(b)-len(shared)
    return dict(status="mismatch" if changed+missing+extra else "matched",
                as_of=as_of,expected=len(a),received=len(b),matched=len(shared)-changed,
                missing=missing,extra=extra,changed=changed)


def reconcile(raw,receipts,as_of):
    """A comparison between two supplied files cannot certify their completeness."""
    rows,full=_parse(raw)
    return _compare(rows,full,receipts,as_of)


def verified_rows(raw,as_of,receipts):
    rows,full=_parse(raw)
    match=None
    if receipts is not None:
        match=_compare(rows,full,receipts,as_of)
        if match["status"]!="matched":
            raise ReceiptMismatch(match)
    return _pseudonyms(rows),full,match


def readiness(raw,as_of,*,receipts=None):
    """A complete structural check; no training or preview for a short file."""
    count(as_of,1,MAX_TIME)
    rows,declared,match=verified_rows(raw,as_of,receipts)
    seen=[r for r in rows if r["at"]<as_of]
    confirmed=sum(r["available_at"] is not None and r["available_at"]<as_of for r in seen)
    result=dict(schema="il.readiness/1",as_of=as_of,rows=len(seen),excluded_future=len(rows)-len(seen),
                source=rows[0]["source"] if declared else "unspecified",
                completed=confirmed,pending=len(seen)-confirmed,
                missing_inputs=sum(r["lines"] is None or r["exceptions"] is None for r in seen),
                types=len({r["kind"] for r in seen}), distinct_times=len({r["at"] for r in seen}),
                needed=max(0,240-len(seen)),deployment="hold")
    if match is not None:
        result["receipts"]=match
    return result
