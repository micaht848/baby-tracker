"""Item 18 — Ask's built-in tantrum QA answer matches the Meltdown card and AAP sources."""

from __future__ import annotations

import hashlib
import json
import unittest
from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_storage

ITEM17_OTHER_QA_SHA256 = "e64ed78841dd27d62af8707c4e24c54058a6fe8a90d21ae679b2964b001d1165"


class Item18TantrumQATests(unittest.TestCase):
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
        errors: list[str] = []
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
        return page, errors

    def test_1_tantrum_answer_matches_meltdown_card_across_pronouns_and_skip(self) -> None:
        profiles = [
            ("he", {"child-name": "Sam", "child-pronoun": "he", "child-birth": "2023-06-15", "setup-done": "1"}, "Keep him safe first", "Sam's feeling", "Once Sam is calm", "want him to repeat next"),
            ("she", {"child-name": "Maya", "child-pronoun": "she", "child-birth": "2023-06-15", "setup-done": "1"}, "Keep her safe first", "Maya's feeling", "Once Maya is calm", "want her to repeat next"),
            ("they", {"child-name": "Alex", "child-pronoun": "they", "child-birth": "2023-06-15", "setup-done": "1"}, "Keep them safe first", "Alex's feeling", "Once Alex is calm", "want them to repeat next"),
            ("Skip", {"setup-done": "1"}, "Keep them safe first", "your child's feeling", "Once your child is calm", "want them to repeat next"),
        ]
        for label, data, safety_phrase, feeling_phrase, calm_phrase, repeat_phrase in profiles:
            page, errors = self._new_page()
            try:
                seed_storage(page, self.server.url, data)
                page.evaluate("() => showTab('chat')")
                page.locator("#chat-input").fill("How should I handle a tantrum?")
                page.locator("#chat-send").click()
                page.wait_for_timeout(80)
                txt = page.locator("#chat-messages .msg.bot").last.inner_text()

                # Safety-first element and Meltdown card sentences
                self.assertIn("Tantrums & big behavior:", txt, label)
                self.assertIn(safety_phrase, txt, label)
                self.assertIn("stop hitting, biting, or running into danger immediately", txt, label)
                self.assertIn("Don't hit, and try not to yell.", txt, label)
                self.assertIn(feeling_phrase, txt, label)
                self.assertIn("Tantrums peak ages 1 to 3 and usually ease after 3; mention concerns to your doctor.", txt, label)
                self.assertIn(calm_phrase, txt, label)
                self.assertIn(repeat_phrase, txt, label)

                # Rejected claims removed
                self.assertNotIn("brain can't process logic", txt.lower(), label)
                self.assertNotIn("process logic", txt.lower(), label)
                self.assertNotIn("completely normal through age 4", txt.lower(), label)
                self.assertNotIn("through age 4–5", txt.lower(), label)
                self.assertNotIn("{name}", txt, label)
                self.assertEqual(errors, [], label)
            finally:
                page.close()

    def test_2_other_qa_answers_unchanged_and_meltdown_emergencies_route_to_emergency(self) -> None:
        page, errors = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1"})
            # All 21 other QA entries byte-identical to Item 17
            others = page.evaluate("() => QA.filter((_, i) => i !== 4)")
            self.assertEqual(len(others), 21)
            raw = json.dumps(others, sort_keys=True, ensure_ascii=False).encode("utf-8")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), ITEM17_OTHER_QA_SHA256)

            # Meltdown-related emergency phrases still route to emergency help, not tantrum QA
            page.evaluate("() => showTab('chat')")
            emergencies = [
                ("having a meltdown and not breathing", "Call 911"),
                ("tantrum and passed out", "Call 911"),
                ("hitting his head during a tantrum and bleeding heavily", "Call 911"),
                ("meltdown and turning blue", "Call 911"),
                ("tantrum and swallowed bleach", "Poison Control"),
            ]
            for phrase, expected in emergencies:
                kind = page.evaluate("(q) => emergencyKind(q)", phrase)
                self.assertIsNotNone(kind, f"emergencyKind missed: {phrase}")
                page.locator("#chat-input").fill(phrase)
                page.locator("#chat-send").click()
                page.wait_for_timeout(80)
                txt = page.locator("#chat-messages .msg.bot").last.inner_text()
                self.assertIn(expected, txt, f"Did not route to emergency for {phrase!r}")
                self.assertNotIn("Tantrums & big behavior:", txt, f"Wrongly returned tantrum QA for {phrase!r}")
            self.assertEqual(errors, [])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
