<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="artwork/pulsar/logo/P1-blanc.svg">
  <img src="artwork/pulsar/logo/P1-noir.svg" width="112" alt="Pontis OS logo">
</picture>

# Pontis OS

**One Linux desktop, apps from everywhere.**<br>
With Pulsar on Debian 13, a single double-click opens Windows, Android and other Linux software.

[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-1d3f72)](LICENSE)
![Base: Debian 13](https://img.shields.io/badge/base-Debian%2013-a80030)

<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-ms-dos-executable.svg" width="56" alt="EXE">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-msi.svg" width="56" alt="MSI">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.android.package-archive.svg" width="56" alt="APK">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.debian.binary-package.svg" width="56" alt="DEB">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-rpm.svg" width="56" alt="RPM">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-pontis-pacman.svg" width="56" alt="Arch">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.flatpak.svg" width="56" alt="Flatpak">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-vnd.appimage.svg" width="56" alt="AppImage">&nbsp;&nbsp;<img src="config/includes.chroot/usr/share/icons/Pontis/scalable/mimetypes/application-x-apple-diskimage.svg" width="56" alt="macOS">

</div>

![QuickSearch running on Pulsar in a Debian 13 test session](docs/pulsar.png)

[Reprendre le projet — décisions, état des tests et prochaine étape sur Mac](REPRISE.md)

## What it is

Pontis OS is a personal Linux distribution built on Debian 13 with the Pulsar desktop. The idea is simple: one desktop that runs software written for other systems, with no setup and no compatibility jargon. You double-click a file, Pontis OS picks the right engine, and a plain window tells you what is happening.

## Double-click anything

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

## Pontis Apps hub

One window lists everything installed on the machine, grouped by origin: Windows, Android, Debian, Fedora, Arch, Flatpak and AppImage. From it you can open or uninstall an application, install a file (click or drop it on the window), switch between a dark and a light theme and pick an accent colour.

## Isolation

| Origin | Isolation |
|---|---|
| Windows (Wine) | Own Wine prefix per program, inside a bubblewrap sandbox: no access to your personal files, only to its own data and `~/Pontis-Partage` |
| AppImage | Same sandbox, with a private home folder |
| Flatpak | Flatpak sandbox |
| Android | Separate Waydroid container |
| Debian packages | None: they are system packages |
| Fedora and Arch packages | Containers, but your home folder is shared |

The sandbox limits file access; it is not a guarantee against malware (the network is open and the system D-Bus is reachable).

## Desktop

Pontis provides the top bar, floating dock, widgets and QuickSearch in Python and GTK 3. The labwc Wayland compositor manages windows, input and displays. SDDM starts the session. Some packages still pull in KDE libraries.

- **Alt + Space** or **Super + Space** opens QuickSearch. Search results appear in a list. The Applications and Fichiers buttons open icon grids.
- **Super + A** opens Applications. **Super + E** opens Fichiers.
- **Super + Enter** opens the terminal. **Super + L** locks the screen.

QuickSearch scans up to 10,000 entries under the home directory, skipping hidden entries and symbolic links. The native desktop is under development. The dock animations in the [design prototype](artwork/pulsar/) are still exclusive to the prototype.

## Limits

- Compatibility layers are not sandboxes: a malicious `.exe` can touch your files.
- Android needs a Wayland session, and may fail in some virtual machines or with NVIDIA cards.
- The macOS layer is not included, and the iPhone format is not supported.
- No web browser is preinstalled: Firefox or Chromium is chosen at install time.

## Components and licenses

Pontis OS is distributed under the GNU GPLv3. It assembles free software projects, each under its own license.

| Component | Role | License |
|---|---|---|
| Linux 6.12 | Kernel | GPL-2.0 |
| Debian 13 (trixie) | Base system | Free licenses (GPL, LGPL, MIT, Apache-2.0, BSD) |
| labwc, SDDM, GTK 3, Thunar | Desktop and tools | GPL-2.0+ and LGPL-2.1+ |
| Calamares | Installer | GPL-3.0+ |
| Wine | Running `.exe` and `.msi` | LGPL-2.1+ |
| Waydroid | Android container | GPL-3.0 |
| Android (AOSP) | Android system image, downloaded on first use | Apache-2.0, with parts under other licenses |
| Distrobox | Fedora and Arch containers | GPL-3.0 |
| Podman | Container engine | Apache-2.0 |
| Flatpak and Flathub | Sandboxed apps | LGPL-2.1+ (Flathub is a third-party service) |
| 7-Zip | `.dmg` and `.pkg` extraction | LGPL-2.1+, with the unRAR restriction |
| Firefox ESR / Chromium (optional) | Web browser, chosen in the installer | MPL-2.0 / BSD |
| Darling | macOS layer, not included | GPL-3.0 |

Some hardware firmware is not free. None of these projects is affiliated with or endorses Pontis OS. Android and other trademarks belong to their owners.

## Updates

[Using Pontis Update, signing releases and testing on Apple Silicon](docs/updates.md)
