"""Subpixel movement, tile collision, and player combat state."""
from math import ceil, floor

import pygame

from pathfinding import line_clear
from settings import MAX_HEALTH, PLAYER_SPEED, TILE

Vector = pygame.Vector2


def tile_at(position):
    return floor(position.x / TILE), floor(position.y / TILE)


def tile_center(tile):
    return Vector((tile[0] + .5) * TILE, (tile[1] + .5) * TILE)


def move_actor(position, delta, walkable, radius=4):
    """Resolve each axis separately so actors slide along walls."""
    steps = max(1, ceil(max(abs(delta.x), abs(delta.y)) / 4))
    step = delta / steps
    for _ in range(steps):
        for axis in range(2):
            candidate = position.copy()
            candidate[axis] += step[axis]
            left = floor((candidate.x - radius) / TILE)
            right = floor((candidate.x + radius - .001) / TILE)
            top = floor((candidate.y - radius) / TILE)
            bottom = floor((candidate.y + radius - .001) / TILE)
            if all((x, y) in walkable for x in range(left, right + 1)
                   for y in range(top, bottom + 1)):
                position[axis] = candidate[axis]


class Player:
    def __init__(self, position):
        self.position = position
        self.facing = Vector(0, 1)
        self.health = MAX_HEALTH
        self.invulnerable = 0
        self.cooldown = 0
        self.slash = 0
        self.swing_direction = self.facing.copy()
        self.walking = False
        self.dash_cooldown = self.dashing = 0
        self.dash_direction = self.facing.copy()
        self.collect_pose = 0

    def dash(self):
        if self.dash_cooldown:
            return
        self.dash_cooldown = .62
        self.dashing = .115
        self.dash_direction = self.facing.copy()
        self.invulnerable = max(self.invulnerable, .12)

    def update(self, dt, direction, walkable):
        self.invulnerable = max(0, self.invulnerable - dt)
        self.cooldown = max(0, self.cooldown - dt)
        self.slash = max(0, self.slash - dt)
        self.collect_pose = max(0, self.collect_pose - dt)
        self.dash_cooldown = max(0, self.dash_cooldown - dt)
        before = self.position.copy()
        if self.dashing:
            move_actor(self.position, self.dash_direction * 226 * min(dt, self.dashing), walkable)
            self.dashing = max(0, self.dashing - dt)
        elif direction.length_squared():
            self.facing = direction.normalize()
            move_actor(self.position, self.facing * PLAYER_SPEED * dt, walkable)
        self.walking = before != self.position

    def attack(self, enemies, walkable):
        if self.cooldown:
            return None
        self.cooldown = .34
        self.slash = .18
        self.swing_direction = self.facing.copy()
        strikes = []
        for enemy in enemies:
            offset = enemy.position - self.position
            if (enemy.health > 0 and offset.length_squared() <= 28 ** 2
                    and (not offset.length_squared() or offset.normalize().dot(self.facing) >= .18)
                    and line_clear(walkable, tile_at(self.position), tile_at(enemy.position))):
                enemy.hit(1, self.facing, walkable)
                strikes.append(enemy)
        return strikes

    def hurt(self, damage):
        if self.invulnerable:
            return False
        self.health = max(0, self.health - damage)
        self.invulnerable = .72
        return True
