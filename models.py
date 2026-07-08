from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class MoodEntry(db.Model):
    __tablename__ = "mood_entries"

    id = db.Column(db.Integer, primary_key=True)
    entry_date = db.Column(db.Date, nullable=False, default=db.func.current_date())
    mood_score = db.Column(db.Integer, nullable=False)  # 1-10 scale
    energy_score = db.Column(db.Integer, nullable=False)  # 1-10 scale
    sleep_hours = db.Column(db.Float, nullable=True)
    symptoms = db.Column(db.String(255), nullable=True)  # comma-separated
    note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    def to_dict(self):
        return {
            "id": self.id,
            "entry_date": self.entry_date.isoformat(),
            "mood_score": self.mood_score,
            "energy_score": self.energy_score,
            "sleep_hours": self.sleep_hours,
            "symptoms": self.symptoms.split(",") if self.symptoms else [],
            "note": self.note,
        }
