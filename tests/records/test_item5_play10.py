"""Item 5 tests: 10-minute play age-fit ideas, non-repeating swap, timestamp timer."""

import datetime
import json
import pathlib
import unittest

from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, SYNTHETIC_CHILD, seed_storage

NUDGES = json.loads((APP_DIR / "nudges.json").read_text(encoding="utf-8"))["nudges"]


def _birthday_for_age(age: int) -> str:
    today = datetime.date.today()
    # Subtract age years and 60 days so the child is cleanly age `age`
    born = today - datetime.timedelta(days=age * 365 + 60)
    return born.isoformat()


class Item5Play10Tests(unittest.TestCase):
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

    def test_1_age_fit_ideas_and_swap_for_ages_2_to_5(self) -> None:
        for age in (2, 3, 4, 5):
            expected_titles = {n["title"] for n in NUDGES if (n.get("age") or 2) == age}
            self.assertGreaterEqual(len(expected_titles), 2, f"Age {age} must have >= 2 nudges")
            page, errors, external = self._new_page(390, 664)
            try:
                child = {**SYNTHETIC_CHILD, "child-birth": _birthday_for_age(age), "setup-done": "1"}
                seed_storage(page, self.server.url, child)
                page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
                page.evaluate("() => showTab('thisweek')")
                page.locator("#home-play-btn").click()
                self.assertFalse(page.locator("#log-sheet-wrap").is_hidden())

                prev = page.locator("#play-idea-title").inner_text().strip()
                self.assertIn(prev, expected_titles, f"Initial idea '{prev}' not in age-{age} pool")
                self.assertIn(f"age {age}", page.locator("#play-idea-age").inner_text().lower())

                for step in range(12):
                    page.locator("#play-swap-btn").click()
                    cur = page.locator("#play-idea-title").inner_text().strip()
                    self.assertIn(cur, expected_titles, f"Swap {step} idea '{cur}' not in age-{age} pool")
                    self.assertNotEqual(cur, prev, f"Swap {step} repeated '{cur}' twice running for age {age}")
                    prev = cur

                # Verify no lock-screen alarm/sound/chime promise and no external calls
                body_text = page.locator("#log-sheet-body").inner_text().lower()
                self.assertNotIn("chime", body_text)
                self.assertNotIn("sound", body_text)
                self.assertNotIn("ring", body_text)
                self.assertEqual(external, [])
                self.assertEqual(errors, [])
            finally:
                page.close()

    def test_2_timestamp_timer_clock_jump_done_and_never_negative(self) -> None:
        page, errors, external = self._new_page(390, 664)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
            page.evaluate("() => showTab('thisweek')")
            keys_before = set(page.evaluate("() => Object.keys(localStorage)"))

            page.evaluate("() => showTab('thisweek')")
            page.locator("#home-play-btn").click()
            self.assertEqual(page.locator("#play-timer-display").inner_text().strip(), "10:00")

            # Install controllable Date.now offset
            page.evaluate("""() => {
              const realNow = Date.now.bind(Date);
              window.__clockOffset = 0;
              Date.now = () => realNow() + window.__clockOffset;
            }""")

            page.locator("#play-timer-toggle").click()
            self.assertEqual(page.locator("#play-timer-toggle").inner_text().strip(), "Pause")
            self.assertIn("face-down", page.locator("#play-phone-down").inner_text().lower())
            self.assertIn("no lock-screen alarm", page.locator("#play-phone-down").inner_text().lower())

            # Emergency stays one tap away while timer runs
            sos_box = page.locator("#cmd-bar [data-tab=more]").bounding_box()
            self.assertIsNotNone(sos_box)
            self.assertGreaterEqual(sos_box["height"], 43.5)

            # Jump clock forward 4 minutes (240,000 ms)
            page.evaluate("() => { window.__clockOffset += 4 * 60 * 1000; syncPlayTimer(); }")
            disp_4m = page.locator("#play-timer-display").inner_text().strip()
            self.assertIn(disp_4m, ("06:00", "05:59"), f"Expected ~06:00 after 4m jump, got {disp_4m}")

            # Jump clock forward past 10 minutes (+25 minutes total) -> done, never negative
            page.evaluate("() => { window.__clockOffset += 21 * 60 * 1000; syncPlayTimer(); }")
            self.assertEqual(page.locator("#play-timer-display").inner_text().strip(), "00:00")
            self.assertEqual(page.locator("#play-timer-toggle").inner_text().strip(), "Start again")
            self.assertIn("10 minutes up", page.locator("#play-timer-status").inner_text())
            self.assertIn("done", page.locator("#play-timer-box").get_attribute("class") or "")

            # Confirm no new localStorage keys were added
            keys_after = set(page.evaluate("() => Object.keys(localStorage)"))
            self.assertEqual(keys_after, keys_before)
            self.assertEqual(external, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_3_timer_survives_reload_mid_run(self) -> None:
        page, errors, external = self._new_page(390, 664)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")

            page.evaluate("() => showTab('thisweek')")
            page.locator("#home-play-btn").click()
            page.locator("#play-swap-btn").click()
            swapped_title = page.locator("#play-idea-title").inner_text().strip()
            page.locator("#play-timer-toggle").click()

            # Simulate 4 minutes having elapsed in sessionStorage endAt, then reload mid-run
            page.evaluate("""() => {
              const s = JSON.parse(sessionStorage.getItem('play10-timer'));
              s.endAt = Date.now() + 6 * 60 * 1000;
              sessionStorage.setItem('play10-timer', JSON.stringify(s));
            }""")
            page.reload(wait_until="domcontentloaded")
            page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")

            self.assertEqual(page.locator("#play-idea-title").inner_text().strip(), swapped_title)
            disp = page.locator("#play-timer-display").inner_text().strip()
            self.assertIn(disp, ("06:00", "05:59"), f"Expected ~06:00 after mid-run reload, got {disp}")
            self.assertEqual(page.locator("#play-timer-toggle").inner_text().strip(), "Pause")

            # Emergency stays visible and 1 tap away after reload mid-run
            sos_box = page.locator("#cmd-bar [data-tab=more]").bounding_box()
            self.assertIsNotNone(sos_box)
            self.assertGreaterEqual(sos_box["height"], 43.5)

            self.assertEqual(external, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_4_backward_clock_jump_capped_at_10_minutes(self) -> None:
        page, errors, external = self._new_page(390, 664)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
            page.evaluate("() => showTab('thisweek')")
            page.locator("#home-play-btn").click()

            page.evaluate("""() => {
              const realNow = Date.now.bind(Date);
              window.__clockOffset = 0;
              Date.now = () => realNow() + window.__clockOffset;
            }""")

            page.locator("#play-timer-toggle").click()
            # Shift clock backward 10 minutes -> must cap at 10:00 and re-anchor playTimerEndAt
            page.evaluate("() => { window.__clockOffset -= 10 * 60 * 1000; syncPlayTimer(); }")
            self.assertEqual(page.locator("#play-timer-display").inner_text().strip(), "10:00")

            # After re-anchoring, jumping forward 4 minutes must show ~06:00 (not 16:00)
            page.evaluate("() => { window.__clockOffset += 4 * 60 * 1000; syncPlayTimer(); }")
            disp = page.locator("#play-timer-display").inner_text().strip()
            self.assertIn(disp, ("06:00", "05:59"), f"Expected ~06:00 after re-anchor + 4m, got {disp}")
            self.assertEqual(external, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_5_every_swapped_idea_is_on_play_allow_list_for_ages_2_to_5(self) -> None:
        expected_by_age = {
            2: {
                "Sock-ball toss", "The same book again", "Pretend play", "Slow nature walk",
                "Kitchen dance party", "Block towers", "Sorting game", "Head, shoulders, knees and toes",
                "Pouring water", "Faces in books", "Scribbles", "Hide and find",
                "Gentle rough play", "Baby photos", "You're the announcer", "Cheer the try",
            },
            3: {
                "Puzzle time", "Name that feeling", "Pedal power", "Drawing a circle",
                "Play pretend with him", "Simple rules game", "Remember when?",
            },
            4: {
                "Tell me a story", "Rhyme time", "Hop on one foot", "Draw a person",
                "Make-believe with rules", "Scissors practice", "Same and different", "Over, under, between",
            },
            5: {
                "Letters everywhere", "Count to 10 and back", "Skip and jump",
                "Board game night", "Build something real", "Read to me",
            },
        }
        excluded_spot_check = {
            "Big feelings", "Potty curiosity", "Errand talk",
            "Why, why, why", "Getting dressed", "Bedtime talk",
            "Safety words", "Your work",
            "Simple chores", "Phone number", "Street practice", "Dad and me day",
        }
        for age, allowed in expected_by_age.items():
            self.assertGreaterEqual(len(allowed), 3)
            page, errors, external = self._new_page(390, 664)
            try:
                child = {**SYNTHETIC_CHILD, "child-birth": _birthday_for_age(age), "setup-done": "1"}
                seed_storage(page, self.server.url, child)
                page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
                page.evaluate("() => showTab('thisweek')")
                page.locator("#home-play-btn").click()

                seen = set()
                for _ in range(len(allowed) + 2):
                    title = page.locator("#play-idea-title").inner_text().strip()
                    self.assertIn(title, allowed, f"Age {age} showed non-play card '{title}'")
                    self.assertNotIn(title, excluded_spot_check)
                    seen.add(title)
                    page.locator("#play-swap-btn").click()

                self.assertEqual(seen, allowed, f"Age {age} swap did not visit exact allow-list")
                self.assertEqual(external, [])
                self.assertEqual(errors, [])
            finally:
                page.close()


if __name__ == "__main__":
    unittest.main()
