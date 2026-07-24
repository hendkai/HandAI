"""Background lifecycle for the optional local agent installers."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


AGENTS = {
    "claude": "CLAUDE CODE",
    "codex": "CODEX CLI",
    "opencode": "OPENCODE",
    "openclaw": "OPENCLAW",
    "hermes": "HERMES",
    "all": "ALL LOCAL AGENTS",
}

COMMANDS = {
    "claude": "claude",
    "codex": "codex",
    "opencode": "opencode",
    "openclaw": "openclaw",
    "hermes": "hermes",
}


@dataclass(frozen=True)
class InstallProgress:
    current: int
    total: int
    agent: str
    phase: str

    @property
    def percent(self) -> int:
        return max(0, min(100, round(100 * self.current / max(1, self.total))))


def installed() -> dict[str, str]:
    """Return locally usable agent commands and their resolved paths."""
    return {
        agent: path
        for agent, command in COMMANDS.items()
        if (path := shutil.which(command))
    }


def _state_root() -> Path:
    return Path(os.environ.get("HANDAI_STATE", "/data/handai"))


def paths() -> tuple[Path, Path, Path]:
    root = _state_root()
    return (
        root / "agent-install.log",
        root / "agent-install.status",
        root / "agent-install.pid",
    )


def _installer_process(pid: int) -> bool:
    if pid <= 1:
        return False
    try:
        os.kill(pid, 0)
    except (OSError, ValueError):
        return False
    cmdline = Path(f"/proc/{pid}/cmdline")
    if cmdline.exists():
        try:
            return b"handai-install-agents" in cmdline.read_bytes()
        except OSError:
            return False
    return True


def active() -> bool:
    _, _, pid_path = paths()
    try:
        return _installer_process(int(pid_path.read_text("ascii").strip()))
    except (OSError, ValueError):
        return False


def status() -> str:
    if active():
        return "INSTALLATION RUNNING"
    _, status_path, _ = paths()
    try:
        value = status_path.read_text("utf-8").strip()
    except OSError:
        return "NO INSTALLATION STARTED"
    if value.startswith("DONE|0|"):
        return "LAST INSTALLATION FINISHED"
    if value.startswith("DONE|"):
        code = value.split("|", 2)[1]
        return f"LAST INSTALLATION FAILED (CODE {code})"
    return value.replace("|", " ")[:80] or "NO INSTALLATION STARTED"


def progress() -> InstallProgress | None:
    """Read the stage-based progress emitted by the device installer."""
    _, status_path, _ = paths()
    try:
        fields=status_path.read_text("utf-8").strip().split("|",4)
    except OSError:
        return None
    if len(fields)!=5 or fields[0]!="PROGRESS":
        return None
    try:
        current,total=int(fields[1]),int(fields[2])
    except ValueError:
        return None
    return InstallProgress(current,max(1,total),fields[3],fields[4])


def tail(lines: int = 8) -> list[str]:
    log_path, _, _ = paths()
    try:
        content = log_path.read_text("utf-8", errors="replace").splitlines()
    except OSError:
        return ["NO INSTALL LOG YET"]
    return [line[-72:] for line in content[-max(1, lines):]] or ["INSTALL LOG IS EMPTY"]


def start(agent: str, helper: str = "/usr/sbin/handai-install-agents") -> tuple[bool, str]:
    if agent not in AGENTS:
        return False, "UNKNOWN AGENT"
    if agent != "all" and agent in installed():
        return False, f"{AGENTS[agent]} IS ALREADY INSTALLED"
    if not Path(helper).exists():
        return False, "INSTALLER ONLY PRESENT ON DEVICE IMAGE"
    if active():
        return False, "AN INSTALLATION IS ALREADY RUNNING"

    log_path, status_path, pid_path = paths()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    status_path.write_text(f"STARTING|{agent}\n", encoding="utf-8")
    try:
        with log_path.open("a", encoding="utf-8") as log:
            log.write(f"\n=== START {AGENTS[agent]} ===\n")
            log.flush()
            process = subprocess.Popen(
                ["sh", helper, "--agent", agent],
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=os.name == "posix",
            )
        pid_path.write_text(f"{process.pid}\n", encoding="ascii")
    except OSError as exc:
        status_path.write_text(f"DONE|127|{agent}\n", encoding="utf-8")
        return False, f"INSTALL START FAILED: {exc}"
    return True, f"{AGENTS[agent]} INSTALL STARTED IN BACKGROUND"
