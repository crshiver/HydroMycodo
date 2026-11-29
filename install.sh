#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-$HOME/HydroMycodo}"
VENV_DIR="${VENV_DIR:-$HOME/hydro-venv}"

echo "Installing HydroMycodo (native Raspberry Pi install)..."

sudo apt-get update
sudo apt-get install -y python3-venv python3-pip mosquitto mosquitto-clients git i2c-tools

if [ ! -d "$REPO_DIR/.git" ]; then
  git clone https://github.com/crshiver/HydroMycodo.git "$REPO_DIR"
else
  git -C "$REPO_DIR" pull --ff-only
fi

python3 -m venv "$VENV_DIR"
"$VENV_DIR/bin/pip" install --upgrade pip
"$VENV_DIR/bin/pip" install -r "$REPO_DIR/requirements-pi.txt"

if [ ! -f "$REPO_DIR/.env" ]; then
  umask 077
  ADMIN_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')"
  cat > "$REPO_DIR/.env" <<EOF
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
ADMIN_USER=admin
ADMIN_PASSWORD=$ADMIN_PASSWORD
MQTT_HOST=localhost
MQTT_PORT=1883
HYDRO_BACKGROUNDS=1
HYDRO_LOCAL_SENSORS=1
HYDRO_MQTT=1
HYDRO_DATA_DIR=$REPO_DIR/data
EOF
else
  ADMIN_PASSWORD="$(grep '^ADMIN_PASSWORD=' "$REPO_DIR/.env" | cut -d= -f2-)"
  ADMIN_USER="$(grep '^ADMIN_USER=' "$REPO_DIR/.env" | cut -d= -f2-)"
fi

sudo cp "$REPO_DIR/hydromycodo.service" /etc/systemd/system/hydromycodo.service
sudo systemctl daemon-reload
sudo systemctl enable --now hydromycodo

echo "Done. Open http://$(hostname -I | awk '{print $1}'):8000"
echo "Login: ${ADMIN_USER:-admin} / $ADMIN_PASSWORD"
echo "Changing ADMIN_PASSWORD in .env updates the login on the next restart."
echo "Change these values in $REPO_DIR/.env and restart the service."
