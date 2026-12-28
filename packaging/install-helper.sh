#!/usr/bin/env bash
# Install the root helper. The code is copied to a root-owned directory, so a
# user-writable checkout never runs with root privileges.
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
    echo "Run with sudo." >&2
    exit 1
fi

src="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest=/usr/local/lib/acer-control-center

for service in tailord tccd; do
    if systemctl is-active --quiet "$service"; then
        echo "$service is running and also controls the fans. Stop it first:" >&2
        echo "  sudo systemctl disable --now $service" >&2
        exit 1
    fi
done

for package in hw helper; do
    install -d -m 0755 "$dest/$package"
    install -m 0644 "$src/src/$package"/*.py "$dest/$package/"
done
install -m 0644 "$src/packaging/acer-control-center-helper.service" /etc/systemd/system/

# Fan RPM is read through ec_sys, which stays read-only unless asked otherwise.
# Some kernels, Fedora's among them, are built without it.
if modprobe ec_sys; then
    echo ec_sys > /etc/modules-load.d/acer-control-center.conf
else
    rm -f /etc/modules-load.d/acer-control-center.conf
    echo "ec_sys is not available, so fan RPM will show --." >&2
fi

systemctl daemon-reload
systemctl enable acer-control-center-helper.service
systemctl restart acer-control-center-helper.service

group=wheel
getent group wheel >/dev/null || group=sudo
echo "Helper installed. Members of the '$group' group are able to use it."
