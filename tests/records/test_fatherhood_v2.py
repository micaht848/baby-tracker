"""Fatherhood v2 tests: all 7 approved items, layout/scrolling, a11y, and offline safety."""

import json
import pathlib
import sys
import unittest

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import (
    APP_DIR,
    LocalAppServer,
    SYNTHETIC_CHILD,
    dump_storage,
    full_synthetic_dataset,
    seed_storage,
)


class FatherhoodV2Tests(unittest.TestCase):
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
        external_requests = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def _route(r):
            if r.request.url.startswith(self.server.url):
                r.continue_()
            else:
                external_requests.append(r.request.url)
                r.abort()

        page.route("**/*", _route)
        return page, errors, external_requests

    def test_1_play10_sheet_timer_focus_and_sos_visible(self) -> None:
        page, errors, ext = self._new_page(390, 664)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_timeout(100)

            page.evaluate("() => showTab('thisweek')")
            play_btn = page.locator("#home-play-btn")
            self.assertEqual(play_btn.count(), 1)
            play_btn.focus()
            page.keyboard.press("Enter")

            self.assertFalse(page.locator("#log-sheet-wrap").is_hidden())
            self.assertEqual(page.locator("#log-sheet-title").inner_text().strip(), "10-minute play")
            self.assertEqual(page.locator("#play-timer-display").inner_text().strip(), "10:00")

            # #cmd-bar [data-tab=more] stays visible, uncovered, and reachable in the bottom bar below the sheet
            sos_box = page.locator("#cmd-bar [data-tab=more]").bounding_box()
            sheet_box = page.locator("#log-sheet-wrap").bounding_box()
            self.assertIsNotNone(sos_box)
            self.assertIsNotNone(sheet_box)
            self.assertGreaterEqual(sos_box["height"], 43.5)
            self.assertLessEqual(sos_box["y"] + sos_box["height"], 664)
            self.assertLessEqual(sheet_box["y"] + sheet_box["height"], sos_box["y"] + 2)
            uncovered = page.evaluate("""() => {
                const btn = document.querySelector('#cmd-bar [data-tab=more]');
                const r = btn.getBoundingClientRect();
                const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                return !!(hit && (hit === btn || btn.contains(hit)));
            }""")
            self.assertTrue(uncovered, "#cmd-bar [data-tab=more] must remain uncovered while play10 sheet is open")

            # Start timer, verify countdown ticks, pause, resume, reset
            page.locator("#play-timer-toggle").click()
            self.assertEqual(page.locator("#play-timer-toggle").inner_text().strip(), "Pause")
            self.assertEqual(page.locator("#play-timer-status").inner_text().strip(), "Timer started.")
            self.assertFalse(page.locator("#play-timer-reset").is_hidden())
            page.wait_for_timeout(1150)
            self.assertNotEqual(page.locator("#play-timer-display").inner_text().strip(), "10:00")

            page.locator("#play-timer-toggle").click()
            self.assertEqual(page.locator("#play-timer-toggle").inner_text().strip(), "Resume")
            self.assertEqual(page.locator("#play-timer-status").inner_text().strip(), "Timer paused.")

            page.locator("#play-timer-reset").click()
            self.assertEqual(page.locator("#play-timer-display").inner_text().strip(), "10:00")
            self.assertTrue(page.locator("#play-timer-reset").is_hidden())
            self.assertEqual(page.locator("#play-timer-toggle").inner_text().strip(), "Start 10-minute timer")

            # Start again then Escape closes sheet, clears interval, and returns focus to #home-play-btn
            page.locator("#play-timer-toggle").click()
            page.keyboard.press("Escape")
            self.assertTrue(page.locator("#log-sheet-wrap").is_hidden())
            self.assertEqual(page.evaluate("() => playTimerId"), None)
            self.assertEqual(page.evaluate("() => document.activeElement?.id"), "home-play-btn")

            self.assertEqual(errors, [])
            self.assertEqual(ext, [])
        finally:
            page.close()

    def test_2_coparent_handoff_summary_and_in_page_copy_status(self) -> None:
        page, errors, ext = self._new_page(390, 664)
        try:
            data = full_synthetic_dataset()
            seed_storage(page, self.server.url, data)
            page.wait_for_timeout(120)

            # Stub clipboard in page context so copyHandoff succeeds deterministically
            page.evaluate("""() => {
                window.__copiedText = null;
                Object.defineProperty(navigator, 'clipboard', {
                    configurable: true,
                    value: { writeText: async (t) => { window.__copiedText = t; } }
                });
            }""")

            page.evaluate("() => openSheet('handoff')")
            self.assertFalse(page.locator("#log-sheet-wrap").is_hidden())
            self.assertEqual(page.locator("#log-sheet-title").inner_text().strip(), "Co-parent handoff")

            preview = page.locator("#handoff-preview").inner_text()
            self.assertIn("Sam handoff —", preview)
            self.assertIn("Meds (last 24h):", preview)
            self.assertIn("Sleep:", preview)
            self.assertIn("Mood:", preview)
            self.assertIn("Meals:", preview)
            self.assertNotRegex(preview, r"\b20\d\d-\d\d-\d\d\b")

            # #cmd-bar [data-tab=more] stays visible, uncovered, and reachable in the bottom bar below the sheet
            sos_box = page.locator("#cmd-bar [data-tab=more]").bounding_box()
            sheet_box = page.locator("#log-sheet-wrap").bounding_box()
            self.assertIsNotNone(sos_box)
            self.assertIsNotNone(sheet_box)
            self.assertGreaterEqual(sos_box["height"], 43.5)
            self.assertLessEqual(sos_box["y"] + sos_box["height"], 664)
            self.assertLessEqual(sheet_box["y"] + sheet_box["height"], sos_box["y"] + 2)
            uncovered = page.evaluate("""() => {
                const btn = document.querySelector('#cmd-bar [data-tab=more]');
                const r = btn.getBoundingClientRect();
                const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
                return !!(hit && (hit === btn || btn.contains(hit)));
            }""")
            self.assertTrue(uncovered, "#cmd-bar [data-tab=more] must remain uncovered while handoff sheet is open")

            page.locator("#handoff-copy-btn").click()
            page.wait_for_timeout(50)
            self.assertEqual(
                page.locator("#handoff-copy-status").inner_text().strip(),
                "Copied. Paste into a text.",
            )
            self.assertEqual(page.evaluate("() => window.__copiedText"), preview)

            # Fallback status when clipboard rejects (never alert())
            page.evaluate("""() => {
                Object.defineProperty(navigator, 'clipboard', {
                    configurable: true,
                    value: { writeText: async () => { throw new Error('denied'); } }
                });
            }""")
            page.locator("#handoff-copy-btn").click()
            page.wait_for_timeout(50)
            self.assertIn(
                "Couldn't copy automatically",
                page.locator("#handoff-copy-status").inner_text(),
            )

            self.assertEqual(errors, [])
            self.assertEqual(ext, [])
        finally:
            page.close()

    def test_3_seven_habits_tracker_storage_and_focus(self) -> None:
        page, errors, ext = self._new_page(390, 844)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_timeout(100)

            page.evaluate("() => showTab('dad')")
            page.locator("#dad-tab-habits").click()
            self.assertFalse(page.locator("#dad-pane-habits").is_hidden())

            # Zero localStorage write before user clicks a habit
            self.assertNotIn("dad-habits", dump_storage(page))
            self.assertEqual(page.locator("#dad-habit-count").inner_text().strip(), "0 of 7")

            habit_ids = ["play", "read", "praise", "bedtime", "calm", "phone", "self"]
            for hid in habit_ids:
                btn = page.locator(f"#habit-btn-{hid}")
                self.assertEqual(btn.count(), 1)
                self.assertEqual(btn.get_attribute("role"), "checkbox")
                self.assertEqual(btn.get_attribute("aria-checked"), "false")

            # Toggle two habits and verify focus stays on clicked row and storage persists
            page.locator("#habit-btn-play").click()
            self.assertEqual(page.evaluate("() => document.activeElement?.id"), "habit-btn-play")
            self.assertEqual(page.locator("#habit-btn-play").get_attribute("aria-checked"), "true")
            self.assertEqual(page.locator("#dad-habit-count").inner_text().strip(), "1 of 7")

            page.locator("#habit-btn-phone").click()
            self.assertEqual(page.locator("#dad-habit-count").inner_text().strip(), "2 of 7")

            saved = json.loads(dump_storage(page)["dad-habits"])
            self.assertEqual(len(saved), 1)
            wk_data = next(iter(saved.values()))
            self.assertTrue(wk_data.get("play"))
            self.assertTrue(wk_data.get("phone"))

            # Toggle off
            page.locator("#habit-btn-play").click()
            self.assertEqual(page.locator("#habit-btn-play").get_attribute("aria-checked"), "false")
            self.assertEqual(page.locator("#dad-habit-count").inner_text().strip(), "1 of 7")

            self.assertEqual(errors, [])
            self.assertEqual(ext, [])
        finally:
            page.close()

    def test_4_offline_ask_answers_and_existing_qa_and_emergency_intact(self) -> None:
        page, errors, ext = self._new_page(390, 844)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_timeout(100)

            cases = [
                # Natural single-phrase queries for all 7 new topics (no multi-tag stuffing)
                ("child-led play", "Child-led play:"),
                ("rough play", "Child-led play:"),
                ("playtime", "Child-led play:"),
                ("conversational reading", "Reading as a conversation:"),
                ("reading together", "Reading as a conversation:"),
                ("praise", "Specific praise:"),
                ("good job", "Specific praise:"),
                ("time-out", "Calm discipline"),
                ("spanking", "Calm discipline"),
                ("co-parent", "Co-parent teamwork:"),
                ("stepdad", "Co-parent teamwork:"),
                ("phone away", "Phone-free routines:"),
                ("my phone", "Phone-free routines:"),
                ("phone-free", "Phone-free routines:"),
                ("meals and bedtime", "Phone-free routines:"),
                ("water safety", "Water, street, and gun safety:"),
                ("crosswalk", "Water, street, and gun safety:"),
                ("gun safety", "Water, street, and gun safety:"),
                # Existing QA entries intact on single-phrase and full queries
                ("screen time", "Screen time:"),
                ("sleep", "Sleep at age"),
                ("social", "Social development:"),
                ("language", "Language development:"),
                ("Why does he throw tantrums?", "Tantrums"),
                ("How do I handle picky eating?", "Picky eating:"),
            ]
            for query, expected in cases:
                ans = page.evaluate("(q) => localAnswer(q)", query)
                self.assertIsNotNone(ans, f"No offline answer for: {query}")
                self.assertIn(expected, ans, f"Wrong answer for {query}: {ans}")

            # Emergency still triggers 911 first
            page.evaluate("() => showTab('chat')")
            page.locator("#chat-input").fill("my child is not breathing")
            page.locator("#chat-send").click()
            bot_txt = page.locator("#chat-messages .msg.bot").last.inner_text()
            self.assertIn("911", bot_txt)

            self.assertEqual(errors, [])
            self.assertEqual(ext, [])
        finally:
            page.close()

    def test_5_dad_mental_health_and_veteran_support_unique_ids(self) -> None:
        page, errors, ext = self._new_page(390, 844)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_timeout(100)

            page.evaluate("() => showTab('dad')")
            # Always visible in Habits & Help
            page.locator("#dad-tab-habits").click()
            sup_card = page.locator("#dad-support-card")
            sup_text = sup_card.inner_text()
            self.assertIn("Depression in men doesn't always look like sadness", sup_text)
            self.assertIn("988", sup_text)
            self.assertIn("Veterans Crisis Line", sup_text)
            self.assertIn("838255", sup_text)
            self.assertIn("VA Parenting for Veterans", sup_text)
            self.assertEqual(
                page.locator("#sup-va-course").get_attribute("href"),
                "https://www.veterantraining.va.gov/parenting/",
            )

            # Check in as 'rough' -> switches to Check-in tab and shows support immediately
            page.locator("#dad-tab-checkin").click()
            page.locator("#dad-checkin-card button.checkin-btn:has-text('Rough')").click()
            chk_text = page.locator("#dad-checkin-card").inner_text()
            self.assertIn("Veterans Crisis Line", chk_text)
            self.assertEqual(page.locator("#chk-988").count(), 1)
            self.assertEqual(page.locator("#sup-988").count(), 1)

            # No duplicate IDs in DOM
            dups = page.evaluate("""() => {
                const seen = new Set(), dup = [];
                for (const el of document.querySelectorAll('[id]')) {
                    if (seen.has(el.id)) dup.push(el.id);
                    seen.add(el.id);
                }
                return dup;
            }""")
            self.assertEqual(dups, [], f"Duplicate DOM IDs: {dups}")

            self.assertEqual(errors, [])
            self.assertEqual(ext, [])
        finally:
            page.close()

    def test_6_flexible_coparent_labels_without_breaking_saved_keys(self) -> None:
        page, errors, ext = self._new_page(390, 844)
        try:
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_timeout(100)

            # Not written on page load
            self.assertNotIn("coparent-label", dump_storage(page))
            self.assertEqual(page.evaluate("() => getCoparentLabel()"), "Co-parent")
            self.assertEqual(page.evaluate("() => getDadName()"), "Dad")
            self.assertEqual(page.locator("#pbtn-mom").inner_text().strip(), "Co-parent")

            # Set custom dad name and co-parent label in Settings
            page.evaluate("() => showTab('settings')")
            page.locator("#set-row-phone").click()
            page.locator("#settings-name").fill("Marcus")
            page.locator("#settings-coparent").fill("Alex")
            page.locator("#set-body-phone button.save-btn").click()
            page.wait_for_timeout(50)

            st = dump_storage(page)
            self.assertEqual(st.get("dad-name"), "Marcus")
            self.assertEqual(st.get("coparent-label"), "Alex")
            self.assertEqual(page.evaluate("() => getDadName()"), "Marcus")
            self.assertEqual(page.evaluate("() => getCoparentLabel()"), "Alex")

            for btn_id in ("pbtn-dad", "vf-dad", "mf-dad", "mdf-dad", "jf-dad"):
                self.assertEqual(page.locator(f"#{btn_id}").inner_text().strip(), "Marcus")
            for btn_id in ("pbtn-mom", "vf-mom", "mf-mom", "mdf-mom", "jf-mom"):
                self.assertEqual(page.locator(f"#{btn_id}").inner_text().strip(), "Alex")

            # Switching parent keeps 'mom'/'dad' stored value
            page.locator("#pbtn-mom").click()
            self.assertEqual(dump_storage(page).get("currentParent"), "mom")
            self.assertIn("Alex", page.locator("#parent-indicator").inner_text())
            self.assertIn("Alex", page.evaluate("() => parentTag('mom')"))
            self.assertIn("Marcus", page.evaluate("() => parentTag('dad')"))

            # Clearing co-parent label removes key and reverts to Co-parent
            page.locator("#settings-coparent").fill("")
            page.locator("#set-body-phone button.save-btn").click()
            page.wait_for_timeout(50)
            self.assertNotIn("coparent-label", dump_storage(page))
            self.assertEqual(page.locator("#pbtn-mom").inner_text().strip(), "Co-parent")

            self.assertEqual(errors, [])
            self.assertEqual(ext, [])
        finally:
            page.close()

    def test_7_dad_subtabs_keyboard_low_scroll_and_responsive_a11y(self) -> None:
        page, errors, ext = self._new_page(390, 664)
        try:
            seed_storage(page, self.server.url, full_synthetic_dataset())
            page.wait_for_timeout(120)

            page.evaluate("() => showTab('thisweek')")
            # #thisweek has low scrolling at 390x664 and zero scrolling at 390x844
            home_664 = page.evaluate("""() => {
                const c = document.querySelector('.content');
                return { scrollHeight: c.scrollHeight, clientHeight: c.clientHeight };
            }""")
            self.assertLessEqual(
                home_664["scrollHeight"],
                home_664["clientHeight"] + 120,
                f"Home scrolls too much at 390x664: {home_664}",
            )
            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(20)
            home_844 = page.evaluate("""() => {
                const c = document.querySelector('.content');
                return { scrollHeight: c.scrollHeight, clientHeight: c.clientHeight };
            }""")
            self.assertLessEqual(
                home_844["scrollHeight"],
                home_844["clientHeight"],
                f"Home should fit 390x844 without scrolling: {home_844}",
            )
            page.set_viewport_size({"width": 390, "height": 664})
            page.wait_for_timeout(20)

            # Your page (#dad) sub-tabs & keyboard navigation
            page.evaluate("() => showTab('dad')")
            self.assertEqual(page.locator("#dad-tab-checkin").get_attribute("aria-selected"), "true")
            self.assertEqual(page.locator("#dad-tab-habits").get_attribute("aria-selected"), "false")
            self.assertFalse(page.locator("#dad-pane-checkin").is_hidden())
            self.assertTrue(page.locator("#dad-pane-habits").is_hidden())

            # Recent weeks disclosure starts collapsed
            toggle = page.locator("#dad-recent-toggle")
            self.assertEqual(toggle.get_attribute("aria-expanded"), "false")
            checkin_h_collapsed = page.evaluate("() => document.querySelector('.content').scrollHeight")
            toggle.click()
            self.assertEqual(page.locator("#dad-recent-toggle").get_attribute("aria-expanded"), "true")
            checkin_h_expanded = page.evaluate("() => document.querySelector('.content').scrollHeight")
            self.assertGreater(checkin_h_expanded, checkin_h_collapsed)

            # Keyboard ArrowRight / ArrowLeft / Home / End on tablist
            page.locator("#dad-tab-checkin").focus()
            page.keyboard.press("ArrowRight")
            self.assertEqual(page.evaluate("() => document.activeElement?.id"), "dad-tab-habits")
            self.assertFalse(page.locator("#dad-pane-habits").is_hidden())
            self.assertTrue(page.locator("#dad-pane-checkin").is_hidden())

            page.keyboard.press("Home")
            self.assertEqual(page.evaluate("() => document.activeElement?.id"), "dad-tab-checkin")
            self.assertFalse(page.locator("#dad-pane-checkin").is_hidden())

            page.keyboard.press("End")
            self.assertEqual(page.evaluate("() => document.activeElement?.id"), "dad-tab-habits")
            self.assertFalse(page.locator("#dad-pane-habits").is_hidden())

            # Responsive layout, tap targets >=44px, text >=14px, 0 overflow across day/night, 320/390, and 200% text
            for look in ("day", "night"):
                page.evaluate("(lk) => { localStorage.setItem('look', lk); applyLook(); }", look)
                for w, h, root_pct in ((320, 568, 100), (390, 664, 100), (390, 844, 100), (390, 844, 200)):
                    page.set_viewport_size({"width": w, "height": h})
                    page.evaluate("(pct) => { document.documentElement.style.fontSize = pct + '%'; }", root_pct)
                    page.wait_for_timeout(25)

                    screens = [
                        ("thisweek", None),
                        ("dad", "checkin"),
                        ("dad", "habits"),
                        ("settings", None),
                    ]
                    for tab, sub in screens:
                        page.evaluate("(t) => showTab(t)", tab)
                        if sub:
                            page.evaluate("(s) => setDadSubTab(s)", sub)
                        if tab == "settings":
                            page.evaluate("() => { const b = document.getElementById('set-body-phone'); if (b) b.hidden = false; }")
                        page.wait_for_timeout(15)

                        res = page.evaluate("""() => {
                            const sec = document.querySelector('.section.active');
                            const overflow = document.documentElement.scrollWidth > window.innerWidth;
                            const smallTaps = [];
                            const smallTexts = [];
                            for (const el of sec.querySelectorAll('button, a[href], input, select, [role="checkbox"], [role="tab"]')) {
                                const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
                                if (r.width === 0 || r.height === 0 || cs.visibility === 'hidden' || cs.display === 'none') continue;
                                if (r.width < 43.5 || r.height < 43.5) {
                                    smallTaps.push({id: el.id, tag: el.tagName, w: Math.round(r.width), h: Math.round(r.height)});
                                }
                            }
                            const walker = document.createTreeWalker(sec, NodeFilter.SHOW_TEXT);
                            const seen = new Set();
                            let n;
                            while ((n = walker.nextNode())) {
                                if (!n.nodeValue || !n.nodeValue.trim()) continue;
                                const el = n.parentElement;
                                if (!el || seen.has(el)) continue;
                                seen.add(el);
                                const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
                                if (r.width === 0 || r.height === 0 || cs.visibility === 'hidden' || cs.display === 'none') continue;
                                const fs = parseFloat(cs.fontSize);
                                if (fs < 13.9) smallTexts.push({tag: el.tagName, cls: el.className, fs});
                            }
                            return {overflow, smallTaps, smallTexts};
                        }""")
                        ctx = f"{look}/{w}x{h}/{root_pct}%/{tab}/{sub}"
                        self.assertFalse(res["overflow"], f"Horizontal overflow on {ctx}")
                        self.assertEqual(res["smallTaps"], [], f"Small tap targets on {ctx}: {res['smallTaps']}")
                        self.assertEqual(res["smallTexts"], [], f"Small text on {ctx}: {res['smallTexts']}")

            self.assertEqual(errors, [])
            self.assertEqual(ext, [])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
