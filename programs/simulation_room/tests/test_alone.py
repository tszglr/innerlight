import unittest
import simulation_room  # noqa: F401  (adds the foundation folders to the path)


class Alone(unittest.TestCase):
    def test_self_check(self):
        from simulation_room.__main__ import self_check
        self.assertTrue(self_check())


if __name__ == "__main__":
    unittest.main()
