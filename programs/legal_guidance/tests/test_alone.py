import unittest


class Alone(unittest.TestCase):
    def test_self_check(self):
        from legal_guidance.__main__ import self_check
        self.assertTrue(self_check())


if __name__ == "__main__":
    unittest.main()
