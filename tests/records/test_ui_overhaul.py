"""UI/UX Overhaul tests: 4-tab nav, zero-scroll 390x844 hubs, tap targets, text sizes, overflow, Emergency buttons, focus, reduced motion, 200% text, and zero external requests."""

import pathlib
import sys
import unittest

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_storage


MAIN_TABS = ["thisweek", "child-hub", "dad", "plan-hub"]


class UiOverhaulTests(unittest.TestCase):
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

    def _open_seeded(self, width: int = 390, height: int = 844, reduced_motion: str = "no-preference"):
        context = self.browser.new_context(
            viewport={"width": width, "height": height},
            reduced_motion=reduced_motion,
        )
        page = context.new_page()
        external_requests = []

        def handle_route(route):
            url = route.request.url
            if url.startswith(self.server.url) or url.startswith("data:") or url.startswith("blob:"):
                route.continue_()
            else:
                external_requests.append(url)
                route.abort()

        page.route("**/*", handle_route)
        seed_storage(page, self.server.url, full_synthetic_dataset())
        page.wait_for_timeout(120)
        return context, page, external_requests

    def test_1_four_tab_nav_header_back_routing_and_zero_external_requests(self) -> None:
        ctx, page, ext = self._open_seeded(390, 844)
        try:
            labels = page.locator(".tabbar .group-btn").all_inner_texts()
            self.assertEqual([t.strip() for t in labels], ["Today", "Track", "Dad", "More"])

            # Header has Ask and Emergency
            self.assertTrue(page.locator("#ask-btn").is_visible())
            self.assertTrue(page.locator("#sos-btn").is_visible())

            # Active tab state on the 4 tabs
            for tab, expected_id in [
                ("thisweek", "tab-today"),
                ("child-hub", "tab-track"),
                ("dad", "you-btn"),
                ("plan-hub", "tab-more"),
            ]:
                page.evaluate("(t) => showTab(t)", tab)
                page.wait_for_timeout(30)
                active_ids = page.evaluate(
                    "() => [...document.querySelectorAll('.tabbar .group-btn.active')].map(b => b.id)"
                )
                self.assertEqual(active_ids, [expected_id], f"Wrong active tab for {tab}: {active_ids}")
                aria_cur = page.locator(f"#{expected_id}").get_attribute("aria-current")
                self.assertEqual(aria_cur, "page")

            # Ask lights up no bottom tab, Dad tab stays visible on inner pages
            page.locator("#ask-btn").click()
            page.wait_for_timeout(30)
            self.assertEqual(page.locator(".tabbar .group-btn.active").count(), 0)
            self.assertTrue(page.locator("#you-btn").is_visible())

            # Inner page keeps Dad tab visible
            page.evaluate("() => showTab('meds')")
            page.wait_for_timeout(30)
            self.assertTrue(page.locator("#you-btn").is_visible())

            # Settings opened from Dad goes back to Dad; opened from More goes back to More
            page.evaluate("() => showTab('dad')")
            page.wait_for_timeout(30)
            page.evaluate("() => showTab('settings')")
            page.wait_for_timeout(30)
            page.locator("#head-back").click()
            page.wait_for_timeout(30)
            self.assertTrue(page.locator("#dad.active").is_visible())

            page.evaluate("() => showTab('plan-hub')")
            page.wait_for_timeout(30)
            page.evaluate("() => showTab('settings')")
            page.wait_for_timeout(30)
            page.locator("#head-back").click()
            page.wait_for_timeout(30)
            self.assertTrue(page.locator("#plan-hub.active").is_visible())

            # Visit Emergency too
            page.evaluate("() => showTab('emergency')")
            page.wait_for_timeout(30)
            self.assertEqual(ext, [], f"Unexpected external requests: {ext}")
        finally:
            ctx.close()

    def test_2_zero_vertical_scroll_on_four_main_screens_at_390x844(self) -> None:
        ctx, page, _ = self._open_seeded(390, 844)
        try:
            page.evaluate("() => { localStorage.setItem('look', 'day'); applyLook(); }")
            for tab in MAIN_TABS:
                page.evaluate("(t) => showTab(t)", tab)
                page.wait_for_timeout(40)
                metrics = page.evaluate("""() => {
                    const c = document.querySelector('.content');
                    return { scrollHeight: c.scrollHeight, clientHeight: c.clientHeight };
                }""")
                self.assertLessEqual(
                    metrics["scrollHeight"],
                    metrics["clientHeight"],
                    f"Tab {tab} scrolls at 390x844: {metrics}",
                )
        finally:
            ctx.close()

    def test_3_tap_targets_text_sizes_and_zero_horizontal_overflow_320_and_390(self) -> None:
        ctx, page, _ = self._open_seeded(390, 844)
        try:
            for look in ("day", "night"):
                page.evaluate("(lk) => { localStorage.setItem('look', lk); applyLook(); }", look)
                for width, height in ((320, 568), (390, 844)):
                    page.set_viewport_size({"width": width, "height": height})
                    page.wait_for_timeout(30)
                    for tab in MAIN_TABS:
                        page.evaluate("(t) => showTab(t)", tab)
                        page.wait_for_timeout(25)
                        res = page.evaluate("""() => {
                            const overflow = document.documentElement.scrollWidth > window.innerWidth;
                            const taps = [];
                            const texts = [];
                            const roots = [
                                document.querySelector('.header'),
                                document.querySelector('.section.active'),
                                document.querySelector('.tabbar'),
                            ].filter(Boolean);
                            for (const root of roots) {
                                for (const el of root.querySelectorAll('button, a[href], select, [role="button"]')) {
                                    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
                                    if (r.width === 0 || r.height === 0 || cs.visibility === 'hidden' || cs.display === 'none') continue;
                                    if (r.width < 43.5 || r.height < 43.5) {
                                        taps.push({id: el.id, cls: el.className, w: Math.round(r.width), h: Math.round(r.height)});
                                    }
                                }
                                const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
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
                                    if (fs < 13.9) {
                                        texts.push({cls: el.className, fs: Math.round(fs * 10) / 10, txt: n.nodeValue.trim().slice(0, 25)});
                                    }
                                }
                            }
                            return {overflow, taps, texts};
                        }""")
                        label = f"{look}/{width}x{height}/{tab}"
                        self.assertFalse(res["overflow"], f"Horizontal overflow on {label}")
                        self.assertEqual(res["taps"], [], f"Small tap targets on {label}: {res['taps']}")
                        self.assertEqual(res["texts"], [], f"Text < 14px on {label}: {res['texts']}")
        finally:
            ctx.close()

    def test_4_emergency_call_buttons_full_width_and_sos_unblocked(self) -> None:
        ctx, page, _ = self._open_seeded(390, 844)
        try:
            # Emergency call buttons are full-width and >= 72px tall
            page.evaluate("() => showTab('emergency')")
            page.wait_for_timeout(40)
            for href in ("tel:911", "tel:18002221222"):
                box = page.locator(f'#emergency a.call-big[href="{href}"]').first.bounding_box()
                self.assertIsNotNone(box, f"Missing call-big link for {href}")
                self.assertGreaterEqual(box["width"], 300, f"{href} button not full width: {box}")
                self.assertGreaterEqual(box["height"], 72, f"{href} button shorter than 72px: {box}")

            # Emergency button stays tappable when Log sheet is open
            page.evaluate("() => showTab('thisweek')")
            page.wait_for_timeout(30)
            page.locator("#home-log-btn").click()
            page.wait_for_timeout(30)
            self.assertTrue(page.locator("#log-sheet-wrap").is_visible())
            page.locator("#sos-btn").click()
            page.wait_for_timeout(30)
            self.assertTrue(page.locator("#emergency.active").is_visible())
        finally:
            ctx.close()

    def test_5_track_plus_log_sheet_focus_reduced_motion_and_200pct_text(self) -> None:
        ctx, page, _ = self._open_seeded(390, 844, reduced_motion="reduce")
        try:
            # Track '+' opens sheet and closing returns focus to '+'
            page.evaluate("() => showTab('child-hub')")
            page.wait_for_timeout(40)
            page.locator("#track-add-meds").focus()
            page.locator("#track-add-meds").click()
            page.wait_for_timeout(30)
            self.assertTrue(page.locator("#log-sheet-wrap").is_visible())
            # Reduced motion check on sheet animation
            anim_dur = page.evaluate(
                "() => parseFloat(getComputedStyle(document.querySelector('.sheet')).animationDuration) || 0"
            )
            self.assertLessEqual(anim_dur, 0.01, f"Sheet animates under reduced motion: {anim_dur}s")
            page.keyboard.press("Escape")
            page.wait_for_timeout(30)
            self.assertEqual(page.evaluate("() => document.activeElement && document.activeElement.id"), "track-add-meds")

            # Today Log -> Medicine -> Escape returns focus to #home-log-btn
            page.evaluate("() => showTab('thisweek')")
            page.wait_for_timeout(30)
            page.locator("#home-log-btn").focus()
            page.locator("#home-log-btn").click()
            page.wait_for_timeout(30)
            page.locator('#log-sheet-body button:has-text("Medicine")').click()
            page.wait_for_timeout(30)
            page.keyboard.press("Escape")
            page.wait_for_timeout(30)
            self.assertEqual(page.evaluate("() => document.activeElement && document.activeElement.id"), "home-log-btn")

            # 200% text scaling on 4 main tabs has zero horizontal overflow
            page.evaluate("() => { document.documentElement.style.fontSize = '200%'; }")
            page.wait_for_timeout(40)
            for tab in MAIN_TABS:
                page.evaluate("(t) => showTab(t)", tab)
                page.wait_for_timeout(30)
                overflow = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
                self.assertFalse(overflow, f"Horizontal overflow at 200% text on {tab}")
        finally:
            ctx.close()


if __name__ == "__main__":
    unittest.main()
