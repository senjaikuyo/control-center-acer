# Acer Control Center for Linux

The Windows Control Center of Acer (Clevo) laptops, rebuilt for Linux: system
monitor, power modes, fan control, keyboard light and battery charge limits.

It has not been tested on a real laptop yet.

## Supported laptops

This is an estimate, because no model has been tested with this app.

| Laptop | Expectation |
|---|---|
| Acer Aspire 7 A715-59G | Likely. [Another project](https://github.com/ZarXD/acer-control-center) reports that the same driver works on it. Acer lists a 1 zone RGB keyboard, so expect Static and Breathe only. |
| Acer Aspire 7 A715-79G | Unknown. [Another project](https://github.com/shrey457/Acer-Control-Center) supports it with a different method. |
| Other Clevo laptops | Possible. |
| Acer Nitro and Predator, ASUS, Lenovo, HP, Dell, MSI | No. Their hardware is different. |

To check yours, run this on Linux. Any output means the laptop has the Clevo
interface.

```bash
ls /sys/bus/acpi/devices /sys/bus/wmi/devices | grep -iE "CLV0001|ABBC0F6B"
```

## Install

Turn Secure Boot off in the BIOS. Then run the line for your system.

Arch:

```bash
sudo pacman -S --needed --noconfirm git && git clone https://github.com/senjaikuyo/control-center-acer && control-center-acer/install.sh
```

Ubuntu 24.04 or newer:

```bash
sudo apt update && sudo apt install -y git && git clone https://github.com/senjaikuyo/control-center-acer && control-center-acer/install.sh
```

Fedora:

```bash
sudo dnf install -y git && git clone https://github.com/senjaikuyo/control-center-acer && control-center-acer/install.sh
```

It asks for your password, installs everything and opens the app. Press Esc to
leave full screen. To update later, run `git pull` and `./install.sh` in that
folder.

## Good to know

- The installer adds TUXEDO's driver with the brand check removed. The original
  driver does not load on this laptop, and TUXEDO has not tested the changed
  one. It replaces the `tuxedo-drivers-dkms` package if you have it.
- The blue light filter needs KDE Plasma or GNOME. The touchpad switch needs
  GNOME, or KDE Plasma on Wayland.
- Swap Win-Fn and Override Boot Effect do not work. Custom fan mode sets one
  fixed speed per fan.
- Extra keyboard effects need a 3 zone RGB keyboard.
- On Fedora the fan RPM shows `--`, because its kernel lacks `ec_sys`. Fan
  control does not depend on it.
- Something missing? Run `sudo python3 scripts/check_hardware.py` and report
  the output.

## Development

`pytest tests`. License: MIT.

The pictures in `artwork/` come from the vendor's Windows Control Center. They
belong to their owner, and the MIT license does not cover them.
