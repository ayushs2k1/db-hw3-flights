# Flights Search App

A Flask web app for searching flights stored in a PostgreSQL database.

## Setup

1. **Install dependencies**
   ```bash
   pip install flask psycopg2-binary python-dotenv
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials
   ```

3. **Run the app**
   ```bash
   python app.py
   ```
   The app will be available at `http://localhost:5000`.

## Routes

| Route | Description |
|-------|-------------|
| `/` | Search flights by origin, destination, and date range |
| `/flight/<number>/<date>` | Flight detail with seat availability |
| `/db-status` | Database connection health check |

## Database

Expects a PostgreSQL database named `flights` with the following tables: `Airport`, `Flight`, `FlightService`, `Aircraft`, `Booking`.
