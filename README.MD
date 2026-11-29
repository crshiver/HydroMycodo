# HydroMycodo

Modular Raspberry Pi + ESP32 greenhouse/hydroponics controller (v2.2).

Runs a Flask web UI, an MQTT sensor collector, SQLite history, recipes, PID control,
and optional camera/alerting. Everything runs locally; there is no telemetry,
phone-home, or cloud dependency.

## What works

- Web login dashboard with live sensor tiles, recipe editor, 7-day graphs, PID status.
- MQTT ingestion from ESP32 nodes and an HTTP endpoint for actuator commands.
- Local Pi sensors (DHT22, SHTC3/SHT4x, BME680, SCD4x, CCS811) when hardware is present.
- PID dosing/relay control, pH calibration helper, Pushover alerts, camera AI diagnosis.
  These are optional and disabled by default.
- Native systemd install or Docker Compose (app + Mosquitto broker).

## Install

Native (Raspberry Pi):

```bash
curl -sSL https://raw.githubusercontent.com/crshiver/HydroMycodo/main/install.sh | bash
```

Docker (Linux/Pi):

```bash
curl -sSL https://raw.githubusercontent.com/crshiver/HydroMycodo/main/install-docker.sh | bash
```

Open `http://<pi-ip>:8000`. The installer generates a random admin password and
prints it; change `ADMIN_PASSWORD` in `.env` and restart to rotate it. Docker cannot access Pi GPIO/I2C
hardware, so local sensors, PID, and camera stay disabled there by default.

Manual start:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-pi.txt   # or requirements.txt off-Pi
python -m app                        # dev server
gunicorn --workers 1 --bind 0.0.0.0:8000 wsgi:application
```

## MQTT topics

- Sensors: `hydromycodo/sensors/<node>/<type>` (e.g. `.../dht22/temp`).
- Actuator commands: `hydromycodo/actuators/<zone>/<device>/set`, payload `on` or `off`.

Send a command with a logged-in POST:

```bash
curl -X POST -u admin:<password> -d state=on \
  http://<pi-ip>:8000/api/actuator/zone1/pump
```

Mosquitto is configured for anonymous LAN access only. Do not expose port 1883
to the internet without enabling authentication.

## Configuration

All settings are environment variables (put them in `.env` for the systemd or
Compose install):

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | random per start | Flask signing key; set it to keep sessions across restarts |
| `ADMIN_USER` / `ADMIN_PASSWORD` | `admin` / generated | Initial login; password is hashed on first run |
| `MQTT_HOST` / `MQTT_PORT` | `localhost` / `1883` | Broker address |
| `HYDRO_DATA_DIR` | repo `data/` | SQLite databases |
| `HYDRO_BACKGROUNDS` | off | Start MQTT/sensor/background threads |
| `HYDRO_LOCAL_SENSORS`, `HYDRO_MQTT` | on | Local readers / MQTT subscription |
| `HYDRO_PID`, `HYDRO_CAMERA`, `HYDRO_ALERTS` | off | Optional controllers/services |
| `HYDRO_ENABLE_OTA` | off | Enable the authenticated `git pull --ff-only` button |
| `PUSHOVER_USER` / `PUSHOVER_TOKEN` | empty | Pushover credentials for alerts |
| `CAMERA_MODEL` | `yolov8n-plant-disease.pt` | YOLO model for camera diagnosis |

PID relays default to GPIO 17, 27, 22, 23, 25 (heater) and 24 (fan). Override
controller `index` with `HYDRO_PID_<index>=<topic>:<setpoint>:<pin>`.
Camera support needs `picamera2` from apt plus `requirements-camera.txt`.

## Layout

```
app/                 Flask app, services, templates
esp32_firmware/      Example MicroPython sensor/actuator nodes
docker/              Mosquitto configuration
requirements.txt     Core Python dependencies
requirements-pi.txt  Pi hardware dependencies
wsgi.py              Gunicorn entry point
tests/               Unit tests
```

## Tests

```bash
python3 -m pip install -r requirements.txt
python3 -m unittest discover -s tests -v
```

## License

GPL-3.0. See [LICENSE](LICENSE).
