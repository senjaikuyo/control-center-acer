# Acer Control Center for Linux

The Windows Control Center of Acer (Clevo) laptops, rebuilt for Arch Linux with
KDE Plasma: system monitor, power modes, fan control, keyboard light and battery
charge limits.

It has not been tested on a real laptop yet.

## Install

**1. On Windows**, paste this into PowerShell. It puts `cc-utama.zip` on your
Desktop. Copy that file to the Downloads folder of your Arch system.

```powershell
$d = (Get-AppxPackage CLEVOCO.FnhotkeysandOSD).InstallLocation + "\FnKey\CC40"; Copy-Item "$d\CC40.exe", "$d\KBLED.dll" $env:TEMP; Compress-Archive "$env:TEMP\CC40.exe", "$env:TEMP\KBLED.dll" "$HOME\Desktop\cc-utama.zip" -Force
```

**2. Turn Secure Boot off** in the BIOS.

**3. On Arch**, run this one line:

```bash
sudo pacman -S --needed git && git clone https://github.com/senjaikuyo/control-center-acer && control-center-acer/install.sh
```

Then open **Acer Control Center** from the app menu. Press Esc to leave full
screen. To update later, run `git pull` and `./install.sh` in that folder.

## Good to know

- The installer asks before it adds TUXEDO's driver with the brand check
  removed. The original driver does not load on this laptop, and TUXEDO has not
  tested the changed one.
- Swap Win-Fn and Override Boot Effect do not work. Custom fan mode sets one
  fixed speed per fan.
- Extra keyboard effects need a 3 zone RGB keyboard.
- Something missing? Run `sudo python3 scripts/check_hardware.py` and report
  the output.

## Development

`pytest tests`. License: MIT.
