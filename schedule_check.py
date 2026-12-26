"""Decide whether today's scheduled run should send, using New Zealand dates.

GitHub runs both workflows every day; this script tells each run whether
today is a sending day:

    python schedule_check.py newsletter   # last day of the month
    python schedule_check.py reminder     # 7, 5, 3 and 1 days before that
"""

import calendar
import os
import sys
from datetime import date, datetime

import pytz

TIMEZONE = "Pacific/Auckland"
REMINDER_DAYS_LEFT = (7, 5, 3, 1)


def today():
    return datetime.now(pytz.timezone(TIMEZONE)).date()


def last_day_of_month(day):
    return date(day.year, day.month, calendar.monthrange(day.year, day.month)[1])


def last_day_of_next_month(day):
    year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
    return last_day_of_month(date(year, month, 1))


def days_left_in_month(day):
    return (last_day_of_month(day) - day).days


def should_send(kind, day):
    if kind == "newsletter":
        return days_left_in_month(day) == 0
    if kind == "reminder":
        return days_left_in_month(day) in REMINDER_DAYS_LEFT
    raise ValueError(f"Unknown email kind: {kind}")


def main():
    kind = sys.argv[1]
    day = today()
    send = should_send(kind, day)
    print(f"{day} in New Zealand, {days_left_in_month(day)} days left in the month: "
          + (f"sending the {kind}." if send else f"no {kind} today."))
    output = os.getenv("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf8") as f:
            f.write(f"send={'true' if send else 'false'}\n")


if __name__ == "__main__":
    main()
