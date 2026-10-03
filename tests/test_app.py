"""Integration tests for BusBoard Flask endpoints and webhooks."""

import unittest
import base64
import json
from unittest.mock import patch
from src.busboard import create_app
import src.busboard.config as config


class TestAppEndpoints(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

        # Auth header for admin routes
        creds = f"{config.ADMIN_USERNAME}:{config.ADMIN_PASSWORD}"
        b64 = base64.b64encode(creds.encode("utf-8")).decode("utf-8")
        self.auth_headers = {"Authorization": f"Basic {b64}"}

    def test_landing_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"BusBoard", response.data)
        self.assertIn(b"Lagos BRT", response.data)

    def test_static_routes_backward_compatible(self):
        css = self.client.get("/style.css")
        self.assertEqual(css.status_code, 200)

        dash_css = self.client.get("/dashboard.css")
        self.assertEqual(dash_css.status_code, 200)

        js = self.client.get("/main.js")
        self.assertEqual(js.status_code, 200)

    def test_privacy_page(self):
        response = self.client.get("/privacy")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Privacy Policy", response.data)

    def test_delete_data_page(self):
        response = self.client.get("/delete-data")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Data Deletion Instructions", response.data)

    def test_healthz_endpoint(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("status", data)
        self.assertIn(data["status"], ["healthy", "degraded"])
        self.assertIn("timestamp", data)
        self.assertIn("database", data)
        self.assertTrue(data["database"]["connected"])
        self.assertIsInstance(data["database"]["latency_ms"], (int, float))
        self.assertIn("meta_api", data)
        self.assertIn("openrouteservice", data)

    def test_webhook_get_verification_success(self):
        response = self.client.get(
            f"/webhook?hub.mode=subscribe&hub.verify_token={config.VERIFY_TOKEN}&hub.challenge=test_12345"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.decode("utf-8"), "test_12345")

    def test_webhook_get_verification_failure(self):
        response = self.client.get(
            "/webhook?hub.mode=subscribe&hub.verify_token=wrong_token&hub.challenge=test_12345"
        )
        self.assertEqual(response.status_code, 403)

    @patch("src.busboard.send_message")
    def test_webhook_post_message(self, mock_send):
        mock_send.return_value = {"status": "success"}
        payload = {
            "entry": [{
                "changes": [{
                    "value": {
                        "messages": [{
                            "from": "2348099999999",
                            "text": {"body": "help"}
                        }]
                    }
                }]
            }]
        }
        response = self.client.post("/webhook", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})
        mock_send.assert_called_once()

    def test_waitlist_post_json_success(self):
        payload = {
            "name": "Integration Tester",
            "contact": "2348011223344",
            "email": "tester@example.com",
            "source": "automated_test"
        }
        response = self.client.post("/waitlist", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"ok": True})

    def test_waitlist_post_missing_contact(self):
        payload = {"name": "No Contact"}
        response = self.client.post("/waitlist", json=payload)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["ok"])

    def test_dashboard_unauthorized(self):
        # Browser request without auth redirects to login page
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_api_unauthorized(self):
        # API request without auth returns 401
        response = self.client.get("/api/dashboard-data")
        self.assertEqual(response.status_code, 401)

    def test_login_page_get(self):
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin Sign In", response.data)

    def test_login_post_invalid(self):
        response = self.client.post("/login", data={"username": "admin", "password": "wrong_password"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Invalid username or password", response.data)

    def test_login_post_valid(self):
        response = self.client.post(
            "/login",
            data={"username": config.ADMIN_USERNAME, "password": config.ADMIN_PASSWORD, "next": "/dashboard"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/dashboard")

        # Verify session allows accessing protected dashboard without Basic Auth header
        dash_res = self.client.get("/dashboard")
        self.assertEqual(dash_res.status_code, 200)
        self.assertIn(b"Admin Dashboard", dash_res.data)

    def test_logout(self):
        # Log in first
        self.client.post(
            "/login",
            data={"username": config.ADMIN_USERNAME, "password": config.ADMIN_PASSWORD}
        )
        # Log out
        response = self.client.get("/logout")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

        # Attempting to access dashboard again redirects to login
        dash_res = self.client.get("/dashboard")
        self.assertEqual(dash_res.status_code, 302)
        self.assertIn("/login", dash_res.headers["Location"])

    def test_waitlist_delete_entry(self):
        from src.busboard.database import add_waitlist_entry, get_waitlist_entries
        # Add test entry
        add_waitlist_entry("Deletable User", "2348077777777", "delete_me@example.com", "test")
        entries = get_waitlist_entries()
        test_entry = next((e for e in entries if e[2] == "2348077777777"), None)
        self.assertIsNotNone(test_entry)
        entry_id = test_entry[0]

        # Delete entry via authenticated endpoint
        response = self.client.post(
            f"/waitlist/delete/{entry_id}",
            headers={**self.auth_headers, "Accept": "application/json"}
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["id"], entry_id)

    def test_dashboard_authorized(self):
        response = self.client.get("/dashboard", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Admin Dashboard", response.data)

    def test_waitlist_dashboard_authorized(self):
        response = self.client.get("/waitlist-dashboard", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Waitlist Dashboard", response.data)

    def test_waitlist_export_authorized(self):
        response = self.client.get("/waitlist-export", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/csv")
        self.assertIn(b"Name,Contact,Email,Source,Signed Up", response.data)

    def test_message_logs_dashboard_unauthorized(self):
        response = self.client.get("/messages")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_message_logs_dashboard_authorized(self):
        response = self.client.get("/messages", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"WhatsApp Message Requests", response.data)

    def test_api_message_logs_authorized(self):
        response = self.client.get("/api/message-logs", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("stats", data)
        self.assertIn("logs", data)
        self.assertIn("total_messages", data["stats"])

    @patch("src.busboard.send_message")
    def test_webhook_records_message_log(self, mock_send):
        from src.busboard.database import get_message_logs
        mock_send.return_value = {"messages": [{"id": "wamid.test.123"}]}

        test_sender = "2348099887766"
        payload = {
            "entry": [{
                "changes": [{
                    "value": {
                        "messages": [{
                            "from": test_sender,
                            "text": {"body": "fare ikeja cms"}
                        }]
                    }
                }]
            }]
        }
        response = self.client.post(
            "/webhook",
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)

        logs = get_message_logs(limit=10, search=test_sender)
        self.assertTrue(any(l[1] == test_sender and l[3] == "fare" for l in logs))

    def test_delete_message_log(self):
        from src.busboard.database import log_message_request
        log_id = log_message_request(
            sender="2348000000088",
            message_text="test delete",
            intent="unknown",
            reply_text="reply",
            status="success"
        )
        self.assertIsNotNone(log_id)

        response = self.client.post(
            f"/messages/delete/{log_id}",
            headers={**self.auth_headers, "Accept": "application/json"}
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["id"], log_id)

    def test_export_messages_csv(self):
        response = self.client.get("/messages/export", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "text/csv")
        self.assertIn(b"Inbound Message,Intent,Reply", response.data)

    def test_api_dashboard_data_authorized(self):
        response = self.client.get("/api/dashboard-data", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("stats", data)
        self.assertIn("reports", data)
        self.assertIn("unique_routes", data)

    def test_broadcast_page_unauthorized(self):
        response = self.client.get("/broadcast")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_broadcast_page_authorized(self):
        response = self.client.get("/broadcast", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Broadcast Announcements", response.data)
        self.assertIn(b"Active Users (24h Window)", response.data)

    def test_api_broadcast_stats(self):
        response = self.client.get("/api/broadcast-stats", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn("active_24h", data)
        self.assertIn("total_users", data)

    def test_api_broadcast_empty_message(self):
        response = self.client.post(
            "/api/broadcast",
            headers=self.auth_headers,
            json={"target": "custom", "custom_numbers": "2348011112222", "message": ""}
        )
        self.assertEqual(response.status_code, 400)
        data = response.get_json()
        self.assertFalse(data["ok"])

    @patch("src.busboard.bot.send_message")
    def test_api_broadcast_custom_dispatch(self, mock_send):
        mock_send.return_value = {"messages": [{"id": "wamid.broadcast.test"}]}
        response = self.client.post(
            "/api/broadcast",
            headers=self.auth_headers,
            json={
                "target": "custom",
                "custom_numbers": "2348011112222, 2348099998888",
                "message": "Traffic update test"
            }
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["results"]["total"], 2)
        self.assertEqual(data["results"]["success"], 2)
        self.assertEqual(mock_send.call_count, 2)


if __name__ == "__main__":
    unittest.main()
