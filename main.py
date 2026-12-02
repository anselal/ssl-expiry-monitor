from datetime import datetime, timezone
import json
import os
import smtplib
import socket
import ssl
import sys
import urllib.request
from email.message import EmailMessage

HOSTNAME = os.getenv("SSL_TARGET_HOST", "example.com")
PORT = int(os.getenv("SSL_TARGET_PORT", "443"))
WARNING_DAYS = int(os.getenv("SSL_WARNING_DAYS", "7"))

# Configure one or more notification channels via environment variables (or hardcode here):
# 1. ntfy (e.g. "https://ntfy.sh/example-com-9823" or your self-hosted ntfy URL)
NTFY_URL = os.getenv("NTFY_URL", "")

# 2. Discord or Slack Incoming Webhook URL
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")

# 3. SMTP Email
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")
EMAIL_TO = os.getenv("EMAIL_TO", "")


def send_ntfy(title: str, message: str, priority: str = "high") -> None:
    req = urllib.request.Request(
        NTFY_URL,
        data=message.encode("utf-8"),
        headers={
            "Title": title,
            "Priority": priority,
            "Tags": "warning,lock",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10):
        pass


def send_webhook(title: str, message: str) -> None:
    # Works with both Discord ("content") and Slack ("text") webhooks
    payload = json.dumps({
        "content": f"**{title}**\n{message}",
        "text": f"*{title}*\n{message}",
    }).encode("utf-8")
    req = urllib.request.Request(
        WEBHOOK_URL,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "ssl-monitor/1.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10):
        pass


def send_email(title: str, message: str) -> None:
    msg = EmailMessage()
    msg["Subject"] = title
    msg["From"] = SMTP_USER
    msg["To"] = EMAIL_TO
    msg.set_content(message)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
        server.starttls()
        if SMTP_USER and SMTP_PASS:
            server.login(SMTP_USER, SMTP_PASS)
        server.send_message(msg)


def send_alert(title: str, message: str) -> None:
    sent = False

    if NTFY_URL:
        send_ntfy(title, message)
        sent = True

    if WEBHOOK_URL:
        send_webhook(title, message)
        sent = True

    if SMTP_HOST and EMAIL_TO:
        send_email(title, message)
        sent = True

    if not sent:
        print(
            "[Warning] No alert channel configured. Set NTFY_URL, WEBHOOK_URL, or SMTP_* env vars.",
            file=sys.stderr,
        )


def check_ssl_expiry(hostname: str, port: int = 443) -> int:
    context = ssl.create_default_context()
    try:
        with socket.create_connection((hostname, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                if not cert or "notAfter" not in cert:
                    raise ValueError("No expiration date found in certificate.")

                expiry_ts = ssl.cert_time_to_seconds(cert["notAfter"])
                expiry_dt = datetime.fromtimestamp(expiry_ts, tz=timezone.utc)
                now = datetime.now(timezone.utc)
                days_left = (expiry_dt - now).days

                print(
                    f"[OK] {hostname}: expires on {expiry_dt.strftime('%Y-%m-%d %H:%M UTC')} "
                    f"({days_left} days left)"
                )

                if days_left <= WARNING_DAYS:
                    send_alert(
                        title=f"SSL Expiring Soon: {hostname}",
                        message=(
                            f"Certificate for {hostname} expires in {days_left} day(s) "
                            f"on {expiry_dt.strftime('%Y-%m-%d %H:%M UTC')}."
                        ),
                    )
                    return 1

                return 0

    except ssl.SSLCertVerificationError as err:
        msg = f"Certificate for {hostname} failed verification: {err.verify_message}"
        print(f"[ALERT] {msg}", file=sys.stderr)
        send_alert(title=f"SSL Expired/Invalid: {hostname}", message=msg)
        return 1

    except Exception as err:
        msg = f"Could not check SSL certificate for {hostname}: {err}"
        print(f"[ERROR] {msg}", file=sys.stderr)
        send_alert(title=f"SSL Check Failed: {hostname}", message=msg)
        return 1


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else HOSTNAME
    sys.exit(check_ssl_expiry(target, PORT))
