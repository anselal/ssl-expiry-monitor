# SSL Certificate Expiry Monitor

A lightweight, zero-dependency Python CLI tool designed for headless servers and cron jobs. It checks the TLS/SSL certificate expiration date of a target domain and dispatches alerts if the certificate is expiring soon, already expired, or fails verification.

## Features

- **Zero External Dependencies:** Built entirely with the Python standard library (`ssl`, `socket`, `urllib`, `smtplib`).
- **Multiple Alert Channels:** Supports push notifications via **ntfy**, **Discord/Slack** incoming webhooks, and **SMTP** email.
- **Automation-Friendly:** Configured via environment variables and returns standard exit codes (`0` when healthy, `1` when expiring or invalid) for easy integration with `cron`, `systemd`, or CI/CD pipelines.

## Requirements

- **Python 3.9+** (tested on Python 3.13)
- Network access to the target host on port `443` (or custom port)
- At least one configured notification channel (ntfy, Webhook, or SMTP)

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/anselal/ssl-expiry-monitor.git
   cd ssl-expiry-monitor
   ```

2. **(Optional) Create a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
   *(No `pip install` step is required since the script only uses standard library modules.)*

## Configuration

Configure the script using environment variables:

| Variable | Required | Default | Description |
| :--- | :--- | :--- | :--- |
| `SSL_TARGET_HOST` | No | `example.com` | Domain name to inspect (can also be passed as the first CLI argument). |
| `SSL_TARGET_PORT` | No | `443` | TLS port to connect to. |
| `SSL_WARNING_DAYS` | No | `7` | Trigger an alert when remaining validity is less than or equal to this many days. |
| `NTFY_URL` | Optional* | `""` | Full [ntfy](https://ntfy.sh) topic URL (e.g., `https://ntfy.sh/your-secret-topic`). |
| `WEBHOOK_URL` | Optional* | `""` | Discord or Slack Incoming Webhook URL. |
| `SMTP_HOST` | Optional* | `""` | SMTP server hostname (e.g., `smtp.gmail.com`). |
| `SMTP_PORT` | No | `587` | SMTP server port (uses STARTTLS). |
| `SMTP_USER` | No | `""` | SMTP authentication username / sender address. |
| `SMTP_PASS` | No | `""` | SMTP authentication password or app password. |
| `EMAIL_TO` | Optional* | `""` | Recipient email address (required if using `SMTP_HOST`). |

*\*Configure at least one alert channel (`NTFY_URL`, `WEBHOOK_URL`, or `SMTP_HOST` + `EMAIL_TO`) to receive notifications.*

## Usage

### Run Manually

Check the default domain configured in the script:
```bash
NTFY_URL="https://ntfy.sh/your-secret-topic" python3 main.py
```

Check a specific domain via CLI argument:
```bash
NTFY_URL="https://ntfy.sh/your-secret-topic" python3 main.py example.com
```

### Automate with Cron

To run a daily check at 09:00 AM on a Linux server, open your crontab (`crontab -e`) and add:

```cron
0 9 * * * NTFY_URL="https://ntfy.sh/your-secret-topic" /usr/bin/python3 /path/to/ssl-expiry-monitor/main.py >> /path/to/ssl-expiry-monitor/ssl_check.log 2>&1
```

## Exit Codes

- `0` — Certificate is valid and expires outside the `SSL_WARNING_DAYS` threshold.
- `1` — Certificate expires within `SSL_WARNING_DAYS`, is already expired/invalid, or the connection failed.

## License

MIT
