"""Job 5 tests: offline icons, fonts, licenses, WOFF2-only assets, and icon existence."""

import pathlib
import re
import sys
import unittest

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from helpers import APP_DIR, LocalAppServer, SYNTHETIC_CHILD, seed_storage


ASSETS_DIR = APP_DIR / "assets"
INDEX_HTML = APP_DIR / "index.html"
TABLER_CSS = ASSETS_DIR / "tabler" / "tabler-icons.min.css"
FONTS_CSS = ASSETS_DIR / "fonts" / "fonts.css"


def extract_used_icons(html_text: str) -> set[str]:
    """Return every ti-* icon name used in app/index.html (resolving dynamic templates)."""
    resolved = re.sub(r"ti-chevron-\$\{[^}]+\}", "ti-chevron-up ti-chevron-down", html_text)
    return set(re.findall(r"\bti-([a-z0-9-]+)\b", resolved))


class OfflineIconsAndFontsTests(unittest.TestCase):
    def test_1_every_used_icon_exists_in_bundled_tabler_css(self) -> None:
        html = INDEX_HTML.read_text(encoding="utf-8")
        css = TABLER_CSS.read_text(encoding="utf-8")

        used = extract_used_icons(html)
        defined = set(re.findall(r"\.ti-([a-z0-9-]+):before\s*\{", css))

        self.assertGreater(len(used), 50, "Expected at least 50 ti-* icons in index.html")
        missing = sorted(used - defined)
        self.assertEqual(missing, [], f"Icons used in index.html missing from tabler-icons.min.css: {missing}")

    def test_2_licenses_present_woff2_only_and_no_external_links(self) -> None:
        tabler_license = ASSETS_DIR / "tabler" / "LICENSE"
        fonts_license = ASSETS_DIR / "fonts" / "LICENSE"
        self.assertTrue(tabler_license.is_file() and tabler_license.stat().st_size > 100, "Missing Tabler LICENSE")
        self.assertTrue(fonts_license.is_file() and fonts_license.stat().st_size > 100, "Missing Barlow OFL LICENSE")

        woff1_files = list(ASSETS_DIR.rglob("*.woff"))
        self.assertEqual(woff1_files, [], f"Unexpected WOFF1 files in app/assets/: {woff1_files}")

        for css_path in (TABLER_CSS, FONTS_CSS):
            css_text = css_path.read_text(encoding="utf-8")
            self.assertNotRegex(css_text, r"\.woff(?:[^2]|$)", f"WOFF1 reference in {css_path}")
            self.assertNotRegex(css_text, r"\.eot\b", f"EOT reference in {css_path}")
            self.assertNotRegex(css_text, r"url\(['\"]?https?://", f"External font URL in {css_path}")

        html = INDEX_HTML.read_text(encoding="utf-8")
        external_links = re.findall(r"<link[^>]+href=['\"]https?://[^'\"]+['\"]", html, flags=re.IGNORECASE)
        self.assertEqual(external_links, [], f"External <link> tags found in index.html: {external_links}")

    def test_3_offline_load_and_missing_font_graceful_fallback(self) -> None:
        server = LocalAppServer(APP_DIR)
        server.start()
        pw = sync_playwright().start()
        browser = pw.chromium.launch()
        try:
            # Offline check: abort all external URLs
            page = browser.new_page(viewport={"width": 390, "height": 844})
            external_requests = []
            page_errors = []
            page.on("pageerror", lambda err: page_errors.append(str(err)))

            def route_handler(route):
                url = route.request.url
                if not url.startswith(server.url) and not url.startswith("data:"):
                    external_requests.append(url)
                    route.abort()
                else:
                    route.continue_()

            page.route("**/*", route_handler)
            seed_storage(page, server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
            page.wait_for_load_state("networkidle")

            loaded_families = page.evaluate("""async () => {
                await document.fonts.ready;
                return [...new Set([...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/['"]/g, '')))];
            }""")
            self.assertEqual(external_requests, [], f"Unexpected external requests: {external_requests}")
            self.assertEqual(page_errors, [], f"Page errors offline: {page_errors}")
            for fam in ("Atkinson Hyperlegible Next", "tabler-icons"):
                self.assertIn(fam, loaded_families, f"Expected font family {fam} to load offline")
            page.close()

            # Missing font file fallback check: 404 all .woff2 files
            page2 = browser.new_page(viewport={"width": 390, "height": 844})
            fallback_errors = []
            page2.on("pageerror", lambda err: fallback_errors.append(str(err)))
            page2.route(
                "**/*",
                lambda r: (
                    r.fulfill(status=404, body="")
                    if ".woff2" in r.request.url
                    else (r.continue_() if r.request.url.startswith(server.url) else r.abort())
                ),
            )
            page2.goto(server.url + "/index.html")
            page2.wait_for_load_state("networkidle")
            self.assertEqual(fallback_errors, [], f"Page errors when font files 404: {fallback_errors}")
            self.assertTrue(page2.locator("#child-setup .setup-sos").is_visible())
            page2.close()
        finally:
            browser.close()
            pw.stop()
            server.stop()


if __name__ == "__main__":
    unittest.main()
