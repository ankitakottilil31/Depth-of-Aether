"""Cached architecture and the independent world, glow and fog layers."""
from math import sin

import pygame as pg

from pathfinding import line_clear
from player import tile_at, tile_center
from scenery import REGIONS
from settings import HEIGHT, TILE, WIDTH

CARDINALS = ((1, 0), (-1, 0), (0, 1), (0, -1))
CHUNK = TILE * 12


def tint(color, amount):
    return tuple(max(0, min(255, channel + amount)) for channel in color)


def facade(region, variant):
    """Front-facing stone face with cornice, cap stones, and a vertical falloff."""
    tile = pg.Surface((16, 16))
    tone = tint(region.masonry, variant - 2)
    tile.fill(tint(tone, -18))
    pg.draw.rect(tile, tint(tone, 4), (0, 0, 16, 4))
    pg.draw.line(tile, tint(tone, 23), (0, 3), (15, 3))
    pg.draw.line(tile, tint(tone, -27), (0, 5), (15, 5))
    for start, length in ((0, 6), (7, 9)):
        pg.draw.rect(tile, tone, (start, 7, length, 4))
        pg.draw.line(tile, tint(tone, 12), (start, 7), (start + length - 2, 7))
    for start, length in ((0, 10), (11, 5)):
        pg.draw.rect(tile, tint(tone, -8), (start, 12, length, 2))
    pg.draw.line(tile, tint(tone, -29), (0, 15), (15, 15))
    return tile


