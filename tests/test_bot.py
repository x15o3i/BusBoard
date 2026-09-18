"""Unit tests for WhatsApp bot parsing, routing, and calculations."""

import unittest
from unittest.mock import patch
from src.busboard.bot import (
    parse_message, resolve_route, suggest_stop, handle_fare,
    is_peak_hour, process_message, get_help, FARE_BASE, FARE_PER_STOP
)
from src.busboard.database import init_db, seed_routes, delete_user_data


class TestBotLogic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()
        seed_routes()

    def test_parse_message_valid(self):
        payload = {
            "entry": [{
                "changes": [{
                    "value": {
                        "messages": [{
                            "from": "2348012345678",
                            "text": {"body": "  Ojota CMS  "}
                        }]
                    }
                }]
            }]
        }
        sender, text = parse_message(payload)
        self.assertEqual(sender, "2348012345678")
        self.assertEqual(text, "ojota cms")

    def test_parse_message_invalid(self):
        sender, text = parse_message({})
        self.assertIsNone(sender)
        self.assertIsNone(text)

    def test_resolve_route_valid(self):
        route = resolve_route("Ojuelegba", "CMS")
        self.assertEqual(route, "CMS")

    def test_resolve_route_invalid(self):
        route = resolve_route("NonExistentStop1", "NonExistentStop2")
        self.assertIsNone(route)

    def test_suggest_stop_exact_substring(self):
        suggestions = suggest_stop("Ojot")
        self.assertIn("Ojota", suggestions)

    def test_suggest_stop_fuzzy(self):
        suggestions = suggest_stop("Ojuelegb")
        self.assertIn("Ojuelegba", suggestions)

    def test_handle_fare_insufficient_args(self):
        res = handle_fare(["fare"])
        self.assertIn("To check a fare send", res)

    def test_handle_fare_valid_route(self):
        # In PostgreSQL CMS route: Ojuelegba (index 4) to CMS (index 6) -> 2 stops travelled
        res = handle_fare(["fare", "ojuelegba", "cms"])
        self.assertIn("₦200", res)
        self.assertIn("Estimated fare", res)

    def test_handle_fare_unknown_stop(self):
        res = handle_fare(["fare", "mars", "jupiter"])
        self.assertTrue("don't recognise" in res)

    def test_is_peak_hour_boolean(self):
        result = is_peak_hour()
        self.assertIsInstance(result, bool)

    def test_process_message_help(self):
        user_id = "2348000000099"
        delete_user_data(user_id)
        try:
            # First message receives welcome & onboarding
            first_reply = process_message(user_id, "help")
            self.assertIn("Welcome to BusBoard", first_reply)
            # Subsequent message receives command reference
            second_reply = process_message(user_id, "help")
            self.assertIn("Commands:", second_reply)
        finally:
            delete_user_data(user_id)

    def test_process_message_routes(self):
        reply = process_message("2348000000002", "routes")
        self.assertIn("Available BusBoard Routes", reply)

    def test_process_message_delete_data(self):
        reply = process_message("2348000000003", "delete my data")
        self.assertTrue("Done!" in reply or "No data found" in reply)


if __name__ == "__main__":
    unittest.main()
