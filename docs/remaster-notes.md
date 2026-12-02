# Remaster verification and changed files

## Verification

- Windows, Python 3.15.2, Pygame CE 2.5.8, SDL 2.32.10.
- 19 automated tests. The suite exercises 128 expedition seeds across ten depths, 128 independently seeded scenery layouts, and 24 seeds each for the two alternative algorithms.
- The HUD was rendered and checked at 1280×720, 1366×768, 1600×900 and 1920×1080, with additional viewport checks for taller and smaller windows.
- The Windows entry point was exercised with the SDL dummy drivers and scripted events for fullscreen, Architect, seeded descent, pause/resume, and quit.
- Screenshots come from the shipping renderer. The capture script stages some room and combat positions for repeatability. The screenshots were inspected for framing, material repetition, chroma fringes, text contrast and HUD bounds. The final pass changed the floor materials, removed key-color spill, moved the chamber name away from the landmark, increased label weight, and gave cathedrals a different floor arrangement from tomb chambers.
- A 360-frame dummy-driver Crypt sequence averaged 0.95 ms per frame for simulation and rendering, with a 2.02 ms 95th percentile. It excludes monitor presentation, a physical GPU and audio-device performance.

## Remaining limits

- The visual review and launch smoke test used SDL dummy drivers. Physical monitor behavior, speaker output and a complete manual playthrough were outside this verification. Python 3.10 grammar was checked and Python 3.15.2 ran the suite.
- The default campaign preserves the room-and-corridor generator in every region. Binary partitioning and cellular automata are available in the laboratory. The laboratory’s decorated view is a compact map preview using the same scenery plans as the expedition.
- Room props are passable. The large features and wall shapes provide the visual architecture while the original tile grid defines walkability.
- The controls page shows the shipped bindings. Settings allow hold-to-swing, volume, magnification, label size, shake and atmosphere density.
- Player and enemy sprites use finite pose sheets. Effects include real combat collision, hit-stop, recoil, and staged death/dissolve frames. There is no skeletal animation runtime.

## Changed files

| Area | Files |
| --- | --- |
| Updated game entry point and gameplay | `main.py`, `game.py`, `player.py`, `enemies.py`, `dungeon.py`, `pathfinding.py`, `settings.py`, `audio.py`, `storage.py` |
| Updated presentation | `art.py`, `ui.py` |
| New presentation modules | `camera.py`, `rendering.py`, `scenery.py` |
| New laboratory modules | `architect.py`, `layouts.py` |
| Assets | `assets/title-art.png`, `assets/characters.png`, `assets/motion.png`, `assets/architecture.png`, `assets/vignettes.png`, `assets/materials.png`, `assets/relics.png` |
| Tools and tests | `tools/prepare_art.py`, `tools/capture.py`, `tests/test_remaster.py`, `tests/test_gameplay.py` |
| Documentation | `README.md`, `ASSETS.md`, `docs/visual-audit.md`, `docs/remaster-notes.md` |
| Renderer captures | `docs/title.png`, `docs/dungeon.png`, `docs/cathedral.png`, `docs/combat.png`, `docs/treasury.png`, `docs/verdant.png`, `docs/sanctum.png`, `docs/forge.png`, `docs/pause.png`, `docs/settings.png`, `docs/game-over.png`, `docs/scores.png`, `docs/architect.png`, `docs/asset-preview.png` |
