"""Floor loot and chest interaction."""
from dataclasses import dataclass

from player import Vector, tile_center
from settings import MAX_HEALTH


@dataclass
class Item:
    kind: str
    position: Vector
    opened: bool = False

    @classmethod
    def at(cls, kind, tile):
        return cls(kind, tile_center(tile))

    def collect(self, player):
        """Return (coins, points) when loot can be picked up."""
        if self.position.distance_squared_to(player.position) > 9 ** 2:
            return None
        if self.kind == "coin":
            return 1, 25
        if self.kind == "potion" and player.health < MAX_HEALTH:
            player.health = min(MAX_HEALTH, player.health + 32)
            return 0, 15
        return None

    def open(self):
        self.opened = True
        return [Item("coin", self.position + Vector(dx, dy))
                for dx, dy in ((-6, -3), (0, 3), (6, -3))]
