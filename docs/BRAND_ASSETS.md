# Provider brand assets

HandAI uses small monochrome pixel adaptations of provider marks so they remain
recognizable on the handheld's 640×480 display. The runtime artwork is encoded
as 16×16 pixel masks in `handai/pixelgui.py`; no network request or external
image library is required.

The adaptations follow these upstream assets:

- **Claude:** `ProviderIcon-claude.svg` in the
  [OpenClaw provider icon set](https://github.com/openclaw/openclaw/tree/main/apps/macos/Sources/OpenClaw/Resources/ProviderIcons)
- **Codex / OpenAI:** `ProviderIcon-codex.svg` in the
  [OpenClaw provider icon set](https://github.com/openclaw/openclaw/tree/main/apps/macos/Sources/OpenClaw/Resources/ProviderIcons)
- **Hermes:** the caduceus mark used by
  [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent/blob/main/website/static/img/favicon.svg)
- **OpenCode:** the square mark from
  [anomalyco/opencode](https://github.com/anomalyco/opencode/blob/dev/packages/console/app/src/asset/brand/opencode-logo-dark-square.svg)
- **OpenClaw:** the lobster mark from
  [openclaw/openclaw](https://github.com/openclaw/openclaw/blob/main/ui/public/favicon.svg)

Provider names and logos are trademarks of their respective owners. Their use
in HandAI identifies compatible software and does not imply affiliation or
endorsement. HandAI's license does not grant rights to third-party trademarks.
