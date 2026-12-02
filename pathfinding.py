"""Four-way grid search shared by generation and enemy navigation."""
from collections import deque

NEIGHBORS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def flood(floor, start, goal=None, *, visit=None):
    """Return predecessor and distance maps, optionally stopping at a goal."""
    if start not in floor:
        return {}, {}
    frontier = deque([start])
    previous = {start: None}
    distance = {start: 0}
    while frontier:
        current = frontier.popleft()
        if visit is not None:
            visit(current)
        if current == goal:
            break
        x, y = current
        for dx, dy in NEIGHBORS:
            neighbor = x + dx, y + dy
            if neighbor in floor and neighbor not in previous:
                previous[neighbor] = current
                distance[neighbor] = distance[current] + 1
                frontier.append(neighbor)
    return previous, distance


def find_path(floor, start, goal):
    """Return shortest path steps, excluding the start."""
    previous, _ = flood(floor, start, goal)
    return reconstruct(previous, goal)[1:]


def reconstruct(previous, goal):
    """Reconstruct a route, including both endpoints, from predecessor links."""
    if goal not in previous:
        return []
    steps = []
    while goal is not None:
        steps.append(goal)
        goal = previous[goal]
    return steps[::-1]


def line_clear(floor, start, end):
    """Trace a grid line, blocking diagonal peeks through touching walls."""
    x, y = start
    x1, y1 = end
    dx, dy = abs(x1 - x), abs(y1 - y)
    sx, sy = (1 if x < x1 else -1), (1 if y < y1 else -1)
    error = dx - dy
    while (x, y) != end:
        step_x = 2 * error > -dy
        step_y = 2 * error < dx
        if step_x and step_y and (x + sx, y) not in floor and (x, y + sy) not in floor:
            return False
        if step_x:
            error -= dy
            x += sx
        if step_y:
            error += dx
            y += sy
        if (x, y) != end and (x, y) not in floor:
            return False
    return True
