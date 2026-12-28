#!/usr/bin/env bash
# Install the window for the current user: the artwork, a launcher and a menu entry.
# Usage: ./install.sh [/path/to/cc-utama.zip]
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"

if [[ $EUID -eq 0 ]]; then
    echo "Run this without sudo." >&2
    exit 1
fi

if ! /usr/bin/python3 -c "import PySide6.QtQuick" 2>/dev/null; then
    echo "PySide6 is missing. Install it first:" >&2
    echo "  sudo pacman -S --needed pyside6 qt6-declarative" >&2
    exit 1
fi

if [[ $# -gt 0 ]]; then
    /usr/bin/python3 "$DIR/scripts/extract_assets.py" "$1"
elif ! /usr/bin/python3 -c 'import sys
sys.path.insert(0, sys.argv[1])
from app import assets
sys.exit(bool(assets.missing(assets.default_dir())))' "$DIR/src"; then
    echo "The artwork is not extracted yet. Run:" >&2
    echo "  ./install.sh /path/to/cc-utama.zip" >&2
    exit 1
fi

echo "=== Installing Acer Control Center for Linux ==="

mkdir -p "$HOME/.local/bin"
cat << LAUNCHER > "$HOME/.local/bin/acer-control-center"
#!/usr/bin/env bash
exec /usr/bin/python3 "$DIR/src/main.py" "\$@"
LAUNCHER
chmod +x "$HOME/.local/bin/acer-control-center"
echo "Installed CLI launcher: $HOME/.local/bin/acer-control-center"

mkdir -p "$HOME/.local/share/applications"
mkdir -p "$HOME/.local/share/icons/hicolor/128x128/apps"

cp "$DIR/assets/icon.png" "$HOME/.local/share/icons/hicolor/128x128/apps/acer-control-center.png"

cat << ENTRY > "$HOME/.local/share/applications/com.acer.ControlCenterLinux.desktop"
[Desktop Entry]
Name=Acer Control Center
Comment=Fan control, power modes, keyboard light and battery charge limits
Exec="$HOME/.local/bin/acer-control-center"
Icon=acer-control-center
Terminal=false
Type=Application
Categories=System;Settings;HardwareSettings;
Keywords=acer;fan;speed;control;center;clevo;temperature;keyboard;battery;
StartupNotify=true
ENTRY

update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true

echo "Done. Open 'Acer Control Center' from the app menu or run 'acer-control-center'."
