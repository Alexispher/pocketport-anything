import unittest
from scripts.function_smoke import check


class GuestIntegrationTests(unittest.TestCase):
    def test_arm64_chained_guest_calls(self):
        check("arm64")

    def test_x86_64_chained_guest_calls(self):
        check("x86-64")
