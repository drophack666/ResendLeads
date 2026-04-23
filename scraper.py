#!/usr/bin/env python3
"""
ResendLeads - Instagram Lead Scraper
Extracts contact info from Instagram profiles via hashtag search.
"""

import json
import csv
import re
import sys
import time
import logging
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

from instagrapi import Client
from instagrapi.exceptions import (
    LoginRequired, ChallengeRequired, TwoFactorRequired,
    BadPassword, UserNotFound
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("scraper.log", encoding="utf-8"),
        logging.StreamHandler(
            stream=open(sys.stdout.fileno(), mode="w", encoding="utf-8", closefd=False)
        )
    ]
)
log = logging.getLogger(__name__)

BASE_DIR     = Path(__file__).parent
DATA_DIR     = BASE_DIR / "data"
CONFIG_FILE  = BASE_DIR / "config.json"
SESSION_FILE = DATA_DIR / "session.json"
LEADS_FILE   = DATA_DIR / "leads.json"
STATUS_FILE  = DATA_DIR / "status.json"


def load_config():
    with open(CONFIG_FILE, encoding="utf-8") as f:
        return json.load(f)


def add_hashtags_to_config(new_tags: list):
    """Appends newly discovered hashtags to config.json without duplicates."""
    if not new_tags:
        return
    config = load_config()
    current = config["scraping"]["hashtags"]
    current_set = {h.lower() for h in current}
    added = [t for t in new_tags if t not in current_set]
    if added:
        config["scraping"]["hashtags"].extend(added)
        CONFIG_FILE.write_text(
            json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        log.info(f"  [+] {len(added)} new hashtags discovered: {added}")


def save_status(data):
    DATA_DIR.mkdir(exist_ok=True)
    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)


def load_leads():
    return json.loads(LEADS_FILE.read_text(encoding="utf-8")) if LEADS_FILE.exists() else []


