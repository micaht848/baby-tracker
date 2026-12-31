import json
import unittest
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

import helpers


class Item3HomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = helpers.LocalAppServer(helpers.APP_DIR)
        cls.srv.start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.stop()

    def _new_page(self, width=390, height=664):
        ctx = self.browser.new_context(viewport={"width": width, "height": height})
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        return ctx, page, errors

    def test_1_home_ticker_shows_all_alternating_meds_and_full_wording_without_horizontal_overflow(self):
        now_dt = datetime.now(timezone.utc)
        now_iso = now_dt.isoformat().replace("+00:00", "Z")
        t_motrin = (now_dt - timedelta(minutes=90)).isoformat().replace("+00:00", "Z")
        t_tylenol = (now_dt - timedelta(minutes=20)).isoformat().replace("+00:00", "Z")
        data = {
            "child-name": "Sam",
            "child-birth": "2023-06-15",
            "child-pronoun": "he",
            "setup-done": "1",
            "look": "day",
            "last-backup": now_iso,
            "sick-days": json.dumps([{
                "id": 2001,
                "start": (now_dt - timedelta(hours=3)).isoformat().replace("+00:00", "Z"),
                "end": (now_dt - timedelta(minutes=10)).isoformat().replace("+00:00", "Z"),
                "entries": [
                    {"at": t_motrin, "parent": "dad", "kind": "dose", "value": "Motrin", "amount": "5 mL", "intervalHrs": 6},
                    {"at": t_tylenol, "parent": "dad", "kind": "dose", "value": "Tylenol", "amount": "5 mL", "intervalHrs": 4},
                ],
            }]),
        }
        ctx, page, errors = self._new_page(390, 664)
        try:
            helpers.seed_storage(page, self.srv.url, data)
            page.wait_for_timeout(120)

            ticker = page.locator(".home-ticker")
            self.assertEqual(ticker.count(), 1)
            txt = ticker.inner_text()
            self.assertIn("Tylenol", txt)
            self.assertIn("Motrin", txt)
            self.assertIn("based on the 4 hours you set", txt)
            self.assertIn("based on the 6 hours you set", txt)
            self.assertIn("Check both labels", txt)
            self.assertIn("Tylenol was also given", txt)
            self.assertIn("If it could be the same medicine, count from that dose.", txt)

            for w, h in [(390, 664), (390, 844), (320, 568)]:
                page.set_viewport_size({"width": w, "height": h})
                page.wait_for_timeout(80)
                m = page.evaluate("""() => {
                    const c = document.querySelector('.content');
                    const tk = document.querySelector('.home-ticker');
                    return {
                        v: c.scrollHeight - c.clientHeight,
                        h_doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                        h_c: c.scrollWidth - c.clientWidth,
                        h_tk: tk.scrollWidth - tk.clientWidth,
                    };
                }""")
                self.assertEqual(m["h_doc"], 0, f"Document horizontal overflow at {w}x{h}: {m}")
                self.assertEqual(m["h_c"], 0, f"Content horizontal overflow at {w}x{h}: {m}")
                self.assertEqual(m["h_tk"], 0, f"Ticker horizontal overflow at {w}x{h}: {m}")
                if w >= 390:
                    self.assertEqual(m["v"], 0, f"Vertical scroll at {w}x{h}: {m}")

            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_2_done_after_shuffle_logs_displayed_card(self):
        now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        data = {
            "child-name": "Sam",
            "child-birth": "2023-06-15",
            "child-pronoun": "he",
            "setup-done": "1",
            "look": "day",
            "last-backup": now_iso,
        }
        ctx, page, errors = self._new_page(390, 664)
        try:
            helpers.seed_storage(page, self.srv.url, data)
            page.wait_for_timeout(120)

            initial_title = page.locator(".home-hero-title").inner_text().strip()
            page.locator("#home-shuffle-btn").click()
            page.wait_for_timeout(80)
            shuffled_title = page.locator(".home-hero-title").inner_text().strip()
            self.assertNotEqual(initial_title, shuffled_title)

            page.locator("#weekly-done-btn").click()
            page.wait_for_timeout(80)

            saved = page.evaluate("""() => {
                const mems = JSON.parse(localStorage.getItem('memories') || '[]');
                const done = JSON.parse(localStorage.getItem('weekly-done') || '{}');
                const wk = Object.keys(done)[0];
                const rec = done[wk];
                return {
                    memText: mems[0] && mems[0].text,
                    recKeys: rec ? Object.keys(rec).sort() : [],
                    recIdx: rec && rec.idx,
                    nudgeTitle: rec ? (NUDGES[rec.idx] || {}).title : '',
                };
            }""")
            self.assertEqual(saved["memText"], f"This week: {shuffled_title}")
            self.assertEqual(saved["nudgeTitle"], shuffled_title)
            self.assertEqual(saved["recKeys"], ["at", "idx", "mem", "note", "parent"])
            self.assertEqual(errors, [])
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
