import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _bool(name, default=False):
    return os.environ.get(name, str(int(default))).lower() in {"1", "true", "yes", "on"}


HOST = os.environ.get("HYDRO_HOST", "0.0.0.0")
PORT = int(os.environ.get("HYDRO_PORT", "8000"))

DATA_DIR = Path(os.environ.get("HYDRO_DATA_DIR", BASE_DIR / "data"))
try:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass

SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
DATABASE_URI = os.environ.get("DATABASE_URI", f"sqlite:///{DATA_DIR / 'hydro.db'}")

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_KEEPALIVE = int(os.environ.get("MQTT_KEEPALIVE", "60"))
SENSOR_TOPIC = os.environ.get("SENSOR_TOPIC", "hydromycodo/sensors/#").strip()
ACTUATOR_TOPIC = os.environ.get(
    "ACTUATOR_TOPIC", "hydromycodo/actuators/{zone}/{device}/set"
).strip()

START_BACKGROUNDS = _bool("HYDRO_BACKGROUNDS", default=False)
ENABLE_LOCAL_SENSORS = _bool("HYDRO_LOCAL_SENSORS", default=True)
ENABLE_MQTT = _bool("HYDRO_MQTT", default=True)
ENABLE_PID = _bool("HYDRO_PID", default=False)
ENABLE_CAMERA = _bool("HYDRO_CAMERA", default=False)
ENABLE_ALERTS = _bool("HYDRO_ALERTS", default=False)
ENABLE_OTA = _bool("HYDRO_ENABLE_OTA", default=False)

OTA_REPO_DIR = Path(os.environ.get("OTA_REPO_DIR", BASE_DIR))
RECIPE_FILE = Path(os.environ.get("RECIPE_FILE", BASE_DIR / "app" / "recipes.json"))
PUSHOVER_USER = os.environ.get("PUSHOVER_USER", "")
PUSHOVER_TOKEN = os.environ.get("PUSHOVER_TOKEN", "")
CAMERA_MODEL = os.environ.get("CAMERA_MODEL", "yolov8n-plant-disease.pt")
CAMERA_INTERVAL = int(os.environ.get("CAMERA_INTERVAL", "300"))
HISTORY_INTERVAL = int(os.environ.get("HISTORY_INTERVAL", "60"))
LOCAL_SENSOR_INTERVAL = int(os.environ.get("LOCAL_SENSOR_INTERVAL", "15"))
