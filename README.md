<div align="center">

<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/apps/pontis.svg" width="112" alt="Pontis OS logo">

# Pontis OS

**One Linux desktop, apps from everywhere.**<br>
Debian 13 + KDE Plasma, with one double-click for Windows, Android and other Linux software.

[![Latest release](https://img.shields.io/github/v/release/Gmo657/pontis-os?label=download&color=2ec4b6)](https://github.com/Gmo657/pontis-os/releases/latest)
[![ISO build](https://github.com/Gmo657/pontis-os/actions/workflows/iso.yml/badge.svg)](https://github.com/Gmo657/pontis-os/actions/workflows/iso.yml)
[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-1d3f72)](LICENSE)
![Base: Debian 13](https://img.shields.io/badge/base-Debian%2013-a80030)

🇫🇷 [Version française](README.fr.md)

<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-ms-dos-executable.svg" width="56" alt="EXE">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-msi.svg" width="56" alt="MSI">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.android.package-archive.svg" width="56" alt="APK">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.debian.binary-package.svg" width="56" alt="DEB">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-rpm.svg" width="56" alt="RPM">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-pontis-pacman.svg" width="56" alt="Arch">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.flatpak.svg" width="56" alt="Flatpak">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.appimage.svg" width="56" alt="AppImage">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-apple-diskimage.svg" width="56" alt="macOS">

</div>

![Pontis OS wallpaper](artwork/splash.png)

## ⬇️ Download

**[Get the latest release](https://github.com/Gmo657/pontis-os/releases/latest)**

| Your computer | What to do |
|---|---|
| 🪟 **Windows** | Download `PontisBuilder.exe`, open it and click the single big button. It downloads the parts, joins them and checks the result (about 7 GB free). If Windows warns about an unknown publisher, choose *More info > Run anyway*. |
| 🐧 **Linux / 🍏 macOS** | Download every `.part*` file, then run `cat pontis-os-amd64.iso.part* > pontis-os-amd64.iso` |

🔑 Live session: user `user`, password `live`.

> **⚠️ Preview release.** The ISO is built automatically and Pontis Builder has been tested on Windows. The system itself (boot, installation, Android apps) was not fully tested before publication. The interface of Pontis OS is currently in French.

## 🖱️ Double-click anything

| | File | Powered by | What to expect |
|:-:|---|---|---|
| <img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-ms-dos-executable.svg" width="28" alt="EXE"> | `.exe`, `.msi` | Wine | Works for many programs; some games and anti-cheat fail |
| <img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.android.package-archive.svg" width="28" alt="APK"> | `.apk` | Waydroid | Android is downloaded on first use; ARM-only apps often fail on PCs |
| <img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.debian.binary-package.svg" width="28" alt="DEB"> | `.deb` | APT | Ubuntu packages may have missing dependencies |
| <img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-rpm.svg" width="28" alt="RPM"> | `.rpm` | Distrobox (Fedora) | Needs internet; slow the first time |
| <img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-pontis-pacman.svg" width="28" alt="Arch"> | `.pkg.tar.zst` | Distrobox (Arch) | Same as above |
| <img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.flatpak.svg" width="28" alt="Flatpak"> | `.flatpak`, `.flatpakref` | Flatpak | Reliable |
| <img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.appimage.svg" width="28" alt="AppImage"> | `.AppImage` | Native | Reliable |
| <img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-apple-diskimage.svg" width="28" alt="macOS"> | `.dmg`, `.pkg` | 7-Zip + Darling | **Very limited.** Darling is not included; almost no graphical app runs |
| 📱 | `.ipa` (iPhone) | none | Not supported |

## 📦 A friendly installer

No terminal: a window asks for confirmation, shows progress and tells you whether it worked.

![Installer window: in progress, success and error](docs/fenetre-installation.png)

## 💻 Try it

Start in a virtual machine (VirtualBox, virt-manager) with 4 GB of RAM or more (8 GB to try Android in the live session). For a USB stick, use balenaEtcher or Ventoy. The Calamares installer is included.

- 🔒 With the custom (`perso`) kernel, turn **Secure Boot** off.
- 🪟 Android needs a Wayland session (the default). It may fail in some virtual machines or with NVIDIA cards.
- ⌨️ Swiss and Portuguese keyboard layouts, switch with Alt+Shift.
- 🛡️ Compatibility layers are not sandboxes: a malicious `.exe` can touch your files.

## 🛠️ Build it yourself

**On GitHub:** *Actions > Construire l'ISO > Run workflow*.

| Option | Meaning |
|---|---|
| `noyau: debian` | Debian's signed kernel (recommended) |
| `noyau: perso` | Kernel compiled with our options; takes hours, not yet built successfully |
| `publier` | Publish a release (version read from `config/includes.chroot/etc/pontis/version`) |
| `supprimer_anciennes` | Delete older releases after publishing |

**On a Linux machine with Docker** (about 40 GB free, result in `out/`):

```bash
docker run --rm --privileged -e NOYAU=debian -v "$PWD:/src" debian:trixie bash /src/build.sh
```

## 📜 Components and licenses

Pontis OS is distributed under the GNU GPLv3. It assembles free software projects, each under its own license.

| Component | Role | License |
|---|---|---|
| Linux 6.12 | Kernel | GPL-2.0 |
| Debian 13 (trixie) | Base system | Free licenses (GPL, LGPL, MIT, Apache-2.0, BSD) |
| KDE Plasma, SDDM, Konsole, Dolphin | Desktop and tools | GPL-2.0+ and LGPL-2.1+ |
| Calamares | Installer | GPL-3.0+ |
| live-build | ISO builder | GPL-3.0+ |
| Wine | Windows programs | LGPL-2.1+ |
| Waydroid | Android container | GPL-3.0 |
| Android (AOSP) | System image downloaded on first use | Apache-2.0, with parts under other licenses |
| Distrobox | Fedora and Arch containers | GPL-3.0 |
| Podman | Container engine | Apache-2.0 |
| Flatpak and Flathub | Sandboxed apps | LGPL-2.1+ (Flathub is a third-party service) |
| 7-Zip | `.dmg` and `.pkg` extraction | LGPL-2.1+, with the unRAR restriction |
| Firefox ESR | Web browser | MPL-2.0 |
| Darling | macOS layer, not included | GPL-3.0 |

The ISO also contains some non-free hardware firmware. None of these projects is affiliated with or endorses Pontis OS. Android and other trademarks belong to their owners.
