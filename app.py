#!/usr/bin/env python3
"""
ResendLeads - Dashboard API
Web dashboard for controlling the scraper and running campaigns.
Access at http://localhost:5055
"""

import json
import subprocess
import sys
import os
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder="public", static_url_path="")

BASE_DIR         = Path(__file__).parent
DATA_DIR         = BASE_DIR / "data"
CONFIG_FILE      = BASE_DIR / "config.json"
LEADS_FILE       = DATA_DIR / "leads.json"
STATUS_FILE      = DATA_DIR / "status.json"
MAIL_STATUS_FILE = DATA_DIR / "mail_status.json"
SMS_STATUS_FILE  = DATA_DIR / "sms_status.json"
SENT_FILE        = DATA_DIR / "emails_sent.json"
SMS_SENT_FILE    = DATA_DIR / "sms_sent.json"

_scraper_process = None
_mailer_process  = None
_sms_process     = None


def read_json(path: Path, default):
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def write_json(path: Path, data):
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, default=str)


# ── Static ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory("public", "index.html")


# ── Config ────────────────────────────────────────────────────────────────────

@app.route("/api/config", methods=["GET"])
def get_config():
    cfg  = read_json(CONFIG_FILE, {})
    safe = json.loads(json.dumps(cfg))
    if safe.get("instagram", {}).get("password"):
        safe["instagram"]["password"] = "••••••••"
    if safe.get("sms", {}).get("api_key") and safe["sms"]["api_key"] != "YOUR_RESENDSMS_API_KEY":
        key = safe["sms"]["api_key"]
        safe["sms"]["api_key"] = key[:6] + "••••••••" + key[-4:] if len(key) > 10 else "••••••••"
    return jsonify(safe)


@app.route("/api/config", methods=["POST"])
def update_config():
    cfg  = read_json(CONFIG_FILE, {})
    body = request.get_json()

    if "username" in body:
        cfg.setdefault("instagram", {})["username"] = body["username"]
    if "password" in body and body["password"] != "••••••••":
        cfg.setdefault("instagram", {})["password"] = body["password"]
    if "session_id" in body:
        cfg.setdefault("instagram", {})["session_id"] = body["session_id"]
    if "hashtags" in body:
        cfg.setdefault("scraping", {})["hashtags"] = body["hashtags"]
    if "amount_per_hashtag" in body:
        cfg.setdefault("scraping", {})["amount_per_hashtag"] = int(body["amount_per_hashtag"])
    if "only_business_accounts" in body:
        cfg.setdefault("scraping", {})["only_business_accounts"] = bool(body["only_business_accounts"])
    if "min_followers" in body:
        cfg.setdefault("scraping", {})["min_followers"] = int(body["min_followers"])

    # Email config
    if "resend_api_key" in body:
        cfg.setdefault("email", {})["resend_api_key"] = body["resend_api_key"]
    if "email_from" in body:
        cfg.setdefault("email", {})["from"] = body["email_from"]
    if "email_subject" in body:
        cfg.setdefault("email", {})["subject"] = body["email_subject"]

    # SMS config
    if "sms_enabled" in body:
        cfg.setdefault("sms", {})["enabled"] = bool(body["sms_enabled"])
    if "sms_api_key" in body and "••••••••" not in str(body["sms_api_key"]):
        cfg.setdefault("sms", {})["api_key"] = body["sms_api_key"]
    if "sms_api_url" in body:
        cfg.setdefault("sms", {})["api_url"] = body["sms_api_url"]
    if "sms_sender_id" in body:
        cfg.setdefault("sms", {})["sender_id"] = body["sms_sender_id"]
    if "sms_message" in body:
        cfg.setdefault("sms", {})["message"] = body["sms_message"]

    write_json(CONFIG_FILE, cfg)
    return jsonify({"ok": True})


# ── Leads ─────────────────────────────────────────────────────────────────────

@app.route("/api/leads", methods=["GET"])
def get_leads():
    leads    = read_json(LEADS_FILE, [])
    search   = request.args.get("search", "").lower()
    hashtag  = request.args.get("hashtag", "")
    has_email = request.args.get("has_email")
    has_phone = request.args.get("has_phone")

    if search:
        leads = [l for l in leads if
                 search in l.get("username", "").lower() or
                 search in l.get("full_name", "").lower() or
                 search in l.get("bio", "").lower()]
    if hashtag:
        leads = [l for l in leads if l.get("found_via_hashtag") == hashtag]
    if has_email == "true":
        leads = [l for l in leads if l.get("email")]
    if has_phone == "true":
        leads = [l for l in leads if l.get("phone")]

    page     = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 50))
    total    = len(leads)
    page_data = leads[(page - 1) * per_page: page * per_page]

    return jsonify({"total": total, "page": page, "per_page": per_page, "leads": page_data})


@app.route("/api/leads/stats", methods=["GET"])
def get_stats():
    leads      = read_json(LEADS_FILE, [])
    by_hashtag = {}
    with_email = with_phone = with_website = 0

    for l in leads:
        ht = l.get("found_via_hashtag", "?")
        by_hashtag[ht] = by_hashtag.get(ht, 0) + 1
        if l.get("email"):   with_email   += 1
        if l.get("phone"):   with_phone   += 1
        if l.get("website"): with_website += 1

    return jsonify({
        "total": len(leads), "with_email": with_email,
        "with_phone": with_phone, "with_website": with_website,
        "by_hashtag": by_hashtag
    })


