# DesiFit 2.0

A bilingual (English/Urdu) Streamlit app for Pakistani food education, a seven-day balanced meal planner, food substitutions, grocery lists, habit tracking, and optional AI explanations through Groq and Gemini.

## Files

- `app.py` — Streamlit application
- `requirements.txt` — minimal runtime dependency (Streamlit only)
- `data/pakistani_foods.json` — editable food reference data
- `data/weekly_menu.json` — editable seven-day sample menu
- `.streamlit_secrets.toml.example` — example secret names; never put real keys in GitHub

## Run locally

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Configure AI providers

In Streamlit Community Cloud, open **App settings → Secrets** and add whichever provider keys you have:

```toml
GROQ_API_KEY = "your-groq-key"
GEMINI_API_KEY = "your-gemini-key"
```

The AI feature tries the selected primary provider first and falls back to the other configured provider. The app also works without either key; the local menu, food database, substitutions, grocery list, habit tracker, and PDF export do not require AI. Free-tier availability, model names, quotas and terms can change. Verify the current model ID in the provider console if a request fails.

## Deploy on Streamlit Community Cloud

1. Upload the complete project structure to the same GitHub repository.
2. Keep `app.py` at the repository root.
3. Keep both JSON files in the `data/` directory; do not move them unless you update `DATA_DIR`.
4. Set the main file path to `app.py`.
5. Add API keys in Streamlit Cloud Secrets, not in source code.
6. Reboot the app after pushing changes.

## Safety and limitations

- Under-18 profiles receive general balanced-eating education only. The app does not display BMI, BMR, TDEE, calorie totals, weight targets, or personalized macronutrient targets for minors.
- Adult BMI/BMR/TDEE values are approximate educational estimates and are not diet prescriptions or medical advice.
- Food nutrition figures are approximate household-serving references and vary by recipe and preparation.
- Food substitutions are not allergy guarantees. Users must verify ingredients and cross-contact risks.
- PDF export uses a built-in standard font and English food text for broad compatibility; the app interface itself supports Urdu and English.
- Habit history is stored in Streamlit session state and may not persist after the browser session or app restart. No personal account database is configured.
