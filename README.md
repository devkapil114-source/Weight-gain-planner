# DesiFit 2.2

A Streamlit application for Pakistani food discovery, preference-led weekly meal planning, substitutions, grocery reminders, and habit tracking.

## What changed in 2.2

- Weekly menus are built only from foods the user explicitly selects in **Your food choices**.
- The planner can also use only the alternatives the user explicitly approves in **Food substitutions**.
- Recipe templates declare all ingredient IDs. A recipe is eligible only when every ingredient is in the user's allowed list.
- If there are not enough selected foods to make a complete menu, the app explains what is missing and does **not** silently add unselected foods.
- Added a broader substitution catalogue across grains, pulses, protein foods, dairy alternatives, fruit, vegetables, nuts and seeds.
- Grocery reminders are derived from ingredients actually used in the generated menu.
- PDF export uses ReportLab to create a landscape, colored, tabulated weekly schedule.
- Habit tracking uses daily checkboxes and a seven-day line chart. There is no CSV export.
- Groq and Gemini remain optional REST API providers; the local food planner works without AI keys.
- Under-18 users receive general food and habit education only. Personalized BMI/BMR/TDEE and weight/calorie/macronutrient targets are restricted to adults.

## Project structure

```text
DesiFit/
├── app.py
├── requirements.txt
├── README.md
├── .streamlit/
│   └── secrets.toml.example
└── data/
    ├── pakistani_foods.json
    └── weekly_menu.json
```

`weekly_menu.json` is a legacy illustrative sample only. The live weekly planner does not use it: it builds each menu dynamically from the foods selected by the current user.

## Install locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Streamlit Cloud deployment

1. Upload the complete project structure to GitHub, including the `data` directory.
2. Set the Streamlit Cloud main file path to `app.py`.
3. Add API keys under **App settings → Secrets** if you want AI explanations:

```toml
GROQ_API_KEY = "your-groq-api-key"
GEMINI_API_KEY = "your-gemini-api-key"
```

4. Reboot the app after pushing the changes.

Never commit real API keys to GitHub.

## User workflow

1. Save age and, for adults only, optionally calculate educational BMI/BMR/TDEE estimates.
2. Select the foods you actually eat and can access.
3. Approve any food substitutions you are willing to use.
4. Generate the weekly plan. Every recipe is filtered against the selected and approved food IDs.
5. Review the grocery reminder and download the colored PDF.
6. Record habits daily to update the weekly line graph.

## Notes and limitations

- Food nutrient values are approximate and vary by recipe, brand, and portion.
- This is not a medical device or an allergy-management system. Users must verify ingredients and cross-contact.
- Food substitutions are broad food-group alternatives, not nutritionally identical replacements.
- Habit history is stored in Streamlit session state and may reset when the session ends. It is not persistent user storage.
- Groq/Gemini free-tier availability, models, and quotas may change.
- The Urdu option is available for navigation labels; the meal names and generated PDF are currently in English.
