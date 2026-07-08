from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# Many-to-many association between entries and symptoms
entry_symptoms = db.Table(
    "entry_symptoms",
    db.Column("entry_id", db.Integer, db.ForeignKey("mood_entries.id"), primary_key=True),
    db.Column("symptom_id", db.Integer, db.ForeignKey("symptoms.id"), primary_key=True),
)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    entries = db.relationship("MoodEntry", backref="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Symptom(db.Model):
    """
    Reference database of symptoms grouped by clinically recognized category.
    This is a self-monitoring aid, not a diagnostic instrument — categories
    reflect commonly used clinical groupings for mood-episode tracking.
    """
    __tablename__ = "symptoms"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    category = db.Column(db.String(50), nullable=False)  # see CATEGORY_* constants below
    description = db.Column(db.String(255), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
        }


class MoodEntry(db.Model):
    __tablename__ = "mood_entries"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    entry_date = db.Column(db.Date, nullable=False, default=db.func.current_date())
    mood_score = db.Column(db.Integer, nullable=False)  # 1-10 scale
    energy_score = db.Column(db.Integer, nullable=False)  # 1-10 scale
    sleep_hours = db.Column(db.Float, nullable=True)
    note = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

    symptom_list = db.relationship("Symptom", secondary=entry_symptoms, backref="entries")

    def to_dict(self):
        return {
            "id": self.id,
            "entry_date": self.entry_date.isoformat(),
            "mood_score": self.mood_score,
            "energy_score": self.energy_score,
            "sleep_hours": self.sleep_hours,
            "symptoms": [s.name for s in self.symptom_list],
            "note": self.note,
        }
