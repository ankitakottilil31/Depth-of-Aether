"""Load the remaster's packed sprites and prepare small reusable effects."""
from math import sin
from pathlib import Path

import pygame as pg

ASSETS = Path(__file__).resolve().parent / "assets"
CELL = 52
PROPS = ("tomb", "statue", "column", "banner", "shelf", "desk", "books", "armor",
         "crystal", "machine", "treasure", "portal", "fountain", "growth", "forge", "bones")
VIGNETTES = ("gate", "altar", "camp", "meal", "shattered", "throne", "chain", "sealed",
             "candles", "shackle", "conduit", "valve", "weapons", "pottery", "vines", "grille")
PROP_HEIGHTS = (
    (22, 37, 14), (30, 43, 18), (32, 38, 19), (29, 33, 16),
    (30, 39, 20), (23, 30, 14), (11, 15, 8), (29, 38, 19),
    (23, 33, 16), (29, 41, 17), (23, 31, 15), (34, 40, 20),
    (26, 35, 16), (16, 24, 12), (24, 33, 13), (11, 14, 8),
    (28, 36, 19), (23, 31, 15), (13, 18, 10), (17, 24, 13),
    (23, 30, 13), (32, 42, 22), (24, 32, 15), (30, 41, 21),
    (17, 23, 14), (10, 16, 7), (16, 24, 12), (24, 30, 15),
    (26, 32, 16), (13, 19, 9), (24, 31, 17), (26, 33, 17),
)
RELICS = ("chest", "open", "coin", "potion", "attack", "dash", "torch", "health")


def load_cells(name):
    atlas = pg.image.load(ASSETS / f"{name}.png").convert_alpha()
    cells = []
    for row in range(4):
        for col in range(4):
            cell = atlas.subsurface((col * CELL, row * CELL, CELL, CELL))
            cells.append(cell.subsurface(cell.get_bounding_rect()).copy())
    return cells


def resized(sprite, height):
    width = max(1, round(sprite.get_width() * height / max(1, sprite.get_height())))
    return pg.transform.scale(sprite, (width, height))


class Art:
    def __init__(self):
        self.cover_source = pg.image.load(ASSETS / "title-art.png").convert()
        self.materials = pg.image.load(ASSETS / "materials.png").convert()
        props = load_cells("architecture") + load_cells("vignettes")
        characters = load_cells("characters")
        relics = load_cells("relics")
        self.props = {(key, scale): resized(sprite, heights[0 if scale == "normal" else
                                                          1 if scale == "large" else 2])
                      for key, sprite, heights in zip(PROPS + VIGNETTES, props, PROP_HEIGHTS)
                      for scale in ("normal", "large", "small")}
        self.portal = self.prop("portal", "large")
        self.icons = dict(zip(RELICS, relics))
        self.icon = characters[0]
        self.portrait = resized(characters[0].subsurface((0, 0, characters[0].get_width(), 14)), 31)
        groups = {"hero": characters[:8] + load_cells("motion"), "guard": characters[8:12],
                  "wraith": characters[12:16], "guardian": relics[8:12], "slime": relics[12:16]}
        self.actors = {}
        for kind, frames in groups.items():
            for index, frame in enumerate(frames):
                for flip in (False, True):
                    image = pg.transform.flip(frame, flip, False)
                    if kind == "wraith":
                        image.set_alpha(222)
                    self.actors[kind, index, flip, False] = image
                    flash = image.copy()
                    flash.fill((75, 45, 37, 0), special_flags=pg.BLEND_RGB_ADD)
                    self.actors[kind, index, flip, True] = flash
        self.shadow = pg.Surface((42, 14), pg.SRCALPHA)
        for i, alpha in enumerate((25, 43, 64, 95)):
            pg.draw.ellipse(self.shadow, (8, 8, 16, alpha), (i * 3, i, 42 - 6 * i, 14 - 2 * i))
        self.haze = pg.Surface((96, 20), pg.SRCALPHA)
        for i, alpha in enumerate((3, 5, 8, 11, 15)):
            pg.draw.ellipse(self.haze, (155, 162, 192, alpha), (i * 7, i, 96 - 14 * i, 20 - 2 * i))

    def prop(self, key, scale="normal"):
        return self.props[key, scale]

    @staticmethod
    def radial(radius, color):
        result = pg.Surface((radius * 2, radius * 2)).convert()
        for r in range(radius, 0, -1):
            strength = (1 - r / radius) ** 1.8
            pg.draw.circle(result, tuple(round(value * strength) for value in color),
                           (radius, radius), r)
        return result

    def actor(self, surface, entity, kind, point, time, death_age=0):
        x, y = point
        surface.blit(self.shadow, self.shadow.get_rect(center=(x, y + 2)))
        step = int(time * 11) % 2
        if kind == "hero":
            facing = entity.facing
            side = 1 if abs(facing.x) >= abs(facing.y) else 2 if facing.y < 0 else 0
            flip = facing.x > 0 if side == 1 else False
            stride = (0, 4, 0, 8)[int(time * 15) % 4] if entity.walking else 0
            frame = side + stride
            if entity.collect_pose and not entity.walking:
                frame = 17 if entity.collect_pose > .12 else 18
            if entity.dashing:
                frame = (13, 12, 14)[side]
                flip = facing.x < 0 if side == 1 else False
            if entity.slash:
                frame = 22 if side == 2 else 3 if entity.slash > .085 else 15
                flip = entity.swing_direction.x < 0
            if entity.invulnerable > .52:
                frame = 16 if entity.invulnerable > .62 else 7
            if not entity.health:
                frame = 19 + min(2, int(death_age * 7))
            flash = entity.invulnerable > .52 and entity.health > 0
        else:
            kind = entity.kind
            flip = entity.facing_left
            frame = step if entity.walking else 0
            if kind == "wraith":
                frame = int(time * 7 + entity.position.x) % 3
                y -= 3 + round(sin(time * 6 + entity.position.x) * 2)
            if kind == "slime":
                frame = int(time * 8 + entity.position.x) % 3
            if entity.windup:
                frame = 3 if kind == "wraith" else 2
            elif entity.cooldown > .65:
                frame = 3
            flash = entity.flash > .06
        sprite = self.actors[kind, frame, flip, flash]
        surface.blit(sprite, sprite.get_rect(midbottom=(x, y + 4)))

    def item(self, surface, kind, point, time, opened=False):
        x, y = point
        sprite = self.icons["open" if opened else kind]
        if kind != "chest":
            y -= round(sin(time * 5 + x) * 1.2) + 1
        surface.blit(sprite, sprite.get_rect(center=(x, y)))

    def torch(self, surface, point, time):
        x, y = point
        sprite = self.icons["torch"]
        surface.blit(sprite, sprite.get_rect(midbottom=(x, y + 6)))
        for index in range(3):
            phase = (time * 8 + index * 4) % 10
            px = x + round(sin(time * 9 + index * 4) * phase / 3)
            pg.draw.line(surface, ("#ffce83", "#a86359", "#e5a66b")[index],
                         (px, round(y - 3 - phase)), (px, round(y - 4 - phase)))
