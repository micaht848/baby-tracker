"""Job 6 tests: One-handed usability across all 26 tabs x 2 looks x 3 viewports."""

import pathlib
import re
import sys
import unittest

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_storage, ALL_TABS


VIEWPORTS = [
    (390, 844),
    (390, 664),
    (320, 568),
]
LOOKS = ["day", "night"]


class OneHandedUsabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = LocalAppServer(APP_DIR)
        cls.server.start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls.pw.stop()
        cls.server.stop()

    def test_1_no_alert_popups_in_code_and_in_page_messages_present(self) -> None:
        html = (APP_DIR / "index.html").read_text(encoding="utf-8")
        alerts = re.findall(r"\balert\s*\(", html)
        self.assertEqual(alerts, [], f"Found alert() pop-ups in app/index.html: {alerts}")

        page = self.browser.new_page(viewport={"width": 390, "height": 844})
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.server.url) else r.abort())
        try:
            seed_storage(page, self.server.url, full_synthetic_dataset())
            page.wait_for_timeout(100)
            # Check in-page status element exists on Milestones and error element exists on Settings
            self.assertEqual(page.locator("#ms-share-status").count(), 1)
            self.assertEqual(page.locator("#photo-error").count(), 1)
            # Check dad tab formats weekly-start date cleanly (no raw ISO YYYY-MM-DD)
            page.evaluate("() => showTab('dad')")
            page.wait_for_timeout(40)
            dad_text = page.locator("#dad").inner_text()
            self.assertNotRegex(dad_text, r"\b20\d\d-\d\d-\d\d\b", f"Raw ISO date shown on dad tab: {dad_text}")
        finally:
            page.close()

    def test_2_all_26_tabs_x_2_looks_x_3_viewports_tap_sizes_text_and_overflow(self) -> None:
        page = self.browser.new_page(viewport={"width": 390, "height": 844})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.server.url) else r.abort())

        overflows = []
        small_taps = []
        small_texts = []
        raw_isos = []

        try:
            base_data = full_synthetic_dataset()
            seed_storage(page, self.server.url, base_data)
            page.wait_for_timeout(100)

            for look in LOOKS:
                page.evaluate("(lk) => { localStorage.setItem('look', lk); applyLook(); }", look)
                for w, h in VIEWPORTS:
                    page.set_viewport_size({"width": w, "height": h})
                    page.wait_for_timeout(30)
                    for tab in ALL_TABS:
                        page.evaluate("(t) => showTab(t)", tab)
                        page.wait_for_timeout(15)
                        res = page.evaluate("""() => {
                            const sec = document.querySelector('.section.active');
                            const overflow = document.documentElement.scrollWidth > window.innerWidth;
                            const taps = [];
                            const texts = [];
                            if (sec) {
                                for (const el of sec.querySelectorAll('button, a[href], a[onclick], input[type="button"], input[type="submit"], input[type="checkbox"], select, [role="button"]')) {
                                    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
                                    if (r.width === 0 || r.height === 0 || cs.visibility === 'hidden' || cs.display === 'none') continue;
                                    if (r.width < 43.5 || r.height < 43.5) {
                                        taps.push({tag: el.tagName, cls: el.className, w: Math.round(r.width), h: Math.round(r.height), txt: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 30)});
                                    }
                                }
                                const walker = document.createTreeWalker(sec, NodeFilter.SHOW_TEXT);
                                const seen = new Set();
                                let n;
                                while ((n = walker.nextNode())) {
                                    if (!n.nodeValue || !n.nodeValue.trim()) continue;
                                    const el = n.parentElement;
                                    if (!el || seen.has(el)) continue;
                                    seen.add(el);
                                    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
                                    if (r.width === 0 || r.height === 0 || cs.visibility === 'hidden' || cs.display === 'none') continue;
                                    const fs = parseFloat(cs.fontSize);
                                    if (fs < 13.9) {
                                        texts.push({tag: el.tagName, cls: el.className, fs: Math.round(fs * 10) / 10, txt: n.nodeValue.trim().slice(0, 30)});
                                    }
                                }
                            }
                            const isos = sec ? (sec.innerText.match(/\\b20\\d\\d-\\d\\d-\\d\\d\\b/g) || []) : [];
                            return {overflow, taps, texts, isos};
                        }""")
                        ctx = f"{look}/{w}x{h}/{tab}"
                        if res["overflow"]:
                            overflows.append(ctx)
                        if res["taps"]:
                            small_taps.append((ctx, res["taps"]))
                        if res["texts"]:
                            small_texts.append((ctx, res["texts"]))
                        if res["isos"]:
                            raw_isos.append((ctx, res["isos"]))
        finally:
            page.close()

        self.assertEqual(errors, [], f"Page errors: {errors}")
        self.assertEqual(overflows, [], f"Horizontal overflows found: {overflows[:10]}")
        self.assertEqual(small_taps, [], f"Tap targets < 44x44px found: {small_taps[:10]}")
        self.assertEqual(small_texts, [], f"Text elements < 14px found: {small_texts[:10]}")
        self.assertEqual(raw_isos, [], f"Raw ISO dates found: {raw_isos[:10]}")


if __name__ == "__main__":
    unittest.main()
