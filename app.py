from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for
from models import db, MoodEntry

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///mood_tracker.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

with app.app_context():
    db.create_all()

SYMPTOM_OPTIONS = [
    "insomnia",
    "hypersomnia",
    "racing_thoughts",
    "irritability",
    "anxiety",
    "low_energy",
    "high_energy",
    "impulsivity",
    "concentration_issues",
    "appetite_change",
]


@app.route("/", methods=["GET"])
def index():
    entries = MoodEntry.query.order_by(MoodEntry.entry_date.desc()).limit(30).all()
    return render_template(
        "index.html",
        entries=entries,
        symptom_options=SYMPTOM_OPTIONS,
        today=date.today().isoformat(),
    )


@app.route("/entry", methods=["POST"])
def add_entry():
    entry_date_str = request.form.get("entry_date") or date.today().isoformat()
    mood_score = int(request.form.get("mood_score", 5))
    energy_score = int(request.form.get("energy_score", 5))
    sleep_hours = request.form.get("sleep_hours")
    sleep_hours = float(sleep_hours) if sleep_hours else None
    symptoms = request.form.getlist("symptoms")
    note = request.form.get("note", "").strip()

    entry = MoodEntry(
        entry_date=datetime.strptime(entry_date_str, "%Y-%m-%d").date(),
        mood_score=mood_score,
        energy_score=energy_score,
        sleep_hours=sleep_hours,
        symptoms=",".join(symptoms),
        note=note,
    )
    db.session.add(entry)
    db.session.commit()
    return redirect(url_for("index"))


@app.route("/entry/<int:entry_id>/delete", methods=["POST"])
def delete_entry(entry_id):
    entry = MoodEntry.query.get_or_404(entry_id)
    db.session.delete(entry)
    db.session.commit()
    return redirect(url_for("index"))


@app.route("/api/entries", methods=["GET"])
def api_entries():
    entries = MoodEntry.query.order_by(MoodEntry.entry_date.asc()).all()
    return {
        "entries": [e.to_dict() for e in entries]
    }


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
