# Depths of Aether: The Hollow Kingdom

A dark-fantasy roguelike built in Python and Pygame CE. Guide the Wayfarer through burial chambers, flooded ruins, arcane laboratories, and the Ember Forge. Read attack tells, claim the kingdom’s relics, and carry your score as deep as you can.

![The Hollow Kingdom title screen](docs/title.png)

## Run on Windows

Install Python 3.10–3.15, open a terminal in this folder, and run:

```powershell
python -m pip install -r requirements.txt
python main.py
```

Select **Begin Descent** and leave the seed blank for a new world, or enter a seed to replay it. You can also launch directly with `python main.py --seed HOLLOW`. All game art and audio work offline. If an audio device is unavailable, the game continues silently.

| Control | Action |
| --- | --- |
| WASD / arrow keys | Move |
| Space / J | Swing the sword |
| Left Shift | Dash in the facing direction |
| E / Enter | Open a nearby chest or descend |
| Tab | Expand or collapse the minimap |
| Esc / F2 | Pause / open settings |
| M / F11 | Toggle sound / fullscreen |

Walk over coins and healing potions to collect them. Potions stay on the ground at full health. The portal takes you to the next depth and restores up to 12 health. Settings and the local leaderboard live under `%LOCALAPPDATA%\DungeonGenesis` on Windows, with the home directory as a fallback.

## The four regions

| Region | Character |
| --- | --- |
| Forgotten Crypt | Carved sarcophagi, tarnished silver and amber candlelight |
| Verdant Ruins | Damp mosaics, moss, hanging roots and luminous mushrooms |
| Abyssal Sanctum | Obsidian, inlaid power channels, crystal arrays and spectral light |
| Ember Forge | Riveted iron, glowing grates, chainwork and furnaces |

Rooms receive deterministic architectural templates layered onto the expedition’s seeded grid. The same seed, room-count tuning, and depth reproduce the same layout and decoration. Placement keeps the spawn, exit, lights, and initial entity tiles clear. Scenery is passable and sorted by its ground position. The camera renders the pixel world separately from the letterboxed interface. Settings offer a wider camera, lower atmospheric density, reduced camera shake, larger HUD labels, hold-to-swing, and volume.

## Dungeon Architect

Open the laboratory from the title screen and choose **Rooms & Corridors**, **Binary Partition**, or **Cellular Automata**. The tuning buttons adjust target room count, partition depth, or smoothing passes. Enter a seed or randomize it. Select **Begin this seed** to play the configured rooms-and-corridors dungeon.

- **Generation timeline.** Reset, step, scrub, or play at 1×, 2×, or 4×. Frames record the actual accepted room, carved link, connected partition, smoothing pass, and final validation state.
- **Map inspection.** Scroll to zoom and drag with the middle button to pan. Toggle the tile grid, room bounds, connection links, or decorated preview.
- **Route inspection.** Left-click a floor tile to set the goal and right-click to set the start. Switch BFS and A*, then choose **Run search** to replay the real expansion order. The inspector shows connectivity and shortest-path length.
- **Keyboard.** Up and Down select controls, Enter activates a control, Left and Right step through the current timeline, Space toggles playback, and Esc returns to the title screen.

The expedition’s original generator rejects overlapping room proposals and carves L-shaped links to adjacent rooms in its connection tree. BFS identifies the farthest reachable room center for the exit. Binary partitioning connects sibling partitions bottom-up, while the cave simulation retains its largest connected component. Enemy navigation still uses the shared four-way BFS and the game’s wall collision.

![Dungeon Architect](docs/architect.png)

## Gallery

| Play | Interface |
| --- | --- |
| [Initial descent](docs/dungeon.png) | [Pause](docs/pause.png) |
| [Forgotten Cathedral](docs/cathedral.png) | [Settings](docs/settings.png) |
| [Combat](docs/combat.png) | [Game over](docs/game-over.png) |
| [Secret Treasury](docs/treasury.png) | [Leaderboard](docs/scores.png), [asset preview](docs/asset-preview.png) |
| [Verdant Ruins](docs/verdant.png), [Abyssal Sanctum](docs/sanctum.png), [Ember Forge](docs/forge.png) | [Original build audit](docs/visual-audit.md) |

## Development

```powershell
python -m unittest discover -s tests -v
python tools/capture.py
```

The screenshot script runs the production renderer with SDL’s dummy drivers and stages repeatable seeded scenes. The suite covers 128 expedition seeds, deterministic dressing over another 128 seeded layouts, alternative level generation, routes and wall collision, combat, dash, settings and leaderboard persistence, and HUD layout at 1280×720, 1366×768, 1600×900, and 1920×1080.

| Files | Responsibility |
| --- | --- |
| `game.py`, `player.py`, `enemies.py`, `items.py` | Expedition state and gameplay |
| `dungeon.py`, `pathfinding.py`, `layouts.py`, `architect.py` | Generation, search, and the interactive laboratory |
| `camera.py`, `rendering.py`, `scenery.py`, `art.py` | Viewport, world layers, room themes, and assets |
| `main.py`, `ui.py`, `audio.py`, `storage.py` | Window, interface, synthesized sound and persistence |
| `tools/prepare_art.py`, `tools/capture.py`, `tests/` | Asset preparation, renderer captures, and regression tests |

See [asset provenance and licenses](ASSETS.md) and the [remaster verification notes and changed files](docs/remaster-notes.md).
