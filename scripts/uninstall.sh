#!/usr/bin/env bash
set -euo pipefail

APP_DIR="${HOME}/.local/share/zorin-wallpaper-accent"
SERVICE_FILE="${HOME}/.config/systemd/user/zorin-wallpaper-accent.service"

systemctl --user disable --now zorin-wallpaper-accent.service 2>/dev/null || true
rm -f "$SERVICE_FILE"
systemctl --user daemon-reload
rm -rf -- "$APP_DIR"
echo "Removed the watcher and its service. Generated ZorinWallpaper themes are kept; remove them manually if desired."
