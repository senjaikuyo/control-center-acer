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

systemctl daemon-reload
systemctl enable acer-control-center-helper.service
systemctl restart acer-control-center-helper.service

echo "Helper installed. Members of the 'wheel' group are able to use it."
