#!/usr/bin/env python3
"""
Nextcloud Talk – automated messages with rotating @-mention.
Skips users with an active out-of-office covering Friday of the current week.
"""

import json
import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path

import requests

# ─────────────────────────────────────────
#  CONFIGURATION – read from environment variables
# ─────────────────────────────────────────

NEXTCLOUD_URL = os.environ.get("NEXTCLOUD_URL", "").rstrip("/")
USERNAME      = os.environ.get("NEXTCLOUD_USERNAME", "")
PASSWORD      = os.environ.get("NEXTCLOUD_PASSWORD", "")
ROOM_TOKEN    = os.environ.get("NEXTCLOUD_ROOM_TOKEN", "")

# Validate required environment variables at startup
_missing = [k for k, v in {
    "NEXTCLOUD_URL":        NEXTCLOUD_URL,
    "NEXTCLOUD_USERNAME":   USERNAME,
    "NEXTCLOUD_PASSWORD":   PASSWORD,
    "NEXTCLOUD_ROOM_TOKEN": ROOM_TOKEN,
}.items() if not v]

if _missing:
    print(f"[ERROR] Missing required environment variables: {', '.join(_missing)}")
    sys.exit(1)

# Participants file is mounted into the container at /data/participants.json
PARTICIPANTS_FILE = Path(os.environ.get("PARTICIPANTS_FILE", "/data/participants.json"))

# Message – {mention} is replaced automatically
MESSAGE = os.environ.get("NEXTCLOUD_MESSAGE", "👋 {mention} you're up today!")

# ─────────────────────────────────────────
#  PARTICIPANT ROTATION
# ─────────────────────────────────────────

def load_participants() -> dict:
    with open(PARTICIPANTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_participants(data: dict) -> None:
    with open(PARTICIPANTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ─────────────────────────────────────────
#  OUT-OF-OFFICE CHECK
# ─────────────────────────────────────────

def get_friday_of_current_week() -> datetime:
    """Returns Friday of the current week as a datetime (midnight)."""
    today = datetime.now()
    days_until_friday = (4 - today.weekday()) % 7  # Monday=0, Friday=4
    friday = today + timedelta(days=days_until_friday)
    return friday.replace(hour=0, minute=0, second=0, microsecond=0)


def is_out_of_office(user_id: str) -> bool:
    """
    Checks whether the user has an active OOO entry.
    Returns True if OOO is set and covers Friday of the current week.
    """
    url = f"{NEXTCLOUD_URL}/ocs/v2.php/apps/dav/api/v1/outOfOffice/{user_id}"
    headers = {"OCS-APIRequest": "true"}

    try:
        response = requests.get(
            url,
            auth=(USERNAME, PASSWORD),
            headers=headers,
            timeout=10,
        )
    except requests.RequestException as e:
        print(f"[WARNING] OOO request for '{user_id}' failed: {e}")
        return False  # Treat as available if the request fails

    # 404 = no OOO configured → available
    if response.status_code == 404:
        return False

    # Parse response
    try:
        root = ET.fromstring(response.text)
        status_code = root.findtext("meta/statuscode")

        if status_code != "200":
            return False  # No OOO entry found

        first_day_str = root.findtext("data/firstDay")
        last_day_str  = root.findtext("data/lastDay")

        if first_day_str is None or last_day_str is None:
            return False

        first_day = datetime.strptime(first_day_str, "%Y-%m-%d")
        last_day  = datetime.strptime(last_day_str,  "%Y-%m-%d")
        friday    = get_friday_of_current_week()

        # Skip if OOO starts on/before Friday AND ends on/after Friday
        # → the user is absent for the whole week (through at least Friday)
        if first_day <= friday <= last_day:
            print(f"[OOO] '{user_id}' is absent "
                  f"({first_day.strftime('%Y-%m-%d')} – {last_day.strftime('%Y-%m-%d')}) "
                  f"– skipping.")
            return True

        return False

    except (ET.ParseError, ValueError) as e:
        print(f"[WARNING] Could not parse OOO response for '{user_id}': {e}")
        return False


# ─────────────────────────────────────────
#  FIND NEXT AVAILABLE PARTICIPANT
# ─────────────────────────────────────────

def get_next_available_participant() -> str | None:
    """
    Searches for the next available participant starting after last_index.
    Skips users with an active OOO.
    Returns None if everyone is absent.
    """
    data = load_participants()
    participants = data.get("participants", [])

    if not participants:
        raise ValueError("No participants found in participants.json!")

    last_index = data.get("last_index", -1)
    count = len(participants)

    for i in range(count):
        candidate_index = (last_index + 1 + i) % count
        candidate = participants[candidate_index]

        if not is_out_of_office(candidate):
            data["last_index"] = candidate_index
            save_participants(data)
            return candidate

    return None  # All participants are absent


# ─────────────────────────────────────────
#  SEND MESSAGE
# ─────────────────────────────────────────

def send_message(message: str) -> bool:
    url = f"{NEXTCLOUD_URL}/ocs/v2.php/apps/spreed/api/v1/chat/{ROOM_TOKEN}"

    headers = {
        "OCS-APIRequest": "true",
        "Accept": "application/json",
    }

    payload = {
        "message": message,
        "actorDisplayName": USERNAME,
    }

    response = requests.post(
        url,
        auth=(USERNAME, PASSWORD),
        headers=headers,
        json=payload,
        timeout=10,
    )

    if response.status_code in (200, 201):
        print(f"[OK] Message sent: {message}")
        return True
    else:
        print(f"[ERROR] Status {response.status_code}: {response.text}")
        return False


# ─────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────

def main():
    participant = get_next_available_participant()

    if participant is None:
        print("[ERROR] All participants are absent – no message sent.")
        return

    mention = f"@{participant}"
    message = MESSAGE.format(mention=mention)
    send_message(message)


if __name__ == "__main__":
    main()
