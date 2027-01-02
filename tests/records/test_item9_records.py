"""Item 9 — Records hub, Backup on Records, Dad check-in & 988/Veterans from Now."""

from __future__ import annotations

import json
import pathlib
import unittest
from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_storage

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
BEFORE_HTML = (REPO_ROOT / "results" / "before-pocket-deck" / "index.html").read_text(encoding="utf-8")


class Item9RecordsTests(unittest.TestCase):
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

    def _full_seed(self) -> dict[str, object]:
        data = full_synthetic_dataset()
        data["coparent-label"] = "Alex"
        data["dad-habits"] = {"2026-12-31": ["present"]}
        return data

    def test_1_every_user_data_key_screen_reachable_in_at_most_two_taps_and_shows_saved_record(self) -> None:
        page, errors = self._new_page()
        try:
            seed_storage(page, self.server.url, self._full_seed())
            # From Now, Tap 1 = Records, Tap 2 = tile -> verify saved record visible
            checks = [
                ("meds", "Children's Tylenol", "#med-tab-history"),
                ("sick", "101.2", None),
                ("doctor", "Dr. Rivera", None),
                ("growth", "38.5", None),
                ("vaccines", "Flu shot", None),
                ("bedtime", "Bath", None),
                ("potty", "Last: pee in the potty", None),
                ("meals", "Week of Dec 28", None),
                ("mood", "Loved the park slides", "#mood-tab-history"),
                ("journal", "Sam counted to ten on the porch steps.", None),
                ("calendar", "Library storytime", None),
                ("milestones", "All done", None),
                ("dad", "Patience at bedtime paid off.", None),
                ("play", "Cardboard ramp", None),
                ("packing", "Day bag", None),
                ("emergency", "Plan ID: TEST-0001", None),
                ("timeline", "Sam counted to ten on the porch steps.", None),
                ("settings", "This phone belongs to", None),
            ]
            for tab_id, expected_text, sub_tab in checks:
                page.locator('button.group-btn[data-group="child"]').click()
                page.wait_for_function("() => document.getElementById('child-hub').classList.contains('active')")
                tile = page.locator(f'#child-hub-list button[data-rec-tab="{tab_id}"]')
                self.assertEqual(tile.count(), 1, f"Missing Records tile for {tab_id}")
                tile.click()
                page.wait_for_function(f"() => document.getElementById('{tab_id}').classList.contains('active')")
                if sub_tab:
                    page.locator(sub_tab).click()
                body = page.locator(f"#{tab_id}").inner_text()
                self.assertIn(expected_text, body, f"Tab {tab_id} missing expected record {expected_text!r}")
                self.assertTrue(page.locator("#cmd-bar [data-tab=more]").is_visible())

            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_2_backup_and_restore_from_records_page_round_trips_every_key_and_shows_last_backup(self) -> None:
        page, errors = self._new_page()
        try:
            seed = self._full_seed()
            seed_storage(page, self.server.url, seed)
            page.locator('button.group-btn[data-group="child"]').click()
            self.assertEqual(page.locator("#records-last-backup-status").inner_text().strip(), "No backup yet")

            with page.expect_download() as dl_info:
                page.locator("#records-backup-btn").click()
            dl = dl_info.value
            backup_bytes = pathlib.Path(dl.path()).read_bytes()
            self.assertTrue(page.locator("#records-last-backup-status").inner_text().strip().startswith("Last backup:"))

            # Wipe everything, reload, restore via Records page after skipping setup
            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")
            page.locator("#setup-other-btn").click()
            page.locator("#setup-skip-btn").click()
            page.wait_for_function("() => document.getElementById('child-setup').hidden")
            page.locator('button.group-btn[data-group="child"]').click()
            page.locator("#records-restore-input").set_input_files({
                "name": "dad-backup.json",
                "mimeType": "application/json",
                "buffer": backup_bytes,
            })
            page.locator("#records-restore button.save-btn").click()
            page.wait_for_function("() => localStorage.getItem('child-name') === 'Sam'")

            restored = page.evaluate("() => { const o = {}; for (const k of Object.keys(localStorage)) o[k] = localStorage.getItem(k); return o; }")
            for k, v in seed.items():
                expected = v if isinstance(v, str) else json.dumps(v)
                self.assertEqual(restored.get(k), expected, f"Key {k!r} did not round-trip through Records backup/restore")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_3_dad_checkin_one_tap_from_now_and_988_veterans_links_unchanged_from_before_pocket_deck(self) -> None:
        page, errors = self._new_page()
        try:
            seed_storage(page, self.server.url, {"setup-done": "1", "child-name": "Leo", "child-birth": "2023-05-15", "child-pronoun": "he"})
            # Tap 1 from Now: Dad check-in AND 988/Veterans links visible immediately on Check-in
            page.locator("#home-dad-btn").click()
            page.wait_for_function("() => document.getElementById('dad').classList.contains('active')")
            self.assertTrue(page.locator("#dad-checkin-card").is_visible())
            self.assertTrue(page.locator("#dad-checkin-support-card").is_visible())

            expected_links = [
                ("now-sup-988", "tel:988", "988 · Call or text, 24/7 (US)"),
                ("now-sup-vcl-call", "tel:988", "Veterans Crisis Line · Dial 988, then press 1 (family can use it too)"),
                ("now-sup-vcl-text", "sms:838255", "Veterans Crisis Line · Text 838255"),
                ("now-sup-va-course", "https://www.veterantraining.va.gov/parenting/", "VA Parenting for Veterans · Free, anonymous, no account"),
                ("now-sup-psi", "tel:18009444773", "1-800-944-4773 · Postpartum Support International (help for dads too)"),
            ]
            for el_id, href, text in expected_links:
                self.assertIn(f'href="{href}"', BEFORE_HTML)
                self.assertIn(text, BEFORE_HTML)
                loc = page.locator(f"#{el_id}")
                self.assertTrue(loc.is_visible(), f"#{el_id} not visible 1 tap from Now")
                self.assertEqual(loc.get_attribute("href"), href)
                self.assertIn(text, loc.inner_text())

            # Zero duplicate DOM IDs
            dups = page.evaluate("""() => {
                const seen = new Set(), dup = [];
                for (const el of document.querySelectorAll('[id]')) {
                    if (seen.has(el.id)) dup.push(el.id);
                    seen.add(el.id);
                }
                return dup;
            }""")
            self.assertEqual(dups, [], f"Duplicate DOM IDs: {dups}")

            # Save a check-in and verify exact shape [{at, mood}]
            page.locator("#dad-checkin-card .checkin-btn").first.click()
            saved = page.evaluate("() => JSON.parse(localStorage.getItem('dad-checkins') || '[]')")
            self.assertEqual(len(saved), 1)
            self.assertIn("at", saved[0])
            self.assertIn("mood", saved[0])

            # Emergency 1 tap away from Now, Records, and Dad
            for nav_fn in ("showGroup('week')", "showGroup('child')", "showTab('dad')"):
                page.evaluate(f"() => {nav_fn}")
                self.assertTrue(page.locator("#cmd-bar [data-tab=more]").is_visible())
                page.evaluate("() => showTab('emergency')")
                self.assertTrue(page.locator("#emergency").is_visible())
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_4_home_scroll_unchanged_and_records_no_horizontal_overflow(self) -> None:
        for w, h in ((390, 664), (320, 568)):
            page, errors = self._new_page(w, h)
            try:
                seed = self._full_seed()
                seed["sick-days"] = []
                seed["last-backup"] = "2026-12-31T12:00:00.000Z"
                seed_storage(page, self.server.url, seed)
                page.wait_for_function("() => document.querySelectorAll('#thisweek .home-hero').length > 0")
                if w == 390:
                    sc = page.evaluate("() => ({v: Math.max(0, document.documentElement.scrollHeight - window.innerHeight), h: Math.max(0, document.documentElement.scrollWidth - window.innerWidth)})")
                    self.assertEqual(sc["v"], 0, f"Home vertical scroll at 390x664: {sc}")
                    self.assertEqual(sc["h"], 0, f"Home horizontal overflow at 390x664: {sc}")

                # Records page: zero horizontal overflow
                page.locator('button.group-btn[data-group="child"]').click()
                page.wait_for_function("() => document.getElementById('child-hub').classList.contains('active')")
                rec_h = page.evaluate("() => Math.max(0, document.documentElement.scrollWidth - window.innerWidth)")
                self.assertEqual(rec_h, 0, f"Records horizontal overflow at {w}x{h}: {rec_h}")
                self.assertEqual(errors, [])
            finally:
                page.close()


if __name__ == "__main__":
    unittest.main()
