"""Inspect real generation snapshots and replay the explored search frontier."""
from heapq import heappop, heappush
from random import SystemRandom

import pygame as pg

from dungeon import generate
from layouts import automata, partition
from pathfinding import NEIGHBORS, flood, reconstruct
from scenery import plan
from settings import GOLD, IVORY


def search(floor, start, goal, algorithm):
    """Return the real expansion order of BFS or A*, and the resulting path."""
    if start not in floor or goal not in floor:
        return [], []
    visited = []
    if algorithm == "BFS":
        previous, _ = flood(floor, start, goal, visit=visited.append)
        return visited, reconstruct(previous, goal)
    previous = {start: None}
    costs = {start: 0}
    frontier = [(0, 0, start)]
    closed = set()
    sequence = 0
    while frontier:
        _, _, current = heappop(frontier)
        if current in closed:
            continue
        closed.add(current)
        visited.append(current)
        if current == goal:
            return visited, reconstruct(previous, goal)
        for dx, dy in NEIGHBORS:
            tile = current[0] + dx, current[1] + dy
            cost = costs[current] + 1
            if tile in floor and cost < costs.get(tile, float("inf")):
                sequence += 1
                costs[tile] = cost
                previous[tile] = current
                estimate = abs(tile[0] - goal[0]) + abs(tile[1] - goal[1])
                heappush(frontier, (cost + estimate, sequence, tile))
    return visited, []