@app.route("/api/leads/<username>", methods=["DELETE"])
def delete_lead(username):
    leads = read_json(LEADS_FILE, [])
    leads = [l for l in leads if l.get("username") != username]
    write_json(LEADS_FILE, leads)
    return jsonify({"ok": True})


@app.route("/api/leads/export", methods=["GET"])
def export_leads():
    import csv, io
    from flask import Response
    leads = read_json(LEADS_FILE, [])
    if not leads:
        return jsonify({"error": "No leads"}), 404

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=leads[0].keys())
    writer.writeheader()
    writer.writerows(leads)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads.csv"}
    )


# ── Scraper ───────────────────────────────────────────────────────────────────

@app.route("/api/scraper/status", methods=["GET"])
def scraper_status():
    status = read_json(STATUS_FILE, {"running": False})
    if _scraper_process is not None:
        status["running"] = _scraper_process.poll() is None
    return jsonify(status)


@app.route("/api/scraper/start", methods=["POST"])
def scraper_start():
    global _scraper_process
    if _scraper_process is not None and _scraper_process.poll() is None:
        return jsonify({"ok": False, "error": "Scraper already running"})
    _scraper_process = subprocess.Popen(
        [sys.executable, str(BASE_DIR / "scraper.py")],
        cwd=str(BASE_DIR)
    )
    return jsonify({"ok": True})


@app.route("/api/scraper/stop", methods=["POST"])
def scraper_stop():
    global _scraper_process
    if _scraper_process and _scraper_process.poll() is None:
        _scraper_process.terminate()
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "No scraper running"})


# ── Email Campaign ────────────────────────────────────────────────────────────

@app.route("/api/mail/status", methods=["GET"])
def mail_status():
    status = read_json(MAIL_STATUS_FILE, {"running": False})
    if _mailer_process is not None:
        status["running"] = _mailer_process.poll() is None
    sent  = read_json(SENT_FILE, [])
    leads = read_json(LEADS_FILE, [])
    status["total_sent"]       = len(sent)
    status["leads_with_email"] = sum(1 for l in leads if l.get("email"))
    status["pending"]          = max(0, status["leads_with_email"] - len(sent))
    return jsonify(status)


@app.route("/api/mail/start", methods=["POST"])
def mail_start():
    global _mailer_process
    if _mailer_process is not None and _mailer_process.poll() is None:
        return jsonify({"ok": False, "error": "Campaign already running"})
    body  = request.get_json() or {}
    limit = body.get("limit")
    args  = [sys.executable, str(BASE_DIR / "mailer.py")]
    if limit:
        args += ["--limit", str(limit)]
    _mailer_process = subprocess.Popen(args, cwd=str(BASE_DIR))
    return jsonify({"ok": True})


@app.route("/api/mail/stop", methods=["POST"])
def mail_stop():
    global _mailer_process
    if _mailer_process and _mailer_process.poll() is None:
        _mailer_process.terminate()
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "No campaign running"})


@app.route("/api/mail/preview", methods=["GET"])
def mail_preview():
    sys.path.insert(0, str(BASE_DIR))
    from mailer import render_template
    leads  = read_json(LEADS_FILE, [])
    sample = next((l for l in leads if l.get("email")), {
        "username": "example_user", "full_name": "John Doe"
    })
    return render_template(sample), 200, {"Content-Type": "text/html; charset=utf-8"}


# ── SMS Campaign ──────────────────────────────────────────────────────────────

@app.route("/api/sms/status", methods=["GET"])
def sms_status():
    status = read_json(SMS_STATUS_FILE, {"running": False})
    if _sms_process is not None:
        status["running"] = _sms_process.poll() is None
    sent  = read_json(SMS_SENT_FILE, [])
    leads = read_json(LEADS_FILE, [])
    status["total_sent"]       = len(sent)
    status["leads_with_phone"] = sum(1 for l in leads if l.get("phone"))
    status["pending"]          = max(0, status["leads_with_phone"] - len(sent))
    return jsonify(status)


@app.route("/api/sms/start", methods=["POST"])
def sms_start():
    global _sms_process
    if _sms_process is not None and _sms_process.poll() is None:
        return jsonify({"ok": False, "error": "SMS campaign already running"})
    body  = request.get_json() or {}
    limit = body.get("limit")
    args  = [sys.executable, str(BASE_DIR / "sms_sender.py")]
    if limit:
        args += ["--limit", str(limit)]
    _sms_process = subprocess.Popen(args, cwd=str(BASE_DIR))
    return jsonify({"ok": True})


@app.route("/api/sms/stop", methods=["POST"])
def sms_stop():
    global _sms_process
    if _sms_process and _sms_process.poll() is None:
        _sms_process.terminate()
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "No SMS campaign running"})


if __name__ == "__main__":
    DATA_DIR.mkdir(exist_ok=True)
    # Create config.json from example if missing
    if not CONFIG_FILE.exists():
        example = BASE_DIR / "config.example.json"
        if example.exists():
            import shutil
            shutil.copy(example, CONFIG_FILE)
            print("config.json created from config.example.json — please edit your credentials!")
    print("ResendLeads dashboard running at http://localhost:5055")
    app.run(host="0.0.0.0", port=5055, debug=False)
