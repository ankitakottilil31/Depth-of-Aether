"""Pack 4×4 chroma-key source art into transparent, pixel-aligned runtime atlases."""
import argparse
from pathlib import Path

import pygame as pg

SIZES = {
    "architecture": (49,) * 16,
    "vignettes": (48,) * 16,
    "motion": (30,) * 11 + (28, 28, 33, 30, 30),
    "characters": (30,) * 8 + (28,) * 4 + (28,) * 4,
    "relics": (18, 18, 10, 12, 19, 15, 18, 18) + (39,) * 4 + (19,) * 4,
}
CELL = 52


def pack(source, kind):
    image = pg.image.load(source)
    width, height = image.get_size()
    result = pg.Surface((CELL * 4, CELL * 4), pg.SRCALPHA)
    for index, size in enumerate(SIZES[kind]):
        row, col = divmod(index, 4)
        left, right = round(width * col / 4), round(width * (col + 1) / 4)
        top, bottom = round(height * row / 4), round(height * (row + 1) / 4)
        if kind == "motion" and index == 2:
            right = round(width * .718)
        elif kind == "motion" and index == 3:
            left = round(width * .718)
        crop = pg.Surface((right - left, bottom - top), pg.SRCALPHA)
        crop.blit(image, (0, 0), (left, top, right - left, bottom - top))
        for y in range(crop.get_height()):
            for x in range(crop.get_width()):
                r, g, b, _ = crop.get_at((x, y))
                if r > 116 and b > 108 and min(r, b) > g * 1.55 + 28 and abs(r - b) < 67:
                    crop.set_at((x, y), (0, 0, 0, 0))
        bounds = crop.get_bounding_rect()
        if not bounds:
            raise ValueError(f"Empty atlas cell {index}")
        sprite = crop.subsurface(bounds)
        ratio = size / max(bounds.size)
        sprite = pg.transform.scale(
            sprite, (max(1, round(bounds.width * ratio)), max(1, round(bounds.height * ratio))))
        rect = sprite.get_rect(midbottom=(col * CELL + CELL // 2, (row + 1) * CELL - 2))
        result.blit(sprite, rect)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=(*SIZES, "materials"))
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    if args.kind == "materials":
        result = pg.transform.smoothscale(pg.image.load(args.source), (128, 128))
    else:
        result = pack(args.source, args.kind)
    pg.image.save(result, Path(__file__).resolve().parents[1] /
                  "assets" / (args.kind + ".png"))


if __name__ == "__main__":
    main()
