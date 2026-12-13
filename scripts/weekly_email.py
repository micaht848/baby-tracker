"""Send dad the coming week's Dad Tracker nudge by email.

Runs on Sunday evening (see .github/workflows/weekly-email.yml). It picks the
same nudge the app will show on Monday, using the same rule as the app: the
first nudge on the week dad first opened the app, then one more each week,
looping after the last.

Settings come from environment variables:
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


def load_nudges(path: Path = NUDGES_FILE) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)["nudges"]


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


def build_email(nudge: dict, week: date, index: int, count: int, app_url: str = "") -> EmailMessage:
    msg = EmailMessage()
    msg["Subject"] = f"This week with Malachi: {nudge['title']}"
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
        f"ASK MALACHI: {nudge['ask']}",
        "",
    ]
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

    nudges = load_nudges()
    week = upcoming_monday(datetime.now(TIMEZONE))
    index = nudge_index(start_week, week, len(nudges))
    msg = build_email(nudges[index], week, index, len(nudges), os.environ.get("APP_URL", ""))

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
    print(f"Sent nudge {index + 1}: {nudges[index]['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
