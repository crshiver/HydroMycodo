#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="${REPO_DIR:-/opt/HydroMycodo}"

echo "Installing HydroMycodo (Docker edition)..."

if ! command -v docker >/dev/null 2>&1; then
  curl -fsSL https://get.docker.com | sh
  sudo usermod -aG docker "$USER"
  echo "Log out and back in before running docker without sudo."
fi

if ! docker compose version >/dev/null 2>&1; then
  echo "Docker Compose plugin is required."
  exit 1
fi

sudo mkdir -p "$(dirname "$REPO_DIR")"
sudo chown "$USER":"$USER" "$(dirname "$REPO_DIR")"

if [ -d "$REPO_DIR/.git" ]; then
  git -C "$REPO_DIR" pull --ff-only
else
  git clone https://github.com/crshiver/HydroMycodo.git "$REPO_DIR"
fi

if [ ! -f "$REPO_DIR/.env" ]; then
  umask 077
  ADMIN_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(18))')"
  cat > "$REPO_DIR/.env" <<EOF
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
ADMIN_USER=admin
ADMIN_PASSWORD=$ADMIN_PASSWORD
EOF
else
  ADMIN_PASSWORD="$(grep '^ADMIN_PASSWORD=' "$REPO_DIR/.env" | cut -d= -f2-)"
fi

(cd "$REPO_DIR" && docker compose up -d)

echo "HydroMycodo running at: http://$(hostname -I | awk '{print $1}'):8000"
echo "Login: admin / $ADMIN_PASSWORD"
