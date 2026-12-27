"""Browser checks for the private service, restart persistence and the public static build."""
from pathlib import Path
from secrets import token_urlsafe
from shutil import which
import sys
from tempfile import TemporaryDirectory
from threading import Thread

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
sys.path.insert(0,str(ROOT/"examples"))
from agentguard.monitor import Monitor, Store
from agentguard.telemetry import local_exporter
from monitored_agent import demonstrate


def check(browser, url, token=None):
    for width in (360,390,1280):
        page=browser.new_page(viewport={"width":width,"height":840})
        errors=[]
        page.on("pageerror",lambda exc:errors.append(str(exc)))
        assert page.goto(url).status==200
        if token:
            page.fill("#token",token)
            page.click("#login button")
        page.wait_for_selector("#calls .row")
        assert page.locator("#calls .row").count()==11
        page.select_option("#outcome","denied")
        assert page.locator("#calls .row").count()==4
        page.locator("#calls button").first.click()
        assert "denied" in page.inner_text("#timeline")
        with page.expect_download() as report:
            page.click("#download")
        assert report.value.suggested_filename=="agentguard-audit.json"
        for section in ("activity","issues","alerts","workflows","guide"):
            page.click(f"[data-tab={section}]")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width,section)
        assert page.locator("#paths article").count()==4
        for stage in ("verified","approval_required","uncertain","failed"):
            assert page.locator("#paths ."+stage).count()==1
        assert page.locator("#comparison .comparison > div").count()==6
        assert "examples/frameworks.py" in page.inner_text("#guide")
        page.click("[data-tab=security]")
        assert page.locator("#security details").count()==8
        assert page.locator("#security progress").count()==8
        assert "643.76" in page.inner_text("#security")
        page.locator("#security summary").first.click()
        assert "False denials" in page.inner_text("#security")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert page.locator("#errors button").count()==2
        assert page.locator("#queue button").count()==1
        assert page.locator("#alert-list article").count()>=5
        if token:
            page.click("[data-tab=policies]")
            page.click("#validate")
            expect(page.locator("#result")).to_contain_text("true")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if width==360:
                page.click("#save")
                expect(page.locator("#versions option")).to_have_count(1)
                page.on("dialog",lambda d:d.accept())
                page.click("#activate")
                expect(page.locator("#active")).to_contain_text("Active revision")
                page.click("[data-tab=alerts]")
                page.get_by_text("Acknowledge",exact=True).first.click()
                expect(page.locator("#alert-list")).to_contain_text("Acknowledged by")
        else:
            assert "Recorded" in page.inner_text("#mode")
            for section in ("guide","workflows","security"):
                page.goto(url+"#"+section)
                page.reload()
                expect(page.locator("#"+section)).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors,errors
        print(width,"px", "local" if token else "recorded", "passed",flush=True)
        page.close()


def main():
    with sync_playwright() as pw, TemporaryDirectory() as tmp:
        browser=pw.chromium.launch(executable_path=which("chromium") or which("google-chrome"),args=["--no-sandbox"])
        if len(sys.argv)>1:
            check(browser,sys.argv[1])
            return
        path=Path(tmp)/"browser.db"
        admin,ingest=token_urlsafe(),token_urlsafe()
        tokens={admin:["one","admin"],ingest:["one","ingest"]}
        for restart in (False,True):
            with Monitor(Store(path),tokens,0) as service:
                Thread(target=service.serve_forever,daemon=True).start()
                try:
                    if not restart:
                        demonstrate(local_exporter(ingest,service.server_port))
                    else:
                        check(browser,f"http://127.0.0.1:{service.server_port}/",admin)
                finally:
                    service.shutdown()


if __name__=="__main__":
    main()
