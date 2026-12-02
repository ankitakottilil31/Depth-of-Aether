"""Alternative connected layouts used by the Architect laboratory."""
from random import Random

from dungeon import Dungeon, Room, carve
from pathfinding import flood
from settings import MAP_HEIGHT, MAP_WIDTH


def stations(floor, rooms):
    start = rooms[0].center if rooms else min(floor)
    _, distances = flood(floor, start)
    exit_tile = max(distances, key=distances.__getitem__)
    return Dungeon(floor, rooms, start, exit_tile, [], [], [])


def partition(seed, complexity, trace):
    """Split rectangles recursively, then connect sibling subtrees bottom-up."""
    rng = Random(f"{seed}:bsp")
    floor, rooms = set(), []

    def visit(x, y, w, h, depth):
        if depth > 0 and max(w, h) >= 16:
            if w >= h:
                cut = rng.randint(w * 2 // 5, w * 3 // 5)
                left = visit(x, y, cut, h, depth - 1)
                right = visit(x + cut, y, w - cut, h, depth - 1)
            else:
                cut = rng.randint(h * 2 // 5, h * 3 // 5)
                left = visit(x, y, w, cut, depth - 1)
                right = visit(x, y + cut, w, h - cut, depth - 1)
            carve(floor, left, right, bool(rng.randrange(2)))
            trace("Connect sibling partitions", floor, rooms, (left, right))
            return left if rng.randrange(2) else right
        room = Room(x + 2, y + 2, w - 4, h - 4)
        rooms.append(room)
        floor.update(room.cells())
        trace("Carve a leaf partition", floor, rooms, None)
        return room.center

    visit(1, 1, MAP_WIDTH - 2, MAP_HEIGHT - 2, complexity)
    return stations(floor, rooms)


def automata(seed, iterations, trace):
    """Smooth a seeded cave grid, then trim disconnected pockets."""
    rng = Random(f"{seed}:cave")
    interior = [(x, y) for y in range(1, MAP_HEIGHT - 1) for x in range(1, MAP_WIDTH - 1)]
    floor = {point for point in interior if rng.random() >= .43}
    trace("Scatter the seeded initial floor", floor, (), None)
    neighbors = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dx, dy) != (0, 0)]
    for _ in range(iterations):
        floor = {(x, y) for x, y in interior
                 if sum((x + dx, y + dy) in floor for dx, dy in neighbors) >= 5
                 or ((x, y) in floor
                     and sum((x + dx, y + dy) in floor for dx, dy in neighbors) == 4)}
        trace("Apply one simultaneous smoothing pass", floor, (), None)
    unvisited, largest = set(floor), set()
    while unvisited:
        _, component = flood(floor, min(unvisited))
        unvisited.difference_update(component)
        if len(component) > len(largest):
            largest = set(component)
    if len(largest) < 2:
        largest = {(2, 2), (3, 2)}
    trace("Retain the largest connected component", largest, (), None)
    return stations(largest, [])
