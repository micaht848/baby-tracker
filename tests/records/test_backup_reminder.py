"""Job 7 tests: Backup reminder, Settings status, and storage.persist()."""

import datetime
import pathlib
import sys
import unittest

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import LocalAppServer, SYNTHETIC_CHILD, seed_storage, dump_storage

APP_DIR = pathlib.Path(__file__).resolve().parents[2]


class BackupReminderTests(unittest.TestCase):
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

    def test_1_no_records_hides_reminder_and_settings_shows_no_backup_yet(self) -> None:
        page, errors = self._new_page()
        seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
        page.wait_for_timeout(100)
        self.assertEqual(page.locator("#backup-reminder").count(), 0)
        page.evaluate("() => showTab('settings')")
        page.locator("#set-row-data").click()
        self.assertIn("No backup yet", page.locator("#last-backup-status").inner_text())
        self.assertIn("Home Screen", page.locator("#set-body-data").inner_text())
        self.assertEqual(errors, [])

    def test_2_never_backed_up_with_records_shows_reminder_and_downloads(self) -> None:
        page, errors = self._new_page()
        seed_storage(
            page,
            self.server.url,
            {**SYNTHETIC_CHILD, "setup-done": "1", "moods": [{"id": 1, "emoji": "😄", "note": "", "date": "Dec 30, 2026", "time": "10:00 AM", "parent": "dad"}]},
        )
        page.wait_for_timeout(100)
        self.assertTrue(page.locator("#backup-reminder").is_visible())
        with page.expect_download():
            page.locator("#backup-now-btn").click()
        page.wait_for_timeout(100)
        st = dump_storage(page)
        self.assertIn("last-backup", st)
        self.assertEqual(page.locator("#backup-reminder").count(), 0)
        self.assertIn("Backup downloaded", page.locator("#undo-text").inner_text())
        self.assertEqual(errors, [])

    def test_3_13_days_hidden_15_days_shown(self) -> None:
        page, errors = self._new_page()
        now = datetime.datetime.now(datetime.timezone.utc)
        thirteen = (now - datetime.timedelta(days=13)).isoformat()
        fifteen = (now - datetime.timedelta(days=15)).isoformat()
        base = {**SYNTHETIC_CHILD, "setup-done": "1", "moods": [{"id": 1, "emoji": "🙂", "note": "", "date": "Dec 15, 2026", "time": "9:00 AM", "parent": "dad"}]}

        seed_storage(page, self.server.url, {**base, "last-backup": thirteen})
        page.wait_for_timeout(100)
        self.assertEqual(page.locator("#backup-reminder").count(), 0)

        seed_storage(page, self.server.url, {**base, "last-backup": fifteen})
        page.wait_for_timeout(100)
        self.assertTrue(page.locator("#backup-reminder").is_visible())
        self.assertEqual(errors, [])

    def test_4_not_now_snoozes_for_7_days(self) -> None:
        page, errors = self._new_page()
        seed_storage(
            page,
            self.server.url,
            {**SYNTHETIC_CHILD, "setup-done": "1", "moods": [{"id": 1, "emoji": "😄", "note": "", "date": "Dec 30, 2026", "time": "10:00 AM", "parent": "dad"}]},
        )
        page.wait_for_timeout(100)
        self.assertTrue(page.locator("#backup-reminder").is_visible())
        page.locator("#backup-later-btn").click()
        self.assertEqual(page.locator("#backup-reminder").count(), 0)
        st = dump_storage(page)
        self.assertIn("backup-later", st)
        self.assertGreater(int(st["backup-later"]), int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000) + 6 * 86400 * 1000)
        self.assertEqual(errors, [])

    def test_5_hidden_during_active_sick_day(self) -> None:
        page, errors = self._new_page()
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        seed_storage(
            page,
            self.server.url,
            {
                **SYNTHETIC_CHILD,
                "setup-done": "1",
                "moods": [{"id": 1, "emoji": "😄", "note": "", "date": "Dec 30, 2026", "time": "10:00 AM", "parent": "dad"}],
                "sick-days": [{"id": 10, "start": now, "end": None, "entries": []}],
            },
        )
        page.wait_for_timeout(100)
        self.assertEqual(page.locator("#backup-reminder").count(), 0)
        self.assertEqual(errors, [])

    def test_6_full_phone_handles_snooze_and_backup_gracefully(self) -> None:
        page, errors = self._new_page()
        seed_storage(
            page,
            self.server.url,
            {**SYNTHETIC_CHILD, "setup-done": "1", "moods": [{"id": 1, "emoji": "😄", "note": "", "date": "Dec 30, 2026", "time": "10:00 AM", "parent": "dad"}]},
        )
        page.wait_for_timeout(100)
        page.evaluate(
            """() => {
                let i = 0;
                for (const size of [500000, 100000, 10000, 1000, 100, 10]) {
                    const chunk = 'x'.repeat(size);
                    while (true) {
                        try { localStorage.setItem('__fill_' + i, chunk); i++; }
                        catch (e) { break; }
                    }
                }
            }"""
        )
        page.locator("#backup-later-btn").click()
        self.assertFalse(page.locator("#full-note").is_hidden())
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
