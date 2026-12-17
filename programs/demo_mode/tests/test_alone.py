"""Demonstration mode works by itself, and a real visitor never sees samples."""
import os
import tempfile
import unittest

os.environ.setdefault("ADMIN_KEY", "alone-test-key")
import demo_mode  # noqa: E402


class Alone(unittest.TestCase):
    def test_self_check(self):
        from demo_mode.__main__ import self_check
        self.assertTrue(self_check())

    def test_no_file_means_no_samples(self):
        self.assertEqual(demo_mode.sample_roles_from_file(os.path.join(tempfile.mkdtemp(), "none.db")),
                         {"clinical": [], "legal": []})

    def test_token_changes_with_the_key(self):
        a = demo_mode.demo_token()
        os.environ["ADMIN_KEY"] = "another"
        try:
            self.assertNotEqual(a, demo_mode.demo_token())
        finally:
            os.environ["ADMIN_KEY"] = "alone-test-key"


if __name__ == "__main__":
    unittest.main()
