#!/usr/bin/env python3
"""
ResendLeads - SMS Campaign Sender
Sends SMS campaigns to scraped leads using your ResendSMS API key.
Get your API key at https://resendsms.com → Settings → API Key.
"""

import json
import time
import random
import sys
import logging
from pathlib import Path
from datetime import datetime

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("sms.log", encoding="utf-8"),
        logging.StreamHandler(
            stream=open(sys.stdout.fileno(), mode="w", encoding="utf-8", closefd=False)
        )
    ]
)
log = logging.getLogger(__name__)

BASE_DIR    = Path(__file__).parent
DATA_DIR    = BASE_DIR / "data"
CONFIG_FILE = BASE_DIR / "config.json"
SMS_SENT_FILE  = DATA_DIR / "sms_sent.json"
SMS_STATUS_FILE = DATA_DIR / "sms_status.json"


def load_config():
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)

def load_leads():
    p = DATA_DIR / "leads.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []

def load_sent_sms() -> set:
    if SMS_SENT_FILE.exists():
        return set(json.loads(SMS_SENT_FILE.read_text(encoding="utf-8")))
    return set()

def save_sent_sms(sent: set):
    DATA_DIR.mkdir(exist_ok=True)
    SMS_SENT_FILE.write_text(json.dumps(sorted(sent), indent=2), encoding="utf-8")

def save_status(data: dict):
    DATA_DIR.mkdir(exist_ok=True)
    SMS_STATUS_FILE.write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def render_message(template: str, lead: dict) -> str:
    """Replace {{variable}} placeholders in SMS message template."""
    name       = lead.get("full_name") or lead.get("username", "")
    first_name = name.split()[0].title() if name else "there"
    msg = template
    msg = msg.replace("{{name}}", name)
    msg = msg.replace("{{first_name}}", first_name)
    msg = msg.replace("{{username}}", lead.get("username", ""))
    msg = msg.replace("{{website}}", lead.get("website", ""))
    return msg


def send_sms_via_resendsms(api_url: str, api_key: str, phone: str, message: str, sender_id: str = "") -> dict:
    """
    Call ResendSMS API to send a single SMS.
    Returns {"success": True/False, "error": "...", "credits_remaining": N}
    """
    url     = api_url.rstrip("/") + "/api/v1/send"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type":  "application/json",
    }
    payload = {"to": [phone], "message": message}
    if sender_id:
        payload["sender_id"] = sender_id

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=30)
        data = resp.json()
        if resp.status_code == 200 and data.get("success"):
            return {"success": True, "credits_remaining": data.get("credits_remaining", 0)}
        else:
            return {"success": False, "error": data.get("error", f"HTTP {resp.status_code}")}
    except Exception as e:
        return {"success": False, "error": str(e)}


def send_sms_campaign(limit: int = None):
    config  = load_config()
    cfg_sms = config.get("sms", {})

    if not cfg_sms.get("enabled", False):
        log.error("SMS is disabled in config.json. Set sms.enabled = true and add your API key.")
        return

    api_url   = cfg_sms.get("api_url", "https://resendsms.com")
    api_key   = cfg_sms.get("api_key", "")
    sender_id = cfg_sms.get("sender_id", "")
    template  = cfg_sms.get("message", "Hi {{first_name}}, check us out!")
    delay     = cfg_sms.get("delay_between_sms", [2, 5])

    if not api_key or api_key == "YOUR_RESENDSMS_API_KEY":
        log.error("No ResendSMS API key set. Get yours at https://resendsms.com → Settings → API Key.")
        return

    leads   = load_leads()
    sent    = load_sent_sms()
    targets = [l for l in leads if l.get("phone") and l["phone"] not in sent]

    if limit:
        targets = targets[:limit]

    log.info(f"Leads with phone pending: {len(targets)}")

    save_status({
        "running": True, "started_at": datetime.now().isoformat(),
        "total_targets": len(targets), "sent": 0, "failed": 0, "error": None
    })

    sent_count   = 0
    failed_count = 0

    for i, lead in enumerate(targets):
        phone = lead["phone"]
        msg   = render_message(template, lead)
        log.info(f"[{i+1}/{len(targets)}] Sending SMS to {phone} (@{lead['username']})...")

        result = send_sms_via_resendsms(api_url, api_key, phone, msg, sender_id)

        if result["success"]:
            sent.add(phone)
            sent_count += 1
            log.info(f"  OK — credits remaining: {result.get('credits_remaining', '?')}")
            save_sent_sms(sent)
            save_status({
                "running": True, "started_at": datetime.now().isoformat(),
                "total_targets": len(targets), "sent": sent_count,
                "failed": failed_count, "error": None,
                "last_sent": phone
            })
        else:
            failed_count += 1
            log.error(f"  FAILED: {result.get('error', 'unknown error')}")
            if "insufficient" in str(result.get("error", "")).lower():
                log.error("Insufficient credits — campaign stopped. Top up at https://resendsms.com")
                break

        wait = random.randint(delay[0], delay[1])
        time.sleep(wait)

    save_status({
        "running": False, "finished_at": datetime.now().isoformat(),
        "total_targets": len(targets), "sent": sent_count,
        "failed": failed_count, "error": None
    })
    log.info(f"SMS campaign done: {sent_count} sent, {failed_count} failed")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    send_sms_campaign(limit=args.limit)
