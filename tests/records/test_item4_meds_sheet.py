import json
import re
import unittest
from datetime import datetime, timezone, timedelta
from playwright.sync_api import sync_playwright

import helpers


class Item4MedsSheetTests(unittest.TestCase):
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

    def test_1_dose_blank_on_every_open_after_save_and_after_chip_tap(self):
        t1 = datetime.now() - timedelta(hours=3)
        data = {
            "child-name": "Sam",
            "child-birth": "2023-06-15",
            "child-pronoun": "he",
            "setup-done": "1",
            "look": "night",
            "last-backup": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "meds": json.dumps([{
                "id": 3001,
                "date": t1.strftime("%Y-%m-%d"),
                "time": t1.strftime("%H:%M"),
                "name": "Ibuprofen",
                "dose": "5 mL",
                "reason": "Fever",
                "notes": "",
                "parent": "dad",
            }]),
        }
        ctx, page, errors = self._new_page(390, 664)
        try:
            helpers.seed_storage(page, self.srv.url, data)
            page.wait_for_timeout(120)

            page.evaluate("() => openSheet('meds')")
            page.wait_for_timeout(80)

            self.assertEqual(page.evaluate("document.documentElement.dataset.look"), "night")
            self.assertEqual(page.locator("#med-dose").input_value(), "")
            placeholder = page.locator("#med-dose").get_attribute("placeholder") or ""
            self.assertIsNone(re.search(r"\d|\bml\b|\bmg\b", placeholder, re.I), f"Placeholder suggests an amount: {placeholder!r}")

            # Emergency stays visible and uncovered while sheet is open
            sos = page.locator("#cmd-bar [data-tab=more]")
            self.assertTrue(sos.is_visible())
            sos_box = sos.bounding_box()
            hit_id = page.evaluate(
                "([x, y]) => { const el = document.elementFromPoint(x, y); return el && (el.id || el.closest('button')?.dataset.tab); }",
                [sos_box["x"] + sos_box["width"] / 2, sos_box["y"] + sos_box["height"] / 2],
            )
            self.assertEqual(hit_id, "more")

            # Tap saved name chip -> fills name ONLY, dose stays blank, focus moves to dose
            page.locator("#med-recent button.med-chip").first.click()
            page.wait_for_timeout(60)
            self.assertEqual(page.locator("#med-name").input_value(), "Ibuprofen")
            self.assertEqual(page.locator("#med-dose").input_value(), "")
            self.assertEqual(page.evaluate("document.activeElement && document.activeElement.id"), "med-dose")

            # Type dose and save
            page.locator("#med-dose").fill("5 mL")
            page.locator("#med-sheet-save").click()
            page.wait_for_timeout(80)

            # Re-open immediately after save -> dose must be blank
            page.evaluate("() => openSheet('meds')")
            page.wait_for_timeout(80)
            self.assertEqual(page.locator("#med-dose").input_value(), "")

            # Type partial dose, close without saving, re-open -> dose must still be blank
            page.locator("#med-dose").fill("2.5")
            page.locator("#log-sheet-wrap .sheet-close").click()
            page.wait_for_timeout(60)
            page.evaluate("() => openSheet('meds')")
            page.wait_for_timeout(80)
            self.assertEqual(page.locator("#med-dose").input_value(), "")

            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_2_chips_come_only_from_saved_records(self):
        data = {
            "child-name": "Sam",
            "child-birth": "2023-06-15",
            "child-pronoun": "he",
            "setup-done": "1",
            "look": "day",
            "last-backup": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        ctx, page, errors = self._new_page(390, 664)
        try:
            helpers.seed_storage(page, self.srv.url, data)
            page.wait_for_timeout(120)

            page.evaluate("() => openSheet('meds')")
            page.wait_for_timeout(80)
            # No saved meds -> zero chips, name input visible
            self.assertEqual(page.locator("#med-recent button").count(), 0)
            self.assertTrue(page.locator("#med-name").is_visible())

            # Save a custom medicine name
            page.locator("#med-name").fill("Dr. Banana Syrup")
            page.locator("#med-dose").fill("3 mL")
            page.locator("#med-sheet-save").click()
            page.wait_for_timeout(80)

            # Re-open -> only the saved name (+ Other) appears
            page.evaluate("() => openSheet('meds')")
            page.wait_for_timeout(80)
            labels = [b.inner_text().strip() for b in page.locator("#med-recent button").all()]
            self.assertEqual(labels, ["Dr. Banana Syrup", "+ Other"])
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_3_saved_record_shape_identical_to_old_way(self):
        data = {
            "child-name": "Sam",
            "child-birth": "2023-06-15",
            "child-pronoun": "he",
            "setup-done": "1",
            "look": "day",
            "last-backup": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        ctx, page, errors = self._new_page(390, 664)
        try:
            helpers.seed_storage(page, self.srv.url, data)
            page.wait_for_timeout(120)

            # 1. Save via old full Meds page inline form
            page.evaluate("showTab('meds')")
            page.wait_for_timeout(80)
            page.locator("#med-name").fill("Children's Tylenol")
            page.locator("#med-dose").fill("5 mL")
            page.locator("#med-save-inline").click()
            page.wait_for_timeout(80)

            # 2. Save via Item 4 bottom-bar sheet + 1-tap chip
            page.evaluate("() => showTab('more')")
            page.wait_for_timeout(60)
            page.evaluate("() => openSheet('meds')")
            page.wait_for_timeout(80)
            page.locator("#med-recent button.med-chip").first.click()
            page.locator("#med-dose").fill("5 mL")
            page.locator("#med-sheet-save").click()
            page.wait_for_timeout(80)

            saved = page.evaluate("JSON.parse(localStorage.getItem('meds') || '[]')")
            self.assertEqual(len(saved), 2)
            sheet_rec, old_rec = saved[0], saved[1]
            self.assertEqual(sorted(sheet_rec.keys()), sorted(old_rec.keys()))
            for k in old_rec:
                self.assertEqual(type(sheet_rec[k]), type(old_rec[k]), f"Type mismatch on key {k}")
            self.assertEqual(sheet_rec["name"], "Children's Tylenol")
            self.assertEqual(sheet_rec["dose"], "5 mL")
            self.assertEqual(errors, [])
        finally:
            ctx.close()

    def test_4_dose_blank_across_all_entry_paths_after_abandon(self):
        t1 = datetime.now() - timedelta(hours=2)
        data = {
            "child-name": "Sam",
            "child-birth": "2023-06-15",
            "child-pronoun": "he",
            "setup-done": "1",
            "look": "night",
            "last-backup": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "meds": json.dumps([{
                "id": 4009,
                "date": t1.strftime("%Y-%m-%d"),
                "time": t1.strftime("%H:%M"),
                "name": "Ibuprofen",
                "dose": "5 mL",
                "reason": "Fever",
                "notes": "",
                "parent": "dad",
            }]),
        }
        ctx, page, errors = self._new_page(390, 664)
        try:
            helpers.seed_storage(page, self.srv.url, data)
            page.wait_for_timeout(120)

            # Night sheet title is "Night Med Log"
            page.evaluate("() => openSheet('meds')")
            page.wait_for_timeout(60)
            self.assertEqual(page.locator("#log-sheet-title").inner_text().strip(), "Night Med Log")

            # Path 1: Sheet -> type 7.5 mL -> close -> Records -> Meds
            page.locator("#med-dose").fill("7.5 mL")
            page.locator("#log-sheet-wrap .sheet-close").click()
            page.wait_for_timeout(60)
            page.evaluate("() => showTab('more')")
            page.wait_for_timeout(60)
            page.evaluate("() => { moreOpen = 'Health'; showTab('more'); }")
            page.locator("#more .row", has_text="Medicine").click()
            page.wait_for_timeout(60)
            self.assertEqual(page.locator("#med-dose").input_value(), "")

            # Path 2: Sheet -> type 7.5 mL -> close -> Home ticker
            page.evaluate("() => showTab('more')")
            page.wait_for_timeout(60)
            page.evaluate("() => openSheet('meds')")
            page.wait_for_timeout(60)
            page.locator("#med-dose").fill("7.5 mL")
            page.locator("#log-sheet-wrap .sheet-close").click()
            page.wait_for_timeout(60)
            page.evaluate("() => showTab('home')")
            page.locator("#home-content .row", has_text="Not before").first.click()
            page.wait_for_timeout(60)
            self.assertEqual(page.locator("#med-dose").input_value(), "")

            # Path 3: Records -> Meds -> type 9 mL -> leave to Now -> tap Home ticker
            page.locator("#med-dose").fill("9 mL")
            page.evaluate("() => showTab('more')")
            page.wait_for_timeout(60)
            page.evaluate("() => showTab('home')")
            page.locator("#home-content .row", has_text="Not before").first.click()
            page.wait_for_timeout(60)
            self.assertEqual(page.locator("#med-dose").input_value(), "")

            # Path 4: Meds -> type 6 mL -> Emergency -> Back -> reopen Meds
            page.locator("#med-dose").fill("6 mL")
            page.evaluate("() => showTab('emergency')")
            page.wait_for_timeout(60)
            page.locator("#head-back").click()
            page.wait_for_timeout(60)
            page.evaluate("() => { moreOpen = 'Health'; showTab('more'); }")
            page.locator("#more .row", has_text="Medicine").click()
            page.wait_for_timeout(60)
            self.assertEqual(page.locator("#med-dose").input_value(), "")

            # Path 5: Meds Log -> type 4 mL -> History -> Log
            page.locator("#med-dose").fill("4 mL")
            page.locator("#med-tab-history").click()
            page.wait_for_timeout(50)
            page.locator("#med-tab-log").click()
            page.wait_for_timeout(50)
            self.assertEqual(page.locator("#med-dose").input_value(), "")

            # Path 6: Reload -> bottom bar Medicine
            page.reload()
            page.wait_for_timeout(120)
            page.evaluate("() => openSheet('meds')")
            page.wait_for_timeout(60)
            self.assertEqual(page.locator("#med-dose").input_value(), "")

            self.assertEqual(errors, [])
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
