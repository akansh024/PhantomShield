"""
PhantomShield - Non-Linear Gradient Boosted Ensemble Model Training.

Trains a state-of-the-art HistGradientBoostingClassifier capable of capturing
complex non-linear interactions across high-velocity scraping, headless browsers,
and subtle cadence anomalies with sub-millisecond inference time.
"""

import os
import joblib
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report, roc_auc_score

os.makedirs("models", exist_ok=True)

df = pd.read_csv("data/phantomshield_sessions.csv")
X = df.drop("label", axis=1)
y = df["label"]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

print(f"Training non-linear Gradient Boosted model on {len(X_train)} samples...")
model = HistGradientBoostingClassifier(
    max_iter=150,
    learning_rate=0.08,
    max_leaf_nodes=31,
    random_state=42,
)

model.fit(X_train, y_train)

y_pred = model.predict(X_test)
y_prob = model.predict_proba(X_test)[:, 1]

print("Model Evaluation:")
print(classification_report(y_test, y_pred, digits=4))
print(f"ROC-AUC Score: {roc_auc_score(y_test, y_prob):.4f}")

# Save the updated model to primary and backward-compatible paths
joblib.dump(model, "models/phantomshield_model.pkl")
joblib.dump(model, "models/phantomshield_lr.pkl")
print("Saved non-linear model to models/phantomshield_model.pkl and models/phantomshield_lr.pkl")
