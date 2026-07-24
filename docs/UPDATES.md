# HandAI application updates

HandAI can update its cockpit, integrations and bundled Python assets without
rewriting the SD card. Open **Settings -> Software Update -> Check GitHub for
update**. The device downloads the ready-made bundle from the rolling `edge`
release, verifies its declared size and SHA-256 checksum, unpacks it into a new
version directory and atomically switches the active symlink.

## Storage and rollback

Updates live on the persistent data partition:

```text
/data/handai/updates/
  current -> releases/edge-<commit>
  previous -> releases/edge-<older-commit>
  releases/
```

The immutable `/opt/handai` copy inside the flashed image remains the factory
fallback. If an updated application exits with a startup error, the launcher
tries `previous`; if no valid previous release exists, it starts the factory
copy. A manual rollback is available in the same menu.

User configuration, credentials, downloaded voice models and agent
installations are not part of the update archive and are not overwritten.

## Release channel and custom repository

The default manifest is:

```text
https://github.com/hendkai/HandAI/releases/download/edge/handai-update.json
```

Set `HANDAI_UPDATE_URL` in the device environment to use a compatible manifest
from a fork or private update service. Both manifest and package URLs must use
HTTPS. The manifest format is:

```json
{
  "format": 1,
  "version": "edge-0123456789ab",
  "package_url": "https://example.invalid/handai-update.tar.gz",
  "sha256": "<64 lowercase hexadecimal characters>",
  "size": 123456,
  "notes": "Short release note"
}
```

Packages are limited to 64 MiB. Absolute paths, path traversal, symlinks,
hardlinks and device files are rejected before extraction.

## What still requires flashing

This mechanism deliberately updates only the HandAI application. Changes to the
kernel, bootloader, firmware, base libraries or partition layout still require
a complete SD image. A truly atomic full-system update would need a future A/B
root-filesystem layout.

## Building a bundle locally

```bash
bash scripts/build-update-bundle.sh edge-local dist \
  https://example.invalid/releases/download/edge
```

The `Release update bundle` GitHub Actions workflow performs the same operation:
every relevant push to `main` refreshes the rolling `edge` release, while a
`v*` tag creates a normal versioned GitHub release.
