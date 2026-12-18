#!/usr/bin/env bash
set -euo pipefail
APP_NAME="Jarvis Cyber Operations"
APP_ID="jarvis-cyber-ops"
APP_URL="http://127.0.0.1:5173"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/applications"
DESKTOP_FILE="$APP_DIR/$APP_ID.desktop"

if [[ -z "${HOME:-}" || ! -d "$HOME" ]]; then
  echo "HOME is not set to a valid directory." >&2
  exit 1
fi
mkdir -p "$APP_DIR"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=$APP_NAME
Comment=Local user-space cyber operations companion
Exec=xdg-open $APP_URL
Icon=utilities-terminal
Terminal=false
Categories=System;Security;
StartupNotify=true
EOF
chmod 0644 "$DESKTOP_FILE"
printf 'Installed user-local launcher: %s\n' "$DESKTOP_FILE"
printf 'Frontend must be running at %s\n' "$APP_URL"
printf 'No system files were modified; no root privileges were requested.\n'
