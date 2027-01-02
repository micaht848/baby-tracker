"""Shared test harness, selectors, and synthetic record fixtures for Dad App Playwright tests.

All button/field selectors live here so UI updates only need to be updated in one place.
All records use the invented child "Sam" (born 2023-06-15, pronoun "he").
External network requests and /api/ai are blocked or faked in every test.
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import pathlib
import socketserver
import threading
from typing import Any

from playwright.sync_api import BrowserContext, Page, Route

APP_DIR = pathlib.Path(os.environ.get("DAD_APP_DIR", pathlib.Path(__file__).resolve().parents[2]))
PREVIOUS_VERSION_DIR = pathlib.Path(
    os.environ.get("DAD_PREV_DIR", APP_DIR.parent / "previous-version")
)

# Synthetic child (never real family data)
SYNTHETIC_CHILD = {
    "child-name": "Sam",
    "child-birth": "2023-06-15",
    "child-pronoun": "he",
}

# Every tab ID in TAB_GROUPS
ALL_TABS = [
    "thisweek", "dad", "settings",
    "milestones", "growth", "doctor", "meds", "sick",
    "vaccines", "potty", "packing", "emergency",
    "home", "today", "talk", "help", "more", "play", "books", "toys", "meals", "bedtime", "calendar",
    "timeline", "journal", "mood",
    "chat", "research", "toys", "tips", "home",
]

# Centralized selectors for buttons, fields, and containers
SELECTORS = {
    # Global chrome
    "full_note": "#full-note",
    "undo_note": "#undo-note",
    "undo_text": "#undo-text",
    "undo_btn": "#undo-note button",
    "sos_btn": "#sos-btn",
    "child_setup": "#child-setup",

    # Settings & Backup
    "download_backup_btn": 'button[onclick="downloadBackup()"]',
    "settings_restore_input": '#settings input[type="file"][onchange="pickBackup(this)"]',
    "settings_restore_box": "#settings-restore",
    "setup_restore_input": '#child-setup input[type="file"][onchange="pickBackup(this)"]',
    "setup_restore_box": "#setup-restore",
    "replace_backup_btn": 'button[onclick="loadBackup()"]',
    "wipe_btn": "#wipe-btn",

    # Medicine
    "med_date": "#med-date",
    "med_time": "#med-time",
    "med_name": "#med-name",
    "med_dose": "#med-dose",
    "med_reason": "#med-reason",
    "med_notes": "#med-notes",
    "med_save_btn": 'button[onclick="addMed()"]',
    "med_list": "#med-list",
    "med_delete_btns": "#med-list .item-delete",

    # Mood
    "mood_btn_great": "#mood-😄",
    "mood_btn_good": "#mood-🙂",
    "mood_list": "#mood-list",
    "mood_delete_btns": "#mood-list .item-delete",

    # Journal / Memories
    "journal_input": "#journal-input",
    "journal_save_btn": "#save-btn",
    "memories_list": "#memories-list",

    # Sick day
    "sick_content": "#sick-content",
    "sick_delete_btns": "#sick-content .item-delete",
    "sick_med": "#sick-med",
    "sick_amount": "#sick-amount",
    "sick_interval": "#sick-interval",
    "sick_dose_save_btn": 'button[onclick="logDose()"]',

    # Ask / Emergency
    "chat_input": "#chat-input",
    "chat_send": "#chat-send",
    "chat_messages": "#chat-messages",
    "emergency_section": "#emergency",
    "call_911_link": 'a[href="tel:911"]',
    "call_poison_link": 'a[href="tel:18002221222"]',
}


class SwitchableHandler(http.server.BaseHTTPRequestHandler):
    """Serves index.html from a switchable path and nudges.json from APP_DIR."""

    index_file: pathlib.Path = APP_DIR / "index.html"
    static_root: pathlib.Path = APP_DIR

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        pass

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            target = self.index_file
            ctype = "text/html; charset=utf-8"
        else:
            rel = path.lstrip("/")
            target = (self.static_root / rel).resolve()
            if not str(target).startswith(str(self.static_root.resolve())) or not target.is_file():
                self.send_error(404)
                return
            ext = target.suffix.lower()
            ctype = {
                ".json": "application/json; charset=utf-8",
                ".css": "text/css; charset=utf-8",
                ".js": "application/javascript; charset=utf-8",
                ".woff2": "font/woff2",
                ".woff": "font/woff",
                ".ttf": "font/ttf",
                ".svg": "image/svg+xml",
                ".png": "image/png",
                ".webp": "image/webp",
            }.get(ext, "application/octet-stream")
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:  # noqa: N802
        if self.path.startswith("/api/ai"):
            body = json.dumps({"content": [{"type": "text", "text": "Mock AI reply for tests."}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)


class LocalAppServer:
    """Thread-backed local HTTP server that can hot-swap index.html at the same origin."""

    def __init__(self, app_dir: pathlib.Path = APP_DIR) -> None:
        self.app_dir = app_dir
        handler_cls = type(
            "AppHandler",
            (SwitchableHandler,),
            {"index_file": app_dir / "index.html", "static_root": app_dir},
        )
        self.handler_cls = handler_cls
        socketserver.TCPServer.allow_reuse_address = True
        self.httpd = socketserver.TCPServer(("127.0.0.1", 0), handler_cls)
        self.port = self.httpd.server_address[1]
        self.url = f"http://127.0.0.1:{self.port}/"
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def set_index(self, index_path: pathlib.Path) -> None:
        self.handler_cls.index_file = index_path

    def start(self) -> "LocalAppServer":
        self.thread.start()
        return self

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def install_network_guard(context: BrowserContext, local_port: int) -> list[str]:
    """Block all external network traffic and fake /api/ai. Returns list of /api/ai calls."""
    ai_calls: list[str] = []

    def handle(route: Route) -> None:
        url = route.request.url
        if url.startswith(f"http://127.0.0.1:{local_port}/") or url.startswith(f"http://localhost:{local_port}/"):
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
            route.abort("blockedbyclient")

    context.route("**/*", handle)
    return ai_calls


def seed_storage(page: Page, url: str, data: dict[str, Any]) -> None:
    """Open origin, clear storage, populate all keys (JSON-encoding non-strings), and reload."""
    page.goto(url, wait_until="domcontentloaded")
    serialized = {k: (v if isinstance(v, str) else json.dumps(v)) for k, v in data.items()}
    page.evaluate(
        """(entries) => {
            localStorage.clear();
            sessionStorage.clear();
            for (const [k, v] of Object.entries(entries)) {
                localStorage.setItem(k, v);
            }
        }""",
        serialized,
    )
    page.reload(wait_until="domcontentloaded")


def seed_week(page: Page, url: str, data: dict[str, Any]) -> None:
    """seed_storage, then open the This week page, which used to be Home."""
    seed_storage(page, url, data)
    page.evaluate("() => showTab('thisweek')")


def dump_storage(page: Page) -> dict[str, str]:
    """Return a copy of all key/value pairs currently in localStorage."""
    return page.evaluate(
        """() => {
            const out = {};
            for (const k of Object.keys(localStorage).sort()) {
                out[k] = localStorage.getItem(k);
            }
            return out;
        }"""
    )


def full_synthetic_dataset() -> dict[str, Any]:
    """Every key in docs/app-guide.md populated with exact shapes saved by app/index.html."""
    return {
        **SYNTHETIC_CHILD,
        "child-photo": "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7",
        "dad-name": "Alex",
        "setup-done": "1",
        "currentParent": "dad",
        "meds": [
            {
                "id": 1700000001001,
                "date": "2026-12-30",
                "time": "08:30",
                "name": "Children's Tylenol",
                "dose": "5 mL",
                "reason": "Fever",
                "notes": "Took with water",
                "parent": "dad",
            },
            {
                "id": 1700000001002,
                "date": "2026-12-29",
                "time": "19:15",
                "name": "Children's Motrin",
                "dose": "5 mL",
                "reason": "Ear ache",
                "notes": "",
                "parent": "mom",
            },
        ],
        "sick-days": [
            {
                "id": 1700000002001,
                "start": "2026-12-30T14:00:00.000Z",
                "end": None,
                "entries": [
                    {
                        "at": "2026-12-30T16:30:00.000Z",
                        "parent": "dad",
                        "kind": "temp",
                        "value": 101.2,
                    },
                    {
                        "at": "2026-12-30T15:00:00.000Z",
                        "parent": "dad",
                        "kind": "dose",
                        "value": "Children's Tylenol",
                        "amount": "5 mL",
                        "intervalHrs": 4,
                    },
                    {
                        "at": "2026-12-30T14:15:00.000Z",
                        "parent": "dad",
                        "kind": "symptom",
                        "value": "Runny nose",
                    },
                ],
            }
        ],
        "ms-data-all": {
            "3": {
                "0": {"done": True, "date": "2026-11-10", "note": "Built tall tower", "updated_by": "dad"},
                "1": {"answer": "yes", "done": True, "date": "2026-12-01", "note": "Clear words", "updated_by": "dad"},
            }
        },
        "ms-version": "cdc-2022",
        "ms-data-before-cdc": {
            "2": {"0": {"done": True, "date": "2025-10-01", "note": "Old tick"}}
        },
        "growth": [
            {
                "id": 1700000003001,
                "date": "2026-12-15",
                "height": 38.5,
                "weight": 33.2,
                "ageLabel": "3y 6m",
                "notes": "Annual checkup",
                "parent": "dad",
            }
        ],
        "visits": [
            {
                "id": 1700000004001,
                "date": "2026-12-15",
                "doctor": "Dr. Rivera",
                "reason": "3.5 year checkup",
                "notes": "Growing well",
                "parent": "dad",
            }
        ],
        "visit-questions": "Ask about seasonal flu shot timing",
        "vaccines": {"dtap-4": "2025-07-01"},
        "moods": [
            {
                "id": 1700000005001,
                "emoji": "😄",
                "note": "Loved the park slides",
                "date": "Dec 30, 2026",
                "time": "10:15 AM",
                "parent": "dad",
            }
        ],
        "memories": [
            {
                "id": 1700000006001,
                "text": "Sam counted to ten on the porch steps.",
                "date": "Dec 29, 2026",
                "age": "3y6m",
                "photo": None,
                "parent": "dad",
            }
        ],
        "weekly-done": {
            "2026-12-21": {
                "idx": 0,
                "note": "Great walk together",
                "parent": "dad",
                "at": "2026-12-22T18:00:00.000Z",
                "mem": 1700000006001,
            }
        },
        "weekly-start": "2026-12-21",
        "sleep-log": [
            {"night": "2026-12-29", "bed": "20:05", "wake": "06:45", "wakes": 0, "note": "Slept through"}
        ],
        "bed-steps": ["Bath", "Pajamas", "Brush teeth", "Turn on lamp", "Read book", "Lights out"],
        "bed-lamp-added": "1",
        "potty-stage": "starting",
        "potty-log": [
            {"at": "2026-12-30T13:00:00.000Z", "kind": "pee", "parent": "dad"}
        ],
        "potty-ready": {"0": True, "1": True},
        "events": [
            {"id": 1700000007001, "date": "2027-01-10", "time": "10:00", "title": "Library storytime", "notes": "Main branch"}
        ],
        "play-plan": {
            "week": "2026-12-28",
            "days": [
                {"day": "Mon", "title": "Cardboard ramp", "how": "Roll toy cars down a box.", "done": False}
            ],
        },
        "play-interests": "trucks, blocks",
        "meal-plan": {
            "week": "2026-12-28",
            "v": 2,
            "days": [
                {
                    "day": "Mon",
                    "breakfast": {"meal": "Oatmeal", "plate": "Berries"},
                    "lunch": {"meal": "Cheese quesadilla", "plate": "Apple slices"},
                    "dinner": {"meal": "Pasta with peas", "plate": "Garlic bread"},
                }
            ],
            "groceries": [{"item": "Oats", "done": False}],
        },
        "meal-prefs": {
            "favorites": "pasta",
            "likes": "apples",
            "dislikes": "mushrooms",
            "allergies": "none",
            "notes": "",
            "people": "3",
        },
        "meal-history": [],
        "meal-keepers": [{"meal": "Pasta with peas", "plate": "Garlic bread", "ate": True}],
        "food-log": {"peas": {"name": "Peas", "tried": 3, "ate": 2, "last": "2026-12-28"}},
        "pack-lists": [
            {
                "id": "home-1",
                "name": "Day bag",
                "kind": "home",
                "items": [{"text": "Extra shirt", "done": True}, {"text": "Water bottle", "done": False}],
            }
        ],
        "pack-active": "home-1",
        "contacts": [
            {"id": 1700000008001, "name": "Pediatrician Office", "phone": "555-0100", "notes": "Ask for nurse line"}
        ],
        "insurance": "Plan ID: TEST-0001, Group: DEMO",
        "dad-checkins": [{"mood": "steady", "at": "2026-12-30T12:00:00.000Z"}],
        "dad-goals": [{"id": 1700000009001, "title": "10 minutes floor play", "freq": "daily", "done": {}}],
        "dad-notes": [{"id": 1700000010001, "text": "Patience at bedtime paid off.", "at": "2026-12-29T21:00:00.000Z"}],
        "dad-moments-seen": [1],
        "ai-share": "yes",
        "ai-used": {"day": "2026-12-30", "n": 1},
        "look": "day",
    }
