# Architecture

HandAI separates provider definitions, execution transport, persistent sessions,
and the handheld interface.

```text
Configuration                         Runtime
┌──────────────────────────────┐      ┌──────────────────────────────────┐
│ providers[]                  │      │ local tmux                       │
│ modes[]                      │ ───▶ │ or SSH to remote tmux           │
│ managed devices             │      │ or Hermes/OpenClaw gateway       │
└──────────────────────────────┘      └──────────────────────────────────┘
          │                                         │
          ▼                                         ▼
┌──────────────────────────────┐      ┌──────────────────────────────────┐
│ Pixel GUI / curses fallback  │      │ Agent CLI and project workspace │
│ D-pad, OSK, phone, voice     │      │ persist independently           │
└──────────────────────────────┘      └──────────────────────────────────┘
```

## Data-driven providers and modes

A provider defines its label, command, authentication methods, optional skill
directory, and compatible modes. A mode defines a transport such as local,
SSH, OpenClaw gateway, or Hermes Sessions API.

The user chooses **provider × mode × project**. Invalid combinations never
appear. Managed targets created in Settings are stored in
`$HANDAI_STATE/devices.json` and become additional modes without editing the
factory configuration.

For SSH targets, one bounded read-only inventory command detects:

- reachability and tmux availability;
- installed agent CLIs;
- known login markers;
- Git repositories under common project roots.

The interface shows project names rather than paths and remembers the last
workspace for every target.

## Persistent tmux sessions

Every local or SSH-backed target uses tmux attach-or-create semantics.

- Leaving an agent does not terminate it.
- Remote sessions live on the remote host and survive handheld disconnects.
- Stable session names are derived from provider, mode, and workspace.
- The Sessions screen inventories local and configured remote tmux servers.
- Text is inserted with tmux buffers or literal `send-keys`, not evaluated as a
  local shell command.

This makes switching providers equivalent to attaching another session.

## Authentication and secrets

`oauth-device` providers run their official CLI login command in the
background. HandAI displays the URL, QR code, device code, and bounded status
output but does not receive the resulting OAuth token. Browser return codes can
be entered with the on-screen or phone keyboard.

`token-env` remains available for custom integrations and managed gateways.
Secrets are stored locally with restrictive permissions and can be protected by
the optional PIN-backed credential store. Remote agent tokens should normally
remain on the remote host.

## Interfaces

`handai.pixelgui` renders a fixed 640×480 logical canvas through SDL2 using a
small built-in bitmap font. On the handheld SDL uses KMSDRM directly; X11,
Wayland, pygame, and external fonts are unnecessary. Keyboard, game-controller,
evdev, and media-key input are normalized into the same actions.

Before attaching to tmux, the GUI releases SDL so the terminal application can
own the console. It recreates the renderer after detach. The curses frontend
uses the same core modules and remains the serial/QEMU fallback.

## Phone keyboard

`handai.phone` starts a temporary standard-library HTTP service for one selected
tmux session. A random pairing secret in the QR URL is exchanged for an
`HttpOnly`, `SameSite=Strict` cookie and removed from the URL by redirect.
Submissions also require CSRF validation.

Local text is inserted literally. Remote text is base64-encoded, transferred
over SSH, loaded into a tmux buffer, and pasted. Tailscale addresses are
preferred over plain LAN addresses.

## Voice and Codex control

Microphone recordings stay on the handheld and are transcribed by whisper.cpp.
Normal voice input produces editable text for a selected agent session.

Codex Voice Control sends the transcript as untrusted data to an already
authenticated Codex tmux session. Codex may respond only with:

```text
HANDAI_ACTION <random nonce> <allowlisted action>
```

The nonce, parser, and fixed action list prevent arbitrary command execution.
Filesystem access and shell commands are outside the protocol. Sensitive GUI
actions still require the normal physical confirmation.

## Versioned application updates

The immutable image contains a factory application at `/opt/handai`. Verified
online updates are extracted into version directories under
`/data/handai/updates/releases`. Atomic `current` and `previous` symlinks choose
the active version.

The launcher tries the active update first. If it cannot start, it falls back
to the previous release or the immutable factory copy. The updater validates
HTTPS URLs, size, SHA-256, required files, archive paths, and file types before
activation. See [UPDATES.md](UPDATES.md).

## Dependency boundary

The application core uses the Python standard library. The SDL frontend binds
the system SDL2 library through `ctypes`. This avoids pip dependencies in the
minimal Buildroot image and keeps application update bundles portable across
compatible HandAI OS releases.
