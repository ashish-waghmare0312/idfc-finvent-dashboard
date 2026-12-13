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

Open `http://127.0.0.1:7860/docs` to inspect the API. The dashboard HTML must be configured with the API base URL `http://127.0.0.1:7860` while testing locally.

## Deploy as a Hugging Face Docker Space

1. Create a new **Docker** Space.
2. Upload this folder's contents, including the `models/` directory.
3. Wait for the Space to build. Its public URL will be `https://<your-space-name>.hf.space`.
4. Set that URL as `CREDIT_RISK_API_URL` in the dashboard's inline configuration (the HTML file has a clearly marked setting).
5. If you restrict CORS, set the Space variable `CORS_ORIGINS` to the exact dashboard origin, e.g. `https://idfc-finvent-dashboard.vercel.app`.

The model artifacts are loaded once when the container starts. Keep the model files private to the Space repository if desired; the API only exposes predictions and aggregate metadata.

## Important model limitation

This model was trained on historical LendingClub completed-loan data, not IDFC FIRST Bank borrower data. It is an academic research demonstration only and must not be used for real lending, underwriting, or borrower decisions. The displayed classification threshold is 25%. SHAP values explain the underlying XGBoost output, not the calibrated probability.
