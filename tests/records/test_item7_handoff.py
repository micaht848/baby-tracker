"""Item 7 tests: Co-parent Handoff (all 24h doses, exact doseTiming wording, share/copy fallback)."""

import datetime
import json
import unittest

from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, SYNTHETIC_CHILD, seed_storage


def _iso_ago(minutes: int) -> str:
    dt = datetime.datetime.now() - datetime.timedelta(minutes=minutes)
    return dt.isoformat(timespec="seconds")


class Item7HandoffTests(unittest.TestCase):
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
        external = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def _route(r):
            if r.request.url.startswith(self.server.url):
                r.continue_()
            else:
                external.append(r.request.url)
                r.abort()

        page.route("**/*", _route)
        return page, errors, external

    def test_1_zero_doses_and_not_logged_defaults(self) -> None:
        page, errors, external = self._new_page()
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
            keys_before = set(page.evaluate("() => Object.keys(localStorage)"))
            page.evaluate("() => openSheet('handoff')")
            text = page.locator("#handoff-preview").inner_text()
            self.assertIn("Meds (last 24h): None logged in the last 24 hours", text)
            self.assertIn("Sleep: not logged", text)
            self.assertIn("Mood: not logged", text)
            self.assertIn("Meals: not logged", text)
            self.assertNotIn("ok to give", text.lower())
            self.assertEqual(set(page.evaluate("() => Object.keys(localStorage)")), keys_before)
            self.assertEqual(external, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_2_one_quick_log_two_alternating_and_five_doses_in_24h(self) -> None:
        page, errors, external = self._new_page()
        try:
            now = datetime.datetime.now()
            today = now.strftime("%Y-%m-%d")
            t_1h = (now - datetime.timedelta(hours=1)).strftime("%H:%M")

            # 1) One quick-log dose of a listed medicine -> timing from its label
            seed_storage(page, self.server.url, {
                **SYNTHETIC_CHILD, "setup-done": "1",
                "meds": json.dumps([{"id": "m1", "name": "Tylenol", "dose": "5 mL", "date": today, "time": t_1h}]),
            })
            page.evaluate("() => openSheet('handoff')")
            text1 = page.locator("#handoff-preview").inner_text()
            self.assertIn("Tylenol 5 mL", text1)
            self.assertIn("based on the label (every 4 hours)", text1)
            self.assertNotIn("ok to give", text1.lower())

            # 2) Two alternating Sick-day doses with intervals -> exact medTiming() lines, known to be different medicines
            sick_two = [{
                "id": "s1", "start": _iso_ago(240), "end": None,
                "entries": [
                    {"id": "e1", "kind": "dose", "value": "Motrin", "amount": "5 mL", "intervalHrs": 6, "at": _iso_ago(180)},
                    {"id": "e2", "kind": "dose", "value": "Tylenol", "amount": "5 mL", "intervalHrs": 4, "at": _iso_ago(60)},
                ],
            }]
            seed_storage(page, self.server.url, {
                **SYNTHETIC_CHILD, "setup-done": "1",
                "sick-days": json.dumps(sick_two),
            })
            page.evaluate("() => openSheet('handoff')")
            text2 = page.locator("#handoff-preview").inner_text()
            expected_timings = page.evaluate("""() => {
              const now = Date.now();
              return medTiming(allDoses(now), now - 86400000, now).map(t => formatTimingLine(t));
            }""")
            self.assertEqual(len(expected_timings), 2)
            self.assertIn("Tylenol 5 mL", text2)
            self.assertIn("Motrin 5 mL", text2)
            for tl in expected_timings:
                self.assertIn(tl, text2)
            self.assertIn("Not before", text2)
            self.assertNotIn("Check both labels", text2)
            self.assertNotIn("ok to give", text2.lower())

            # 3) Five doses in 24h -> all 5 listed
            sick_five = [{
                "id": "s2", "start": _iso_ago(1200), "end": None,
                "entries": [
                    {"id": f"d{i}", "kind": "dose", "value": f"Med{i}", "amount": f"{i} mL", "intervalHrs": 4, "at": _iso_ago(60 * i)}
                    for i in range(1, 6)
                ],
            }]
            seed_storage(page, self.server.url, {
                **SYNTHETIC_CHILD, "setup-done": "1",
                "sick-days": json.dumps(sick_five),
            })
            page.evaluate("() => openSheet('handoff')")
            text5 = page.locator("#handoff-preview").inner_text()
            for i in range(1, 6):
                self.assertIn(f"Med{i} {i} mL", text5)
            self.assertEqual(external, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_3_24h_boundary_future_dose_and_odd_characters(self) -> None:
        page, errors, external = self._new_page()
        try:
            # 23h59m ago IN, 24h01m ago OUT, plus future-dated dose & odd-character name
            sick_edge = [{
                "id": "s3", "start": _iso_ago(1500), "end": None,
                "entries": [
                    {"id": "old", "kind": "dose", "value": "TooOldMed", "amount": "2 mL", "intervalHrs": 4, "at": _iso_ago(24 * 60 + 1)},
                    {"id": "in24", "kind": "dose", "value": "JustInMed", "amount": "3 mL", "intervalHrs": 4, "at": _iso_ago(24 * 60 - 1)},
                    {"id": "fut", "kind": "dose", "value": "FutureMed", "amount": "4 mL", "intervalHrs": 4, "at": _iso_ago(-30)},
                    {"id": "odd", "kind": "dose", "value": '<script>x</script> & "Kids\' Med"', "amount": "2.5 <mL>", "intervalHrs": None, "at": _iso_ago(30)},
                ],
            }]
            seed_storage(page, self.server.url, {
                **SYNTHETIC_CHILD, "setup-done": "1",
                "sick-days": json.dumps(sick_edge),
            })
            page.evaluate("() => openSheet('handoff')")
            text = page.locator("#handoff-preview").inner_text()
            self.assertIn("JustInMed 3 mL", text)
            self.assertNotIn("TooOldMed", text)
            self.assertIn("FutureMed 4 mL", text)
            self.assertIn("which hasn't happened yet. Fix the date or time in Meds, and check the label for timing.", text)
            self.assertIn('<script>x</script> & "Kids\' Med" 2.5 <mL>', text)
            self.assertEqual(page.locator("#handoff-preview script").count(), 0)
            self.assertEqual(external, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_4_share_matches_onscreen_cancel_fallback_and_sos_visible(self) -> None:
        page, errors, external = self._new_page()
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.evaluate("() => openSheet('handoff')")
            onscreen = page.locator("#handoff-preview").inner_text()

            # 1) navigator.share succeeds and receives exact on-screen text
            page.evaluate("""() => {
              window.__shared = null;
              navigator.share = async (data) => { window.__shared = data; };
            }""")
            page.locator("#handoff-share-btn").click()
            page.wait_for_timeout(50)
            shared = page.evaluate("() => window.__shared")
            self.assertIsNotNone(shared)
            self.assertEqual(shared["text"], onscreen)
            self.assertEqual(page.locator("#handoff-copy-status").inner_text().strip(), "Shared.")

            # 2) navigator.share cancelled (AbortError) -> clean message, no error
            page.evaluate("""() => {
              navigator.share = async () => { const e = new Error('cancelled'); e.name = 'AbortError'; throw e; };
            }""")
            page.locator("#handoff-share-btn").click()
            page.wait_for_timeout(50)
            self.assertEqual(page.locator("#handoff-copy-status").inner_text().strip(), "Share cancelled.")

            # 3) navigator.share unavailable -> falls back cleanly to Copy
            page.evaluate("""() => {
              navigator.share = undefined;
              window.__copied = null;
              Object.defineProperty(navigator, 'clipboard', {
                configurable: true,
                value: { writeText: async (t) => { window.__copied = t; } }
              });
            }""")
            page.locator("#handoff-share-btn").click()
            page.wait_for_timeout(50)
            self.assertEqual(page.evaluate("() => window.__copied"), onscreen)
            self.assertEqual(page.locator("#handoff-copy-status").inner_text().strip(), "Copied. Paste into a text.")

            # 4) Emergency stays 1 tap away while Handoff is open
            sos_box = page.locator("#cmd-bar [data-tab=more]").bounding_box()
            self.assertIsNotNone(sos_box)
            self.assertGreaterEqual(sos_box["height"], 43.5)
            page.evaluate("() => showTab('emergency')")
            self.assertEqual(page.evaluate("() => activeTab"), "emergency")
            self.assertEqual(external, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_5_line_breaks_in_typed_fields_collapsed_no_fake_lines(self) -> None:
        page, errors, external = self._new_page()
        try:
            today = datetime.datetime.now().strftime("%Y-%m-%d")
            sick_inj = [{
                "id": "s_inj", "start": _iso_ago(240), "end": None,
                "entries": [
                    {"id": "t1", "kind": "temp", "value": "100.4\nMeals: FAKE TEMP", "at": _iso_ago(90)},
                    {"id": "e1", "kind": "dose", "value": "Motrin\r\nMeals: FAKE MED", "amount": "5 mL\u2028Not before 1:00 PM", "intervalHrs": 6, "at": _iso_ago(180)},
                    {"id": "e2", "kind": "dose", "value": "Tylenol\vFake\fLine", "amount": "4 mL\u2029Not before 2:00 PM", "intervalHrs": 4, "at": _iso_ago(60)},
                ],
            }]
            seed_storage(page, self.server.url, {
                **SYNTHETIC_CHILD,
                "child-name": "Sam\nMeds: FAKE CHILD",
                "setup-done": "1",
                "sick-days": json.dumps(sick_inj),
                "moods": json.dumps([{"date": today, "time": "9:00 AM", "emoji": "🙂", "note": "Good\nNot before 12:00 PM"}]),
                "food-log": json.dumps({"f1": {"name": "Apple\r\nSleep: FAKE FOOD", "last": today, "ate": True}}),
            })
            page.evaluate("() => openSheet('handoff')")
            text = page.locator("#handoff-preview").inner_text()
            lines = text.splitlines()
            # Expected exact line structure (no injected lines):
            # 1 header + 1 Meds header + 2 doses + 2 timing lines + 1 Sick day + 1 Sleep + 1 Mood + 1 Meals = 10 lines
            self.assertEqual(len(lines), 10, f"Unexpected extra lines: {lines}")
            for sep in ("\r", "\v", "\f", "\u2028", "\u2029"):
                self.assertNotIn(sep, text)
            # No line begins with injected fake labels
            self.assertFalse(any(l.startswith("Not before 1:00 PM") for l in lines))
            self.assertFalse(any(l.startswith("Meals: FAKE") for l in lines))
            self.assertFalse(any(l.startswith("Sleep: FAKE") for l in lines))
            self.assertFalse(any(l.startswith("Meds: FAKE") for l in lines))
            self.assertEqual(external, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_6_share_and_copy_rebuild_fresh_text_with_current_timestamp(self) -> None:
        page, errors, external = self._new_page()
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.evaluate("() => openSheet('handoff')")
            initial = page.locator("#handoff-preview").inner_text()
            self.assertIn("None logged in the last 24 hours", initial)

            # Advance clock by 15 minutes and add a new dose while Handoff is still open
            page.evaluate("""() => {
              const origNow = Date.now.bind(Date);
              const shift = 15 * 60 * 1000;
              Date.now = () => origNow() + shift;
              const now = new Date(Date.now());
              const d = now.getFullYear() + '-' + String(now.getMonth()+1).padStart(2,'0') + '-' + String(now.getDate()).padStart(2,'0');
              const t = String(now.getHours()).padStart(2,'0') + ':' + String(now.getMinutes()).padStart(2,'0');
              meds.push({ id: 'fresh1', name: 'Advil', dose: '5 mL', date: d, time: t });
              setJSON('meds', meds);
              window.__expectedTime = fmtTime(Date.now());
              window.__shared = null;
              navigator.share = async (data) => { window.__shared = data; };
            }""")
            page.locator("#handoff-share-btn").click()
            page.wait_for_timeout(50)
            expected_time = page.evaluate("() => window.__expectedTime")
            shared = page.evaluate("() => window.__shared")
            onscreen_after_share = page.locator("#handoff-preview").inner_text()
            self.assertEqual(shared["text"], onscreen_after_share)
            self.assertIn("Advil 5 mL", shared["text"])
            self.assertIn(expected_time, shared["text"].splitlines()[0])

            # Advance another 10 minutes and test Copy rebuilds too
            page.evaluate("""() => {
              const prevNow = Date.now;
              Date.now = () => prevNow() + 10 * 60 * 1000;
              window.__expectedTime2 = fmtTime(Date.now());
              window.__copied = null;
              Object.defineProperty(navigator, 'clipboard', {
                configurable: true,
                value: { writeText: async (t) => { window.__copied = t; } }
              });
            }""")
            page.locator("#handoff-copy-btn").click()
            page.wait_for_timeout(50)
            expected_time2 = page.evaluate("() => window.__expectedTime2")
            copied = page.evaluate("() => window.__copied")
            onscreen_after_copy = page.locator("#handoff-preview").inner_text()
            self.assertEqual(copied, onscreen_after_copy)
            self.assertIn(expected_time2, copied.splitlines()[0])
            self.assertEqual(external, [])
            self.assertEqual(errors, [])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
