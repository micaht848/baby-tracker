"""Item 12 — Optional typed hours between doses on the quick medicine sheet."""

from __future__ import annotations

import datetime
import json
import unittest
from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_storage


class Item12MedIntervalTests(unittest.TestCase):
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

    def _new_page(self, w: int = 390, h: int = 664):
        page = self.browser.new_page(viewport={"width": w, "height": h})
        errors: list[str] = []
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
        return page, errors

    def test_1_validation_clearing_blank_shape_and_sos_with_keyboard_open(self) -> None:
        page, errors = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1", "meds": "[]", "sick-days": "[]"})
            page.evaluate("() => openSheet('meds')")
            page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")

            # No preset pills, never pre-filled, placeholder has no numbers
            iv = page.locator("#med-interval")
            self.assertEqual(iv.input_value(), "")
            self.assertEqual(iv.get_attribute("placeholder"), "From the label")
            self.assertEqual(page.locator("#med-form-inner button:has-text('4h'), #med-form-inner button:has-text('6h'), #med-form-inner button:has-text('8h')").count(), 0)

            # Invalid values save nothing and keep what was typed
            for bad in ("2", "3.5", "4.25", "25", "4h", "-4", "abc"):
                page.locator("#med-name").fill("Tylenol")
                page.locator("#med-dose").fill("5 mL")
                iv.fill(bad)
                page.locator("#med-sheet-save").click()
                self.assertIn("Enter whole or half hours from the label", page.locator("#med-error").inner_text())
                self.assertEqual(iv.input_value(), bad, f"Failed validation cleared typed value {bad!r}")
                self.assertEqual(json.loads(page.evaluate("() => localStorage.getItem('meds') || '[]'")), [])

            # Blank hours saves exact Item 11 shape (no intervalHrs key) and closes sheet; re-open shows the label's own hours
            iv.fill("")
            page.locator("#med-sheet-save").click()
            saved = json.loads(page.evaluate("() => localStorage.getItem('meds')"))
            self.assertEqual(len(saved), 1)
            self.assertNotIn("intervalHrs", saved[0])
            page.evaluate("() => openSheet('meds')")
            self.assertIn("based on the label (every 4 hours)", page.locator("#med-timing").inner_text())

            # Typed value cleared on close and re-open
            iv.fill("6")
            page.locator("#log-sheet-close").click()
            page.evaluate("() => openSheet('meds')")
            self.assertEqual(iv.input_value(), "")

            # Emergency 1 tap away while focused on #med-interval (keyboard open)
            iv.focus()
            page.evaluate("() => showTab('emergency')")
            self.assertTrue(page.locator("#emergency").is_visible())
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_2_cases_a_through_f_timing_wording_handoff_home_doctor_and_records(self) -> None:
        page, errors = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1", "meds": "[]", "sick-days": "[]"})
            # (a) quick-sheet dose with hours (4.5 half-hour allowed) -> immediate Not before in sheet
            page.evaluate("() => openSheet('meds')")
            page.locator("#med-name").fill("Tylenol")
            page.locator("#med-dose").fill("5 mL")
            page.locator("#med-interval").fill("4.5")
            page.locator("#med-sheet-save").click()
            self.assertEqual(page.locator("#med-interval").input_value(), "")
            case_a = page.locator("#med-timing").inner_text()
            self.assertIn("Not before", case_a)
            self.assertIn("based on the 4.5 hours you set.", case_a)

            # (i) Home medicine line & Handoff text match doseTiming() character-for-character
            page.locator("#log-sheet-close").click()
            home_txt = page.locator("#thisweek").inner_text()
            expected_dt = page.evaluate("() => doseTiming(allDoses(), Date.now() - 864e5)[0]")
            self.assertIn(expected_dt["big"], home_txt)
            handoff_txt = page.evaluate("() => buildHandoffText()")
            self.assertIn(expected_dt["big"], handoff_txt)
            self.assertIn(expected_dt["rest"], handoff_txt)

            # (j) Doctor report & Records medicine list render without error
            page.evaluate("() => { showTab('doctor'); renderVisitReport(); }")
            self.assertIn("Tylenol", page.locator("#visit-report-body").inner_text())
            page.evaluate("() => { showTab('meds'); setMedSubTab('history'); }")
            self.assertIn("Tylenol", page.locator("#med-list").inner_text())

            # Evaluate (b)-(f) via untouched doseTiming(allDoses())
            results = page.evaluate("""() => {
                const now = new Date('2026-12-31T14:00:00').getTime();
                const run = (mList, sList) => {
                    meds = mList;
                    localStorage.setItem('sick-days', JSON.stringify(sList || []));
                    return doseTiming(allDoses(now), now - 864e5, now).map(d => ({ name: d.name, big: d.big, lead: d.lead, rest: d.rest, text: d.text }));
                };
                return {
                    // (b) blank after earlier dose with hours -> inherits "last set for it"
                    b: run([
                        { id: 2, date: '2026-12-31', time: '13:00', name: 'Tylenol', dose: '5 mL', reason: '', notes: '', parent: 'dad' },
                        { id: 1, date: '2026-12-31', time: '09:00', name: 'Tylenol', dose: '5 mL', reason: '', notes: '', parent: 'dad', intervalHrs: 6 },
                    ]),
                    // (c) newer dose with fewer hours (4 after 6)
                    c: run([
                        { id: 2, date: '2026-12-31', time: '13:00', name: 'Tylenol', dose: '5 mL', reason: '', notes: '', parent: 'dad', intervalHrs: 4 },
                        { id: 1, date: '2026-12-31', time: '09:00', name: 'Tylenol', dose: '5 mL', reason: '', notes: '', parent: 'dad', intervalHrs: 6 },
                    ]),
                    // (d) back-dated dose with fewer hours while newest is blank
                    d: run([
                        { id: 2, date: '2026-12-31', time: '13:00', name: 'Tylenol', dose: '5 mL', reason: '', notes: '', parent: 'dad' },
                        { id: 1, date: '2026-12-31', time: '08:00', name: 'Tylenol', dose: '5 mL', reason: '', notes: '', parent: 'dad', intervalHrs: 4 },
                    ]),
                    // (e) same medicine once on Sick day (6h) and once on quick sheet (4h)
                    e: run(
                        [{ id: 2, date: '2026-12-31', time: '13:00', name: 'Tylenol', dose: '5 mL', reason: '', notes: '', parent: 'dad', intervalHrs: 4 }],
                        [{ id: 1, started: '2026-12-31T08:00:00', entries: [{ kind: 'dose', value: 'Tylenol', amount: '5 mL', intervalHrs: 6, parent: 'dad', at: '2026-12-31T09:00:00' }] }]
                    ),
                    // (f) alternating two medicines, one with hours and one without
                    f: run([
                        { id: 2, date: '2026-12-31', time: '13:00', name: 'Motrin', dose: '5 mL', reason: '', notes: '', parent: 'dad' },
                        { id: 1, date: '2026-12-31', time: '11:00', name: 'Tylenol', dose: '5 mL', reason: '', notes: '', parent: 'dad', intervalHrs: 4 },
                    ]),
                };
            }""")
            self.assertIn("the 6 hours you last set for it", results["b"][0]["text"])
            self.assertIn("the 4 hours you set", results["c"][0]["text"])
            self.assertIn("the 4 hours you last set for it", results["d"][0]["text"])
            self.assertIn("the 4 hours you set", results["e"][0]["text"])
            f_tylenol = [x for x in results["f"] if x["name"] == "Tylenol"][0]
            self.assertEqual(f_tylenol["lead"], "Check both labels")
            self.assertIn("Motrin was also given", f_tylenol["text"])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_3_old_and_new_backups_interoperate_and_zero_scroll_at_390x664(self) -> None:
        page, errors = self._new_page()

        def ago(hours: int) -> dict[str, str]:  # the app shows only the last 24 hours, so a fixed date would stop working
            at = datetime.datetime.now() - datetime.timedelta(hours=hours)
            return {"date": at.strftime("%Y-%m-%d"), "time": at.strftime("%H:%M")}

        try:
            # (g) Old backup with no intervalHrs restores cleanly and shows "Check the label for timing."
            old_med = [{"id": 1, **ago(1), "name": "Tylenol", "dose": "5 mL", "reason": "", "notes": "", "parent": "dad"}]
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1", "meds": json.dumps(old_med), "sick-days": "[]"})
            self.assertIn("Check the label for timing.", page.evaluate("() => doseTiming(allDoses(), Date.now() - 864e5)[0].text"))

            # (h) Backup made by this build (with intervalHrs) restores cleanly and is forward/backward safe
            new_med = [{"id": 1, **ago(1), "name": "Tylenol", "dose": "5 mL", "reason": "", "notes": "", "parent": "dad", "intervalHrs": 6}]
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1", "meds": json.dumps(new_med), "sick-days": "[]"})
            self.assertIn("based on the 6 hours you set", page.evaluate("() => doseTiming(allDoses(), Date.now() - 864e5)[0].text"))

            # Zero scroll added at 390x664 with 0, 1, and 3 medicines
            for count in (0, 1, 3):
                meds_list = [
                    {"id": i + 1, **ago(i + 1), "name": ["Tylenol", "Motrin", "Benadryl"][i], "dose": "5 mL", "reason": "", "notes": "", "parent": "dad"}
                    for i in range(count)
                ]
                seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1", "meds": json.dumps(meds_list), "sick-days": "[]"})
                page.evaluate("() => openSheet('meds')")
                page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")
                overflow = page.evaluate("() => { const s = document.querySelector('#log-sheet-wrap .sheet'); return Math.max(0, s.scrollHeight - s.clientHeight); }")
                self.assertEqual(overflow, 0, f"Sheet overflowed by {overflow}px with {count} meds at 390x664")
            self.assertEqual(errors, [])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
