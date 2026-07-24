"""Safe, agent-assisted mini-game generation for the handheld cockpit.

Agents return a deliberately small JSON format.  HandAI validates that format
and renders it with its own SDL frontend; generated content is never executed
as Python or shell code.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import re
import time


BEGIN = "HANDAI_GAME_BEGIN"
END = "HANDAI_GAME_END"
KINDS = ("collector", "dodger", "snake")
PALETTES = ("neon", "forest", "ocean", "sunset", "mono")


@dataclass(frozen=True)
class GameSpec:
    id: str
    title: str
    description: str
    kind: str = "collector"
    palette: str = "neon"
    speed: int = 5
    target_score: int = 10
    created_at: int = 0


def games_dir() -> Path:
    state = Path(os.environ.get("HANDAI_STATE") or os.path.expanduser("~/.local/state/handai"))
    return state / "games"


def slug(value: str) -> str:
    clean = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return (clean or "new-game")[:36]


def validate(payload: object, description: str = "") -> GameSpec:
    if not isinstance(payload, dict):
        raise ValueError("game response is not a JSON object")
    title = str(payload.get("title") or "New Game").strip()[:28]
    kind = str(payload.get("kind") or "collector").casefold()
    palette = str(payload.get("palette") or "neon").casefold()
    if kind not in KINDS:
        raise ValueError(f"unsupported game kind: {kind}")
    if palette not in PALETTES:
        palette = "neon"
    try:
        speed = max(1, min(10, int(payload.get("speed", 5))))
        target = max(3, min(99, int(payload.get("target_score", 10))))
    except (TypeError, ValueError) as exc:
        raise ValueError("speed and target_score must be numbers") from exc
    summary = str(payload.get("description") or description or title).strip()[:120]
    return GameSpec(
        id=slug(title), title=title, description=summary, kind=kind,
        palette=palette, speed=speed, target_score=target,
        created_at=int(time.time()),
    )


def generation_prompt(wish: str) -> str:
    return f"""Create a tiny game concept for a 640x480 retro handheld.
The player requested: {wish[:500]}
Choose exactly one supported kind: collector, dodger, snake.
Choose one palette: neon, forest, ocean, sunset, mono.
Reply with only these marker lines and one compact JSON object:
{BEGIN}
{{"title":"max 28 chars","description":"max 120 chars","kind":"collector | dodger | snake","palette":"neon","speed":5,"target_score":10}}
{END}
Do not return code, markdown fences, paths, or shell commands."""


def parse_agent_output(lines: list[str] | str, wish: str = "") -> GameSpec | None:
    # tmux returns visual terminal rows. Joining without an inserted newline
    # reconstructs JSON strings that were soft-wrapped by a narrow agent TUI.
    text = "".join(lines) if isinstance(lines, list) else lines.replace("\n", "")
    start = text.rfind(BEGIN)
    finish = text.find(END, start + len(BEGIN)) if start >= 0 else -1
    if start < 0 or finish < 0:
        return None
    raw = text[start + len(BEGIN):finish].strip()
    try:
        return validate(json.loads(raw), wish)
    except (json.JSONDecodeError, ValueError):
        return None


def draft_from_description(wish: str) -> GameSpec:
    """Create a playable local draft when no agent session is available."""
    lowered = wish.casefold()
    kind = ("snake" if any(word in lowered for word in ("snake", "schlange"))
            else "dodger" if any(word in lowered for word in
                                 ("dodge", "ausweich", "meteor", "hindern"))
            else "collector")
    palette = ("ocean" if any(word in lowered for word in ("meer", "ocean", "wasser"))
               else "forest" if any(word in lowered for word in ("wald", "forest", "natur"))
               else "sunset" if any(word in lowered for word in ("feuer", "sonne", "wüste"))
               else "neon")
    words = re.findall(r"[A-Za-zÄÖÜäöüß0-9]+", wish)
    title = " ".join(words[:4]).strip().title() or "New Game"
    return validate({"title": title, "description": wish, "kind": kind,
                     "palette": palette, "speed": 5, "target_score": 10}, wish)


def save(spec: GameSpec, root: Path | None = None) -> Path:
    directory = root or games_dir()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{spec.id}.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(asdict(spec), indent=2, ensure_ascii=False) + "\n",
                         encoding="utf-8")
    temporary.replace(target)
    return target


def load_all(root: Path | None = None) -> list[GameSpec]:
    directory = root or games_dir()
    found: list[GameSpec] = []
    if not directory.exists():
        return found
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            spec = validate(data, str(data.get("description") or ""))
            found.append(GameSpec(**{**asdict(spec),
                                     "id": slug(str(data.get("id") or spec.id)),
                                     "created_at": int(data.get("created_at") or 0)}))
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            continue
    return sorted(found, key=lambda item: item.created_at, reverse=True)
