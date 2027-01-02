"""Item 6 tests: Offline arm's-length Meltdown card."""

import unittest

from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, SYNTHETIC_CHILD, seed_storage


class Item6MeltdownTests(unittest.TestCase):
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

    def _new_page(self, width=390, height=664):
        page = self.browser.new_page(viewport={"width": width, "height": height})
        errors = []
        requests_after_load = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        block_all = {"on": False}

        def _route(r):
            if block_all["on"]:
                requests_after_load.append(r.request.url)
                r.abort()
            elif r.request.url.startswith(self.server.url):
                r.continue_()
            else:
                requests_after_load.append(r.request.url)
                r.abort()

        page.route("**/*", _route)
        return page, errors, requests_after_load, block_all

    def test_1_one_tap_offline_from_every_tab_and_returns(self) -> None:
        page, errors, reqs, block_all = self._new_page(390, 664)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_timeout(120)
            block_all["on"] = True
            reqs.clear()

            for tab in ("thisweek", "home", "more", "meds", "sick"):
                page.evaluate("(t) => showTab(t)", tab)
                page.wait_for_timeout(60)
                page.evaluate("() => openSheet('meltdown')")

                self.assertFalse(page.locator("#log-sheet-wrap").is_hidden())
                self.assertEqual(page.locator("#log-sheet-title").inner_text().strip(), "Meltdown card")
                self.assertTrue(page.locator("#ai-ask").is_hidden())
                self.assertEqual(page.locator("#meltdown-step-badge").inner_text().strip(), "Step 1 of 3")

                # Step through 1 -> 2 -> 3 -> Done
                page.locator("#meltdown-next").click()
                self.assertEqual(page.locator("#meltdown-step-badge").inner_text().strip(), "Step 2 of 3")
                self.assertIn("You're really mad", page.locator("#meltdown-script").inner_text())

                page.locator("#meltdown-next").click()
                self.assertEqual(page.locator("#meltdown-step-badge").inner_text().strip(), "Step 3 of 3")

                page.locator("#meltdown-done").click()
                self.assertTrue(page.locator("#log-sheet-wrap").is_hidden())
                self.assertEqual(page.evaluate("() => activeTab"), tab)

            self.assertEqual(reqs, [], f"Meltdown card must make zero network requests, saw {reqs}")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_2_setup_gating_preserved_and_zero_records_works(self) -> None:
        page, errors, reqs, block_all = self._new_page(390, 664)
        try:
            # First run before setup: the tabs are off and the setup page has its own way to the emergency numbers
            page.goto(self.server.url, wait_until="domcontentloaded")
            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")
            page.wait_for_timeout(120)
            self.assertTrue(page.locator("#cmd-bar [data-tab=help]").is_disabled())
            self.assertTrue(page.locator("#child-setup .setup-sos").is_visible())

            # With setup done and zero records, Meltdown opens in 1 tap offline
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_timeout(120)
            block_all["on"] = True
            reqs.clear()
            page.evaluate("() => openSheet('meltdown')")
            self.assertFalse(page.locator("#log-sheet-wrap").is_hidden())
            self.assertEqual(reqs, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_3_pronouns_he_she_they_and_child_name(self) -> None:
        cases = [
            ("he", "Sam", "Keep him safe first", "want him to repeat"),
            ("she", "Maya", "Keep her safe first", "want her to repeat"),
            ("they", "Alex", "Keep them safe first", "want them to repeat"),
        ]
        for pronoun, name, step1_expect, step3_expect in cases:
            page, errors, reqs, _ = self._new_page(390, 664)
            try:
                child = {**SYNTHETIC_CHILD, "child-name": name, "child-pronoun": pronoun, "setup-done": "1"}
                seed_storage(page, self.server.url, child)
                page.wait_for_timeout(100)
                page.evaluate("() => openSheet('meltdown')")

                s1 = page.locator("#meltdown-body").inner_text()
                self.assertTrue(s1.startswith(step1_expect), f"Safety line must come first: {s1}")
                self.assertNotIn("process logic", s1.lower())
                page.locator("#meltdown-next").click()
                s2 = page.locator("#meltdown-body").inner_text()
                self.assertIn(f"Notice {name}'s feeling", s2)
                self.assertIn("peak ages 1 to 3", s2)
                self.assertNotIn("through ages 4 to 5", s2)
                page.locator("#meltdown-next").click()
                s3 = page.locator("#meltdown-body").inner_text()
                self.assertIn(f"Once {name} is calm", s3)
                self.assertIn(step3_expect, s3)
                self.assertEqual(errors, [])
            finally:
                page.close()

    def test_4_nothing_written_to_storage_and_emergency_one_tap(self) -> None:
        page, errors, reqs, block_all = self._new_page(390, 664)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_timeout(120)
            block_all["on"] = True
            reqs.clear()

            ls_before = page.evaluate("() => JSON.stringify(Object.entries(localStorage).sort())")
            ss_before = page.evaluate("() => JSON.stringify(Object.entries(sessionStorage).sort())")

            page.evaluate("() => openSheet('meltdown')")
            # No emergency wording or call buttons inside the meltdown card
            card_text = page.locator("#log-sheet-body").inner_text().lower()
            self.assertNotIn("911", card_text)
            self.assertNotIn("poison", card_text)
            self.assertEqual(page.locator("#log-sheet-body a[href^='tel:']").count(), 0)

            page.locator("#meltdown-next").click()
            page.locator("#meltdown-next").click()

            # Emergency stays visible and 1 tap away while the card is open
            sos = page.locator("#cmd-bar [data-tab=more]")
            sos_box = sos.bounding_box()
            self.assertIsNotNone(sos_box)
            self.assertGreaterEqual(sos_box["height"], 43.5)
            sos.click()
            page.locator("#more .sos-row").click()
            self.assertEqual(page.evaluate("() => activeTab"), "emergency")
            self.assertTrue(page.locator("#log-sheet-wrap").is_hidden())

            ls_after = page.evaluate("() => JSON.stringify(Object.entries(localStorage).sort())")
            ss_after = page.evaluate("() => JSON.stringify(Object.entries(sessionStorage).sort())")
            self.assertEqual(ls_after, ls_before)
            self.assertEqual(ss_after, ss_before)
            self.assertEqual(reqs, [])
            self.assertEqual(errors, [])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
