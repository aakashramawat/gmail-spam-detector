#!/bin/zsh
set -euo pipefail

PROJECT_DIR="/Users/aakashr/Downloads/Personal/mail-spam-removal"
PLIST_SRC="$PROJECT_DIR/deploy/com.aakashr.mailspam.daily.plist"
PLIST_DST="$HOME/Library/LaunchAgents/com.aakashr.mailspam.daily.plist"

mkdir -p "$HOME/Library/LaunchAgents"
cp "$PLIST_SRC" "$PLIST_DST"

launchctl bootout "gui/$(id -u)/com.aakashr.mailspam.daily" >/dev/null 2>&1 || true
launchctl bootstrap "gui/$(id -u)" "$PLIST_DST"
launchctl enable "gui/$(id -u)/com.aakashr.mailspam.daily"

echo "Installed launchd job: com.aakashr.mailspam.daily"
echo "Plist: $PLIST_DST"
