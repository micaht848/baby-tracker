"""Send dad the coming week's Dad Tracker nudge by email.

Runs on Sunday evening (see .github/workflows/weekly-email.yml). It picks the
same nudge the app will show on Monday, using the same rule as the app: the
nudges are grouped by the child's age (2 to 5); each week sends the next nudge
for his age that week, counting from the week dad first opened the app and
looping within that age. Each email also asks one memory question to write
down in Story.

Settings come from environment variables:
  BIRTH_DATE     his birthday, YYYY-MM-DD (optional; without it, age 2 nudges are sent)
  CHILD_NAME     his first name, for the subject line (optional)
  START_WEEK     Monday the app started on, YYYY-MM-DD (shown on the Dad page)
  TO_EMAIL       where to send it
  SMTP_HOST      for example smtp.gmail.com
  SMTP_PORT      for example 587
  SMTP_USER      the sending account
  SMTP_PASSWORD  for Gmail, an app password
  APP_URL        the live site, for the link in the email (optional)

Use --dry-run to print the email instead of sending it.
"""

import argparse
import json
import os
import smtplib
import sys
from datetime import date, datetime, timedelta
from email.message import EmailMessage
from pathlib import Path
from zoneinfo import ZoneInfo

NUDGES_FILE = Path(__file__).resolve().parent.parent / "nudges.json"
TIMEZONE = ZoneInfo("America/Chicago")


def load_file(path: Path = NUDGES_FILE) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_nudges(path: Path = NUDGES_FILE) -> list[dict]:
    return load_file(path)["nudges"]


def load_memory_questions(path: Path = NUDGES_FILE) -> list[str]:
    return load_file(path).get("memory_questions", [])


def age_on(d: date, birth: date | None) -> int:
    """His age in whole years on that day, kept between 2 and 5 (the ages nudges cover)."""
    if birth is None:
        return 2
    years = d.year - birth.year - ((d.month, d.day) < (birth.month, birth.day))
    return min(5, max(2, years))


def pick_nudge(nudges: list[dict], start_week: date, week: date, birth: date | None) -> tuple[int, int, int]:
    """Returns (index into nudges, position within his age's nudges, how many there are for that age)."""
    age = age_on(monday_of(week), birth)
    pool = [i for i, n in enumerate(nudges) if n.get("age", 2) == age] or list(range(len(nudges)))
    pos = nudge_index(start_week, week, len(pool))
    return pool[pos], pos, len(pool)


def monday_of(d: date) -> date:
    return d - timedelta(days=d.weekday())


def upcoming_monday(now: datetime) -> date:
    """The Monday of the week the email is about: tomorrow when sent on Sunday."""
    today = now.date()
    if today.weekday() == 6:  # Sunday
        return today + timedelta(days=1)
    return monday_of(today)


def nudge_index(start_week: date, week: date, count: int) -> int:
    weeks = (monday_of(week) - monday_of(start_week)).days // 7
    return weeks % count


def build_email(nudge: dict, week: date, index: int, count: int, app_url: str = "",
                memory_question: str = "", child_name: str = "") -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = f"This week with {child_name or 'your son'}: {nudge['title']}"
    week_label = f"{week:%b} {week.day}"
    lines = [
        f"Week of {week_label} · nudge {index + 1} of {count}",
        "",
        nudge["title"],
        "",
        f"KNOW: {nudge['know']}",
        "",
        f"DO (10 minutes): {nudge['do']}",
        "",
        f"ASK {child_name.upper() or 'HIM'}: {nudge['ask']}",
        "",
    ]
    if memory_question:
        lines += [f"ONE TO REMEMBER: {memory_question}",
                  "Write it down in Story" + (f": {app_url}" if app_url else " in the app."), ""]
    if app_url:
        lines += [f"When you've done it, tap Did it: {app_url}", ""]
    msg.set_content("\n".join(lines))
    return msg


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="print instead of sending")
    args = parser.parse_args(argv)

    start = os.environ.get("START_WEEK")
    if not start:
        print("START_WEEK is not set (find it on the app's Dad page).", file=sys.stderr)
        return 1
    start_week = date.fromisoformat(start)
    birth_text = os.environ.get("BIRTH_DATE", "").strip()
    birth = date.fromisoformat(birth_text) if birth_text else None
    if birth is None:
        print("BIRTH_DATE is not set, so using the age 2 nudges.", file=sys.stderr)

    nudges = load_nudges()
    questions = load_memory_questions()
    week = upcoming_monday(datetime.now(TIMEZONE))
    index, pos, count = pick_nudge(nudges, start_week, week, birth)
    question = questions[nudge_index(start_week, week, len(questions))] if questions else ""
    msg = build_email(nudges[index], week, pos, count, os.environ.get("APP_URL", ""), question,
                      os.environ.get("CHILD_NAME", "").strip())

    to = os.environ.get("TO_EMAIL", "")
    user = os.environ.get("SMTP_USER", "")
    msg["To"] = to
    msg["From"] = user

    if args.dry_run:
        print(msg)
        return 0

    missing = [k for k in ("TO_EMAIL", "SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD") if not os.environ.get(k)]
    if missing:
        print("Missing settings: " + ", ".join(missing), file=sys.stderr)
        return 1

    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587"))) as smtp:
        smtp.starttls()
        smtp.login(user, os.environ["SMTP_PASSWORD"])
        smtp.send_message(msg)
    print(f"Sent nudge {pos + 1} of {count}: {nudges[index]['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
