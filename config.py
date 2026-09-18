"""Configuration settings for BusBoard WhatsApp bot."""

import os
from dotenv import load_dotenv

load_dotenv()

# Database Configuration (Neon DB / PostgreSQL URL or None for local SQLite)
DATABASE_URL = os.getenv("DATABASE_URL")

# WhatsApp API credentials
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN", "EAAOQebSat24BSth2XvRfMuqc4OgfZBVhO8QWRjEG970kBQkgfUdvJOQK6tuLQFqoG9qJcDTSVCtdxIY5gCpITn8XwCDUlXZC23Iv14KcOZB6cgholNKDpRCu6q1lweUjHAivKyyLWBm2piOCbUaRABhWyO3oDZBmEv5pOfOZA3YzmD9FNO8c3ZBIJTZByGDRVFaCwZDZD")  # noqa: E501
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID", "1160009320527557")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "busboard_verify_token")
ORS_API_KEY = os.getenv("ORS_API_KEY", "eyJvcmciOiI1YjNjZTM1OTc4NTExMTAwMDFjZjYyNDgiLCJpZCI6Ijg1NDZjOTA2YzI2MjRmOTM4ZTQ2MjIwZTUzMDFiZDk1IiwiaCI6Im11cm11cjY0In0=")

# Admin Dashboard Auth
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "busboard_admin_secret_123")