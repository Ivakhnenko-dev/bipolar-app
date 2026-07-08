import csv
import io
from datetime import datetime, date
from collections import defaultdict
from flask import Flask, render_template, request, redirect, url_for, Response
from models import db, MoodEntry, Symptom
from symptoms_db import seed_symptoms, CATEGORY_LABELS

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///mood_tracker.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

with app.app_context():
    db.create_all()
    seed_symptoms(db.session, Symptom)


def get_symptoms_by_category():
    """Return symptoms grouped by category, in a stable display order."""
    all_symptoms = Symptom.query.order_by(Symptom.category, Symptom.name).all()
    grouped = defaultdict(list)
    for s in all_symptoms:
        grouped[s.category].append(s)
    # Preserve category order as defined in CATEGORY_LABELS
    return [(cat, CATEGORY_LABELS.get(cat, cat), grouped[cat]) for cat in CATEGORY_LABELS if cat in grouped]


@app.route("/", methods=["GET"])
def index():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    query = MoodEntry.query
    if start_date:
        query = query.filter(MoodEntry.entry_date >= datetime.strptime(start_date, "%Y-%m-%d").date())
    if end_date:
        query = query.filter(MoodEntry.entry_date <= datetime.strptime(end_date, "%Y-%m-%d").date())

    limit = None if (start_date or end_date) else 30
    query = query.order_by(MoodEntry.entry_date.desc())
    entries = query.limit(limit).all() if limit else query.all()

    return render_template(
        "index.html",
        entries=entries,
        symptom_groups=get_symptoms_by_category(),
        today=date.today().isoformat(),
        start_date=start_date or "",
        end_date=end_date or "",
    )


@app.route("/entry", methods=["POST"])
def add_entry():
    entry_date_str = request.form.get("entry_date") or date.today().isoformat()
    mood_score = int(request.form.get("mood_score", 5))
    energy_score = int(request.form.get("energy_score", 5))
    sleep_hours = request.form.get("sleep_hours")
    sleep_hours = float(sleep_hours) if sleep_hours else None
    symptom_ids = [int(i) for i in request.form.getlist("symptom_ids")]
    note = request.form.get("note", "").strip()

    entry = MoodEntry(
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


@app.route("/api/symptoms", methods=["GET"])
def api_symptoms():
    symptoms = Symptom.query.order_by(Symptom.category, Symptom.name).all()
    return {"symptoms": [s.to_dict() for s in symptoms]}


@app.route("/api/symptom-frequency", methods=["GET"])
def api_symptom_frequency():
    """
    Count how often each category appeared across logged entries.
    Descriptive only — not a diagnostic score. Includes all categories
    (zero-filled) so the radar chart always has a full set of axes.
    """
    entries = MoodEntry.query.all()
    counts = {cat: 0 for cat in CATEGORY_LABELS}
    for e in entries:
        for s in e.symptom_list:
            counts[s.category] = counts.get(s.category, 0) + 1
    return {
        "labels": [CATEGORY_LABELS[cat] for cat in CATEGORY_LABELS],
        "counts": [counts[cat] for cat in CATEGORY_LABELS],
    }


@app.route("/export/csv", methods=["GET"])
def export_csv():
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    query = MoodEntry.query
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
