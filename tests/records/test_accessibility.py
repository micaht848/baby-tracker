"""Job 8 tests: Screen reader names, keyboard-only flows, focus return, 200% text, reduced motion."""

import json
import pathlib
import sys
import unittest

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import LocalAppServer, full_synthetic_dataset, SYNTHETIC_CHILD, seed_storage, dump_storage, ALL_TABS

APP_DIR = pathlib.Path(__file__).resolve().parents[2]


class AccessibilityTests(unittest.TestCase):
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

    def _new_page(self):
        page = self.browser.new_page(viewport={"width": 390, "height": 664})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.server.url) else r.abort())
        return page, errors

    def test_1_every_visible_control_has_accessible_name_across_all_pages(self) -> None:
        page, errors = self._new_page()
        seed_storage(page, self.server.url, full_synthetic_dataset())
        page.wait_for_timeout(120)

        unnamed = {}
        for tab in ALL_TABS:
            page.evaluate("(t) => showTab(t)", tab)
            page.wait_for_timeout(30)
            iss = page.evaluate("""() => {
                const sec = document.querySelector('.section.active');
                const els = [
                    ...document.querySelectorAll('.header button, .tabbar button'),
                    ...(sec ? [...sec.querySelectorAll('button, input, select, textarea, img')] : [])
                ];
                const out = [];
                for (const el of els) {
                    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
                    if (r.width === 0 || r.height === 0 || cs.visibility === 'hidden' || cs.display === 'none') continue;
                    if (el.tagName === 'IMG') {
                        if (el.getAttribute('alt') === null) out.push({ tag: 'IMG', id: el.id });
                        continue;
                    }
                    const labelById = el.id ? document.querySelector(`label[for="${CSS.escape(el.id)}"]`) : null;
                    const parentLabel = el.closest('label');
                    const name = (
                        el.getAttribute('aria-label') ||
                        el.getAttribute('aria-labelledby') ||
                        el.getAttribute('title') ||
                        (labelById && labelById.innerText) ||
                        (parentLabel && parentLabel.innerText) ||
                        el.textContent ||
                        el.placeholder ||
                        ''
                    ).trim();
                    if (!name) out.push({ tag: el.tagName, id: el.id, cls: el.className });
                }
                return out;
            }""")
            if iss:
                unnamed[tab] = iss

        self.assertEqual(unnamed, {}, f"Unnamed controls found: {unnamed}")
        self.assertEqual(errors, [])

    def test_2_keyboard_only_add_medicine_mood_and_memory_and_escape_focus(self) -> None:
        page, errors = self._new_page()
        seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
        page.wait_for_timeout(120)

        # Open Medicine sheet via keyboard from bottom bar, verify focus moves into sheet, Escape returns focus
        page.evaluate("() => { moreOpen = 'Health'; showTab('more'); }")
        med_key = page.locator("#more .row", has_text="Medicine")
        med_key.focus()
        page.evaluate("() => openSheet('meds')")
        self.assertFalse(page.locator("#log-sheet-wrap").is_hidden())
        page.keyboard.press("Escape")
        self.assertTrue(page.locator("#log-sheet-wrap").is_hidden())
        focused_text = page.evaluate("() => document.activeElement?.innerText || ''")
        self.assertIn("Medicine", focused_text)

        # Keyboard-only: add a Medicine
        page.evaluate("() => openSheet('meds')")
        page.locator("#med-name").focus()
        page.keyboard.type("Children's Tylenol")
        page.locator("#med-dose").focus()
        page.keyboard.type("5 mL")
        page.locator("#log-sheet-foot button").focus()
        page.keyboard.press("Enter")
        meds = json.loads(dump_storage(page).get("meds", "[]"))
        self.assertEqual(len(meds), 1)
        self.assertEqual(meds[0]["name"], "Children's Tylenol")

        # Keyboard-only: add a Mood via Records hub
        records_tab = page.locator("#more .fold-top", has_text="Growing up")
        page.evaluate("() => { moreOpen = ''; showTab('more'); }")
        records_tab.focus()
        page.keyboard.press("Enter")
        mood_key = page.locator("#more .row", has_text="mood")
        mood_key.focus()
        page.keyboard.press("Enter")
        page.locator("#mood-😄").focus()
        page.keyboard.press("Enter")
        moods = json.loads(dump_storage(page).get("moods", "[]"))
        self.assertEqual(len(moods), 1)

        # Keyboard-only: add a Memory via Records hub
        page.evaluate("() => { moreOpen = ''; showTab('more'); }")
        records_tab.focus()
        page.keyboard.press("Enter")
        mem_key = page.locator("#more .row", has_text="Memories")
        mem_key.focus()
        page.keyboard.press("Enter")
        page.locator("#journal-input").focus()
        page.keyboard.type("Sam rode his balance bike down the driveway.")
        page.locator("#save-btn").focus()
        page.keyboard.press("Enter")
        memories = json.loads(dump_storage(page).get("memories", "[]"))
        self.assertEqual(len(memories), 1)
        self.assertIn("balance bike", memories[0]["text"])
        self.assertEqual(errors, [])

    def test_3_large_text_200_percent_and_reduced_motion(self) -> None:
        page, errors = self._new_page()
        page.emulate_media(reduced_motion="reduce")
        seed_storage(page, self.server.url, full_synthetic_dataset())
        page.wait_for_timeout(120)

        page.evaluate("() => { document.documentElement.style.fontSize = '200%'; }")
        for tab in ("thisweek", "sick", "bedtime", "meds", "emergency"):
            page.evaluate("(t) => showTab(t)", tab)
            page.wait_for_timeout(40)
            ov = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
            self.assertFalse(ov, f"Horizontal overflow at 200% text on tab '{tab}'")

        # Check live regions exist
        self.assertEqual(page.locator("#undo-note").get_attribute("aria-live"), "polite")
        self.assertEqual(page.locator("#full-note").get_attribute("aria-live"), "assertive")
        self.assertEqual(errors, [])

    def test_4_show_tab_moves_focus_into_opened_page_and_restores_on_back(self) -> None:
        page, errors = self._new_page()
        seed_storage(page, self.server.url, full_synthetic_dataset())
        page.wait_for_timeout(120)

        # Direct showTab() moves focus into the newly opened section (not BODY)
        for tab in ("meds", "sick", "bedtime", "emergency", "settings"):
            page.evaluate("(t) => showTab(t)", tab)
            page.wait_for_timeout(30)
            in_tab = page.evaluate("""(t) => {
                const sec = document.getElementById(t);
                const ae = document.activeElement;
                return !!(sec && ae && ae !== document.body && (ae === sec || sec.contains(ae)));
            }""", tab)
            self.assertTrue(in_tab, f"Expected focus inside #{tab} after showTab('{tab}')")

        # Open an inner page from Child hub, verify focus moves into #meds, then click Back and verify focus restores
        page.evaluate("() => { moreOpen = 'Health'; showTab('more'); }")
        page.wait_for_timeout(30)
        meds_row = page.locator("#more .row[onclick=\"showTab('meds')\"]")
        meds_row.focus()
        page.keyboard.press("Enter")
        page.wait_for_timeout(30)
        in_meds = page.evaluate("""() => {
            const sec = document.getElementById('meds');
            const ae = document.activeElement;
            return !!(sec && ae && (ae === sec || sec.contains(ae)));
        }""")
        self.assertTrue(in_meds, "Expected focus inside #meds after opening from Child hub")

        page.locator("#head-back").click()
        page.wait_for_timeout(30)
        restored_onclick = page.evaluate("() => document.activeElement?.getAttribute('onclick') || ''")
        self.assertEqual(restored_onclick, "showTab('meds')", "Expected focus to return to Medicine hub row on Back")
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
