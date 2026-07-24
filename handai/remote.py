"""Secure remote token provisioning.

For token-env providers used over ssh, the token must NOT appear in the remote
process list. So we never pass it as an argv/env on the ssh command line -
instead we write it into ~/.handai_env on the host (mode 0600) by streaming the
export line over ssh **stdin**. The remote launcher then sources that file
before starting the agent (see router.build_target: source_env).

The env var NAME is not secret and may appear in argv; only the VALUE is
protected, and it travels via stdin.
"""

from __future__ import annotations

import shlex
import shutil
import subprocess
import tempfile
import os
from dataclasses import dataclass
from pathlib import Path

from .devices import validate_ssh_host

REMOTE_ENV_FILE = "~/.handai_env"
REMOTE_HUB = "~/.local/state/handai/skills"  # where the mirrored skills hub lives
SSH_SAFE_OPTS = ["-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=8"]


@dataclass(frozen=True)
class RemoteWorkspace:
    name: str
    path: str


@dataclass(frozen=True)
class RemoteInventory:
    host: str
    reachable: bool
    workspaces: tuple[RemoteWorkspace,...] = ()
    agents: tuple[tuple[str,bool],...] = ()  # (agent id, login marker found)
    detail: str = ""


def ssh_argv(host: str, *args: str, batch: bool = False, tty: bool = False) -> list[str]:
    validate_ssh_host(host)
    opts = [*SSH_SAFE_OPTS]
    if batch:
        opts += ["-o", "BatchMode=yes"]
    if tty:opts.append("-t")
    return ["ssh", *opts, host, *args]


def diagnose(host: str, timeout: float = 12.0) -> tuple[bool, str]:
    """Verify key login and the runtime required by HandAI remote sessions."""
    try:
        r = subprocess.run(ssh_argv(host, "command -v tmux >/dev/null && printf HANDAI_OK", batch=True),
                           capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired, ValueError) as e:
        return False, f"SSH failed: {e}"
    if r.returncode == 0 and "HANDAI_OK" in r.stdout:
        return True, "SSH key accepted; tmux ready"
    detail = r.stderr.strip() or "connected, but tmux is missing"
    return False, detail


_INVENTORY_SCRIPT = r"""
printf 'READY\n'
for agent in claude codex hermes opencode openclaw; do
  command -v "$agent" >/dev/null 2>&1 || continue
  login=0
  case "$agent" in
    claude) [ -s "$HOME/.claude/.credentials.json" ] || [ -s "$HOME/.claude.json" ] && login=1 ;;
    codex) [ -s "$HOME/.codex/auth.json" ] && login=1 ;;
    hermes) [ -s "$HOME/.hermes/config.yaml" ] || grep -q '^export HERMES_API_KEY=' "$HOME/.handai_env" 2>/dev/null && login=1 ;;
    opencode) [ -s "$HOME/.local/share/opencode/auth.json" ] && login=1 ;;
    openclaw) [ -s "$HOME/.openclaw/openclaw.json" ] || grep -q '^export OPENCLAW_' "$HOME/.handai_env" 2>/dev/null && login=1 ;;
  esac
  printf 'A\t%s\t%s\n' "$agent" "$login"
done
{
  for root in "$HOME/projects" "$HOME/workspace" "$HOME/work"; do
    [ -d "$root" ] && find "$root" -mindepth 1 -maxdepth 4 -type d -name .git -prune 2>/dev/null
  done
  find "$HOME" -mindepth 2 -maxdepth 3 -type d -name .git -prune 2>/dev/null
} | while IFS= read -r git; do
  project=${git%/.git}
  printf 'W\t%s\n' "$project"
done
"""


def parse_inventory(host:str,text:str,detail:str="") -> RemoteInventory:
    ready=False;paths=[];agents=[]
    for line in str(text).splitlines():
        if line=="READY":ready=True;continue
        fields=line.split("\t")
        if len(fields)==2 and fields[0]=="W" and fields[1]:
            paths.append(fields[1])
        elif len(fields)==3 and fields[0]=="A":
            agents.append((fields[1],fields[2]=="1"))
    unique=list(dict.fromkeys(paths))
    names={}
    for path in unique:names[Path(path).name]=names.get(Path(path).name,0)+1
    workspaces=[]
    for path in unique:
        leaf=Path(path).name or path
        label=(f"{Path(path).parent.name} / {leaf}" if names[leaf]>1 else leaf)
        workspaces.append(RemoteWorkspace(label,path))
    workspaces.sort(key=lambda item:item.name.casefold())
    return RemoteInventory(host,ready,tuple(workspaces),tuple(agents),detail)


