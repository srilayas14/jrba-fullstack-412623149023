
import os
import re
import sqlite3
from datetime import datetime
from functools import wraps

import pricing

from flask import Flask, jsonify, request, g, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
APP_ENV = os.environ.get("APP_ENV", "development")

DATABASE_PATH = os.environ.get(
    "DATABASE_PATH",
    os.path.join(BASE_DIR, "arena.db")
)

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "dev-only-secret"
)

if APP_ENV == "production" and app.config["SECRET_KEY"] == "dev-only-secret":
    raise RuntimeError("Set a secure SECRET_KEY in production")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = APP_ENV == "production"


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        user_id = session.get("user_id")

        if not user_id:
            return jsonify({"error": "Login required"}), 401

        user = get_db().execute(
            "SELECT id, name, email, role FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if user is None:
            session.clear()
            return jsonify({"error": "Login required"}), 401

        g.current_user = dict(user)
        return func(*args, **kwargs)

    return wrapper


def staff_required(func):
    @wraps(func)
    @login_required
    def wrapper(*args, **kwargs):
        if g.current_user["role"] != "staff":
            return jsonify({"error": "Staff only"}), 403
        return func(*args, **kwargs)

    return wrapper


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "env": APP_ENV})


@app.route("/api/courts", methods=["GET"])
def get_courts():
    db = get_db()
    sport = request.args.get("sport")

    if sport:
        courts = db.execute(
            """SELECT id, name, sport, price_per_hour
               FROM courts
               WHERE is_active = 1 AND LOWER(sport) = LOWER(?)
               ORDER BY id""",
            (sport,)
        ).fetchall()
    else:
        courts = db.execute(
            """SELECT id, name, sport, price_per_hour
               FROM courts
               WHERE is_active = 1
               ORDER BY id"""
        ).fetchall()

    result = [dict(row) for row in courts]
    return jsonify({"count": len(result), "courts": result})


@app.route("/api/courts/<int:court_id>", methods=["GET"])
def get_court(court_id):
    court = get_db().execute(
        """SELECT id, name, sport, price_per_hour
           FROM courts WHERE id = ? AND is_active = 1""",
        (court_id,)
    ).fetchone()

    if court is None:
        return jsonify({"error": "Court not found"}), 404

    return jsonify(dict(court))


@app.route("/api/quote", methods=["GET"])
def get_quote():
    court_id = request.args.get("court_id", type=int)
    play_date = request.args.get("date")
    start_hour = request.args.get("start_hour", type=int)
    hours = request.args.get("hours", type=int)

    if None in (court_id, start_hour, hours) or not play_date:
        return jsonify({"error": "Validation failed"}), 400

    try:
        parsed = datetime.strptime(play_date, "%Y-%m-%d")
        if parsed.strftime("%Y-%m-%d") != play_date:
            raise ValueError()
    except ValueError:
        return jsonify({"error": "Invalid date"}), 400

    db = get_db()

    court = db.execute(
        """SELECT id, price_per_hour FROM courts
           WHERE id = ? AND is_active = 1""",
        (court_id,)
    ).fetchone()

    if court is None:
        return jsonify({"error": "Court not found"}), 404

    slot_error = pricing.check_slot(start_hour, hours)

    if slot_error:
        return jsonify({"error": slot_error}), 400

    result = pricing.quote(
        court["price_per_hour"],
        play_date,
        start_hour,
        hours
    )

    return jsonify({
        "court_id": court_id,
        "date": play_date,
        "start_hour": start_hour,
        "hours": hours,
        "lines": result["lines"],
        "subtotal": result["subtotal"],
        "gst": result["gst"],
        "total": result["total"]
    })


