#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
APP_DIR="${HOME}/.local/share/zorin-wallpaper-accent"
SERVICE_DIR="${HOME}/.config/systemd/user"

if [[ ! -d /usr/share/themes/ZorinRed-Dark || ! -d /usr/share/themes/ZorinYellow-Dark ]]; then
    echo "This first release requires the Zorin GTK themes under /usr/share/themes." >&2
    exit 1
fi
if ! gsettings list-schemas | grep -qx 'com.zorin.desktop.auto-theme'; then
    echo "Zorin automatic theme schema was not found." >&2
    exit 1
fi
if ! /usr/bin/python3 -c 'import gi; from PIL import Image' >/dev/null 2>&1; then
    echo "Missing Python dependencies. Install python3-gi and python3-pil with your distribution package manager." >&2
    exit 1
fi

install -d "$APP_DIR" "$SERVICE_DIR"
install -m 0644 "$PROJECT_DIR/src/wallpaper_accent.py" "$APP_DIR/wallpaper_accent.py"
install -m 0644 "$PROJECT_DIR/src/make_theme.py" "$APP_DIR/make_theme.py"
install -m 0644 "$PROJECT_DIR/systemd/zorin-wallpaper-accent.service" "$SERVICE_DIR/zorin-wallpaper-accent.service"
systemctl --user daemon-reload
systemctl --user enable --now zorin-wallpaper-accent.service
echo "Installed and started zorin-wallpaper-accent.service."
