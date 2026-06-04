# BusBoard

**BusBoard** is a crowdsourced BRT bus tracking application built for commuters in Lagos. By leveraging the WhatsApp Business API, users can report bus locations and request estimated arrival times directly from WhatsApp.

The project features a lightweight Flask backend, a modern landing page, and secure admin dashboards to monitor live routes and waitlist signups.

## Features

- **WhatsApp Bot Integration**: Users report when they board a bus and ask for wait times entirely through WhatsApp.
- **Real-time Routing**: Uses the OpenRouteService (ORS) API to calculate accurate travel times between stops.
- **Modern Landing Page**: A responsive, beautifully designed landing page to onboard users and collect waitlist signups.
- **Admin Dashboards**:
  - `/dashboard`: Real-time view of all bus reports across routes with auto-refresh.
  - `/waitlist-dashboard`: Tracks new signups from the landing page.
- **Secure Access**: Dashboards are protected by HTTP Basic Authentication.
- **Lightweight Backend**: Built on Flask with a simple SQLite database (easily swappable to Supabase for production).

## Tech Stack

- **Backend:** Python, Flask
- **Frontend:** HTML5, Vanilla CSS (CSS Variables), Vanilla JavaScript
- **Database:** SQLite (`database.py`)
- **APIs:** WhatsApp Business API, OpenRouteService API

## Project Structure

```text
BusBoard/
├── app.py           # Main Flask application and routing
├── bot.py           # WhatsApp bot message parsing and handling logic
├── database.py      # SQLite database schema and queries
├── config.py        # Environment variables and secrets (Not committed)
├── index.html       # Landing page HTML
├── style.css        # Landing page styles
├── main.js          # Landing page interactivity (Smooth scroll, FAQ, Form submission)
└── dashboard.css    # Shared styles for the admin/waitlist dashboards
```

## Prerequisites

- Python 3.8+
- A WhatsApp Business API account
- An OpenRouteService API key

## Setup Instructions

1. **Clone the repository**
   ```bash
   git clone https://github.com/x15o3i/BusBoard.git
   cd BusBoard
   ```

2. **Install dependencies**
   ```bash
   pip install flask requests
   ```
   *(If you switch back to Supabase, install `supabase` as well).*

3. **Configure the environment**
   Create a `config.py` file in the root directory with the following variables:
   ```python
   # WhatsApp API credentials
   ACCESS_TOKEN = "your_whatsapp_access_token"
   PHONE_NUMBER_ID = "your_whatsapp_phone_number_id"
   VERIFY_TOKEN = "your_custom_webhook_verify_token"
   
   # OpenRouteService
   ORS_API_KEY = "your_ors_api_key"
   
   # Admin Dashboard Auth
   ADMIN_USERNAME = "admin"
   ADMIN_PASSWORD = "your_secure_password"
   ```

4. **Run the Flask server**
   ```bash
   python app.py
   ```
   The server will start on `http://127.0.0.1:5000`.

5. **Expose the Webhook (Local Development)**
   Use ngrok to expose your local server to the internet so WhatsApp can reach your webhook:
   ```bash
   ngrok http 5000
   ```
   *Set your WhatsApp webhook URL to `https://<your-ngrok-domain>/webhook`.*

## Deployment Note

If deploying to a cloud provider with an ephemeral or read-only filesystem (like Vercel, Heroku, or Render's free tier), the default SQLite `busboard.db` will not persist data. You will need to switch the `database.py` implementation to a cloud database (like Supabase or PostgreSQL) for live production use.

## License

Copyright 2026 BusBoard. Built in Lagos, Built for Lagos.
