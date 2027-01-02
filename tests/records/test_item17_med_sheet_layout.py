"""Item 17 — Quick medicine sheet '(optional)' hours label and unclipped dose hint."""

from __future__ import annotations

import json
import unittest
from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_storage


class Item17MedSheetLayoutTests(unittest.TestCase):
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

    def test_1_quick_sheet_label_optional_and_sick_day_label_untouched(self) -> None:
        page, errors = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1", "meds": "[]", "sick-days": "[]"})
            # Quick medicine sheet shows exact wording "Hours between doses (optional)"
            page.evaluate("() => openSheet('meds')")
            page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")
            self.assertEqual(page.locator("#med-interval-label").inner_text().strip(), "Hours between doses (optional)")
            self.assertEqual(page.locator("#med-dose").get_attribute("placeholder"), "Type dose from bottle…")
            page.locator("#log-sheet-close").click()

            # Sick day keeps its existing label untouched: "Hours between doses"
            page.evaluate("() => { showTab('sick'); startSickDay(); openSheet('sick-dose'); }")
            page.wait_for_function("() => !!document.getElementById('sick-interval')")
            sick_lbl = page.locator("label[for='sick-interval']").inner_text().strip()
            self.assertEqual(sick_lbl, "Hours between doses")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_2_dose_hint_unclipped_and_layout_healthy_at_390x664_and_320x568(self) -> None:
        for w, h in ((390, 664), (320, 568)):
            for look in ("day", "night"):
                for count in (0, 1, 3):
                    meds = [
                        {"id": i + 1, "date": "2026-12-31", "time": f"1{i}:00", "name": ["Tylenol", "Motrin", "Benadryl"][i], "dose": "5 mL", "reason": "", "notes": "", "parent": "dad"}
                        for i in range(count)
                    ]
                    page, errors = self._new_page(w, h)
                    try:
                        seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1", "look": look, "meds": json.dumps(meds), "sick-days": "[]"})
                        page.evaluate("() => openSheet('meds')")
                        page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")
                        m = page.evaluate("""() => {
                            const body = document.getElementById('log-sheet-body');
                            const dose = document.getElementById('med-dose');
                            const hrs = document.getElementById('med-interval');
                            const lbl = document.getElementById('med-interval-label');
                            const dcs = getComputedStyle(dose);
                            const hcs = getComputedStyle(hrs);
                            const c = document.createElement('canvas').getContext('2d');
                            c.font = `500 14px ${dcs.fontFamily}`;
                            const dosePhW = Math.ceil(c.measureText(dose.placeholder).width);
                            const doseInnerW = Math.floor(dose.clientWidth - parseFloat(dcs.paddingLeft) - parseFloat(dcs.paddingRight));
                            c.font = `500 15px ${hcs.fontFamily}`;
                            const hrsPhW = Math.ceil(c.measureText(hrs.placeholder).width);
                            const hrsInnerW = Math.floor(hrs.clientWidth - parseFloat(hcs.paddingLeft) - parseFloat(hcs.paddingRight));
                            const sos = document.querySelector('#cmd-bar [data-tab=more]');
                            const sr = sos.getBoundingClientRect();
                            const hit = document.elementFromPoint(sr.left + sr.width / 2, sr.top + sr.height / 2);
                            return {
                                dosePh: dose.placeholder,
                                dosePhW,
                                doseInnerW,
                                hrsPh: hrs.placeholder,
                                hrsPhW,
                                hrsInnerW,
                                lblText: lbl.textContent.trim(),
                                lblClipped: lbl.scrollWidth > lbl.clientWidth + 1,
                                doseH: Math.round(dose.getBoundingClientRect().height),
                                hrsH: Math.round(hrs.getBoundingClientRect().height),
                                bodyOverflow: Math.max(0, body.scrollHeight - body.clientHeight),
                                sosUncovered: !!(hit && (hit === sos || sos.contains(hit))) && sr.bottom <= window.innerHeight + 1,
                            };
                        }""")
                        self.assertEqual(m["dosePh"], "Type dose from bottle…")
                        self.assertGreaterEqual(m["doseInnerW"], m["dosePhW"], f"Dose hint clipped at {w}x{h} {look} meds={count}: {m}")
                        self.assertEqual(m["hrsPh"], "From the label")
                        self.assertGreaterEqual(m["hrsInnerW"], m["hrsPhW"], f"Hours hint clipped at {w}x{h} {look} meds={count}: {m}")
                        self.assertEqual(m["lblText"], "Hours between doses (optional)")
                        self.assertFalse(m["lblClipped"], f"Hours label clipped at {w}x{h} {look} meds={count}: {m}")
                        self.assertGreaterEqual(m["doseH"], 44)
                        self.assertGreaterEqual(m["hrsH"], 44)
                        self.assertTrue(m["sosUncovered"], f"Emergency covered at {w}x{h} {look} meds={count}")
                        if w == 390 and count == 0:
                            self.assertLessEqual(m["bodyOverflow"], 40)
                        self.assertEqual(errors, [])
                    finally:
                        page.close()


if __name__ == "__main__":
    unittest.main()
