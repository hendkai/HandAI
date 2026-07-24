# Tailscale and the phone keyboard

HandAI uses two separate QR flows:

- Tailscale enrollment joins the handheld to a Tailnet.
- Phone Keyboard creates a short-lived input channel for one selected session
  or secret field.

## Tailscale enrollment

HandAI runs `tailscale login --timeout=10s`, accepts only a URL under
`https://login.tailscale.com/`, and displays it as a QR code. Authentication is
completed in the phone browser. The node state is stored under
`/data/tailscale`, not in the HandAI configuration.

The device image starts `tailscaled` after mounting `/data`. Status and logout
are available in the same menu.

## Session keyboard

1. Start or leave open a HandAI/tmux session.
2. Choose **Phone Keyboard** from the main menu.
3. Select the destination session.
4. Scan the QR code and enter text in the phone browser.
5. Press **B** on the handheld to revoke access immediately.

HandAI prefers an active Tailscale IPv4 address and otherwise uses the local
Wi-Fi address. Every launch creates a random 192-bit pairing secret. On first
use, the secret is exchanged for an `HttpOnly`, `SameSite=Strict` cookie and
removed from the URL. Submissions also require a CSRF token.

The service expires after 15 minutes, limits input to 4096 characters, disables
caching, and applies restrictive referrer, MIME, and Content Security Policy
headers. Text is inserted literally through tmux and is not evaluated as a
local shell line.

Plain LAN HTTP is not encrypted and should only be used on a trusted network.
With a Tailscale address, traffic travels through the encrypted Tailnet. The
pairing URL is a temporary secret and must not be shared.

## Entering long secrets and OAuth return codes

When configuring a Hermes server or OpenClaw gateway, choose **Enter token with
phone**. The handheld shows a one-time QR code and stores the submitted value
directly in the local credential store.

Provider login screens can use the same mechanism for long browser return
codes. A tokenless connection works only when the remote service itself allows
tokenless access.

For remote sessions, the selected workspace is a directory on the remote host,
not a special folder on the handheld.
