"""Item 13 — Evening Bedtime + Book-Talk card on Now."""

from __future__ import annotations

import json
import unittest
from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_week


def _mock_clock_script(iso_local: str) -> str:
    return f"""
    (() => {{
        const Fixed = new Date({json.dumps(iso_local)}).getTime();
        const OrigDate = Date;
        class MockDate extends OrigDate {{
            constructor(...args) {{
                if (args.length === 0) super(Fixed);
                else super(...args);
            }}
            static now() {{ return Fixed; }}
        }}
        window.Date = MockDate;
    }})();
    """


class Item13EveningCardTests(unittest.TestCase):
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

    def _open_at(self, iso_local: str, storage: dict, w: int = 390, h: int = 664):
        page = self.browser.new_page(viewport={"width": w, "height": h})
        errors: list[str] = []
        net_reqs: list[str] = []
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
        page.on("request", lambda req: net_reqs.append(req.url) if not req.url.startswith(self.server.url) else None)
        page.add_init_script(_mock_clock_script(iso_local))
        seed_week(page, self.server.url, storage)
        page.wait_for_function("() => typeof NUDGES !== 'undefined' && NUDGES.length > 0")
        return page, errors, net_reqs

    def test_1_evening_window_boundaries_and_never_outside(self) -> None:
        base = {**full_synthetic_dataset(), "setup-done": "1", "child-birth": "2023-06-01"}  # age 3 on 2026-12-31
        for iso, expect_evening in (
            ("2026-12-31T17:59:00", False),
            ("2026-12-31T18:00:00", True),
            ("2026-12-31T19:30:00", True),
            ("2026-12-31T21:59:00", True),
            ("2026-12-31T22:00:00", False),
            ("2027-01-01T00:00:00", False),
            ("2027-01-01T02:00:00", False),
            ("2027-01-01T10:00:00", False),
        ):
            page, errors, net_reqs = self._open_at(iso, base)
            try:
                kicker = page.locator(".home-hero-top .lbl").inner_text().strip().lower()
                title = page.locator(".home-hero-title").inner_text().strip()
                if expect_evening:
                    self.assertIn("evening · bedtime + book-talk", kicker, f"Expected evening at {iso}")
                    self.assertEqual(title, "Bedtime talk")
                else:
                    self.assertNotIn("evening · bedtime + book-talk", kicker, f"Unexpected evening at {iso}")
                self.assertEqual(errors, [])
                self.assertEqual(net_reqs, [])
            finally:
                page.close()

    def test_2_ages_2_to_5_and_skip_pronouns_shuffle_done_and_same_saved_shape(self) -> None:
        cases = [
            ("2024-06-01", "2", "The same book again", "he"),
            ("2023-06-01", "3", "Bedtime talk", "she"),
            ("2022-06-01", "4", "Tell me a story", "he"),
            ("2021-06-01", "5", "Read to me", "they"),
            ("", "skip", "The same book again", "they"),
        ]
        for birth, label, expected_title, pron in cases:
            data = {**full_synthetic_dataset(), "setup-done": "1", "weekly-done": "{}", "memories": "[]"}
            if birth:
                data["child-birth"] = birth
                data["child-name"] = "Sam"
                data["child-pronoun"] = pron
            else:
                data.pop("child-birth", None)
                data.pop("child-name", None)
                data["child-pronoun"] = "they"
            page, errors, net_reqs = self._open_at("2026-12-31T19:30:00", data)
            try:
                self.assertEqual(page.locator(".home-hero-title").inner_text().strip(), expected_title, f"Age {label}")
                body_txt = page.locator(".home-hero").inner_text()
                if pron == "they":
                    self.assertNotIn(" his ", f" {body_txt} ")
                    self.assertNotIn(" he ", f" {body_txt} ")
                # Nothing saved before tapping Done
                self.assertEqual(json.loads(page.evaluate("() => localStorage.getItem('memories') || '[]'")), [])

                # Shuffle moves past evening card
                page.locator("#home-shuffle-btn").click()
                shuffled_title = page.locator(".home-hero-title").inner_text().strip()
                self.assertNotEqual(shuffled_title, expected_title)
                self.assertNotIn("evening · bedtime + book-talk", page.locator(".home-hero-top .lbl").inner_text().lower())
                self.assertEqual(errors, [])
                self.assertEqual(net_reqs, [])
            finally:
                page.close()

        # Tapping Done on the evening card saves exact Item 3 shape with no new keys
        data = {**full_synthetic_dataset(), "setup-done": "1", "child-birth": "2023-06-01", "weekly-done": "{}", "memories": "[]"}
        page, errors, net_reqs = self._open_at("2026-12-31T19:30:00", data)
        try:
            keys_before = set(page.evaluate("() => Object.keys(localStorage)"))
            page.locator("#weekly-done-btn").click()
            keys_after = set(page.evaluate("() => Object.keys(localStorage)"))
            self.assertEqual(keys_after - keys_before, set())
            saved = page.evaluate("""() => {
                const mems = JSON.parse(localStorage.getItem('memories') || '[]');
                const wd = JSON.parse(localStorage.getItem('weekly-done') || '{}');
                const rec = wd[Object.keys(wd)[0]];
                return { memText: mems[0] && mems[0].text, recKeys: Object.keys(rec).sort(), title: NUDGES[rec.idx].title };
            }""")
            self.assertEqual(saved["memText"], "This week: Bedtime talk")
            self.assertEqual(saved["title"], "Bedtime talk")
            self.assertEqual(saved["recKeys"], ["at", "idx", "mem", "note", "parent"])
            self.assertEqual(errors, [])
            self.assertEqual(net_reqs, [])
        finally:
            page.close()

    def test_3_never_displaces_meds_or_backup_zero_scroll_at_390x664_and_sos_one_tap(self) -> None:
        meds = [{"id": 1, "date": "2026-12-31", "time": "18:30", "name": "Tylenol", "dose": "5 mL", "reason": "", "notes": "", "parent": "dad", "intervalHrs": 6}]
        data = {**full_synthetic_dataset(), "setup-done": "1", "child-birth": "2023-06-01", "meds": json.dumps(meds), "sick-days": "[]"}
        data.pop("last-backup", None)
        data.pop("backup-later", None)
        page, errors, net_reqs = self._open_at("2026-12-31T19:30:00", data)
        try:
            self.assertIn("evening · bedtime + book-talk", page.locator(".home-hero-top .lbl").inner_text().lower())
            self.assertTrue(page.locator("#thisweek-content").is_visible())
            self.assertIn("Tylenol", page.locator("#thisweek-content").inner_text())
            page.evaluate("() => showTab('home')")
            self.assertTrue(page.locator("#backup-reminder").is_visible())
            page.evaluate("() => showTab('thisweek')")

            # Zero vertical scroll on common case (no med ticker / no backup bar) at 390x664
            page2, e2, _ = self._open_at("2026-12-31T19:30:00", {**full_synthetic_dataset(), "setup-done": "1", "child-birth": "2023-06-01", "meds": "[]", "sick-days": "[]", "last-backup": "2026-12-31T12:00:00.000Z"})
            try:
                overflow = page2.evaluate("() => Math.max(0, document.documentElement.scrollHeight - window.innerHeight)")
                self.assertEqual(overflow, 0, f"Evening Home overflowed by {overflow}px at 390x664")
                self.assertEqual(e2, [])
            finally:
                page2.close()

            # Emergency 1 tap away
            page.evaluate("() => showTab('emergency')")
            self.assertTrue(page.locator("#emergency").is_visible())
            self.assertEqual(errors, [])
            self.assertEqual(net_reqs, [])
        finally:
            page.close()

    def test_4_birthday_week_exact_and_approx_ages_2_to_5_and_item12_parity_outside_evening(self) -> None:
        # Checker exact repro: Thu Dec 31, 2026 7:30 PM, age-only 4 (child-birth 2022-12-31, approx=1)
        repro = {
            **full_synthetic_dataset(),
            "setup-done": "1",
            "child-birth": "2022-12-31",
            "child-birth-approx": "1",
            "weekly-done": "{}",
            "memories": "[]",
        }
        page, errors, net_reqs = self._open_at("2026-12-31T19:30:00", repro)
        try:
            self.assertEqual(page.locator(".home-hero-top .lbl").inner_text().strip().lower(), "evening · bedtime + book-talk · age 4")
            self.assertEqual(page.locator(".home-hero-title").inner_text().strip(), "Tell me a story")
            self.assertEqual(errors, [])
            self.assertEqual(net_reqs, [])
        finally:
            page.close()

        # Ages 2–5 with birthday on Monday (Dec 28), midweek (Wed Dec 30), today (Thu Dec 31),
        # and Sunday (Jan 3, when child is still prior age on Thu Dec 31), both exact and approximate
        expected_titles = {2: "The same book again", 3: "Bedtime talk", 4: "Tell me a story", 5: "Read to me"}
        for target_age in (2, 3, 4, 5):
            birth_year = 2026 - target_age
            for bday, expected_age in (
                (f"{birth_year}-12-28", target_age),  # Monday of birthday week
                (f"{birth_year}-12-30", target_age),  # Midweek before today
                (f"{birth_year}-12-31", target_age),  # Today (birthday itself)
                (f"{birth_year + 1}-01-03", max(2, target_age - 1)),  # Upcoming Sunday (still prior age on Dec 31)
            ):
                for approx in ("", "1"):
                    data = {**full_synthetic_dataset(), "setup-done": "1", "child-birth": bday}
                    if approx:
                        data["child-birth-approx"] = "1"
                    else:
                        data.pop("child-birth-approx", None)
                    p2, e2, n2 = self._open_at("2026-12-31T19:30:00", data)
                    try:
                        kicker = p2.locator(".home-hero-top .lbl").inner_text().strip().lower()
                        title = p2.locator(".home-hero-title").inner_text().strip()
                        self.assertEqual(kicker, f"evening · bedtime + book-talk · age {expected_age}", f"bday={bday} approx={approx}")
                        self.assertEqual(title, expected_titles[expected_age], f"bday={bday} approx={approx}")
                        self.assertEqual(e2, [])
                        self.assertEqual(n2, [])
                    finally:
                        p2.close()

        # Outside evening window and outside a birthday week: Home matches Item 12 (same idea, Shuffle order, Done)
        normal = {
            **full_synthetic_dataset(),
            "setup-done": "1",
            "child-birth": "2023-06-01",
            "weekly-start": "2026-12-28",
            "weekly-done": "{}",
            "memories": "[]",
        }
        p3, e3, n3 = self._open_at("2026-12-31T11:00:00", normal)
        try:
            info = p3.evaluate("""() => {
                const cur = currentNudgeIndex();
                const first = homeActionIndex(new Date());
                homeShuffleOffset = 1;
                const second = homeActionIndex(new Date());
                homeShuffleOffset = 0;
                const pool = nudgePool(3);
                const expectedSecond = pool[(pool.indexOf(cur) + 1) % pool.length];
                return { cur, first, second, expectedSecond };
            }""")
            self.assertEqual(info["first"], info["cur"])
            self.assertEqual(info["second"], info["expectedSecond"])
            self.assertEqual(p3.locator(".home-hero-top .lbl").inner_text().strip().lower(), "this week · age 3")
            self.assertEqual(e3, [])
            self.assertEqual(n3, [])
        finally:
            p3.close()


if __name__ == "__main__":
    unittest.main()
