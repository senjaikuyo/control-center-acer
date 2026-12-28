# Acer Control Center (Linux Edition)

The Windows Control Center of Clevo based Acer laptops, rebuilt for Arch Linux
with KDE Plasma 6. Written in Python with PySide6 and QML.

It is tested against fake hardware and off-screen rendering only. It has not run
on a real laptop yet.

Target hardware: Acer Aspire 7 (A715-59G, A715-79G) with i5-13420H and RTX 3050,
and other laptops on a Clevo board.

## Pages

- **System:** CPU and GPU clock, temperature and load, power modes, fan control
  (automatic, maximum, custom per fan), memory and storage, Win key lock, Fn lock,
  touchpad, camera, airplane mode, lock lights, blue light filter, screen
  brightness and volume.
- **LED Keyboard:** colour, brightness, effects and a sleep timer.
- **FlexiCharger:** maximum, recommended (70 to 80 %) or custom charge limits.

## Differences from Windows

- Swap Win-Fn and Override Boot Effect are shown but cannot be used.
- There is no FlexiKey page.
- Custom fan control sets one fixed speed per fan, with no fan curve. Above
  90 °C the fans run automatically until they cool below 80 °C.
- Keyboard effects other than static and breathe need a 3 zone RGB keyboard.
- Fan RPM comes from the `ec_sys` kernel module, which the helper installer
  loads at every boot. Without it the RPM shows `--`.

## Install

### 1. Packages

```bash
sudo pacman -S --needed pyside6 qt6-declarative wireplumber util-linux
```

```bash
yay -S tuxedo-drivers-dkms linux-headers
```

Use the headers that match your kernel (for example `linux-zen-headers`).

Optional: `power-profiles-daemon` (the power modes also switch the system power
profile) and `nvidia-utils` (GPU readings).

### 2. Artwork

The window uses the pictures of your own Windows Control Center. They are not
part of this repository. While still on Windows, put `CC40.exe` and `KBLED.dll`
into a zip with PowerShell and keep that file:

```powershell
$app = (Get-AppxPackage CLEVOCO.FnhotkeysandOSD).InstallLocation
Compress-Archive "$app\FnKey\CC40\CC40.exe", "$app\FnKey\CC40\KBLED.dll" "$HOME\Desktop\cc-utama.zip"
```

### 3. Check the hardware

This reads only and changes nothing:

```bash
sudo modprobe ec_sys
```

```bash
sudo python3 scripts/check_hardware.py
```

### 4. Root helper

The helper does the fan, power, battery, camera and keyboard work. It refuses to
start next to `tailord` or `tccd`, so disable those first. Members of the `wheel`
group are able to use it.

```bash
sudo ./packaging/install-helper.sh
```

### 5. The window

```bash
./install.sh ~/Downloads/cc-utama.zip
```

Open **Acer Control Center** from the app menu, or run `acer-control-center`.
It starts in full screen. Press Esc for a normal window.

The text uses Segoe UI when that font is installed, and Noto Sans or Open Sans
otherwise.

## Development

```bash
pytest tests
```

`src/hw` reads and writes the hardware, `src/helper` is the root service,
`src/app` is the window. The old GTK interface in `src/ui` and `src/backend` is
no longer used.

## License

MIT License.
