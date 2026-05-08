from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from ml.predict import predict_lead_score, generate_recommendation
from .models import db, User, Lead, Counsellor, LeadScore, LeadNote

main = Blueprint("main", __name__)


# HOME
@main.route("/")
def home():
    return redirect(url_for("main.login"))


# LOGIN
@main.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("main.dashboard"))

    return render_template("login.html")


# REGISTER FIRST ADMIN
@main.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        hashed = generate_password_hash(password)

        user = User(
            name=name,
            email=email,
            password=hashed,
            role="admin"
        )

        db.session.add(user)
        db.session.commit()

        return redirect(url_for("main.login"))

    return render_template("register.html")


# DASHBOARD
@main.route("/dashboard")
@login_required
def dashboard():

    # Dashboard Filters
    search = request.args.get("search")
    status = request.args.get("status")
    country = request.args.get("country")
    course = request.args.get("course")

    # Pagination params
    page = request.args.get("page", 1, type=int)
    per_page = 10

    if current_user.role == "admin":

        # Base query
        query = Lead.query

        if search:
            query = query.filter(Lead.full_name.ilike(f"%{search}%"))

        if status:
            query = query.filter(Lead.status == status)

        if country:
            query = query.filter(Lead.interested_country.ilike(f"%{country}%"))

        if course:
            query = query.filter(Lead.course_interest.ilike(f"%{course}%"))

        # PAGINATION APPLICATION
        pagination = query.order_by(Lead.created_at.desc()).paginate(page=page, per_page=per_page)
        leads = pagination.items

        counsellors = Counsellor.query.all()

        # Top AI Leads (Admin)
        top_ai_leads = (
            db.session.query(Lead, LeadScore)
            .join(LeadScore, Lead.id == LeadScore.lead_id)
            .filter(
                ~Lead.status.in_(["Converted", "Lost"]),
                LeadScore.predicted_at == db.session.query(db.func.max(LeadScore.predicted_at))
                .filter(LeadScore.lead_id == Lead.id)
                .correlate(Lead)
                .scalar_subquery()
            )
            .order_by(LeadScore.probability.desc())
            .limit(5)
            .all()
        )

    else:

        counsellor = Counsellor.query.filter_by(user_id=current_user.id).first()

        if counsellor:

            query = Lead.query.filter_by(counsellor_id=counsellor.id)

            if search:
                query = query.filter(Lead.full_name.ilike(f"%{search}%"))

            if status:
                query = query.filter(Lead.status == status)

            if country:
                query = query.filter(Lead.interested_country.ilike(f"%{country}%"))

            if course:
                query = query.filter(Lead.course_interest.ilike(f"%{course}%"))

            pagination = query.order_by(Lead.created_at.desc()).paginate(page=page, per_page=per_page)
            leads = pagination.items

        else:
            leads = []
            pagination = None

        counsellors = []

        if counsellor:
            top_ai_leads = (
                db.session.query(Lead, LeadScore)
                .join(LeadScore, Lead.id == LeadScore.lead_id)
                .filter(
                    Lead.counsellor_id == counsellor.id,
                    ~Lead.status.in_(["Converted", "Lost"]),
                    LeadScore.predicted_at == db.session.query(db.func.max(LeadScore.predicted_at))
                    .filter(LeadScore.lead_id == Lead.id)
                    .correlate(Lead)
                    .scalar_subquery()
                )
                .order_by(LeadScore.probability.desc())
                .limit(5)
                .all()
            )
        else:
            top_ai_leads = []

    # AI score lookup
    lead_scores = {}

    for lead in leads:
        score = LeadScore.query.filter_by(lead_id=lead.id)\
            .order_by(LeadScore.predicted_at.desc())\
            .first()

        if score:
            lead_scores[lead.id] = score

    # Dashboard Analytics
    total_leads = query.count()  
    new_leads = query.filter(Lead.status == "New").count()
    converted_leads = query.filter(Lead.status == "Converted").count()
    lost_leads = query.filter(Lead.status == "Lost").count()
    in_progress_leads = query.filter(Lead.status == "In-Progress").count() 
    return render_template(
        "dashboard.html",
        leads=leads,
        counsellors=counsellors,
        lead_scores=lead_scores,
        top_ai_leads=top_ai_leads,
        total_leads=total_leads,
        new_leads=new_leads,
        converted_leads=converted_leads,
        lost_leads=lost_leads,
        in_progress_leads=in_progress_leads,  # ✅ NEW
        pagination=pagination  # ✅ REQUIRED FOR UI
    )

