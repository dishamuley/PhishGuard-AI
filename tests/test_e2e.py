import unittest
import tempfile
import threading
import os
from pathlib import Path
from local_server import make_server
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright=None

@unittest.skipIf(sync_playwright is None,"Playwright is not installed")
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory();cls.server=make_server(0,Path(cls.temp.name)/"scans.db")
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.p=sync_playwright().start()
        try:
            options={"headless":True,"args":["--no-sandbox"]}
            if os.environ.get("CHROMIUM_PATH"):options["executable_path"]=os.environ["CHROMIUM_PATH"]
            cls.browser=cls.p.chromium.launch(**options)
        except Exception as exc:
            cls.p.stop();cls.server.shutdown();cls.server.server_close();cls.temp.cleanup()
            raise unittest.SkipTest("Chromium browser unavailable: "+str(exc).splitlines()[0])
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.p.stop();cls.server.shutdown();cls.server.server_close();cls.thread.join();cls.temp.cleanup()
    def test_complete_desktop_and_mobile(self):
        page=self.browser.new_page(viewport={"width":1440,"height":900},accept_downloads=True)
        errors=[];page.on("pageerror",lambda exc:errors.append(str(exc)))
        page.goto(self.url);page.wait_for_function("document.querySelector('#total').textContent === '0'")
        for kind in ("url","email","message"):
            page.locator(f'.nav[data-page="{kind}"]').click()
            page.locator("#sample").click()
            self.assertTrue(page.locator("#scan-content").input_value())
            page.locator("#notify").check()
            page.locator("#analyze").click()
            page.locator("#result").wait_for(state="visible")
            self.assertTrue(page.locator("#classification").inner_text())
            if kind=="email":self.assertEqual(page.locator("#classification").inner_text(),"HIGH RISK")
            if kind=="message":
                with page.expect_download() as download:
                    page.locator("#download").click()
                self.assertTrue(download.value.suggested_filename.endswith(".json"))
        page.locator('.nav[data-page="history"]').click()
        page.wait_for_function("document.querySelectorAll('#history-table tbody tr').length === 3")
        page.locator("#filter-category").select_option("url")
        self.assertEqual(page.locator("#history-table tbody tr").count(),1)
        page.locator('.nav[data-page="analytics"]').click()
        page.wait_for_function("document.querySelector('#analytics-total').textContent === '3'")
        page.locator('.nav[data-page="dashboard"]').click()
        page.wait_for_function("document.querySelector('#total').textContent === '3'")
        if os.environ.get("SCREENSHOT_DIR"):
            out=Path(os.environ["SCREENSHOT_DIR"]);out.mkdir(parents=True,exist_ok=True)
            page.screenshot(path=str(out/"dashboard.png"),full_page=True)
            page.locator('.nav[data-page="email"]').click();page.locator("#sample").click();page.locator("#analyze").click()
            page.locator("#result").wait_for(state="visible");page.screenshot(path=str(out/"email-analysis.png"),full_page=True)
        page.set_viewport_size({"width":390,"height":844})
        page.locator('.nav[data-page="dashboard"]').click()
        page.wait_for_function("document.querySelector('#dashboard').hidden === false")
        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"))
        if os.environ.get("SCREENSHOT_DIR"):
            page.screenshot(path=str(Path(os.environ["SCREENSHOT_DIR"])/"mobile-dashboard.png"),full_page=True)
        self.assertEqual(errors,[])
        page.close()
    def test_loading_and_error(self):
        page=self.browser.new_page();page.goto(self.url);page.locator('.nav[data-page="url"]').click();page.locator("#sample").click()
        import time
        def fail(route):
            time.sleep(.3);route.fulfill(status=503,content_type="application/json",body='{"ok":false,"error":"Test service unavailable"}')
        page.route("**/scan",fail)
        page.locator("#analyze").click();page.locator("#scan-error").wait_for(state="visible")
        self.assertIn("unavailable",page.locator("#scan-error").inner_text());self.assertTrue(page.locator("#analyze").is_enabled());page.close()
