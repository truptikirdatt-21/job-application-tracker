"""Job Application Tracker: a Flask REST API with an SQLite database."""
import os
import secrets
import sqlite3
import uuid
from datetime import date
from pathlib import Path

from flask import Flask, g, jsonify, render_template, request, session

BASE_DIR = Path(__file__).resolve().parent
STATUSES = ("Applied", "Assessment", "Interview", "Offer", "Rejected")
LIMITS = {"company": 100, "role": 100, "notes": 500}

SCHEMA = """
CREATE TABLE IF NOT EXISTS applications (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    owner      TEXT NOT NULL,
    company    TEXT NOT NULL,
    role       TEXT NOT NULL,
    status     TEXT NOT NULL,
    applied_on TEXT NOT NULL,
    notes      TEXT NOT NULL DEFAULT ''
)
"""


def load_secret_key():
    """Use the SECRET_KEY variable, or create a key once and keep it in a file."""
    if os.environ.get("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    key_file = BASE_DIR / ".secret_key"
    if not key_file.exists():
        key_file.write_text(secrets.token_hex(32))
    return key_file.read_text().strip()


def create_app(database=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=load_secret_key(),
        DATABASE=str(database or BASE_DIR / "tracker.db"),
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 365,
    )

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DATABASE"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_error):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    with sqlite3.connect(app.config["DATABASE"]) as db:
        db.execute(SCHEMA)
    db.close()

    def owner_id():
        """Give each browser a random ID so visitors only see their own data."""
        if "owner" not in session:
            session["owner"] = uuid.uuid4().hex
            session.permanent = True
        return session["owner"]

    def error(message, code=400):
        return jsonify(error=message), code

    def validate(data):
        """Return (clean_data, None) if valid, otherwise (None, message)."""
        if not isinstance(data, dict):
            return None, "Send a JSON object."
        clean = {}
        for field in ("company", "role", "status", "applied_on", "notes"):
            value = data.get(field, "")
            if not isinstance(value, str):
                return None, f"{field} must be text."
            clean[field] = value.strip()
        if not clean["company"] or not clean["role"]:
            return None, "Company and role are required."
        for field, limit in LIMITS.items():
            if len(clean[field]) > limit:
                return None, f"{field} must be at most {limit} characters."
        if clean["status"] not in STATUSES:
            return None, "Invalid status."
        try:
            clean["applied_on"] = date.fromisoformat(clean["applied_on"]).isoformat()
        except ValueError:
            return None, "Enter a valid date (YYYY-MM-DD)."
        return clean, None

    def find(app_id):
        return get_db().execute(
            "SELECT id, company, role, status, applied_on, notes "
            "FROM applications WHERE id = ? AND owner = ?",
            (app_id, owner_id()),
        ).fetchone()

    @app.get("/")
    def index():
        owner_id()
        return render_template("index.html", statuses=STATUSES)

    @app.get("/api/applications")
    def list_applications():
        sql = ("SELECT id, company, role, status, applied_on, notes "
               "FROM applications WHERE owner = ?")
        params = [owner_id()]
        status = request.args.get("status", "")
        if status:
            sql += " AND status = ?"
            params.append(status)
        search = request.args.get("q", "").strip()
        if search:
            sql += " AND (company LIKE ? OR role LIKE ?)"
            params += [f"%{search}%"] * 2
        sql += " ORDER BY applied_on DESC, id DESC"
        rows = get_db().execute(sql, params).fetchall()
        return jsonify([dict(row) for row in rows])

    @app.get("/api/stats")
    def stats():
        counts = {status: 0 for status in STATUSES}
        rows = get_db().execute(
            "SELECT status, COUNT(*) AS total FROM applications "
            "WHERE owner = ? GROUP BY status",
            (owner_id(),),
        )
        for row in rows:
            counts[row["status"]] = row["total"]
        return jsonify(total=sum(counts.values()), by_status=counts)

    @app.post("/api/applications")
    def create_application():
        data, message = validate(request.get_json(silent=True))
        if message:
            return error(message)
        db = get_db()
        cursor = db.execute(
            "INSERT INTO applications (owner, company, role, status, applied_on, notes) "
            "VALUES (:owner, :company, :role, :status, :applied_on, :notes)",
            {**data, "owner": owner_id()},
        )
        db.commit()
        return jsonify(dict(find(cursor.lastrowid))), 201

    @app.put("/api/applications/<int:app_id>")
    def update_application(app_id):
        if find(app_id) is None:
            return error("Application not found.", 404)
        data, message = validate(request.get_json(silent=True))
        if message:
            return error(message)
        db = get_db()
        db.execute(
            "UPDATE applications SET company = :company, role = :role, "
            "status = :status, applied_on = :applied_on, notes = :notes "
            "WHERE id = :id AND owner = :owner",
            {**data, "id": app_id, "owner": owner_id()},
        )
        db.commit()
        return jsonify(dict(find(app_id)))

    @app.delete("/api/applications/<int:app_id>")
    def delete_application(app_id):
        if find(app_id) is None:
            return error("Application not found.", 404)
        db = get_db()
        db.execute("DELETE FROM applications WHERE id = ? AND owner = ?",
                   (app_id, owner_id()))
        db.commit()
        return "", 204

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
