import threading
import time
from collections import defaultdict
from datetime import datetime

from . import history
from .config import HISTORY_INTERVAL

sensors = defaultdict(lambda: {"value": "—", "time": "never"})
_lock = threading.Lock()
_last_recorded = {}


def update(topic, value):
    with _lock:
        sensors[topic] = {
            "value": value,
            "time": datetime.now().strftime("%H:%M:%S"),
        }
    now = time.time()
    if HISTORY_INTERVAL <= 0 or now - _last_recorded.get(topic, 0) >= HISTORY_INTERVAL:
        try:
            history.record(topic, value, now)
            _last_recorded[topic] = now
        except Exception:
            pass


def get_sensors():
    with _lock:
        return {topic: dict(data) for topic, data in sensors.items()}


def value(topic, default=None):
    with _lock:
        data = sensors.get(topic)
        return default if data is None else data["value"]