@app.route("/api/courts/<int:court_id>/slots", methods=["GET"])
def get_slots(court_id):
    db = get_db()

    court = db.execute(
        "SELECT id FROM courts WHERE id = ? AND is_active = 1",
        (court_id,)
    ).fetchone()

    if court is None:
        return jsonify({"error": "Court not found"}), 404

    play_date = request.args.get("date")

    if not play_date:
        return jsonify({"error": "Date is required"}), 400

    try:
        parsed = datetime.strptime(play_date, "%Y-%m-%d")
        if parsed.strftime("%Y-%m-%d") != play_date:
            raise ValueError()
    except ValueError:
        return jsonify({"error": "Invalid date"}), 400

    bookings = db.execute(
        """SELECT start_hour, hours FROM bookings
           WHERE court_id = ? AND play_date = ?
           AND status = 'booked'""",
        (court_id, play_date)
    ).fetchall()

    slots = []

    for hour in range(6, 22):
        available = True

        for booking in bookings:
            start = booking["start_hour"]
            end = start + booking["hours"]

            if start < hour + 1 and end > hour:
                available = False
                break

        slots.append({"hour": hour, "available": available})

    return jsonify({
        "court_id": court_id,
        "date": play_date,
        "slots": slots
    })


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    errors = {}

    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 60:
        errors["name"] = "Name must be 2 to 60 characters"

    if not isinstance(email, str) or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()
    ):
        errors["email"] = "Enter a valid email"

    if (
        not isinstance(password, str)
        or len(password) < 8
        or not re.search(r"[A-Za-z]", password)
        or not re.search(r"\d", password)
    ):
        errors["password"] = (
            "Password must be at least 8 characters and contain a letter and a number"
        )

    if errors:
        return jsonify({"error": "Validation failed", "details": errors}), 400

    email = email.strip().lower()
    db = get_db()

    existing = db.execute(
        "SELECT id FROM users WHERE email = ?",
        (email,)
    ).fetchone()

    if existing:
        return jsonify({"error": "Email already registered"}), 409

    password_hash = generate_password_hash(password)

    cursor = db.execute(
        """INSERT INTO users (name, email, password_hash, role)
           VALUES (?, ?, ?, 'customer')""",
        (name.strip(), email, password_hash)
    )
    db.commit()

    session.clear()
    session["user_id"] = cursor.lastrowid

    return jsonify({
        "message": "Registration successful",
        "user": {
            "id": cursor.lastrowid,
            "name": name.strip(),
            "email": email,
            "role": "customer"
        }
    }), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({"error": "Invalid email or password"}), 401

    email = email.strip().lower()
    db = get_db()

    user = db.execute(
        """SELECT id, name, email, password_hash, role
           FROM users WHERE email = ?""",
        (email,)
    ).fetchone()

    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    session.clear()
    session["user_id"] = user["id"]

    return jsonify({
        "message": "Login successful",
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"]
        }
    })


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully"})


@app.route("/api/auth/me", methods=["GET"])
@login_required
def current_user():
    return jsonify({"user": g.current_user})


