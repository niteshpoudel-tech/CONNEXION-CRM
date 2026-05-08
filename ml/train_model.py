import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score
import joblib

print("Starting model training...")

# Load dataset
data = pd.read_csv("../dataset/leads_training.csv")
print("Dataset loaded successfully")

# Encode categorical features
le_qualification = LabelEncoder()
le_source = LabelEncoder()
le_country = LabelEncoder()
le_course = LabelEncoder()

data["qualification"] = le_qualification.fit_transform(data["qualification"])
data["lead_source"] = le_source.fit_transform(data["lead_source"])
data["interested_country"] = le_country.fit_transform(data["interested_country"])
data["course_interest"] = le_course.fit_transform(data["course_interest"])

# Features and target
X = data.drop("converted", axis=1)
y = data["converted"]

# Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# Train model
model = RandomForestClassifier(
    n_estimators=200,
    random_state=42
)

model.fit(X_train, y_train)

print("Model trained successfully")

# Evaluate model
predictions = model.predict(X_test)
accuracy = accuracy_score(y_test, predictions)

print("Model Accuracy:", accuracy)

# Save model
joblib.dump(model, "lead_model.pkl")

print("Model saved as lead_model.pkl")