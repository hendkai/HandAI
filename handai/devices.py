"""Persistent remote targets managed from the cockpit."""

from __future__ import annotations

import json
import ipaddress
import os
import re
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urlsplit

_HOST = re.compile(r"^(?:[A-Za-z0-9_.-]+@)?(?:[A-Za-z0-9_.-]+|\[[0-9A-Fa-f:]+\])(?::[0-9]{1,5})?$")
_DISCOVERY_PORTS = {
    "openclaw-gateway": (18789,),
    "hermes-api": (8642, 8000),
}


def state_dir() -> Path:
    return Path(os.environ.get("HANDAI_STATE") or os.path.expanduser("~/.local/state/handai"))


def registry_path() -> Path:
    return state_dir() / "devices.json"


def slug(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return value or "remote"


def validate_ssh_host(host: str) -> str:
    host = host.strip()
    if not _HOST.fullmatch(host):
        raise ValueError("host must look like user@hostname or user@host:port")
    if host.rsplit(":", 1)[-1].isdigit() and ":" in host:
        port = int(host.rsplit(":", 1)[-1])
        if not 1 <= port <= 65535:
            raise ValueError("SSH port must be between 1 and 65535")
    return host


def validate_gateway_url(url: str) -> str:
    url = url.strip()
    if not re.fullmatch(r"wss?://[^\s/]+(?::[0-9]{1,5})?(?:/[^\s]*)?", url):
        raise ValueError("gateway URL must start with ws:// or wss://")
    # Public endpoints must be encrypted; private/Tailscale/mDNS may use ws.
    if url.startswith("ws://"):
        host = url[5:].split("/", 1)[0].split(":", 1)[0].lower()
        private = (host in ("localhost", "127.0.0.1") or host.endswith((".local", ".ts.net"))
                   or host.startswith(("10.", "192.168.", "100."))
                   or (host.startswith("172.") and host.split(".")[1].isdigit()
                       and 16 <= int(host.split(".")[1]) <= 31))
        if not private:
            raise ValueError("public OpenClaw gateways require wss://")
    return url


def validate_hermes_url(url: str) -> str:
    url=url.strip().rstrip("/")
    if not re.fullmatch(r"https?://[^\s/]+(?::[0-9]{1,5})?(?:/[^\s]*)?",url):
        raise ValueError("Hermes URL must start with http:// or https://")
    if url.startswith("http://"):
        host=url[7:].split("/",1)[0].split(":",1)[0].lower()
        private=(host in ("localhost","127.0.0.1") or host.endswith((".local",".ts.net"))
                 or host.startswith(("10.","192.168.","100."))
                 or (host.startswith("172.") and host.split(".")[1].isdigit()
                     and 16<=int(host.split(".")[1])<=31))
        if not private:raise ValueError("public Hermes servers require https://")
    return url


@dataclass(frozen=True)
class RemoteDevice:
    id: str
    label: str
    kind: str  # ssh | openclaw-gateway | hermes-api
    address: str
    default_workdir: str = "~/projects"


@dataclass(frozen=True)
class DiscoveredServer:
    kind: str
    host: str
    port: int

    @property
    def address(self) -> str:
        scheme = "ws" if self.kind == "openclaw-gateway" else "http"
        return f"{scheme}://{self.host}:{self.port}"

    @property
    def label(self) -> str:
        name = "OPENCLAW" if self.kind == "openclaw-gateway" else "HERMES"
        return f"{name}  {self.host}:{self.port}"


def wifi_candidate_hosts(route_output: str, neighbor_output: str,
                         iface: str, limit: int = 254) -> list[str]:
    """Build a bounded host list from the connected Wi-Fi route.

    Large networks are deliberately restricted to the handheld's local /24;
    this keeps discovery quick and avoids scanning unrelated routed networks.
    """
    networks: list[ipaddress.IPv4Network] = []
    own: set[ipaddress.IPv4Address] = set()
    for line in str(route_output).splitlines():
        fields = line.split()
        if not fields or ("dev" in fields and
                          fields[fields.index("dev")+1] != iface):
            continue
        if "src" in fields:
            try:
                own.add(ipaddress.IPv4Address(fields[fields.index("src")+1]))
            except (ValueError, IndexError):
                pass
        token = fields[0]
        if token == "default":
            continue
        try:
            network = ipaddress.ip_network(token, strict=False)
        except ValueError:
            continue
        if not isinstance(network, ipaddress.IPv4Network):
            continue
        if network.prefixlen < 24:
            source = next((item for item in own if item in network), None)
            if source:
                network = ipaddress.ip_network(f"{source}/24", strict=False)
            else:
                continue
        networks.append(network)
    neighbors: list[ipaddress.IPv4Address] = []
    for line in str(neighbor_output).splitlines():
        try:
            address = ipaddress.IPv4Address(line.split()[0])
        except (ValueError, IndexError):
            continue
        if any(address in network for network in networks) and address not in own:
            neighbors.append(address)
    all_hosts = [host for network in networks for host in network.hosts()
                 if host not in own]
    ordered = list(dict.fromkeys(neighbors + all_hosts))
    return [str(host) for host in ordered[:max(0, limit)]]


def _probe_servers(kind: str, hosts: list[str], timeout: float = 0.18,
                   connector=socket.create_connection) -> list[DiscoveredServer]:
    ports = _DISCOVERY_PORTS.get(kind, ())
    if not ports or not hosts:
        return []

    def probe(host: str, port: int) -> DiscoveredServer | None:
        try:
            connection = connector((host, port), timeout=timeout)
            connection.close()
            return DiscoveredServer(kind, host, port)
        except OSError:
            return None

    found: list[DiscoveredServer] = []
    with ThreadPoolExecutor(max_workers=min(32, max(1, len(hosts)))) as pool:
        futures = [pool.submit(probe, host, port)
                   for host in hosts for port in ports]
        for future in as_completed(futures):
            result = future.result()
            if result:
                found.append(result)
    return sorted(found, key=lambda item: (ipaddress.ip_address(item.host), item.port))


def discover_servers(kind: str, iface: str, timeout: float = 0.18) -> list[DiscoveredServer]:
    """Find conventional Hermes/OpenClaw endpoints on the connected Wi-Fi LAN."""
    if kind not in _DISCOVERY_PORTS or not iface:
        return []
    try:
        routes = subprocess.run(
            ["ip", "-4", "route", "show", "dev", iface],
            capture_output=True, text=True, timeout=3,
        )
        neighbors = subprocess.run(
            ["ip", "-4", "neigh", "show", "dev", iface],
            capture_output=True, text=True, timeout=3,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    hosts = wifi_candidate_hosts(
        routes.stdout if routes.returncode == 0 else "",
        neighbors.stdout if neighbors.returncode == 0 else "",
        iface,
    )
    return _probe_servers(kind, hosts, timeout)


def endpoint_reachable(address:str,timeout:float=1.5) -> bool:
    """Fast transport check for saved HTTP/WebSocket remote services."""
    try:
        parsed=urlsplit(address)
        port=parsed.port or (443 if parsed.scheme in ("https","wss") else 80)
        connection=socket.create_connection((parsed.hostname or "",port),timeout=timeout)
        connection.close();return True
    except (OSError,ValueError):
        return False


def load(path: Path | None = None) -> list[RemoteDevice]:
    target = path or registry_path()
    if not target.exists():
        return []
    try:
        raw = json.loads(target.read_text("utf-8"))
        return [RemoteDevice(**item) for item in raw if item.get("kind") in ("ssh", "openclaw-gateway", "hermes-api")]
    except (OSError, ValueError, TypeError):
        return []


def save(items: list[RemoteDevice], path: Path | None = None) -> None:
    target = path or registry_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps([asdict(item) for item in items], indent=2) + "\n", "utf-8")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(target)


def upsert(item: RemoteDevice, path: Path | None = None) -> list[RemoteDevice]:
    items = [old for old in load(path) if old.id != item.id]
    items.append(item)
    save(items, path)
    return items


def remove(device_id: str, path: Path | None = None) -> list[RemoteDevice]:
    items = [item for item in load(path) if item.id != device_id]
    save(items, path)
    return items
