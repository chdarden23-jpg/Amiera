import unittest

from main import health


class FoundationTests(unittest.TestCase):
    def test_health_identifies_foundation(self):
        self.assertEqual(health(), {"status": "ok", "mode": "foundation"})


if __name__ == "__main__":
    unittest.main()