def discover_inventory(host:str,timeout:float=15.0) -> RemoteInventory:
    """Discover repositories and installed/logged-in agents with one SSH call."""
    try:
        result=subprocess.run(ssh_argv(host,_INVENTORY_SCRIPT,batch=True),
                              capture_output=True,text=True,timeout=timeout)
    except (OSError,subprocess.TimeoutExpired,ValueError) as exc:
        return RemoteInventory(host,False,detail=str(exc))
    detail=result.stderr.strip()
    inventory=parse_inventory(host,result.stdout,detail)
    if result.returncode and not inventory.reachable:
        return RemoteInventory(host,False,detail=detail or "SSH connection failed")
    return inventory


def ensure_key(path: Path | None = None) -> tuple[bool, str]:
    key = path or (Path.home() / ".ssh" / "id_ed25519")
    if key.exists() and key.with_suffix(".pub").exists():
        return True, str(key.with_suffix(".pub"))
    key.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)],
                           capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    return (r.returncode == 0), (str(key.with_suffix(".pub")) if r.returncode == 0
                                 else (r.stderr.strip() or "ssh-keygen failed"))


def pair_command(host: str, public_key: str) -> list[str]:
    """Interactive one-time password login; the public key itself is not secret."""
    validate_ssh_host(host)
    script=('cat "$1" | ssh -o StrictHostKeyChecking=accept-new -o ConnectTimeout=8 "$2" '
            "'umask 077; mkdir -p ~/.ssh; touch ~/.ssh/authorized_keys; "
            "IFS= read -r key; grep -qxF \"$key\" ~/.ssh/authorized_keys || printf \"%s\\n\" \"$key\" >> ~/.ssh/authorized_keys; chmod 600 ~/.ssh/authorized_keys'")
    return ["sh","-c",script,"handai-pair",public_key,host]


_INSTALL_KEY_COMMAND = (
    'umask 077; mkdir -p ~/.ssh; touch ~/.ssh/authorized_keys; '
    'IFS= read -r key; case "$key" in ssh-*) ;; *) exit 2;; esac; '
    'grep -qxF "$key" ~/.ssh/authorized_keys || '
    'printf "%s\\n" "$key" >> ~/.ssh/authorized_keys; '
    'chmod 700 ~/.ssh; chmod 600 ~/.ssh/authorized_keys'
)


def pair_with_password(host: str, public_key_path: Path, password: str,
                       timeout: float = 35.0) -> tuple[bool, str]:
    """Install our public key using one password prompt without a keyboard.

    OpenSSH's askpass hook receives the password from a root-only temporary
    file. The secret is never placed in argv, the environment, or ssh stdin;
    stdin carries only the public key.
    """
    validate_ssh_host(host)
    try:
        public_key = public_key_path.read_text("utf-8").strip()
    except OSError as exc:
        return False, f"public key unavailable: {exc}"
    if not public_key.startswith("ssh-") or "\n" in public_key or "\r" in public_key:
        return False, "public key file is invalid"
    runtime = Path("/run") if Path("/run").is_dir() and os.access("/run", os.W_OK) else None
    try:
        with tempfile.TemporaryDirectory(prefix="handai-askpass-",
                                         dir=str(runtime) if runtime else None) as folder:
            root = Path(folder)
            secret = root / "secret"
            helper = root / "askpass"
            secret.write_text(password, "utf-8")
            helper.write_text(
                '#!/bin/sh\nexec cat "$HANDAI_ASKPASS_SECRET"\n', "utf-8"
            )
            os.chmod(root, 0o700)
            os.chmod(secret, 0o600)
            os.chmod(helper, 0o700)
            env = os.environ.copy()
            env.update({
                "DISPLAY": "handai:0",
                "SSH_ASKPASS": str(helper),
                "SSH_ASKPASS_REQUIRE": "force",
                "HANDAI_ASKPASS_SECRET": str(secret),
            })
            base = ssh_argv(host)
            result = subprocess.run(
                [*base[:-1], "-o", "NumberOfPasswordPrompts=1",
                 base[-1], _INSTALL_KEY_COMMAND],
                input=public_key + "\n", capture_output=True, text=True,
                timeout=timeout, env=env, start_new_session=True,
            )
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        return False, f"SSH pairing failed: {exc}"
    if result.returncode != 0:
        return False, (result.stderr.strip() or "remote rejected the password or key")
    return True, "SSH public key installed"


