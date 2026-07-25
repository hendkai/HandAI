# HandAI

[![CI](https://github.com/hendkai/HandAI/actions/workflows/ci.yml/badge.svg)](https://github.com/hendkai/HandAI/actions/workflows/ci.yml)
[![License: PolyForm Noncommercial](https://img.shields.io/badge/license-PolyForm%20Noncommercial-blue)](LICENSE)
[![Target: RG35xxSP](https://img.shields.io/badge/target-RG35xxSP-00d7ff)](handai-os/README.md)

> **License:** Source-available for non-commercial use, modification, and
> redistribution under the [PolyForm Noncommercial License 1.0.0](LICENSE).
> Commercial use is not permitted. This project is therefore source-available,
> not OSI Open Source.

HandAI is a dedicated Linux distribution and pixel-art cockpit that turns an
RG35xxSP or another Allwinner H700 handheld into a gamepad-operated remote
control for AI coding agents: Claude Code, Codex, Hermes, OpenCode, OpenClaw,
and compatible custom providers.

For every session, choose a **provider, execution mode, and project**. You can
switch providers or modes while previous agents continue running in persistent
tmux sessions.

- **Local mode:** the agent CLI runs on the handheld and connects to its cloud
  provider. HandAI does not attempt to run a large language model in 1 GB RAM.
- **Remote mode:** the agent runs over SSH on a development machine or cloud
  sandbox. Sessions survive handheld detach, suspend, and disconnect.

## HandAI on the RG35xxSP

| Main cockpit | Claude provider home |
|---|---|
| [![HandAI main cockpit](docs/images/handai-home.png)](docs/images/handai-home.png) | [![HandAI Claude provider home](docs/images/handai-claude-provider.png)](docs/images/handai-claude-provider.png) |
| Sessions, providers, network, voice, phone input, agents, and settings | Ready actions for sessions, OAuth, remote targets, connection tests, and skills |
| Codex provider home | Hermes provider home |
| [![HandAI Codex provider home](docs/images/handai-codex-provider.png)](docs/images/handai-codex-provider.png) | [![HandAI Hermes provider home](docs/images/handai-hermes-provider.png)](docs/images/handai-hermes-provider.png) |
| OpenCode provider home | OpenClaw provider home |
| [![HandAI OpenCode provider home](docs/images/handai-opencode-provider.png)](docs/images/handai-opencode-provider.png) | [![HandAI OpenClaw provider home](docs/images/handai-openclaw-provider.png)](docs/images/handai-openclaw-provider.png) |

### AI-generated games

[![A Game Forge mini game running in HandAI](docs/images/handai-game-forge.png)](docs/images/handai-game-forge.png)

Game Forge turns a spoken or typed request into a validated mini-game
specification and installs it in the persistent on-device game library.

The native interface uses a 640×480 logical canvas and can be controlled
entirely with the D-pad, `A`, and `B`. Additional unedited hardware photographs
are welcome; never include credentials, tokens, or private repository names.
Provider homes use recognizable pixel adaptations of the original marks; see
[Provider brand assets](docs/BRAND_ASSETS.md) for sources and trademark notes.

## Highlights

- **Ready-to-use sessions:** New Session only shows installed local agents and
  configured remote providers. Installed agents are clearly marked.
- **Smart remote discovery:** HandAI detects reachable computers, installed
  agents, login state, and Git workspaces. Projects appear by name instead of
  requiring paths to be typed.
- **Persistent sessions:** local and remote tmux sessions remain available when
  changing providers, returning to the menu, or suspending the handheld.
- **Phone keyboard:** a short-lived QR-paired web keyboard sends prompts, long
  OAuth return codes, and secrets without typing them on the handheld.
- **Local voice input:** whisper.cpp transcribes microphone audio locally.
  Audio is not uploaded and no speech API key is required.
- **Bounded Codex voice control:** an authenticated Codex session can select
  only from HandAI's fixed GUI action list. It cannot emit arbitrary shell
  commands, and destructive actions retain physical confirmation.
- **Game Forge:** describe a mini game by voice, phone, or handheld keyboard.
  A connected agent designs a validated game specification and HandAI installs
  it into the on-device library for immediate D-pad play.
- **Online updates:** checksum-verified application updates install atomically
  on the data partition, with manual rollback and automatic startup fallback.
- **Offline soundtrack:** six CC0 tracks by Zane Little Music ship with the
  image and change with the active provider theme.

## Design

Two principles keep the system small and extensible:

1. **Data-driven providers.** Providers and execution modes are JSON records.
   Adding an agent normally requires configuration rather than GUI code.
2. **tmux persistence.** Every target uses attach-or-create semantics. Remote
   sessions live on the remote host, so switching screens never kills work.

See [Architecture](docs/ARCHITECTURE.md) for the full design.

## Controls

- Every cockpit menu and text field is usable with D-pad + `A`/`B`.
- In an attached agent TUI, the Compose shortcut opens HandAI's on-screen
  keyboard in a tmux popup. The default binding is F2; see
  [tmux.conf](handai-os/board/rg35xxsp/rootfs-overlay/etc/handai/tmux.conf).
- A Bluetooth keyboard is optional, not required.

## Repository layout

```text
handai/                Dependency-free Python core and user interfaces
  config.py            Provider, mode, and recent-project configuration
  providers.py         Data-driven provider and mode models
  router.py            Provider/mode/project to persistent tmux target
  remote.py            SSH pairing, diagnostics, and remote discovery
  devices.py           Managed SSH, OpenClaw, and Hermes targets
  phone.py             Temporary QR-paired phone keyboard
  audio.py             Microphones, Bluetooth audio, and local transcription
  music.py             CC0 soundtrack and provider themes
  updater.py           Verified versioned updates and rollback
  pixelgui.py          Native SDL2 640×480 pixel interface
  cockpit.py           curses fallback for serial consoles and QEMU
config/                Example provider configuration
handai-os/             Buildroot external tree for bootable images
scripts/               Image, audit, flash, and update-bundle tooling
tests/                 Unit and integration tests
dev/                   Offline fake-provider development harness
docs/                  Architecture and operator documentation
```

## Try it without hardware

The Python core can be developed on Linux, macOS, WSL, or Windows:

```bash
HANDAI_CONFIG=config/handai.example.json \
HANDAI_CLOUD_HOST=cloud@sandbox \
python3 -m handai --check
```

On Linux, macOS, WSL, or Termux:

```bash
mkdir -p ~/.config/handai
cp config/handai.example.json ~/.config/handai/handai.json
python3 -m handai
```

For a windowed Windows development run:

```powershell
python -m pip install -r requirements-dev.txt
$env:HANDAI_FULLSCREEN="0"
$env:HANDAI_CONFIG="config/handai.example.json"
$env:HANDAI_CLOUD_HOST="cloud@sandbox"
python -m handai --ui pixel
```

Useful commands:

```bash
make test    # Core and integration tests
make demo    # Fully offline cockpit flow with fake providers
make check   # Validate configuration and list providers/modes
```

The three-level test strategy is documented in [Testing](docs/TESTING.md).

## Build and flash

Buildroot runs on Linux or WSL2:

```bash
VARIANT=remote bash scripts/build-image.sh
bash scripts/audit-image.sh /path/to/sdcard.img
```

The builder downloads and verifies the pinned official RG35xxSP firmware
template, preserves its proven H700 boot layout, replaces the root system with
HandAI, and creates a fresh persistent data partition. The large template and
generated images are never committed.

Ready-made images are attached to the
[latest release](https://github.com/hendkai/HandAI/releases/latest). To package
your own build for publication:

```bash
sudo bash scripts/package-release.sh /path/to/sdcard.img v0.1.0
```

This zeros the unused space, re-audits the image, and compresses the 5.6 GiB
result to roughly 350 MiB. See
[Release packaging](docs/DISTRO.md#release-packaging).

Flash from native Linux:

```bash
bash scripts/flash.sh /path/to/sdcard.img /dev/sdX
```

On Windows, use balenaEtcher or Rufus. Review
[Distribution and hardware build](docs/DISTRO.md) before flashing.

## Application updates

After flashing an updater-capable bootstrap image, open
**Settings → Software Update**. HandAI downloads the ready-made bundle from the
rolling [edge release](https://github.com/hendkai/HandAI/releases/tag/edge),
checks its declared size and SHA-256 digest, installs it under
`/data/handai/updates`, and switches versions atomically after restart.

Configuration, credentials, downloaded voice models, generated games, local
agents, and projects remain untouched. Kernel, bootloader, base-library, and
partition changes still require a complete image. See [Updates](docs/UPDATES.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Distribution and RG35xxSP image](docs/DISTRO.md)
- [Testing](docs/TESTING.md)
- [Providers and authentication](docs/PROVIDERS.md)
- [Skills hub](docs/SKILLS.md)
- [Phone keyboard](docs/PHONE_KEYBOARD.md)
- [Voice input](docs/VOICE_INPUT.md)
- [Game Forge](docs/GAME_FORGE.md)
- [Application updates](docs/UPDATES.md)
- [Chiptune album](docs/CHIPTUNE_ALBUM.md)

## Music and credits

The complete offline soundtrack is composed by
**Zane Little Music (Zane Little)** and released under
[CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/):

- Flowerbed Fields
- Apple Cider
- Pixel Sprinter
- The Cool Factor
- Heroic Loop
- Void Estate

Discover and support Zane through the
[official website](https://zanelittle.com/),
[OpenGameArt profile](https://opengameart.org/users/zane-little-music),
[Ko-fi page](https://ko-fi.com/zanelittle), and
[SoundCloud](https://soundcloud.com/zane-little).

Exact source pages and conversion details are recorded in
[the music source manifest](handai/assets/music/SOURCE.md). The audio assets
retain their CC0 status independently of the HandAI source-code license.
