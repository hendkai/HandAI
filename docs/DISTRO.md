# HandAI OS for H700 handhelds

The target experience is direct boot into the HandAI cockpit: no desktop,
emulator frontend, or login prompt. The physical controls own the interface.

## What “dedicated distribution” means

HandAI builds its own Buildroot root filesystem, packages, init policy,
configuration, cockpit, diagnostics, and persistent data layout. For the stable
RG35xxSP image, it deliberately reuses the verified low-level boot layout,
kernel, initramfs, and matching vendor support from a pinned official KNULLI
image. Replacing those board-specific components without UART validation would
make the image less reliable, not more independent.

An experimental mainline SPL/U-Boot build exists as a separate
`UNTESTED-DO-NOT-FLASH` artifact until cold-boot testing proves it.

## Buildroot external tree

```text
handai-os/
  Config.in
  external.mk
  external.desc
  configs/
    rg35xxsp_handai_remote_defconfig
    rg35xxsp_handai_defconfig
    qemu_aarch64_handai_defconfig
  package/handai/
  board/
    rg35xxsp/
    qemu/
```

The image includes Python, tmux, OpenSSH, SDL2/KMSDRM, networking, Bluetooth,
PipeWire/ALSA, Tailscale, QR rendering, certificates, whisper.cpp, and the
HandAI application. The full variant also includes local agent runtime support;
the recommended remote variant keeps heavy agents on a development machine.

## Boot and persistence

BusyBox init mounts the persistent data partition before networking and agent
services. `S99handai` owns the console and respawns the cockpit when it exits.
The relevant persistent paths live below `/data/handai`, including:

- CLI homes and OAuth state;
- device definitions and credentials;
- local agent installations;
- skills and voice models;
- application updates and rollback releases;
- user preferences and diagnostics.

The factory application remains immutable under `/opt/handai`.

## Image construction

`scripts/build-image.sh`:

1. downloads the pinned official RG35xxSP template when missing;
2. verifies its SHA-256 digest;
3. builds the selected Buildroot target on a native Linux filesystem;
4. imports only the matching kernel modules and firmware required by the pinned
   kernel;
5. generates the branded boot resources and HandAI SquashFS;
6. preserves the proven GPT and cold-boot layout;
7. creates a fresh `handai-data` ext4 partition.

On first boot, the data partition expands to the end of the actual SD card.

```bash
VARIANT=remote bash scripts/build-image.sh
```

The result is `buildroot/output/images/sdcard.img`. The large verified template
is gitignored and never published from the source tree.

Always audit the result:

```bash
bash scripts/audit-image.sh buildroot/output/images/sdcard.img
```

## Variants

| Defconfig | Local runtime | Purpose |
|---|---:|---|
| `rg35xxsp_handai_remote_defconfig` | No | Recommended remote cockpit |
| `rg35xxsp_handai_defconfig` | Yes | Local and remote providers |
| `qemu_aarch64_handai_defconfig` | Test stubs | Hardware-free CI and development |

The remote image is the practical target for 1 GB RAM: builds and agent
processes run on the devbox or cloud host while the handheld handles discovery,
input, status, and session control.

## Input and display

The shipped frontend reads SDL GameController and evdev input directly. SDL
renders the 640×480 logical canvas through KMSDRM without a desktop stack. The
curses frontend remains available for serial consoles and QEMU.

## Networking

The startup script detects the wireless interface, applies an optional
board-specific hook, starts `wpa_supplicant` with persistent configuration, and
records the selected interface for the cockpit. `scripts/wifi-preflight.sh`
reports interfaces, rfkill state, loaded modules, firmware, `iw` state, and scan
results when hardware diagnosis is needed.

## Flashing

On native Linux:

```bash
bash scripts/flash.sh /path/to/sdcard.img /dev/sdX
```

The script requires exact target confirmation and rejects common system disks
and non-removable devices. On Windows, use balenaEtcher or Rufus.

Flashing destroys the selected card. Resolve and verify the device before
confirming.

## Hardware-dependent validation

Before declaring a new low-level image stable, verify on the actual handheld:

- cold boot and warm reboot;
- display output and rotation;
- all gamepad buttons and lid events;
- Wi-Fi and Bluetooth;
- speaker, microphone, and volume controls;
- battery state, suspend, and resume.

Application-only updates do not modify these low-level components. See
[UPDATES.md](UPDATES.md).
