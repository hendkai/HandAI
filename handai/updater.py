"""Versioned, checksum-verified application updates on the data partition."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tarfile
import tempfile
from typing import Callable
import urllib.error
import urllib.parse
import urllib.request

from . import __version__

DEFAULT_MANIFEST_URL = (
    "https://github.com/hendkai/HandAI/releases/download/edge/handai-update.json"
)
MAX_PACKAGE_BYTES = 64 * 1024 * 1024
Progress = Callable[[int, int, str], None]


@dataclass(frozen=True)
class Update:
    version: str
    package_url: str
    sha256: str
    size: int
    notes: str = ""


def update_root() -> Path:
    state = Path(os.environ.get("HANDAI_STATE", "/data/handai"))
    return Path(os.environ.get("HANDAI_UPDATE_ROOT", state / "updates"))


def manifest_url() -> str:
    return os.environ.get("HANDAI_UPDATE_URL", DEFAULT_MANIFEST_URL)


def _safe_version(value: str) -> str:
    value = value.strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,63}", value):
        raise ValueError("invalid update version")
    return value


def _https_url(value: str, manifest: str) -> str:
    resolved = urllib.parse.urljoin(manifest, value)
    parsed = urllib.parse.urlsplit(resolved)
    if parsed.scheme != "https" or not parsed.netloc:
        raise ValueError("update URL must use HTTPS")
    return resolved


def parse_manifest(payload: bytes, source: str = DEFAULT_MANIFEST_URL) -> Update:
    raw = json.loads(payload.decode("utf-8"))
    if not isinstance(raw, dict) or raw.get("format") != 1:
        raise ValueError("unsupported update manifest")
    version = _safe_version(str(raw["version"]))
    sha256 = str(raw["sha256"]).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise ValueError("invalid update checksum")
    size = int(raw["size"])
    if size <= 0 or size > MAX_PACKAGE_BYTES:
        raise ValueError("invalid update package size")
    return Update(
        version=version,
        package_url=_https_url(str(raw["package_url"]), source),
        sha256=sha256,
        size=size,
        notes=str(raw.get("notes", ""))[:240],
    )


def check(url: str | None = None, timeout: float = 15) -> Update:
    source = url or manifest_url()
    request = urllib.request.Request(source, headers={"User-Agent": "HandAI-Updater/1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = response.read(256 * 1024 + 1)
    if len(payload) > 256 * 1024:
        raise ValueError("update manifest is too large")
    return parse_manifest(payload, source)


def current_version() -> str:
    current = update_root() / "current"
    try:
        manifest = json.loads((current / "handai-update.json").read_text("utf-8"))
        return str(manifest["version"])
    except (OSError, ValueError, KeyError, TypeError):
        return __version__


def _safe_members(archive: tarfile.TarFile) -> list[tarfile.TarInfo]:
    members = archive.getmembers()
    if not members or len(members) > 4096:
        raise ValueError("invalid update archive")
    for member in members:
        path = Path(member.name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("unsafe path in update archive")
        if not (member.isfile() or member.isdir()):
            raise ValueError("only regular files and directories are allowed")
    return members


def _switch_link(link: Path, target: Path) -> None:
    temporary = link.with_name(f".{link.name}.new")
    temporary.unlink(missing_ok=True)
    temporary.symlink_to(target, target_is_directory=True)
    os.replace(temporary, link)


def install(update: Update, progress: Progress | None = None,
            timeout: float = 30) -> tuple[bool, str]:
    root = update_root()
    releases = root / "releases"
    destination = releases / update.version
    root.mkdir(parents=True, exist_ok=True)
    releases.mkdir(parents=True, exist_ok=True)

    try:
        with tempfile.NamedTemporaryFile(prefix="handai-update-", suffix=".tar.gz",
                                         dir=root, delete=False) as output:
            package = Path(output.name)
            request = urllib.request.Request(
                update.package_url, headers={"User-Agent": "HandAI-Updater/1"}
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                expected = int(response.headers.get("Content-Length") or update.size)
                if expected != update.size:
                    raise ValueError("package size differs from manifest")
                downloaded = 0
                digest = hashlib.sha256()
                if progress:
                    progress(0, update.size, "downloading")
                while True:
                    chunk = response.read(128 * 1024)
                    if not chunk:
                        break
                    downloaded += len(chunk)
                    if downloaded > update.size:
                        raise ValueError("update package exceeds declared size")
                    output.write(chunk)
                    digest.update(chunk)
                    if progress:
                        progress(downloaded, update.size, "downloading")
        if downloaded != update.size or digest.hexdigest() != update.sha256:
            raise ValueError("update checksum verification failed")
        if progress:
            progress(downloaded, update.size, "verifying")

        staging = Path(tempfile.mkdtemp(prefix=f".{update.version}-", dir=releases))
        try:
            with tarfile.open(package, "r:gz") as archive:
                archive.extractall(staging, members=_safe_members(archive))
            required = (
                staging / "handai" / "__main__.py",
                staging / "handai" / "pixelgui.py",
                staging / "handai" / "updater.py",
            )
            if not all(path.is_file() for path in required):
                raise ValueError("update package is incomplete")
            (staging / "handai-update.json").write_text(json.dumps({
                "format": 1,
                "version": update.version,
                "sha256": update.sha256,
                "size": update.size,
                "package_url": update.package_url,
            }, indent=2) + "\n", encoding="utf-8")
            if destination.exists():
                shutil.rmtree(destination)
            os.replace(staging, destination)
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)

        current = root / "current"
        previous = root / "previous"
        if current.is_symlink():
            old = current.resolve(strict=False)
            if old.is_dir() and old != destination:
                _switch_link(previous, old)
        _switch_link(current, destination)
        if progress:
            progress(update.size, update.size, "installed")
        return True, f"HANDAI {update.version} INSTALLED"
    except (OSError, ValueError, KeyError, tarfile.TarError,
            urllib.error.URLError, json.JSONDecodeError) as exc:
        return False, str(exc)
    finally:
        if "package" in locals():
            package.unlink(missing_ok=True)


def rollback() -> tuple[bool, str]:
    root = update_root()
    previous = root / "previous"
    if not previous.is_symlink():
        return False, "NO PREVIOUS UPDATE AVAILABLE"
    target = previous.resolve(strict=False)
    if not (target / "handai" / "__main__.py").is_file():
        return False, "PREVIOUS UPDATE IS INVALID"
    current = root / "current"
    old = current.resolve(strict=False) if current.is_symlink() else None
    _switch_link(current, target)
    if old and old.is_dir() and old != target:
        _switch_link(previous, old)
    return True, f"ROLLED BACK TO {target.name}"
