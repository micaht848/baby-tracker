"""Item 8 tests: 1-screen skippable first run (name + age only, Emergency visible, clean Skip, Settings edit)."""

import datetime
import json
import unittest

from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, seed_storage


class Item8FirstRunTests(unittest.TestCase):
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

    def _new_page(self, width=390, height=664):
        page = self.browser.new_page(viewport={"width": width, "height": height})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.server.url) else r.abort())
        return page, errors

    def test_1_start_with_name_and_age_and_no_second_welcome(self) -> None:
        page, errors = self._new_page()
        try:
            page.goto(self.server.url + "/", wait_until="domcontentloaded")
            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")
            self.assertTrue(page.locator("#child-setup").is_visible())

            # Zero scroll at 390x664
            scroll = page.evaluate("""() => {
              const s = document.getElementById('child-setup');
              return { v: Math.max(0, s.scrollHeight - s.clientHeight), h: Math.max(0, s.scrollWidth - s.clientWidth) };
            }""")
            self.assertEqual(scroll["h"], 0)
            self.assertLess(page.locator("#setup-start-btn").bounding_box()["y"], 620)

            # Only a name and a birthday are asked
            self.assertEqual(page.locator("#child-setup input:visible, #child-setup select:visible").count(), 2)
            page.locator("#setup-start-btn").click()
            self.assertEqual(page.locator("#child-error").inner_text(), "Add a name or nickname.")
            page.locator("#child-name-input").fill("Leo")
            page.locator("#setup-start-btn").click()
            self.assertEqual(page.locator("#child-error").inner_text(), "Add a birthday.")
            page.locator("#child-birth-input").fill(page.evaluate("() => `${new Date().getFullYear() - 5}-${new Date().getMonth() ? '12-31' : '01-31'}`"))
            page.locator("#setup-start-btn").click()
            page.wait_for_function("() => document.getElementById('child-setup')?.hidden")
            page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")

            # No second welcome popup
            self.assertTrue(page.locator("#welcome").is_hidden())
            self.assertEqual(page.evaluate("() => activeTab"), "home")
            self.assertEqual(page.locator("#page-title").inner_text().strip(), "Leo")
            page.evaluate("() => showTab('thisweek')")
            self.assertIn("age 4", page.locator("#thisweek-content").inner_text().lower())

            # Saved keys use existing shape only
            stored = page.evaluate("() => ({ name: localStorage.getItem('child-name'), birth: localStorage.getItem('child-birth'), pronoun: localStorage.getItem('child-pronoun'), done: localStorage.getItem('setup-done') })")
            self.assertEqual(stored["name"], "Leo")
            self.assertRegex(stored["birth"], r"^\d{4}-\d{2}-\d{2}$")
            self.assertIsNone(stored["pronoun"])
            self.assertEqual(stored["done"], "1")

            # Home asks he, she or they once, and the answer sticks
            page.evaluate("() => showTab('home')")
            self.assertIn("Say he, she or they for Leo?", page.locator("#home-content .tip").inner_text())
            page.locator("#home-content .tip button", has_text="He").first.click()
            page.wait_for_function("() => typeof PRONOUN !== 'undefined' && PRONOUN === 'he' && typeof NUDGES !== 'undefined' && NUDGES.length > 0")
            self.assertNotIn("Say he, she or they", page.locator("#home-content").inner_text())
            self.assertIn("He just ate", page.locator("#home-content").inner_text())
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_2_emergency_and_back_keeps_draft_and_writes_no_storage(self) -> None:
        page, errors = self._new_page()
        try:
            page.goto(self.server.url + "/", wait_until="domcontentloaded")
            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")
            self.assertTrue(page.locator("#child-setup").is_visible())

            # Gating: all other bar buttons disabled; Emergency enabled & visible
            for btn_id in ("#cmd-bar [data-tab=home]", "#cmd-bar [data-tab=play]"):
                self.assertTrue(page.locator(btn_id).is_disabled())
            self.assertTrue(page.locator("#child-setup .setup-sos").is_visible())

            # Type partial draft without starting
            page.locator("#child-name-input").fill("Maya")
            page.locator("#child-birth-input").fill("2024-03-05")

            # Zero storage written before Start or Skip
            self.assertEqual(page.evaluate("() => localStorage.length"), 0)
            self.assertEqual(page.evaluate("() => sessionStorage.length"), 0)

            # Go to Emergency and back -> draft preserved, still zero storage written
            page.evaluate("() => showTab('emergency')")
            self.assertEqual(page.evaluate("() => activeTab"), "emergency")
            self.assertTrue(page.locator("#child-setup").is_hidden())
            page.locator("#head-back").click()
            self.assertTrue(page.locator("#child-setup").is_visible())
            self.assertEqual(page.locator("#child-name-input").input_value(), "Maya")
            self.assertEqual(page.locator("#child-birth-input").input_value(), "2024-03-05")
            self.assertEqual(page.evaluate("() => localStorage.length"), 0)
            self.assertEqual(page.evaluate("() => sessionStorage.length"), 0)
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_3_skip_is_safe_neutral_and_settings_updates_age_fit_content(self) -> None:
        page, errors = self._new_page()
        try:
            page.goto(self.server.url + "/", wait_until="domcontentloaded")
            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")
            page.locator("#setup-other-btn").click()
            page.locator("#setup-skip-btn").click()
            page.wait_for_function("() => document.getElementById('child-setup')?.hidden")
            page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")

            # All command bar actions unlocked
            for btn_id in ("#cmd-bar [data-tab=home]", "#cmd-bar [data-tab=more]"):
                self.assertTrue(page.locator(btn_id).is_enabled())

            bad_tokens = ("null", "undefined", "nan", "{name}")

            def _check_clean(text: str, label: str) -> None:
                low = text.lower()
                for tok in bad_tokens:
                    self.assertNotIn(tok, low, f"Found {tok!r} on {label}: {text[:200]}")

            # Home card: neutral Ages 2-5, not claiming Age 2
            page.evaluate("() => showTab('thisweek')")
            home_text = page.locator("#thisweek-content").inner_text()
            _check_clean(home_text, "Home")
            self.assertIn("ages 2–5", home_text.lower())
            self.assertNotIn("this week · age 2", home_text.lower())

            # 10-min play sheet: neutral Ages 2-5
            page.evaluate("() => showTab('thisweek')")
            page.locator("#home-play-btn").click()
            play_text = page.locator("#log-sheet-body").inner_text()
            _check_clean(play_text, "Play10")
            self.assertIn("ages 2–5", play_text.lower())
            page.locator("#log-sheet-close").click()

            # Meltdown card: neutral they/them & your child
            page.evaluate("() => openSheet('meltdown')")
            md_text = page.locator("#log-sheet-body").inner_text()
            _check_clean(md_text, "Meltdown")
            self.assertIn("keep them safe first", md_text.lower())
            page.locator("#log-sheet-close").click()

            # Handoff: clean Child header
            page.evaluate("() => openSheet('handoff')")
            ho_text = page.locator("#handoff-preview").inner_text()
            _check_clean(ho_text, "Handoff")
            self.assertTrue(ho_text.startswith("Child handoff — "))
            page.locator("#log-sheet-close").click()

            # Milestones, Ask, Medicine, Doctor, Sleep
            for tab in ("milestones", "chat", "meds", "doctor", "bedtime"):
                page.evaluate("(t) => showTab(t)", tab)
                txt = page.locator(f"#{tab}").inner_text()
                _check_clean(txt, tab)
            page.evaluate("() => showTab('milestones')")
            self.assertIn("Browsing age", page.locator("#age-now").inner_text())

            # Now set name + exact birthday (age 5) + pronoun in Settings -> updates age-fit content
            page.evaluate("() => showTab('settings')")
            page.locator("#set-row-child").click()
            b5 = (datetime.date.today() - datetime.timedelta(days=5 * 365 + 40)).isoformat()
            page.locator("#settings-name-input").fill("Nora")
            page.locator("#settings-birth-input").fill(b5)
            page.locator("#settings-pronoun-input").select_option("she")
            page.locator("#set-body-child button.save-btn").click()
            page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
            self.assertEqual(page.locator("#page-title").inner_text().strip(), "Nora")
            page.evaluate("() => showTab('thisweek')")
            self.assertIn("age 5", page.locator("#thisweek-content").inner_text().lower())
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_4_existing_data_and_restored_backup_bypass_setup(self) -> None:
        page, errors = self._new_page()
        try:
            # 1) Existing pre-pocket-deck data (meds + child details, no setup-done key) bypasses setup
            seed_storage(page, self.server.url, {
                "child-name": "Sam",
                "child-birth": "2023-06-15",
                "child-pronoun": "he",
                "meds": json.dumps([{"id": "m1", "name": "Tylenol", "dose": "5 mL", "date": "2026-12-30", "time": "08:00"}]),
            })
            self.assertTrue(page.locator("#child-setup").is_hidden())
            self.assertEqual(page.evaluate("() => activeTab"), "home")
            self.assertEqual(page.evaluate("() => meds.length"), 1)

            # 2) Restored backup from fresh phone bypasses setup and keeps records
            backup = json.dumps({
                "app": "dad-tracker",
                "version": 2,
                "exportedAt": "2026-12-30T12:00:00.000Z",
                "raw": {
                    "child-name": "Eli",
                    "child-birth": "2022-05-10",
                    "child-pronoun": "he",
                    "meds": json.dumps([{"id": "b1", "name": "Motrin", "dose": "5 mL", "date": "2026-12-30", "time": "09:00"}]),
                },
            })
            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")
            self.assertTrue(page.locator("#child-setup").is_visible())
            page.locator("#setup-other-btn").click()
            page.locator('#child-setup input[type="file"][onchange="pickBackup(this)"]').set_input_files({
                "name": "backup.json",
                "mimeType": "application/json",
                "buffer": backup.encode("utf-8"),
            })
            page.locator("#setup-restore button.save-btn").click()
            page.wait_for_function("() => document.getElementById('child-setup')?.hidden")
            self.assertEqual(page.locator("#page-title").inner_text().strip(), "Eli")
            self.assertEqual(page.evaluate("() => meds.length"), 1)
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_5_keyboard_only_and_accessible_names(self) -> None:
        page, errors = self._new_page()
        try:
            page.goto(self.server.url + "/", wait_until="domcontentloaded")
            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")

            # Accessible names on the two fields and both buttons
            names = page.evaluate("""() => {
              const labelFor = id => {
                const l = document.querySelector(`label[for="${id}"]`);
                return l ? l.textContent.trim() : '';
              };
              return {
                nameField: labelFor('child-name-input'),
                birthField: labelFor('child-birth-input'),
                startBtn: document.getElementById('setup-start-btn').textContent.trim(),
                skipBtn: document.querySelector('#setup-skip-btn .row-a').firstChild.textContent.trim(),
              };
            }""")
            self.assertTrue(names["nameField"])
            self.assertTrue(names["birthField"])
            self.assertEqual(names["startBtn"], "Start")
            self.assertEqual(names["skipBtn"], "Skip for now")

            # Keyboard-only completion: focus name -> type -> Tab to birthday -> type -> Start -> Enter
            page.locator("#child-name-input").focus()
            page.keyboard.type("Owen")
            page.keyboard.press("Tab")
            self.assertEqual(page.evaluate("() => document.activeElement.id"), "child-birth-input")
            page.locator("#child-birth-input").fill("2024-03-05")
            page.locator("#setup-start-btn").focus()
            page.keyboard.press("Enter")
            page.wait_for_function("() => document.getElementById('child-setup')?.hidden")
            self.assertEqual(page.locator("#page-title").inner_text().strip(), "Owen")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_6_age_only_hides_invented_birthday_across_backup_restore_and_exact_birthday_restores_it(self) -> None:
        page, errors = self._new_page()
        try:
            page.goto(self.server.url + "/", wait_until="domcontentloaded")
            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")
            page.locator("#child-name-input").fill("Leo")
            page.locator("#child-birth-input").fill(page.evaluate("() => { const d = new Date(); return ymd(new Date(d.getFullYear() - 3, d.getMonth(), Math.min(d.getDate(), 28))); }"))
            page.locator("#setup-start-btn").click()
            page.wait_for_function("() => document.getElementById('child-setup')?.hidden")
            # Setup used to offer an age instead of a birthday; phones set up that way keep working.
            page.evaluate("() => localStorage.setItem('child-birth-approx', '1')")
            page.reload(wait_until="domcontentloaded")

            self.assertEqual(page.evaluate("() => localStorage.getItem('child-birth-approx')"), "1")
            self.assertEqual(page.locator("#exact-age").inner_text().strip(), "About 3 years old")
            self.assertEqual(page.locator("#age-countdown").inner_text().strip(), "")

            # Doctor report: no "Born", shows Age 3 / About 3 years old
            page.evaluate("() => { showTab('doctor'); renderVisitReport(); }")
            rep = page.locator("#visit-report-body").inner_text()
            self.assertNotIn("Born ", rep)
            self.assertIn("Age 3", rep)
            self.assertIn("About 3 years old", rep)

            # comingUpItems() has no birthday item
            upcoming = page.evaluate("() => comingUpItems().map(x => x.text)")
            self.assertFalse(any("Turns " in t or "birthday" in t.lower() for t in upcoming), f"Unexpected birthday item: {upcoming}")

            # Settings birthday field is blank and labeled optional / not set yet
            page.evaluate("() => showTab('settings')")
            self.assertEqual(page.locator("#settings-birth-input").input_value(), "")
            self.assertIn("not set yet", page.locator('label[for="settings-birth-input"]').inner_text().lower())

            # Backup & restore keeps child-birth-approx intact (no "Born" after restore)
            raw = page.evaluate("() => { const r = {}; for (const k of Object.keys(localStorage)) r[k] = localStorage.getItem(k); return r; }")
            self.assertEqual(raw.get("child-birth-approx"), "1")
            backup = json.dumps({"app": "dad-tracker", "version": 2, "exportedAt": "2026-12-31T12:00:00.000Z", "raw": raw})
            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")
            page.locator("#setup-other-btn").click()
            page.locator('#child-setup input[type="file"][onchange="pickBackup(this)"]').set_input_files({
                "name": "backup.json", "mimeType": "application/json", "buffer": backup.encode("utf-8"),
            })
            page.locator("#setup-restore button.save-btn").click()
            page.wait_for_function("() => document.getElementById('child-setup')?.hidden")
            page.evaluate("() => { showTab('doctor'); renderVisitReport(); }")
            rep2 = page.locator("#visit-report-body").inner_text()
            self.assertNotIn("Born ", rep2)
            self.assertIn("About 3 years old", rep2)

            # Setting an exact birthday in Settings clears child-birth-approx and restores "Born" + birthday item
            page.evaluate("() => showTab('settings')")
            page.locator("#set-row-child").click()
            page.locator("#settings-birth-input").fill("2023-05-15")
            page.locator("#set-body-child button.save-btn").click()
            page.wait_for_function("() => document.getElementById('child-setup')?.hidden")
            self.assertIsNone(page.evaluate("() => localStorage.getItem('child-birth-approx')"))
            page.evaluate("() => { showTab('doctor'); renderVisitReport(); }")
            self.assertIn("Born May 15, 2023", page.locator("#visit-report-body").inner_text())
            upcoming2 = page.evaluate("() => comingUpItems().map(x => x.text)")
            self.assertTrue(any("Turns " in t or "birthday" in t.lower() for t in upcoming2), f"Missing birthday item: {upcoming2}")

            # Old-app user without child-birth-approx still sees "Born <date>"
            seed_storage(page, self.server.url, {"child-name": "Sam", "child-birth": "2023-06-15", "child-pronoun": "he"})
            page.evaluate("() => { showTab('doctor'); renderVisitReport(); }")
            self.assertIn("Born June 15, 2023", page.locator("#visit-report-body").inner_text())
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_7_every_user_data_key_bypasses_setup_and_non_record_keys_do_not(self) -> None:
        page, errors = self._new_page()
        try:
            page.goto(self.server.url + "/", wait_until="domcontentloaded")
            user_keys = page.evaluate("() => USER_DATA_KEYS")
            # Every user-data key alone (plus packing-2) bypasses setup
            for k in list(user_keys) + ["packing-2"]:
                val = '{"x":1}' if k in ("food-log", "ms-data", "ms-data-all", "ms-data-before-cdc", "weekly-done", "vaccines", "meal-prefs", "meal-plan", "potty-ready", "packing-2") else ('[{"id":1}]' if k in ("meds", "sick-days", "visits", "growth", "sleep-log", "potty-log", "moods", "memories", "events", "dad-checkins", "dad-goals", "dad-habits", "habits-7", "dad-notes", "dad-moments-seen", "bed-steps", "bed-log", "contacts", "meal-keepers", "meal-history", "pack-lists", "play-plan") else "saved-value")
                hidden = page.evaluate("""([k, v]) => {
                  localStorage.clear(); sessionStorage.clear();
                  localStorage.setItem(k, v);
                  return !isSetupIncomplete();
                }""", [k, val])
                self.assertTrue(hidden, f"User-data key {k!r} alone did not bypass setup")

            # Every non-record key alone does NOT bypass setup
            non_record_keys = [
                ("look", "night"), ("currentParent", "dad"), ("ai-share", "yes"),
                ("ai-used", "1"), ("backup-later", "2026-12-31"), ("last-backup", "2026-12-31"),
                ("bed-lamp-added", "1"), ("ms-version", "2"), ("weekly-start", "2026-12-28"),
                ("child-pronoun", "he"), ("child-birth-approx", "1"),
            ]
            for k, v in non_record_keys:
                incomplete = page.evaluate("""([k, v]) => {
                  localStorage.clear(); sessionStorage.clear();
                  localStorage.setItem(k, v);
                  return isSetupIncomplete();
                }""", [k, v])
                self.assertTrue(incomplete, f"Non-record key {k!r} should NOT bypass setup")

            # Real reload check on food-log & dad-checkins specifically
            for k, v in (("food-log", '{"apple":{"name":"Apple","last":"2026-12-31"}}'), ("dad-checkins", '[{"date":"2026-12-31"}]')):
                page.evaluate("([k, v]) => { localStorage.clear(); sessionStorage.clear(); localStorage.setItem(k, v); }", [k, v])
                page.reload(wait_until="domcontentloaded")
                self.assertTrue(page.locator("#child-setup").is_hidden(), f"Reload with {k} showed setup")
            self.assertEqual(errors, [])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
