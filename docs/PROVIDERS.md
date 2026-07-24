# Providers and authentication

Providers are declared in the `providers` array of
`~/.config/handai/handai.json`.

```json
{
  "id": "my-agent",
  "label": "My Agent",
  "command": ["my-agent"],
  "auth": "oauth-device",
  "auth_methods": ["oauth-device"],
  "login_command": ["my-agent", "login"],
  "allowed_modes": ["local", "devbox"],
  "skills_dir": "~/.my-agent/skills"
}
```

Important fields:

- `id`: stable identifier used in session names and preferences;
- `label`: user-facing name;
- `command`: executable and fixed arguments;
- `auth_methods`: supported authentication types;
- `oauth_profiles`: labeled login commands when a CLI offers several accounts;
- `allowed_modes`: modes in which the provider may run;
- `skills_dir`: provider-specific skill directory;
- `token_env`: environment variable for a custom `token-env` provider.

## OAuth

For `oauth-device`, HandAI launches the official provider CLI without exposing a
terminal and renders its URL, QR code, device code, and live status. If the
browser returns a code, **Paste Login Code** sends it to the waiting CLI through
the on-screen or phone keyboard. HandAI does not store or display the OAuth
token produced by the CLI.

OAuth can run locally or on an allowed SSH host. This matters because renewable
credentials must live on the same computer that will later run the agent.
Local CLI state uses `/data/handai/home` and survives application updates.

The shipped profiles cover:

- Claude Code through `claude auth login`;
- Codex through `codex login --device-auth`;
- Hermes through its available OAuth account profiles;
- OpenCode through its device-capable subscription profiles;
- OpenClaw through its official device-code flow.

Commands remain data-driven so CLI changes can be corrected without rewriting
the GUI.

## Managed remote targets

**Settings → Remote Devices** creates:

- **SSH computers:** key pairing, connectivity test, tmux validation, agent and
  workspace discovery;
- **OpenClaw gateways:** direct TUI access through URL plus optional token;
- **Hermes servers:** terminal client for the Sessions API.

Public gateway URLs must use TLS. Localhost, mDNS, and Tailnet addresses may use
plain `ws://` where appropriate. Gateway and service tokens are separate from
agent OAuth and remain in the PIN-capable credential store.

## Tokens over SSH

Do not put a token inline in an SSH command: it can become visible in the remote
process list. Preferred approaches:

1. authenticate the agent on the remote host and let it read its own credentials;
2. provision a restrictive remote environment file through HandAI's dedicated
   secure provisioning flow;
3. use SSH `SendEnv` only when the remote `sshd` explicitly accepts the variable.

For normal OAuth providers, option 1 is the intended design. The handheld acts
as the remote control and does not need the agent token.

## Shipped provider IDs

| ID | CLI | Typical authentication |
|---|---|---|
| `claude` | Claude Code | Claude subscription OAuth |
| `codex` | OpenAI Codex CLI | ChatGPT/Codex device OAuth |
| `codex-remote` | Codex remote wrapper | Existing remote login |
| `hermes` | Hermes Agent | Configured OAuth profile |
| `opencode` | OpenCode | Device-capable provider login |
| `openclaw` | OpenClaw | Official device-code flow |