# ADD LEAD
@main.route("/add-lead", methods=["GET", "POST"])
@login_required
def add_lead():

    counsellors = Counsellor.query.all()

    if request.method == "POST":

        full_name = request.form["full_name"]
        email = request.form["email"]
        phone = request.form["phone"]
        interested_country = request.form["interested_country"]
        qualification = request.form["qualification"]
        cgpa = request.form["cgpa"]
        english_score = request.form["english_score"]
        course_interest = request.form["course_interest"]
        budget = request.form["budget"]
        lead_source = request.form["lead_source"]

        # Admin assigns counsellor
        if current_user.role == "admin":
            counsellor_id = request.form.get("counsellor_id")

        # Counsellor auto assign
        else:
            counsellor = Counsellor.query.filter_by(user_id=current_user.id).first()
            counsellor_id = counsellor.id

        new_lead = Lead(
            full_name=full_name,
            email=email,
            phone=phone,
            interested_country=interested_country,
            qualification=qualification,
            cgpa=cgpa,
            english_score=english_score,
            course_interest=course_interest,
            budget=budget,
            lead_source=lead_source,
            status="New",
            counsellor_id=counsellor_id
        )

        db.session.add(new_lead)
        db.session.commit()
        
        # AI Prediction
        cgpa_val = float(cgpa) if cgpa else 0
        english_score_val = float(english_score) if english_score else 0
        budget_val = float(budget) if budget else 0

        probability, category = predict_lead_score(
            cgpa_val,
            english_score_val,
            budget_val,
            qualification,
            lead_source,
            interested_country,
            course_interest
        )
        # Save prediction
        score = LeadScore(
            lead_id=new_lead.id,
            probability=probability,
            category=category
        )

        db.session.add(score)
        db.session.commit()

        return redirect(url_for("main.dashboard"))

    return render_template(
        "add_lead.html",
        counsellors=counsellors
    )


# LOGOUT
@main.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.login"))


# CREATE COUNSELLOR
@main.route("/create-counsellor", methods=["GET", "POST"])
@login_required
def create_counsellor():

    if current_user.role != "admin":
        return "Unauthorized", 403

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        phone = request.form["phone"]

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            return "Email already exists"

        hashed_password = generate_password_hash(password)

        new_user = User(
            name=name,
            email=email,
            password=hashed_password,
            role="counsellor"
        )

        db.session.add(new_user)
        db.session.commit()

        counsellor = Counsellor(
            user_id=new_user.id,
            name=name,
            email=email,
            phone=phone
        )

        db.session.add(counsellor)
        db.session.commit()

        return redirect(url_for("main.counsellors"))

    return render_template("create_counsellor.html")


# EDIT LEAD (ADMIN ONLY)
@main.route("/edit-lead/<int:lead_id>", methods=["GET", "POST"])
@login_required
def edit_lead(lead_id):

    if current_user.role != "admin":
        return "Unauthorized", 403

    lead = Lead.query.get_or_404(lead_id)

    if request.method == "POST":

        lead.full_name = request.form["full_name"]
        lead.email = request.form["email"]
        lead.phone = request.form["phone"]
        lead.interested_country = request.form["interested_country"]
        lead.qualification = request.form["qualification"]
        lead.cgpa = request.form["cgpa"]
        lead.english_score = request.form["english_score"]
        lead.course_interest = request.form["course_interest"]
        lead.budget = request.form["budget"]
        lead.lead_source = request.form["lead_source"]
        lead.status = request.form["status"]
        lead.status_updated_at = datetime.utcnow()

        db.session.commit()

        # Recalculate AI score
        cgpa = float(lead.cgpa) if lead.cgpa else 0
        english_score = float(lead.english_score) if lead.english_score else 0
        budget = float(lead.budget) if lead.budget else 0

        probability, category = predict_lead_score(
            cgpa,
            english_score,
            budget,
            lead.qualification,
            lead.lead_source,
            lead.interested_country,
            lead.course_interest
        )

        new_score = LeadScore(
            lead_id=lead.id,
            probability=probability,
            category=category
        )

        db.session.add(new_score)
        db.session.commit()

        return redirect(url_for("main.dashboard"))

    return render_template("edit_lead.html", lead=lead)


# DELETE LEAD (ADMIN ONLY)
@main.route("/delete-lead/<int:lead_id>", methods=["POST"])
@login_required
def delete_lead(lead_id):

    if current_user.role != "admin":
        flash("Unauthorized action", "danger")
        return redirect(url_for("main.dashboard"))

    lead = Lead.query.get_or_404(lead_id)

    db.session.delete(lead)
    db.session.commit()

    flash("Lead deleted successfully.", "success")

    return redirect(url_for("main.dashboard"))


# ASSIGN COUNSELLOR (ADMIN)
@main.route("/assign-counsellor/<int:lead_id>", methods=["POST"])
@login_required
def assign_counsellor(lead_id):

    if current_user.role != "admin":
        return redirect(url_for("main.dashboard"))

    lead = Lead.query.get_or_404(lead_id)

    counsellor_id = request.form.get("counsellor_id")

    if counsellor_id:
        lead.counsellor_id = counsellor_id
    else:
        lead.counsellor_id = None

    db.session.commit()

    return redirect(url_for("main.dashboard"))


