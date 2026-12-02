import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame as pg

from enemies import Enemy
from game import Game
from items import Item
from player import Player, Vector, move_actor, tile_at, tile_center
from storage import load_score


class GameplayTests(unittest.TestCase):
    def test_potion_waits_for_an_injured_player_and_caps_health(self):
        player = Player(tile_center((1, 1)))
        potion = Item.at("potion", (1, 1))
        self.assertIsNone(potion.collect(player))
        player.hurt(15)
        self.assertEqual(potion.collect(player), (0, 15))
        self.assertEqual(player.health, 100)

    def test_collision_and_wall_sliding(self):
        floor = {(0, 0), (0, 1), (0, 2)}
        position = tile_center((0, 0))
        move_actor(position, Vector(90, 27), floor)
        self.assertLessEqual(position.x, 12)
        self.assertAlmostEqual(position.y, 35)

    def test_combat_direction_cooldown_invulnerability_and_death(self):
        floor = {(x, 0) for x in range(5)}
        player = Player(tile_center((2, 0)))
        player.facing = Vector(1, 0)
        front = Enemy("guard", (3, 0), 1)
        behind = Enemy("guard", (1, 0), 1)
        self.assertEqual(player.attack([front, behind], floor), [front])
        self.assertEqual(front.health, 1)
        self.assertEqual(behind.health, 2)
        self.assertIsNone(player.attack([front], floor))
        player.update(.4, Vector(), floor)
        self.assertEqual(player.attack([front], floor), [front])
        self.assertEqual(front.health, 0)
        self.assertTrue(player.hurt(30))
        self.assertFalse(player.hurt(30))
        player.update(.8, Vector(), floor)
        self.assertTrue(player.hurt(80))
        self.assertEqual(player.health, 0)

    def test_wall_blocks_sword(self):
        player = Player(Vector(12, 12))
        player.facing = Vector(1, 1).normalize()
        enemy = Enemy("wraith", (1, 1), 1)
        enemy.position = Vector(20, 20)
        self.assertEqual(player.attack([enemy], {(0, 0), (1, 1)}), [])

    def test_enemy_chases_around_two_corners_and_attacks(self):
        floor = {(0, y) for y in range(4)} | {(x, 3) for x in range(4)}
        floor |= {(3, y) for y in range(4)}
        enemy = Enemy("guard", (0, 0), 1)
        player = Player(tile_center((3, 0)))
        # Already alerted by an earlier sighting, now pursue around a blind corner.
        enemy.alert = True
        for _ in range(400):
            enemy.update(1 / 60, player, floor)
            self.assertIn(tile_at(enemy.position), floor)
            if player.health < 100:
                break
        self.assertLess(player.health, 100)


class GameScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.init()
        pg.display.set_mode((480, 270))

    @classmethod
    def tearDownClass(cls):
        pg.quit()

    def test_expedition_loot_transition_persistence_and_screens(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("storage.score_path", return_value=Path(folder) / "scores.json"):
                game = Game()
                target = pg.Surface((480, 270))
                game.draw(target)
                game.select(0)
                game.draw(target)
                game.event(pg.event.Event(pg.TEXTINPUT, text="GENESIS"))
                game.select(0)
                self.assertEqual(game.seed, "GENESIS")
                self.assertEqual(game.level, 1)
                chest = next(item for item in game.items if item.kind == "chest")
                game.player.position = chest.position.copy()
                game.interact()
                self.assertTrue(chest.opened)
                game.update(1 / 60, Vector())
                self.assertEqual(game.coins, 3)
                game.player.position = game.exit.copy()
                game.interact()
                for _ in range(54):
                    game.update(1 / 60, Vector())
                    game.draw(target)
                self.assertEqual(game.level, 2)
                self.assertEqual(game.score, 325)
                game.record()
                self.assertEqual(load_score(), 325)
                for state in ("pause", "controls", "dead", "title"):
                    game.set_state(state)
                    game.draw(target)
