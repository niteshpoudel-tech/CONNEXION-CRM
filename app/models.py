from flask_login import UserMixin
from datetime import datetime
from . import db

print("models.py loaded")


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(255))
    role = db.Column(db.String(20))
    created_at = db.Column(db.DateTime)

    def __repr__(self):
        return f"<User {self.email}>"


class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    interested_country = db.Column(db.String(100))
    qualification = db.Column(db.String(100))
    cgpa = db.Column(db.Float)
    english_score = db.Column(db.Float)
    course_interest = db.Column(db.String(100))
    budget = db.Column(db.Float)
    lead_source = db.Column(db.String(100))
    status = db.Column(db.String(50), default="New")
    status_updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    counsellor_id = db.Column(db.Integer, db.ForeignKey("counsellors.id"))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Lead {self.full_name}>"

class Counsellor(db.Model):
    __tablename__ = "counsellors"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime)

class LeadScore(db.Model):
    __tablename__ = "lead_scores"

    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(db.Integer, db.ForeignKey("leads.id"), nullable=False)
    probability = db.Column(db.Float)
    category = db.Column(db.String(20))
    predicted_at = db.Column(db.DateTime)

    lead = db.relationship("Lead", backref="scores")

class LeadNote(db.Model):
    __tablename__ = "lead_notes"

    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(db.Integer, db.ForeignKey("leads.id"))
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    user = db.relationship("User", backref="notes")