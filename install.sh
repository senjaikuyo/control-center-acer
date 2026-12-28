#!/usr/bin/env bash
# Set up Acer Control Center on Arch Linux. Run as your normal user.
# Usage: ./install.sh [/path/to/cc-utama.zip]
# Running it again updates an existing install.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APP="$DATA/acer-control-center"

say() { printf '\n==> %s\n' "$*"; }
stop() { printf 'Error: %s\n' "$*" >&2; exit 1; }

[[ $EUID -ne 0 ]] || stop "run this without sudo. It asks for your password itself."
command -v pacman >/dev/null || stop "this installer is for Arch Linux."

for service in tailord tccd; do
    if systemctl is-active --quiet "$service"; then
        stop "$service also controls the fans. Run: sudo systemctl disable --now $service"
    fi
done

# The pictures come from your Windows Control Center. Find them before
# anything gets installed.
zip=""
if [[ $# -gt 0 ]]; then
    zip="$1"
    [[ -e $zip ]] || stop "not found: $zip"
else
    for folder in "$(xdg-user-dir DOWNLOAD 2>/dev/null || true)" "$HOME/Downloads" "$HOME/Unduhan" "$DIR" "$PWD"; do
        if [[ -n $folder && -f $folder/cc-utama.zip ]]; then
            zip="$folder/cc-utama.zip"
            break
        fi
    done
fi
[[ -n $zip || -d $APP/assets/cc40 ]] \
    || stop "cc-utama.zip not found. Put it in your Downloads folder and run this again. See README.md."

kernel="$(cat "/usr/lib/modules/$(uname -r)/pkgbase" 2>/dev/null)" \
    || stop "restart the computer first (the kernel was updated), then run this again."

say "Installing packages"
sudo pacman -S --needed base-devel git python pyside6 qt6-declarative wireplumber util-linux dkms "$kernel-headers" \
    || stop "pacman failed. Run 'sudo pacman -Syu', restart, then run this again."

if ! pacman -Qq tuxedo-drivers-clevo-dkms >/dev/null 2>&1 \
        && ! pacman -Qq tuxedo-drivers-nocompatcheck-dkms >/dev/null 2>&1; then
    say "Hardware driver"
    cat <<'NOTE'
The fans and the keyboard need TUXEDO's kernel driver. It refuses to load on
other brands, so it is installed here with that check removed. TUXEDO has not
tested it on your laptop. Use it at your own risk.
NOTE
    answer=""
    read -rp "Install the driver? [y/N] " answer || true
    [[ $answer == [yY]* ]] || stop "stopped. The app cannot work without the driver."
    build="$(mktemp -d)"
    cp "$DIR/packaging/driver/PKGBUILD" "$build/"
    (cd "$build" && makepkg -si) || stop "the driver did not install. See the messages above."
    rm -rf "$build"
fi

dkms status -k "$(uname -r)" | grep -q '^tuxedo-drivers.*installed' \
    || stop "the driver did not build for this kernel. Look in /var/lib/dkms/ for make.log."

reboot=no
sudo modprobe -a clevo_acpi clevo_wmi tuxedo_io || reboot=yes

if [[ -n $zip ]]; then
    say "Copying the pictures from $zip"
    ACC_ASSETS="$APP/assets" /usr/bin/python3 "$DIR/scripts/extract_assets.py" "$zip"
fi

say "Installing the background helper"
sudo bash "$DIR/packaging/install-helper.sh"

say "Installing the app"
# A copy, so the app keeps working when this folder is moved or deleted.
rm -rf "$APP/app"
mkdir -p "$APP/app" "$HOME/.local/bin" "$DATA/applications" "$DATA/icons/hicolor/128x128/apps"
cp -r "$DIR/src/." "$APP/app/"
find "$APP/app" -name __pycache__ -type d -prune -exec rm -rf {} +
cp "$DIR/assets/icon.png" "$DATA/icons/hicolor/128x128/apps/acer-control-center.png"

cat << LAUNCHER > "$HOME/.local/bin/acer-control-center"
#!/usr/bin/env bash
exec /usr/bin/python3 "$APP/app/main.py" "\$@"
LAUNCHER
chmod +x "$HOME/.local/bin/acer-control-center"

cat << ENTRY > "$DATA/applications/com.acer.ControlCenterLinux.desktop"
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
update-desktop-database "$DATA/applications" 2>/dev/null || true

if ! id -nG | grep -qw wheel; then
    say "One more step: your user is not in the wheel group, so the app cannot reach the helper."
    echo "Run: sudo usermod -aG wheel $USER   then log in again."
fi

if [[ $reboot == yes ]]; then
    say "Done. Restart the computer, then open 'Acer Control Center' from the app menu."
    echo "If the fans still do not show, turn Secure Boot off."
else
    say "Done. Open 'Acer Control Center' from the app menu."
fi
