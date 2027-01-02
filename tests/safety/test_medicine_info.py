"""The medicine sheet: label dose, warnings and pronouns. Made-up records only."""

import datetime
import json
import pathlib
import sys
import unittest

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "records"))
from helpers import APP_DIR, LocalAppServer, install_network_guard, seed_storage  # noqa: E402


def ago(**kw):
    t = datetime.datetime.now() - datetime.timedelta(**kw)
    return {"date": t.strftime("%Y-%m-%d"), "time": t.strftime("%H:%M")}


class MedicineInfoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = LocalAppServer(APP_DIR).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.stop()

    def open_sheet(self, pronoun="he", weight="29", meds=(), width=390):
        ctx = self.browser.new_context(viewport={"width": width, "height": 664})
        self.addCleanup(ctx.close)
        install_network_guard(ctx, self.server.port)
        page = ctx.new_page()
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        data = {"child-name": "Sam", "child-birth": ago(days=915)["date"], "child-pronoun": pronoun, "setup-done": "1", "meds": json.dumps(list(meds))}
        if weight:
            data["growth"] = json.dumps([{"id": 1, "date": ago(days=10)["date"], "weight": weight, "height": ""}])
        seed_storage(page, self.server.url, data)
        page.evaluate("() => openSheet('meds')")
        return page

    def test_dose_shows_only_after_strength_and_box_stays_blank(self):
        page = self.open_sheet()
        info = page.locator("#med-info")
        page.fill("#med-name", "Children's Motrin")
        self.assertIn("100 mg per 5 mL", info.inner_text())
        self.assertNotIn("The label says", info.inner_text())
        page.locator("#log-sheet-body").get_by_role("button", name="Yes", exact=True).click()
        self.assertIn("5 mL", info.locator(".big-answer").inner_text())
        self.assertEqual(page.input_value("#med-dose"), "")
        self.assertEqual(page.input_value("#med-interval"), "")
        page.fill("#med-name", "Children's Tylenol")  # another medicine asks again
        self.assertEqual(info.locator(".big-answer").count(), 0)
        page.get_by_role("button", name="No, or not sure").click()
        self.assertIn("Use the dose on the bottle", info.inner_text())
        self.assertEqual(info.locator(".big-answer").count(), 0)
        self.assertEqual(self.errors, [])

    def test_benadryl_prescription_and_typed_html(self):
        page = self.open_sheet()
        info = page.locator("#med-info")
        page.fill("#med-name", "Benadryl")
        self.assertIn("no dose under age 6", info.inner_text())
        page.fill("#med-name", "Amoxicillin")
        self.assertIn("No label dose here", info.inner_text())
        meds = [{"id": 1, **ago(hours=1), "name": "Tylenol <img src=x onerror=alert(1)>", "dose": "5 mL", "parent": "dad"}]
        page = self.open_sheet(meds=meds)
        page.fill("#med-name", "Infants' Tylenol")
        self.assertIn("Same medicine as an earlier dose", page.locator("#med-info").inner_text())
        self.assertEqual(page.locator("#med-info img, #med-timing img").count(), 0)

    def test_every_page_gives_the_same_label_time(self):
        meds = [{"id": 1, **ago(hours=5), "name": "Motrin", "dose": "5 mL", "parent": "dad", "intervalHrs": 4}]
        page = self.open_sheet(meds=meds)
        big = page.locator("#med-timing .big-answer").inner_text()
        self.assertIn("Not before", big)  # 4 hours were typed, but the label says 6
        self.assertIn(big, page.locator("#home-content").inner_text())
        self.assertIn(big, page.evaluate("buildHandoffText()"))
        page.evaluate("closeSheet(); startSickDay(); showTab('sick')")
        self.assertIn(big, page.locator("#sick-content").inner_text())

    def test_pronouns_and_no_sideways_scroll(self):
        for pronoun in ("she", "they"):
            page = self.open_sheet(pronoun=pronoun, weight="", width=320, meds=[{"id": 1, **ago(hours=1), "name": "Zyrtec", "dose": "2.5 mL", "parent": "dad"}])
            text = ""
            for name in ("Children's Motrin", "Tylenol", "Zyrtec", "Benadryl", "Aspirin", "Aleve", "Mucinex cold", "Amoxicillin"):
                page.fill("#med-name", name)
                yes = page.locator("#log-sheet-body").get_by_role("button", name="Yes", exact=True)
                if yes.count():
                    yes.click()
                if page.locator(".med-more").count():
                    page.locator(".med-more summary").click()
                text += page.locator("#med-info").inner_text() + "\n"
            self.assertNotRegex(text, r"(?i)\b(he|his|him)\b")
            self.assertNotRegex(text, r"(?i)they (has|is|takes|was)\b|or takes")
            self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), 320)


if __name__ == "__main__":
    unittest.main()
