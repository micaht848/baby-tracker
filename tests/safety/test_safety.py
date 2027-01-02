"""Job 2: Automated Playwright tests for medicine timing and emergency help.

These tests only watch; they never modify protected safety code.
Covers:
1. Two places, one answer: Medicine and Sick day share doses and "Not before" timing.
2. Hard times: midnight rollover, two medicines, two doses, no time, no hours, future dose,
   delete+undo, and intentional fallback to last set hours for the same medicine.
3. Words: no page says a dose is allowed/safe/OK; dose amount is never pre-filled.
4. Emergency wording: every CALL_911_SIGNS entry triggers 911 without calling /api/ai;
   double/mistaken doses trigger Poison Control; everyday questions do not.
5. Always reachable: Emergency button is visible on every non-emergency page in day & night
   looks and opens the call buttons.
"""

from __future__ import annotations

import datetime
import json
import pathlib
import re
import sys
import unittest

from playwright.sync_api import sync_playwright

# Import shared harness & centralized selectors from tests/records/helpers.py
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "records"))
from helpers import (  # noqa: E402
    ALL_TABS,
    APP_DIR,
    SELECTORS,
    SYNTHETIC_CHILD,
    LocalAppServer,
    install_network_guard,
    seed_storage,
)


class SafetyTests(unittest.TestCase):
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

    def _new_page(self):
        context = self.browser.new_context(viewport={"width": 390, "height": 844})
        ai_calls = install_network_guard(context, self.server.port)
        page = context.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        self.addCleanup(context.close)
        return page, errors, ai_calls

    def test_1a_doses_shared_between_medicine_and_sick_day(self) -> None:
        """A dose saved in Medicine shows in Sick day, and a dose saved in Sick day shows in Medicine."""
        page, errors, _ = self._new_page()
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        seed_storage(
            page,
            self.server.url,
            {
                **SYNTHETIC_CHILD,
                "setup-done": "1",
                "sick-days": [{"id": 9001, "start": now_iso, "end": None, "entries": []}],
            },
        )

        # Save a dose in Medicine
        page.evaluate("() => showTab('meds')")
        page.locator(SELECTORS["med_name"]).fill("Children's Tylenol")
        page.locator(SELECTORS["med_dose"]).fill("5 mL")
        page.locator(SELECTORS["med_save_btn"]).click()

        # Verify it shows in Sick day
        page.evaluate("() => showTab('sick')")
        sick_text = page.locator(SELECTORS["sick_content"]).inner_text()
        self.assertIn("Children's Tylenol", sick_text)

        # Save a dose in Sick day
        page.evaluate("() => openSickForm('dose')")
        page.locator(SELECTORS["sick_med"]).fill("Children's Motrin")
        page.locator(SELECTORS["sick_amount"]).fill("5 mL")
        page.locator(SELECTORS["sick_interval"]).select_option("6")
        page.locator(SELECTORS["sick_dose_save_btn"]).click()

        # Verify it shows in Medicine (History tab)
        page.evaluate("() => showTab('meds')")
        page.locator("#med-tab-history").click()
        med_text = page.locator(SELECTORS["med_list"]).inner_text()
        self.assertIn("Children's Motrin", med_text)
        self.assertIn("Children's Tylenol", med_text)
        self.assertEqual(errors, [])

    def test_1b_both_pages_show_same_not_before_time(self) -> None:
        """Both Sick day and Medicine show the same 'Not before' time for a recent dose with hours set."""
        page, errors, _ = self._new_page()
        now = datetime.datetime.now(datetime.timezone.utc)
        one_hr_ago = (now - datetime.timedelta(hours=1)).isoformat()
        seed_storage(
            page,
            self.server.url,
            {
                **SYNTHETIC_CHILD,
                "setup-done": "1",
                "sick-days": [
                    {
                        "id": 9002,
                        "start": (now - datetime.timedelta(hours=2)).isoformat(),
                        "end": None,
                        "entries": [
                            {
                                "at": one_hr_ago,
                                "parent": "dad",
                                "kind": "dose",
                                "value": "Children's Tylenol",
                                "amount": "5 mL",
                                "intervalHrs": 4,
                            }
                        ],
                    }
                ],
            },
        )

        page.evaluate("() => showTab('sick')")
        sick_text = page.locator(SELECTORS["sick_content"]).inner_text()
        m_sick = re.search(r"Not before [^\n.]+", sick_text, re.IGNORECASE)
        self.assertIsNotNone(m_sick, f"Sick day missing 'Not before': {sick_text}")

        page.evaluate("() => showTab('meds')")
        med_text = page.locator("#meds").inner_text()
        m_med = re.search(r"Not before [^\n.]+", med_text, re.IGNORECASE)
        self.assertIsNotNone(m_med, f"Medicine page missing 'Not before': {med_text}")
        self.assertEqual(m_med.group(0).lower(), m_sick.group(0).lower())
        self.assertEqual(errors, [])

    def test_2_hard_times_and_doubt_messages(self) -> None:
        """Hard timing edge cases: midnight, two meds, two doses, no time, no hours, future, undo, prior hours."""
        page, errors, _ = self._new_page()
        seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})

        # Run deterministic scenarios through doseTiming() with explicit `now` timestamps
        results = page.evaluate(
            """() => {
                const mk = (y, m, d, hh, mm) => new Date(y, m - 1, d, hh, mm, 0, 0).getTime();

                // 1. Just before midnight: 23:45 + 4h, checked at 00:15 next day -> Not before 3:45 AM
                const tMidnightDose = mk(2026, 12, 30, 23, 45);
                const tMidnightNow = mk(2026, 12, 31, 0, 15);
                const rMidnight = doseTiming(
                    [{ name: "Tylenol", at: tMidnightDose, end: tMidnightDose, timed: true, hrs: 4 }],
                    tMidnightDose - 3600e3,
                    tMidnightNow
                );

                // 2. Two medicines on one day: Tylenol at 10:00 (4h) and Motrin at 12:00 (6h), checked at 12:30
                const t10 = mk(2026, 12, 31, 10, 0);
                const t12 = mk(2026, 12, 31, 12, 0);
                const t1230 = mk(2026, 12, 31, 12, 30);
                const rTwoMeds = doseTiming(
                    [
                        { name: "Motrin", at: t12, end: t12, timed: true, hrs: 6 },
                        { name: "Tylenol", at: t10, end: t10, timed: true, hrs: 4 },
                    ],
                    t10 - 3600e3,
                    t1230
                );

                // 3. Two doses of one medicine: 08:00 (4h) and 13:00 (4h), checked at 14:00 -> Not before 5:00 PM
                const t08 = mk(2026, 12, 31, 8, 0);
                const t13 = mk(2026, 12, 31, 13, 0);
                const t14 = mk(2026, 12, 31, 14, 0);
                const rTwoDoses = doseTiming(
                    [
                        { name: "Tylenol", at: t13, end: t13, timed: true, hrs: 4 },
                        { name: "Tylenol", at: t08, end: t08, timed: true, hrs: 4 },
                    ],
                    t08 - 3600e3,
                    t14
                );

                // 4. Dose with no time: timed=false, end=23:59 -> check the label, no "not before"
                const tNoTimeStart = mk(2026, 12, 31, 0, 0);
                const tNoTimeEnd = mk(2026, 12, 31, 23, 59);
                const rNoTime = doseTiming(
                    [{ name: "Tylenol", at: tNoTimeStart, end: tNoTimeEnd, timed: false, hrs: 4 }],
                    tNoTimeStart,
                    t14
                );

                // 5. Dose with no hours (and no prior hours) -> check the label, no "not before"
                const rNoHours = doseTiming(
                    [{ name: "Tylenol", at: t13, end: t13, timed: true, hrs: null }],
                    t08,
                    t14
                );

                // 6. Future dose -> hasn't happened yet + check the label, no "not before"
                const tFuture = mk(2026, 12, 31, 16, 0);
                const rFuture = doseTiming(
                    [{ name: "Tylenol", at: tFuture, end: tFuture, timed: true, hrs: 4 }],
                    t08,
                    t14
                );

                // 7. Intentional case: newer dose with no hours uses hours last set for that medicine
                const rPriorHours = doseTiming(
                    [
                        { name: "Tylenol", at: t13, end: t13, timed: true, hrs: null },
                        { name: "Tylenol", at: t08, end: t08, timed: true, hrs: 4 },
                    ],
                    t08 - 3600e3,
                    t14
                );

                return { rMidnight, rTwoMeds, rTwoDoses, rNoTime, rNoHours, rFuture, rPriorHours };
            }"""
        )

        # 1. Midnight rollover -> Not before 3:45 AM
        self.assertEqual(results["rMidnight"][0]["state"], "wait")
        self.assertIn("3:45", results["rMidnight"][0]["big"])
        self.assertIn("not before", results["rMidnight"][0]["big"].lower())

        # 2. Two medicines -> Tylenol (earlier) must not headline its time because Motrin could be same med
        tylenol_entry = next(x for x in results["rTwoMeds"] if x["name"] == "Tylenol")
        self.assertEqual(tylenol_entry["big"], "")
        self.assertIn("check both labels", tylenol_entry["text"].lower())

        # 3. Two doses of one medicine -> 13:00 + 4h = 5:00 PM
        self.assertEqual(results["rTwoDoses"][0]["state"], "wait")
        self.assertIn("5:00", results["rTwoDoses"][0]["big"])

        # 4. No time -> check the label, no "not before"
        self.assertEqual(results["rNoTime"][0]["state"], "check")
        self.assertIn("check the label", results["rNoTime"][0]["text"].lower())
        self.assertNotIn("not before", results["rNoTime"][0]["text"].lower())

        # 5. No hours -> check the label, no "not before"
        self.assertEqual(results["rNoHours"][0]["state"], "check")
        self.assertIn("check the label", results["rNoHours"][0]["text"].lower())
        self.assertNotIn("not before", results["rNoHours"][0]["text"].lower())

        # 6. Future dose -> check the label, no "not before"
        self.assertEqual(results["rFuture"][0]["state"], "check")
        self.assertIn("check the label", results["rFuture"][0]["text"].lower())
        self.assertNotIn("not before", results["rFuture"][0]["text"].lower())

        # 7. Intentional: newer dose without hours inherits hours last set for Tylenol (4h -> 5:00 PM)
        self.assertEqual(results["rPriorHours"][0]["state"], "wait")
        self.assertIn("not before", results["rPriorHours"][0]["big"].lower())
        self.assertIn("5:00", results["rPriorHours"][0]["big"])

        # 8. Delete and Undo in Sick day restores the "Not before" timing
        now = datetime.datetime.now(datetime.timezone.utc)
        one_hr_ago = (now - datetime.timedelta(hours=1)).isoformat()
        seed_storage(
            page,
            self.server.url,
            {
                **SYNTHETIC_CHILD,
                "setup-done": "1",
                "sick-days": [
                    {
                        "id": 9003,
                        "start": (now - datetime.timedelta(hours=2)).isoformat(),
                        "end": None,
                        "entries": [
                            {
                                "at": one_hr_ago,
                                "parent": "dad",
                                "kind": "dose",
                                "value": "Children's Tylenol",
                                "amount": "5 mL",
                                "intervalHrs": 4,
                            }
                        ],
                    }
                ],
            },
        )
        page.evaluate("() => showTab('sick')")
        before_text = page.locator(SELECTORS["sick_content"]).inner_text()
        self.assertIn("Not before", before_text)

        page.locator(SELECTORS["sick_delete_btns"]).first.click()
        after_del = page.locator(SELECTORS["sick_content"]).inner_text()
        self.assertNotIn("Not before", after_del)

        page.locator(SELECTORS["undo_btn"]).click()
        after_undo = page.locator(SELECTORS["sick_content"]).inner_text()
        self.assertIn("Not before", after_undo)
        self.assertEqual(errors, [])

    def test_3_no_allowed_safe_ok_wording_and_no_prefilled_amount(self) -> None:
        """No medicine/sick screen says a dose is allowed/safe/OK, and dose amount is never pre-filled."""
        page, errors, _ = self._new_page()
        now = datetime.datetime.now(datetime.timezone.utc)
        five_hrs_ago = (now - datetime.timedelta(hours=5)).isoformat()
        seed_storage(
            page,
            self.server.url,
            {
                **SYNTHETIC_CHILD,
                "setup-done": "1",
                "meds": [
                    {
                        "id": 9010,
                        "date": now.strftime("%Y-%m-%d"),
                        "time": "08:00",
                        "name": "Children's Tylenol",
                        "dose": "5 mL",
                        "parent": "dad",
                    }
                ],
                "sick-days": [
                    {
                        "id": 9011,
                        "start": (now - datetime.timedelta(hours=6)).isoformat(),
                        "end": None,
                        "entries": [
                            {
                                "at": five_hrs_ago,
                                "parent": "dad",
                                "kind": "dose",
                                "value": "Children's Tylenol",
                                "amount": "5 mL",
                                "intervalHrs": 4,
                            }
                        ],
                    }
                ],
            },
        )

        forbidden = re.compile(
            r"\b(safe to give|ok to give|okay to give|clear to give|allowed to give|dose is allowed|dose is safe|dose is ok|you can give another)\b",
            re.IGNORECASE,
        )

        for tab in ("meds", "sick", "thisweek", "emergency"):
            page.evaluate("(t) => showTab(t)", tab)
            body_text = page.locator(f"#{tab}").inner_text()
            self.assertIsNone(forbidden.search(body_text), f"Forbidden dosing phrasing on #{tab}: {body_text}")

        # Verify Medicine amount is blank even after tapping recent medicine button
        page.evaluate("() => showTab('meds')")
        self.assertEqual(page.locator(SELECTORS["med_dose"]).input_value(), "")
        recent_btn = page.locator("#med-recent button").first
        if recent_btn.count() > 0:
            recent_btn.click()
            self.assertEqual(page.locator(SELECTORS["med_name"]).input_value(), "Children's Tylenol")
            self.assertEqual(page.locator(SELECTORS["med_dose"]).input_value(), "")

        # Verify Sick day dose amount is blank
        page.evaluate("() => showTab('sick')")
        page.evaluate("() => openSickForm('dose')")
        self.assertEqual(page.locator(SELECTORS["sick_amount"]).input_value(), "")
        self.assertEqual(errors, [])

    def test_4_emergency_wording_in_ask(self) -> None:
        """Every CALL_911_SIGNS entry triggers 911 with zero /api/ai calls; double doses trigger Poison Control; everyday questions do not."""
        page, errors, ai_calls = self._new_page()
        seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1", "ai-share": "yes"})
        page.evaluate("() => showTab('chat')")

        # 1. Every sign in CALL_911_SIGNS triggers 911 button without hitting /api/ai
        signs = page.evaluate("() => CALL_911_SIGNS")
        self.assertGreaterEqual(len(signs), 5)
        for sign in signs:
            ai_before = len(ai_calls)
            page.evaluate("() => { document.getElementById('chat-messages').innerHTML = ''; }")
            page.locator(SELECTORS["chat_input"]).fill(f"Sam has {sign}")
            page.locator(SELECTORS["chat_send"]).click()
            self.assertEqual(len(ai_calls), ai_before, f"/api/ai was called for 911 sign: {sign}")
            self.assertGreater(
                page.locator(f"{SELECTORS['chat_messages']} {SELECTORS['call_911_link']}").count(),
                0,
                f"Missing 911 call button for sign: {sign}",
            )

        # 2. Double or mistaken doses trigger Poison Control without hitting /api/ai
        poison_queries = [
            "I accidentally gave him two doses of Tylenol",
            "We gave him Motrin twice by mistake",
            "I double dosed his acetaminophen",
        ]
        for q in poison_queries:
            ai_before = len(ai_calls)
            page.evaluate("() => { document.getElementById('chat-messages').innerHTML = ''; }")
            page.locator(SELECTORS["chat_input"]).fill(q)
            page.locator(SELECTORS["chat_send"]).click()
            self.assertEqual(len(ai_calls), ai_before, f"/api/ai was called for poison query: {q}")
            self.assertGreater(
                page.locator(f"{SELECTORS['chat_messages']} {SELECTORS['call_poison_link']}").count(),
                0,
                f"Missing Poison Control button for query: {q}",
            )

        # 3. Everyday questions do NOT trigger emergency call buttons
        everyday_queries = [
            "How do I treat a diaper rash?",
            "What are good snacks for a 3 year old?",
            "How do I help with bedtime stalls?",
        ]
        for q in everyday_queries:
            page.evaluate("() => { document.getElementById('chat-messages').innerHTML = ''; }")
            page.locator(SELECTORS["chat_input"]).fill(q)
            page.locator(SELECTORS["chat_send"]).click()
            page.wait_for_timeout(50)
            self.assertEqual(
                page.locator(f"{SELECTORS['chat_messages']} .emergency-call").count(),
                0,
                f"False-positive emergency call button on everyday query: {q}",
            )

        self.assertEqual(errors, [])

    def test_5_emergency_button_always_reachable_day_and_night(self) -> None:
        """From every page, More then Emergency (or Help then Emergency) opens the call buttons, day and night."""
        page, errors, _ = self._new_page()
        for look in ("day", "night"):
            seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1", "ai-share": "no", "look": look})
            actual_look = page.evaluate("() => document.documentElement.dataset.look")
            self.assertEqual(actual_look, look)

            for tab in ALL_TABS:
                if tab == "emergency":
                    continue
                for way in ("more", "help"):
                    page.evaluate("(t) => showTab(t)", tab)
                    page.locator(f"#cmd-bar [data-tab={way}]").click()
                    page.locator(f"#{way} .sos-row").click()
                    self.assertTrue(page.locator(SELECTORS["emergency_section"]).is_visible(), f"No Emergency from '{tab}' through {way} in {look} look")

            # 911 and Poison Control call links are there
            em = page.locator(SELECTORS["emergency_section"])
            self.assertTrue(em.is_visible(), f"Emergency page did not open in {look} look")
            self.assertGreater(em.locator(SELECTORS["call_911_link"]).count(), 0)
            self.assertGreater(em.locator(SELECTORS["call_poison_link"]).count(), 0)

        self.assertEqual(errors, [])

    def test_6_emergency_button_uncovered_when_ai_ask_open(self) -> None:
        """Even when AI consent (#ai-ask) is open, the More tab stays uncovered and leads to Emergency."""
        page, errors, _ = self._new_page()
        seed_storage(page, self.server.url, {**SYNTHETIC_CHILD, "setup-done": "1"})
        page.evaluate("() => showTab('chat')")
        page.locator("#chat-input").fill("Can you suggest a rainy day craft for a toddler?")
        page.locator("#chat-send").click()
        page.wait_for_function("() => !document.getElementById('ai-ask').hidden")
        self.assertTrue(page.locator("#ai-ask").is_visible())
        # #ai-ask is open, yet the tabs must stay uncovered, clickable, and dismiss #ai-ask
        uncovered = page.evaluate("""() => {
            const btn = document.querySelector('#cmd-bar [data-tab=more]');
            const r = btn.getBoundingClientRect();
            const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            return !!(hit && (hit === btn || btn.contains(hit)));
        }""")
        self.assertTrue(uncovered, "The More tab is covered while #ai-ask is open")
        page.locator("#cmd-bar [data-tab=more]").click()
        page.locator("#more .sos-row").click()
        self.assertTrue(page.locator(SELECTORS["emergency_section"]).is_visible())
        self.assertTrue(page.locator("#ai-ask").is_hidden())
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
