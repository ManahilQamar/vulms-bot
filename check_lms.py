"""
VULMS Update Checker Bot
-------------------------
Logs into vulms.vu.edu.pk, checks each course's notification badges
(Quiz / GDB / Assignment / Announcement counts), compares with the
last known state (stored in Upstash Redis), and sends a WhatsApp
message via Meta's WhatsApp Cloud API whenever something new shows up.

Designed to be run periodically (e.g. every 20-30 min) as a Render
Cron Job. See README.md for full setup instructions.
"""

import os
import re
import json
import sys
import time
import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

# ---------- Config (all secrets come from environment variables) ----------
VU_STUDENT_ID = os.environ["VU_STUDENT_ID"]
VU_PASSWORD = os.environ["VU_PASSWORD"]

UPSTASH_URL = os.environ["UPSTASH_REDIS_REST_URL"]
UPSTASH_TOKEN = os.environ["UPSTASH_REDIS_REST_TOKEN"]

WA_ACCESS_TOKEN = os.environ["WA_ACCESS_TOKEN"]
WA_PHONE_NUMBER_ID = os.environ["WA_PHONE_NUMBER_ID"]
WA_RECIPIENT_NUMBER = os.environ["WA_RECIPIENT_NUMBER"]  # e.g. 923135153296 (no +)
WA_TEMPLATE_NAME = os.environ.get("WA_TEMPLATE_NAME", "vulms_update")
WA_TEMPLATE_LANG = os.environ.get("WA_TEMPLATE_LANG", "en")

LOGIN_URL = "https://vulms.vu.edu.pk/LMS_LP.aspx"
HOME_URL = "https://vulms.vu.edu.pk/Home.aspx"
STATE_KEY = "vulms:last_state"

# ---------- Upstash Redis helpers (simple REST calls) ----------

def redis_get(key):
    r = requests.get(
        f"{UPSTASH_URL}/get/{key}",
        headers={"Authorization": f"Bearer {UPSTASH_TOKEN}"},
        timeout=15,
    )
    r.raise_for_status()
    result = r.json().get("result")
    return json.loads(result) if result else None


def redis_set(key, value):
    r = requests.post(
        f"{UPSTASH_URL}/set/{key}",
        headers={"Authorization": f"Bearer {UPSTASH_TOKEN}"},
        json=json.dumps(value),
        timeout=15,
    )
    r.raise_for_status()


# ---------- WhatsApp via Meta Cloud API ----------

def send_whatsapp(message):
    url = f"https://graph.facebook.com/v20.0/{WA_PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WA_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    # WhatsApp template body params can't be empty and shouldn't have
    # newlines - join changes with " | " instead of "\n" for the template.
    body_text = " | ".join(message.split("\n"))[:1000]

    payload = {
        "messaging_product": "whatsapp",
        "to": WA_RECIPIENT_NUMBER,
        "type": "template",
        "template": {
            "name": WA_TEMPLATE_NAME,
            "language": {"code": WA_TEMPLATE_LANG},
            "components": [
                {
                    "type": "body",
                    "parameters": [{"type": "text", "text": body_text}],
                }
            ],
        },
    }

    try:
        r = requests.post(url, headers=headers, json=payload, timeout=20)
        print(f"WhatsApp API response: {r.status_code} {r.text[:300]}")
    except Exception as e:
        print(f"Failed to send WhatsApp message: {e}")


# ---------- Login + scrape using Playwright ----------

def login_and_get_home_html():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page()
        page.goto(LOGIN_URL, wait_until="networkidle")

        # reCAPTCHA v3 auto-executes and fills the hidden field. Give it a moment.
        page.wait_for_timeout(3000)

        page.fill("#txtStudentID", VU_STUDENT_ID)
        page.fill("#txtPassword", VU_PASSWORD)

        with page.expect_navigation(wait_until="networkidle", timeout=30000):
            page.click("#ibtnLogin")

        # sanity check: did we actually land on the courses page?
        content = page.content()
        if "My Courses" not in content and "txtStudentID" in content:
            browser.close()
            raise RuntimeError("Login failed - still on login page. Check credentials.")

        browser.close()
        return content


# ---------- Parse course notification badges ----------

def parse_course_state(html):
    """
    Returns dict like:
    {
      "CS101": {"Quiz": 2, "Announcement": 0, "GDB": 0, "Assignment": 0},
      "ENG101": {"Quiz": 1, ...},
      ...
    }
    """
    soup = BeautifulSoup(html, "html.parser")
    state = {}

    course_cards = soup.select("div.col-lg-6, div.col-md-12")
    seen_titles = set()

    for card in course_cards:
        title_tag = card.select_one("h3.m-portlet__head-text")
        if not title_tag:
            continue
        title_text = title_tag.get_text(" ", strip=True)
        match = re.match(r"([A-Z]{2,5}\d{3})", title_text)
        if not match:
            continue
        course_code = match.group(1)
        if course_code in seen_titles:
            continue
        seen_titles.add(course_code)

        counts = {"Quiz": 0, "Announcement": 0, "GDB": 0, "Assignment": 0}

        for badge in card.select("span.m-badge--danger"):
            badge_id = badge.get("id", "")
            count_text = badge.get_text(strip=True)
            try:
                count = int(count_text)
            except ValueError:
                continue

            if "Quiz" in badge_id:
                counts["Quiz"] = count
            elif "Announcement" in badge_id:
                counts["Announcement"] = count
            elif "GDB" in badge_id:
                counts["GDB"] = count
            elif "Assignment" in badge_id:
                counts["Assignment"] = count

        state[course_code] = counts

    return state


# ---------- Compare old vs new state ----------

def diff_state(old, new):
    """Returns a list of human-readable change lines."""
    changes = []
    for course, counts in new.items():
        old_counts = old.get(course, {}) if old else {}
        for category, count in counts.items():
            old_count = old_counts.get(category, 0)
            if count > old_count:
                changes.append(f"{course}: naya {category} aya hai ({old_count} -> {count})")
    return changes


# ---------- Main ----------

def main():
    print("Checking VULMS...")
    html = login_and_get_home_html()
    new_state = parse_course_state(html)

    if not new_state:
        print("Warning: no courses parsed - page structure may have changed.")
        sys.exit(1)

    old_state = redis_get(STATE_KEY)
    changes = diff_state(old_state, new_state)

    if changes:
        message = "VULMS Update:\n" + "\n".join(changes)
        print(message)
        send_whatsapp(message)
    else:
        print("No new updates.")

    redis_set(STATE_KEY, new_state)
    print("State saved.")


if __name__ == "__main__":
    main()