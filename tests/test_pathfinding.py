import unittest

from pathfinding import find_path, flood, line_clear


class PathTests(unittest.TestCase):
    def test_shortest_path_around_wall(self):
        floor = {(0, 0), (1, 0), (2, 0), (2, 1), (0, 1), (0, 2), (1, 2), (2, 2), (5, 5)}
        path = find_path(floor, (0, 0), (2, 1))
        self.assertEqual(path, [(1, 0), (2, 0), (2, 1)])
        self.assertEqual(flood(floor, (0, 0))[1][(2, 1)], 3)

    def test_unreachable_invalid_and_same_tile(self):
        self.assertEqual(find_path({(0, 0), (2, 0)}, (0, 0), (2, 0)), [])
        self.assertEqual(find_path({(0, 0)}, (1, 0), (0, 0)), [])
        self.assertEqual(find_path({(0, 0)}, (0, 0), (0, 0)), [])

    def test_visibility_does_not_cross_wall_or_closed_corner(self):
        self.assertFalse(line_clear({(0, 0), (2, 0)}, (0, 0), (2, 0)))
        self.assertFalse(line_clear({(0, 0), (1, 1)}, (0, 0), (1, 1)))
        self.assertTrue(line_clear({(0, 0), (0, 1), (1, 1)}, (0, 0), (1, 1)))
