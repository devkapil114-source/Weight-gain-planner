# DesiFit 2.1

A bilingual (English/Urdu) Streamlit app for Pakistani food education, food discovery, substitutions, grocery checklists, seven-day menu ideas, habit tracking and optional Groq/Gemini explanations.

## Files

```text
weight-gain-planner/
├── app.py
├── requirements.txt
├── README.md
└── data/
    └── pakistani_foods.json
```

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Community Cloud

1. Upload `app.py`, `requirements.txt`, `README.md` and the complete `data` folder to the same GitHub branch.
2. Set the app's main file to `app.py`.
3. Optional: add keys under App settings → Secrets:

```toml
GROQ_API_KEY = "your-groq-api-key"
GEMINI_API_KEY = "your-gemini-api-key"
```

4. Reboot the app. It works without API keys; AI explanations are optional.

## Included

- Adult-only BMI/BMR/TDEE estimates. BMI categories and adult reference ranges are displayed with a note that BMI is a screening measure. For users under 18, no BMI, BMR, TDEE, calorie, weight or macro targets are calculated or shown.
- Plain-language explanations: energy used at rest (BMR) and estimated daily energy use (TDEE).
- Expanded Pakistani food database with English/Urdu names and approximate household serving information.
- Expanded food preference controls, substitutions, grocery checklist and seven-day meal ideas. The workflow places preferences, food database, substitutions and grocery before the planner.
- Browser-compatible PDF 1.4 export (English text for broad built-in font support).
- Session-based habit tracker and optional Groq/Gemini API switching.

## Notes and limitations

- Nutrition values are estimates and vary by recipe, brand, oil and portion size.
- The grocery checklist is a starter list; it does not calculate exact recipe quantities.
- Preferences are not allergy verification. Always check ingredients and cross-contact.
- Habit history is stored in Streamlit session state and is not permanent cloud storage.
- Free model access and rate limits can change. Do not place API keys in source code or commit them to GitHub.
- DesiFit is an educational tool, not a medical device or substitute for qualified clinical or dietetic advice.
