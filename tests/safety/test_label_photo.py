"""Medicine label photos, with the real reader and made-up labels. Nothing leaves the phone unless asked."""

import json
import unittest

from playwright.sync_api import expect
import test_medicine_info as info

RX = """<b>SAMPLE PHARMACY</b> 555-0100<br>Rx# 0000000<br>SAM SAMPLE<br><b style="font-size:27px">GIVE 2.5 ML BY MOUTH EVERY 12<br>HOURS FOR 5 DAYS</b>
<br><b>PREDNISOLONE 15 MG/5 ML SOLN</b><br>QTY: 100 ML &nbsp; REFILLS: 0"""
OTC = """<center><span style="font-size:34px">Children's</span><br><b style="font-size:60px">TYLENOL</b><br>Acetaminophen Oral Suspension<br>160 mg per 5 mL</center>"""


class LabelPhotoTests(unittest.TestCase):
    setUpClass = classmethod(lambda cls: info.MedicineInfoTests.setUpClass.__func__(cls))
    tearDownClass = classmethod(lambda cls: info.MedicineInfoTests.tearDownClass.__func__(cls))
    open_sheet = info.MedicineInfoTests.open_sheet

    def label(self, html):
        page = self.browser.new_page(viewport={"width": 820, "height": 420})
        page.set_content(f'<body style="margin:0;background:#765"><div style="margin:40px;padding:16px;background:#fff;font:22px Arial">{html}</div>')
        png = page.screenshot()
        page.close()
        return {"name": "label.png", "mimeType": "image/png", "buffer": png}

    def snap(self, page, html):
        page.set_input_files("#med-photo-input", self.label(html))
        expect(page.locator("#med-scan")).not_to_contain_text("Reading the label", timeout=30000)

    def test_prescription_is_read_checked_saved_and_reused(self):
        page = self.open_sheet()
        sent = []
        page.on("request", lambda r: sent.append(r.url) if "/api/" in r.url or "127.0.0.1" not in r.url and "localhost" not in r.url and not r.url.startswith(("data:", "blob:")) else None)
        self.snap(page, RX)
        self.assertEqual([page.input_value(f"#med-{f}") for f in ("name", "dose", "interval")], ["Prednisolone", "2.5 mL", "12"])
        page.click("#med-sheet-save")
        self.assertIn("Check the photo first", page.inner_text("#med-error"))
        self.assertEqual(page.evaluate("meds.length"), 0)
        page.click("text=Yes, this matches the bottle")
        page.click("#med-sheet-save")
        self.assertEqual(page.evaluate("[meds[0].name, meds[0].dose, meds[0].intervalHrs]"), ["Prednisolone", "2.5 mL", 12])
        stored = page.evaluate("JSON.stringify(localStorage)")
        for private in ("SAM SAMPLE", "555-0100", "0000000", "base64"):
            self.assertNotIn(private, stored)
        self.assertEqual(sent, [])
        # Next time: one tap, and it never carries over to another medicine.
        page.reload()
        page.evaluate("() => openSheet('meds')")
        page.click(".med-chip:has-text('Prednisolone')")
        self.assertIn("GIVE 2.5 ML BY MOUTH EVERY 12 HOURS FOR 5 DAYS", page.inner_text("#med-info"))
        self.assertEqual(page.input_value("#med-dose"), "")
        page.click("text=It matches, fill it in")
        self.assertEqual(page.input_value("#med-dose"), "2.5 mL")
        page.fill("#med-name", "Zyrtec")
        self.assertEqual([page.input_value("#med-dose"), page.input_value("#med-interval")], ["", ""])
        self.assertEqual(self.errors, [])

    def test_shop_bought_gets_a_name_and_still_asks_for_the_strength(self):
        page = self.open_sheet()
        self.snap(page, OTC)
        self.assertIn(page.input_value("#med-name"), ["Children's Tylenol", "Children's Acetaminophen"])
        self.assertEqual(page.input_value("#med-dose"), "")
        self.assertIn("Does the bottle say", page.inner_text("#med-info"))
        self.assertNotIn("The label says", page.inner_text("#med-info"))
        page.click("text=Yes, this matches the bottle")
        self.assertEqual(page.evaluate("getMedLabels().length"), 0)

    def test_scanned_medicine_is_checked_against_saved_allergies(self):
        page = self.open_sheet()
        page.evaluate("localStorage.setItem('meal-prefs', JSON.stringify({ allergies: 'penicillin' }))")
        self.snap(page, RX.replace("PREDNISOLONE 15", "AMOXICILLIN 400"))
        self.assertEqual(page.input_value("#med-name"), "Amoxicillin")
        self.assertIn("allerg", page.inner_text("#med-info .med-warn.stop").lower())

    def test_unreadable_photo_changes_nothing_and_typing_still_works(self):
        page = self.open_sheet()
        self.snap(page, "&nbsp;")
        self.assertIn("Couldn't read that label", page.inner_text("#med-scan"))
        page.fill("#med-name", "Amoxicillin")
        page.click("#med-sheet-save")
        self.assertEqual(page.evaluate("meds.length"), 1)

    def test_ai_reads_only_when_tapped_and_follows_the_same_rules(self):
        page = self.open_sheet()
        page.evaluate("localStorage.setItem('ai-share', 'basic')")
        calls = []
        reply = json.dumps(["Rx", "GIVE 2?5 ML BY MOUTH EVERY 8 HOURS", "AMOXICILLIN 400 MG/5 ML", "QTY 100"])

        def answer(route):
            calls.append(route.request.post_data)
            route.fulfill(json={"content": [{"text": reply}]})

        page.route("**/api/ai", answer)
        self.snap(page, "&nbsp;")
        self.assertEqual(calls, [])
        page.click("#med-scan button:has-text('Read it with AI')")
        expect(page.locator("#med-scan")).to_contain_text("Left blank: dose")
        self.assertEqual(len(calls), 1)
        self.assertEqual([page.input_value("#med-name"), page.input_value("#med-dose")], ["Amoxicillin", ""])

    def test_closing_the_sheet_drops_the_photo(self):
        page = self.open_sheet()
        page.set_input_files("#med-photo-input", self.label(RX))
        page.evaluate("closeSheet()")
        page.evaluate("() => openSheet('meds')")
        page.wait_for_timeout(4000)
        self.assertEqual([page.input_value("#med-name"), page.input_value("#med-dose"), page.inner_text("#med-scan")], ["", "", ""])
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
