import base64
from email.mime.text import MIMEText
from email.utils import formataddr
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
from digest.config import FROM_EMAIL, TO_EMAIL

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

def _get_service():
    creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    return build("gmail", "v1", credentials=creds)

def send_email(subject: str, html_body: str):
    """Send an HTML email using the Gmail API with authenticated headers."""
    service = _get_service()

    message = MIMEText(html_body, "html", "utf-8")
    message["to"] = TO_EMAIL

    # ✅ Use the actual Gmail address from token.json to ensure DKIM PASS
    # If FROM_EMAIL includes a display name, format it safely:
    message["from"] = formataddr(("Malayalam News Digest", TO_EMAIL))

    message["subject"] = subject

    raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
    service.users().messages().send(userId="me", body={"raw": raw}).execute()
    print(f"📧 Email sent to {TO_EMAIL}")

