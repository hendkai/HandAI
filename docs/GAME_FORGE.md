# Game Forge

Game Forge turns a short spoken or typed idea into a mini game that runs
directly in HandAI's native 640×480 interface.

## Creating a game

1. Open **Game Forge** from the home screen.
2. Select **Create a new game**.
3. Describe the idea by voice, phone/QR input, or the handheld keyboard.
4. Choose a running local or remote AI-agent session. If no session is
   available, HandAI creates a playable local draft.
5. HandAI validates and installs the result, then offers **Play now**.

Installed games appear by title in the Game Forge library and are controlled
with the D-pad. `B` returns to the library.

## Safety model

Generated Python, shell commands, executables, and arbitrary asset paths are
not accepted. The agent can only return a small JSON specification between
request markers. HandAI validates its fields and renders the game with its own
SDL interface.

Supported mechanics are:

- `collector`: collect targets while avoiding moving hazards;
- `dodger`: survive falling obstacles until the target score is reached;
- `snake`: steer, grow, and avoid walls and the snake's own body.

The agent may customize the title, description, mechanic, palette, speed, and
target score. Values are bounded before the game is saved.

## Storage and portability

Games are stored as readable JSON files under:

```text
$HANDAI_STATE/games/
```

This is on HandAI's persistent data partition in the release image, so online
application updates do not remove the user's game library. No additional
runtime, browser, network connection, or package installation is needed to
play an installed game.
