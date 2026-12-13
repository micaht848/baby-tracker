import sys
import unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import weekly_email as we  # noqa: E402


class WeeklyEmailTests(unittest.TestCase):
    def test_nudges_file_has_26_complete_nudges(self):
        nudges = we.load_nudges()
        self.assertEqual(len(nudges), 26)
        for n in nudges:
            for key in ("title", "know", "do", "ask"):
                self.assertTrue(n[key].strip(), f"{n.get('title')} is missing {key}")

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
