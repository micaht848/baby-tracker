"""Item 15: Night-mode red text contrast (#f87171) while keeping Emergency button & day look unchanged."""

from __future__ import annotations

import json
import unittest

from playwright.sync_api import sync_playwright

from tests.records.helpers import (
    APP_DIR,
    LocalAppServer,
    full_synthetic_dataset,
    install_network_guard,
    seed_storage,
)


def _rgb_to_hex(rgb_str: str) -> str:
    nums = [int(x.strip()) for x in rgb_str.replace("rgba(", "").replace("rgb(", "").replace(")", "").split(",")[:3]]
    return "#{:02x}{:02x}{:02x}".format(*nums)


def _luminance(hex_c: str) -> float:
    r, g, b = [int(hex_c[i : i + 2], 16) / 255.0 for i in (1, 3, 5)]
    def chan(v: float) -> float:
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def _contrast(fg_hex: str, bg_hex: str) -> float:
    l1, l2 = sorted((_luminance(fg_hex), _luminance(bg_hex)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


class TestItem15NightRed(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = LocalAppServer(APP_DIR).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls.pw.stop()
        cls.server.stop()

    def _measure_el(self, page, selector: str) -> tuple[str, str, float]:
        fg_rgb, bg_rgb = page.evaluate(
            """(sel) => {
                const el = document.querySelector(sel);
                if (!el) return null;
                const fg = getComputedStyle(el).color;
                let cur = el, bg = 'rgb(7, 5, 4)';
                while (cur && cur.nodeType === 1) {
                    const c = getComputedStyle(cur).backgroundColor;
                    if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') { bg = c; break; }
                    cur = cur.parentElement;
                }
                return [fg, bg];
            }""",
            selector,
        )
        fg_hex, bg_hex = _rgb_to_hex(fg_rgb), _rgb_to_hex(bg_rgb)
        return fg_hex, bg_hex, _contrast(fg_hex, bg_hex)

    def _seed_common(self, page, look: str) -> None:
        visits = json.dumps([
            {"id": 1, "date": "2026-12-30", "type": "sick", "doctor": "Dr. Rivera", "notes": "Ear check", "parent": "dad"}
        ])
        seed_storage(
            page,
            self.server.url,
            {
                **full_synthetic_dataset(),
                "setup-done": "1",
                "visits": visits,
                "sick-days": "[]",
                "look": look,
            },
        )
        page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")

    def test_1_night_red_text_is_f87171_and_passes_wcag_aa(self) -> None:
        ctx = self.browser.new_context(viewport={"width": 390, "height": 664})
        install_network_guard(ctx, self.server.port)
        page = ctx.new_page()
        try:
            self._seed_common(page, "night")

            # 1. Sick day "Call 911 or go to the ER if he has" (.lbl.r)
            page.evaluate("() => showTab('sick')")
            call911_text = page.locator("#sick .lbl.r").first.inner_text().strip()
            self.assertIn("CALL 911 OR GO TO THE ER", call911_text.upper())
            fg, bg, ratio = self._measure_el(page, "#sick .lbl.r")
            self.assertEqual(fg, "#f87171")
            self.assertGreaterEqual(ratio, 4.5, f".lbl.r contrast {ratio:.2f} on {bg}")

            # 2. Medicine sheet error (.field-err)
            page.locator("#cmd-meds").click()
            page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")
            page.locator("#med-name").fill("")
            page.locator("#med-sheet-save").click()
            self.assertTrue(page.locator("#med-error").inner_text().strip())
            fg, bg, ratio = self._measure_el(page, "#med-error")
            self.assertEqual(fg, "#f87171")
            self.assertGreaterEqual(ratio, 4.5, f".field-err contrast {ratio:.2f} on {bg}")
            page.locator("#log-sheet-close").click()

            # 3. Doctor sick visit tag (.visit-tag.sick)
            page.evaluate("() => showTab('doctor')")
            fg, bg, ratio = self._measure_el(page, ".visit-tag.sick")
            self.assertEqual(fg, "#f87171")
            self.assertGreaterEqual(ratio, 4.5, f".visit-tag.sick contrast {ratio:.2f} on {bg}")

            # 4. .field-error, .j-status.err, #photo-error, #contact-delete, #meal-error
            page.evaluate("() => showTab('settings')")
            for sel in ("#photo-error", "#contact-delete"):
                fg, bg, ratio = self._measure_el(page, sel)
                self.assertEqual(fg, "#f87171", f"{sel} fg={fg}")
                self.assertGreaterEqual(ratio, 4.5, f"{sel} contrast {ratio:.2f} on {bg}")

            page.evaluate("() => showTab('meals')")
            if page.locator("#meal-error").count():
                fg, bg, ratio = self._measure_el(page, "#meal-error")
                self.assertEqual(fg, "#f87171")
                self.assertGreaterEqual(ratio, 4.5)

            for cls_name in ("field-error", "j-status err"):
                fg, bg = page.evaluate(
                    """(cls) => {
                        const d = document.createElement('div');
                        d.className = cls;
                        d.textContent = 'Sample error';
                        document.querySelector('.card')?.appendChild(d);
                        const fg = getComputedStyle(d).color;
                        const bg = getComputedStyle(d.parentElement).backgroundColor;
                        d.remove();
                        return [fg, bg];
                    }""",
                    cls_name,
                )
                fg_h, bg_h = _rgb_to_hex(fg), _rgb_to_hex(bg)
                self.assertEqual(fg_h, "#f87171", f".{cls_name} fg={fg_h}")
                self.assertGreaterEqual(_contrast(fg_h, bg_h), 4.5)

            # 5. Emergency button (#sos-btn) untouched
            sos_bg, sos_fg = page.evaluate(
                "() => { const s = getComputedStyle(document.getElementById('sos-btn')); return [s.backgroundColor, s.color]; }"
            )
            self.assertEqual(_rgb_to_hex(sos_bg), "#dc2626")
            self.assertEqual(_rgb_to_hex(sos_fg), "#ffffff")
        finally:
            ctx.close()

    def test_2_day_look_colors_unchanged(self) -> None:
        ctx = self.browser.new_context(viewport={"width": 390, "height": 664})
        install_network_guard(ctx, self.server.port)
        page = ctx.new_page()
        try:
            self._seed_common(page, "day")
            page.evaluate("() => showTab('sick')")
            fg, _, _ = self._measure_el(page, "#sick .lbl.r")
            self.assertEqual(fg, "#dc2626")

            page.locator("#cmd-meds").click()
            page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")
            page.locator("#med-name").fill("")
            page.locator("#med-sheet-save").click()
            fg, _, _ = self._measure_el(page, "#med-error")
            self.assertEqual(fg, "#dc2626")
            page.locator("#log-sheet-close").click()

            page.evaluate("() => showTab('doctor')")
            fg, _, _ = self._measure_el(page, ".visit-tag.sick")
            self.assertEqual(fg, "#dc2626")

            sos_bg, sos_fg = page.evaluate(
                "() => { const s = getComputedStyle(document.getElementById('sos-btn')); return [s.backgroundColor, s.color]; }"
            )
            self.assertEqual(_rgb_to_hex(sos_bg), "#dc2626")
            self.assertEqual(_rgb_to_hex(sos_fg), "#ffffff")
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