class WorldRenderer:
    def __init__(self, art):
        self.art = art
        self.zoom = None
        self.viewport(2)
        self.player_glow = art.radial(53, (82, 77, 64))
        self.portal_glow = art.radial(45, (41, 154, 125))
        self.crystal_glow = art.radial(38, (37, 101, 101))
        self.hit_glow = art.radial(44, (153, 109, 59))

    def viewport(self, zoom):
        if zoom != self.zoom:
            self.zoom = zoom
            size = (WIDTH // zoom, HEIGHT // zoom)
            self.scene = pg.Surface(size).convert()
            self.glow = pg.Surface(size).convert()
            self.fog = pg.Surface(size, pg.SRCALPHA)

    def prepare(self, dungeon, region, rooms, props):
        self.dungeon = dungeon
        self.region = region
        self.props = [(prop.kind, tile_center(prop.tile), art_image)
                      for prop in props
                      for art_image in (self.art.prop(prop.kind, prop.scale),)]
        self.mood_glow = [self.art.radial(43 + i * 2, tint(region.light, i * 5 - 5))
                          for i in range(3)]
        self.chunks = {}
        material_row = REGIONS.index(region)
        floors = [self.art.materials.subsurface((col * 32, material_row * 32, 32, 32))
                  for col in range(4)]
        walls = [facade(region, i) for i in range(4)]

        def paint(image, x, y):
            key = x // CHUNK, y // CHUNK
            if key not in self.chunks:
                self.chunks[key] = pg.Surface((CHUNK, CHUNK)).convert()
                self.chunks[key].fill("#10101a")
            self.chunks[key].blit(image, (x % CHUNK, y % CHUNK))

        for x, y in dungeon.floor:
            patch = (x // 2 * 183 + y // 2 * 67 + (x // 2) * (y // 2) * 11) % 11
            variant = 0 if patch < 6 else 1 if patch < 9 else 3
            tile = floors[variant].subsurface(((x % 2) * TILE, (y % 2) * TILE, TILE, TILE)).copy()
            if (x, y - 1) not in dungeon.floor:
                for i in range(4):
                    pg.draw.line(tile, tint(region.stone, i * 4 - 23), (0, i), (15, i))
            if (x - 1, y) not in dungeon.floor:
                pg.draw.line(tile, tint(region.stone, -21), (0, 1), (0, 15))
            paint(tile, x * TILE, y * TILE)
            for dx, dy in CARDINALS:
                adjacent = x + dx, y + dy
                if adjacent not in dungeon.floor:
                    wx, wy = adjacent
                    wall = walls[(wx * 13 + wy * 7) % 4]
                    paint(wall, wx * TILE, wy * TILE)

        # Full motifs are drawn once; tile-sized chunks keep scrolling and culling cheap.
        for room, chamber in rooms.items():
            if chamber.centerpiece not in ("tomb", "treasure", "altar", "throne"):
                x, y = room.center
                for dx in (0, 1):
                    for dy in (0, 1):
                        inlay = floors[2].subsurface((dx * TILE, dy * TILE, TILE, TILE))
                        paint(inlay, (x + dx - 1) * TILE, (y + dy - 1) * TILE)
                continue
            vertical = chamber.centerpiece in ("altar", "throne")
            size = ((2 * TILE, max(2, room.h - 3) * TILE) if vertical else
                    (max(3, room.w - 4) * TILE, 2 * TILE))
            tapestry = pg.Surface(size, pg.SRCALPHA)
            tapestry.fill((*pg.Color(chamber.textile)[:3], 193))
            border = "#ca9b61" if chamber.centerpiece == "treasure" else "#ac8263"
            pg.draw.rect(tapestry, border, tapestry.get_rect().inflate(-3, -3), 1)
            pg.draw.rect(tapestry, "#312531", tapestry.get_rect().inflate(-7, -7), 1)
            length = size[1] if vertical else size[0]
            for along in range(11, length - 8, 12):
                x, y = (16, along) if vertical else (along, 16)
                pg.draw.lines(tapestry, "#896464", True, [(x, y - 6), (x + 4, y),
                              (x, y + 6), (x - 4, y)])
            x, y = tapestry.get_rect().center
            pg.draw.lines(tapestry, "#c29674", True, [(x, y - 10), (x + 8, y),
                          (x, y + 10), (x - 8, y)])
            start_x = room.center[0] - 1 if vertical else room.x + 2
            start_y = room.y + 2 if vertical else room.center[1] - 1
            for x in range(0, size[0], TILE):
                for y in range(0, size[1], TILE):
                    rect = pg.Rect(x, y, TILE, TILE)
                    paint(tapestry.subsurface(rect), start_x * TILE + x, start_y * TILE + y)

        self.static_lights = {}
        self.masked_glows = {}

    def visibility_mask(self, source, radius):
        key = source, radius
        if key in self.static_lights:
            return self.static_lights[key]
        sx, sy = source
        mask = pg.Surface((radius * 2, radius * 2)).convert()
        mask.fill("black")
        reach = radius // TILE + 2
        for y in range(sy - reach, sy + reach + 1):
            for x in range(sx - reach, sx + reach + 1):
                if line_clear(self.dungeon.floor, source, (x, y)):
                    mask.fill("white", ((x - sx) * TILE + radius - TILE // 2,
                                         (y - sy) * TILE + radius - TILE // 2, TILE, TILE))
        # A mask for the player is reused until the tile changes.
        if len(self.static_lights) >= 256:
            self.static_lights.clear()
        self.static_lights[key] = mask
        return mask

    def add_light(self, image, source, offset, occlude=True):
        radius = image.get_width() // 2
        x, y = round(source[0]) - offset[0], round(source[1]) - offset[1]
        if not self.scene.get_rect().inflate(radius * 2, radius * 2).collidepoint(x, y):
            return
        if occlude:
            tile = tile_at(pg.Vector2(source))
            center = tile_center(tile)
            dx, dy = round(center.x - source[0]), round(center.y - source[1])
            key = tile, id(image)
            lit = self.masked_glows.get(key) if not dx and not dy else None
            if lit is None:
                lit = image.copy()
                lit.blit(self.visibility_mask(tile, radius), (dx, dy), special_flags=pg.BLEND_RGB_MULT)
                if not dx and not dy:
                    if len(self.masked_glows) >= 128:
                        self.masked_glows.clear()
                    self.masked_glows[key] = lit
            image = lit
        self.glow.blit(image, (x - radius, y - radius), special_flags=pg.BLEND_RGB_ADD)

    def draw(self, game, target):
        self.viewport(game.zoom)
        scene = self.scene
        shake = game.shake if game.screen_shake else 0
        ox = round(game.camera.x + sin(game.world_time * 115) * shake * 7)
        oy = round(game.camera.y + sin(game.world_time * 142) * shake * 7)
        viewport = pg.Rect(ox, oy, *scene.get_size())
        scene.fill("#0d0e19")
        for y in range(viewport.top // CHUNK, viewport.bottom // CHUNK + 1):
            for x in range(viewport.left // CHUNK, viewport.right // CHUNK + 1):
                chunk = self.chunks.get((x, y))
                if chunk is not None:
                    scene.blit(chunk, (x * CHUNK - ox, y * CHUNK - oy))
        expanded = viewport.inflate(80, 80)
        t = game.world_time
        drawables = []
        for kind, point, image in self.props:
            if expanded.collidepoint(point) and tile_at(point) in game.visible:
                drawables.append((point.y, kind, point, image))
        drawables.extend((item.position.y, "loot", item.position, item) for item in game.items
                         if expanded.collidepoint(item.position) and tile_at(item.position) in game.visible)
        drawables.extend((enemy.position.y, "enemy", enemy.position, enemy) for enemy in game.enemies
                         if expanded.collidepoint(enemy.position) and tile_at(enemy.position) in game.visible)
        drawables.extend((point.y, "fallen", point, (kind, left, age))
                         for kind, point, left, age in game.fallen
                         if expanded.collidepoint(point) and tile_at(point) in game.visible)
        drawables.append((game.player.position.y, "hero", game.player.position, game.player))
        if game.dungeon.exit in game.visible:
            drawables.append((game.exit.y, "portal", game.exit, self.art.portal))

        self.glow.fill("black")
        self.add_light(self.player_glow, game.player.position, (ox, oy))
        for index, tile in enumerate(game.dungeon.torches):
            if tile not in game.visible:
                continue
            point = tile_center(tile)
            if expanded.collidepoint(point):
                variant = round(sin(t * (10 + index % 3) + index * 3.7)) + 1
                self.add_light(self.mood_glow[variant], point, (ox, oy))
                drawables.append((point.y, "torch", point, index))
        for _, kind, point, entity in sorted(drawables, key=lambda item: item[0]):
            x, y = round(point.x) - ox, round(point.y) - oy
            if kind == "loot":
                self.art.item(scene, entity.kind, (x, y), t, entity.opened)
            elif kind == "fallen":
                species, left, age = entity
                image = self.art.actors[species, 3, left, False].copy()
                image.set_alpha(round(192 * (1 - age / .42)))
                scene.blit(image, image.get_rect(midbottom=(x, y + round(age * 15))))
            elif kind in ("hero", "enemy"):
                if kind == "enemy" and entity.windup:
                    color = "#ffb482" if entity.windup < .13 else "#b16362"
                    pg.draw.ellipse(scene, color, (x - 15, y - 9, 30, 18), 1)
                self.art.actor(scene, entity, kind, (x, y), t,
                               max(0, game.time - game.death_time) if game.state == "dead" else 0)
            elif kind == "torch":
                self.art.torch(scene, (x, y - 3), t + entity * 2.45)
            else:
                sway = round(sin(t * 2 + point.x) * 1.5) if kind == "vines" else 0
                scene.blit(entity, entity.get_rect(midbottom=(x + sway, y + 3)))
                if kind == "portal":
                    self.add_light(self.portal_glow, point, (ox, oy))
                elif kind in ("crystal", "machine", "growth", "forge", "conduit", "valve", "candles", "treasure"):
                    warm = kind in ("forge", "candles", "treasure")
                    self.add_light(self.mood_glow[0] if warm else self.crystal_glow, point, (ox, oy))
                if kind == "fountain" and game.density:
                    ripple = 2 + int((t * 4 + point.x) % 4)
                    pg.draw.ellipse(scene, "#709aa8", (x - ripple, y - 5, ripple * 2, 3), 1)
                if kind in ("crystal", "portal", "fountain", "machine", "growth", "conduit", "candles"):
                    for i in range(game.density * 3):
                        phase = t * (11 + i % 3) + i * 17 + point.x
                        px = x + round(sin(phase / 10) * (4 + i))
                        py = y - int(phase) % (12 + i * 2)
                        pg.draw.circle(scene, self.region.accent, (px, py), 1)
        if game.player.slash:
            x, y = game.player.position
            game.draw_slash(scene, round(x) - ox, round(y) - oy)
        if game.shake > .07:
            self.add_light(self.hit_glow, game.player.position, (ox, oy))
        for position, _, lifetime, color in game.particles:
            pg.draw.rect(scene, color, (round(position.x) - ox, round(position.y) - oy,
                                       1 + (lifetime > .2), 1))
        for position, text, age, color in game.damage_numbers:
            label = game.ui.combat_text(text, color)
            scene.blit(label, label.get_rect(center=(round(position.x) - ox,
                                                     round(position.y - 21 - age * 18) - oy)))
        scene.blit(self.glow, (0, 0), special_flags=pg.BLEND_RGB_ADD)

        self.fog.fill((13, 13, 24, 255))
        player_tile = tile_at(game.player.position)
        for y in range(viewport.top // TILE, viewport.bottom // TILE + 1):
            for x in range(viewport.left // TILE, viewport.right // TILE + 1):
                tile = x, y
                if tile in game.visible:
                    distance = abs(x - player_tile[0]) + abs(y - player_tile[1])
                    alpha = min(77, max(0, (distance - 5) * 13))
                elif tile in game.explored:
                    alpha = 151
                else:
                    continue
                self.fog.fill((12, 12, 25, alpha), (x * TILE - ox, y * TILE - oy, TILE, TILE))
        scene.blit(self.fog, (0, 0))
        for i in range(game.density):
            wx = int(t * (4 + i) + i * 117) % viewport.width + ox
            wy = int(i * 49 + sin(t / 2 + i) * 7) % viewport.height + oy
            if (wx // TILE, wy // TILE) in game.visible:
                scene.blit(self.art.haze, (wx - ox - 48, wy - oy - 10))
        for index in range(game.density * 15):
            wx = int(index * 41 + t * (5 + index % 4)) % (viewport.width + 25) + ox - 12
            wy = int(index * 19 - t * 3) % viewport.height + oy
            if (wx // TILE, wy // TILE) in game.visible:
                scene.set_at((wx - ox, wy - oy), ("#666071", "#a08a79", "#586e72")[index % 3])
        pg.transform.scale(scene, target.get_size(), target)
