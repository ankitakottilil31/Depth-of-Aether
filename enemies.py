"""Enemies follow grid waypoints and telegraph melee attacks."""
from pathfinding import find_path, line_clear
from player import move_actor, tile_at, tile_center


class Enemy:
    def __init__(self, kind, tile, level):
        self.kind = kind
        self.position = tile_center(tile)
        health, speed, damage, self.windup_duration = {
            "wraith": (1, 44, 13, .26), "guard": (2, 34, 17, .26),
            "guardian": (5, 24, 25, .55), "slime": (2, 31, 12, .32),
        }[kind]
        self.health = health + min(4, (level - 1) // 3)
        self.speed = speed + min(18, (level - 1) * 2)
        self.damage = damage + min(20, level - 1)
        self.path = []
        self.repath = 0
        self.cooldown = 0
        self.windup = 0
        self.flash = 0
        self.alert = False
        self.walking = False
        self.facing_left = False

    def hit(self, damage, direction, walkable):
        self.health -= damage
        self.flash = .19
        self.windup = 0
        self.cooldown = max(.28, self.cooldown)
        self.path.clear()
        self.repath = 0
        move_actor(self.position, direction * 8, walkable)

    def update(self, dt, player, walkable):
        self.walking = False
        self.flash = max(0, self.flash - dt)
        self.cooldown = max(0, self.cooldown - dt)
        self.repath -= dt
        offset = player.position - self.position
        distance = offset.length()
        current, target = tile_at(self.position), tile_at(player.position)
        if distance > 180:
            self.alert = False
            self.windup = 0
            return False
        if distance < 91 and line_clear(walkable, current, target):
            self.alert = True
        if not self.alert:
            return False
        if offset.x:
            self.facing_left = offset.x < 0
        if self.windup:
            self.windup = max(0, self.windup - dt)
            if not self.windup:
                self.cooldown = .75
                if distance < 16 and line_clear(walkable, current, target):
                    return player.hurt(self.damage)
            return False
        if distance < 13 and line_clear(walkable, current, target):
            if not self.cooldown:
                self.windup = self.windup_duration
            return False

        if self.repath <= 0 and (not self.path or self.position == tile_center(current)):
            self.path = find_path(walkable, current, target)
            # Center on the current tile first to take narrow corners safely.
            if self.path:
                self.path.insert(0, current)
            self.repath = .28
        if self.path or current == target:
            destination = tile_center(self.path[0]) if self.path else player.position
            delta = destination - self.position
            length = delta.length()
            step = self.speed * dt
            if length:
                move_actor(self.position, delta * min(1, step / length), walkable)
                self.walking = True
            if self.path and self.position.distance_squared_to(destination) < .04:
                self.path.pop(0)
        return False

