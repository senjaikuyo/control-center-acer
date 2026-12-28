#!/usr/bin/env bash
# Turn a tuxedo-drivers checkout into a DKMS source tree for Clevo laptops.
# Usage: dkms-tree.sh <checkout> <target> <name> <version>
set -euo pipefail
checkout=$1 target=$2 name=$3 version=$4

mkdir -p "$target"
cp -r "$checkout/src/." "$target/"

# Remove the vendor check, and stop if upstream changed and it did not apply.
check="$target/tuxedo_compatibility_check/tuxedo_compatibility_check.c"
sed -i '/^bool tuxedo_is_compatible(void) {$/a\\treturn true;' "$check"
grep -A1 -x 'bool tuxedo_is_compatible(void) {' "$check" | grep -qx $'\treturn true;'

printf '%s\n' 'obj-m += tuxedo_keyboard.o clevo_acpi.o clevo_wmi.o' \
    'obj-y += tuxedo_compatibility_check/ tuxedo_io/' > "$target/Kbuild"

# module name : folder inside the source
modules=(tuxedo_compatibility_check:tuxedo_compatibility_check tuxedo_keyboard:
         clevo_acpi: clevo_wmi: tuxedo_io:tuxedo_io)
{
    echo "PACKAGE_NAME=$name"
    echo "PACKAGE_VERSION=$version"
    echo 'AUTOINSTALL=yes'
    for i in "${!modules[@]}"; do
        echo "BUILT_MODULE_NAME[$i]=${modules[$i]%:*}"
        echo "BUILT_MODULE_LOCATION[$i]=${modules[$i]#*:}"
        echo "DEST_MODULE_LOCATION[$i]=/kernel/lib/"
    done
} > "$target/dkms.conf"
