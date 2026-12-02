"""The Hollow Kingdom's screens and resolution-independent interface."""
from functools import lru_cache
from math import sin
from random import Random

import pygame as pg

from player import tile_at
from settings import GOLD, HEIGHT, IVORY, MAP_HEIGHT, MAP_WIDTH, WIDTH

TEAL = "#8fd8c8"
PAPER = "#efddc7"
BORDER = "#675144"
CONTROLS = (("WASD / Arrows", "Move the Wayfarer"), ("Space / J", "Swing the sword • hold to repeat"),
            ("Left Shift", "Dash in the facing direction"), ("E / Enter", "Open nearby chests or descend"),
            ("Tab", "Expand or collapse the map"), ("Esc", "Pause or back"),
            ("M", "Toggle sound"), ("F11", "Toggle fullscreen"))

MENUS = {
    "title": ("Begin Descent", "Dungeon Architect", "High Scores", "Settings", "Controls", "Exit"),
    "pause": ("Resume", "Settings", "Controls", "Return to Title"),
    "dead": ("Retry Same Seed", "Begin Descent", "Return to Title"),
    "controls": ("Back",),
    "seed": ("Begin Descent", "Back"),
    "scores": ("Back",),
    "settings": ("Display", "Audio", "Controls", "Accessibility", "Option A", "Option B", "Back"),
}


