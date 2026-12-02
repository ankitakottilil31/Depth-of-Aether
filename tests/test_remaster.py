"""Regression coverage for art placement, camera, interface, and the Architect."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame as pg

from architect import Architect, search
from camera import logical_point, target_for, viewport
from dungeon import generate
from game import Game
from layouts import automata, partition
from pathfinding import find_path, flood
from player import Player, Vector, tile_at, tile_center
from scenery import REGIONS, plan
from settings import HEIGHT, WIDTH
from storage import load_scores, preferences


class CameraTests(unittest.TestCase):
    def test_viewports_letterbox_and_map_input_to_ui(self):
        for width, height in ((1280, 720), (1366, 768), (1600, 900), (1920, 1080),
                              (1920, 1200), (640, 400), (352, 250)):
            with self.subTest(width=width, height=height):
                rect = viewport((width, height))
                self.assertTrue(pg.Rect(0, 0, width, height).contains(rect))
                self.assertLess(abs(rect.width / rect.height - 16 / 9), .01)
                cx, cy = logical_point(rect.center, rect)
                self.assertLessEqual(abs(cx - WIDTH // 2), 1)
                self.assertLessEqual(abs(cy - HEIGHT // 2), 1)
                self.assertEqual(logical_point((rect.right, rect.bottom), rect), (-1, -1))

    def test_lookahead_biases_camera_and_zoom(self):
        actor = Player(Vector(220, 160))
        actor.facing = Vector(1, 0)
        near = target_for(actor, 2)
        self.assertGreater(near.x, actor.position.x - WIDTH / 4)
        self.assertLess(target_for(actor, 1).x, near.x)
        actor.walking = True
        self.assertGreater(target_for(actor, 2).x, near.x)

    def test_dash_breaks_neither_collision_nor_cooldown(self):
        floor = {(1, 1), (2, 1)}
        actor = Player(tile_center((1, 1)))
        actor.facing = Vector(1, 0)
        actor.dash()
        for _ in range(20):
            actor.update(1 / 60, Vector(), floor)
        self.assertIn(tile_at(actor.position), floor)
        self.assertLessEqual(actor.position.x, 44)
        self.assertGreater(actor.dash_cooldown, 0)
        self.assertEqual(actor.dashing, 0)


class SceneryTests(unittest.TestCase):
    def test_seeded_templates_never_occupy_gameplay_anchors(self):
        for index in range(128):
            seed, level = f"scenery-{index}", index % 8 + 1
            dungeon = generate(seed, level)
            region, rooms, props = plan(dungeon, seed, level)
            self.assertEqual((region, rooms, props), plan(dungeon, seed, level))
            self.assertEqual(region, REGIONS[(level - 1) % 4])
            self.assertEqual(set(rooms), set(dungeon.rooms))
            tiles = {prop.tile for prop in props}
            self.assertEqual(len(tiles), len(props))
            self.assertTrue(tiles <= dungeon.floor)
            anchors = {dungeon.start, dungeon.exit, *dungeon.torches,
                       *(tile for _, tile in dungeon.items + dungeon.enemies)}
            self.assertFalse(tiles & anchors)


class ArchitectTests(unittest.TestCase):
    def test_generation_frames_do_not_change_the_baseline(self):
        lab = Architect("HOLLOW")
        self.assertEqual(lab.dungeon, generate("HOLLOW"))
        self.assertEqual(lab.frames[-1][1], lab.dungeon.floor)
        self.assertLess(len(lab.frames[0][1]), len(lab.frames[-1][1]))
        self.assertTrue(any(reach < len(frame[1]) for reach, frame in
                            zip(lab.frame_reach, lab.frames)))
        self.assertEqual(lab.frame_reach[-1], len(lab.dungeon.floor))

    def test_alternative_layouts_are_connected_and_search_agrees(self):
        for seed in range(24):
            for algorithm in (partition, automata):
                frames = []
                dungeon = algorithm(str(seed), 2 + seed % 4,
                                    lambda _, floor, *_args: frames.append(frozenset(floor)))
                self.assertGreater(len(frames), 2)
                self.assertEqual(frames[-1], dungeon.floor)
                self.assertEqual(len(flood(dungeon.floor, dungeon.start)[1]), len(dungeon.floor))
                baseline = len(find_path(dungeon.floor, dungeon.start, dungeon.exit))
                self.assertGreater(baseline, 0)
                for method in ("A*", "BFS"):
                    expanded, path = search(dungeon.floor, dungeon.start, dungeon.exit, method)
                    self.assertEqual(len(path), baseline + 1)
                    self.assertEqual(len(set(expanded)), len(expanded))
                    self.assertEqual((path[0], path[-1]), (dungeon.start, dungeon.exit))


class RemasterScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pg.init()
        pg.display.set_mode((WIDTH, HEIGHT))

    @classmethod
    def tearDownClass(cls):
        pg.quit()

    def test_gameplay_hud_frames_fit_requested_resolutions(self):
        game = Game("HOLLOW")
        game.fade = 0
        game.expanded_map = True
        for width, height in ((1280, 720), (1366, 768), (1600, 900), (1920, 1080)):
            with self.subTest(width=width, height=height):
                rect = viewport((width, height))
                frame = pg.Surface((WIDTH, HEIGHT)).convert()
                game.draw(frame)
                scaled = pg.transform.scale(frame, rect.size)
                # The three outer HUD panels should leave an unscaled safe area
                # beyond their gold edges, including beside the expanded map.
                for x, y in ((12, 11), (12, 309), (470, 312), (WIDTH - 20 - 2 * 62 - 8, 11)):
                    point = (int((x + .5) * rect.width / WIDTH), int((y + .5) * rect.height / HEIGHT))
                    self.assertTrue(scaled.get_rect().collidepoint(point))
                    self.assertGreater(max(scaled.get_at(point)[:3]), 45)
                for state in ("pause", "settings", "dead", "controls", "scores", "title"):
                    self.assertTrue(all(frame.get_rect().contains(button)
                                        for button in game.ui.buttons(state)))

    def test_settings_and_run_records_survive_reload(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch("storage.score_path", return_value=Path(directory) / "scores.json"):
                game = Game("HOLLOW")
                game.set_state("settings")
                game.change_settings(4)
                game.change_settings(1)
                game.set_volume(35)
                game.add_points(45)
                game.record()
                game.record()
                self.assertEqual(preferences()["zoom"], 1)
                self.assertEqual(preferences()["volume"], 35)
                self.assertEqual(len(load_scores()), 1)
