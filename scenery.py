"""Seeded architectural set dressing. Props are visual and never change the floor grid."""
from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class Region:
    name: str
    stone: tuple
    masonry: tuple
    light: tuple
    accent: str
    landmark: str


REGIONS = (
    Region("The Forgotten Crypt", (53, 54, 68), (73, 71, 88), (153, 88, 35), "#d0a072", "tomb"),
    Region("The Verdant Ruins", (42, 63, 62), (59, 80, 73), (53, 146, 82), "#90c391", "fountain"),
    Region("The Abyssal Sanctum", (51, 43, 66), (74, 59, 94), (106, 78, 164), "#c098e2", "machine"),
    Region("The Ember Forge", (62, 48, 50), (86, 64, 62), (175, 77, 37), "#e5a075", "forge"),
)


@dataclass(frozen=True)
class Chamber:
    name: str
    centerpiece: str
    left: str
    right: str
    detail: str
    textile: str


CHAMBERS = (
    Chamber("Royal Burial Chamber", "tomb", "banner", "column", "bones", "#5b344d"),
    Chamber("Forgotten Cathedral", "altar", "column", "statue", "candles", "#633445"),
    Chamber("Underground Library", "shelf", "shelf", "meal", "books", "#584752"),
    Chamber("Alchemy Laboratory", "desk", "shelf", "valve", "pottery", "#41555d"),
    Chamber("Abandoned Prison", "gate", "chain", "sealed", "shackle", "#493b4a"),
    Chamber("Ancient Armoury", "armor", "forge", "weapons", "bones", "#553d43"),
    Chamber("Secret Treasury", "treasure", "grille", "treasure", "bones", "#605044"),
    Chamber("Arcane Research Chamber", "machine", "crystal", "conduit", "books", "#483763"),
    Chamber("Ritual Sanctuary", "crystal", "shattered", "altar", "candles", "#5b3c61"),
    Chamber("Overgrown Courtyard", "fountain", "growth", "vines", "camp", "#3c5a50"),
    Chamber("Guardian's Throne Room", "throne", "banner", "armor", "bones", "#674551"),
)


@dataclass(frozen=True)
class Prop:
    kind: str
    tile: tuple
    scale: str = "normal"


def plan(dungeon, seed, level):
    """Place each chapter's landmarks and room vignettes around protected tiles."""
    rng = Random(f"{seed}:{level}:hollow-scenery")
    region = REGIONS[(level - 1) % len(REGIONS)]
    landmarks = (0, 9, 7, 5)
    types = list(CHAMBERS)
    rng.shuffle(types)
    types.insert(0, CHAMBERS[landmarks[(level - 1) % len(REGIONS)]])
    protected = {dungeon.start, dungeon.exit, *dungeon.torches}
    protected.update(tile for _, tile in dungeon.items + dungeon.enemies)
    props, rooms = [], {}
    for index, room in enumerate(dungeon.rooms):
        chamber = types[index % len(types)]
        if room.center == dungeon.exit:
            chamber = CHAMBERS[-1]
        rooms[room] = chamber
        left, middle, right = room.x + 1, room.center[0], room.x + room.w - 2
        upper = room.y + 1
        placements = [(chamber.centerpiece, (middle, upper), "large"),
                      (chamber.left, (left, upper), "normal"),
                      (chamber.right, (right, upper), "normal"),
                      (chamber.detail, (right, room.y + room.h - 2), "small")]
        if room.w >= 9:
            foreground = ("column", "vines", "conduit", "chain")[(level - 1) % len(REGIONS)]
            placements.extend([(foreground, (left, room.y + room.h - 2), "normal"),
                               (chamber.detail, (left + 1, upper + 2), "small")])
        for kind, tile, scale in placements:
            if tile in protected:
                # Slide along the arrangement's row before giving up the spot.
                tile = next(((x, tile[1]) for x in (tile[0] + 1, tile[0] - 1)
                             if left <= x <= right and (x, tile[1]) not in protected), None)
            if tile is not None:
                props.append(Prop(kind, tile, scale))
                protected.add(tile)
    return region, rooms, props
