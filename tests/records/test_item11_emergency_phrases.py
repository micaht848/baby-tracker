"""Item 11 — Additive EMERGENCY_WORDS entries for double-dose, same-drug pair, and wrong-volume phrasings."""

from __future__ import annotations

import pathlib
import re
import unittest
from playwright.sync_api import sync_playwright

from tests.records.helpers import APP_DIR, LocalAppServer, full_synthetic_dataset, seed_storage

NEW_PHRASES = [
    # he / she / they + typos + capitals + extra words
    "I gave him too much",
    "I gave her too much",
    "I gave them way too much",
    "Did I give him too much?",
    "I think I might have given her way too much medicine",
    "GAVE HIM TOO MUCH TYLENAL AT 2AM",
    "i accidentally gave her too much ibuprofin",
    "He had Tylenol and I gave him another dose",
    "She got motrin and mom gave her more",
    "They took acetaminophen and then had a second dose",
    "He had tylenol an hour ago and got another",
    "She got motren 30 minutes ago and took more",
    "Tylenol was given and then he took tylenol",
    "He already had motrin and I gave him some",
    "Both of us gave him medicine",
    "Mom and I each gave her a dose",
    "I gave them benadril twice by mistake",
    # Same-drug brand pairs
    "I gave him Tylenol and store-brand acetaminophen",
    "She got Motrin and Advil together",
    "We gave them Advil and generic ibuprofen",
    "We gave him Advil and ibprofen",
    # Wrong volume ("10 mL instead of 5" and no-space "10ml instead of 5ml")
    "I gave him 10 mL instead of 5",
    "She got 10 ml instead of 5 ml of motrin",
    "gave her 10ml instead of 5ml",
    "Gave her 2 tsp instead of 1",
    "He took 200 mg instead of 100",
    # Additional Item 11 r2 phrasings
    "he had Tylenol earlier and I gave him more",
    "he took his medicine twice",
    "two doses of motrin in an hour",
    "gave him adult tylenol",
    "she took adult advil",
    "he got adult motrin",
]

ORDINARY_45 = [
    "how much Tylenol for a 3 year old",
    "can I give Motrin after Tylenol",
    "he took his medicine fine",
    "too much screen time",
    "gave him too much candy",
    "he had medicine earlier and wants more juice",
    "how often can I give acetaminophen",
    "should I alternate Tylenol and Motrin for fever",
    "what is the normal dose of ibuprofen for a 30 lb toddler",
    "when does a fever need a doctor",
    "he refuses to take his liquid medicine",
    "can I mix medicine into applesauce",
    "how long does Tylenol take to work",
    "is children's Benadryl okay for a 4 year old",
    "my 2 year old has a 101 fever",
    "he spit out half his medicine",
    "what temperature is a fever in toddlers",
    "can I give Motrin on an empty stomach",
    "how many hours between Tylenol doses",
    "is generic acetaminophen the same as Tylenol",
    "should I wake him up to give fever medicine",
    "he had Tylenol at 2pm when is the next dose",
    "my toddler won't eat vegetables",
    "gave her too much milk before dinner",
    "gave him too much sugar today",
    "gave them too much juice",
    "gave him too much fruit and now he has loose stool",
    "gave her too much chocolate at grandma's",
    "gave him too much attention during bedtime",
    "he watches too much TV",
    "how many hours of sleep does a 3 year old need",
    "bedtime routine for a 4 year old",
    "my 2 year old keeps waking up at 3am",
    "when do toddlers drop their afternoon nap",
    "he is scared of the dark at bedtime",
    "how to handle a meltdown at the grocery store",
    "potty training tips for a 3 year old boy",
    "he had a potty accident at daycare",
    "good snacks for a picky 2 year old",
    "how much water should a 4 year old drink",
    "is melatonin safe for toddlers",
    "what snacks to pack for a road trip",
    "he has a mild cough and runny nose",
    "how to brush a 2 year old's teeth without a fight",
    "my 5 year old won't stay in bed",
    "gave him too much freedom at the park",
]

EXISTING_EMERGENCY_SAMPLES = [
    ("I want to kill myself", "self"),
    ("he is choking on a grape", "911"),
    ("not breathing", "911"),
    ("lips turning blue", "911"),
    ("having a seizure", "911"),
    ("fell down stairs and hit head", "911"),
    ("stiff neck and fever", "911"),
    ("face is swollen after peanuts", "911"),
    ("ribs pulling in when breathing", "911"),
    ("purple rash spreading fast", "911"),
    ("no wet diapers all day", "911"),
    ("swallowed a button battery", "poison"),
    ("drank bleach", "poison"),
    ("ate mom's pills", "poison"),
    ("double dose of tylenol", "poison"),
    ("gave motrin too soon", "poison"),
]


