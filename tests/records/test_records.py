"""Job 1: Automated Playwright tests proving saved family records survive.

Covers:
1. Every key in docs/app-guide.md survives opening every page.
2. Update from previous-version/index.html to app/index.html at the same address.
3. Older record shapes and empty lists render without breaking any page.
4. Backup download, full wipe, restore (exact key match), and broken-file refusal.
5. Full phone (localStorage quota exceeded) warns and preserves older records.
6. Delete and Undo restores medicine, mood, and sick day entries to their original index.
"""

from __future__ import annotations

import json
import pathlib
import tempfile
import unittest

from playwright.sync_api import sync_playwright

from helpers import (
    ALL_TABS,
    APP_DIR,
    PREVIOUS_VERSION_DIR,
    SELECTORS,
    SYNTHETIC_CHILD,
    LocalAppServer,
    dump_storage,
    full_synthetic_dataset,
    install_network_guard,
    seed_storage,
)


class RecordsSurvivalTests(unittest.TestCase):
    server: LocalAppServer
    pw: object
    browser: object

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = LocalAppServer(APP_DIR).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.browser.close()
        cls.pw.stop()
        cls.server.stop()

    def _new_page(self):
        context = self.browser.new_context(
            viewport={"width": 390, "height": 844},
            accept_downloads=True,
        )
        install_network_guard(context, self.server.port)
        page = context.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        self.addCleanup(context.close)
        return page, errors

    def test_1_every_key_survives_opening_every_page(self) -> None:
        """All 46 keys from app-guide.md survive opening every page without loss or unintended rewrite."""
        self.server.set_index(APP_DIR / "index.html")
        page, errors = self._new_page()
        dataset = full_synthetic_dataset()
        seed_storage(page, self.server.url, dataset)
        before = dump_storage(page)

        for tab in ALL_TABS:
            page.evaluate("(t) => showTab(t)", tab)

        after = dump_storage(page)
        self.assertEqual(errors, [], f"Uncaught page errors while visiting all tabs: {errors}")

        # Keys that the app intentionally updates/populates only if absent were seeded above;
        # verify zero keys were lost and zero values were altered unexpectedly.
        missing = set(before.keys()) - set(after.keys())
        self.assertEqual(missing, set(), f"Keys lost after opening all pages: {missing}")

        changed = {k: (before[k], after[k]) for k in before if before[k] != after[k]}

        # Intentional on-purpose updates when opening every page:
        # 1. 'ai-used': opening research/toys/tips/home with ai-share='yes' calls /api/ai and increments today's count.
        # 2. 'sleep-log': opening bedtime calls tonight() which appends a blank stub for tonight while keeping prior nights intact.
        intentional_keys = {"ai-used", "sleep-log"}
        unexpected = set(changed.keys()) - intentional_keys
        self.assertEqual(unexpected, set(), f"Unexpectedly modified keys after opening all pages: {unexpected}")

        if "ai-used" in changed:
            ai_after = json.loads(after["ai-used"])
            self.assertGreaterEqual(ai_after["n"], 1)
            self.assertIn("day", ai_after)

        if "sleep-log" in changed:
            sl_before = json.loads(before["sleep-log"])
            sl_after = json.loads(after["sleep-log"])
            # Every previously saved night must remain intact at the start of the list
            self.assertEqual(sl_after[: len(sl_before)], sl_before)
            self.assertEqual(len(sl_after), len(sl_before) + 1)
            self.assertIn("night", sl_after[-1])

    def test_2_update_from_previous_version_preserves_records_and_migrations(self) -> None:
        """Records created in previous-version/index.html survive upgrading to app/index.html at the same URL."""
        prev_index = PREVIOUS_VERSION_DIR / "index.html"
        self.assertTrue(prev_index.is_file(), f"Missing {prev_index}")

        page, errors = self._new_page()
        self.server.set_index(prev_index)

        # Seed records into previous-version at the same origin (including pre-CDC milestones & weekly-done)
        nudges = json.loads((APP_DIR / "nudges.json").read_text(encoding="utf-8"))
        expected_nudge_title = nudges["nudges"][0]["title"]

        prev_data = {
            **SYNTHETIC_CHILD,
            "dad-name": "Alex",
            "setup-done": "1",
            "currentParent": "dad",
            "meds": [
                {
                    "id": 1700001001,
                    "date": "2026-12-28",
                    "time": "14:00",
                    "name": "Children's Tylenol",
                    "dose": "5 mL",
                    "reason": "Fever",
                    "notes": "From old app",
                    "parent": "dad",
                }
            ],
            "sick-days": [
                {
                    "id": 1700001002,
                    "start": "2026-12-28T12:00:00.000Z",
                    "end": None,
                    "entries": [
                        {"at": "2026-12-28T13:00:00.000Z", "parent": "dad", "kind": "temp", "value": 100.8}
                    ],
                }
            ],
            # Old pre-CDC milestone format (no ms-version): band "3", old index 1 -> new band "3", index 6
            "ms-data-all": {
                "3": {
                    "1": {"done": True, "date": "2026-10-05", "note": "Pedals tricycle well"}
                }
            },
            "growth": [
                {"id": 1700001003, "date": "2026-12-10", "height": 38, "weight": 33, "ageLabel": "3y 5m", "notes": "Old growth", "parent": "dad"}
            ],
            "visits": [
                {"id": 1700001004, "date": "2026-12-10", "doctor": "Dr. Kim", "reason": "Wellness", "notes": "All good", "parent": "dad"}
            ],
            "moods": [
                {"id": 1700001005, "emoji": "🙂", "note": "Calm morning", "date": "Dec 28, 2026", "time": "9:00 AM", "parent": "dad"}
            ],
            "memories": [
                {"id": 1700001006, "text": "Built a fort with blankets.", "date": "Dec 28, 2026", "age": "3y6m", "photo": None, "parent": "dad"}
            ],
            "weekly-done": {
                "2026-12-21": {"idx": 0, "note": "Did it together", "parent": "dad", "at": "2026-12-22T18:00:00.000Z"}
            },
            "weekly-start": "2026-12-21",
            "contacts": [
                {"id": 1700001007, "name": "Nurse Hotline", "phone": "555-0199", "notes": "24/7"}
            ],
            "insurance": "Legacy Plan 999",
        }

        seed_storage(page, self.server.url, prev_data)
        # Wait briefly for previous-version init
        page.wait_for_timeout(150)

        # Now swap the server to the new app/index.html at the EXACT SAME URL
        self.server.set_index(APP_DIR / "index.html")
        page.reload(wait_until="domcontentloaded")
        page.wait_for_timeout(200)

        self.assertEqual(errors, [], f"Uncaught errors after upgrade: {errors}")

        # Verify each record shows on its page
        page.evaluate("() => showTab('meds')")
        self.assertIn("Children's Tylenol", page.locator(SELECTORS["med_list"]).inner_text())

        page.evaluate("() => showTab('sick')")
        self.assertIn("100.8", page.locator(SELECTORS["sick_content"]).inner_text())

        page.evaluate("() => showTab('growth')")
        self.assertIn("38", page.locator("#growth").inner_text())

        page.evaluate("() => showTab('doctor')")
        self.assertIn("Dr. Kim", page.locator("#doctor").inner_text())

        page.evaluate("() => showTab('mood')")
        self.assertIn("Calm morning", page.locator(SELECTORS["mood_list"]).inner_text())

        page.evaluate("() => showTab('journal')")
        self.assertIn("Built a fort with blankets.", page.locator(SELECTORS["memories_list"]).inner_text())

        page.evaluate("() => showTab('emergency')")
        self.assertIn("Nurse Hotline", page.locator("#emergency").inner_text())

        # Verify old milestone tick migrated to Yes with its date and note, and backup kept
        storage = dump_storage(page)
        self.assertEqual(storage.get("ms-version"), "cdc-2022")
        self.assertIn("ms-data-before-cdc", storage)
        migrated_ms = json.loads(storage["ms-data-all"])
        # Old ["3", 1] maps to ["3", 6]
        self.assertIn("6", migrated_ms.get("3", {}))
        self.assertTrue(migrated_ms["3"]["6"].get("done"))
        self.assertEqual(migrated_ms["3"]["6"].get("date"), "2026-10-05")
        self.assertEqual(migrated_ms["3"]["6"].get("note"), "Pedals tricycle well")

        page.evaluate("() => showTab('milestones')")
        ms_text = page.locator("#milestones").inner_text()
        self.assertIn("Yes", ms_text)

        # Verify finished week kept its title from nudges.json
        page.evaluate("() => showTab('timeline')")
        # Check weekly-done is preserved and its nudge title matches nudges.json
        weekly_done = json.loads(storage["weekly-done"])
        self.assertEqual(weekly_done["2026-12-21"]["idx"], 0)
        page.evaluate("() => showTab('dad')")
        # Confirm nudge title is intact in app memory
        actual_title = page.evaluate("() => (NUDGES && NUDGES[0] && NUDGES[0].title) || ''")
        self.assertEqual(actual_title, expected_nudge_title)

    def test_3_older_shapes_and_empty_lists_do_not_break_any_page(self) -> None:
        """Older record shapes (no-time med, flag-only milestone, no-id memory, packing-3) & empty lists work."""
        self.server.set_index(APP_DIR / "index.html")
        page, errors = self._new_page()

        # Part A: Older shapes
        older_data = {
            **SYNTHETIC_CHILD,
            "setup-done": "1",
            "meds": [
                {"id": 1700002001, "date": "2026-12-20", "name": "Ibuprofen", "dose": "5 mL", "parent": "dad"}
            ],
            "ms-version": "cdc-2022",
            "ms-data-all": {"3": {"0": {"flag": True}}},
            "memories": [
                {"text": "This week: Read &amp; talked about trucks", "date": "Dec 20, 2026", "age": "3y6m", "parent": "dad"}
            ],
            "packing-3": {"0": True},
        }
        seed_storage(page, self.server.url, older_data)

        for tab in ALL_TABS:
            page.evaluate("(t) => showTab(t)", tab)

        self.assertEqual(errors, [], f"Errors with older shapes: {errors}")

        # Verify old memory decoded escaped HTML entities and rendered without id
        page.evaluate("() => showTab('journal')")
        self.assertIn("Read & talked about trucks", page.locator(SELECTORS["memories_list"]).inner_text())

        # Verify old packing-3 migrated into pack-lists
        storage = dump_storage(page)
        self.assertIn("pack-lists", storage)
        pack_lists = json.loads(storage["pack-lists"])
        self.assertTrue(len(pack_lists) >= 1)

        # Verify medicine with no time rendered safely
        page.evaluate("() => showTab('meds')")
        self.assertIn("Ibuprofen", page.locator(SELECTORS["med_list"]).inner_text())

        # Part B: Empty lists for every record kind
        empty_data = {
            **SYNTHETIC_CHILD,
            "setup-done": "1",
            "ms-version": "cdc-2022",
            "ms-data-all": {},
            "meds": [],
            "sick-days": [],
            "growth": [],
            "visits": [],
            "vaccines": {},
            "moods": [],
            "memories": [],
            "weekly-done": {},
            "sleep-log": [],
            "potty-log": [],
            "potty-ready": {},
            "events": [],
            "meal-history": [],
            "meal-keepers": [],
            "food-log": {},
            "contacts": [],
            "dad-checkins": [],
            "dad-goals": [],
            "dad-notes": [],
            "dad-moments-seen": [],
        }
        seed_storage(page, self.server.url, empty_data)
        for tab in ALL_TABS:
            page.evaluate("(t) => showTab(t)", tab)

        self.assertEqual(errors, [], f"Errors with empty lists: {errors}")

    def test_4_backup_wipe_restore_and_reject_broken_file(self) -> None:
        """Download backup, wipe everything, reject broken file, restore valid backup with exact key match."""
        self.server.set_index(APP_DIR / "index.html")
        page, errors = self._new_page()
        dataset = full_synthetic_dataset()
        seed_storage(page, self.server.url, dataset)
        page.wait_for_timeout(150)

        # Open Settings and capture pre-backup storage snapshot
        page.evaluate("() => showTab('settings')")
        expected_storage = dump_storage(page)

        # Download backup (open "Your data & backup" row in Settings)
        page.locator("#set-row-data").click()
        with page.expect_download() as dl_info:
            page.locator(SELECTORS["download_backup_btn"]).click()
        download = dl_info.value
        with tempfile.TemporaryDirectory() as tmpdir:
            backup_path = pathlib.Path(tmpdir) / download.suggested_filename
            download.save_as(str(backup_path))
            backup_obj = json.loads(backup_path.read_text(encoding="utf-8"))
            self.assertEqual(backup_obj.get("app"), "dad-tracker")
            self.assertEqual(set(backup_obj["raw"].keys()), set(expected_storage.keys()))

            # Test rejecting a broken file while data exists in Settings
            before_broken = dump_storage(page)
            self.assertIn("last-backup", before_broken)
            broken_path = pathlib.Path(tmpdir) / "broken.json"
            broken_path.write_text('{"app":"other","raw":{"meds":"[]"}}', encoding="utf-8")
            page.locator(SELECTORS["settings_restore_input"]).set_input_files(str(broken_path))
            page.wait_for_timeout(100)
            self.assertIn("Nothing was changed", page.locator(SELECTORS["settings_restore_box"]).inner_text())
            self.assertEqual(dump_storage(page), before_broken)

            # Wipe everything (open "Start over" row, then two taps)
            page.locator("#set-row-wipe").click()
            page.locator(SELECTORS["wipe_btn"]).click()
            with page.expect_navigation():
                page.locator(SELECTORS["wipe_btn"]).click()
            page.wait_for_load_state("domcontentloaded")
            self.assertEqual(dump_storage(page), {})

            # Also verify malformed JSON is refused on the setup screen
            corrupt_path = pathlib.Path(tmpdir) / "corrupt.json"
            corrupt_path.write_text("{not valid json", encoding="utf-8")
            page.locator(SELECTORS["setup_restore_input"]).set_input_files(str(corrupt_path))
            page.wait_for_timeout(100)
            self.assertIn("Nothing was changed", page.locator(SELECTORS["setup_restore_box"]).inner_text())
            self.assertEqual(dump_storage(page), {})

            # Restore the valid backup from the setup screen
            page.locator(SELECTORS["setup_restore_input"]).set_input_files(str(backup_path))
            page.wait_for_timeout(100)
            with page.expect_navigation():
                page.locator(SELECTORS["replace_backup_btn"]).click()
            page.wait_for_load_state("domcontentloaded")
            page.wait_for_timeout(150)

        restored_storage = dump_storage(page)
        self.assertEqual(errors, [], f"Uncaught errors during backup/restore: {errors}")
        self.assertEqual(restored_storage, expected_storage, "Restored keys/values did not match backup exactly!")

    def test_5_full_phone_shows_warning_and_keeps_older_records(self) -> None:
        """When localStorage is full, saving med/memory/mood shows #full-note and leaves older records intact."""
        self.server.set_index(APP_DIR / "index.html")
        page, errors = self._new_page()
        dataset = full_synthetic_dataset()
        seed_storage(page, self.server.url, dataset)
        page.wait_for_timeout(150)

        before_meds = json.loads(dump_storage(page)["meds"])
        before_memories = json.loads(dump_storage(page)["memories"])
        before_moods = json.loads(dump_storage(page)["moods"])

        # Fill localStorage right up to Chromium's real quota using progressively smaller filler keys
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

        # 1. Try saving a medicine
        page.evaluate("() => showTab('meds')")
        page.locator(SELECTORS["med_name"]).fill("Children's Advil")
        page.locator(SELECTORS["med_dose"]).fill("5 mL")
        page.locator(SELECTORS["med_save_btn"]).click()
        self.assertFalse(page.locator(SELECTORS["full_note"]).is_hidden(), "Full-phone warning not shown for medicine")
        self.assertEqual(json.loads(dump_storage(page)["meds"]), before_meds)
        # Typed medicine name stays put
        self.assertEqual(page.locator(SELECTORS["med_name"]).input_value(), "Children's Advil")

        # Hide warning between checks to prove each save triggers it
        page.evaluate("() => { document.getElementById('full-note').hidden = true; }")

        # 2. Try saving a memory
        page.evaluate("() => showTab('journal')")
        page.locator(SELECTORS["journal_input"]).fill("Sam painted a big blue sun.")
        page.locator(SELECTORS["journal_save_btn"]).click()
        self.assertFalse(page.locator(SELECTORS["full_note"]).is_hidden(), "Full-phone warning not shown for memory")
        self.assertEqual(json.loads(dump_storage(page)["memories"]), before_memories)
        self.assertEqual(page.locator(SELECTORS["journal_input"]).input_value(), "Sam painted a big blue sun.")

        page.evaluate("() => { document.getElementById('full-note').hidden = true; }")

        # 3. Try saving a mood
        page.evaluate("() => showTab('mood')")
        page.locator(SELECTORS["mood_btn_great"]).click()
        self.assertFalse(page.locator(SELECTORS["full_note"]).is_hidden(), "Full-phone warning not shown for mood")
        self.assertEqual(json.loads(dump_storage(page)["moods"]), before_moods)

        self.assertEqual(errors, [], f"Uncaught errors when storage is full: {errors}")

    def test_6_delete_and_undo_restores_original_position(self) -> None:
        """Deleting a medicine, mood, and sick day entry and clicking Undo returns each to its exact index."""
        self.server.set_index(APP_DIR / "index.html")
        page, errors = self._new_page()

        data = {
            **SYNTHETIC_CHILD,
            "setup-done": "1",
            "meds": [
                {"id": 101, "date": "2026-12-30", "time": "18:00", "name": "Med First", "dose": "5 mL", "parent": "dad"},
                {"id": 102, "date": "2026-12-30", "time": "12:00", "name": "Med Middle", "dose": "5 mL", "parent": "dad"},
                {"id": 103, "date": "2026-12-30", "time": "06:00", "name": "Med Last", "dose": "5 mL", "parent": "dad"},
            ],
            "moods": [
                {"id": 201, "emoji": "😄", "note": "Mood First", "date": "Dec 30, 2026", "time": "6:00 PM", "parent": "dad"},
                {"id": 202, "emoji": "🙂", "note": "Mood Middle", "date": "Dec 30, 2026", "time": "12:00 PM", "parent": "dad"},
                {"id": 203, "emoji": "😐", "note": "Mood Last", "date": "Dec 30, 2026", "time": "8:00 AM", "parent": "dad"},
            ],
            "sick-days": [
                {
                    "id": 301,
                    "start": "2026-12-30T10:00:00.000Z",
                    "end": None,
                    "entries": [
                        {"at": "2026-12-30T16:00:00.000Z", "parent": "dad", "kind": "temp", "value": 101.5},
                        {"at": "2026-12-30T14:00:00.000Z", "parent": "dad", "kind": "symptom", "value": "Cough"},
                        {"at": "2026-12-30T12:00:00.000Z", "parent": "dad", "kind": "temp", "value": 100.4},
                    ],
                }
            ],
        }
        seed_storage(page, self.server.url, data)
        page.wait_for_timeout(150)

        # 1. Medicine delete + undo (middle item, index 1)
        page.evaluate("() => showTab('meds')")
        page.locator("#med-tab-history").click()
        page.locator(SELECTORS["med_delete_btns"]).nth(1).click()
        after_del_meds = json.loads(dump_storage(page)["meds"])
        self.assertEqual([m["id"] for m in after_del_meds], [101, 103])
        self.assertFalse(page.locator(SELECTORS["undo_note"]).is_hidden())
        page.locator(SELECTORS["undo_btn"]).click()
        after_undo_meds = json.loads(dump_storage(page)["meds"])
        self.assertEqual([m["id"] for m in after_undo_meds], [101, 102, 103])

        # 2. Mood delete + undo (middle item, index 1)
        page.evaluate("() => showTab('mood')")
        page.locator("#mood-tab-history").click()
        page.locator(SELECTORS["mood_delete_btns"]).nth(1).click()
        after_del_moods = json.loads(dump_storage(page)["moods"])
        self.assertEqual([m["id"] for m in after_del_moods], [201, 203])
        self.assertFalse(page.locator(SELECTORS["undo_note"]).is_hidden())
        page.locator(SELECTORS["undo_btn"]).click()
        after_undo_moods = json.loads(dump_storage(page)["moods"])
        self.assertEqual([m["id"] for m in after_undo_moods], [201, 202, 203])

        # 3. Sick day entry delete + undo (middle item, index 1: Cough)
        page.evaluate("() => showTab('sick')")
        if page.locator(".sick-see-all").count() > 0:
            page.locator(".sick-see-all").click()
        page.locator(SELECTORS["sick_delete_btns"]).nth(1).click()
        after_del_sick = json.loads(dump_storage(page)["sick-days"])[0]["entries"]
        self.assertEqual([e["value"] for e in after_del_sick], [101.5, 100.4])
        self.assertFalse(page.locator(SELECTORS["undo_note"]).is_hidden())
        page.locator(SELECTORS["undo_btn"]).click()
        after_undo_sick = json.loads(dump_storage(page)["sick-days"])[0]["entries"]
        self.assertEqual([e["value"] for e in after_undo_sick], [101.5, "Cough", 100.4])

        self.assertEqual(errors, [], f"Uncaught errors during delete/undo: {errors}")


if __name__ == "__main__":
    unittest.main()
