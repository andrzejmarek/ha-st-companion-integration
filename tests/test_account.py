import unittest
from test_053 import module


class Account(unittest.TestCase):
    def test_legacy_and_active(self):
        ready = module("account").account_ready
        for status in ("reading", "ready", "ok"):
            self.assertTrue(ready({"status":status}))
            self.assertFalse(ready({"status":status, "sign_in_required":True}))

    def test_no_controls_or_readings_during_sign_in(self):
        ready = module("account").account_ready
        for status in ("login", "authorization", "signed_out"):
            self.assertFalse(ready({"status":status}))
