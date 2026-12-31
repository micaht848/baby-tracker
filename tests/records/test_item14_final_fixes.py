"""Item 14: Final fixes — Handoff invalid sleep dates, doubled Ask:, evening button, {name} leaks, and Skip header Settings link."""

from __future__ import annotations

import json
import re
import unittest

from playwright.sync_api import sync_playwright

from tests.records.helpers import (
    APP_DIR,
    LocalAppServer,
    full_synthetic_dataset,
    install_network_guard,
    seed_storage,
)


def _mock_clock(iso: str) -> str:
    return f"""(() => {{
        const Fixed = new Date("{iso}").getTime();
        const OrigDate = Date;
        class MockDate extends OrigDate {{
            constructor(...a) {{ if (!a.length) super(Fixed); else super(...a); }}
            static now() {{ return Fixed; }}
        }}
        window.Date = MockDate;
    }})();"""


class TestItem14FinalFixes(unittest.TestCase):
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

    def _new_page(self, *, iso: str = "2026-12-31T14:00:00", width: int = 390, height: int = 664):
        ctx = self.browser.new_context(viewport={"width": width, "height": height})
        install_network_guard(ctx, self.server.port)
        page = ctx.new_page()
        page.add_init_script(_mock_clock(iso))
        return ctx, page

    def test_1_handoff_never_prints_invalid_date_for_screen_legacy_or_bad_sleep(self) -> None:
        ctx, page = self._new_page()
        try:
            # A. Sleep entered through the Bedtime screen itself
            seed_storage(page, self.server.url, {
                "setup-done": "1",
                "child-name": "Sam",
                "child-birth": "2023-06-01",
                "child-pronoun": "he",
                "sleep-log": "[]",
            })
            page.evaluate("() => showTab('bedtime')")
            page.locator("button:has-text('Lights out')").first.click()
            page.locator("#cmd-handoff").click()
            page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")
            txt_live = page.locator("#handoff-preview").inner_text()
            self.assertNotIn("Invalid Date", txt_live)
            self.assertIn("Sleep: Asleep since ", txt_live)

            # B. Legacy HH:MM sleep-log shape (from full_synthetic_dataset / older record)
            seed_storage(page, self.server.url, {
                **full_synthetic_dataset(),
                "sleep-log": json.dumps([
                    {"night": "2026-12-29", "bed": "20:05", "wake": "06:45", "wakes": 0, "note": "Slept through"}
                ]),
            })
            page.locator("#cmd-handoff").click()
            page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")
            txt_legacy = page.locator("#handoff-preview").inner_text()
            self.assertNotIn("Invalid Date", txt_legacy)
            self.assertIn("Sleep: Woke 6:45 AM", txt_legacy)

            # C. Malformed sleep timestamps are dropped cleanly, never "Invalid Date"
            seed_storage(page, self.server.url, {
                "setup-done": "1",
                "child-name": "Sam",
                "child-birth": "2023-06-01",
                "child-pronoun": "he",
                "sleep-log": json.dumps([
                    {"night": "2026-12-29", "bedtime": "not-a-date", "wake": "bad-wake"}
                ]),
            })
            page.locator("#cmd-handoff").click()
            page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")
            txt_bad = page.locator("#handoff-preview").inner_text()
            self.assertNotIn("Invalid Date", txt_bad)
            self.assertIn("Sleep: not logged", txt_bad)

            # D. Partially valid sleep record keeps valid piece and drops invalid piece
            seed_storage(page, self.server.url, {
                "setup-done": "1",
                "child-name": "Sam",
                "child-birth": "2023-06-01",
                "child-pronoun": "he",
                "sleep-log": json.dumps([
                    {"night": "2026-12-29", "bedtime": "bad", "wake": "2026-12-30T12:45:00.000Z"}
                ]),
            })
            page.locator("#cmd-handoff").click()
            page.wait_for_function("() => !document.getElementById('log-sheet-wrap').hidden")
            txt_partial = page.locator("#handoff-preview").inner_text()
            self.assertNotIn("Invalid Date", txt_partial)
            self.assertRegex(txt_partial, r"Sleep: Woke \d{1,2}:\d{2} [AP]M")
        finally:
            ctx.close()

    def test_2_all_nudges_no_doubled_ask_and_evening_card_has_no_play_button(self) -> None:
        # Sweep all 70 nudges across ages 2–5 and he/she/they/Skip
        profiles = [
            {"child-name": "Sam", "child-birth": "2024-06-01", "child-pronoun": "he"},
            {"child-name": "Maya", "child-birth": "2023-06-01", "child-pronoun": "she"},
            {"child-name": "Alex", "child-birth": "2022-06-01", "child-pronoun": "they"},
            {"child-name": "Riley", "child-birth": "2021-06-01", "child-pronoun": "he"},
            {"child-name": "", "child-birth": "", "child-pronoun": ""},  # Skip
        ]
        for prof in profiles:
            ctx, page = self._new_page(iso="2026-12-31T14:00:00")
            try:
                seed_storage(page, self.server.url, {"setup-done": "1", **prof})
                page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
                # Render every single nudge in NUDGES on Home via shuffleHomeCard / direct index check
                results = page.evaluate("""() => {
                    const issues = [];
                    const orig = homeActionIndex;
                    for (let i = 0; i < NUDGES.length; i++) {
                        homeActionIndex = () => i;
                        renderThisWeek();
                        const askEl = document.querySelector('.home-hero-ask');
                        const cardText = document.querySelector('.home-hero')?.innerText || '';
                        if (/Ask:\\s*Ask\\b/i.test(cardText)) issues.push(`doubled Ask on idx ${i}: ${cardText}`);
                        if (/\\{[a-zA-Z]+\\}/.test(cardText)) issues.push(`placeholder on idx ${i}: ${cardText}`);
                        if (askEl && NUDGES[i].ask) {
                            const shown = askEl.innerText.trim();
                            if (/^Ask\\b/i.test(NUDGES[i].ask) && shown !== NUDGES[i].ask.trim()) {
                                issues.push(`mismatch on idx ${i}: got ${shown} vs ${NUDGES[i].ask}`);
                            }
                        }
                    }
                    homeActionIndex = orig;
                    return issues;
                }""")
                self.assertEqual(results, [], f"Issues for profile {prof}: {results}")
            finally:
                ctx.close()

        # Evening card (8:30 PM): no "10-min play" button, Done & Shuffle still present, no doubled Ask:
        ctx_ev, page_ev = self._new_page(iso="2026-12-31T20:30:00")
        try:
            seed_storage(page_ev, self.server.url, {
                "setup-done": "1",
                "child-name": "Sam",
                "child-birth": "2023-06-01",
                "child-pronoun": "he",
            })
            page_ev.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
            hero = page_ev.locator(".home-hero").inner_text()
            self.assertIn("EVENING · BEDTIME + BOOK-TALK · AGE 3", hero.upper())
            self.assertNotIn("Ask: Ask", hero)
            self.assertIn('Ask, "What made you laugh today?"', hero)
            self.assertEqual(page_ev.locator("#home-play-btn").count(), 0)
            self.assertEqual(page_ev.locator("#weekly-done-btn").count(), 1)
            self.assertEqual(page_ev.locator("#home-shuffle-btn").count(), 1)
        finally:
            ctx_ev.close()

        # Daytime card (2:00 PM): "10-min play" button still present
        ctx_day, page_day = self._new_page(iso="2026-12-31T14:00:00")
        try:
            seed_storage(page_day, self.server.url, {
                "setup-done": "1",
                "child-name": "Sam",
                "child-birth": "2023-06-01",
                "child-pronoun": "he",
            })
            page_day.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
            self.assertEqual(page_day.locator("#home-play-btn").count(), 1)
        finally:
            ctx_day.close()

    def test_3_no_unreplaced_placeholder_on_any_page_across_profiles(self) -> None:
        tabs = [
            "thisweek", "plan-hub", "child-hub", "dad", "settings",
            "meds", "sick", "doctor", "milestones", "growth",
            "vaccines", "potty", "packing", "emergency",
            "play", "meals", "bedtime", "calendar",
            "timeline", "journal", "mood", "chat",
        ]
        profiles = [
            ("he", {"child-name": "Sam", "child-birth": "2023-06-01", "child-pronoun": "he"}),
            ("she", {"child-name": "Maya", "child-birth": "2022-06-01", "child-pronoun": "she"}),
            ("they", {"child-name": "Alex", "child-birth": "2021-06-01", "child-pronoun": "they"}),
            ("approx", {"child-name": "Sam", "child-birth": "2022-12-31", "child-birth-approx": "1", "child-pronoun": "he"}),
            ("skip", {"child-name": "", "child-birth": "", "child-pronoun": ""}),
        ]
        placeholder_re = re.compile(r"\{[a-zA-Z_]+\}")
        for label, prof in profiles:
            ctx, page = self._new_page()
            try:
                seed_storage(page, self.server.url, {"setup-done": "1", **prof})
                page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
                for tab in tabs:
                    page.evaluate(f"() => showTab('{tab}')")
                    if tab == "dad":
                        for sub in ("checkin", "habits"):
                            page.evaluate(f"() => {{ dadSubTab = '{sub}'; renderDadPage(); }}")
                            txt = page.locator("#dad").inner_text()
                            self.assertIsNone(
                                placeholder_re.search(txt),
                                f"Raw placeholder in dad/{sub} ({label}): {txt}",
                            )
                            if sub == "checkin":
                                expected_name = prof["child-name"] or "your child"
                                self.assertIn(f"don't show in {expected_name}'s story.", txt)
                    else:
                        txt = page.locator(f"#{tab}").inner_text()
                        self.assertIsNone(
                            placeholder_re.search(txt),
                            f"Raw placeholder in #{tab} ({label}): {txt}",
                        )
            finally:
                ctx.close()

    def test_4_skip_header_add_name_age_button_opens_settings(self) -> None:
        ctx, page = self._new_page()
        try:
            # Go through first-run Skip button on the app's own setup screen
            seed_storage(page, self.server.url, {})
            page.locator("#setup-skip-btn").click()
            page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")

            btn = page.locator("#add-child-settings-btn")
            self.assertEqual(btn.count(), 1)
            self.assertEqual(btn.inner_text().strip(), "Add name & age in Settings")
            # No vertical scroll added at 390x664
            overflow = page.evaluate("() => { const c = document.querySelector('.content'); return c.scrollHeight - c.clientHeight; }")
            self.assertLessEqual(overflow, 0)

            btn.click()
            self.assertTrue(page.locator("#settings").is_visible())
            self.assertTrue(page.locator("#settings-name-input").is_visible())
            self.assertTrue(page.locator("#settings-birth-input").is_visible())
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
