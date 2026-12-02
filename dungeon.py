"""Seeded room placement, corridor carving, and floor population."""
from dataclasses import dataclass
from random import Random

from pathfinding import flood
from settings import MAP_WIDTH, MAP_HEIGHT


@dataclass(frozen=True)
class Room:
    x: int
    y: int
    w: int
    h: int

    @property
    def center(self):
        return self.x + self.w // 2, self.y + self.h // 2

    def overlaps(self, other):
        return (self.x <= other.x + other.w and other.x <= self.x + self.w
                and self.y <= other.y + other.h and other.y <= self.y + self.h)

    def cells(self):
        return [(x, y) for x in range(self.x, self.x + self.w)
                for y in range(self.y, self.y + self.h)]


@dataclass
class Dungeon:
    floor: set
    rooms: list
    start: tuple
    exit: tuple
    enemies: list
    items: list
    torches: list
    width: int = MAP_WIDTH
    height: int = MAP_HEIGHT


def carve(floor, a, b, horizontal_first):
    x, y = a
    end_x, end_y = b
    corner = (end_x, y) if horizontal_first else (x, end_y)
    for target_x, target_y in (corner, b):
        dx = (target_x > x) - (target_x < x)
        dy = (target_y > y) - (target_y < y)
        while (x, y) != (target_x, target_y):
            floor.add((x, y))
            x += dx
            y += dy
    floor.add(b)


def generate(seed, level=1, *, room_limit=13, attempts=240, shortcuts=3, trace=None):
    rng = Random(f"{seed}:{level}:dungeon-genesis-v1")
    rooms = [Room(3, MAP_HEIGHT // 2 - 4, 10, 9)]
    floor = set(rooms[0].cells())
    if trace:
        trace("Carve the entry chamber", floor, rooms, None)
    for _ in range(attempts):
        w, h = rng.randint(6, 12), rng.randint(5, 9)
        room = Room(rng.randint(2, MAP_WIDTH - w - 2),
                    rng.randint(2, MAP_HEIGHT - h - 2), w, h)
        if any(room.overlaps(other) for other in rooms):
            continue
        x, y = room.center
        nearest = min(rooms, key=lambda other: abs(other.center[0] - x)
                      + abs(other.center[1] - y))
        floor.update(room.cells())
        rooms.append(room)
        if trace:
            trace("Accept a non-overlapping chamber", floor, rooms, None)
        carve(floor, nearest.center, room.center, rng.choice((True, False)))
        if trace:
            trace("Link to the nearest chamber", floor, rooms, (nearest.center, room.center))
        if len(rooms) == room_limit:
            break

    if len(rooms) == 1:
        # Preserve a distinct exit even if every random placement is rejected.
        room = Room(MAP_WIDTH - 12, MAP_HEIGHT // 2 - 3, 9, 7)
        carve(floor, rooms[0].center, room.center, True)
        floor.update(room.cells())
        rooms.append(room)
        if trace:
            trace("Carve fallback chamber and connector", floor, rooms, (rooms[0].center, room.center))

    # Shortcuts add loops after the connected backbone is in place.
    for _ in range(shortcuts):
        a, b = rng.sample(rooms, 2)
        if abs(a.center[0] - b.center[0]) + abs(a.center[1] - b.center[1]) < 24:
            carve(floor, a.center, b.center, rng.choice((True, False)))
            if trace:
                trace("Carve an optional shortcut", floor, rooms, (a.center, b.center))

    start = rooms[0].center
    _, distances = flood(floor, start)
    exit_tile = max((room.center for room in rooms), key=distances.__getitem__)
    items, enemies, torches = [], [], []
    for index, room in enumerate(rooms):
        candidates = [(x, y) for x in range(room.x + 1, room.x + room.w - 1)
                      for y in range(room.y + 1, room.y + room.h - 1)
                      if (x, y) not in (start, exit_tile)]
        rng.shuffle(candidates)
        for x in (room.x + 1, room.x + room.w - 2):
            torches.append((x, room.y))
        if index == 0:
            items.extend([("chest", (start[0] + 2, start[1])),
                          ("coin", (start[0] + 1, start[1] - 2))])
            continue
        for _ in range(1 + min(2, (level - 1) // 2) + rng.randrange(2)):
            enemy = "wraith" if rng.random() < min(.15 + level * .08, .62) else "guard"
            enemies.append((enemy, candidates.pop()))
        items.append((rng.choice(("coin", "coin", "chest", "potion")), candidates.pop()))
        if index % 4 == 0:
            items.append(("potion", candidates.pop()))
    return Dungeon(floor, rooms, start, exit_tile, enemies, items, torches)
