import sys
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import weekly_email as we  # noqa: E402

BIRTH = date(2024, 3, 10)  # made up for these tests


class WeeklyEmailTests(unittest.TestCase):
    def test_every_age_has_complete_nudges(self):
        nudges = we.load_nudges()
        for age, least in ((0, 8), (1, 8), (2, 12), (3, 12), (4, 12), (5, 12)):
            self.assertGreaterEqual(len([n for n in nudges if n["age"] == age]), least, f"age {age}")
        for n in nudges:
            for key in ("title", "know", "do", "ask"):
                self.assertTrue(n[key].strip(), f"{n.get('title')} is missing {key}")
        titles = [n["title"] for n in nudges]
        self.assertEqual(len(titles), len(set(titles)), "titles repeat")

    def test_age_turns_over_on_his_birthday(self):
        self.assertEqual(we.age_on(date(2027, 3, 9), BIRTH), 2)
        self.assertEqual(we.age_on(date(2027, 3, 10), BIRTH), 3)
        self.assertEqual(we.age_on(date(2031, 1, 1), BIRTH), 5)  # 6, but nudges stop at 5
        self.assertEqual(we.age_on(date(2024, 9, 1), BIRTH), 0)

    def test_without_a_birthday_it_uses_age_two(self):
        self.assertEqual(we.age_on(date(2030, 1, 1), None), 2)

    def test_age_two_order_is_unchanged(self):
        nudges = we.load_nudges()
        start = date(2026, 12, 7)
        index, pos, count = we.pick_nudge(nudges, start, date(2026, 12, 14), BIRTH)
        self.assertEqual((index, pos, count), (1, 1, 28))

    def test_age_three_gets_age_three_nudges(self):
        nudges = we.load_nudges()
        index, pos, count = we.pick_nudge(nudges, date(2026, 12, 7), date(2027, 6, 21), BIRTH)
        self.assertEqual(nudges[index]["age"], 3)
        self.assertEqual(count, len([n for n in nudges if n["age"] == 3]))

    def test_email_has_a_memory_question(self):
        n = we.load_nudges()[0]
        q = we.load_memory_questions()[0]
        body = we.build_email(n, date(2026, 12, 14), 0, 26, "https://example.netlify.app", q).get_content()
        self.assertIn("ONE TO REMEMBER: " + q, body)

    def test_first_week_is_nudge_one(self):
        start = date(2026, 12, 7)
        self.assertEqual(we.nudge_index(start, date(2026, 12, 7), 26), 0)
        self.assertEqual(we.nudge_index(start, date(2026, 12, 13), 26), 0)  # Sunday, same week

    def test_moves_one_per_week_and_loops(self):
        start = date(2026, 12, 7)
        self.assertEqual(we.nudge_index(start, date(2026, 12, 14), 26), 1)
        self.assertEqual(we.nudge_index(start, date(2027, 6, 7), 26), 0)  # 26 weeks later

    def test_sunday_email_is_about_tomorrow(self):
        sunday = datetime(2026, 12, 13, 18, 0, tzinfo=we.TIMEZONE)
        self.assertEqual(we.upcoming_monday(sunday), date(2026, 12, 14))
        wednesday = datetime(2026, 12, 16, 9, 0, tzinfo=we.TIMEZONE)
        self.assertEqual(we.upcoming_monday(wednesday), date(2026, 12, 14))

    def test_email_contains_the_nudge(self):
        n = we.load_nudges()[0]
        msg = we.build_email(n, date(2026, 12, 14), 0, 26, "https://example.netlify.app")
        body = msg.get_content()
        self.assertIn(n["title"], msg["Subject"])
        self.assertIn(n["do"], body)
        self.assertIn("Week of Dec 14", body)
        self.assertIn("https://example.netlify.app", body)


if __name__ == "__main__":
    unittest.main()
