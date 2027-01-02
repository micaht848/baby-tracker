"""Item 10 — Remove the four AI pages (Research, Toys, Tips, Home)."""

from __future__ import annotations

import json
import unittest
from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_storage

REMOVED_TABS = ("research", "toys", "tips", "home")


class Item10RemoveAiPagesTests(unittest.TestCase):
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
        ai_requests: list[str] = []
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
        page.on("request", lambda req: ai_requests.append(req.url) if "/api/ai" in req.url else None)
        return page, errors, ai_requests

    def test_1_removed_pages_gone_and_hashes_and_calls_land_on_now_with_no_ai_requests(self) -> None:
        page, errors, ai_requests = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1"})
            # None of the four section IDs exist in DOM
            for tab in REMOVED_TABS:
                self.assertEqual(page.locator(f"#{tab}").count(), 0, f"Removed section #{tab} still exists")
                # Calling showTab(removed) lands on Now without error or AI request
                page.evaluate("(t) => showTab(t)", tab)
                self.assertTrue(page.locator("#home").evaluate("el => el.classList.contains('active')"))

            # Old hash bookmarks land on Now
            for tab in REMOVED_TABS:
                page.goto(f"{self.server.url}/#{tab}", wait_until="domcontentloaded")
                page.wait_for_function("() => document.getElementById('thisweek').classList.contains('active')")

            # No tile, tab, or button in Now, Plan, or Records points at a removed page
            for grp in ("week", "plan", "child"):
                page.evaluate("(g) => showGroup(g)", grp)
                bad = page.evaluate("""(removed) => {
                    const out = [];
                    for (const el of document.querySelectorAll('button, a')) {
                        const oc = el.getAttribute('onclick') || '';
                        const href = el.getAttribute('href') || '';
                        for (const t of removed) {
                            if (oc.includes("'" + t + "'") || href === '#' + t) out.push(oc || href);
                        }
                    }
                    return out;
                }""", list(REMOVED_TABS))
                self.assertEqual(bad, [], f"Found dead link to removed page in group {grp}: {bad}")

            self.assertEqual(ai_requests, [], f"Unexpected AI requests: {ai_requests}")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_2_ask_builtin_answers_and_emergency_detection_intact_offline(self) -> None:
        page, errors, ai_requests = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1"})
            page.evaluate("() => showTab('chat')")
            # Built-in offline answer (sleep)
            page.locator("#chat-input").fill("sleep")
            page.locator("#chat-send").click()
            self.assertIn("Sleep at age", page.locator("#chat-messages").inner_text())

            # Emergency 911 detection
            page.locator("#chat-input").fill("not breathing")
            page.locator("#chat-send").click()
            self.assertGreater(page.locator('#chat-messages a[href="tel:911"]').count(), 0)

            # Poison Control detection
            page.locator("#chat-input").fill("swallowed pills")
            page.locator("#chat-send").click()
            self.assertGreater(page.locator('#chat-messages a[href="tel:18002221222"]').count(), 0)

            self.assertEqual(ai_requests, [], "Built-in Ask + emergency detection must not call /api/ai")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_3_backup_holding_old_ai_keys_restores_all_keys_intact(self) -> None:
        page, errors, ai_requests = self._new_page()
        try:
            seed = {**full_synthetic_dataset(), "setup-done": "1", "ai-share": "logs", "ai-used": json.dumps({"day": "2026-12-31", "n": 3})}
            seed_storage(page, self.server.url, seed)
            raw = page.evaluate("() => { const r = {}; for (const k of Object.keys(localStorage)) r[k] = localStorage.getItem(k); return r; }")
            backup = json.dumps({"app": "dad-tracker", "version": 2, "exportedAt": "2026-12-31T12:00:00.000Z", "raw": raw})

            page.evaluate("() => { localStorage.clear(); sessionStorage.clear(); }")
            page.reload(wait_until="domcontentloaded")
            page.locator("#setup-other-btn").click()
            page.locator('#child-setup input[type="file"][onchange="pickBackup(this)"]').set_input_files({
                "name": "old-ai-backup.json",
                "mimeType": "application/json",
                "buffer": backup.encode("utf-8"),
            })
            page.locator("#setup-restore button.save-btn").click()
            page.wait_for_function("() => document.getElementById('child-setup').hidden")

            self.assertEqual(page.evaluate("() => localStorage.getItem('ai-share')"), "logs")
            self.assertEqual(page.evaluate("() => localStorage.getItem('ai-used')"), json.dumps({"day": "2026-12-31", "n": 3}))
            self.assertEqual(page.evaluate("() => localStorage.getItem('child-name')"), "Sam")
            self.assertEqual(ai_requests, [])
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_4_emergency_button_uncovered_when_ai_ask_open_via_ask(self) -> None:
        """Opening #ai-ask through a real remaining route (Ask) keeps #cmd-bar [data-tab=more] uncovered and 1-tap reachable."""
        page, errors, ai_requests = self._new_page()
        try:
            data = {**full_synthetic_dataset(), "setup-done": "1"}
            data.pop("ai-share", None)
            seed_storage(page, self.server.url, data)
            page.evaluate("() => showTab('chat')")
            page.locator("#chat-input").fill("Best rainy afternoon museum craft?")
            page.locator("#chat-send").click()
            page.wait_for_function("() => !document.getElementById('ai-ask').hidden")
            self.assertTrue(page.locator("#ai-ask").is_visible(), "#ai-ask did not open via Ask")

            # #cmd-bar [data-tab=more] must remain uncovered and open Emergency in one tap
            page.evaluate("() => showTab('emergency')")
            self.assertTrue(page.locator("#emergency").is_visible())
            self.assertTrue(page.locator("#ai-ask").is_hidden())
            self.assertEqual(ai_requests, [], "Should not call /api/ai before consent")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_5_fever_answer_has_no_removed_tab_reference_and_all_other_qa_unchanged_from_item_9(self) -> None:
        """Fever answer removes only the dead Home-tab sentence; every other QA entry matches baseline verbatim."""
        import pathlib, re

        repo_root = APP_DIR.parent
        before_html = (repo_root / "results" / "before-pocket-deck" / "index.html").read_text(encoding="utf-8")
        after_html = (APP_DIR / "index.html").read_text(encoding="utf-8")

        def extract_qa_lines(html: str) -> list[str]:
            m = re.search(r"const QA = \[\n(.*?)\n\];", html, re.S)
            self.assertIsNotNone(m, "Could not locate const QA array")
            return [line.strip() for line in m.group(1).splitlines() if line.strip().startswith("{ src:")]

        before_qa = extract_qa_lines(before_html)
        after_qa = extract_qa_lines(after_html)
        self.assertEqual(len(before_qa), len(after_qa), "QA entry count changed")

        dead_sentence = " Check the <em>Home</em> tab for his age-specific medicine list."
        expected_tantrum_item18 = (
            "{ src:['AAP: Top tips for surviving tantrums',"
            "'https://www.healthychildren.org/English/family-life/family-dynamics/communication-discipline/Pages/Temper-Tantrums.aspx'], "
            "tags:['tantrum','meltdown','behavior','angry','mad','hitting','biting','aggressive'], band:'any', "
            "a:say`<strong>Tantrums &amp; big behavior:</strong> Keep him safe first — stop hitting, biting, or running into danger immediately. "
            "Don't hit, and try not to yell. Stay calm yourself, notice {name}'s feeling first, then wait it out. "
            "Tantrums peak ages 1 to 3 and usually ease after 3; mention concerns to your doctor. "
            "Once {name} is calm, use a calm warning and a short, related consequence if needed. "
            "Praise what you want him to repeat next.` },"
        )
        fever_found = False
        tantrum_found = False
        unchanged_count = 0
        for old_line, new_line in zip(before_qa, after_qa):
            if "When to call the doctor:" in old_line:
                fever_found = True
                self.assertEqual(new_line, old_line.replace(dead_sentence, ""))
                for bad in ("Home tab", "<em>Home</em>", "Research tab", "Toys tab", "Tips tab"):
                    self.assertNotIn(bad, new_line)
            elif "Tantrums &amp; big behavior:" in old_line:
                tantrum_found = True
                self.assertEqual(new_line, expected_tantrum_item18)
            else:
                unchanged_count += 1
                self.assertEqual(new_line, old_line, f"Non-fever/non-tantrum QA entry changed:\n{old_line}\nvs\n{new_line}")
        self.assertTrue(fever_found, "Fever QA entry not found")
        self.assertTrue(tantrum_found, "Tantrum QA entry not found")
        self.assertEqual(unchanged_count, 20)

        # Also verify rendered fever answer in Ask UI has no dead tab reference
        page, errors, ai_requests = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1"})
            page.evaluate("() => showTab('chat')")
            page.locator("#chat-input").fill("fever")
            page.locator("#chat-send").click()
            msg = page.locator("#chat-messages").inner_text()
            self.assertIn("When to call the doctor:", msg)
            self.assertNotIn("Home tab", msg)
            self.assertEqual(ai_requests, [])
            self.assertEqual(errors, [])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