class Architect:
    title = ("Rooms & Corridors", "Binary Partition", "Cellular Automata")
    descriptions = ("Reject overlaps, then carve nearest links.",
                    "Subdivide space, then connect sibling rooms.",
                    "Smooth local neighborhoods, then keep the largest cave.")

    def __init__(self, seed="HOLLOW"):
        self.seed = seed or "HOLLOW"
        self.algorithm = 0
        self.complexity = [13, 3, 4]
        self.speed = 1
        self.grid = True
        self.bounds = True
        self.links = True
        self.decorated = False
        self.search_kind = "BFS"
        self.zoom = 1
        self.pan = pg.Vector2()
        self.focus = False
        self.playing = False
        self.searching = False
        self.elapsed = 0
        self.selection = 0
        self.map_rect = pg.Rect(149, 69, 339, 229)
        self.timeline = pg.Rect(394, 299, 224, 9)
        self.generate()

    def generate(self):
        self.frames = []
        self.edges = []

        def capture(name, floor, rooms, edge):
            if edge is not None:
                self.edges.append(edge)
            self.frames.append((name, frozenset(floor), tuple(rooms), tuple(self.edges)))

        if self.algorithm == 0:
            self.dungeon = generate(self.seed, room_limit=self.complexity[0], trace=capture)
        else:
            algorithm = partition if self.algorithm == 1 else automata
            self.dungeon = algorithm(self.seed, self.complexity[self.algorithm], capture)
        capture("Validate connectivity", self.dungeon.floor, self.dungeon.rooms, None)
        self.start, self.goal = self.dungeon.start, self.dungeon.exit
        self.step = len(self.frames) - 1
        self.search_step = 0
        self.searching = self.playing = False
        self.route()
        _, _, self.props = plan(self.dungeon, self.seed, 1)

    def route(self):
        self.visited, self.path = search(self.dungeon.floor, self.start, self.goal, self.search_kind)
        self.search_step = len(self.visited)
        self.frame_reach = [len(flood(frame[1], self.start)[1]) for frame in self.frames]
        self.step = len(self.frames) - 1

    def controls(self):
        buttons = [
            (pg.Rect(19, 74, 114, 24), self.title[self.algorithm], "algorithm"),
            (pg.Rect(19, 110, 114, 24), self.seed or "Enter seed", "seed"),
            (pg.Rect(19, 145, 55, 24), "−", "less"),
            (pg.Rect(78, 145, 55, 24), "+", "more"),
            (pg.Rect(19, 181, 114, 24), "Generate", "generate"),
            (pg.Rect(19, 211, 114, 23), "Randomize seed", "random"),
            (pg.Rect(19, 242, 114, 22), "Grid   " + ("On" if self.grid else "Off"), "grid"),
            (pg.Rect(19, 267, 114, 22), "Rooms   " + ("On" if self.bounds else "Off"), "bounds"),
            (pg.Rect(500, 195, 117, 22), "Links   " + ("On" if self.links else "Off"), "links"),
            (pg.Rect(500, 220, 117, 22), "View   " + ("Decorated" if self.decorated else "Raw"), "decorate"),
            (pg.Rect(500, 245, 117, 22), f"Route   {self.search_kind}", "search"),
            (pg.Rect(500, 270, 117, 22), "Return to Title", "back"),
            (pg.Rect(24, 320, 60, 23), "Reset", "reset"),
            (pg.Rect(91, 320, 56, 23), "Prev", "previous"),
            (pg.Rect(154, 320, 65, 23), "Pause" if self.playing else "Play", "play"),
            (pg.Rect(226, 320, 56, 23), "Next", "step"),
            (pg.Rect(290, 320, 66, 23), f"Speed {self.speed}×", "speed"),
            (pg.Rect(365, 320, 92, 23), "Run search", "solve"),
            (pg.Rect(466, 320, 151, 23), "Begin this seed", "begin"),
        ]
        return buttons if self.algorithm == 0 else buttons[:-1]

    def action(self, action, game):
        if action == "back":
            game.set_state("title")
        elif action == "begin":
            if self.algorithm == 0:
                game.start(self.seed, self.complexity[0])
        elif action == "seed":
            self.focus = True
        elif action == "algorithm":
            self.algorithm = (self.algorithm + 1) % 3
            self.generate()
        elif action in ("more", "less"):
            limits = ((5, 20), (2, 5), (1, 8))
            low, high = limits[self.algorithm]
            value = self.complexity[self.algorithm] + (1 if action == "more" else -1)
            self.complexity[self.algorithm] = min(high, max(low, value))
            self.generate()
        elif action in ("generate", "random"):
            if action == "random" or not self.seed.strip():
                self.seed = f"{SystemRandom().getrandbits(24):06X}"
            self.generate()
        elif action in ("grid", "bounds", "links", "decorated"):
            setattr(self, action, not getattr(self, action))
        elif action == "decorate":
            self.decorated = not self.decorated
        elif action == "search":
            self.search_kind = "A*" if self.search_kind == "BFS" else "BFS"
            self.route()
        elif action == "solve":
            self.route()
            self.searching, self.playing, self.search_step = True, True, 0
        elif action == "reset":
            self.step = self.search_step = 0
            self.searching = self.playing = False
        elif action == "play":
            if self.step == len(self.frames) - 1 and not self.searching:
                self.step = 0
            self.playing = not self.playing
        elif action == "speed":
            self.speed = self.speed * 2 if self.speed < 4 else 1
        elif action in ("previous", "step"):
            self.playing = False
            change = 1 if action == "step" else -1
            if self.searching:
                self.search_step = max(0, min(len(self.visited), self.search_step + change))
            else:
                self.step = max(0, min(len(self.frames) - 1, self.step + change))

    def update(self, dt):
        if not self.playing:
            return
        self.elapsed += dt * self.speed
        interval = .033 if self.searching else .42
        while self.elapsed >= interval and self.playing:
            self.elapsed -= interval
            if self.searching:
                self.search_step = min(self.search_step + 6, len(self.visited))
                self.playing = self.search_step < len(self.visited)
            else:
                self.step = min(self.step + 1, len(self.frames) - 1)
                self.playing = self.step < len(self.frames) - 1

    def metric(self):
        scale = 5 * self.zoom
        root = pg.Vector2(self.map_rect.center) - pg.Vector2(
            self.dungeon.width, self.dungeon.height) * scale / 2 + self.pan
        return round(root.x), round(root.y), scale

    def event(self, event, mouse, game):
        if event.type == pg.TEXTINPUT:
            if self.focus:
                self.seed = (self.seed + ''.join(c for c in event.text if c.isascii() and c.isprintable()))[:24]
        elif event.type == pg.KEYDOWN:
            if event.key == pg.K_ESCAPE:
                if self.focus:
                    self.focus = False
                else:
                    game.set_state("title")
            elif self.focus:
                if event.key == pg.K_BACKSPACE:
                    self.seed = self.seed[:-1]
                elif event.key == pg.K_RETURN:
                    self.focus = False
                    self.action("generate", game)
            elif event.key in (pg.K_LEFT, pg.K_RIGHT, pg.K_SPACE):
                self.action({pg.K_LEFT: "previous", pg.K_RIGHT: "step", pg.K_SPACE: "play"}[event.key], game)
            elif event.key in (pg.K_UP, pg.K_DOWN):
                self.selection = (self.selection + (1 if event.key == pg.K_DOWN else -1)) % len(self.controls())
            elif event.key == pg.K_RETURN:
                self.action(self.controls()[self.selection][2], game)
        elif event.type == pg.MOUSEWHEEL:
            if self.map_rect.collidepoint(mouse):
                self.zoom = min(4, max(1, self.zoom + event.y))
        elif event.type == pg.MOUSEMOTION and self.map_rect.collidepoint(mouse) and event.buttons[1]:
            self.pan += pg.Vector2(event.rel) / max(1, pg.display.get_window_size()[0] / 640)
            self.pan.x = max(-400, min(400, self.pan.x))
            self.pan.y = max(-300, min(300, self.pan.y))
        elif event.type == pg.MOUSEBUTTONDOWN:
            self.focus = False
            if self.timeline.collidepoint(mouse) and event.button == 1:
                fraction = (mouse[0] - self.timeline.x) / (self.timeline.width - 1)
                self.playing = False
                if self.searching:
                    self.search_step = round(fraction * len(self.visited))
                else:
                    self.step = round(fraction * (len(self.frames) - 1))
            elif self.map_rect.collidepoint(mouse) and event.button in (1, 3):
                x, y, scale = self.metric()
                tile = (mouse[0] - x) // scale, (mouse[1] - y) // scale
                if tile in self.dungeon.floor:
                    if event.button == 1:
                        self.goal = tile
                    else:
                        self.start = tile
                    self.route()
            elif event.button == 1:
                for index, (rect, _, action) in enumerate(self.controls()):
                    if rect.collidepoint(mouse):
                        self.selection = index
                        self.action(action, game)
                        break

    def draw(self, target, ui, art):
        target.fill("#10121e")
        ui.label(target, "Dungeon Architect", 17, 13, IVORY, ui.serif)
        ui.label(target, self.descriptions[self.algorithm], 18, 46, "#a7abbd", ui.small)
        ui.label(target, "PROCEDURAL LABORATORY", 622, 25, "#9cd8cd", ui.small, right=True)
        for rect in ((12, 67, 128, 231), self.map_rect, (492, 67, 133, 231),
                     (12, 308, 613, 44)):
            ui.panel(target, rect, "#191c2c")
        x, y, scale = self.metric()
        name, floor, rooms, links = self.frames[self.step]
        old_clip = target.get_clip()
        target.set_clip(self.map_rect.inflate(-4, -4))
        for tx, ty in floor:
            point = x + tx * scale, y + ty * scale
            shade = "#5f676f" if self.decorated else "#544965"
            if self.decorated and (tx * 13 + ty * 19) % 7 < 3:
                shade = "#555a65"
            pg.draw.rect(target, shade, (*point, scale - int(self.grid), scale - int(self.grid)))
        if self.decorated:
            for prop in self.props:
                if prop.tile in floor:
                    sprite = art.prop(prop.kind, "small")
                    tx, ty = prop.tile
                    target.blit(sprite, sprite.get_rect(midbottom=(x + tx * scale + scale // 2,
                                                                   y + ty * scale + scale)))
        if self.bounds:
            for room in rooms:
                pg.draw.rect(target, "#a786a1", (x + room.x * scale, y + room.y * scale,
                             room.w * scale, room.h * scale), 1)
        if self.links:
            for a, b in links:
                pg.draw.line(target, "#a47e58", (x + a[0] * scale + scale // 2,
                             y + a[1] * scale + scale // 2),
                             (x + b[0] * scale + scale // 2, y + b[1] * scale + scale // 2))
        if self.step == len(self.frames) - 1:
            for tx, ty in self.visited[:self.search_step]:
                pg.draw.rect(target, "#436477", (x + tx * scale, y + ty * scale, scale, scale), 1)
            if self.search_step == len(self.visited):
                for tx, ty in self.path:
                    pg.draw.rect(target, "#81d0c1", (x + tx * scale + 1, y + ty * scale + 1,
                                 max(2, scale - 2), max(2, scale - 2)))
            for (tx, ty), color in ((self.start, "#ffe0a0"), (self.goal, "#dc8fba")):
                pg.draw.rect(target, color, (x + tx * scale, y + ty * scale, scale, scale))
        target.set_clip(old_clip)
        ui.label(target, f"{self.step + 1:02d} / {len(self.frames):02d}    {name}", 154, 299, GOLD, ui.micro)
        length, progress = ((len(self.visited), self.search_step) if self.searching else
                            (len(self.frames) - 1, self.step))
        ybar = self.timeline.centery
        pg.draw.line(target, "#695674", (self.timeline.left, ybar), (self.timeline.right - 1, ybar), 2)
        px = self.timeline.left + round((self.timeline.width - 1) * progress / max(1, length))
        pg.draw.line(target, "#79c1b9", (self.timeline.left, ybar), (px, ybar), 2)
        ui.diamond(target, px, ybar, "#b1e4ce", 3)
        tuning = ("Room limit", "Split depth", "Smooth passes")[self.algorithm]
        ui.label(target, f"{tuning}  {self.complexity[self.algorithm]}", 21, 169, "#9cd8cd", ui.small)
        reachable = self.frame_reach[self.step]
        final = self.step == len(self.frames) - 1
        for index, value in enumerate((f"{len(floor)} floor cells", f"{len(rooms)} rooms",
                                       f"{reachable} reachable",
                                       f"{max(0, len(self.path) - 1)} path steps" if final else "Path pending",
                                       f"{self.search_step} expanded" if final else "Search pending",
                                       "Connected" if reachable == len(floor) else "Disconnected")):
            ui.label(target, value, 501, 80 + index * 17,
                     "#9cd8cd" if index == 5 else IVORY, ui.small)
        ui.label(target, "LMB goal  •  RMB start  •  MMB pan  •  Wheel zoom", 613, 47,
                 "#a7abbd", ui.small, right=True)
        for i, (rect, label, action) in enumerate(self.controls()):
            value = self.seed + "|" if action == "seed" and self.focus else label
            if action == "algorithm":
                ui.button(target, rect, "", i == self.selection, centered=True)
                ui.label(target, value, rect.centerx + 4, rect.centery, IVORY, ui.small, center=True)
                continue
            if action == "seed":
                value = ui.fit(value, ui.body, rect.width - 14)
            ui.button(target, rect, value, i == self.selection, centered=True)
