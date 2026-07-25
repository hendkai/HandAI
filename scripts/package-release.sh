#!/usr/bin/env bash
# Package a built HandAI image as a single compressed release asset.
#
#   sudo bash scripts/package-release.sh ~/handai-build/buildroot/output/images/sdcard.img v0.1.0
#   sudo RELEASE_NAME=HandAI-test.img bash scripts/package-release.sh sdcard.img v0.1.0 dist
#
# The image inherits the pinned vendor template, so the free space of the boot
# partition still carries the deleted vendor payload. That data is never read on
# the handheld, but it compresses badly and inflates the download from a few
# hundred megabytes to well over 2 GiB — past the GitHub release asset limit.
# This script therefore works on a copy, overwrites the free space of both
# writable partitions with zeros, re-audits, and compresses the result. File
# content, partition layout and the cold-boot region stay untouched.
#
# Root is required for the loop mounts. HOST_BIN must point at the Buildroot
# host tools when the image no longer sits next to them.
set -euo pipefail

IMAGE="${1:-}"
VERSION="${2:-}"
OUTPUT_DIR="${3:-dist}"
if [ -z "$IMAGE" ] || [ -z "$VERSION" ]; then
	echo "usage: package-release.sh <image> <version> [output-dir]" >&2
	echo "   e.g. sudo bash scripts/package-release.sh sdcard.img v0.1.0" >&2
	exit 2
fi
[ -f "$IMAGE" ] || { echo "no such image: $IMAGE" >&2; exit 2; }
[ "$(id -u)" = 0 ] || {
	echo "REFUSING: loop-mounting the partitions needs root; re-run with sudo." >&2
	exit 3
}

REPO="$(cd "$(dirname "$0")/.." && pwd)"
# -c safe.directory: under sudo the checkout usually belongs to another user.
COMMIT="$(git -C "$REPO" -c safe.directory="$REPO" rev-parse --short HEAD \
	2>/dev/null || echo unknown)"
# RELEASE_NAME, not NAME: WSL inherits a Windows NAME variable.
NAME="${RELEASE_NAME:-FLASH-THIS-HandAI-OS-RG35XXSP-$VERSION-$COMMIT.img}"
mkdir -p "$OUTPUT_DIR"
OUTPUT_DIR="$(cd "$OUTPUT_DIR" && pwd)"
OUT="$OUTPUT_DIR/$NAME"
echo ">> packaging $NAME"

# GitHub rejects release assets above 2 GiB.
ASSET_LIMIT=$((2 * 1024 * 1024 * 1024))
# Part of the pinned KNULLI RG35XXSP GPT layout, as in audit-image.sh.
BOOT_RESOURCE_OFFSET=$((147456 * 512))
BOOT_RESOURCE_SIZE=$((10485760 * 512))
DATA_OFFSET=$((10633216 * 512))
DATA_SIZE=$((1048576 * 512))

echo ">> copying $IMAGE"
cp --reflink=auto "$IMAGE" "$OUT"

zero_free_space() {
	local offset="$1" size="$2" fstype="$3" label="$4"
	local device mount_point index written
	echo ">> zeroing free space in the $label"
	device="$(losetup -o "$offset" --sizelimit "$size" -f --show "$OUT")"
	mount_point="$(mktemp -d)"
	mount -t "$fstype" "$device" "$mount_point"
	index=0
	# FAT32 caps a single file at 4 GiB, so fill in chunks until ENOSPC.
	while [ "$index" -lt 12 ]; do
		index=$((index + 1))
		# Running out of space is the expected end of the fill loop.
		dd if=/dev/zero of="$mount_point/zerofill$index" bs=1M count=1500 \
			status=none 2>/dev/null || true
		written="$(stat -c %s "$mount_point/zerofill$index" 2>/dev/null || echo 0)"
		[ "$written" -lt $((1500 * 1024 * 1024)) ] && break
	done
	sync
	rm -f "$mount_point"/zerofill*
	sync
	umount "$mount_point"
	rmdir "$mount_point"
	losetup -d "$device"
}

zero_free_space "$BOOT_RESOURCE_OFFSET" "$BOOT_RESOURCE_SIZE" vfat \
	"boot resource partition"
zero_free_space "$DATA_OFFSET" "$DATA_SIZE" ext4 "handai-data partition"

echo ">> auditing the packaged image"
bash "$REPO/scripts/audit-image.sh" "$OUT"

printf '%s  %s\n' "$(sha256sum "$OUT" | awk '{print $1}')" "$NAME" >"$OUT.sha256"

echo ">> compressing (xz -T0 -9); this takes a few minutes"
rm -f "$OUT.xz"
xz -T0 -9 -c "$OUT" >"$OUT.xz"
printf '%s  %s\n' "$(sha256sum "$OUT.xz" | awk '{print $1}')" "$NAME.xz" \
	>"$OUT.xz.sha256"

COMPRESSED="$(stat -c %s "$OUT.xz")"
echo
echo ">> image:      $OUT"
echo ">> download:   $OUT.xz ($COMPRESSED bytes)"
if [ "$COMPRESSED" -gt "$ASSET_LIMIT" ]; then
	echo ">> WARNING: above the $ASSET_LIMIT byte GitHub asset limit." >&2
	echo ">> Publish it elsewhere or split it; a split download needs manual" >&2
	echo ">> reassembly before flashing." >&2
fi
echo ">> publish:    gh release upload $VERSION $OUT.xz $OUT.xz.sha256 $OUT.sha256"
