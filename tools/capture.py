"""Render repeatable portfolio screenshots through the shipping game renderer."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pygame as pg

from art import ASSETS
from camera import target_for
from game import Game
from player import Vector, tile_center
from settings import HEIGHT, WIDTH


def move_camera(game, tile, facing=(0, -1)):
    game.player.position = tile_center(tile)
    game.player.facing = Vector(facing)
    game.camera = target_for(game.player, game.zoom)
    game.fade = 0
    game.reveal()


def capture(game, target, name):
    game.draw(target)
    pg.image.save(pg.transform.scale(target, (WIDTH * 2, HEIGHT * 2)),
                  ROOT / "docs" / f"{name}.png")


def asset_preview(game):
    preview = pg.Surface((640, 350))
    preview.fill("#171724")
    game.ui.label(preview, "The Hollow Kingdom", 22, 14, "#f7dba8", game.ui.serif)
    for index, name in enumerate(("characters", "motion", "architecture", "relics", "vignettes")):
        x = 16 + index * 122
        atlas = pg.image.load(ASSETS / f"{name}.png").convert_alpha()
        rect = pg.Rect(x, 61, 116, 149)
        game.ui.panel(preview, rect)
        preview.blit(pg.transform.scale(atlas, (108, 108)), (x + 4, 91))
        game.ui.label(preview, name.title(), rect.centerx, 76, "#8fd8c8", center=True)
    for index, title in enumerate(("Crypt", "Verdant", "Sanctum", "Forge")):
        x = 16 + index * 154
        game.ui.label(preview, title, x + 68, 254, "#8fd8c8", center=True)
        strips = game.art.materials.subsurface((0, index * 32, 128, 32))
        preview.blit(pg.transform.scale(strips, (141, 47)), (x + 2, 270))
    pg.image.save(pg.transform.scale(preview, (1280, 700)), ROOT / "docs" / "asset-preview.png")


def showcase():
    pg.init()
    pg.display.set_mode((WIDTH, HEIGHT))
    target = pg.Surface((WIDTH, HEIGHT)).convert()
    game = Game()
    game.time = 2
    capture(game, target, "title")
    asset_preview(game)

    game.start("HOLLOW")
    move_camera(game, game.dungeon.start)
    game.player.facing = Vector(1, 0)
    capture(game, target, "dungeon")
    for title, file in (("Forgotten Cathedral", "cathedral"), ("Secret Treasury", "treasury")):
        for seed in ("HOLLOW", "VIGIL", "ARCANA"):
            game.start(seed)
            chamber = next((room for room, theme in game.chambers.items() if theme.name == title), None)
            if chamber:
                move_camera(game, chamber.center)
                game.room_age = 3
                capture(game, target, file)
                break

    game.start("HOLLOW")
    for level, name in ((2, "verdant"), (3, "sanctum"), (4, "forge")):
        game.level = level
        game.load_floor()
        move_camera(game, game.dungeon.start)
        capture(game, target, name)

    game.start("HOLLOW")
    room = next(room for room, chamber in game.chambers.items() if chamber.name == "Forgotten Cathedral")
    move_camera(game, room.center, (1, 0))
    guard = next((enemy for enemy in game.enemies if enemy.kind == "guard"), None)
    guard.position = game.player.position + Vector(22, 1)
    game.attack()
    capture(game, target, "combat")
    game.set_state("pause")
    capture(game, target, "pause")
    game.select(1)
    game.change_settings(3)
    game.ui.selected = 4
    capture(game, target, "settings")

    game.set_state("play")
    guard.position = game.player.position + Vector(18, 0)
    game.player.cooldown = 0
    game.attack()
    assert guard not in game.enemies
    guard = game.enemies[0]
    game.player.health = 5
    game.player.slash = 0
    game.hit_stop = 0
    guard.position = game.player.position + Vector(11, 0)
    guard.alert, guard.windup = True, .01
    game.update(.04, Vector())
    assert game.state == "dead"
    game.update(.8, Vector())
    capture(game, target, "game-over")
    game.set_state("scores")
    capture(game, target, "scores")

    game.set_state("title")
    game.select(1)
    game.architect.decorated = True
    capture(game, target, "architect")
    pg.quit()


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        with patch("storage.score_path", return_value=Path(folder) / "scores.json"):
            showcase()
