"""Expedition state and input. The renderer and menus consume this state."""
from math import atan2, cos, pi, sin
from random import Random, SystemRandom

import pygame as pg

from architect import Architect
from art import Art
from audio import Audio
from camera import target_for
from dungeon import generate
from enemies import Enemy
from items import Item
from pathfinding import line_clear
from player import Player, Vector, tile_at, tile_center
from rendering import WorldRenderer
from scenery import plan
from settings import HEIGHT, INK, WIDTH
from storage import load_score, load_scores, preferences, save_preferences, save_score
from ui import MENUS, UI


class Game:
    def __init__(self, seed=None):
        self.art = Art()
        self.audio = Audio()
        self.ui = UI(self.art)
        self.renderer = WorldRenderer(self.art)
        self.world_frame = pg.Surface((WIDTH, HEIGHT)).convert()
        self.interface = pg.Surface((WIDTH, HEIGHT)).convert()
        self.fade_layer = pg.Surface((WIDTH, HEIGHT)).convert()
        self.fade_layer.fill(INK)
        self.best, self.scores = load_score(), load_scores()
        for option, value in preferences().items():
            if option == "sound":
                self.audio.enabled = value
            else:
                setattr(self, option, value)
        self.audio.set_volume(self.volume)
        self.state = self.controls_from = self.settings_from = "title"
        self.settings_tab = 0
        self.running = True
        self.seed_input = ""
        self.time = self.death_time = 0
        self.player = self.architect = None
        self.expanded_map = False
        self.rng = Random()
        if seed is not None:
            self.start(seed)

    def set_state(self, state):
        if self.state in ("seed", "architect"):
            pg.key.stop_text_input()
        self.state = state
        self.ui.selected = 0
        if state == "architect" and self.architect is None:
            self.architect = Architect(getattr(self, "seed", "HOLLOW"))
        if state in ("seed", "architect"):
            pg.key.start_text_input()
        if state == "dead":
            self.death_time = self.time

    def start(self, seed=None, room_limit=13):
        self.seed = seed or f"{SystemRandom().getrandbits(32):08X}"
        self.room_limit = room_limit
        self.run_id = f"{SystemRandom().getrandbits(64):016x}"
        self.level = 1
        self.coins = self.score = self.kills = self.run_time = 0
        self.player = None
        self.display_health = 100
        self.load_floor()
        self.set_state("play")

    @property
    def seed_label(self):
        return self.seed if self.room_limit == 13 else f"{self.seed} / {self.room_limit} rooms"

    def load_floor(self):
        self.dungeon = generate(self.seed, self.level, room_limit=self.room_limit)
        if self.player is None:
            self.player = Player(tile_center(self.dungeon.start))
        else:
            self.player.position = tile_center(self.dungeon.start)
            self.player.invulnerable = self.player.cooldown = self.player.slash = 0
            self.player.dashing = self.player.dash_cooldown = 0
            self.player.collect_pose = 0
            self.player.walking = False
        self.region, self.chambers, props = plan(self.dungeon, self.seed, self.level)
        self.enemies = []
        for index, (kind, tile) in enumerate(self.dungeon.enemies):
            if kind == "guard" and "Verdant" in self.region.name and index % 3 == 0:
                kind = "slime"
            elif kind == "guard" and self.level >= 3 and index % 6 == 0:
                kind = "guardian"
            self.enemies.append(Enemy(kind, tile, self.level))
        self.items = [Item.at(kind, tile) for kind, tile in self.dungeon.items]
        self.exit = tile_center(self.dungeon.exit)
        self.explored, self.visible = set(), set()
        self.last_tile = self.last_room = None
        self.particles, self.damage_numbers, self.fallen = [], [], []
        self.room_banner = ""
        self.room_age = self.world_time = self.hit_stop = self.shake = self.hurt_flash = 0
        self.fade = .42
        self.descending = False
        self.camera = target_for(self.player, self.zoom)
        self.renderer.prepare(self.dungeon, self.region, self.chambers, props)
        self.reveal()

    def reveal(self):
        tx, ty = tile_at(self.player.position)
        if self.last_tile == (tx, ty):
            return
        self.last_tile = tx, ty
        self.visible = {(x, y) for y in range(max(0, ty - 8), min(self.dungeon.height, ty + 9))
                        for x in range(max(0, tx - 8), min(self.dungeon.width, tx + 9))
                        if (x - tx) ** 2 + (y - ty) ** 2 <= 8 ** 2
                        and line_clear(self.dungeon.floor, (tx, ty), (x, y))}
        self.explored.update(self.visible)
        room = next((room for room in self.chambers if room.x <= tx < room.x + room.w
                     and room.y <= ty < room.y + room.h), None)
        if room is not None and room != self.last_room:
            self.last_room = room
            self.room_banner = self.chambers[room].name
            self.room_age = 0

    def add_points(self, points):
        self.score += points
        self.best = max(self.best, self.score)

    def burst(self, position, colors, count=12):
        for _ in range(max(1, count * self.density // 3)):
            angle = self.rng.uniform(0, 2 * pi)
            velocity = Vector(cos(angle), sin(angle)) * self.rng.uniform(15, 70)
            self.particles.append([position.copy(), velocity, self.rng.uniform(.15, .44),
                                   self.rng.choice(colors)])

    def attack(self):
        strikes = self.player.attack(self.enemies, self.dungeon.floor)
        if strikes is None:
            return
        self.audio.play("swing")
        if strikes:
            self.audio.play("hit")
            self.shake = .12
            self.hit_stop = .034
        colors = {"guard": ("#d8c19e", "#f0e4c5", "#978165"),
                  "wraith": ("#87dccb", "#7c88c5", "#444878"),
                  "slime": ("#8bca88", "#adf0ab", "#426445"),
                  "guardian": ("#b4a2a9", "#e7bdff", "#625263")}
        for enemy in strikes:
            dead = enemy.health <= 0
            label = "1" if not dead else "1 •"
            self.damage_numbers.append((enemy.position.copy(), label, 0, "#ffe0a5"))
            self.burst(enemy.position, colors[enemy.kind], 30 if dead else 10)
            if dead:
                self.fallen.append((enemy.kind, enemy.position.copy(), enemy.facing_left, 0))
                self.kills += 1
                self.hit_stop = .065 if enemy.kind == "guardian" else .045
                self.shake = .25 if enemy.kind == "guardian" else .16
                self.items.append(Item("coin", enemy.position.copy()))
                self.add_points({"guard": 100, "wraith": 125, "slime": 110, "guardian": 250}[enemy.kind])
                self.enemies.remove(enemy)

    def nearby(self, position):
        return (self.player.position.distance_squared_to(position) <= 17 ** 2
                and line_clear(self.dungeon.floor, tile_at(self.player.position), tile_at(position)))

    def prompt(self):
        if self.nearby(self.exit):
            return "E  Descend"
        if any(item.kind == "chest" and not item.opened and self.nearby(item.position)
               for item in self.items):
            return "E  Open chest"
        return None

    def interact(self):
        if self.nearby(self.exit):
            self.add_points(250 * self.level)
            self.audio.play("portal")
            self.fade = 0
            self.descending = True
            return
        chests = [item for item in self.items if item.kind == "chest"
                  and not item.opened and self.nearby(item.position)]
        if chests:
            chest = min(chests, key=lambda item: item.position.distance_squared_to(self.player.position))
            self.items.extend(chest.open())
            self.burst(chest.position, ("#ffdc91", "#da9259"))
            self.audio.play("chest")

    def update(self, dt, direction, swinging=False):
        self.time += dt
        if self.state == "architect":
            self.architect.update(dt)
        if self.state != "play":
            return
        self.run_time += dt
        if self.descending:
            self.fade += dt
            if self.fade >= .42:
                self.level += 1
                self.player.health = min(100, self.player.health + 12)
                self.load_floor()
            return
        if self.hit_stop:
            self.hit_stop = max(0, self.hit_stop - dt)
            return
        self.world_time += dt
        self.room_age += dt
        self.fade = max(0, self.fade - dt)
        self.shake = max(0, self.shake - dt)
        self.hurt_flash = max(0, self.hurt_flash - dt)
        self.player.update(dt, direction, self.dungeon.floor)
        self.display_health += (self.player.health - self.display_health) * min(1, dt * 11)
        if self.player.dashing and int(self.world_time * 120) % 3 == 0:
            self.burst(self.player.position, ("#6d7b9d", "#9cbab2"), 2)
        if swinging and self.hold_attack:
            self.attack()
        for enemy in self.enemies:
            if enemy.update(dt, self.player, self.dungeon.floor):
                self.audio.play("hurt")
                self.burst(self.player.position, ("#c75368", "#ed817c"))
                self.damage_numbers.append((self.player.position.copy(), f"−{enemy.damage}", 0, "#f59caa"))
                self.shake = .20
                self.hurt_flash = .23
                if not self.player.health:
                    self.record()
                    self.set_state("dead")
                    return
        remaining = []
        for item in self.items:
            reward = item.collect(self.player)
            if reward is None:
                remaining.append(item)
            else:
                coins, points = reward
                self.coins += coins
                self.add_points(points)
                self.player.collect_pose = .24
                self.burst(item.position, ("#ffdc91", "#da9259") if coins else
                           ("#ee8192", "#a3df9e"), 7)
                self.damage_numbers.append((item.position.copy(), "+1" if coins else "+HP", 0,
                                            "#f1c88b" if coins else "#8ed7bc"))
                self.audio.play(item.kind)
        self.items = remaining
        for particle in self.particles:
            particle[0] += particle[1] * dt
            particle[1] *= max(0, 1 - 3 * dt)
            particle[2] -= dt
        self.particles = [particle for particle in self.particles if particle[2] > 0]
        self.damage_numbers = [(p, text, age + dt, color) for p, text, age, color in self.damage_numbers
                               if age + dt < .55]
        self.fallen = [(kind, point, left, age + dt) for kind, point, left, age in self.fallen
                       if age + dt < .42]
        self.camera = self.camera.lerp(target_for(self.player, self.zoom), min(1, 8 * dt))
        self.reveal()

    def record(self):
        if self.player and self.score:
            save_score(self.score, {"id": self.run_id, "score": self.score, "depth": self.level,
                                    "seed": self.seed, "rooms": self.room_limit,
                                    "time": round(self.run_time, 2)})
            self.scores = load_scores()

    def persist(self):
        save_preferences({"zoom": self.zoom, "density": self.density, "volume": self.volume,
                          "sound": self.audio.enabled, "screen_shake": self.screen_shake,
                          "hold_attack": self.hold_attack, "large_labels": self.large_labels})

    def change_settings(self, index):
        if index < 4:
            self.settings_tab = index
        elif index == 6:
            self.set_state(self.settings_from)
        elif self.settings_tab == 0:
            if index == 4:
                self.zoom = 3 - self.zoom
                if self.player:
                    self.camera = target_for(self.player, self.zoom)
            else:
                self.large_labels = not self.large_labels
        elif self.settings_tab == 1:
            if index == 4:
                self.audio.enabled = not self.audio.enabled
            else:
                self.volume = (self.volume + 20) % 120
                self.audio.set_volume(self.volume)
        elif self.settings_tab == 2:
            if index == 4:
                self.hold_attack = not self.hold_attack
            else:
                self.controls_from = "settings"
                self.set_state("controls")
        elif index == 4:
            self.density = self.density % 3 + 1
        else:
            self.screen_shake = not self.screen_shake
        self.persist()

    def set_volume(self, value):
        self.volume = max(0, min(100, value))
        self.audio.set_volume(self.volume)
        self.persist()

    def select(self, index):
        if self.state == "settings":
            self.change_settings(index)
            return
        action = MENUS[self.state][index]
        self.audio.play("menu")
        if action == "Begin Descent":
            self.record()
            if self.state == "seed":
                self.start(self.seed_input.strip())
            else:
                self.seed_input = ""
                self.set_state("seed")
        elif action == "Retry Same Seed":
            self.start(self.seed, self.room_limit)
        elif action == "Dungeon Architect":
            self.set_state("architect")
        elif action == "High Scores":
            self.scores = load_scores()
            self.set_state("scores")
        elif action == "Settings":
            self.settings_from = self.state
            self.set_state("settings")
        elif action == "Controls":
            self.controls_from = self.state
            self.set_state("controls")
        elif action == "Resume":
            self.set_state("play")
        elif action == "Return to Title":
            self.record()
            self.set_state("title")
        elif action == "Back":
            self.set_state(self.controls_from if self.state == "controls" else "title")
        elif action == "Exit":
            self.running = False

    def event(self, event, mouse=(-1, -1)):
        if event.type == pg.QUIT:
            self.running = False
            return
        if self.state == "architect":
            self.architect.event(event, mouse, self)
            return
        if event.type == pg.WINDOWFOCUSLOST and self.state == "play":
            self.set_state("pause")
        elif event.type == pg.TEXTINPUT and self.state == "seed":
            self.seed_input = (self.seed_input + "".join(c for c in event.text
                               if c.isascii() and c.isprintable()))[:24]
        elif event.type == pg.KEYDOWN:
            key = event.key
            if key == pg.K_m and self.state != "seed":
                self.audio.enabled = not self.audio.enabled
                self.persist()
            elif self.state == "play":
                if key == pg.K_ESCAPE:
                    self.set_state("pause")
                elif key == pg.K_F2:
                    self.settings_from = "play"
                    self.set_state("settings")
                elif key == pg.K_TAB:
                    self.expanded_map = not self.expanded_map
                elif key == pg.K_LSHIFT and not self.descending:
                    self.player.dash()
                elif key in (pg.K_e, pg.K_RETURN) and not self.descending:
                    self.interact()
                elif key in (pg.K_SPACE, pg.K_j) and not self.descending:
                    self.attack()
            elif key == pg.K_ESCAPE:
                back = {"controls": self.controls_from, "settings": self.settings_from, "pause": "play"}
                self.set_state(back.get(self.state, "title"))
            elif self.state == "seed" and key == pg.K_BACKSPACE:
                self.seed_input = self.seed_input[:-1]
            elif (self.state == "settings" and self.settings_tab == 1
                  and self.ui.selected == 5 and key in (pg.K_LEFT, pg.K_RIGHT)):
                self.set_volume(self.volume + (5 if key == pg.K_RIGHT else -5))
            elif key in (pg.K_UP, pg.K_DOWN) or (self.state != "seed" and key in (pg.K_w, pg.K_s)):
                direction = -1 if key in (pg.K_UP, pg.K_w) else 1
                self.ui.selected = (self.ui.selected + direction) % len(MENUS[self.state])
                self.audio.play("menu")
            elif key == pg.K_RETURN or (self.state != "seed" and key == pg.K_SPACE):
                self.select(self.ui.selected)
        elif self.state in MENUS and event.type in (pg.MOUSEMOTION, pg.MOUSEBUTTONDOWN):
            for index, button in enumerate(self.ui.buttons(self.state)):
                if button.collidepoint(mouse):
                    self.ui.selected = index
                    if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                        if self.state == "settings" and self.settings_tab == 1 and index == 5:
                            self.set_volume(round((mouse[0] - button.right + 172) / 110 * 100))
                        else:
                            self.select(index)
                    break

    def draw_slash(self, target, x, y):
        facing = self.player.swing_direction
        angle = atan2(facing.y, facing.x)
        progress = 1 - self.player.slash / .18
        arc = [angle - 1.24 + progress * .92 + i * .22 for i in range(9)]
        outer = [(round(x + cos(a) * 28), round(y + sin(a) * 28)) for a in arc]
        inner = [(round(x + cos(a) * (26 - i * .86)), round(y + sin(a) * (26 - i * .86)))
                 for i, a in enumerate(arc)]
        pg.draw.polygon(target, "#b47965", outer + inner[::-1])
        pg.draw.lines(target, "#ffdfa8", False, outer, 2)
        pg.draw.lines(target, "#d6eed7", False, outer[2:7], 1)

    def draw(self, target):
        frame = self.interface
        if self.state == "architect":
            self.architect.draw(frame, self.ui, self.art)
        else:
            play_backdrop = (self.state in ("play", "pause", "dead")
                             or (self.state == "settings" and self.settings_from != "title")
                             or (self.state == "controls" and self.controls_from != "title"
                                 and (self.controls_from != "settings" or self.settings_from != "title")))
            if self.player and play_backdrop:
                self.renderer.draw(self, self.world_frame)
                frame.blit(self.world_frame, (0, 0))
                self.ui.hud(frame, self)
                if self.hurt_flash:
                    pg.draw.rect(frame, "#99576c", frame.get_rect(), 2)
                if self.fade and self.state == "play":
                    self.fade_layer.set_alpha(min(255, round(self.fade / .42 * 255)))
                    frame.blit(self.fade_layer, (0, 0))
            else:
                frame.blit(self.ui.cover, (-5, -3))
            if self.state in MENUS:
                self.ui.screen(frame, self.state, self.time, self)
        if target.get_size() == frame.get_size():
            target.blit(frame, (0, 0))
        else:
            pg.transform.scale(frame, target.get_size(), target)
