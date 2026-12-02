import itertools
import random
import unittest

from dungeon import generate
from pathfinding import find_path, flood


class DungeonTests(unittest.TestCase):
    def test_connectivity_exit_and_placement_across_128_seeds(self):
        rng = random.Random(8342)
        for index in range(128):
            seed = rng.getrandbits(48)
            level = 1 + index % 10
            with self.subTest(seed=seed, level=level):
                dungeon = generate(seed, level)
                _, distances = flood(dungeon.floor, dungeon.start)
                self.assertEqual(distances.keys(), dungeon.floor)
                self.assertNotEqual(dungeon.start, dungeon.exit)
                self.assertTrue(find_path(dungeon.floor, dungeon.start, dungeon.exit))
                self.assertEqual(distances[dungeon.exit],
                                 max(distances[room.center] for room in dungeon.rooms))
                self.assertTrue(all(not a.overlaps(b)
                                    for a, b in itertools.combinations(dungeon.rooms, 2)))
                placements = [tile for _, tile in dungeon.items + dungeon.enemies]
                self.assertEqual(len(set(placements)), len(placements))
                self.assertTrue(set(placements) <= dungeon.floor - {dungeon.start, dungeon.exit})
                self.assertTrue(set(dungeon.torches) <= dungeon.floor)
                self.assertTrue(all(0 < x < dungeon.width - 1 and 0 < y < dungeon.height - 1
                                    for x, y in dungeon.floor))

    def test_seed_and_level_are_reproducible(self):
        self.assertEqual(generate("GENESIS", 3), generate("GENESIS", 3))
        self.assertNotEqual(generate("GENESIS").floor, generate("GENESIS", 2).floor)
        self.assertNotEqual(generate("GENESIS").floor, generate("ANOTHER").floor)
