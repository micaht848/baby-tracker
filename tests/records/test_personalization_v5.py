"""Personalization v5 Playwright tests for Dad Tracker.

Tests all 5 approved personalization features strictly per v5-personalization-spec.md:
1. Pin top 4 Home actions (#thisweek + Settings -> Personalize + Track fallback).
2. Hide unused trackers (#track + Settings -> Personalize, never hiding Medicine/Sick/Vaccines/Bedtime).
3. Child interests & food notes + Bedtime book picker from Bookshelf (dad-books) + Ask consent gate.
4. Multiple kids (safe per-key parked storage, crash-safe switching, low-space guard, second-tab reload,
   damaged index rebuild, remove/undo, backup/restore) & custom caregiver names.
5. Routine targets (nap & bedtime) & selectable WCAG-AA accent colors (Day & Night).

Also verifies 0px extra scroll on Today/Track/Dad/More at 390x844, >=44px tap targets,
>=14px text, 0px horizontal overflow (320px/390px, 100%/200%), WCAG-AA contrast,
0 external requests, and 0 page errors.

Uses only synthetic kids ("Sam" and "Mia").
"""

from __future__ import annotations

import json
import pathlib
import tempfile
import unittest

from playwright.sync_api import sync_playwright

try:
    from .helpers import (
        ALL_TABS,
        APP_DIR,
        LocalAppServer,
        SELECTORS,
        SYNTHETIC_CHILD,
        dump_storage,
        full_synthetic_dataset,
        install_network_guard,
        seed_storage,
    )
except ImportError:
    from helpers import (  # type: ignore[no-redef]
        ALL_TABS,
        APP_DIR,
        LocalAppServer,
        SELECTORS,
        SYNTHETIC_CHILD,
        dump_storage,
        full_synthetic_dataset,
        install_network_guard,
        seed_storage,
    )


V5_KEYS = (
    "dad-home-pins",
    "dad-track-hidden",
    "dad-child-foods",
    "dad-routine",
    "dad-accent",
    "dad-kids",
)

SHARED_KEYS = {
    "contacts",
    "insurance",
    "meal-prefs",
    "meal-plan",
    "meal-history",
    "meal-keepers",
    "events",
    "dad-books",
    "dad-name",
    "coparent-label",
    "currentParent",
    "setup-done",
    "dad-checkins",
    "dad-goals",
    "dad-notes",
    "dad-habits",
    "ai-share",
    "ai-used",
    "look",
    "last-backup",
    "backup-later",
    "dad-home-pins",
    "dad-accent",
}


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _css_rgb_to_tuple(css_val: str) -> tuple[int, int, int]:
    s = css_val.strip()
    if s.startswith("#"):
        return _hex_to_rgb(s)
    inside = s[s.find("(") + 1 : s.find(")")]
    parts = [int(float(x.strip())) for x in inside.split(",")[:3]]
    return parts[0], parts[1], parts[2]


def _rel_luminance(rgb: tuple[int, int, int]) -> float:
    def ch(c: int) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _contrast_ratio(rgb1: tuple[int, int, int], rgb2: tuple[int, int, int]) -> float:
    l1, l2 = _rel_luminance(rgb1), _rel_luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


