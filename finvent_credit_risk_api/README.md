---
title: FINVENT Credit Risk API
emoji: 📊
colorFrom: red
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# FINVENT Credit Risk API

FastAPI inference service for the FINVENT XGBoost research prototype. The dashboard UI is served separately as a static HTML page; this service provides `/health`, `/metadata`, and `POST /predict`.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload --host 127.0.0.1 --port 7860
```

Open `http://127.0.0.1:7860/docs` to inspect the API. To point the dashboard at a local API, set `CREDIT_RISK_API_URL` in `index.html` to `http://127.0.0.1:7860` and add your dashboard's local origin to `CORS_ORIGINS`.

## Deployment (Render)

The live API runs on Render's free plan at `https://finvent-credit-risk-api.onrender.com`, defined by `render.yaml` in the repository root:

- Docker web service built from this folder's `Dockerfile`; it listens on Render's `$PORT` (7860 when run locally).
- Health check: `GET /health`.
- `CORS_ORIGINS` limits browser calls to the dashboard (`https://idfc-finvent-dashboard.vercel.app`) and the local preview.
- Auto-deploys when files under `finvent_credit_risk_api/` change on `main`.

Free Render services sleep after about 15 minutes without traffic. The GitHub Action `.github/workflows/keep-api-awake.yml` pings `/health` every 5 minutes to keep it awake.

## Input limits

`POST /predict` rejects profiles outside the ranges the model can sensibly score, with a message naming the field:

| Field | Allowed |
|---|---|
| Loan amount | $1,000–40,000 (LendingClub's range) |
| Interest rate | 5–31% (LendingClub's range) |
| Monthly instalment | must be within 5% of the amortising payment for amount, rate and term |
| Annual income | $5,000–2,000,000 |
| Debt-to-income | 0–60% |
| FICO low / high | 610–845 / 614–850, band of at most 10 points |
| Inquiries (6 months) | 0–10 |
| Delinquencies (2 years), public records | 0–20 |
| Open / total accounts | 1–60 / 1–120, open ≤ total |
| Revolving balance / utilisation | $0–1,000,000 / 0–100% |

The dashboard form uses the same limits and calculates the instalment automatically.

## Important model limitation

This model was trained on historical LendingClub completed-loan data, not IDFC FIRST Bank borrower data. It is an academic research demonstration only and must not be used for real lending, underwriting, or borrower decisions. The displayed classification threshold is 25%. SHAP values explain the underlying XGBoost output, not the calibrated probability.
