# To generate prediction scores for existing data in the database

import sys
import os

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from app.models import db, Lead, LeadScore
from ml.predict import predict_lead_score

app = create_app()

with app.app_context():

    leads = Lead.query.all()

    for lead in leads:

        probability, category = predict_lead_score(
            lead.english_score,
            lead.budget,
            lead.qualification,
            lead.lead_source
        )

        score = LeadScore(
            lead_id=lead.id,
            probability=probability,
            category=category
        )

        db.session.add(score)

    db.session.commit()

    print("Scores generated for all leads.")