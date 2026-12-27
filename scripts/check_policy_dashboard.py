"""Check a built or deployed dashboard using an installed Chromium and Playwright."""
import argparse
from shutil import which
from time import monotonic, sleep
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("commit")
    args = parser.parse_args()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=which("google-chrome") or which("chromium"),
                                     args=["--no-sandbox"])
        for width in (360, 390, 1024):
            page = browser.new_page(viewport={"width":width,"height":844})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            deadline = monotonic() + 300
            while True:
                response = page.goto(args.url+"?revision="+args.commit,wait_until="networkidle",timeout=60000)
                if response.status == 200 and page.evaluate("window.AG_DATA?.source_commit") == args.commit:
                    break
                if monotonic() >= deadline:
                    raise RuntimeError("Deadline waiting for the requested live revision")
                sleep(5)
            assert page.locator("#results a").count()==4
            assert "RECORDED" in page.locator(".circuit").inner_text()
            for adapter in ("python","generic","ollama","langchain","langgraph","agents"):
                page.select_option("#adapter",adapter)
                assert page.inner_text("#snippet").endswith("frameworks.py "+adapter)
            page.click(".cta a[href=\"#demo\"]")
            page.locator("#next").click()
            assert page.locator("#step-count").inner_text()=="2 / 4"
            page.locator("[data-panel=evidence]").click()
            for index, expected in enumerate(("handler_returned", "intent_value_mismatch", "clarification_required",
                                              "policy_limit", "approval_required", "handler_returned")):
                page.select_option("#policy-scenario",str(index))
                assert expected in page.locator("#policy-detail").inner_text()
                assert page.locator("#policy-detail summary").count()==6
            assert page.locator("#clean-matrix-rows tr").count()==8
            assert page.locator("#receipt-trace option").count()>=24
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            print("Dashboard verified", args.commit, width, "pixels, six policy cases", flush=True)
            page.close()


if __name__=="__main__":
    main()