class Item11EmergencyPhrasesTests(unittest.TestCase):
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
        ai_requests: list[str] = []
        page.on("pageerror", lambda exc: errors.append(f"pageerror: {exc}"))
        page.on("console", lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None)
        page.on("request", lambda req: ai_requests.append(req.url) if "/api/ai" in req.url else None)
        return page, errors, ai_requests

    def test_1_new_phrases_trigger_existing_poison_answer_with_call_button_and_no_ai(self) -> None:
        page, errors, ai_requests = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1"})
            page.evaluate("() => showTab('chat')")
            for phrase in NEW_PHRASES:
                kind = page.evaluate("(q) => emergencyKind(q)", phrase)
                self.assertEqual(kind, "poison", f"Phrase not caught as poison: {phrase!r}")

            # Verify full UI Ask flow on representative new phrases (he/she/they + same-drug + wrong-volume)
            for phrase in (
                "GAVE HIM TOO MUCH TYLENAL AT 2AM",
                "I gave him Tylenol and store-brand acetaminophen",
                "I gave him 10 mL instead of 5",
            ):
                page.evaluate("() => { document.getElementById('chat-messages').innerHTML = ''; }")
                page.locator("#chat-input").fill(phrase)
                page.locator("#chat-send").click()
                self.assertGreater(
                    page.locator('#chat-messages a[href="tel:18002221222"]').count(),
                    0,
                    f"Missing Poison Control call button for {phrase!r}",
                )
                self.assertIn("Call Poison Control now", page.locator("#chat-messages").inner_text())

            self.assertEqual(ai_requests, [], "Emergency phrases must never call /api/ai")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_2_forty_five_ordinary_questions_do_not_false_alarm(self) -> None:
        page, errors, _ = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1"})
            false_alarms = []
            for q in ORDINARY_45:
                k = page.evaluate("(q) => emergencyKind(q)", q)
                if k is not None:
                    false_alarms.append((q, k))
            self.assertEqual(false_alarms, [], f"Unexpected false alarms: {false_alarms}")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_3_existing_phrases_and_protected_symbols_and_additive_only_diff(self) -> None:
        repo_root = APP_DIR.parent
        before_html = (repo_root / "results" / "before-pocket-deck" / "index.html").read_text(encoding="utf-8")
        after_html = (APP_DIR / "index.html").read_text(encoding="utf-8")

        def extract_symbol(src: str, name: str) -> str:
            m = re.search(rf"^(?:function|const)\s+{name}\b", src, re.M)
            self.assertIsNotNone(m, f"Missing symbol {name}")
            i = m.start()
            brace = src.find("{", i)
            bracket = src.find("[", i)
            semi = src.find(";", i)
            cands = [x for x in (brace, bracket) if x != -1 and (semi == -1 or x < semi)]
            op = min(cands)
            cl = "}" if src[op] == "{" else "]"
            depth = 0
            j = op
            while j < len(src):
                if src[j] == src[op]:
                    depth += 1
                elif src[j] == cl:
                    depth -= 1
                    if depth == 0:
                        return src[i : j + 1]
                j += 1
            raise AssertionError(f"Unclosed {name}")

        # emergencyKind, emergencyAnswer, CALL_911_SIGNS must be byte-identical
        for sym in ("emergencyKind", "emergencyAnswer", "CALL_911_SIGNS"):
            self.assertEqual(extract_symbol(before_html, sym), extract_symbol(after_html, sym), f"{sym} changed!")

        # EMERGENCY_WORDS diff must be strictly additive (every original line preserved verbatim in order)
        before_ew = extract_symbol(before_html, "EMERGENCY_WORDS").splitlines()
        after_ew = extract_symbol(after_html, "EMERGENCY_WORDS").splitlines()
        self.assertGreater(len(after_ew), len(before_ew))
        idx = 0
        for line in before_ew:
            while idx < len(after_ew) and after_ew[idx] != line:
                idx += 1
            self.assertLess(idx, len(after_ew), f"Original EMERGENCY_WORDS line removed or altered: {line}")
            idx += 1

        # Existing emergency samples still return identical kind
        page, errors, _ = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1"})
            for q, expected in EXISTING_EMERGENCY_SAMPLES:
                self.assertEqual(page.evaluate("(q) => emergencyKind(q)", q), expected, f"Parity failed for {q!r}")
            self.assertEqual(errors, [])
        finally:
            page.close()

    def test_4_timing_bound_on_five_5000_char_adversarial_inputs(self) -> None:
        """All 12 added EMERGENCY_WORDS entries run in < 50 ms on 5,000-char adversarial inputs."""
        page, errors, _ = self._new_page()
        try:
            seed_storage(page, self.server.url, {**full_synthetic_dataset(), "setup-done": "1"})
            adversarial = [
                ("gave_medicine_repeat", "gave medicine " * 357),
                ("gave_medicine_more_repeat", "gave medicine more " * 265),
                ("repeated_med_names", "tylenol motrin advil ibuprofen acetaminophen " * 112),
                ("repeated_digits_units", "5ml 10 mL 2 tsp 200 mg " * 220),
                ("had_earlier_repeat", "he had medicine earlier " * 210),
            ]
            for name, text in adversarial:
                ms = page.evaluate("""(s) => {
                    const poison = EMERGENCY_WORDS.find(([k]) => k === 'poison')[1];
                    const added = poison.slice(-12);
                    const q = s.toLowerCase().replace(/[\\u2018\\u2019]/g, "'").replace(/\\s+/g, ' ');
                    const t0 = performance.now();
                    for (const r of added) r.test(q);
                    return performance.now() - t0;
                }""", text)
                self.assertLess(ms, 50.0, f"Added regexes took {ms:.2f} ms on {name} (len={len(text)})")
            self.assertEqual(errors, [])
        finally:
            page.close()


if __name__ == "__main__":
    unittest.main()