def _export_line(var: str, token: str) -> str:
    """Build `export VAR='token'\\n`, safely single-quoting the token so no
    shell metacharacter in it can break out. Sent over ssh stdin, never argv."""
    safe = token.replace("'", "'\"'\"'")
    return f"export {var}='{safe}'\n"


def push_token(host: str, var: str, token: str, timeout: float = 12.0) -> tuple[bool, str]:
    # 1) ensure the file exists, 0600, and drop any previous line for this var.
    prep = (
        f"umask 077; touch {REMOTE_ENV_FILE}; chmod 600 {REMOTE_ENV_FILE}; "
        f"sed -i '/^export {var}=/d' {REMOTE_ENV_FILE} 2>/dev/null || true"
    )
    try:
        r1 = subprocess.run(
            ssh_argv(host, prep, batch=True),
            capture_output=True, text=True, timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"ssh prep failed: {e}"
    if r1.returncode != 0:
        return False, (r1.stderr.strip() or "ssh prep returned nonzero")

    # 2) append the export line, feeding the secret via stdin (not argv).
    payload = _export_line(var, token)
    try:
        r2 = subprocess.run(
            ssh_argv(host, f"cat >> {REMOTE_ENV_FILE}", batch=True),
            input=payload, capture_output=True, text=True, timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"ssh write failed: {e}"
    if r2.returncode != 0:
        return False, (r2.stderr.strip() or "ssh write returned nonzero")
    return True, f"token for {var} written to {host}:{REMOTE_ENV_FILE}"


# --- skills hub mirroring ---------------------------------------------------
def sync_hub(host: str, local_hub: Path, remote_hub: str = REMOTE_HUB,
             timeout: float = 180.0) -> tuple[bool, str]:
    """Mirror the local skills hub onto a remote host (rsync, tar fallback)."""
    local = str(local_hub)
    if shutil.which("rsync"):
        cmd = ["rsync", "-az", "--delete",
               f"{local.rstrip('/')}/", f"{host}:{remote_hub}/"]
        try:
            r = subprocess.run(ssh_argv(host,f"mkdir -p {remote_hub}",batch=True),
                               capture_output=True, text=True, timeout=timeout)
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, f"rsync failed: {e}"
        return (r.returncode == 0), ("synced via rsync" if r.returncode == 0
                                     else (r.stderr.strip() or "rsync nonzero"))
    # fallback: stream a tar over ssh
    pipe = (
        f"tar -C {shlex.quote(local)} -cf - . | "
        f"ssh -o BatchMode=yes {shlex.quote(host)} "
        f"'mkdir -p {remote_hub} && tar -C {remote_hub} -xf -'"
    )
    try:
        r = subprocess.run(["sh", "-c", pipe], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"tar-over-ssh failed: {e}"
    return (r.returncode == 0), ("synced via tar" if r.returncode == 0
                                 else (r.stderr.strip() or "tar nonzero"))


def _sh_path(path: str) -> str:
    """Double-quoted shell expression for a path, resolving a leading ~ to $HOME
    ($HOME expands inside double quotes; a bare ~ does not)."""
    if path == "~":
        return '"$HOME"'
    if path.startswith("~/"):
        return '"$HOME/' + path[2:] + '"'
    return '"' + path + '"'


def link_remote(host: str, tool_dir: str, remote_hub: str = REMOTE_HUB,
                timeout: float = 30.0) -> tuple[bool, str]:
    """On the remote host, point a tool's skills dir at the mirrored hub
    (symlink; back up anything real already there)."""
    script = (
        f'd={_sh_path(tool_dir)}; hub={_sh_path(remote_hub)}; '
        'mkdir -p "$(dirname "$d")"; '
        'if [ -L "$d" ]; then rm -f "$d"; '
        'elif [ -e "$d" ]; then rm -rf "$d.handai-bak"; mv "$d" "$d.handai-bak"; fi; '
        'ln -s "$hub" "$d"'
    )
    try:
        r = subprocess.run(ssh_argv(host,script,batch=True),
                           capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, f"link failed: {e}"
    return (r.returncode == 0), ("linked" if r.returncode == 0
                                 else (r.stderr.strip() or "link nonzero"))
