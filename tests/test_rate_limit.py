"""Unit tests for endpoint rate limiting and brute-force protection."""

import unittest
from unittest.mock import patch
from src.busboard import create_app, config


class TestRateLimiting(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.app.config["RATELIMIT_ENABLED"] = True
        self.client = self.app.test_client()

    def test_login_post_rate_limiting(self):
        # Max 5 attempts per minute per IP on POST /login
        for i in range(5):
            res = self.client.post("/login", data={"username": "fake", "password": "bad"})
            self.assertEqual(res.status_code, 200)
        
        # 6th attempt exceeds rate limit
        blocked = self.client.post("/login", data={"username": "fake", "password": "bad"})
        self.assertEqual(blocked.status_code, 429)
        self.assertIn(b"Too many attempts", blocked.data)

    def test_waitlist_post_rate_limiting(self):
        # Max 10 submissions per hour per IP on POST /waitlist
        for i in range(10):
            res = self.client.post("/waitlist", json={"name": f"Commuter {i}", "contact": f"23480000000{i}"})
            self.assertEqual(res.status_code, 200)
            self.assertTrue(res.get_json()["ok"])

        # 11th attempt exceeds rate limit
        blocked = self.client.post("/waitlist", json={"name": "Over Limit", "contact": "2348000000099"})
        self.assertEqual(blocked.status_code, 429)
        data = blocked.get_json()
        self.assertFalse(data["ok"])
        self.assertEqual(data["error"], "Rate limit exceeded")

    @patch("src.busboard.send_message")
    def test_webhook_exempt_from_rate_limiting(self, mock_send):
        mock_send.return_value = {"status": "success"}
        # /webhook must remain unthrottled even after 15 rapid incoming webhooks
        for i in range(15):
            payload = {
                "entry": [{
                    "changes": [{
                        "value": {
                            "messages": [{
                                "from": f"23480000000{i}",
                                "text": {"body": "help"}
                            }]
                        }
                    }]
                }]
            }
            res = self.client.post("/webhook", json=payload)
            self.assertEqual(res.status_code, 200)
