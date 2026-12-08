# IDFC FIRST Bank — Growth vs Risk Dashboard

Interactive dashboard for the FINVENT 2027 (Round 2, Shaastra 2027, IIT Madras) financial model of IDFC FIRST Bank: residual-income valuation, bull/base/bear scenarios, loan book, asset quality, capital, stress tests, sensitivity grids and peer benchmarks.

**Live:** https://idfc-finvent-dashboard.vercel.app

- Single self-contained `index.html`, no build step or dependencies (Poppins loaded from Google Fonts).
- Figures come from `IDFC_FIRST_FINVENT2027_Model.xlsx` (calculated values). Historical figures are reported data; projections, stresses and sensitivities are team estimates for an academic case competition, not investment advice.

## Run locally

Open `index.html` in a browser, or serve the folder:

```bash
python -m http.server 5240
```

## Deploy

```bash
npx vercel deploy --prod --yes
```