class UI:
    def __init__(self, art):
        self.art = art
        self.body = pg.font.SysFont("segoeui", 13, bold=True)
        self.small = pg.font.SysFont("segoeui", 10, bold=True)
        self.micro = pg.font.SysFont("segoeui", 9, bold=True)
        self.serif = pg.font.SysFont("georgia", 26)
        self.medium = pg.font.SysFont("georgia", 17)
        self.title = pg.font.SysFont("georgia", 43, bold=True)
        self.selected = 0
        self.cover = pg.transform.smoothscale(art.cover_source, (WIDTH + 10, HEIGHT + 6))
        self.menu_shade = pg.Surface((WIDTH, HEIGHT), pg.SRCALPHA)
        for x in range(390):
            strength = round(205 * (1 - x / 390) ** 1.1)
            pg.draw.line(self.menu_shade, (12, 10, 22, strength), (x, 0), (x, HEIGHT))
        self.overlay = pg.Surface((WIDTH, HEIGHT), pg.SRCALPHA)
        self.overlay.fill((10, 9, 19, 182))
        rng = Random(405)
        self.embers = [(rng.randrange(WIDTH), rng.randrange(HEIGHT), rng.uniform(5, 19))
                       for _ in range(43)]
        self.map_surface = pg.Surface((MAP_WIDTH, MAP_HEIGHT)).convert()

    @lru_cache(maxsize=800)
    def text(self, value, color, font):
        return font.render(value, True, color)

    def label(self, target, value, x, y, color=IVORY, font=None, center=False, right=False):
        color = tuple(pg.Color(color)) if isinstance(color, str) else color
        glyphs = self.text(str(value), color, font or self.body)
        position = glyphs.get_rect(center=(x, y)) if center else (
            glyphs.get_rect(topright=(x, y)) if right else (x, y))
        target.blit(glyphs, position)

    def combat_text(self, value, color):
        return self.text(value, tuple(pg.Color(color)), self.micro)

    @staticmethod
    @lru_cache(maxsize=192)
    def fit(value, font, width):
        if font.size(value)[0] <= width:
            return value
        while value and font.size(value + "…")[0] > width:
            value = value[:-1]
        return value + "…"

    def diamond(self, target, x, y, color, size=3):
        pg.draw.polygon(target, color, [(x - size, y), (x, y - size), (x + size, y), (x, y + size)])

    def panel(self, target, rect, color="#191726", *, translucent=False):
        rect = pg.Rect(rect)
        if translucent:
            layer = pg.Surface(rect.size, pg.SRCALPHA)
            layer.fill((*pg.Color(color)[:3], 228))
            target.blit(layer, rect)
        else:
            pg.draw.rect(target, color, rect)
        pg.draw.rect(target, BORDER, rect, 1)
        inner = rect.inflate(-6, -6)
        pg.draw.rect(target, "#362b39", inner, 1)
        for x in (rect.left + 3, rect.right - 4):
            for y in (rect.top + 3, rect.bottom - 4):
                self.diamond(target, x, y, "#b18462", 2)

    def rule(self, target, x, y, w):
        pg.draw.line(target, "#78594d", (x, y), (x + w, y))
        self.diamond(target, x + w // 2, y, "#d2a474", 3)

    def buttons(self, state, game=None):
        if state == "settings":
            return ([pg.Rect(108 + i * 107, 101, 103, 24) for i in range(4)]
                    + [pg.Rect(132, 153 + i * 46, 376, 33) for i in range(2)]
                    + [pg.Rect(244, 264, 152, 26)])
        specs = {
            "title": (35, 169, 208, 28),
            "pause": (226, 140, 188, 34),
            "dead": (208, 199, 224, 33),
            "controls": (244, 311, 152, 27),
            "seed": (218, 195, 204, 34),
            "scores": (244, 291, 152, 26),
        }
        x, y, width, pitch = specs[state]
        return [pg.Rect(x, y + index * pitch, width, pitch - 4)
                for index in range(len(MENUS[state]))]

    def button(self, target, rect, label, selected=False, checked=False, centered=False):
        color = "#4a313e" if selected else "#211c2b"
        pg.draw.rect(target, color, rect)
        pg.draw.rect(target, "#c49469" if selected or checked else "#6c514c", rect, 1)
        if rect.w > 120:
            pg.draw.line(target, "#805b58" if selected else "#332839",
                         (rect.left + 5, rect.bottom - 4), (rect.right - 6, rect.bottom - 4))
        if selected or checked:
            self.diamond(target, rect.left + 10, rect.centery, GOLD, 3)
        if centered:
            self.label(target, label, *rect.center, IVORY if selected else PAPER, center=True)
        else:
            self.label(target, label, rect.left + 22, rect.centery - 8, IVORY if selected else PAPER)

    def title_screen(self, target, time, game):
        target.blit(self.cover, (-5 + round(sin(time * .42) * 4), -3))
        for x, y, speed in self.embers[:game.density * 14]:
            px = x + round(sin(time * .85 + y) * 7)
            py = int(y - time * speed) % HEIGHT
            if 0 <= px < WIDTH:
                target.set_at((px, py), "#d29a62" if y % 3 else "#69c8b7")
        target.blit(self.menu_shade, (0, 0))
        for index, word in enumerate(("DUNGEON", "GENESIS")):
            self.label(target, word, 37, 31 + index * 40, "#071017", self.title)
            self.label(target, word, 35, 29 + index * 40, IVORY if not index else GOLD, self.title)
        self.label(target, "T H E   H O L L O W   K I N G D O M", 39, 119, TEAL, self.small)
        self.label(target, "Every descent tells a different story.", 39, 139, PAPER, self.body)
        for i, (rect, action) in enumerate(zip(self.buttons("title"), MENUS["title"])):
            self.button(target, rect, action, i == self.selected)

    def screen(self, target, state, time, game):
        if state == "title":
            self.title_screen(target, time, game)
            return
        if state == "dead":
            age = max(0, time - game.death_time)
            self.overlay.set_alpha(min(255, round(age * 480)))
            target.blit(self.overlay, (0, 0))
            self.overlay.set_alpha(255)
            if age < .4:
                return
        else:
            target.blit(self.overlay, (0, 0))
        titles = {"pause": "Descent Paused", "dead": "The Kingdom Endures",
                  "controls": "Wayfarer’s Field Guide", "seed": "Choose a World Seed",
                  "scores": "Hall of Expeditions", "settings": "Settings"}
        bounds = {"pause": (191, 70, 258, 221), "dead": (160, 54, 320, 260),
                  "controls": (105, 26, 430, 318), "seed": (175, 69, 290, 194),
                  "scores": (74, 40, 492, 287), "settings": (100, 46, 440, 261)}
        rect = pg.Rect(bounds[state])
        self.panel(target, rect)
        self.label(target, titles[state], 320, rect.y + 27, GOLD, self.serif, center=True)
        self.rule(target, rect.x + 30, rect.y + 49, rect.width - 60)
        if state == "pause":
            self.label(target, f"{game.region.name}  /  DEPTH {game.level:02d}",
                       320, 131, PAPER, self.small, center=True)
            seed = self.fit(f"Seed {game.seed_label}", self.small, 228)
            self.label(target, seed, 320, 279, TEAL, self.small, center=True)
        elif state == "dead":
            progress = min(1, max(0, (time - game.death_time) / .65))
            tally = round(game.score * progress)
            self.label(target, f"{tally:,} POINTS", 320, 119, IVORY, self.medium, center=True)
            self.label(target, f"Depth {game.level}    •    {game.kills} defeated    •    {game.coins} coins",
                       320, 145, PAPER, self.body, center=True)
            seed = self.fit(f"Seed {game.seed_label}    /    {format_time(game.run_time)}",
                            self.small, 286)
            self.label(target, seed,
                       320, 165, TEAL, self.small, center=True)
            self.label(target, "PERSONAL BEST" if game.score and game.score >= game.best
                       else f"Best score  {game.best:,}", 320, 184, GOLD, self.small, center=True)
        elif state == "controls":
            for index, (key, action) in enumerate(CONTROLS):
                y = 85 + index * 26
                pg.draw.rect(target, "#352839", (131, y, 118, 20))
                pg.draw.rect(target, BORDER, (131, y, 118, 20), 1)
                self.label(target, key, 190, y + 10, GOLD, center=True)
                self.label(target, action, 265, y + 1, PAPER)
        elif state == "seed":
            self.label(target, "Leave blank for an uncharted expedition.", 320, 136,
                       PAPER, center=True)
            box = pg.Rect(197, 153, 246, 27)
            pg.draw.rect(target, "#272233", box)
            value = game.seed_input + ("|" if int(time * 2) % 2 else "")
            font = self.body if self.body.size(value)[0] < 230 else self.small
            self.label(target, self.fit(value, font, 230), *box.center, TEAL, font, center=True)
        elif state == "scores":
            self.label(target, f"Best  {game.best:,}", 539, 75, GOLD, self.small, right=True)
            for x, value in ((102, "SCORE"), (203, "DEPTH"), (270, "WORLD SEED"), (488, "TIME")):
                self.label(target, value, x, 104, TEAL, self.small)
            if not game.scores:
                self.label(target, "Your expeditions will be recorded here.", 320, 174,
                           PAPER, center=True)
            for i, record in enumerate(game.scores[:7]):
                y = 126 + i * 21
                if i % 2 == 0:
                    pg.draw.rect(target, "#252032", (93, y - 2, 454, 20))
                seed = record["seed"]
                if record.get("rooms", 13) != 13:
                    seed += f" / {record['rooms']} rooms"
                for x, value in ((102, f"{record['score']:,}"), (203, record["depth"]),
                                 (488, format_time(record["time"]))):
                    self.label(target, value, x, y, PAPER)
                self.label(target, self.fit(seed, self.small, 211), 270, y + 2, PAPER, self.small)
        elif state == "settings":
            rows = (("World magnification", f"{game.zoom}×"),
                     ("Interface labels", "Standard" if not game.large_labels else "Large"))
            if game.settings_tab == 1:
                rows = (("Sound effects", "On" if game.audio.enabled else "Muted"),
                        ("Effects volume", f"{game.volume}%"))
            elif game.settings_tab == 2:
                rows = (("Hold to swing", "On" if game.hold_attack else "Off"),
                        ("Field guide", "Open"))
            elif game.settings_tab == 3:
                rows = (("Atmosphere density", ("Low", "Medium", "High")[game.density - 1]),
                        ("Screen shake", "On" if game.screen_shake else "Off"))
            for i, (rect, action) in enumerate(zip(self.buttons(state), MENUS[state])):
                if 4 <= i <= 5:
                    key, value = rows[i - 4]
                    self.button(target, rect, key, i == self.selected)
                    if game.settings_tab == 1 and i == 5:
                        x, y = rect.right - 172, rect.centery
                        pg.draw.rect(target, "#3b3143", (x, y - 2, 110, 4))
                        width = round(110 * game.volume / 100)
                        pg.draw.rect(target, TEAL, (x, y - 2, width, 4))
                        self.diamond(target, x + width, y, GOLD, 4)
                    elif value in ("On", "Off", "Muted"):
                        on = value == "On"
                        x, y = rect.right - 77, rect.centery
                        pg.draw.rect(target, "#42656a" if on else "#4b3e51", (x, y - 5, 19, 10),
                                     border_radius=4)
                        pg.draw.circle(target, "#e4c092", (x + (14 if on else 5), y), 3)
                    self.label(target, value, rect.right - 14, rect.centery - 8, TEAL, right=True)
                else:
                    self.button(target, rect, action, i == self.selected, i == game.settings_tab, True)
            return
        for index, (button, name) in enumerate(zip(self.buttons(state), MENUS[state])):
            self.button(target, button, name, index == self.selected, centered=True)

    def hud(self, target, game):
        font = self.body if game.large_labels else self.small
        self.panel(target, (12, 11, 153, 51), translucent=True)
        self.panel(target, (17, 16, 34, 40), "#27233a")
        target.blit(self.art.portrait, self.art.portrait.get_rect(center=(34, 36)))
        self.label(target, "WAYFARER", 58, 18, PAPER, font)
        self.label(target, str(game.player.health), 155, 18, IVORY, font, right=True)
        pg.draw.rect(target, "#382631", (58, 36, 97, 7))
        width = round(97 * game.display_health / 100)
        if width:
            pg.draw.rect(target, "#ac5165", (58, 36, width, 7))
            pg.draw.line(target, "#e98f8d", (58, 36), (57 + width, 36))
        pg.draw.rect(target, "#282b3b", (58, 48, 97, 3))
        dash = min(1, 1 - game.player.dash_cooldown / .62)
        if dash > 0:
            pg.draw.rect(target, "#73c1bd", (58, 48, round(97 * dash), 3))

        pg.draw.rect(target, "#1b1826", (213, 11, 214, 37))
        self.rule(target, 213, 48, 214)
        self.label(target, game.region.name, 320, 23, IVORY, self.medium, center=True)
        self.label(target, f"D E P T H   {game.level:02d}", 320, 40, GOLD, self.micro, center=True)
        if game.room_banner and game.room_age < 2.8:
            name = self.text(game.room_banner, tuple(pg.Color("#f0d4a8")), self.body)
            rect = name.get_rect(center=(320, 253))
            pg.draw.rect(target, "#201b2a", rect.inflate(16, 2), border_radius=3)
            target.blit(name, rect)

        self.panel(target, (12, 309, 153, 39), translucent=True)
        target.blit(self.art.icons["coin"], (21, 320))
        self.label(target, f"{game.coins:,}", 34, 316, GOLD, font)
        self.label(target, f"{game.kills} defeated", 62, 316, PAPER, font)
        self.label(target, f"{game.score:,} points", 23, 332, IVORY, self.small)
        for index, (icon, binding, ready) in enumerate((
                ("attack", "SPACE", 1 - game.player.cooldown / .34),
                ("dash", "SHIFT", dash),
                ("potion", "AUTO", 1 if game.player.health < 100 else .15))):
            left = 249 + index * 49
            self.panel(target, (left, 305, 43, 42), translucent=True)
            glyph = self.art.icons[icon]
            target.blit(glyph, glyph.get_rect(center=(left + 21, 320)))
            self.label(target, binding, left + 21, 335, PAPER, self.micro, center=True)
            if ready < 1:
                pg.draw.rect(target, "#a179a6", (left + 4, 343, max(0, round(35 * ready)), 1))
        prompt = game.prompt()
        if prompt:
            self.panel(target, (248, 270, 144, 25))
            self.label(target, prompt, 320, 282, GOLD, center=True)

        self.panel(target, (470, 312, 158, 36), translucent=True)
        seed = self.fit(f"Seed {game.seed_label}", self.small, 142)
        self.label(target, seed, 478, 317, IVORY, self.small)
        self.label(target, "Esc Pause  /  F2 Settings", 478, 331, PAPER, self.small)
        self.draw_map(target, game)

    def draw_map(self, target, game):
        scale = 2 if game.expanded_map else 1
        map_w, map_h = self.map_surface.get_size()
        width, height = map_w * scale, map_h * scale
        origin = WIDTH - width - 20, 31
        rect = pg.Rect(origin[0] - 8, 11, width + 16, height + 27)
        self.panel(target, rect, translucent=True)
        self.label(target, "MAP  /  TAB", rect.centerx, 22, PAPER, self.micro, center=True)
        self.map_surface.fill("#141322")
        for x, y in game.explored & game.dungeon.floor:
            self.map_surface.set_at((x, y), "#8f7790" if (x, y) in game.visible else "#594863")
        if game.dungeon.exit in game.explored:
            pg.draw.rect(self.map_surface, TEAL, (*game.dungeon.exit, 2, 2))
        x, y = tile_at(game.player.position)
        pg.draw.rect(self.map_surface, GOLD, (x - 1, y - 1, 3, 3))
        target.blit(pg.transform.scale(self.map_surface, (width, height)) if scale != 1
                    else self.map_surface, origin)


def format_time(value):
    seconds = int(value)
    return f"{seconds // 60}:{seconds % 60:02d}"
