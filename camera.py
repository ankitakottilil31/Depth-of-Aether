"""Pixel-aligned world framing and independent interface scaling."""
import pygame as pg

from settings import HEIGHT, WIDTH

ZOOMS = (2, 1)


def viewport(size):
    """Fit the 16:9 interface to the display, centered with letterboxing."""
    width, height = size
    scale = min(width / WIDTH, height / HEIGHT)
    span = max(1, round(WIDTH * scale)), max(1, round(HEIGHT * scale))
    return pg.Rect((width - span[0]) // 2, (height - span[1]) // 2, *span)


def logical_point(point, rect):
    if not rect.collidepoint(point):
        return (-1, -1)
    return ((point[0] - rect.x) * WIDTH // rect.width,
            (point[1] - rect.y) * HEIGHT // rect.height)


def target_for(actor, zoom):
    """Bias the look-ahead only while moving, keeping combat near the center."""
    look = actor.facing * (24 if actor.walking else 15)
    return actor.position + look - pg.Vector2(WIDTH // zoom, HEIGHT // zoom) / 2
