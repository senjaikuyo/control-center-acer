#!/usr/bin/env bash
# Set up Acer Control Center on Arch, Ubuntu, Debian or Fedora. Run as your normal user.
# Usage: ./install.sh [/path/to/cc-utama.zip]
# Running it again updates an existing install.
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
APP="$DATA/acer-control-center"

say() { printf '\n==> %s\n' "$*"; }
stop() { printf 'Error: %s\n' "$*" >&2; exit 1; }

[[ $EUID -ne 0 ]] || stop "run this without sudo. It asks for your password itself."
if command -v pacman >/dev/null; then distro=arch
elif command -v apt-get >/dev/null; then distro=debian
elif command -v dnf >/dev/null; then distro=fedora
else stop "this installer supports Arch, Ubuntu, Debian and Fedora."
fi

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

say "Installing packages"
venv=no
case $distro in
arch)
    kernel="$(cat "/usr/lib/modules/$(uname -r)/pkgbase" 2>/dev/null)" \
        || stop "restart the computer first (the kernel was updated), then run this again."
    sudo pacman -S --needed base-devel git python pyside6 qt6-declarative wireplumber util-linux dkms "$kernel-headers" \
        || stop "pacman failed. Run 'sudo pacman -Syu', restart, then run this again."
    ;;
debian)
    sudo apt-get update
    sudo apt-get install -y git python3 dkms build-essential "linux-headers-$(uname -r)" wireplumber rfkill \
        || stop "apt failed. Run 'sudo apt upgrade', restart, then run this again."
    if apt-cache show python3-pyside6.qtquick >/dev/null 2>&1; then
        sudo apt-get install -y python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtqml \
            python3-pyside6.qtquick python3-pyside6.qtwidgets qml6-module-qtquick qml6-module-qtquick-window \
            || stop "apt failed. See the messages above."
    else
        # Older releases have no PySide6 package: it comes from PyPI into its own folder.
        venv=yes
        sudo apt-get install -y python3-venv libegl1 libgl1 libfontconfig1 libdbus-1-3 libxkbcommon-x11-0 \
            libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 \
            || stop "apt failed. See the messages above."
    fi
    ;;
fedora)
    sudo dnf install -y git python3 dkms gcc make "kernel-devel-$(uname -r)" python3-pyside6 qt6-qtdeclarative \
            wireplumber util-linux \
        || stop "dnf failed. Run 'sudo dnf upgrade', restart, then run this again."
    ;;
esac

python=/usr/bin/python3
if [[ $venv == yes ]]; then
    say "Installing PySide6"
    /usr/bin/python3 -m venv "$APP/venv"
    "$APP/venv/bin/pip" install --quiet PySide6-Essentials || stop "PySide6 did not install. See above."
    python="$APP/venv/bin/python"
fi

driver_installed() {
    if [[ $distro == arch ]]; then
        pacman -Qq tuxedo-drivers-clevo-dkms >/dev/null 2>&1 \
            || pacman -Qq tuxedo-drivers-nocompatcheck-dkms >/dev/null 2>&1
    else
        dkms status -k "$(uname -r)" 2>/dev/null | grep -q '^tuxedo-drivers-clevo-dkms[/,].*installed'
    fi
}

if ! driver_installed; then
    # TUXEDO's own package has modules with the same names.
    if [[ $distro != arch ]] && dkms status 2>/dev/null | grep -q '^tuxedo-drivers[/,]'; then
        stop "remove TUXEDO's tuxedo-drivers package first, then run this again."
    fi
    say "Hardware driver"
    cat <<'NOTE'
The fans and the keyboard need TUXEDO's kernel driver. It refuses to load on
other brands, so it is installed here with that check removed. TUXEDO has not
tested it on your laptop. Use it at your own risk.
NOTE
    if mokutil --sb-state 2>/dev/null | grep -q enabled; then
        echo "Secure Boot is on. Turn it off in the BIOS, or the driver will not load."
    fi
    answer=""
    read -rp "Install the driver? [y/N] " answer || true
    [[ $answer == [yY]* ]] || stop "stopped. The app cannot work without the driver."
    build="$(mktemp -d)"
    if [[ $distro == arch ]]; then
        cp "$DIR/packaging/driver/PKGBUILD" "$DIR/packaging/driver/dkms-tree.sh" "$build/"
        (cd "$build" && makepkg -si) || stop "the driver did not install. See the messages above."
    else
        # The PKGBUILD is the one place that names the source and its version.
        read -r name version url commit < <(. "$DIR/packaging/driver/PKGBUILD"
            echo "$pkgname $pkgver $url.git ${source[0]##*commit=}")
        git init -q "$build/source"
        git -C "$build/source" fetch -q --depth 1 "$url" "$commit" || stop "could not download the driver."
        git -C "$build/source" checkout -q FETCH_HEAD
        bash "$DIR/packaging/driver/dkms-tree.sh" "$build/source" "$build/tree" "$name" "$version" \
            || stop "the driver source changed, so it was not installed."
        sudo rm -rf "/usr/src/$name-$version"
        sudo cp -r "$build/tree" "/usr/src/$name-$version"
        sudo dkms install "$name/$version" || stop "the driver did not install. See the messages above."
    fi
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
exec "$python" "$APP/app/main.py" "\$@"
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

group=wheel
getent group wheel >/dev/null || group=sudo
if ! id -nG | grep -qw "$group"; then
    say "One more step: your user is not in the $group group, so the app cannot reach the helper."
    echo "Run: sudo usermod -aG $group $USER   then log in again."
fi

if [[ $reboot == yes ]]; then
    say "Done. Restart the computer, then open 'Acer Control Center' from the app menu."
    echo "If the fans still do not show, turn Secure Boot off."
else
    say "Done. Open 'Acer Control Center' from the app menu."
fi
