Debian 13 + KDE Plasma, with a single double-click for Windows, Android and other Linux software.

## Download
**On Windows, the easy way:** download `PontisBuilder.exe` only, double-click it, then click "Create the ISO". It downloads the parts, joins them and checks the result. Windows may warn that the publisher is unknown (the program is not signed): choose "More info", then "Run anyway".

**By hand:**
The ISO exceeds GitHub's 2 GB limit, so it is split into parts. Download **all** the `pontis-os-amd64.iso.part*` files, then join them.

- Windows (Command Prompt, not PowerShell): `copy /b pontis-os-amd64.iso.part00+pontis-os-amd64.iso.part01 pontis-os-amd64.iso`
- Linux and macOS: `cat pontis-os-amd64.iso.part* > pontis-os-amd64.iso`

Then check the SHA-256 checksum (`certutil -hashfile pontis-os-amd64.iso SHA256` on Windows).

## What's new
- **NVIDIA**: if an NVIDIA card is detected, the proprietary driver is installed by the installer (offline, packages are on the ISO) so it is ready at first boot. Old cards keep the free driver; with Secure Boot on, the free driver is kept.
- **Pontis Apps hub**: one window listing every installed application, whichever system it comes from (Windows, Android, Debian, Fedora, Arch, Flatpak, AppImage), with Open and Uninstall buttons. Drop a file on it to install.
- **Isolation**: Windows programs (one Wine prefix each) and AppImages run in a bubblewrap sandbox that cannot see your personal files, only their own data and the shared `Pontis-Partage` folder.
- **Theme**: dark or light, with a choice of accent colour, from the hub.

## Good to know
Preview version: it is built automatically, but it has not been booted or tested on a real machine. Android still depends on the graphics card; macOS support is very limited.

Live session: user `user`, password `live`.

Pontis OS is under GPL-3.0. Debian packages keep their own licenses, and their sources are available at https://sources.debian.org. Some firmware is not free.
