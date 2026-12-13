import json
import os
from pathlib import Path
from typing import Literal

import joblib
import numpy as np
import pandas as pd
import shap
import xgboost as xgb
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator
from scipy.special import logit

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "models"

# Load once at process startup; inference requests reuse the same objects.
model = xgb.XGBClassifier()
model.load_model(str(MODEL_DIR / "xgboost_model.json"))
preprocessor = joblib.load(MODEL_DIR / "preprocessor.joblib")
calibrator = joblib.load(MODEL_DIR / "calibrator.joblib")
feature_names = joblib.load(MODEL_DIR / "feature_names.joblib")
with open(MODEL_DIR / "metadata.json", encoding="utf-8") as f:
    metadata = json.load(f)
explainer = shap.TreeExplainer(model)

THRESHOLD = float(metadata.get("classification_threshold", 0.25))
FEATURES = [
    "loan_amnt", "term", "int_rate", "installment", "grade", "sub_grade",
    "emp_length", "home_ownership", "annual_inc", "verification_status",
    "purpose", "dti", "delinq_2yrs", "fico_range_low", "fico_range_high",
    "inq_last_6mths", "open_acc", "pub_rec", "revol_bal", "revol_util", "total_acc",
]

app = FastAPI(title="FINVENT Credit Risk API", version="1.0.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "*").split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


# Input limits. The model was trained on LendingClub loans, so values far outside
# what LendingClub lent against (e.g. FICO 300, DTI 500, $1 income) would be scored
# by extrapolation and return a confident-looking but meaningless probability.
# Loan amount and rate follow LendingClub's product range ($1k-40k, ~5-31%); the
# other limits are practical bounds for a plausible consumer borrower.
class BorrowerInput(BaseModel):
    loan_amnt: float = Field(ge=1_000, le=40_000)
    term: Literal[" 36 months", " 60 months"]
    int_rate: float = Field(ge=5, le=31)
    installment: float = Field(gt=0, le=2_000)
    grade: Literal["A", "B", "C", "D", "E", "F", "G"]
    sub_grade: str = Field(pattern=r"^[A-G][1-5]$")
    emp_length: Literal["< 1 year", "1 year", "2 years", "3 years", "4 years", "5 years", "6 years", "7 years", "8 years", "9 years", "10+ years"]
    home_ownership: Literal["RENT", "OWN", "MORTGAGE", "OTHER"]
    annual_inc: float = Field(ge=5_000, le=2_000_000)
    verification_status: Literal["Verified", "Source Verified", "Not Verified"]
    purpose: Literal["debt_consolidation", "credit_card", "home_improvement", "major_purchase", "small_business", "car", "medical", "moving", "vacation", "house", "other", "wedding", "renewable_energy"]
    dti: float = Field(ge=0, le=60)
    delinq_2yrs: int = Field(ge=0, le=20)
    fico_range_low: int = Field(ge=610, le=845)
    fico_range_high: int = Field(ge=614, le=850)
    inq_last_6mths: int = Field(ge=0, le=10)
    open_acc: int = Field(ge=1, le=60)
    pub_rec: int = Field(ge=0, le=20)
    revol_bal: float = Field(ge=0, le=1_000_000)
    revol_util: float = Field(ge=0, le=100)
    total_acc: int = Field(ge=1, le=120)

    @model_validator(mode="after")
    def check_consistency(self):
        if self.sub_grade[0] != self.grade:
            raise ValueError("Loan sub-grade must match the selected loan grade.")
        if self.fico_range_low > self.fico_range_high:
            raise ValueError("FICO low must not exceed FICO high.")
        if self.fico_range_high - self.fico_range_low > 10:
            raise ValueError("FICO range should span at most 10 points (LendingClub reports a 4-point band).")
        if self.open_acc > self.total_acc:
            raise ValueError("Open accounts cannot exceed total accounts.")
        expected = monthly_instalment(self.loan_amnt, self.int_rate, self.term)
        if abs(self.installment - expected) > max(2.0, 0.05 * expected):
            raise ValueError(
                f"Monthly instalment should be about ${expected:,.2f} for this loan amount, rate and term."
            )
        return self


def monthly_instalment(amount: float, rate_pct: float, term: str) -> float:
    """Standard amortising payment, which is how LendingClub sets the instalment."""
    n = 60 if "60" in term else 36
    r = rate_pct / 100 / 12
    return amount * r / (1 - (1 + r) ** -n)


@app.get("/health")
def health():
    return {"status": "ok", "model": "XGBoost", "threshold": THRESHOLD}


@app.get("/metadata")
def get_metadata():
    return {
        "model": metadata.get("model", "XGBoost"),
        "threshold": THRESHOLD,
        "dataset": metadata.get("dataset", "LendingClub completed loans"),
        "metrics": {
            "roc_auc": metadata.get("test_roc_auc"),
            "pr_auc": metadata.get("test_pr_auc"),
            "precision": metadata.get("test_precision"),
            "recall": metadata.get("test_recall"),
            "f1": metadata.get("test_f1"),
            "brier_score": metadata.get("test_brier_score"),
        },
    }


@app.post("/predict")
def predict(payload: BorrowerInput):
    try:
        borrower = payload.model_dump()
        row = pd.DataFrame([borrower], columns=FEATURES)
        transformed = preprocessor.transform(row)
        raw_probability = float(model.predict_proba(transformed)[0, 1])
        calibrated_probability = float(
            calibrator.predict_proba(
                logit(np.clip(raw_probability, 1e-6, 1 - 1e-6)).reshape(1, -1)
            )[0, 1]
        )

        # SHAP contributions describe the underlying XGBoost output (raw model
        # margin), not the post-calibration probability.
        shap_values = np.asarray(explainer.shap_values(transformed))
        if shap_values.ndim == 3:
            shap_values = shap_values[0, :, -1]
        else:
            shap_values = shap_values.reshape(-1, shap_values.shape[-1])[0]
        impacts = [
            {"feature": str(name), "value": float(value)}
            for name, value in zip(feature_names, shap_values)
        ]
        impacts.sort(key=lambda item: abs(item["value"]), reverse=True)
        top = impacts[:10]

        return {
            "risk_label": "Higher risk" if calibrated_probability >= THRESHOLD else "Lower risk",
            "calibrated_probability": calibrated_probability,
            "raw_probability": raw_probability,
            "threshold": THRESHOLD,
            "top_contributors": top,
            "positive_contributors": sorted(
                [x for x in top if x["value"] > 0], key=lambda x: x["value"], reverse=True
            )[:5],
            "negative_contributors": sorted(
                [x for x in top if x["value"] < 0], key=lambda x: x["value"]
            )[:5],
            "explanation_note": "SHAP values explain the underlying XGBoost output (raw margin), not the calibrated probability.",
            "research_notice": "Research prototype trained on LendingClub completed-loan data; not validated for IDFC FIRST Bank lending decisions.",
        }
    except Exception as exc:
        # Avoid leaking filesystem or model internals to the public client.
        raise HTTPException(status_code=500, detail="Prediction could not be completed. Check the API logs.") from exc