class PersonalizationV5Tests(unittest.TestCase):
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

    def _new_page(self, viewport: dict[str, int] | None = None):
        vp = viewport or {"width": 390, "height": 844}
        ctx = self.browser.new_context(viewport=vp, accept_downloads=True)
        external_reqs: list[str] = []
        ai_calls: list[str] = []

        def guard(route):
            url = route.request.url
            if url.startswith(f"http://127.0.0.1:{self.server.port}/") or url.startswith(
                f"http://localhost:{self.server.port}/"
            ):
                if "/api/ai" in url:
                    ai_calls.append(route.request.post_data or "")
                    route.fulfill(
                        status=200,
                        content_type="application/json",
                        body=json.dumps({"content": [{"type": "text", "text": "Mock AI reply."}]}),
                    )
                else:
                    route.continue_()
            elif url.startswith(("data:", "blob:")):
                route.continue_()
            else:
                external_reqs.append(url)
                route.abort("blockedbyclient")

        ctx.route("**/*", guard)
        page = ctx.new_page()
        page_errors: list[str] = []
        page.on("pageerror", lambda exc: page_errors.append(str(exc)))
        return ctx, page, external_reqs, ai_calls, page_errors

    def _base_seed(self, **extra):
        data = {
            **SYNTHETIC_CHILD,
            "setup-done": "1",
            "currentParent": "dad",
            "look": "day",
        }
        data.update(extra)
        return data

    def _open_settings_row(self, page, row: str) -> None:
        page.evaluate("showTab('settings')")
        btn = page.locator(f"#set-row-{row}")
        if btn.get_attribute("aria-expanded") != "true":
            btn.click()
        page.wait_for_selector(f"#set-body-{row}:not([hidden])")

    # ── 1. Defaults ──────────────────────────────────────────────────────────
    def test_01_defaults_write_no_v5_keys_and_home_unchanged(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            seed_storage(page, self.server.url, self._base_seed())
            # Open every page including books and settings
            for tab in list(ALL_TABS) + ["books"]:
                page.evaluate("(t) => showTab(t)", tab)

            storage = dump_storage(page)
            for k in V5_KEYS:
                self.assertNotIn(k, storage, f"Opening pages should not write {k}")
            parked = [k for k in storage if k.startswith("dad-kid.")]
            self.assertEqual(parked, [], f"Unexpected parked keys: {parked}")

            # Return to Today and check default 4 Home buttons
            page.evaluate("showTab('thisweek')")
            btns = page.evaluate(
                """() => [...document.querySelectorAll('#thisweek .quick-grid .quick-tile')].map(b => ({
                    id: b.id,
                    label: b.querySelector('span')?.textContent.trim(),
                    main: b.classList.contains('main')
                }))"""
            )
            self.assertEqual(
                btns,
                [
                    {"id": "home-log-btn", "label": "Log", "main": True},
                    {"id": "home-play-btn", "label": "10-min Play", "main": False},
                    {"id": "home-handoff-btn", "label": "Handoff", "main": False},
                    {"id": "home-ask-btn", "label": "Ask", "main": False},
                ],
            )
            # Single child: kid-chip hidden and log sheet title has no child name
            self.assertTrue(page.locator("#kid-chip").is_hidden())
            page.evaluate("openSheet('meds')")
            self.assertEqual(page.locator("#log-sheet-title").inner_text().strip(), "Medicine")
            page.evaluate("closeSheet()")
            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 2. Home pins ─────────────────────────────────────────────────────────
    def test_02_home_pins_swap_damaged_fallback_unpinned_track_and_reset(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            seed_storage(page, self.server.url, self._base_seed())
            self._open_settings_row(page, "personal")

            # Swap slot 0 ('log') with 'ask' (already in slot 3) -> they trade places
            page.select_option("#pz-pin-0", "ask")
            self.assertEqual(page.locator("#pz-status").inner_text().strip(), "Saved.")
            pins = json.loads(dump_storage(page)["dad-home-pins"])
            self.assertEqual(pins, ["ask", "play", "handoff", "log"])

            # Replace play, handoff, log with books, potty, bedtime so all 3 become unpinned
            page.select_option("#pz-pin-1", "books")
            page.select_option("#pz-pin-2", "potty")
            page.select_option("#pz-pin-3", "bedtime")
            pins = json.loads(dump_storage(page)["dad-home-pins"])
            self.assertEqual(pins, ["ask", "books", "potty", "bedtime"])

            # Today shows new 4 tiles, slot 0 is .main, Medicine/Mood/Memory row unchanged
            page.evaluate("showTab('thisweek')")
            ids = page.evaluate(
                "() => [...document.querySelectorAll('#thisweek .quick-grid .quick-tile')].map(b => [b.id, b.classList.contains('main')])"
            )
            self.assertEqual(
                ids,
                [
                    ["home-ask-btn", True],
                    ["home-books-btn", False],
                    ["home-potty-btn", False],
                    ["home-bedtime-btn", False],
                ],
            )
            quick_log = page.evaluate(
                "() => [...document.querySelectorAll('#thisweek .log-grid-6 .log-btn span')].map(s => s.textContent.trim())"
            )
            self.assertEqual(quick_log, ["Medicine", "Mood", "Memory"])

            # Unpinned Log, 10-min Play, Handoff appear on Track and open cleanly
            page.evaluate("showTab('child-hub')")
            for k in ("log", "play", "handoff"):
                self.assertTrue(page.locator(f"#more-act-{k}").is_visible(), f"Missing fallback for {k}")
            page.locator("#more-act-handoff").click()
            self.assertFalse(page.locator("#log-sheet-wrap").is_hidden())
            self.assertEqual(page.locator("#log-sheet-title").inner_text().strip(), "Co-parent handoff")
            page.evaluate("closeSheet()")

            # Damaged pins fall back to defaults
            for bad in ('["log","log","play","ask"]', '["unknown","play","handoff","ask"]', "not-json", '["log"]'):
                page.evaluate("(v) => localStorage.setItem('dad-home-pins', v)", bad)
                self.assertEqual(page.evaluate("() => getPins()"), ["log", "play", "handoff", "ask"])

            # Resetting back to defaults removes dad-home-pins
            self._open_settings_row(page, "personal")
            page.select_option("#pz-pin-0", "books")
            self.assertIn("dad-home-pins", dump_storage(page))
            page.select_option("#pz-pin-0", "log")
            self.assertNotIn("dad-home-pins", dump_storage(page))

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 3. Hidden trackers ───────────────────────────────────────────────────
    def test_03_hidden_trackers_empty_group_show_in_place_and_protected_never_hidden(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            seed_storage(page, self.server.url, full_synthetic_dataset())
            self._open_settings_row(page, "personal")

            # Hide milestones and growth (all items in the "Growing" group) + potty
            for tid in ("milestones", "growth", "potty"):
                btn = page.locator(f"#pz-track-{tid}")
                self.assertEqual(btn.get_attribute("aria-pressed"), "true")
                btn.click()
                self.assertEqual(btn.get_attribute("aria-pressed"), "false")

            self.assertEqual(
                set(json.loads(dump_storage(page)["dad-track-hidden"])),
                {"potty", "milestones", "growth"},
            )
            self.assertEqual(
                page.evaluate("() => hiddenTrackers()"),
                ["potty", "milestones", "growth"],
            )

            # Open Track: hidden tiles absent, empty "Growing" heading absent, button says "Show 3 hidden trackers"
            page.evaluate("showTab('child-hub')")
            heads = page.evaluate("() => [...document.querySelectorAll('#child-hub .hub-head')].map(h => h.textContent.trim())")
            self.assertNotIn("Growing", heads)
            titles = page.evaluate("() => [...document.querySelectorAll('#child-hub .hub-title')].map(h => h.textContent.trim())")
            for hidden_name in ("Milestones", "Growth", "Potty"):
                self.assertNotIn(hidden_name, titles)
            # Protected trackers still shown
            for protected_name in ("Medicine", "Sick day", "Vaccines", "Bedtime"):
                self.assertIn(protected_name, titles)

            toggle = page.locator("#track-hidden-btn")
            self.assertIn("Show 3 hidden trackers", toggle.inner_text())
            toggle.click()
            heads_open = page.evaluate("() => [...document.querySelectorAll('#child-hub .hub-head')].map(h => h.textContent.trim())")
            self.assertIn("Hidden", heads_open)
            titles_open = page.evaluate("() => [...document.querySelectorAll('#child-hub .hub-title')].map(h => h.textContent.trim())")
            for hidden_name in ("Milestones", "Growth", "Potty"):
                self.assertIn(hidden_name, titles_open)
            self.assertIn("Hide these again", page.locator("#track-hidden-btn").inner_text())

            # Re-opening Track collapses hidden trackers
            page.evaluate("showTab('thisweek'); showTab('child-hub');")
            self.assertIn("Show 3 hidden trackers", page.locator("#track-hidden-btn").inner_text())

            # Records for hidden trackers are untouched
            storage = dump_storage(page)
            self.assertIn("ms-data-all", storage)
            self.assertIn("growth", storage)
            self.assertIn("potty-log", storage)

            # Direct edited storage trying to hide Medicine/Sick/Vaccines/Bedtime hides nothing
            page.evaluate("() => localStorage.setItem('dad-track-hidden', JSON.stringify(['meds','sick','vaccines','bedtime']))")
            self.assertEqual(page.evaluate("() => hiddenTrackers()"), [])
            page.evaluate("showTab('child-hub')")
            self.assertEqual(page.locator("#track-hidden-btn").count(), 0)
            titles_after = page.evaluate("() => [...document.querySelectorAll('#child-hub .hub-title')].map(h => h.textContent.trim())")
            for protected_name in ("Medicine", "Sick day", "Vaccines", "Bedtime"):
                self.assertIn(protected_name, titles_after)

            # Resetting back to all visible removes dad-track-hidden
            page.evaluate("() => localStorage.setItem('dad-track-hidden', JSON.stringify(['potty']))")
            self._open_settings_row(page, "personal")
            page.locator("#pz-track-potty").click()
            self.assertNotIn("dad-track-hidden", dump_storage(page))

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 4. Interests, food notes, Tonight's book, Ask consent ────────────────
    def test_04_interests_food_notes_bedtime_book_and_ai_consent(self) -> None:
        ctx, page, ext, ai_calls, errs = self._new_page()
        try:
            seed_storage(page, self.server.url, self._base_seed(**{"ai-share": "basic"}))
            # Check AI consent wording mentions new notes
            consent_text = page.evaluate("() => document.getElementById('ai-ask').textContent")
            self.assertIn("what he loves, and food and routine notes", consent_text)

            self._open_settings_row(page, "personal")
            # Click an interest chip ("dinosaurs")
            page.locator("#pz-int-0").click()
            self.assertEqual(page.locator("#pz-int-0").get_attribute("aria-pressed"), "true")
            self.assertIn("dinosaurs", dump_storage(page).get("play-interests", ""))

            # Type HTML into interests to ensure safe escaping
            xss_str = '<b>trucks</b><img src=x onerror="window.__xss=1">'
            page.fill("#pz-interests", xss_str)
            page.locator("#pz-interests").dispatch_event("change")
            self.assertIsNone(page.evaluate("() => window.__xss || null"))

            # Open 10-min Play sheet and verify escaped interest line
            page.evaluate("openSheet('play10')")
            play_int = page.locator("#play-interest")
            self.assertTrue(play_int.is_visible())
            self.assertIn("<b>trucks</b>", play_int.inner_text())
            self.assertEqual(page.locator("#play-interest img").count(), 0)
            self.assertIsNone(page.evaluate("() => window.__xss || null"))
            page.evaluate("closeSheet()")

            # Set clean interests, food notes, and routine times
            self._open_settings_row(page, "personal")
            page.fill("#pz-interests", "dinosaurs, trains")
            page.locator("#pz-interests").dispatch_event("change")
            page.fill("#pz-food-likes", "bananas, pasta")
            page.locator("#pz-food-likes").dispatch_event("change")
            page.fill("#pz-food-picky", "peas")
            page.locator("#pz-food-picky").dispatch_event("change")
            page.fill("#pz-nap", "13:00")
            page.locator("#pz-nap").dispatch_event("change")
            page.fill("#pz-bed", "19:30")
            page.locator("#pz-bed").dispatch_event("change")

            # Meals prompt includes likes and picky notes
            meal_ctx = page.evaluate("() => mealContext({likes:'apples', dislikes:'mushrooms', allergies:'peanuts'})")
            self.assertIn("bananas", meal_ctx)
            self.assertIn("pasta", meal_ctx)
            self.assertIn("peas", meal_ctx)

            # Ask with ai-share='basic' does NOT send childContext (loves/foods/routine)
            ai_calls.clear()
            page.evaluate("showTab('chat')")
            page.fill("#chat-input", "What is a fun rainy day game?")
            page.click("#chat-send")
            page.wait_for_function("() => document.querySelectorAll('#chat-messages .msg').length >= 3")
            self.assertEqual(len(ai_calls), 1)
            self.assertNotIn("Loves:", ai_calls[0])
            self.assertNotIn("Favorite foods:", ai_calls[0])
            self.assertNotIn("Picky about:", ai_calls[0])
            self.assertNotIn("Usual times:", ai_calls[0])

            # Ask with ai-share='logs' DOES send loves, food notes, and usual times
            ai_calls.clear()
            page.evaluate("() => localStorage.setItem('ai-share', 'logs')")
            page.fill("#chat-input", "Suggest a unique weekend backyard project for us.")
            page.click("#chat-send")
            page.wait_for_function("() => document.querySelectorAll('#chat-messages .msg').length >= 5")
            self.assertEqual(len(ai_calls), 1)
            self.assertIn("Loves: dinosaurs, trains.", ai_calls[0])
            self.assertIn("Favorite foods: bananas, pasta.", ai_calls[0])
            self.assertIn("Picky about: peas.", ai_calls[0])
            self.assertIn("Usual times: nap 1:00 PM, bedtime 7:30 PM.", ai_calls[0])

            # Tonight's book picker: 0 books
            page.evaluate("() => { localStorage.removeItem('dad-books'); showTab('bedtime'); }")
            self.assertTrue(page.locator("#bed-book").is_visible())
            self.assertIn("Your Bookshelf is empty", page.locator("#bed-book").inner_text())
            self.assertEqual(page.locator("#bed-book-btn").inner_text().strip(), "Add books")
            page.locator("#bed-book-btn").click()
            self.assertEqual(page.evaluate("() => activeTab"), "books")

            # Tonight's book picker: 1 book
            one_book = [{"id": "b1", "title": "Goodnight Moon", "author": "Margaret Wise Brown"}]
            page.evaluate("(b) => { localStorage.setItem('dad-books', JSON.stringify(b)); bookPick = null; showTab('bedtime'); }", one_book)
            self.assertEqual(page.locator("#bed-book-btn").inner_text().strip(), "Pick for us")
            page.locator("#bed-book-btn").click()
            self.assertIn("Goodnight Moon", page.locator("#bed-book").inner_text())
            self.assertIn("Margaret Wise Brown", page.locator("#bed-book").inner_text())
            self.assertEqual(page.locator("#bed-book-btn").inner_text().strip(), "Another")

            # Tonight's book picker: multiple books -> "Another" chooses a different book
            many_books = [
                {"id": "b1", "title": "Goodnight Moon", "author": "Margaret Wise Brown"},
                {"id": "b2", "title": "Blue Truck", "author": "Alice Schertle"},
            ]
            page.evaluate("(b) => { localStorage.setItem('dad-books', JSON.stringify(b)); bookPick = 'b1'; renderBedtime(); }", many_books)
            page.locator("#bed-book-btn").click()
            self.assertIn("Blue Truck", page.locator("#bed-book").inner_text())

            # After Lights out, book card disappears
            page.evaluate("lightsOut()")
            self.assertEqual(page.locator("#bed-book").count(), 0)

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 5. Caregiver names & routine targets ─────────────────────────────────
    def test_05_caregiver_names_and_routine_targets(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            seed_storage(page, self.server.url, self._base_seed())
            # With defaults: Handoff has no names line and no Usual times line
            default_handoff = page.evaluate("() => buildHandoffText()")
            self.assertNotIn(" to ", default_handoff)
            self.assertNotIn("Usual times:", default_handoff)

            # Check updated Settings labels
            self._open_settings_row(page, "phone")
            phone_text = page.locator("#set-body-phone").inner_text()
            self.assertIn("Parent 1 name (first button)", phone_text)
            self.assertIn("Parent 2 name (second button)", phone_text)

            # Save custom names Marcus & Elena; stored currentParent stays 'dad' / 'mom'
            page.fill("#settings-name", "Marcus")
            page.fill("#settings-coparent", "Elena")
            page.locator("#set-body-phone .save-btn").click()
            self.assertEqual(dump_storage(page)["currentParent"], "dad")
            self.assertIn("Marcus to Elena", page.evaluate("() => buildHandoffText()"))

            page.locator("#pbtn-mom").click()
            self.assertEqual(dump_storage(page)["currentParent"], "mom")
            self.assertIn("Elena to Marcus", page.evaluate("() => buildHandoffText()"))

            # Routine targets: Bedtime shows Usual bedtime, Handoff shows Usual times, no "late" wording
            self._open_settings_row(page, "personal")
            page.fill("#pz-nap", "13:00")
            page.locator("#pz-nap").dispatch_event("change")
            page.fill("#pz-bed", "19:30")
            page.locator("#pz-bed").dispatch_event("change")

            handoff = page.evaluate("() => buildHandoffText()")
            self.assertIn("Usual times: nap 1:00 PM, bedtime 7:30 PM", handoff)

            page.evaluate("showTab('bedtime')")
            bed_target = page.locator("#bed-target")
            self.assertTrue(bed_target.is_visible())
            self.assertEqual(bed_target.inner_text().strip(), "Usual bedtime: 7:30 PM")
            self.assertNotIn("late", page.locator("#bedtime").inner_text().lower())

            # Clearing routine removes dad-routine key
            self._open_settings_row(page, "personal")
            page.fill("#pz-nap", "")
            page.locator("#pz-nap").dispatch_event("change")
            page.fill("#pz-bed", "")
            page.locator("#pz-bed").dispatch_event("change")
            self.assertNotIn("dad-routine", dump_storage(page))

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 6. Multi-kid round trip & isolation ──────────────────────────────────
    def test_06_multi_kid_round_trip_and_isolation(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            sam_data = full_synthetic_dataset()
            sam_data["dad-books"] = [{"id": "b1", "title": "Goodnight Moon", "author": "MWB"}]
            seed_storage(page, self.server.url, sam_data)
            before_sam = dump_storage(page)

            # Add Mia in Settings -> Kids
            self._open_settings_row(page, "kids")
            page.locator("#kid-add-toggle").click()
            page.fill("#kid-add-name", "Mia")
            page.fill("#kid-add-birth", "2025-02-10")
            page.select_option("#kid-add-pronoun", "she")
            page.locator("#kid-add-save").click()
            self.assertIn("Mia was added", page.locator("#kids-content .kid-status").inner_text())

            # Header chip visible on every page: age on Today/Track, name on Dad/More/Settings
            page.evaluate("showTab('thisweek')")
            self.assertTrue(page.locator("#kid-chip").is_visible())
            self.assertIn("Sam", page.locator("#kid-chip").get_attribute("aria-label") or "")
            self.assertEqual(
                page.locator("#kid-chip-text").inner_text().strip(),
                page.locator("#exact-age").inner_text().strip(),
            )
            page.evaluate("showTab('dad')")
            self.assertTrue(page.locator("#kid-chip").is_visible())
            self.assertEqual(page.locator("#kid-chip-text").inner_text().strip(), "Sam")

            # Switch to Mia via header chip -> Switch child sheet
            mia_id = page.evaluate("() => getKids().kids.find(id => id !== activeKid())")
            page.locator("#kid-chip").click()
            self.assertEqual(page.locator("#log-sheet-title").inner_text().strip(), "Switch child")
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator(f"#log-sheet-body #kid-switch-{mia_id}").click()

            self.assertEqual(page.evaluate("() => getChild('child-name')"), "Mia")
            self.assertEqual(page.evaluate("() => activeTab"), "thisweek")

            # Shared records are still visible on Mia
            self.assertEqual(json.loads(dump_storage(page)["contacts"]), sam_data["contacts"])
            self.assertEqual(dump_storage(page)["insurance"], sam_data["insurance"])
            self.assertEqual(json.loads(dump_storage(page)["meal-prefs"]), sam_data["meal-prefs"])
            self.assertEqual(json.loads(dump_storage(page)["events"]), sam_data["events"])
            self.assertEqual(json.loads(dump_storage(page)["dad-books"]), sam_data["dad-books"])

            # Log a medicine dose for Mia via sheet (verify sheet title names Mia)
            page.evaluate("openSheet('meds')")
            self.assertEqual(page.locator("#log-sheet-title").inner_text().strip(), "Medicine for Mia")
            page.fill("#med-name", "Children's Ibuprofen")
            page.fill("#med-dose", "2.5 mL")
            page.click("#log-sheet-foot button")
            mia_doses = page.evaluate("() => allDoses().map(d => d.name)")
            self.assertEqual(mia_doses, ["Children's Ibuprofen"])

            # Switch back to Sam
            sam_id = page.evaluate("() => getKids().kids.find(id => id !== activeKid())")
            page.locator("#kid-chip").click()
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator(f"#log-sheet-body #kid-switch-{sam_id}").click()

            self.assertEqual(page.evaluate("() => getChild('child-name')"), "Sam")
            sam_doses = page.evaluate("() => allDoses().map(d => d.name)")
            self.assertNotIn("Children's Ibuprofen", sam_doses)
            self.assertIn("Children's Tylenol", sam_doses)

            # Every single record of Sam is byte-for-byte identical to before
            after_sam = dump_storage(page)
            for k, v in before_sam.items():
                if k == "ai-used":
                    continue
                self.assertEqual(after_sam.get(k), v, f"Sam's key {k} changed after switching to Mia and back")

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 7. Interrupted switch recovery ───────────────────────────────────────
    def test_07_multi_kid_interrupted_switch_recovery(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            sam_data = full_synthetic_dataset()
            mia_id = "k2"
            initial = {
                **sam_data,
                "dad-kids": {"v": 1, "active": "k0", "kids": ["k0", mia_id], "move": None},
                f"dad-kid.{mia_id}.child-name": "Mia",
                f"dad-kid.{mia_id}.child-birth": "2025-02-10",
                f"dad-kid.{mia_id}.child-pronoun": "she",
                f"dad-kid.{mia_id}.meds": [
                    {"id": 99001, "date": "2026-12-30", "time": "09:00", "name": "Mia Drops", "dose": "1 mL", "parent": "dad"}
                ],
                f"dad-kid.{mia_id}.moods": [
                    {"id": 99002, "emoji": "🙂", "note": "Happy Mia", "date": "Dec 30, 2026", "time": "09:30 AM", "parent": "dad"}
                ],
            }
            seed_storage(page, self.server.url, initial)
            base_snapshot = dump_storage(page)

            # Run one clean switch to get expected final state and total storage write count
            clean_result = page.evaluate(
                """(snap) => {
                    const origSet = Storage.prototype.setItem;
                    const origRem = Storage.prototype.removeItem;
                    localStorage.clear();
                    for (const [k, v] of Object.entries(snap)) origSet.call(localStorage, k, v);
                    let ops = 0;
                    Storage.prototype.setItem = function(k, v) { ops++; return origSet.call(this, k, v); };
                    Storage.prototype.removeItem = function(k) { ops++; return origRem.call(this, k); };
                    try {
                        const x = getKids();
                        x.move = { to: 'k2', phase: 'park' };
                        origSet.call(localStorage, 'dad-kids', JSON.stringify(x));
                        const ok = finishKidMove();
                        const out = {};
                        for (const k of Object.keys(localStorage).sort()) out[k] = localStorage.getItem(k);
                        return { ok, ops, out };
                    } finally {
                        Storage.prototype.setItem = origSet;
                        Storage.prototype.removeItem = origRem;
                    }
                }""",
                base_snapshot,
            )
            self.assertTrue(clean_result["ok"])
            total_ops = clean_result["ops"]
            self.assertGreater(total_ops, 20)

            # Interrupt BEFORE every single setItem / removeItem call, then resume with finishKidMove()
            failures = page.evaluate(
                """({ snap, expected, totalOps }) => {
                    const origSet = Storage.prototype.setItem;
                    const origRem = Storage.prototype.removeItem;
                    const bad = [];
                    for (let failAt = 1; failAt <= totalOps; failAt++) {
                        localStorage.clear();
                        for (const [k, v] of Object.entries(snap)) origSet.call(localStorage, k, v);
                        const x = JSON.parse(localStorage.getItem('dad-kids'));
                        x.move = { to: 'k2', phase: 'park' };
                        origSet.call(localStorage, 'dad-kids', JSON.stringify(x));

                        let n = 0;
                        Storage.prototype.setItem = function(k, v) {
                            n++;
                            if (n === failAt) throw new DOMException('QuotaExceededError', 'QuotaExceededError');
                            return origSet.call(this, k, v);
                        };
                        Storage.prototype.removeItem = function(k) {
                            n++;
                            if (n === failAt) throw new DOMException('QuotaExceededError', 'QuotaExceededError');
                            return origRem.call(this, k);
                        };
                        let firstOk = true;
                        try { firstOk = finishKidMove(); }
                        finally {
                            Storage.prototype.setItem = origSet;
                            Storage.prototype.removeItem = origRem;
                        }
                        if (firstOk) { bad.push({ failAt, err: 'expected false on interrupted move' }); continue; }
                        const resumed = finishKidMove();
                        if (!resumed) { bad.push({ failAt, err: 'resume returned false' }); continue; }
                        const got = {};
                        for (const k of Object.keys(localStorage).sort()) got[k] = localStorage.getItem(k);
                        if (JSON.stringify(got) !== JSON.stringify(expected)) {
                            bad.push({ failAt, err: 'state mismatch after resume' });
                        }
                    }
                    return bad;
                }""",
                {"snap": base_snapshot, "expected": clean_result["out"], "totalOps": total_ops},
            )
            self.assertEqual(failures, [], f"Interrupted switch recovery failed: {failures}")
            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 8. Low space, second tab, damaged list, remove & Undo, unsaved warn ──
    def test_08_multi_kid_low_space_second_tab_damaged_list_remove_and_undo(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            two_kids = {
                **self._base_seed(),
                "dad-kids": {"v": 1, "active": "k0", "kids": ["k0", "k2"], "move": None},
                "dad-kid.k2.child-name": "Mia",
                "dad-kid.k2.child-birth": "2025-02-10",
                "dad-kid.k2.child-pronoun": "she",
                "dad-kid.k2.meds": [{"id": 123, "date": "2026-12-30", "time": "08:00", "name": "Drops", "dose": "1 mL"}],
            }
            seed_storage(page, self.server.url, two_kids)

            # 8a. Low space refuses switch and leaves storage untouched
            before_low = dump_storage(page)
            self._open_settings_row(page, "kids")
            switched = page.evaluate(
                """() => {
                    const orig = Storage.prototype.setItem;
                    Storage.prototype.setItem = function(k, v) {
                        if (k === 'dad-kid-probe') throw new DOMException('QuotaExceededError', 'QuotaExceededError');
                        return orig.call(this, k, v);
                    };
                    try { return switchKid('k2'); }
                    finally { Storage.prototype.setItem = orig; }
                }"""
            )
            self.assertFalse(switched)
            self.assertIn("enough free space", page.locator("#kids-content .kid-status").inner_text())
            self.assertEqual(dump_storage(page), before_low)

            # 8b. Unsaved text warning in Switch child sheet
            page.evaluate("showTab('journal')")
            page.fill("#journal-input", "Draft memory not saved yet")
            page.locator("#kid-chip").click()
            self.assertIn("Something you typed isn't saved yet", page.locator("#log-sheet-body").inner_text())
            page.evaluate("closeSheet()")
            page.fill("#journal-input", "")

            # 8c. Damaged dad-kids list is rebuilt from parked keys
            page.evaluate("() => localStorage.setItem('dad-kids', '{broken')")
            rebuilt = page.evaluate("() => getKids()")
            self.assertEqual(rebuilt["kids"], ["k0", "k2"])
            self.assertEqual(rebuilt["active"], "k0")
            # Restore valid dad-kids for next checks
            page.evaluate("(x) => localStorage.setItem('dad-kids', JSON.stringify(x))", two_kids["dad-kids"])

            # 8d. Remove (2 taps) & Undo restores Mia and all her parked keys
            self._open_settings_row(page, "kids")
            self.assertEqual(page.locator("#kid-remove-k0").count(), 0, "Active child must not be removable")
            page.locator("#kid-remove-k2").click()
            self.assertEqual(page.locator("#kid-remove-k2").inner_text().strip(), "Tap again to remove")
            page.locator("#kid-remove-k2").click()

            after_remove = dump_storage(page)
            self.assertNotIn("dad-kids", after_remove)
            self.assertFalse(any(k.startswith("dad-kid.k2.") for k in after_remove))
            self.assertTrue(page.locator("#kid-chip").is_hidden())

            # Click Undo -> Mia and her parked keys return
            page.locator(SELECTORS["undo_btn"]).click()
            after_undo = dump_storage(page)
            self.assertIn("dad-kids", after_undo)
            self.assertEqual(after_undo.get("dad-kid.k2.child-name"), "Mia")
            self.assertIn("dad-kid.k2.meds", after_undo)
            self.assertTrue(page.locator("#kid-chip").is_visible())

            # 8e. Second tab reloads when first tab switches kids
            page2 = ctx.new_page()
            page2.goto(self.server.url, wait_until="domcontentloaded")
            self.assertEqual(page2.evaluate("() => getChild('child-name')"), "Sam")
            page.evaluate("setTimeout(() => switchKid('k2'), 0)")
            page.wait_for_function("() => typeof getChild === 'function' && getChild('child-name') === 'Mia' && document.getElementById('page-title')?.textContent.trim() === 'Mia'")
            page2.wait_for_function("() => typeof getChild === 'function' && getChild('child-name') === 'Mia' && document.getElementById('page-title')?.textContent.trim() === 'Mia'")
            page2.close()

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 9. Multi-kid backup, wipe, restore & bad parked id refused ───────────
    def test_09_multi_kid_backup_wipe_restore_and_bad_parked_id(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            two_kids = {
                **full_synthetic_dataset(),
                "dad-kids": {"v": 1, "active": "k0", "kids": ["k0", "k2"], "move": None},
                "dad-kid.k2.child-name": "Mia",
                "dad-kid.k2.child-birth": "2025-02-10",
                "dad-kid.k2.child-pronoun": "she",
                "dad-kid.k2.meds": [
                    {"id": 555001, "date": "2026-12-30", "time": "10:00", "name": "Mia Med", "dose": "2 mL", "parent": "dad"}
                ],
            }
            seed_storage(page, self.server.url, two_kids)

            # Settings shows multi-kid backup and wipe notes
            self._open_settings_row(page, "data")
            self.assertTrue(page.locator("#set-body-data .kids-many-note").is_visible())

            expected_before_wipe = dump_storage(page)
            with page.expect_download() as dl_info:
                page.click(SELECTORS["download_backup_btn"])
            dl = dl_info.value
            with tempfile.TemporaryDirectory() as td:
                backup_path = pathlib.Path(td) / "backup.json"
                dl.save_as(str(backup_path))

                # Verify bad id inside a parked record is refused by readBackup()
                bad_payload = json.loads(backup_path.read_text(encoding="utf-8"))
                raw_key = "raw" if "raw" in bad_payload else "data"
                bad_payload[raw_key]["dad-kid.k2.meds"] = json.dumps([{"id": "bad<script>id", "name": "x"}])
                bad_path = pathlib.Path(td) / "bad-backup.json"
                bad_path.write_text(json.dumps(bad_payload), encoding="utf-8")

                page.set_input_files(SELECTORS["settings_restore_input"], str(bad_path))
                page.wait_for_function("() => document.getElementById('settings-restore').textContent.includes('backup')")
                self.assertIn("isn't a backup", page.locator(SELECTORS["settings_restore_box"]).inner_text())

                # Wipe everything (2 taps)
                self._open_settings_row(page, "wipe")
                self.assertTrue(page.locator("#set-body-wipe .kids-many-note").is_visible())
                page.click(SELECTORS["wipe_btn"])
                with page.expect_navigation(wait_until="domcontentloaded"):
                    page.click(SELECTORS["wipe_btn"])
                self.assertEqual(dump_storage(page), {})

                # Restore valid backup from child-setup screen
                page.set_input_files(SELECTORS["setup_restore_input"], str(backup_path))
                with page.expect_navigation(wait_until="domcontentloaded"):
                    page.click(SELECTORS["replace_backup_btn"])

                restored = dump_storage(page)
                self.assertEqual(restored, expected_before_wipe)

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 10. Every synthetic key is classified ────────────────────────────────
    def test_10_every_synthetic_key_classified(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            seed_storage(page, self.server.url, self._base_seed())
            kid_keys = set(page.evaluate("() => KID_KEYS"))
            all_synth_keys = set(full_synthetic_dataset().keys())
            unclassified = [
                k for k in sorted(all_synth_keys) if k not in kid_keys and k not in SHARED_KEYS
            ]
            self.assertEqual(unclassified, [], f"Unclassified keys in full_synthetic_dataset(): {unclassified}")
            # No overlap between KID_KEYS and SHARED_KEYS
            overlap = kid_keys & SHARED_KEYS
            self.assertEqual(overlap, set(), f"Keys in both KID_KEYS and SHARED_KEYS: {overlap}")
            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 11. Accent colors, contrast, 0px scroll & responsive layout matrix ───
    def test_11_accent_colors_contrast_zero_scroll_and_layout_matrix(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page({"width": 390, "height": 844})
        try:
            # 11a. Default accent is yellow (no data-accent); all 5 accents work & persist; Tape Yellow removes key
            seed_storage(page, self.server.url, self._base_seed())
            self.assertIsNone(page.evaluate("() => document.documentElement.dataset.accent || null"))
            for acc in ("sage", "slate", "terra", "teal", "plum"):
                self._open_settings_row(page, "personal")
                page.locator(f"#pz-accent-{acc}").click()
                self.assertEqual(page.evaluate("() => document.documentElement.dataset.accent"), acc)
                self.assertEqual(dump_storage(page).get("dad-accent"), acc)
                # Verify .tape stays yellow in day and night looks
                for look, expected_hex in (("day", "#FFC61A"), ("night", "#EDB82E")):
                    page.evaluate("(l) => { localStorage.setItem('look', l); applyLook(); }", look)
                    tape_bg = page.evaluate("() => getComputedStyle(document.getElementById('tape')).backgroundColor")
                    self.assertEqual(_css_rgb_to_tuple(tape_bg), _hex_to_rgb(expected_hex), f"Tape color changed for {acc}/{look}")

                    # Verify WCAG-AA contrast for accent tokens
                    tokens = page.evaluate(
                        """() => {
                            const s = getComputedStyle(document.documentElement);
                            return {
                                accent: s.getPropertyValue('--accent').trim(),
                                accentInk: s.getPropertyValue('--accent-ink').trim(),
                                accentSoft: s.getPropertyValue('--accent-soft').trim(),
                                accentText: s.getPropertyValue('--accent-text').trim(),
                                pageBg: s.getPropertyValue('--bg').trim(),
                                surface: s.getPropertyValue('--surface').trim(),
                            };
                        }"""
                    )
                    self.assertGreaterEqual(
                        _contrast_ratio(_css_rgb_to_tuple(tokens["accentInk"]), _css_rgb_to_tuple(tokens["accent"])),
                        4.5,
                        f"Low text-on-fill contrast for {acc}/{look}",
                    )
                    self.assertGreaterEqual(
                        _contrast_ratio(_css_rgb_to_tuple(tokens["accentText"]), _css_rgb_to_tuple(tokens["accentSoft"])),
                        4.5,
                        f"Low text-on-tint contrast for {acc}/{look}",
                    )
                    self.assertGreaterEqual(
                        _contrast_ratio(_css_rgb_to_tuple(tokens["accentText"]), _css_rgb_to_tuple(tokens["surface"])),
                        4.5,
                        f"Low accent-text-on-card contrast for {acc}/{look}",
                    )
                    self.assertGreaterEqual(
                        _contrast_ratio(_css_rgb_to_tuple(tokens["accent"]), _css_rgb_to_tuple(tokens["pageBg"])),
                        3.0,
                        f"Low fill-on-page contrast for {acc}/{look}",
                    )

            # Reset to Tape Yellow removes dad-accent
            page.evaluate("() => { localStorage.setItem('look', 'day'); applyLook(); }")
            self._open_settings_row(page, "personal")
            page.locator("#pz-accent-yellow").click()
            self.assertNotIn("dad-accent", dump_storage(page))
            self.assertIsNone(page.evaluate("() => document.documentElement.dataset.accent || null"))

            # 11b. 0px extra vertical scroll on Today/Track/Dad/More at 390x844 (Day & Night)
            # Both 1-child default AND 2-kids + 3 trackers hidden + all 4 pins changed
            scenarios = [
                ("1-child", self._base_seed()),
                (
                    "2-kids-customized",
                    self._base_seed(
                        **{
                            "dad-kids": {"v": 1, "active": "k0", "kids": ["k0", "k2"], "move": None},
                            "dad-kid.k2.child-name": "Mia",
                            "dad-kid.k2.child-birth": "2025-02-10",
                            "dad-kid.k2.child-pronoun": "she",
                            "dad-home-pins": ["books", "potty", "bedtime", "calendar"],
                            "dad-track-hidden": ["potty", "meals", "mood"],
                            "dad-accent": "sage",
                        }
                    ),
                ),
            ]
            for label, data in scenarios:
                for look in ("day", "night"):
                    seed_storage(page, self.server.url, {**data, "look": look})
                    for tab in ("thisweek", "child-hub", "dad", "plan-hub"):
                        page.evaluate("(t) => showTab(t)", tab)
                        extra = page.evaluate(
                            """() => {
                                const c = document.querySelector('.content');
                                return Math.max(0, c.scrollHeight - c.clientHeight);
                            }"""
                        )
                        self.assertEqual(
                            extra,
                            0,
                            f"Expected 0px extra scroll on #{tab} ({label}, {look}), got {extra}px",
                        )

            # 11c. Tap targets >= 44px, text >= 14px, 0px horizontal overflow at 320px & 390px (100% & 200%)
            customized = scenarios[1][1]
            customized["dad-books"] = [{"id": "b1", "title": "Goodnight Moon", "author": "MWB"}]
            customized["dad-routine"] = {"bed": "19:30", "nap": "13:00"}
            seed_storage(page, self.server.url, customized)

            matrix = [
                (320, 568, "day", 100),
                (390, 844, "day", 100),
                (390, 844, "night", 100),
                (390, 844, "day", 200),
            ]
            for w, h, look, font_pct in matrix:
                page.set_viewport_size({"width": w, "height": h})
                page.evaluate(
                    "([l, pct]) => { localStorage.setItem('look', l); applyLook(); document.documentElement.style.fontSize = pct + '%'; }",
                    [look, font_pct],
                )
                for tab in ("thisweek", "child-hub", "dad", "plan-hub", "bedtime", "meds", "settings"):
                    page.evaluate("(t) => showTab(t)", tab)
                    if tab == "settings":
                        # Check both Kids and Personalize open
                        for row in ("kids", "personal"):
                            self._open_settings_row(page, row)
                            self._assert_layout_clean(page, f"settings:{row}", w, h, look, font_pct)
                    else:
                        self._assert_layout_clean(page, tab, w, h, look, font_pct)

                # Also check Switch child sheet
                page.evaluate("showTab('thisweek'); openSheet('kids');")
                self._assert_layout_clean(page, "sheet:kids", w, h, look, font_pct, root_sel="#log-sheet-wrap")
                page.evaluate("closeSheet()")

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    def _assert_layout_clean(
        self,
        page,
        label: str,
        w: int,
        h: int,
        look: str,
        font_pct: int,
        root_sel: str | None = None,
    ) -> None:
        sel = root_sel or f"#{label.split(':')[0]}"
        overflow = page.evaluate(
            """() => {
                const c = document.querySelector('.content');
                return {
                    doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                    content: c ? c.scrollWidth - c.clientWidth : 0,
                };
            }"""
        )
        self.assertLessEqual(overflow["doc"], 0, f"Horizontal doc overflow on {label} {w}x{h} {look} {font_pct}%: {overflow}")
        self.assertLessEqual(overflow["content"], 0, f"Horizontal content overflow on {label} {w}x{h} {look} {font_pct}%: {overflow}")

        small_targets = page.evaluate(
            """(sel) => {
                const root = document.querySelector(sel);
                const out = [];
                for (const el of root.querySelectorAll('button, a[href]')) {
                    const r = el.getBoundingClientRect();
                    if (r.width === 0 || r.height === 0) continue;
                    if (r.width < 43.5 || r.height < 43.5) {
                        out.push({ id: el.id, text: (el.innerText || '').trim().slice(0, 25), w: Math.round(r.width), h: Math.round(r.height) });
                    }
                }
                return out;
            }""",
            sel,
        )
        self.assertEqual(
            small_targets,
            [],
            f"Tap targets < 44px on {label} {w}x{h} {look} {font_pct}%: {small_targets}",
        )

        small_text = page.evaluate(
            """(sel) => {
                const root = document.querySelector(sel);
                const out = [];
                const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
                let n;
                while ((n = walker.nextNode())) {
                    if (!n.nodeValue || !n.nodeValue.trim()) continue;
                    const el = n.parentElement;
                    if (!el) continue;
                    const r = el.getBoundingClientRect();
                    if (r.width === 0 || r.height === 0) continue;
                    const fs = parseFloat(getComputedStyle(el).fontSize);
                    if (fs < 13.5) out.push({ text: n.nodeValue.trim().slice(0, 25), fs });
                }
                return out;
            }""",
            sel,
        )
        self.assertEqual(
            small_text,
            [],
            f"Text < 14px on {label} {w}x{h} {look} {font_pct}%: {small_text}",
        )

    # ── 12. Checker regression: Mia open -> remove Sam -> Undo -> add Leo -> switch all 3 ──
    def test_12_remove_first_child_while_second_open_undo_then_add_third_and_switch(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            seed_storage(page, self.server.url, full_synthetic_dataset())

            # Add Mia and switch to her
            self._open_settings_row(page, "kids")
            page.locator("#kid-add-toggle").click()
            page.fill("#kid-add-name", "Mia")
            page.fill("#kid-add-birth", "2025-02-10")
            page.select_option("#kid-add-pronoun", "she")
            page.locator("#kid-add-save").click()
            mia_id = page.evaluate("() => getKids().kids.find(id => id !== activeKid())")
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator(f"#kids-content #kid-switch-{mia_id}").click()

            # Log Mia's own medicine
            page.evaluate("openSheet('meds')")
            page.fill("#med-name", "MIA-IBU")
            page.fill("#med-dose", "2.5 mL")
            page.click("#log-sheet-foot button")
            self.assertEqual(page.evaluate("() => allDoses().map(d => d.name)"), ["MIA-IBU"])

            # Remove Sam (k0, two taps) while Mia is on screen, then tap Undo
            self._open_settings_row(page, "kids")
            page.locator("#kid-remove-k0").click()
            self.assertEqual(page.locator("#kid-remove-k0").inner_text().strip(), "Tap again to remove")
            page.locator("#kid-remove-k0").click()
            self.assertNotIn("dad-kids", dump_storage(page))

            page.locator(SELECTORS["undo_btn"]).click()

            # Verify exact kid index restored: distinct IDs, Mia still active, Sam reachable
            restored_idx = page.evaluate("() => getKids()")
            self.assertEqual(restored_idx["active"], mia_id)
            self.assertEqual(restored_idx["kids"], ["k0", mia_id])
            self.assertEqual(len(set(restored_idx["kids"])), 2)
            # saveKids refuses duplicate IDs
            self.assertFalse(
                page.evaluate("() => saveKids({ v: 1, active: 'k0', kids: ['k0', 'k0'], move: null })")
            )

            # Kids UI shows Sam (with Switch) and Mia (On screen now), never Mia twice
            kids_names = page.evaluate(
                "() => [...document.querySelectorAll('#kids-content .kid-main')].map(p => p.childNodes[0].textContent.trim())"
            )
            self.assertEqual(kids_names, ["Sam", "Mia"])
            self.assertTrue(page.locator("#kids-content #kid-switch-k0").is_visible())

            # Add 3rd child Leo
            page.locator("#kid-add-toggle").click()
            page.fill("#kid-add-name", "Leo")
            page.fill("#kid-add-birth", "2026-01-15")
            page.select_option("#kid-add-pronoun", "he")
            page.locator("#kid-add-save").click()
            leo_id = page.evaluate("() => getKids().kids.find(id => id !== 'k0' && id !== activeKid())")
            self.assertEqual(len(set(page.evaluate("() => getKids().kids"))), 3)

            # Switch to Leo and log Leo's medicine
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator(f"#kids-content #kid-switch-{leo_id}").click()
            self.assertEqual(page.evaluate("() => getChild('child-name')"), "Leo")
            page.evaluate("openSheet('meds')")
            page.fill("#med-name", "LEO-DROPS")
            page.fill("#med-dose", "1 mL")
            page.click("#log-sheet-foot button")
            self.assertEqual(page.evaluate("() => allDoses().map(d => d.name)"), ["LEO-DROPS"])

            # Switch Leo -> Mia: Mia has ONLY MIA-IBU
            page.locator("#kid-chip").click()
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator(f"#log-sheet-body #kid-switch-{mia_id}").click()
            self.assertEqual(page.evaluate("() => getChild('child-name')"), "Mia")
            self.assertEqual(page.evaluate("() => allDoses().map(d => d.name)"), ["MIA-IBU"])

            # Switch Mia -> Sam: Sam has ONLY Sam's original Tylenol & Motrin
            page.locator("#kid-chip").click()
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator("#log-sheet-body #kid-switch-k0").click()
            self.assertEqual(page.evaluate("() => getChild('child-name')"), "Sam")
            sam_meds = page.evaluate("() => allDoses().map(d => d.name)")
            self.assertIn("Children's Tylenol", sam_meds)
            self.assertIn("Children's Motrin", sam_meds)
            self.assertNotIn("MIA-IBU", sam_meds)
            self.assertNotIn("LEO-DROPS", sam_meds)

            # Switch Sam -> Leo: Leo still has ONLY LEO-DROPS
            page.locator("#kid-chip").click()
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator(f"#log-sheet-body #kid-switch-{leo_id}").click()
            self.assertEqual(page.evaluate("() => getChild('child-name')"), "Leo")
            self.assertEqual(page.evaluate("() => allDoses().map(d => d.name)"), ["LEO-DROPS"])

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 13. Checker regression: damaged dad-kids while Mia is open & Sam parked at k0 ──
    def test_13_damaged_child_list_while_second_child_open_avoids_id_collision(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            corrupted_state = {
                "child-name": "Mia",
                "child-birth": "2025-02-10",
                "child-pronoun": "she",
                "setup-done": "1",
                "currentParent": "dad",
                "look": "day",
                "meds": [
                    {"id": 88001, "date": "2026-12-30", "time": "09:00", "name": "MIA-IBU", "dose": "2.5 mL", "parent": "dad"}
                ],
                "dad-kids": "{unreadable-json",
                "dad-kid.k0.child-name": "Sam",
                "dad-kid.k0.child-birth": "2023-06-15",
                "dad-kid.k0.child-pronoun": "he",
                "dad-kid.k0.meds": [
                    {"id": 88002, "date": "2026-12-30", "time": "08:00", "name": "SAM-TYLENOL", "dose": "5 mL", "parent": "dad"}
                ],
            }
            seed_storage(page, self.server.url, corrupted_state)

            rebuilt = page.evaluate("() => getKids()")
            self.assertNotEqual(rebuilt["active"], "k0", "Active Mia must not collide with parked Sam at k0")
            self.assertIn("k0", rebuilt["kids"])
            self.assertIn(rebuilt["active"], rebuilt["kids"])
            self.assertEqual(len(set(rebuilt["kids"])), len(rebuilt["kids"]))

            # Also verify duplicate-ID dad-kids is rejected and rebuilt cleanly
            page.evaluate("() => localStorage.setItem('dad-kids', JSON.stringify({ v: 1, active: 'k0', kids: ['k0', 'k0'], move: null }))")
            rebuilt2 = page.evaluate("() => getKids()")
            self.assertNotEqual(rebuilt2["active"], "k0")
            self.assertEqual(len(set(rebuilt2["kids"])), 2)

            # Switch to Sam -> Sam's medicine log is intact and isolated from Mia's
            self._open_settings_row(page, "kids")
            self.assertTrue(page.locator("#kids-content #kid-switch-k0").is_visible())
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator("#kids-content #kid-switch-k0").click()
            self.assertEqual(page.evaluate("() => getChild('child-name')"), "Sam")
            self.assertEqual(page.evaluate("() => allDoses().map(d => d.name)"), ["SAM-TYLENOL"])

            # Switch back to Mia -> Mia's medicine log is intact
            mia_new_id = page.evaluate("() => getKids().kids.find(id => id !== 'k0')")
            page.locator("#kid-chip").click()
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator(f"#log-sheet-body #kid-switch-{mia_new_id}").click()
            self.assertEqual(page.evaluate("() => getChild('child-name')"), "Mia")
            self.assertEqual(page.evaluate("() => allDoses().map(d => d.name)"), ["MIA-IBU"])

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

    # ── 14. Polish regression: Potty Undo >=44x44px & 'For age 3' >=14px ─────
    def test_14_potty_undo_tap_target_and_age_now_font_size(self) -> None:
        ctx, page, ext, _ai, errs = self._new_page()
        try:
            seed_storage(page, self.server.url, full_synthetic_dataset())
            page.evaluate("openSheet('potty')")
            undo_box = page.locator("#log-sheet-body a.inline-tap-link").bounding_box()
            self.assertIsNotNone(undo_box)
            self.assertGreaterEqual(undo_box["width"], 43.5)
            self.assertGreaterEqual(undo_box["height"], 43.5)
            page.evaluate("closeSheet()")

            page.evaluate("showTab('milestones')")
            age_fs = page.evaluate("() => parseFloat(getComputedStyle(document.getElementById('age-now')).fontSize)")
            self.assertGreaterEqual(age_fs, 14.0)

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
