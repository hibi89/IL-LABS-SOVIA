"""Exercise the checked-in offline HTML against a freshly built independent CLI.

This development check uses Python Playwright with Chromium. All cases are
synthetic. Files live only in a temporary directory for this run.
"""
import csv
from datetime import datetime, timezone, timedelta
from io import StringIO
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from benchmarks.parity import differences
from standalone import build


HTML = Path(__file__).resolve().parent / "examples" / "IL-LABS-ML-1.3.html"
HEAD = "조직,정책,출처,사건번호,접수일시,업무유형,항목수,예외수,처리분,결과시각".split(",")
TOKENS = ("QA_ORG_26", "PLAN_ONLY_324", "ROW_47Q", "전표검토샘플", "특수힣케이스",
          "QA_UPLOAD", "QA_INBOUND")
START = datetime(2026, 2, 1, tzinfo=timezone.utc)
KST = timezone(timedelta(hours=9))
END = START + timedelta(hours=692)


def korean_time(t):
    return t.astimezone(KST).strftime("%Y-%m-%d %H:%M:%S")


def utc_time(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def encode(rows, encoding):
    out = StringIO(newline="")
    csv.writer(out, quoting=csv.QUOTE_ALL).writerows(rows)
    return out.getvalue().encode(encoding)


def cases():
    # The two files use different clocks, source labels, sort orders and encodings.
    history, roster = [], []
    rng = Random(126026)
    for i in range(672):
        t = START + timedelta(hours=i)
        x, y, flag = rng.randint(1, 29), rng.randint(0, 4), rng.randint(0, 1)
        row = [TOKENS[0], TOKENS[1], "모의", TOKENS[2] + str(i), korean_time(t),
               TOKENS[3 + flag], x, y]
        minutes = round(3 + .55 * x + 2 * y + flag * 4 + rng.uniform(-2, 2))
        history.append(row + [minutes, korean_time(t + timedelta(hours=2))])
        roster.append([*row[:2], "synthetic", row[3], utc_time(t), *row[5:]])
    rng.shuffle(roster)
    rng.shuffle(history)
    roster = [HEAD[:8], *roster]
    ledger = encode(roster, "utf-8-sig")
    changed = [*history[-1][:3], "ROW_47QSAME_N", *history[-1][4:]]
    return [
        ("match", encode([HEAD, *history], "cp949"), ledger, True),
        ("missing", encode([HEAD, *history[:-1]], "cp949"), ledger, False),
        ("replacement", encode([HEAD, *history[:-1], changed], "utf-8-sig"), ledger, False),
        ("reversed", encode([HEAD, *history], "utf-8-sig"), encode(roster, "cp949"), True),
    ]


def no_markers(text):
    assert all(token not in text for token in TOKENS), "Synthetic source identifier in output"


def cli(folder, app, data, receipts, match):
    records, ledger = folder / "QA_UPLOAD.csv", folder / "QA_INBOUND.csv"
    records.write_bytes(data)
    ledger.write_bytes(receipts)
    result = subprocess.run(
        [sys.executable, "-I", "-S", str(app), "review", "--csv", str(records),
         "--receipts", str(ledger), "--as-of", utc_time(END)],
        capture_output=True, cwd=folder, timeout=120,
    )
    assert result.returncode == (0 if match else 2), result.returncode
    value = json.loads(result.stdout)
    no_markers(json.dumps(value, ensure_ascii=False))
    assert value["deployment"] == "hold"
    if match:
        assert value["receipts"]["matched"] == 672 and value["display"] == "preview"
    else:
        assert value["error"] == "receipt_mismatch" and value["receipts"]["matched"] == 671
    return value


def upload(page, raw, receipt):
    page.locator("#upload").click()
    page.locator("#ledgerConfig summary").click()
    page.locator("#ledgerInput").set_input_files(
        dict(name="QA_INBOUND.csv", mimeType="text/csv", buffer=receipt))
    page.locator("#customCuts summary").click()
    page.locator("#asOf").fill(korean_time(END)[:16].replace(" ", "T"))
    page.locator("#input").set_input_files(
        dict(name="QA_UPLOAD.csv", mimeType="text/csv", buffer=raw))
    page.locator("#waiting").wait_for(state="hidden")
    no_markers(page.locator("body").inner_text())
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def verify_exports(page, folder, name, expected):
    assert page.locator("#report").is_visible()
    for button in ("numbers", "reportFile"):
        page.locator("#save").click()
        with page.expect_download() as download:
            page.locator("#" + button).click()
        path = folder / (name + "-" + button)
        download.value.save_as(path)
        content = path.read_text(encoding="utf-8")
        no_markers(content)
        if button == "numbers":
            actual = json.loads(content)
            no_markers(json.dumps(actual, ensure_ascii=False))
            workload = actual.pop("workload")
            assert abs(workload["total"] - expected["history"]["mean"] * 100) < 1e-4
            diff = list(differences(actual, expected))
            assert not diff, diff[:2]
        else:
            assert "672건 일치" in content and "<script" not in content.lower()


def verify():
    if not __debug__:
        raise SystemExit("Run this check without Python optimization flags")
    with TemporaryDirectory() as temp, sync_playwright() as driver:
        folder = Path(temp).resolve()
        app = folder / "independent.pyz"
        build(app)
        fixtures = cases()
        expected = [cli(folder, app, data, ledger, match)
                    for _, data, ledger, match in fixtures]
        assert expected[0] == expected[-1]
        print("CLI passed for both encodings and both mismatch cases.", flush=True)
        browser = driver.chromium.launch(headless=True, timeout=120000)
        try:
            page = browser.new_context(offline=True, viewport={"width": 390, "height": 825},
                                       accept_downloads=True).new_page()
            page.set_default_timeout(45000)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("request", lambda req: errors.append("HTTP request")
                    if req.url.startswith(("http://", "https://")) else None)
            page.goto(HTML.as_uri(), wait_until="domcontentloaded", timeout=90000)
            page.locator("#report").wait_for()
            for (name, data, ledger, match), result in zip(fixtures, expected, strict=True):
                upload(page, data, ledger)
                if match:
                    verify_exports(page, folder, name, result)
                else:
                    assert page.locator("#problem").is_visible()
                    assert page.locator("#report").is_hidden()
                    assert page.locator("#save").is_disabled()
                    assert "671건 일치" in page.locator("#diagnosis").text_content()
                print("PASS", name, flush=True)
            assert not errors, errors
        finally:
            browser.close()
    print("PASS offline CLI, browser, JSON and HTML for 672 synthetic records.")


if __name__ == "__main__":
    verify()
