# Shared skills hub

HandAI keeps downloaded agent skills in one persistent hub and adapts each
provider's expected skill path to it.

## Storage

The default hub is `$HANDAI_STATE/skills`, which resolves to
`/data/handai/skills` on the handheld. It survives root-filesystem and
application updates. The path can be overridden by configuration.

Every agent session receives `HANDAI_SKILLS=<hub>`.

## Gamepad-operated catalog

The Pixel Cockpit exposes three D-pad-operated lists from
[skills.sh](https://skills.sh):

- Top / most downloaded;
- Trending over the last 24 hours;
- Hot right now.

Catalog responses are cached for ten minutes. Each row shows rank, name, and
installation count. HandAI resolves and displays the source before asking for
download confirmation, so browsing and installation require no typed repository
address.

Accepted source forms include:

| Input | Resolution |
|---|---|
| `owner/repo` | GitHub repository archive |
| `https://github.com/owner/repo` | GitHub repository archive |
| `https://…/archive.zip` | ZIP download |
| `https://…/skill.md` | Single skill file |

## Provider adapters

Providers declare their expected `skills_dir`, for example:

```text
~/.claude/skills
~/.codex/skills
~/.config/opencode/skills
```

HandAI links those directories to the shared hub. Existing real directories are
preserved with a `*.handai-bak` suffix. Providers without a skill path are not
modified.

For SSH agents, the hub is synchronized to
`~/.local/state/handai/skills` on the remote host. HandAI prefers rsync and uses
tar-over-SSH as a fallback. It then creates the same provider-specific adapters
remotely.

## Security

- Downloads require explicit confirmation after source resolution.
- Only HTTP(S) sources are accepted.
- HandAI stores files but never automatically runs scripts from a skill.
- Archive extraction rejects path traversal.
- Community skills can contain unsafe instructions; review their files before
  allowing an agent to use them.
