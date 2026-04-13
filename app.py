import os
from flask import Flask, render_template, request, abort
from dotenv import load_dotenv
import psycopg2
import psycopg2.extras

load_dotenv()

app = Flask(__name__)

DB_CONFIG = {
    "dbname": os.getenv("DB_NAME", "flights"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
}


def get_db():
    return psycopg2.connect(**DB_CONFIG)


@app.route("/db-status")
def db_status():
    try:
        conn = get_db()
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT
                    current_database()              AS dbname,
                    current_user                    AS "user",
                    version()                       AS pg_version,
                    inet_server_port()              AS port,
                    pg_postmaster_start_time()      AS server_started
            """)
            info = cur.fetchone()
        conn.close()
        return {"status": "connected", **dict(info)}
    except Exception as e:
        return {"status": "error", "message": str(e)}, 500


@app.route("/", methods=["GET", "POST"])
def index():
    airports = []
    flights = []
    search_params = {}
    error = None

    conn = get_db()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT airport_code, name, city FROM Airport ORDER BY airport_code")
            airports = cur.fetchall()

        if request.method == "POST":
            origin = request.form.get("origin", "").strip().upper()
            dest = request.form.get("dest", "").strip().upper()
            date_from = request.form.get("date_from", "").strip()
            date_to = request.form.get("date_to", "").strip()

            search_params = {
                "origin": origin,
                "dest": dest,
                "date_from": date_from,
                "date_to": date_to,
            }

            if not all([origin, dest, date_from, date_to]):
                error = "All fields are required."
            elif date_from > date_to:
                error = "Start date must be on or before end date."
            else:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                    cur.execute(
                        """
                        SELECT
                            f.flight_number,
                            f.departure_date,
                            fs.airline_name,
                            fs.origin_code,
                            fs.dest_code,
                            fs.departure_time,
                            fs.duration
                        FROM Flight f
                        JOIN FlightService fs ON f.flight_number = fs.flight_number
                        WHERE fs.origin_code = %s
                          AND fs.dest_code   = %s
                          AND f.departure_date BETWEEN %s AND %s
                        ORDER BY f.departure_date, fs.departure_time
                        """,
                        (origin, dest, date_from, date_to),
                    )
                    flights = cur.fetchall()

    finally:
        conn.close()

    return render_template(
        "index.html",
        airports=airports,
        flights=flights,
        search_params=search_params,
        error=error,
    )


@app.route("/flight/<flight_number>/<departure_date>")
def flight_detail(flight_number, departure_date):
    conn = get_db()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT
                    f.flight_number,
                    f.departure_date,
                    f.plane_type,
                    fs.airline_name,
                    fs.origin_code,
                    fs.dest_code,
                    fs.departure_time,
                    fs.duration,
                    ac.capacity,
                    COUNT(b.pid) AS booked_seats,
                    ac.capacity - COUNT(b.pid) AS available_seats
                FROM Flight f
                JOIN FlightService fs ON f.flight_number = fs.flight_number
                JOIN Aircraft ac ON f.plane_type = ac.plane_type
                LEFT JOIN Booking b
                    ON b.flight_number = f.flight_number
                   AND b.departure_date = f.departure_date
                WHERE f.flight_number = %s
                  AND f.departure_date = %s
                GROUP BY
                    f.flight_number, f.departure_date, f.plane_type,
                    fs.airline_name, fs.origin_code, fs.dest_code,
                    fs.departure_time, fs.duration, ac.capacity
                """,
                (flight_number, departure_date),
            )
            flight = cur.fetchone()
    finally:
        conn.close()

    if flight is None:
        abort(404)

    return render_template("flight_detail.html", flight=flight)


if __name__ == "__main__":
    app.run(debug=True)
