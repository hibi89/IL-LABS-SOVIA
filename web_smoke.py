"""Offline end-to-end exercise. Optional developer dependency: Python Playwright."""
from pathlib import Path
import sys, json, tempfile
from playwright.sync_api import sync_playwright
from sovia_ml.practice import example,END
from sovia_ml.support import practice_case
from sovia_ml.studio import analyze_csv
from benchmarks.parity import differences
from benchmarks.receipts import sample as omitted
from benchmarks.censoring import sample as masked_sample


def check(file,shots=None):
    with sync_playwright() as p, tempfile.TemporaryDirectory() as folder:
        print("Starting offline Chromium",flush=True)
        browser=p.chromium.launch(headless=True,timeout=60000)
        page=browser.new_context(viewport={"width":1366,"height":900},offline=True,accept_downloads=True).new_page()
        page.set_default_timeout(18000)
        errors=[]
        outgoing=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("console",lambda m:errors.append(m.text[:250]) if m.type=="error" else None)
        page.on("request",lambda r:outgoing.append(r.url[:50]) if r.url.startswith(("http:","https:")) else None)
        q=lambda k:page.locator("#"+k)
        def shot(k):
            if shots:
                page.screenshot(path=str(Path(shots)/("check-"+k+".png")),full_page=True)
        def done():
            # Let the product's own 30s watchdog reach a visible failure state.
            q("waiting").wait_for(state="hidden",timeout=36000)
        def scenario(name):
            q("scenario").select_option(name)
            done()
            assert q("report").is_visible(),errors
        def put(raw,custom=None,ledger=None):
            q("upload").click()
            if ledger is not None:
                q("ledgerConfig").locator("summary").click()
                q("ledgerInput").set_input_files(dict(name="private-receipts.csv",mimeType="text/csv",buffer=ledger))
                assert q("ledgerBanner").is_visible()
                assert "private-receipts" not in q("dialog").inner_text()
            if custom:
                q("customCuts").locator("summary").click()
                for k,v in custom.items():
                    q(k).fill(v)
            q("input").set_input_files(dict(name="private-example.csv",mimeType="text/csv",buffer=raw))
            done()
        def take(button):
            with page.expect_download() as item:
                q(button).click()
            path=Path(folder)/item.value.suggested_filename
            item.value.save_as(path)
            return path
        print("Opening local file",flush=True)
        page.goto(file.resolve().as_uri(),wait_until="domcontentloaded",timeout=60000)
        done()
        assert q("report").is_visible(),errors
        assert "참고 가능" in q("state").inner_text()
        assert "관측 평균" in q("meaning").inner_text()
        print("Initial view ready",flush=True)
        shot("initial")
        start=q("estimate").inner_text()
        q("count").fill("200")
        assert q("estimate").inner_text()!=start
        q("range").press("ArrowRight")
        assert q("count").input_value()=="201"
        q("changePlan").click()
        q("planAnswer").locator("strong").wait_for()
        q("planLines").fill("999")
        page.get_by_text("학습 범위를 벗어났어요",exact=False).wait_for()
        assert q("applyPlan").is_disabled()
        q("planLines").fill("11")
        q("planExceptions").fill("2")
        q("planAnswer").locator("strong").wait_for()
        q("applyPlan").click()
        assert "11개" in q("meaning").inner_text()
        q("save").click()
        snapshot=json.loads(take("numbers").read_bytes())
        assert snapshot["scenario"]["lines"]==11 and snapshot["scenario"]["quantity"]==201
        assert abs(snapshot["scenario"]["total"]-snapshot["scenario"]["estimate"]*201)<1e-5
        q("changePlan").click()
        q("clearPlan").click()
        assert q("activePlan").is_hidden()
        q("manyPlan").click()
        q("planAnswer").locator("strong").wait_for()
        q("orders").fill("1,15,2,30\n2,9000,3,70")
        page.get_by_text("2줄 · 학습 범위를",exact=False).wait_for()
        assert q("applyBatch").is_disabled()
        q("orders").fill("1,15,2,30\n2,16,3,70")
        q("planAnswer").locator("strong").wait_for()
        shot("batch")
        q("applyBatch").click()
        assert q("planner").is_hidden() and "100건" in q("meaning").text_content()
        q("save").click()
        batch=json.loads(take("numbers").read_bytes())["scenario"]
        assert batch["quantity"]==100 and batch["rows"]==2 and batch["status"]=="preview"
        assert "text" not in batch
        past_total=q("activePlan").text_content()
        q("save").click()
        report=take("reportFile").read_text(encoding="utf-8")
        assert past_total and past_total in report and "여러 업무 합계 · 100건" in report
        scenario("delay")
        assert not q("activePlan").text_content()
        q("save").click()
        report=take("reportFile").read_text(encoding="utf-8")
        assert past_total not in report and 'id="activePlan"' not in report and "오차" in report
        scenario("linear")
        q("changePlan").click()
        q("clearPlan").click()
        q("b-summary").focus()
        page.keyboard.press("ArrowRight")
        assert q("p-models").is_visible()
        page.keyboard.press("End")
        assert q("p-quality").is_visible()
        page.keyboard.press("Home")
        q("guide").click()
        page.keyboard.press("Escape")
        assert not q("dialog").is_visible()
        scenario("sparse")
        q("trial").wait_for()
        assert q("rareCount").input_value()=="20" and "80건" in q("commonN").inner_text()
        assert "20시간 12분" in q("trial").inner_text()
        if shots:
            q("dialog").screenshot(path=str(Path(shots)/"mix.png"))
        q("rareCount").press("Home")
        page.get_by_text("8분 추가",exact=False).first.wait_for()
        assert q("commonN").inner_text()=="99건"
        q("rareCount").press("End")
        page.get_by_text("13시간 12분 추가",exact=False).first.wait_for()
        assert q("commonN").inner_text()=="1건"
        q("rareCount").fill("20")
        page.get_by_text("2시간 40분 추가",exact=False).first.wait_for()
        q("manualMix").click()
        q("trial").wait_for()
        assert q("applyBatch").is_disabled()
        assert "17시간 32분" in q("trial").inner_text() and "2시간 40분 추가" in q("trial").inner_text()
        if shots:
            q("dialog").screenshot(path=str(Path(shots)/"compare.png"))
        q("orders").fill("1,15,2,80\n2,1,0,30")
        page.get_by_text("4시간 추가",exact=False).or_(page.get_by_text("4시간 0분 추가",exact=False)).first.wait_for()
        assert q("applyBatch").is_disabled()
        q("orders").fill("2,1,0,20\n1,400,2,20")
        page.get_by_text("전체 2줄",exact=False).wait_for()
        assert not q("trial").count() and q("applyBatch").is_disabled()
        q("orders").fill("2,1,0,20")
        q("trial").wait_for()
        q("onePlan").click()
        q("planKind").select_option("k002")
        q("trial").wait_for()
        assert q("applyPlan").is_disabled() and "8분 추가" in q("trial").inner_text()
        page.set_viewport_size({"width":320,"height":740})
        assert q("dialog").evaluate("el=>el.scrollWidth<=el.clientWidth")
        if shots:
            q("dialog").screenshot(path=str(Path(shots)/"compare-mobile.png"))
        q("close").click()
        page.set_viewport_size({"width":1366,"height":900})
        q("save").click()
        unchanged=json.loads(take("numbers").read_bytes())
        assert "research_comparison" not in unchanged and "scenario" not in unchanged
        assert unchanged["workload"]["basis"]=="historical_mean"
        put(practice_case())
        q("manyPlan").click()
        q("orders").fill("1,15,2,80\n2,1,0,20")
        page.get_by_text("전체 1줄",exact=False).wait_for()
        assert q("applyBatch").is_disabled() and not q("trial").count()
        q("close").click()
        print("Example comparison is separate from uploads and official totals",flush=True)
        scenario("nonlinear")
        assert "트리" in q("comparison").inner_text()
        scenario("delay")
        shot("delay")
        assert q("planner").is_hidden() and q("changePlan").is_hidden() and "오차" in q("estimate").inner_text()
        scenario("missing")
        assert "대기" in q("state").inner_text()
        scenario("noise")
        assert "유지" in q("state").inner_text()
        scenario("linear")
        q("upload").click()
        shot("upload")
        blank=take("blank")
        sample=take("filled")
        assert sample.read_bytes()==example()
        assert blank.read_bytes().splitlines()[0]==example().splitlines()[0]
        q("close").click()
        q("scenario").select_option("gapped")
        done()
        assert q("problem").is_visible() and "18건" in q("diagnosis").text_content()
        assert "582건 일치" in q("diagnosis").text_content() and q("save").is_disabled()
        assert "합성 예제" in q("context").text_content()
        print("Receipt mismatch detected",flush=True)
        shot("omission")
        q("upload").click()
        q("ledgerConfig").locator("summary").click()
        shot("receipts")
        form=take("blankLedger").read_bytes()
        ledger=take("demoLedger").read_bytes()
        assert form.splitlines()[0]==ledger.splitlines()[0]
        data,expected_ledger,_=omitted(5500,"high")
        assert ledger==expected_ledger and len(ledger.splitlines())==601
        q("input").set_input_files(dict(name="a.csv",mimeType="text/csv",buffer=example()))
        assert q("dialog").is_visible() and q("ledgerBanner").is_visible()
        q("removeLedger").click()
        assert q("ledgerBanner").is_hidden()
        q("close").click()
        put(example(),ledger=ledger)
        assert "접수 목록 일치" in q("context").text_content()
        q("b-quality").click()
        assert "600건 일치" in q("p-quality").text_content()
        print("Matched ledger",flush=True)
        shot("matched")
        q("save").click()
        receipt_report=take("reportFile").read_bytes()
        assert "600건 일치" in receipt_report.decode("utf8")
        assert all(v not in receipt_report for v in (b"private-receipts",b"r0001",b"demo,p1",b"RECEIPT_SAMPLE"))
        q("save").click()
        assert json.loads(take("numbers").read_bytes())["receipts"]["matched"]==600
        put(data,ledger=ledger)
        assert "18건" in q("diagnosis").text_content() and "행" in q("diagnosis").text_content()
        assert q("estimate").text_content()=="" and q("save").is_disabled()
        put(example(),ledger=ledger.replace(b"r0001",b"OTHER_CODE"))
        assert "접수 목록 3행" in q("diagnosis").text_content()
        assert "검토 기록 3행" in q("diagnosis").text_content()
        assert "OTHER_CODE" not in page.locator("body").inner_text()
        put(example(),ledger=example())
        assert "접수 목록" in q("cause").text_content() and "8개" in q("cause").text_content()
        put(example(),ledger=ledger.replace(b"demo,p1",b"demo,p2"))
        assert "조직" in q("cause").text_content() and q("save").is_disabled()
        raw=example("nonlinear").replace(b"demo",b"HIDDEN_ALIAS")
        put(raw,{"asOf":"2026-01-27T09:00","trainCut":"2026-01-13T21:00","testCut":"2026-01-18T21:00"})
        assert q("report").is_visible(),q("cause").text_content()
        q("save").click()
        results=take("numbers")
        expect=analyze_csv(raw,END)
        actual=json.loads(results.read_bytes())
        workload=actual.pop("workload")
        assert workload["basis"]=="historical_mean"
        assert abs(workload["total"]-expect["history"]["mean"]*100)<.0001
        diff=list(differences(actual,expect))
        assert not diff,diff[:3]
        q("save").click()
        html=take("reportFile")
        for path in [html,results]:
            for word in (b"HIDDEN_ALIAS",b"private-example",b"r0001",b"<script",b"workerCode",b"PRACTICE"):
                assert word not in path.read_bytes(),word
        copy=page.context.new_page()
        copy.goto(html.as_uri())
        assert copy.locator("#p-models").is_visible()
        assert copy.locator("#p-quality").is_visible()
        assert copy.locator("script").count()==0
        stamp=copy.locator(".report-stamp").text_content()
        assert actual["version"] in stamp and "읽기 전용" in stamp and "2026-01-27 09:00:00" in stamp
        copy.set_viewport_size({"width":320,"height":740})
        assert copy.evaluate("document.documentElement.scrollWidth<=innerWidth")
        copy.close()
        put(b"\n".join(example().splitlines()[:41]))
        assert q("diagnosis").is_visible()
        assert "200건" in q("diagnosis").text_content()
        assert q("save").is_disabled() and q("report").is_hidden()
        shot("short")
        put(b"private name,secret\nHIDDEN_ALIAS,password")
        assert q("problem").is_visible() and q("report").is_hidden() and q("save").is_disabled()
        assert "HIDDEN_ALIAS" not in page.locator("body").inner_text()
        assert not q("estimate").inner_text()
        q("reset").click()
        done()
        put(masked_sample(20100,"hidden_high")[0])
        assert "한쪽" in q("estimate").inner_text()
        assert q("changePlan").is_hidden()
        put(example("missing").decode("utf-8-sig").encode("cp949"))
        assert q("report").is_visible() and q("planner").is_hidden()
        for w in [320,390,600,768,850,1024,1440]:
            page.set_viewport_size({"width":w,"height":820})
            for target in ["b-summary","b-models","b-quality"]:
                q(target).click()
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(w,target)
            if w in (320,390):
                q("upload").click()
                assert q("dialog").evaluate("el=>el.scrollWidth<=el.clientWidth"),w
                q("ledgerConfig").locator("summary").click()
                assert q("dialog").evaluate("el=>el.scrollWidth<=el.clientWidth"),w
                shot(f"mobile{w}")
                q("close").click()
        scenario("linear")
        assert not outgoing,outgoing
        assert not errors,errors
        browser.close()
        print("PASS offline examples, upload, cutoff parity, stale clearing, downloads, keyboard and 7 widths")


if __name__=="__main__":
    check(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else None)
