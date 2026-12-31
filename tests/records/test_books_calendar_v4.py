"""v4 tests: Bookshelf, Calendar overhaul, Dad Habits & Help order, Medicine toggle, and layout/a11y matrix."""

import base64
import json
import pathlib
import re
import sys
import unittest

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_storage


# Minimal valid 1x1 PNG for file input photo tests
TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII="
)

MAIN_TABS = ["thisweek", "child-hub", "dad", "plan-hub"]
V4_SCREENS = ["books", "calendar", "dad", "meds", "plan-hub"]


class BooksCalendarV4Tests(unittest.TestCase):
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

    def _open_seeded(self, width: int = 390, height: int = 844, extra: dict | None = None, ai_handler=None):
        context = self.browser.new_context(viewport={"width": width, "height": height}, accept_downloads=True)
        page = context.new_page()
        external_requests: list[str] = []
        page_errors: list[str] = []
        dialogs: list[str] = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))

        def handle_route(route):
            url = route.request.url
            if url.startswith(self.server.url):
                if "/api/ai" in url and ai_handler is not None:
                    ai_handler(route)
                else:
                    route.continue_()
            elif url.startswith(("data:", "blob:")):
                route.continue_()
            else:
                external_requests.append(url)
                route.abort()

        page.route("**/*", handle_route)
        data = full_synthetic_dataset()
        if extra:
            data.update(extra)
        seed_storage(page, self.server.url, data)
        page.wait_for_timeout(100)
        return context, page, external_requests, page_errors, dialogs

    def test_1_bookshelf_manual_sort_search_delete_undo_and_backup(self) -> None:
        ctx, page, ext, errs, dialogs = self._open_seeded(390, 844)
        try:
            # Reachable from More (#plan-hub)
            page.evaluate("() => showTab('plan-hub')")
            page.wait_for_timeout(40)
            books_row = page.locator("#plan-hub .hub-row", has_text="Bookshelf")
            self.assertEqual(books_row.count(), 1, "Bookshelf row missing from More hub")
            books_row.click()
            page.wait_for_timeout(40)
            self.assertTrue(page.locator("#books.active").is_visible())

            # Empty title shows inline error, never alert()
            page.locator("#books-add-toggle").click()
            page.locator("#book-save-btn").click()
            self.assertEqual(page.locator("#book-error").inner_text().strip(), "Add a book title.")
            self.assertEqual(dialogs, [])

            # Add 3 books (including leading article and blank author)
            for title, author in [
                ("The Very Hungry Caterpillar", "Eric Carle"),
                ("Goodnight Moon", "Margaret Wise Brown"),
                ("Alphabet Mystery", ""),
            ]:
                if page.locator("#books-add-panel").is_hidden():
                    page.locator("#books-add-toggle").click()
                page.locator("#book-title").fill(title)
                page.locator("#book-author").fill(author)
                page.locator("#book-save-btn").click()
                page.wait_for_timeout(20)

            saved = page.evaluate("() => JSON.parse(localStorage.getItem('dad-books') || '[]')")
            self.assertEqual(len(saved), 3)
            self.assertEqual(page.locator("#books-count").inner_text().strip(), "3 books")

            # By Title sort ignores leading "The "
            titles_by_title = page.locator("#books-list .book-title").all_inner_texts()
            self.assertEqual(
                titles_by_title,
                ["Alphabet Mystery", "Goodnight Moon", "The Very Hungry Caterpillar"],
            )

            # By Author sort puts blank author last under "Author unknown"
            page.locator("#books-sort-author").click()
            self.assertEqual(page.locator("#books-sort-author").get_attribute("aria-pressed"), "true")
            self.assertEqual(page.locator("#books-sort-title").get_attribute("aria-pressed"), "false")
            group_heads = page.locator("#books-list .book-group-head").all_inner_texts()
            self.assertEqual(group_heads, ["Eric Carle", "Margaret Wise Brown", "Author unknown"])
            titles_by_author = page.locator("#books-list .book-title").all_inner_texts()
            self.assertEqual(
                titles_by_author,
                ["The Very Hungry Caterpillar", "Goodnight Moon", "Alphabet Mystery"],
            )

            # Switch back to By Title
            page.locator("#books-sort-title").click()
            self.assertEqual(page.locator("#books-sort-title").get_attribute("aria-pressed"), "true")

            # Quick search preserves focus and filters by title or author
            search = page.locator("#books-search")
            search.click()
            search.type("carle")
            self.assertEqual(page.evaluate("() => document.activeElement && document.activeElement.id"), "books-search")
            self.assertEqual(page.locator("#books-list .book-title").all_inner_texts(), ["The Very Hungry Caterpillar"])
            self.assertEqual(page.locator("#books-count").inner_text().strip(), "1 of 3 books")

            # Clear search restores focus & all books
            page.locator("#books-search-clear").click()
            self.assertEqual(page.evaluate("() => document.activeElement && document.activeElement.id"), "books-search")
            self.assertEqual(page.locator("#books-list .book-title").count(), 3)

            # Delete with Undo restores original index
            before_ids = [b["id"] for b in page.evaluate("() => JSON.parse(localStorage.getItem('dad-books'))")]
            page.locator('#books-list button[aria-label="Delete Goodnight Moon"]').click()
            page.wait_for_timeout(30)
            self.assertEqual(page.locator("#books-list .book-title").count(), 2)
            self.assertTrue(page.locator("#undo-note").is_visible())
            page.locator("#undo-note button").click()
            page.wait_for_timeout(30)
            after_ids = [b["id"] for b in page.evaluate("() => JSON.parse(localStorage.getItem('dad-books'))")]
            self.assertEqual(after_ids, before_ids)

            # Full-phone (QuotaExceededError) keeps typed values and shows #full-note
            page.locator("#books-add-toggle").click()
            page.locator("#book-title").fill("Unsaved Book")
            page.locator("#book-author").fill("Test Author")
            page.evaluate(
                """() => {
                    Storage.prototype._origSetItem = Storage.prototype.setItem;
                    Storage.prototype.setItem = function() {
                        const err = new DOMException('Quota exceeded', 'QuotaExceededError');
                        throw err;
                    };
                }"""
            )
            page.locator("#book-save-btn").click()
            page.wait_for_timeout(30)
            self.assertTrue(page.locator("#full-note").is_visible())
            self.assertEqual(page.locator("#book-title").input_value(), "Unsaved Book")
            self.assertEqual(page.locator("#book-author").input_value(), "Test Author")
            page.evaluate("() => { Storage.prototype.setItem = Storage.prototype._origSetItem; }")

            # Backup & restore round-trip preserves dad-books
            page.evaluate("() => showTab('settings')")
            page.wait_for_timeout(30)
            page.locator("#set-row-data").click()
            page.wait_for_timeout(30)
            with page.expect_download() as dl_info:
                page.locator('button[onclick="downloadBackup()"]').click()
            backup_path = dl_info.value.path()
            backup_json = json.loads(pathlib.Path(backup_path).read_text(encoding="utf-8"))
            self.assertIn("dad-books", backup_json["raw"])
            self.assertEqual(len(json.loads(backup_json["raw"]["dad-books"])), 3)

            # Wipe dad-books and restore from backup
            page.evaluate("() => localStorage.removeItem('dad-books')")
            page.locator('#settings input[type="file"][onchange="pickBackup(this)"]').set_input_files(backup_path)
            page.wait_for_timeout(60)
            with page.expect_navigation(wait_until="domcontentloaded"):
                page.locator('button[onclick="loadBackup()"]').click()
            page.wait_for_timeout(60)
            restored = page.evaluate("() => JSON.parse(localStorage.getItem('dad-books') || '[]')")
            self.assertEqual(len(restored), 3)

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
            self.assertEqual(dialogs, [])
        finally:
            ctx.close()

    def test_2_bookshelf_photo_ai_extraction_and_offline_fallback(self) -> None:
        mode = {"kind": "ok"}

        def ai_handler(route):
            if mode["kind"] == "ok":
                reply = json.dumps([
                    {"title": "Goodnight Moon", "author": "Margaret Wise Brown"},
                    {"title": "Where the Wild Things Are", "author": "Maurice Sendak"},
                    {"title": "Brown Bear, Brown Bear", "author": "Bill Martin Jr."},
                ])
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"content": [{"type": "text", "text": reply}]}),
                )
            else:
                route.abort("internetdisconnected")

        ctx, page, ext, errs, dialogs = self._open_seeded(390, 844, ai_handler=ai_handler)
        try:
            page.evaluate("() => showTab('books')")
            page.wait_for_timeout(40)

            # Mocked AI extracts 3 books -> Add one, then Add all remaining
            page.locator("#books-photo-input").set_input_files(
                {"name": "books.png", "mimeType": "image/png", "buffer": TINY_PNG}
            )
            page.wait_for_selector("#books-add-all-btn", timeout=5000)
            self.assertEqual(page.locator("#books-photo-panel .book-row").count(), 3)

            # Add first candidate individually
            page.locator("#books-photo-panel .book-row button", has_text="Add").first.click()
            page.wait_for_timeout(30)
            self.assertEqual(page.locator("#books-photo-panel .book-row").count(), 2)
            self.assertEqual(page.locator("#books-list .book-row").count(), 1)

            # Add all remaining
            page.locator("#books-add-all-btn").click()
            page.wait_for_timeout(30)
            self.assertTrue(page.locator("#books-photo-panel").is_hidden())
            self.assertEqual(page.locator("#books-list .book-row").count(), 3)

            # Offline fallback
            mode["kind"] = "offline"
            page.locator("#books-photo-input").set_input_files(
                {"name": "books2.png", "mimeType": "image/png", "buffer": TINY_PNG}
            )
            page.wait_for_selector("#books-photo-status", timeout=5000)
            status_text = page.locator("#books-photo-status").inner_text().strip()
            self.assertTrue(len(status_text) > 10, f"Expected fallback message, got: {status_text!r}")

            # Declined AI consent fallback (unset ai-share -> #ai-ask appears -> decline)
            mode["kind"] = "ok"
            page.evaluate("() => localStorage.removeItem('ai-share')")
            page.locator("#books-photo-input").set_input_files(
                {"name": "books3.png", "mimeType": "image/png", "buffer": TINY_PNG}
            )
            page.wait_for_selector("#ai-ask:not([hidden])", timeout=5000)
            page.locator('#ai-ask button[onclick*="answerAiAsk(\'\')"]').click()
            page.wait_for_timeout(100)
            declined_text = page.locator("#books-photo-status").inner_text().strip()
            self.assertIn("AI is off", declined_text)

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
            self.assertEqual(dialogs, [])
        finally:
            ctx.close()

    def test_3_calendar_grid_navigation_dots_filter_add_flyer_ics_and_undo(self) -> None:
        flyer_mode = {"kind": "ok"}

        def ai_handler(route):
            if flyer_mode["kind"] == "ok":
                reply = json.dumps([
                    {
                        "title": "Park Picnic",
                        "date": "2027-01-15",
                        "time": "11:30",
                        "end_time": "13:00",
                        "location": "Cedar Park",
                        "notes": "Bring blanket",
                    }
                ])
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"content": [{"type": "text", "text": reply}]}),
                )
            else:
                route.abort("internetdisconnected")

        ctx, page, ext, errs, dialogs = self._open_seeded(390, 844, ai_handler=ai_handler)
        try:
            page.evaluate("() => showTab('calendar')")
            page.wait_for_timeout(40)

            # Required IDs present in DOM immediately
            for sel in ("#ev-title", "#ev-date", "#ev-time", "#ev-location", "#flyer-status"):
                self.assertEqual(page.locator(sel).count(), 1, f"Missing required calendar selector {sel}")

            # Mini month grid renders with prev/next month navigation
            lbl_initial = page.locator("#cal-month-lbl").inner_text().strip()
            page.locator("#cal-next").click()
            lbl_next = page.locator("#cal-month-lbl").inner_text().strip()
            self.assertNotEqual(lbl_initial, lbl_next)
            page.locator("#cal-prev").click()
            self.assertEqual(page.locator("#cal-month-lbl").inner_text().strip(), lbl_initial)

            # Navigate to January 2027 (seeded event: Library storytime on 2027-01-10)
            for _ in range(24):
                if page.locator("#cal-month-lbl").inner_text().strip() == "January 2027":
                    break
                page.locator("#cal-next").click()
            self.assertEqual(page.locator("#cal-month-lbl").inner_text().strip(), "January 2027")

            # Event day 10 has .cal-dot
            day10 = page.locator('#calendar .cal-day', has_text=re.compile(r"^10$"))
            self.assertEqual(day10.locator(".cal-dot").count(), 1, "Event day 10 should show .cal-dot")

            # Tap day 10 -> filters list & shows #cal-show-all
            day10.click()
            self.assertTrue(page.locator("#cal-show-all").is_visible())
            self.assertIn("Library storytime", page.locator("#calendar-content").inner_text())

            # Tap day 10 again -> clears filter
            page.locator('#calendar .cal-day', has_text=re.compile(r"^10$")).click()
            self.assertEqual(page.locator("#cal-show-all").count(), 0)

            # + Add event panel toggles inline, validates empty input, adds event
            page.locator("#cal-add-toggle").click()
            self.assertTrue(page.locator("#cal-add-panel").is_visible())
            page.locator('#cal-add-panel button[onclick="addEventFromForm()"]').click()
            self.assertEqual(page.locator("#ev-error").inner_text().strip(), "Add a title and date.")

            page.locator("#ev-title").fill("Zoo Trip")
            page.locator("#ev-date").fill("2027-01-12")
            page.locator("#ev-time").fill("09:30")
            page.locator("#ev-location").fill("City Zoo")
            page.locator('#cal-add-panel button[onclick="addEventFromForm()"]').click()
            page.wait_for_timeout(30)
            self.assertTrue(page.locator("#cal-add-panel").is_hidden())
            day12 = page.locator('#calendar .cal-day', has_text=re.compile(r"^12$"))
            self.assertEqual(day12.locator(".cal-dot").count(), 1, "Newly added event day 12 should show .cal-dot")

            # Snap a flyer inline panel + readFlyer() + addFlyerEvent()
            page.locator("#cal-flyer-toggle").click()
            self.assertTrue(page.locator("#cal-flyer-panel").is_visible())
            page.locator('#cal-flyer-panel input[type="file"]').set_input_files(
                {"name": "flyer.png", "mimeType": "image/png", "buffer": TINY_PNG}
            )
            page.wait_for_selector('#cal-flyer-panel button[onclick="addFlyerEvent(0)"]', timeout=5000)
            page.locator('#cal-flyer-panel button[onclick="addFlyerEvent(0)"]').click()
            page.wait_for_timeout(30)
            self.assertIn("Park Picnic", page.locator("#calendar-content").inner_text())

            # readFlyer() offline error status survives re-render
            flyer_mode["kind"] = "offline"
            page.locator("#cal-flyer-toggle").click()
            page.locator('#cal-flyer-panel input[type="file"]').set_input_files(
                {"name": "flyer2.png", "mimeType": "image/png", "buffer": TINY_PNG}
            )
            page.wait_for_timeout(200)
            flyer_status = page.locator("#flyer-status").inner_text().strip()
            self.assertTrue(len(flyer_status) > 10, f"Expected #flyer-status to survive re-render, got: {flyer_status!r}")

            # addToPhoneCalendar() downloads valid .ics
            with page.expect_download() as dl_info:
                page.locator('#calendar .cal-ev-acts button', has_text="Add to phone").first.click()
            ics_text = pathlib.Path(dl_info.value.path()).read_text(encoding="utf-8")
            self.assertIn("BEGIN:VCALENDAR", ics_text)
            self.assertIn("BEGIN:VEVENT", ics_text)

            # deleteEvent() with Undo restores event
            before_count = len(page.evaluate("() => JSON.parse(localStorage.getItem('events') || '[]')"))
            page.locator('#calendar .cal-ev-acts .item-delete').first.click()
            page.wait_for_timeout(30)
            self.assertEqual(len(page.evaluate("() => JSON.parse(localStorage.getItem('events') || '[]')")), before_count - 1)
            self.assertTrue(page.locator("#undo-note").is_visible())
            page.locator("#undo-note button").click()
            page.wait_for_timeout(30)
            self.assertEqual(len(page.evaluate("() => JSON.parse(localStorage.getItem('events') || '[]')")), before_count)

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
            self.assertEqual(dialogs, [])
        finally:
            ctx.close()

    def test_4_dad_habits_order_and_med_more_toggle(self) -> None:
        ctx, page, ext, errs, dialogs = self._open_seeded(390, 844)
        try:
            # Dad -> Habits & help order: habits -> goals -> support
            page.evaluate("() => showTab('dad')")
            page.wait_for_timeout(40)
            page.locator("#dad-tab-habits").click()
            page.wait_for_timeout(40)

            dom_ids = page.evaluate(
                """() => [...document.querySelectorAll('#dad-pane-habits > .card[id]')].map(el => el.id)"""
            )
            self.assertEqual(
                dom_ids,
                ["dad-habits-card", "dad-goals-card", "dad-support-card"],
                f"Unexpected card order in #dad-pane-habits: {dom_ids}",
            )
            boxes = page.evaluate(
                """() => ['dad-habits-card', 'dad-goals-card', 'dad-support-card'].map(id => {
                    const r = document.getElementById(id).getBoundingClientRect();
                    return { id, y: r.y, h: r.height };
                })"""
            )
            self.assertLess(boxes[0]["y"], boxes[1]["y"])
            self.assertLess(boxes[1]["y"], boxes[2]["y"])
            self.assertGreater(boxes[2]["h"], 40, "#dad-support-card should remain open and visible")
            self.assertTrue(page.locator("#sup-988").is_visible())
            self.assertTrue(page.locator("#sup-va-course").is_visible())

            # Medicine #med-more-btn pill/chip + chevron toggle
            page.evaluate("() => showTab('meds')")
            page.wait_for_timeout(40)
            btn = page.locator("#med-more-btn")
            self.assertTrue(btn.is_visible())
            style = page.evaluate(
                """() => {
                    const el = document.getElementById('med-more-btn');
                    const cs = getComputedStyle(el);
                    const r = el.getBoundingClientRect();
                    return {
                        radius: parseFloat(cs.borderTopLeftRadius),
                        deco: cs.textDecorationLine,
                        h: r.height,
                        w: r.width,
                        icon: el.querySelector('i')?.className || '',
                    };
                }"""
            )
            self.assertGreaterEqual(style["radius"], 20, f"Expected pill border-radius >= 20px, got {style}")
            self.assertEqual(style["deco"], "none")
            self.assertGreaterEqual(style["h"], 44)
            self.assertIn("ti-chevron-down", style["icon"])
            self.assertEqual(btn.get_attribute("aria-expanded"), "false")
            self.assertTrue(page.locator("#med-more-fields").is_hidden())

            # Open
            btn.click()
            self.assertEqual(btn.get_attribute("aria-expanded"), "true")
            self.assertTrue(page.locator("#med-reason").is_visible())
            self.assertTrue(page.locator("#med-notes").is_visible())
            self.assertIn("ti-chevron-up", page.locator("#med-more-btn i").get_attribute("class") or "")

            # Close
            btn.click()
            self.assertEqual(btn.get_attribute("aria-expanded"), "false")
            self.assertTrue(page.locator("#med-more-fields").is_hidden())
            self.assertIn("ti-chevron-down", page.locator("#med-more-btn i").get_attribute("class") or "")

            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
            self.assertEqual(dialogs, [])
        finally:
            ctx.close()

    def test_5_zero_scroll_hubs_and_layout_a11y_matrix(self) -> None:
        # 1) Zero vertical scroll on Today / Track / Dad / More at 390x844
        ctx, page, ext, errs, _ = self._open_seeded(390, 844)
        try:
            for tab in MAIN_TABS:
                page.evaluate("(t) => showTab(t)", tab)
                page.wait_for_timeout(40)
                metrics = page.evaluate(
                    """() => {
                        const c = document.querySelector('.content');
                        return { scrollH: c.scrollHeight, clientH: c.clientHeight, extra: c.scrollHeight - c.clientHeight };
                    }"""
                )
                self.assertLessEqual(
                    metrics["extra"],
                    1,
                    f"Tab #{tab} has {metrics['extra']}px extra vertical scroll at 390x844: {metrics}",
                )
            self.assertEqual(ext, [])
            self.assertEqual(errs, [])
        finally:
            ctx.close()

        # 2) Layout & a11y matrix across 320x568, 390x844, and 200% text scaling in day & night looks
        configs = [
            (320, 568, "day", 100),
            (390, 844, "day", 100),
            (390, 844, "night", 100),
            (390, 844, "day", 200),
        ]
        seeded_books = [
            {"id": 1700000099001, "title": "Goodnight Moon", "author": "Margaret Wise Brown", "added": "2026-12-30"},
            {"id": 1700000099002, "title": "Where the Wild Things Are", "author": "Maurice Sendak", "added": "2026-12-30"},
        ]
        iso_re = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")

        for width, height, look, font_pct in configs:
            ctx, page, ext, errs, _ = self._open_seeded(
                width, height, extra={"look": look, "dad-books": seeded_books}
            )
            try:
                if font_pct != 100:
                    page.evaluate(f"() => {{ document.documentElement.style.fontSize = '{font_pct}%'; }}")
                    page.wait_for_timeout(40)

                for tab in V4_SCREENS:
                    page.evaluate("(t) => showTab(t)", tab)
                    page.wait_for_timeout(40)

                    # 0px horizontal overflow
                    overflow = page.evaluate(
                        "() => document.documentElement.scrollWidth - window.innerWidth"
                    )
                    self.assertLessEqual(
                        overflow,
                        0,
                        f"Horizontal overflow ({overflow}px) on #{tab} at {width}x{height} {look} {font_pct}%",
                    )

                    # >= 44x44px tap targets on visible buttons/labels/inputs
                    small_targets = page.evaluate(
                        """(tab) => {
                            const root = document.getElementById(tab);
                            const out = [];
                            for (const el of root.querySelectorAll('button, a[href], label.act-secondary, label.save-btn')) {
                                const r = el.getBoundingClientRect();
                                if (r.width === 0 || r.height === 0) continue;
                                if (r.width < 43.5 || r.height < 43.5) {
                                    out.push({ tag: el.tagName, id: el.id, text: (el.innerText || '').trim().slice(0, 30), w: Math.round(r.width), h: Math.round(r.height) });
                                }
                            }
                            return out;
                        }""",
                        tab,
                    )
                    self.assertEqual(
                        small_targets,
                        [],
                        f"Tap targets < 44px on #{tab} at {width}x{height} {look} {font_pct}%: {small_targets}",
                    )

                    # >= 14px visible text
                    small_text = page.evaluate(
                        """(tab) => {
                            const root = document.getElementById(tab);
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
                                if (fs < 13.5) {
                                    out.push({ text: n.nodeValue.trim().slice(0, 30), fs });
                                }
                            }
                            return out;
                        }""",
                        tab,
                    )
                    self.assertEqual(
                        small_text,
                        [],
                        f"Text < 14px on #{tab} at {width}x{height} {look} {font_pct}%: {small_text}",
                    )

                    # Accessible names on visible interactive controls
                    unnamed = page.evaluate(
                        """(tab) => {
                            const root = document.getElementById(tab);
                            const out = [];
                            for (const el of root.querySelectorAll('button, input:not([type=hidden]):not([style*="display:none"]), textarea, select')) {
                                const r = el.getBoundingClientRect();
                                if (r.width === 0 || r.height === 0) continue;
                                const aria = (el.getAttribute('aria-label') || '').trim();
                                const labelled = el.getAttribute('aria-labelledby');
                                const text = (el.innerText || '').trim();
                                const labelFor = el.id ? document.querySelector(`label[for="${el.id}"]`) : null;
                                if (!aria && !labelled && !text && !labelFor) {
                                    out.push({ tag: el.tagName, id: el.id, cls: el.className });
                                }
                            }
                            return out;
                        }""",
                        tab,
                    )
                    self.assertEqual(
                        unnamed,
                        [],
                        f"Controls missing accessible name on #{tab} at {width}x{height} {look} {font_pct}%: {unnamed}",
                    )

                    # Zero raw ISO dates in visible text
                    visible_text = page.locator(f"#{tab}").inner_text()
                    self.assertIsNone(
                        iso_re.search(visible_text),
                        f"Raw ISO date found in #{tab} visible text: {iso_re.findall(visible_text)}",
                    )

                self.assertEqual(ext, [])
                self.assertEqual(errs, [])
            finally:
                ctx.close()


if __name__ == "__main__":
    unittest.main()
