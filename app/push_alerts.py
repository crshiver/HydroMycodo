import threading
import time

import requests

from . import state
from .config import PUSHOVER_TOKEN, PUSHOVER_USER

ALERT_URL = "https://api.pushover.net/1/messages.json"


def push(title, message, priority=0):
    if not PUSHOVER_USER or not PUSHOVER_TOKEN:
        return False
    try:
        response = requests.post(
            ALERT_URL,
            data={
                "token": PUSHOVER_TOKEN,
                "user": PUSHOVER_USER,
                "title": title,
                "message": message,
                "priority": priority,
            },
            timeout=10,
        )
        return response.ok
    except requests.RequestException:
        return False


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def alert_loop():
    last_ph = None
    while True:
        ph = _number(state.value("local/ph"))
        co2 = _number(state.value("local/co2"))
        if ph is not None and (last_ph is None or abs(ph - last_ph) > 0.3):
            priority = 2 if not 5.5 <= ph <= 6.5 else 1
            push("pH Alert", f"pH is now {ph}", priority)
        if co2 is not None and co2 > 1500:
            push("CO2 CRITICAL", f"CO2 at {co2:.0f} ppm - vent now!", 2)
        last_ph = ph
        time.sleep(300)


def start_alerts():
    if not PUSHOVER_USER or not PUSHOVER_TOKEN:
        return
    threading.Thread(target=alert_loop, name="alerts", daemon=True).start()
