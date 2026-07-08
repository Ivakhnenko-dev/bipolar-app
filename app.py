import csv
import io
import os
from datetime import datetime, date
from collections import defaultdict
from flask import Flask, render_template, request, redirect, url_for, Response, flash
from flask_login import (
    LoginManager, login_user, logout_user, login_required, current_user
)
from models import db, User, MoodEntry, Symptom
from symptoms_db import seed_symptoms, CATEGORY_LABELS

app = Flask(__name__)

# Use DATABASE_URL (Postgres, e.g. from Supabase/Neon) if set, otherwise local SQLite.
# Render/Heroku-style URLs sometimes use "postgres://" — SQLAlchemy needs "postgresql://".
database_url = os.environ.get("DATABASE_URL", "sqlite:///mood_tracker.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
# In production, set SECRET_KEY via an environment variable — never commit a real one.
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-insecure-key-change-me")

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Пожалуйста, войдите, чтобы увидеть свои записи."


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


with app.app_context():
    db.create_all()
    seed_symptoms(db.session, Symptom)


def get_symptoms_by_category():
    """Return symptoms grouped by category, in a stable display order."""
    all_symptoms = Symptom.query.order_by(Symptom.category, Symptom.name).all()
    grouped = defaultdict(list)
    for s in all_symptoms:
        grouped[s.category].append(s)
    return [(cat, CATEGORY_LABELS.get(cat, cat), grouped[cat]) for cat in CATEGORY_LABELS if cat in grouped]


# ---------- Auth ----------

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not email or not password:
            flash("Заполните email и пароль.")
            return redirect(url_for("register"))
        if password != confirm:
            flash("Пароли не совпадают.")
            return redirect(url_for("register"))
        if len(password) < 8:
            flash("Пароль должен быть не короче 8 символов.")
            return redirect(url_for("register"))
        if User.query.filter_by(email=email).first():
            flash("Пользователь с таким email уже зарегистрирован.")
            return redirect(url_for("register"))

        user = User(email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        return redirect(url_for("index"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user is None or not user.check_password(password):
            flash("Неверный email или пароль.")
            return redirect(url_for("login"))
        login_user(user)
        return redirect(url_for("index"))

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# ---------- Main app (all routes below require login) ----------

@app.route("/", methods=["GET"])
@login_required
def index():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    query = MoodEntry.query.filter_by(user_id=current_user.id)
    if start_date:
        query = query.filter(MoodEntry.entry_date >= datetime.strptime(start_date, "%Y-%m-%d").date())
    if end_date:
        query = query.filter(MoodEntry.entry_date <= datetime.strptime(end_date, "%Y-%m-%d").date())

    limit = None if (start_date or end_date) else 30
    query = query.order_by(MoodEntry.entry_date.desc())
    entries = query.limit(limit).all() if limit else query.all()

    today_str = date.today().isoformat()
    logged_today = MoodEntry.query.filter_by(user_id=current_user.id, entry_date=date.today()).first() is not None

    return render_template(
        "index.html",
        entries=entries,
        symptom_groups=get_symptoms_by_category(),
        today=today_str,
        start_date=start_date or "",
        end_date=end_date or "",
        logged_today=logged_today,
    )


@app.route("/entry", methods=["POST"])
@login_required
def add_entry():
    entry_date_str = request.form.get("entry_date") or date.today().isoformat()
    mood_score = int(request.form.get("mood_score", 5))
    energy_score = int(request.form.get("energy_score", 5))
    sleep_hours = request.form.get("sleep_hours")
    sleep_hours = float(sleep_hours) if sleep_hours else None
    symptom_ids = [int(i) for i in request.form.getlist("symptom_ids")]
    note = request.form.get("note", "").strip()

    entry = MoodEntry(
        user_id=current_user.id,
        entry_date=datetime.strptime(entry_date_str, "%Y-%m-%d").date(),
        mood_score=mood_score,
        energy_score=energy_score,
        sleep_hours=sleep_hours,
        note=note,
    )
    if symptom_ids:
        entry.symptom_list = Symptom.query.filter(Symptom.id.in_(symptom_ids)).all()
    db.session.add(entry)
    db.session.commit()
    return redirect(url_for("index"))


@app.route("/entry/<int:entry_id>/delete", methods=["POST"])
@login_required
def delete_entry(entry_id):
    entry = MoodEntry.query.filter_by(id=entry_id, user_id=current_user.id).first_or_404()
    db.session.delete(entry)
    db.session.commit()
    return redirect(url_for("index"))


@app.route("/api/entries", methods=["GET"])
@login_required
def api_entries():
    entries = MoodEntry.query.filter_by(user_id=current_user.id).order_by(MoodEntry.entry_date.asc()).all()
    return {
        "entries": [e.to_dict() for e in entries]
    }


@app.route("/api/symptoms", methods=["GET"])
@login_required
def api_symptoms():
    symptoms = Symptom.query.order_by(Symptom.category, Symptom.name).all()
    return {"symptoms": [s.to_dict() for s in symptoms]}


@app.route("/api/symptom-frequency", methods=["GET"])
@login_required
def api_symptom_frequency():
    """
    Count how often each category appeared across logged entries for the
    current user. Descriptive only — not a diagnostic score. Includes all
    categories (zero-filled) so the radar chart always has a full set of axes.
    """
    entries = MoodEntry.query.filter_by(user_id=current_user.id).all()
    counts = {cat: 0 for cat in CATEGORY_LABELS}
    for e in entries:
        for s in e.symptom_list:
            counts[s.category] = counts.get(s.category, 0) + 1
    return {
        "labels": [CATEGORY_LABELS[cat] for cat in CATEGORY_LABELS],
        "counts": [counts[cat] for cat in CATEGORY_LABELS],
    }


@app.route("/export/csv", methods=["GET"])
@login_required
def export_csv():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    query = MoodEntry.query.filter_by(user_id=current_user.id)
    if start_date:
        query = query.filter(MoodEntry.entry_date >= datetime.strptime(start_date, "%Y-%m-%d").date())
    if end_date:
        query = query.filter(MoodEntry.entry_date <= datetime.strptime(end_date, "%Y-%m-%d").date())
    entries = query.order_by(MoodEntry.entry_date.asc()).all()

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["date", "mood_score", "energy_score", "sleep_hours", "symptoms", "note"])
    for e in entries:
        writer.writerow([
            e.entry_date.isoformat(),
            e.mood_score,
            e.energy_score,
            e.sleep_hours if e.sleep_hours is not None else "",
            "; ".join(s.name for s in e.symptom_list),
            (e.note or "").replace("\n", " "),
        ])

    filename = f"mood_tracker_export_{date.today().isoformat()}.csv"
    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
