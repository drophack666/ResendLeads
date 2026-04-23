#!/usr/bin/env python3
"""
ResendLeads - Email Campaign Sender
Sends personalized email campaigns to scraped leads using Resend API.
Configure your template and credentials in config.json.
"""

import json
import time
import random
import sys
import logging
from pathlib import Path
from datetime import datetime

import resend

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("mailer.log", encoding="utf-8"),
        logging.StreamHandler(
            stream=open(sys.stdout.fileno(), mode="w", encoding="utf-8", closefd=False)
        )
    ]
)
log = logging.getLogger(__name__)

BASE_DIR    = Path(__file__).parent
DATA_DIR    = BASE_DIR / "data"
CONFIG_FILE = BASE_DIR / "config.json"
SENT_FILE   = DATA_DIR / "emails_sent.json"
STATUS_FILE = DATA_DIR / "mail_status.json"
TEMPLATE_FILE = BASE_DIR / "templates" / "email_template.html"


def load_config():
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)

def load_leads():
    p = DATA_DIR / "leads.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []

def load_sent() -> set:
    if SENT_FILE.exists():
        return set(json.loads(SENT_FILE.read_text(encoding="utf-8")))
    return set()

def save_sent(sent: set):
    DATA_DIR.mkdir(exist_ok=True)
    SENT_FILE.write_text(json.dumps(sorted(sent), indent=2), encoding="utf-8")

def save_status(data: dict):
    DATA_DIR.mkdir(exist_ok=True)
    STATUS_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def render_template(lead: dict) -> str:
    """Load HTML template and replace {{variable}} placeholders."""
    if TEMPLATE_FILE.exists():
        html = TEMPLATE_FILE.read_text(encoding="utf-8")
    else:
        # Fallback: minimal generic template
        html = """<!DOCTYPE html>
<html><head><meta charset="UTF-8"/></head>
<body style="font-family:Arial,sans-serif;background:#0f1117;color:#e2e8f0;padding:32px;">
  <h2>Hi {{first_name}},</h2>
  <p>{{message}}</p>
  <p style="color:#64748b;font-size:12px;">You received this because your profile appeared on Instagram.</p>
</body></html>"""

    name       = lead.get("full_name") or lead.get("username", "")
    first_name = name.split()[0].title() if name else "there"
    username   = lead.get("username", "")
    email      = lead.get("email", "")
    phone      = lead.get("phone", "")
    website    = lead.get("website", "")
    followers  = str(lead.get("followers", ""))
    bio        = lead.get("bio", "")

    html = html.replace("{{name}}", name)
    html = html.replace("{{first_name}}", first_name)
    html = html.replace("{{username}}", username)
    html = html.replace("{{email}}", email)
    html = html.replace("{{phone}}", phone)
    html = html.replace("{{website}}", website)
    html = html.replace("{{followers}}", followers)
    html = html.replace("{{bio}}", bio)
    return html


def send_campaign(limit: int = None):
    config    = load_config()
    cfg_email = config.get("email", {})
    delay     = cfg_email.get("delay_between_emails", [3, 6])

    resend.api_key = cfg_email["resend_api_key"]

    leads   = load_leads()
    sent    = load_sent()
    targets = [l for l in leads if l.get("email") and l["email"] not in sent]

    if limit:
        targets = targets[:limit]

    log.info(f"Pending leads with email: {len(targets)}")

    save_status({
        "running": True, "started_at": datetime.now().isoformat(),
        "total_targets": len(targets), "sent": 0, "failed": 0, "error": None
    })

    sent_count   = 0
    failed_count = 0

    for i, lead in enumerate(targets):
        email_to = lead["email"]
        log.info(f"[{i+1}/{len(targets)}] Sending to {email_to} (@{lead['username']})...")

        try:
            params = {
                "from":    cfg_email["from"],
                "to":      [email_to],
                "subject": cfg_email["subject"],
                "html":    render_template(lead),
            }
            resend.Emails.send(params)
            sent.add(email_to)
            sent_count += 1
            log.info(f"  OK sent to {email_to}")

            save_sent(sent)
            save_status({
                "running": True, "started_at": datetime.now().isoformat(),
                "total_targets": len(targets), "sent": sent_count,
                "failed": failed_count, "error": None,
                "last_sent": email_to
            })

        except Exception as e:
            failed_count += 1
            log.error(f"  ERROR sending to {email_to}: {e}")

        wait = random.randint(delay[0], delay[1])
        time.sleep(wait)

    save_status({
        "running": False, "finished_at": datetime.now().isoformat(),
        "total_targets": len(targets), "sent": sent_count,
        "failed": failed_count, "error": None
    })
    log.info(f"Campaign done: {sent_count} sent, {failed_count} failed")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    send_campaign(limit=args.limit)