# UPDATE LEAD STATUS
@main.route("/update-lead-status/<int:lead_id>", methods=["POST"])
@login_required
def update_lead_status(lead_id):

    lead = Lead.query.get_or_404(lead_id)

    new_status = request.form["status"]

    if lead.status != new_status:
        lead.status = new_status
        lead.status_updated_at = datetime.utcnow()

    db.session.commit()

    # SAFE numeric conversion (prevents NoneType crash)
    cgpa = float(lead.cgpa) if lead.cgpa is not None else 0
    english_score = float(lead.english_score) if lead.english_score is not None else 0
    budget = float(lead.budget) if lead.budget is not None else 0

    # Recalculate AI score
    probability, category = predict_lead_score(
        cgpa,
        english_score,
        budget,
        lead.qualification,
        lead.lead_source,
        lead.interested_country,
        lead.course_interest
    )

    new_score = LeadScore(
        lead_id=lead.id,
        probability=probability,
        category=category
    )

    db.session.add(new_score)
    db.session.commit()

    return redirect(url_for("main.dashboard"))


# COUNSELLOR LIST (ADMIN)
@main.route("/counsellors")
@login_required
def counsellors():

    if current_user.role != "admin":
        return "Unauthorized", 403

    counsellors = Counsellor.query.all()

    return render_template(
        "counsellors.html",
        counsellors=counsellors
    )


# EDIT COUNSELLOR
@main.route("/edit-counsellor/<int:counsellor_id>", methods=["GET", "POST"])
@login_required
def edit_counsellor(counsellor_id):

    if current_user.role != "admin":
        return "Unauthorized", 403

    counsellor = Counsellor.query.get_or_404(counsellor_id)
    user = User.query.get_or_404(counsellor.user_id)

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        password = request.form.get("password")

        user.name = name
        user.email = email

        if password:
            user.password = generate_password_hash(password)

        counsellor.name = name
        counsellor.email = email
        counsellor.phone = phone

        db.session.commit()

        return redirect(url_for("main.counsellors"))

    return render_template(
        "edit_counsellor.html",
        counsellor=counsellor
    )


# DELETE COUNSELLOR
@main.route("/delete-counsellor/<int:counsellor_id>", methods=["POST"])
@login_required
def delete_counsellor(counsellor_id):

    if current_user.role != "admin":
        return redirect(url_for("main.dashboard"))

    counsellor = Counsellor.query.get_or_404(counsellor_id)

    # Unassign leads first
    leads = Lead.query.filter_by(counsellor_id=counsellor.id).all()

    for lead in leads:
        lead.counsellor_id = None

    db.session.delete(counsellor)
    db.session.commit()

    flash("Counsellor deleted successfully.", "success")

    return redirect(url_for("main.counsellors"))

# LEAD PROFILE
@main.route("/lead/<int:lead_id>")
@login_required
def lead_profile(lead_id):

    lead = Lead.query.get_or_404(lead_id)

    # Latest AI score
    latest_score = LeadScore.query.filter_by(lead_id=lead.id)\
        .order_by(LeadScore.predicted_at.desc())\
        .first()

    counsellor = None
    if lead.counsellor_id:
        counsellor = Counsellor.query.get(lead.counsellor_id)

    # Notes
    notes = LeadNote.query.filter_by(lead_id=lead.id)\
        .order_by(LeadNote.created_at.desc())\
        .all()

    # Timeline
    timeline = []

    # Lead created
    timeline.append({
        "event": "Lead Created",
        "time": lead.created_at
    })

    # Lead assigned
    if lead.counsellor_id:
        timeline.append({
            "event": "Assigned to Counsellor",
            "time": lead.created_at
        })

    # Notes timeline
    for note in notes:
        timeline.append({
            "event": f"Note added by {note.user.name}",
            "time": note.created_at
        })

    # Sort timeline
    timeline = sorted(timeline, key=lambda x: x["time"], reverse=True)

    # AI Recommendation
    recommendations = generate_recommendation(lead)

    return render_template(
        "lead_profile.html",
        lead=lead,
        counsellor=counsellor,
        latest_score=latest_score,
        notes=notes,
        timeline=timeline,
        recommendations=recommendations
    )

# TO SAVE NOTES
@main.route("/add-note/<int:lead_id>", methods=["POST"])
@login_required
def add_note(lead_id):

    note_text = request.form["note"]

    if note_text.strip() == "":
        return redirect(url_for("main.lead_profile", lead_id=lead_id))

    note = LeadNote(
        lead_id=lead_id,
        user_id=current_user.id,
        note=note_text
    )

    db.session.add(note)
    db.session.commit()

    return redirect(url_for("main.lead_profile", lead_id=lead_id))