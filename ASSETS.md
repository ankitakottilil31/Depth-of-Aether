# Asset provenance and licensing

The game ships its own artwork and uses no third-party game art packs. The project code and its original artwork are distributed under the repository’s [MIT license](LICENSE), to the extent the artwork is protectable.

| Asset | Source and use |
| --- | --- |
| `assets/title-art.png` | Original title illustration, generated with the built-in ImageGen tool and framed by the in-game parallax menu |
| `assets/characters.png` | ImageGen source sheet, keyed and packed for directional Wayfarer poses, skeleton warriors and wraiths |
| `assets/motion.png` | ImageGen follow-up sheet using the Wayfarer atlas as a visual reference, with walk steps, dash directions, follow-through, recoil, collection, and defeat poses |
| `assets/relics.png` | ImageGen source sheet, keyed and packed for loot, action icons, torches, stone guardians and slimes |
| `assets/architecture.png` | ImageGen source sheet, keyed and packed for gothic furniture, shrine props and portals |
| `assets/vignettes.png` | ImageGen source sheet for altars, the throne, ironwork, laboratory equipment, vines and other room details |
| `assets/materials.png` | ImageGen ground atlas, downsampled and cut into region-specific paving, inlays and material variations |
| `art.py`, `rendering.py` | Runtime wall trim, lights, shadows, effects, and compositing |
| `audio.py` | Original synthesized game effects |
| `docs/*.png` | Actual in-game renderer captures and a preview of the runtime atlases |

The source briefs asked for original, clustered pixel art with charcoal stone, antique gold, burgundy textiles, and turquoise or violet arcane lighting. The cover brief called for a monumental gothic doorway, two statues, contrasting amber fire, and the silver-hooded Wayfarer at the threshold. Atlas briefs specified a fixed 4×4 order with chroma-key isolation for props and animation poses. The material brief specified overhead slate, mossy mosaic, obsidian inlays, and riveted iron. The built-in image tool produced the input bitmaps. `tools/prepare_art.py` applies chroma removal and nearest-neighbor packing to the asset sheets, while the game loads only the packed runtime PNGs.

Reviewed alternatives included [Kenney Tiny Dungeon](https://kenney.nl/assets/tiny-dungeon) and [OpenGameArt Dungeon Tileset](https://opengameart.org/content/dungeon-tileset). Both pages list CC0 artwork. Their 16-pixel kit styles were considered separately from the original Hollow Kingdom art. Neither pack is included.

The interface requests Georgia and Segoe UI from the operating system and falls back through Pygame if they are missing. Fonts are not redistributed. Pygame CE is a separate LGPL v2.1 dependency. [Pygame CE package distribution](https://pypi.org/project/pygame-ce/2.5.8/).
