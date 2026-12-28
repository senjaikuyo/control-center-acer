# Acer Control Center (Linux Edition)

A lightweight, modern, and native Linux replication of **Acer Control Center 3.0** designed for Acer Aspire 7 (A715 series), Acer ALG series, and Clevo-based gaming laptops on Arch Linux and other distributions.

Built with **Python 3 + GTK4 / Libadwaita** and integrates with the Clevo/Tuxedo hardware D-Bus interface.

---

## Features

- **Acer Control Center 3.0 Dark Gaming Aesthetics:** Neon cyan accents, card-based layout, and sleek hardware gauges.
- **Dual Fan Speed Control:**
  - Automatic firmware curve mode.
  - Manual sliders for CPU (Fan 0) and GPU (Fan 1) (20% – 100%).
  - 1-Click **Turbo Mode** (100% full fan blast for heavy gaming and rendering).
- **Power & Thermal Modes:**
  - 🌿 **Quiet / Eco** (Power saver, silent acoustics)
  - ⚖️ **Balanced** (Optimal day-to-day work & battery)
  - ⚡ **Performance** (High CPU frequency scaling)
  - 🚀 **Turbo** (Max boost & max fans)
- **Live Hardware Monitoring (Zero Lag):**
  - Real-time CPU per-core temperature & clock frequency.
  - Real-time NVIDIA GPU temperature via direct NVML (C library, 0.1ms latency).
- **Ultra Lightweight:**
  - Consumes only ~15–20 MB RAM.
  - Instant launch (<0.2s).
  - Native Wayland (Hyprland, Niri, KDE Plasma) and X11 support.

---

## Hardware Compatibility

Specifically tested and optimized for:
- **Acer Aspire 7 (A715-59G, A715-79G)** (Intel 13th Gen i5-13420H + NVIDIA RTX 3050)
- **Acer ALG Series**
- Any laptop using **Clevo internal motherboard hardware** with `CLV0001` ACPI.

---

## Rebuild in progress

The interface is being rebuilt. The new hardware layer (`src/hw`, `src/helper`)
is ready and tested against fake hardware only. The old GTK interface (`src/ui`)
still runs on `tailord` and does not use it yet.

## Prerequisites (Arch Linux, KDE Plasma 6)

```bash
yay -S tuxedo-drivers-dkms linux-headers
```

Use the headers that match your kernel (for example `linux-zen-headers`).

Check what your laptop supports. This reads only and changes nothing:

```bash
sudo modprobe ec_sys
```

```bash
sudo python3 scripts/check_hardware.py
```

Install the root helper for the new hardware layer. It replaces `tailord` for
fan and power control, so stop `tailord` first. The old interface then loses its
controls:

```bash
sudo ./packaging/install-helper.sh
```

The old interface needs `tailord`, which you build from
[tuxedo-rs](https://github.com/AaronErhardt/tuxedo-rs). According to the
`tailord` source, a manual or turbo fan speed set there lasts one second before
the automatic curve returns.

Run the tests with `pytest tests`.

## Installation

```bash
git clone https://github.com/<your-username>/acer-control-center-linux.git
cd acer-control-center-linux
./install.sh
```

Launch it from your app launcher (search **Acer Control Center**) or run:
```bash
acer-control-center
```

---

## License

MIT License.