def save_leads(leads):
    DATA_DIR.mkdir(exist_ok=True)
    LEADS_FILE.write_text(
        json.dumps(leads, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )
    if leads:
        with open(DATA_DIR / "leads.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=leads[0].keys())
            w.writeheader()
            w.writerows(leads)


def make_client(cfg: dict) -> Client:
    cl = Client()
    cl.delay_range = cfg.get("delay_between_users", [4, 8])
    return cl


def login(cl: Client, config: dict) -> bool:
    ig = config.get("instagram", {})
    username   = ig.get("username", "").strip()
    password   = ig.get("password", "").strip()
    session_id = unquote(ig.get("session_id", "").strip())

    # Try saved session first
    if SESSION_FILE.exists():
        try:
            saved      = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
            saved_user = saved.get("authorization_data", {}).get("ds_user_id", "")
            if saved_user and username and saved_user != username:
                SESSION_FILE.unlink(missing_ok=True)
                log.info("Saved session belongs to another user — deleting...")
            else:
                cl.load_settings(SESSION_FILE)
                cl.login(username, password)
                log.info("Session restored from file")
                return True
        except Exception:
            SESSION_FILE.unlink(missing_ok=True)
            log.warning("Saved session invalid — re-logging...")

    # Session ID
    if session_id:
        try:
            cl.login_by_sessionid(session_id)
            cl.dump_settings(SESSION_FILE)
            log.info("Login via Session ID OK")
            return True
        except KeyError:
            cl.dump_settings(SESSION_FILE)
            log.info("Login via Session ID OK (parsing quirk ignored)")
            return True
        except Exception as e:
            log.warning(f"Session ID failed: {e}")

    # Username + password
    if username and password:
        try:
            cl.login(username, password)
            cl.dump_settings(SESSION_FILE)
            log.info(f"Logged in as @{username}")
            return True
        except BadPassword:
            log.error("Wrong password")
        except TwoFactorRequired:
            log.error("2FA active — use session_id instead")
        except ChallengeRequired:
            log.error("Challenge required — approve on your phone and retry")
        except Exception as e:
            log.error(f"Login error: {e}")

    return False


def scrape_leads():
    import random
    config   = load_config()
    cfg      = config["scraping"]
    delay_ht = cfg.get("delay_between_hashtags", [30, 60])

    save_status({
        "running": True, "started_at": datetime.now().isoformat(),
        "current_hashtag": None, "processed": 0, "found": 0, "error": None
    })

    cl = make_client(cfg)
    if not login(cl, config):
        save_status({"running": False, "error": "Login failed"})
        return

    existing  = load_leads()
    seen      = {l["username"] for l in existing}
    new_leads = []
    processed = 0

    page_size  = cfg.get("page_size", 50)
    delay_page = cfg.get("delay_between_pages", [20, 40])

    ht_index = 0
    while ht_index < len(config["scraping"]["hashtags"]):
        config  = load_config()
        hashtag = config["scraping"]["hashtags"][ht_index]
        ht_index += 1
        known_tags = set(config["scraping"]["hashtags"])

        log.info(f"--- #{hashtag} ({ht_index}/{len(config['scraping']['hashtags'])}) ---")
        save_status({
            "running": True, "started_at": datetime.now().isoformat(),
            "current_hashtag": hashtag, "processed": processed,
            "found": len(new_leads), "error": None
        })

        page_num = 0
        ht_new   = 0
        max_id   = None
        has_more = True

        while has_more:
            page_num += 1
            try:
                medias, max_id = cl.hashtag_medias_v1_chunk(
                    hashtag, max_amount=page_size, tab_key="recent", max_id=max_id
                )
                has_more = bool(max_id) and len(medias) > 0
                log.info(f"  Page {page_num}: {len(medias)} posts (more: {'yes' if has_more else 'no'})")
            except LoginRequired:
                log.error("Session expired — delete data/session.json and retry")
                has_more = False
                break
            except Exception as e:
                log.error(f"  Error paginating #{hashtag} p{page_num}: {e}")
                time.sleep(30)
                break

            for media in medias:
                processed += 1

                uname = media.user.username
                if uname in seen:
                    continue

                try:
                    user = cl.user_info_v1(media.user.pk)

                    if cfg["only_business_accounts"] and not user.is_business:
                        continue
                    if user.follower_count < cfg["min_followers"]:
                        continue

                    lead = {
                        "username":          user.username,
                        "full_name":         user.full_name,
                        "bio":               user.biography,
                        "email":             user.public_email or "",
                        "phone":             user.contact_phone_number or "",
                        "website":           str(user.external_url) if user.external_url else "",
                        "followers":         user.follower_count,
                        "following":         user.following_count,
                        "is_business":       user.is_business,
                        "business_category": user.business_category_name or "",
                        "profile_url":       f"https://instagram.com/{user.username}",
                        "found_via_hashtag": hashtag,
                        "scraped_at":        datetime.now().isoformat(),
                    }
                    new_leads.append(lead)
                    seen.add(uname)
                    ht_new += 1
                    log.info(
                        f"  OK @{uname} — {user.follower_count} followers — "
                        f"email:{bool(lead['email'])} phone:{bool(lead['phone'])}"
                    )

                    if len(new_leads) % 10 == 0:
                        save_leads(existing + new_leads)

                except UserNotFound:
                    continue
                except Exception as e:
                    log.warning(f"  Error @{uname}: {e}")
                    time.sleep(random.randint(5, 10))
                    continue

            save_leads(existing + new_leads)

            if has_more:
                wait = random.randint(delay_page[0], delay_page[1])
                log.info(f"  Pausing {wait}s between pages...")
                time.sleep(wait)

        log.info(f"  #{hashtag} done: {ht_new} new leads")

        wait = random.randint(delay_ht[0], delay_ht[1])
        log.info(f"Waiting {wait}s before next hashtag...")
        time.sleep(wait)

    save_status({
        "running": False, "finished_at": datetime.now().isoformat(),
        "processed": processed, "found": len(new_leads),
        "total": len(existing) + len(new_leads), "error": None
    })
    log.info(f"Done: {len(new_leads)} new leads (total: {len(existing) + len(new_leads)})")


if __name__ == "__main__":
    scrape_leads()