@app.route("/api/bookings", methods=["POST"])
@login_required
def create_booking():
    data = request.get_json(silent=True) or {}

    court_id = data.get("court_id")
    play_date = data.get("play_date") or data.get("date")
    start_hour = data.get("start_hour")
    hours = data.get("hours")

    if not all(
        type(value) is int
        for value in (court_id, start_hour, hours)
    ):
        return jsonify({"error": "Invalid booking details"}), 400

    try:
        parsed = datetime.strptime(play_date, "%Y-%m-%d")
        if parsed.strftime("%Y-%m-%d") != play_date:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid date"}), 400

    if start_hour < 6 or start_hour > 21 or hours < 1 or hours > 3:
        return jsonify({"error": "Invalid time or duration"}), 400

    if start_hour + hours > 22:
        return jsonify({"error": "Booking must end by 10 PM"}), 400

    db = get_db()

    court = db.execute(
        """SELECT id, price_per_hour FROM courts
           WHERE id = ? AND is_active = 1""",
        (court_id,)
    ).fetchone()

    if court is None:
        return jsonify({"error": "Court not found"}), 404

    slot_error = pricing.check_slot(start_hour, hours)

    if slot_error:
        return jsonify({"error": slot_error}), 400

    existing = db.execute(
        """SELECT id FROM bookings
           WHERE court_id = ? AND play_date = ?
           AND status = 'booked'
           AND start_hour < ? AND start_hour + hours > ?""",
        (court_id, play_date, start_hour + hours, start_hour)
    ).fetchone()

    if existing:
        return jsonify({"error": "Time slot is already booked"}), 409

    amount = pricing.quote(
        court["price_per_hour"], play_date, start_hour, hours
    )["total"]

    cursor = db.execute(
        """INSERT INTO bookings
           (user_id, court_id, play_date, start_hour, hours, amount, status)
           VALUES (?, ?, ?, ?, ?, ?, 'booked')""",
        (
            g.current_user["id"],
            court_id,
            play_date,
            start_hour,
            hours,
            amount
        )
    )
    db.commit()

    return jsonify({
        "message": "Booking successful",
        "booking_id": cursor.lastrowid,
        "amount": amount
    }), 201


@app.route("/api/bookings/mine", methods=["GET"])
@login_required
def my_bookings():
    db = get_db()

    bookings = db.execute(
        """SELECT b.id, c.name AS court_name, b.play_date,
                  b.start_hour, b.hours, b.amount, b.status
           FROM bookings b
           JOIN courts c ON c.id = b.court_id
           WHERE b.user_id = ?
           ORDER BY b.play_date, b.start_hour""",
        (g.current_user["id"],)
    ).fetchall()

    return jsonify({
        "count": len(bookings),
        "bookings": [dict(row) for row in bookings]
    })


@app.route("/api/bookings/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    db = get_db()

    booking = db.execute(
        "SELECT id, user_id, status FROM bookings WHERE id = ?",
        (booking_id,)
    ).fetchone()

    if booking is None:
        return jsonify({"error": "Booking not found"}), 404

    is_staff = g.current_user["role"] == "staff"
    is_owner = booking["user_id"] == g.current_user["id"]

    if not is_staff and not is_owner:
        return jsonify({"error": "You cannot cancel this booking"}), 403

    if booking["status"] != "booked":
        return jsonify({"error": "Booking is already cancelled"}), 409

    db.execute(
        "UPDATE bookings SET status = 'cancelled' WHERE id = ?",
        (booking_id,)
    )
    db.commit()

    return jsonify({"message": "Booking cancelled successfully"})


@app.route("/api/admin/bookings", methods=["GET"])
@staff_required
def admin_bookings():
    db = get_db()
    play_date = request.args.get("date")

    if play_date:
        try:
            parsed = datetime.strptime(play_date, "%Y-%m-%d")
            if parsed.strftime("%Y-%m-%d") != play_date:
                raise ValueError()
        except ValueError:
            return jsonify({"error": "Invalid date"}), 400

        rows = db.execute(
            """SELECT b.*, u.name AS user_name, c.name AS court_name
               FROM bookings b
               JOIN users u ON u.id = b.user_id
               JOIN courts c ON c.id = b.court_id
               WHERE b.play_date = ?
               ORDER BY b.play_date, b.start_hour""",
            (play_date,)
        ).fetchall()
    else:
        rows = db.execute(
            """SELECT b.*, u.name AS user_name, c.name AS court_name
               FROM bookings b
               JOIN users u ON u.id = b.user_id
               JOIN courts c ON c.id = b.court_id
               ORDER BY b.play_date, b.start_hour"""
        ).fetchall()

    return jsonify({
        "count": len(rows),
        "bookings": [dict(row) for row in rows]
    })


@app.route("/", methods=["GET"])
def home():
    return send_from_directory(
        os.path.join(BASE_DIR, "static"),
        "index.html"
    )


if __name__ == "__main__":
    app.run(debug=(APP_ENV == "development"))
