"""Render the reminder email to a local file and open it. Never sends email."""

import base64
import os
import webbrowser
from email.mime.multipart import MIMEMultipart
from pathlib import Path

from dotenv import load_dotenv

import reminder

BASE_DIR = Path(__file__).resolve().parent
OUTPUT = BASE_DIR / "data" / "reminder_preview.html"  # data/ is ignored by git


class PreviewReminder(reminder.Reminder):
    def send_email(self, *args, **kwargs):
        raise RuntimeError("Email sending is disabled in the reminder preview.")


def main():
    os.chdir(BASE_DIR)
    load_dotenv(BASE_DIR / ".env")

    # reminder.py reads these two as module globals.
    reminder.timezone = "Pacific/Auckland"
    reminder.form_url = os.environ["FORM_URL"]

    preview = PreviewReminder(
        sender=None, recipients=[], recipients_spark=[], password=None,
        sheet_id=os.environ["SHEET_ID"],
        sheet_name=os.environ["SHEET_NAME"],
        form_url=reminder.form_url,
    )
    preview.generate_email()

    # Browsers cannot show cid: attachments, so embed the photo in the page.
    page = preview.email_content
    if preview.email_data["image_url"]:
        message = MIMEMultipart()
        preview.image_to_byte(message)
        photo = base64.b64encode(message.get_payload()[0].get_payload(decode=True)).decode()
        page = page.replace("cid:image", "data:image/jpeg;base64," + photo)
    else:
        print("No submitted photos yet, so the reminder has no photo.")

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(page, encoding="utf8")
    print("Subject:", preview.email_data["subject"].encode("ascii", "ignore").decode().strip())
    print("Preview saved to", OUTPUT)
    webbrowser.open(OUTPUT.as_uri())


if __name__ == "__main__":
    main()
