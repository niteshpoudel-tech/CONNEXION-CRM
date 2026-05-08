import pandas as pd
import random

n_rows = 5000

qualifications = ["Diploma", "Bachelor", "Master"]
lead_sources = ["Facebook", "Google", "Instagram", "Agent", "LinkedIn"]
countries = ["Canada", "USA", "UK", "Australia", "Germany", "Ireland", "New Zealand"]
courses = ["IT", "Business", "Engineering", "Hospitality", "Data Science", "AI"]


def generate_candidate():

    cgpa = round(random.uniform(2.5, 4.0), 1)

    english = round(random.uniform(5.5, 8.5), 1)
    if cgpa > 3.5:
        english += random.uniform(0.2, 0.5)
    english = min(8.5, round(english, 1))

    qualification = random.choice(qualifications)
    lead = random.choice(lead_sources)
    country = random.choice(countries)
    course = random.choice(courses)

    # Budget depends on country
    if country in ["USA", "UK"]:
        budget = random.randint(20_00_000, 40_00_000)
    else:
        budget = random.randint(10_00_000, 25_00_000)

    # Scoring Logic
    score = 0

    if cgpa >= 3.6:
        score += 2
    elif cgpa >= 3.0:
        score += 1

    if english >= 7.5:
        score += 2
    elif english >= 6.5:
        score += 1

    if budget >= 28_00_000:
        score += 2
    elif budget >= 20_00_000:
        score += 1

    if qualification == "Master":
        score += 2
    elif qualification == "Bachelor":
        score += 1

    if lead == "Agent":
        score += 2
    elif lead == "Google":
        score += 1
    elif lead == "Facebook":
        score -= 1

    if course in ["Data Science", "AI"]:
        if cgpa >= 3.2:
            score += 1
        else:
            score -= 1

    if country in ["USA", "UK"] and budget < 20_00_000:
        score -= 2

    # Probability + Noise
    noise = random.uniform(-0.15, 0.15)
    prob = min(0.9, max(0.1, (score / 10) + noise))

    converted = 1 if random.random() < prob else 0

    return [
        cgpa,
        english,
        budget,
        qualification,
        lead,
        country,
        course,
        converted
    ]


# Generate Dataset
rows = []

for _ in range(n_rows):
    rows.append(generate_candidate())

random.shuffle(rows)

df = pd.DataFrame(rows, columns=[
    "cgpa",
    "english_score",
    "budget",
    "qualification",
    "lead_source",
    "interested_country",
    "course_interest",
    "converted"
])

# Save CSV
df.to_csv("leads_training.csv", index=False)

print("Dataset generated successfully: leads_training.csv")
print("Shape:", df.shape)
print("\nSample Data:")
print(df.head())