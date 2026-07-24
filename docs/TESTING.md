# Testing HandAI without repeatedly flashing hardware

Most HandAI logic is independent of the H700 board. Testing is split into three
levels.

```text
Level 1  Core and host integration   Python / local tmux   seconds
Level 2  Complete userland boot      QEMU aarch64          minutes
Level 3  H700 hardware acceptance    RG35xxSP              manual/device
```

## Level 1: host tests

```bash
make test
make check
make demo
```

`make demo` uses offline fake providers and exercises New Session, provider
selection, tmux attach/detach, input, session inventory, reattach, and kill.
No provider account is required.

The test suite also covers configuration validation, routing, session naming,
remote parsing, phone-keyboard cookie and CSRF behavior, safe archive
extraction, updater verification, audio parsing, and UI helper logic.

## Level 2: QEMU aarch64

The QEMU target uses a mainline kernel for the `virt` machine. It boots the same
Buildroot userland, init service, package layout, and cockpit without requiring
vendor H700 blobs.

```bash
bash scripts/build-qemu.sh
```

Or build manually:

```bash
git clone --depth 1 --branch 2026.05.1 \
  https://gitlab.com/buildroot.org/buildroot.git
cd buildroot
make BR2_EXTERNAL=/path/to/HandAI/handai-os qemu_aarch64_handai_defconfig
make -j"$(nproc)"
/path/to/HandAI/handai-os/board/qemu/run-qemu.sh output/images
```

Arrow keys, Enter, and Backspace operate the serial cockpit. This level verifies
Boot-to-Cockpit respawn, real init environment, tmux persistence across reboot,
the `/opt/handai` package layout, and the complete Buildroot composition.

`.github/workflows/nightly-qemu.yml` builds and boots this target on a schedule
and through manual dispatch. Failure logs are uploaded as workflow artifacts.

## Level 3: real RG35xxSP hardware

Only real hardware can validate:

- SPL/U-Boot, kernel, DTB, initramfs, and vendor graphics stack;
- framebuffer rotation and physical 640×480 output;
- gamepad event numbers and lid behavior;
- Wi-Fi and Bluetooth radio/firmware behavior;
- battery reporting, suspend, and resume.

After boot, **Settings → Hardware Acceptance Report** writes a machine-readable
report to `/data/handai/hardware-report-*.json`. The same report is available
over SSH:

```bash
handai-hardware-report
```

Required failures return exit code 1. Battery and lid sensors are warnings
because kernel revisions may expose them under different names.

## Image audit

Every hardware image should pass:

```bash
bash scripts/audit-image.sh /path/to/sdcard.img
```

The audit verifies the proven cold-boot region, GPT layout, SquashFS content,
launcher, update support, diagnostics, required modules and firmware, boot
artwork, and persistent data filesystem.
