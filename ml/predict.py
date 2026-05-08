import os
import joblib
import numpy as np

# Build absolute path to model
model_path = os.path.join(os.path.dirname(__file__), "lead_model.pkl")
model = joblib.load(model_path)


def predict_lead_score(cgpa, english_score, budget, qualification, lead_source, interested_country, course_interest):

    qualification_map = {
        "Diploma": 0,
        "Bachelor": 1,
        "Master": 2
    }

    source_map = {
        "Facebook": 0,
        "Google": 1,
        "Agent": 2,
        "Instagram": 3
    }

    country_map = {
        "USA": 0,
        "UK": 1,
        "Canada": 2,
        "Australia": 3
    }

    course_map = {
        "IT": 0,
        "Business": 1,
        "Engineering": 2,
        "Health": 3
    }

    q = qualification_map.get(qualification, 1)
    s = source_map.get(lead_source, 0)
    c = country_map.get(interested_country, 0)
    ci = course_map.get(course_interest, 0)

    features = np.array([[cgpa, english_score, budget, q, s, c, ci]])

    probability = model.predict_proba(features)[0][1]

    score_percent = probability * 100

    if score_percent >= 71:
        category = "High"
    elif score_percent >= 41:
        category = "Medium"
    else:
        category = "Low"

    return probability, category

def generate_recommendation(lead):
    reasons = []

    if lead.english_score and lead.english_score >= 7:
        reasons.append("Strong English proficiency")

    if lead.cgpa and lead.cgpa >= 3.5:
        reasons.append("High academic performance (CGPA)")

    if lead.budget and lead.budget >= 20000:
        reasons.append("Budget suitable for international study")

    if lead.course_interest in ["IT", "Business", "Engineering"]:
        reasons.append("High demand course interest")

    if lead.interested_country in ["Australia", "Canada", "UK"]:
        reasons.append("Popular study destination")

    if len(reasons) == 0:
        reasons.append("General profile fit based on historical leads")

    return reasons