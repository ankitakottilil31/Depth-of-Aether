"""Run Dungeon Genesis with a pixel-scaled, resizable window."""
import argparse
import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame as pg

from game import Game
from camera import logical_point, viewport
from player import Vector
from settings import FPS, HEIGHT, WIDTH


def main():
    parser = argparse.ArgumentParser(description="Dungeon Genesis: The Hollow Kingdom")
    parser.add_argument("--seed", help="start immediately on the given seed")
    args = parser.parse_args()
    if args.seed is not None and (not 1 <= len(args.seed) <= 24
                                  or not args.seed.isascii() or not args.seed.isprintable()
                                  or not args.seed.strip()):
        parser.error("seed must contain 1 to 24 printable ASCII characters")
    pg.mixer.pre_init(22050, -16, 2, 512)
    pg.init()
    try:
        window = pg.display.set_mode((WIDTH * 2, HEIGHT * 2), pg.RESIZABLE)
        pg.display.set_caption("Dungeon Genesis: The Hollow Kingdom")
        canvas = pg.Surface((WIDTH, HEIGHT))
        clock = pg.time.Clock()
        game = Game(args.seed.strip() if args.seed is not None else None)
        pg.display.set_icon(game.art.icon)
        fullscreen = False
        window_size = window.get_size()
        scaled = None
        while game.running:
            dt = min(clock.tick(FPS) / 1000, .05)
            for event in pg.event.get():
                if event.type == pg.KEYDOWN and event.key == pg.K_F11:
                    if not fullscreen:
                        window_size = window.get_size()
                    fullscreen = not fullscreen
                    window = pg.display.set_mode((0, 0), pg.FULLSCREEN) if fullscreen else (
                        pg.display.set_mode(window_size, pg.RESIZABLE))
                    continue
                mouse = logical_point(getattr(event, "pos", pg.mouse.get_pos()),
                                      viewport(window.get_size()))
                game.event(event, mouse)
            keys = pg.key.get_pressed()
            direction = Vector(int(keys[pg.K_d] or keys[pg.K_RIGHT]) - int(keys[pg.K_a] or keys[pg.K_LEFT]),
                               int(keys[pg.K_s] or keys[pg.K_DOWN]) - int(keys[pg.K_w] or keys[pg.K_UP]))
            game.update(dt, direction, keys[pg.K_SPACE] or keys[pg.K_j])
            game.draw(canvas)
            window.fill("#080810")
            rect = viewport(window.get_size())
            if scaled is None or scaled.get_size() != rect.size:
                scaled = pg.Surface(rect.size).convert()
            pg.transform.scale(canvas, rect.size, scaled)
            window.blit(scaled, rect)
            pg.display.flip()
        game.record()
    finally:
        pg.quit()


if __name__ == "__main__":
    main()
