# app.py
# DesiFit: AI Weight Gain & Nutrition Planner
# Lightweight dependencies: streamlit and groq only.

import streamlit as st
import streamlit.components.v1 as components
import random
from groq import Groq


# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------

st.set_page_config(
    page_title="DesiFit | AI Nutrition Planner",
    page_icon="🍛",
    layout="wide",
)

APP_NAME = "DesiFit"
GROQ_MODEL = "llama-3.3-70b-versatile"

ACTIVITY_LEVELS = {
    "Sedentary (Desk job / little to no exercise)": 1.2,
    "Lightly Active (Light walking or chores 1–3 days/week)": 1.375,
    "Moderately Active (Exercise / sports 3–5 days/week)": 1.55,
    "Very Active (Heavy physical activity 6–7 days/week)": 1.725,
}

DESI_FOODS = [
    "Paratha", "Roti / Chapati", "Daal Chawal", "Biryani / Pulao",
    "Chicken Karahi", "Chicken Boti", "Beef Boti", "Chai with sugar",
    "Halwa Puri", "Boiled Eggs", "Milk", "Lassi", "Dahi", "Banana",
    "Dates", "Almonds", "Peanuts", "Roasted Chana", "Aloo Paratha",
    "Chana Daal", "Daal Mash", "Vegetables", "Seasonal Fruits", "Fish",
]

QUOTES = [
    "Good nutrition is an investment in your future health.",
    "Consistency in healthy habits matters more than perfection.",
    "Eat well, stay active, sleep well, and give your body time.",
    "Small healthy choices create lasting improvements.",
    "A balanced plate is a foundation for a healthy life.",
    "Your health is built through everyday habits.",
]


# ------------------------------------------------------------
# Styling
# ------------------------------------------------------------

def load_custom_css():
    st.markdown(
        """
        <style>
        .stApp, [data-testid="stHeader"] {
            background-color: #F8FAFC;
            color: #1E293B;
        }
        [data-testid="stSidebar"] {
            background: #FFFFFF;
            border-right: 1px solid #E2E8F0;
        }
        h1, h2, h3, h4 {
            color: #1E293B !important;
            font-weight: 800 !important;
        }
        .main-title {
            font-size: 36px;
            font-weight: 900;
            color: #047857;
            margin-bottom: 4px;
        }
        .main-subtitle {
            color: #64748B;
            font-size: 16px;
            margin-bottom: 20px;
        }
        .quote-banner {
            background: linear-gradient(120deg, #D1FAE5, #ECFDF5);
            border-left: 6px solid #059669;
            border-radius: 12px;
            padding: 18px;
            margin: 14px 0 24px;
            color: #065F46;
            font-size: 17px;
            font-weight: 600;
        }
        .status-success, .status-warning, .status-danger, .status-info {
            border-radius: 9px;
            padding: 15px;
            margin: 14px 0;
        }
        .status-success {
            background: #DCFCE7;
            border-left: 5px solid #16A34A;
            color: #166534;
        }
        .status-warning {
            background: #FEF3C7;
            border-left: 5px solid #D97706;
            color: #92400E;
        }
        .status-danger {
            background: #FEE2E2;
            border-left: 5px solid #DC2626;
            color: #991B1B;
        }
        .status-info {
            background: #DBEAFE;
            border-left: 5px solid #2563EB;
            color: #1E40AF;
        }
        button[data-baseweb="tab"] {
            font-size: 19px !important;
            font-weight: 700 !important;
            padding: 16px 20px !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #059669 !important;
            border-bottom: 4px solid #059669 !important;
        }
        .stButton > button {
            background: #059669;
            color: white !important;
            border: 0;
            border-radius: 9px;
            font-size: 16px;
            font-weight: 700;
            padding: 11px 18px;
        }
        .stButton > button:hover {
            background: #047857;
            color: white !important;
        }
        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 14px;
        }
        .footer {
            text-align: center;
            color: #94A3B8;
            font-size: 13px;
            padding: 22px 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------
# Unit conversion and health calculations
# ------------------------------------------------------------

def pounds_to_kg(weight_lbs):
    return weight_lbs * 0.45359237


def kg_to_pounds(weight_kg):
    return weight_kg / 0.45359237


def feet_inches_to_cm(feet, inches):
    return ((feet * 12) + inches) * 2.54


def cm_to_m(height_cm):
    return height_cm / 100.0


def convert_weight_to_kg(weight, unit):
    return pounds_to_kg(weight) if unit == "lbs" else weight


def calculate_bmi(weight_kg, height_cm):
    height_m = cm_to_m(height_cm)
    if height_m <= 0 or weight_kg <= 0:
        raise ValueError("Height and weight must be positive.")
    return weight_kg / (height_m ** 2)


def get_bmi_category(bmi):
    if bmi < 18.5:
        return "Underweight"
    if bmi < 25:
        return "Normal Weight"
    if bmi < 30:
        return "Overweight"
    return "Obesity"


def healthy_minimum_weight(height_cm):
    return 18.5 * (cm_to_m(height_cm) ** 2)


def calculate_bmr(age, gender, weight_kg, height_cm):
    # Mifflin-St Jeor estimate for adults.
    adjustment = 5 if gender == "Male" else -161
    return (10 * weight_kg) + (6.25 * height_cm) - (5 * age) + adjustment


def calculate_tdee(bmr, activity):
    return bmr * ACTIVITY_LEVELS[activity]


def duration_in_weeks(duration, unit):
    return duration * 4.345 if unit == "Months" else float(duration)


# ------------------------------------------------------------
# Groq API
# ------------------------------------------------------------

def get_groq_api_key():
    """Read Streamlit secret first; use a password field locally."""
    try:
        key = st.secrets.get("GROQ_API_KEY")
    except Exception:
        key = None

    if not key:
        key = st.sidebar.text_input(
            "Groq API Key",
            type="password",
            help="For local development, enter your key here.",
        )
    return key


def build_weight_milestones(profile):
    """Create transparent, approximate milestones for an adult goal."""
    current = profile["weight_kg"]
    target = profile.get("target_weight_kg", current)
    duration = duration_in_weeks(
        int(profile.get("duration_value", 8)),
        profile.get("duration_unit", "Weeks"),
    )
    steps = max(1, min(12, int(round(duration / 2))))
    milestones = []
    for index in range(1, steps + 1):
        fraction = index / steps
        milestones.append({
            "phase": f"Phase {index}",
            "week": round(duration * fraction),
            "weight": current + ((target - current) * fraction),
        })
    return milestones


def estimate_adult_gain_guidance(profile):
    """Return conservative educational estimates, not a prescription."""
    current = profile["weight_kg"]
    target = profile.get("target_weight_kg", current)
    weeks = duration_in_weeks(
        int(profile.get("duration_value", 8)),
        profile.get("duration_unit", "Weeks"),
    )
    weekly_rate = (target - current) / weeks if weeks > 0 else 0
    # A modest surplus estimate is shown only for a gradual adult goal.
    # It is capped and must not be treated as a medical prescription.
    surplus = 200 if 0 < weekly_rate <= 0.25 else None
    return {
        "weeks": weeks,
        "weekly_rate": weekly_rate,
        "estimated_surplus": surplus,
        "estimated_daily_energy": (
            profile["tdee"] + surplus if surplus is not None else None
        ),
    }


def generate_ai_plan(profile, api_key):
    """Generate the complete structured adult Desi nutrition plan with Groq."""
    if not api_key:
        raise ValueError(
            "Groq API key is missing. Add GROQ_API_KEY to Streamlit "
            "Secrets or enter it in the sidebar."
        )

    if profile.get("age", 0) < 18:
        raise ValueError("Personalized weight-gain plans are only available for adults.")

    client = Groq(api_key=api_key, timeout=60.0, max_retries=2)
    guidance = estimate_adult_gain_guidance(profile)
    milestones = build_weight_milestones(profile) if profile.get("target_weight_kg") else []
    milestone_text = "\n".join(
        f"- {item['phase']}: approximately week {item['week']}, "
        f"{item['weight']:.1f} kg (illustrative, not guaranteed)"
        for item in milestones
    ) or "No weight target supplied; focus on balanced maintenance nutrition."

    if guidance["estimated_daily_energy"] is not None:
        calorie_note = (
            f"Estimated starting daily energy for discussion: "
            f"{guidance['estimated_daily_energy']:.0f} kcal/day "
            f"(TDEE estimate plus a modest 200 kcal/day; not a prescription)."
        )
    else:
        calorie_note = (
            "Do not calculate or recommend a calorie surplus for this requested "
            "rate. Explain that the target may be too rapid and recommend a "
            "longer timeframe and registered dietitian review."
        )

    system_prompt = """
You are DesiFit, an evidence-informed Pakistani nutrition planning assistant.
Create a complete, practical report in simple English. Use Pakistani meal names,
affordable ingredients, sensible portions, and clear Markdown headings/tables.

SAFETY RULES:
- Only provide individualized calorie, macronutrient, or weight-gain estimates
  for adults aged 18 or older.
- Never encourage rapid weight gain, extreme calorie surpluses, or crash diets.
- Do not promise exact weight outcomes or body-shape changes.
- Explain that BMI, BMR, TDEE, calorie needs, and milestones are estimates.
- Avoid supplement prescriptions. Prioritize ordinary food and suggest a
  clinician/dietitian review where medical conditions, allergies, unexplained
  weight change, pregnancy, or medication may affect nutrition.
- Do not diagnose disease. Include a medical disclaimer.

REQUIRED OUTPUT: Do not merely summarize the profile. Actually provide all
sections below, with a full seven-day meal schedule and actionable details.
"""

    user_prompt = f"""
BUILD THE USER'S COMPLETE DESIFIT ADULT NUTRITION / WEIGHT-GAIN PLAN.

PROFILE
Gender: {profile['gender']}
Age: {profile['age']} years
Height: {profile['height_cm']:.1f} cm
Current weight: {profile['weight_kg']:.1f} kg
Activity: {profile['activity']}
BMI: {profile['bmi']:.2f} ({profile['category']})
Estimated BMR: {profile['bmr']:.0f} kcal/day
Estimated TDEE/maintenance: {profile['tdee']:.0f} kcal/day
Current food habits: {', '.join(profile['food_intake']) or 'Not specified'}
Goal: {profile.get('goal_type', 'Balanced nutrition and maintenance')}
Target weight: {profile.get('target_weight_kg', 'Not supplied')} kg
Plan duration: {profile.get('duration_label', 'Not supplied')}
Requested average change: {guidance['weekly_rate']:.2f} kg/week
{calorie_note}

ILLUSTRATIVE MILESTONES
{milestone_text}

REPORT SECTIONS (ALL REQUIRED)

1. PERSONAL PROFILE REVIEW
Explain BMI category, BMR and TDEE in plain language. Clarify limitations.

2. DAILY ENERGY AND MACRONUTRIENT GUIDANCE
State maintenance estimate. If the requested gain rate is gradual, discuss the
modest surplus estimate supplied above and explain it is only a starting
estimate to review with a dietitian. If the target is too fast, do not provide
an aggressive surplus; advise extending the duration. Give cautious adult
protein guidance (generally food-first, with individual needs varying), plus
carbohydrate and fat guidance as balanced proportions rather than false
precision. Mention that kidney, liver, metabolic, or other conditions require
professional advice before changing protein or calories.

3. COMPLETE PLAN FOR THE CHOSEN DURATION
Give a phase-by-phase schedule covering the entire requested duration. Include
each milestone supplied above as an illustrative checkpoint, not a guaranteed
result. Explain that the person should review trends and wellbeing rather than
force the scale to meet a date. If there is no target, give a maintenance habit
plan instead.

4. SEVEN-DAY DESI PAKISTANI MEAL PLAN
Provide a Markdown table with seven rows (Monday to Sunday) and these six
columns: Nashta; Mid-Morning Snack; Dopehar ka Khana; Shaam ki Chai/Snack;
Raat ka Khana; Before Bed (optional). Every day must have actual food choices
and approximate household portions. Include suitable variety from roti,
paratha, eggs, daal mash, chana, chicken/beef boti, dahi, milk, banana, dates,
almonds, peanuts, roasted chana, rice, vegetables, seasonal fruit, and a
homemade banana/date/almond shake where appropriate. Do not make every meal
fried or rely on ghee/sugar. Give lower-cost substitutions.

5. CURRENT FOOD INTAKE IMPROVEMENTS
Refer specifically to the foods the user selected. Explain what to keep,
what to add for variety/protein/fibre, and practical portion or preparation
changes. Do not shame food choices.

6. SHOPPING / PREPARATION GUIDE
Give a simple affordable weekly shopping list and 2-3 batch-preparation tips.

7. SUPPLEMENTS
Explain whether food alone may be sufficient. Do not assume a supplement is
needed. Discuss whey/creatine/multivitamins only in general terms and advise
professional review before use, especially with medical conditions or medicines.

8. DAILY ROUTINE AND TRACKING
Give practical hydration, sleep, and enjoyable activity advice. Suggest a
consistent, non-obsessive review approach and explain normal day-to-day
fluctuations.

9. MEDICAL DISCLAIMER
State clearly this is educational information, not diagnosis or treatment.

Use useful tables, realistic Pakistani examples, and enough detail that the
user can follow the plan. Do not omit the seven-day table or duration phases.
"""

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.45,
        max_tokens=7500,
    )

    if not response.choices:
        raise RuntimeError("The AI returned an empty response.")
    content = response.choices[0].message.content
    if not content or not content.strip():
        raise RuntimeError("The generated nutrition plan is empty.")
    return content


# ------------------------------------------------------------
# Animated SVG progress illustration
# ------------------------------------------------------------

def generate_progress_svg(current_weight=None, target_weight=None):
    """Animated abstract progress graphic; it does not predict body shape."""
    current_label = f"{current_weight:.1f} kg" if current_weight is not None else "Profile pending"
    target_label = f"{target_weight:.1f} kg" if target_weight is not None else "Goal not set"
    progress = 0
    if current_weight is not None and target_weight is not None and target_weight > 0:
        progress = 100
    return f"""
    <svg viewBox="0 0 760 250" width="100%" role="img"
         aria-label="Animated nutrition progress illustration"
         xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="desiGreen" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#34D399"/>
          <stop offset="100%" stop-color="#047857"/>
        </linearGradient>
      </defs>
      <rect x="5" y="5" width="750" height="240" rx="22" fill="#ECFDF5"/>
      <circle cx="105" cy="115" r="62" fill="#D1FAE5"/>
      <g class="orbit">
        <circle cx="105" cy="115" r="43" fill="none" stroke="#A7F3D0"
                stroke-width="5" stroke-dasharray="8 8"/>
        <path d="M105 82 C78 94 83 130 105 143 C127 130 132 94 105 82"
              fill="url(#desiGreen)"/>
        <path d="M105 133 V96 M105 112 L92 103 M105 119 L119 106"
              stroke="#FFFFFF" stroke-width="4" fill="none" stroke-linecap="round"/>
      </g>
      <text x="205" y="48" font-size="22" font-weight="bold" fill="#064E3B">
        Your Nutrition Progress Journey
      </text>
      <text x="205" y="83" font-size="14" fill="#475569">Current profile</text>
      <text x="205" y="108" font-size="21" font-weight="bold" fill="#047857">{current_label}</text>
      <text x="470" y="83" font-size="14" fill="#475569">Your selected goal</text>
      <text x="470" y="108" font-size="21" font-weight="bold" fill="#047857">{target_label}</text>
      <rect x="205" y="139" width="500" height="17" rx="9" fill="#D1FAE5"/>
      <rect x="205" y="139" width="500" height="17" rx="9" fill="url(#desiGreen)"
            class="flowbar"/>
      <text x="205" y="190" font-size="13" fill="#475569">
        Focus on regular meals, balanced nutrition, sleep and sustainable habits.
      </text>
      <text x="205" y="216" font-size="12" fill="#64748B">
        Illustrative progress graphic — not a prediction of appearance or outcome.
      </text>
      <style>
        .orbit {{ transform-origin:105px 115px; animation:orbit 7s linear infinite; }}
        .flowbar {{ transform-origin:205px 147px; animation:flow 2.8s ease-in-out infinite alternate; }}
        @keyframes orbit {{ from {{ transform:rotate(0deg); }} to {{ transform:rotate(360deg); }} }}
        @keyframes flow {{ from {{ opacity:.65; }} to {{ opacity:1; }} }}
      </style>
    </svg>
    """


# ------------------------------------------------------------
# Session state and reusable display functions
# ------------------------------------------------------------

def initialize_session_state():
    defaults = {
        "profile": None,
        "ai_plan": None,
        "habit_checks": {},
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def display_header():
    st.markdown(
        f'<div class="main-title">🍛 {APP_NAME}</div>'
        '<div class="main-subtitle">AI Weight Gain & Nutrition Planner'
        '<br>Your Pakistani food-based nutrition companion.</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="quote-banner">💚 “{random.choice(QUOTES)}”</div>',
        unsafe_allow_html=True,
    )


def display_sidebar():
    st.sidebar.title("🍛 DesiFit")
    st.sidebar.write(
        "Your nutrition companion for profile estimates, "
        "Pakistani meal ideas, and healthy lifestyle guidance."
    )
    st.sidebar.divider()
    st.sidebar.subheader("AI Configuration")
    api_key = get_groq_api_key()
    if api_key:
        st.sidebar.success("Groq API key available.")
    else:
        st.sidebar.warning("Add a Groq API key to generate AI plans.")
    st.sidebar.divider()
    st.sidebar.caption(
        "Educational information only. Not a substitute for "
        "individualized medical or dietetic advice."
    )
    return api_key


# ------------------------------------------------------------
# Tab 1: Profile and BMI
# ------------------------------------------------------------

def display_profile_form():
    st.subheader("📊 Your Personal Profile")
    st.write("Enter your details to calculate adult BMI and energy estimates.")

    left, right = st.columns(2)

    with left:
        gender = st.selectbox("Gender", ["Male", "Female"])
        age = st.number_input("Age (years)", 5, 100, 25, 1)
        height_unit = st.selectbox("Height Unit", ["cm", "ft/in"])

        if height_unit == "cm":
            height_cm = st.number_input(
                "Height (cm)", 100.0, 230.0, 170.0, 0.5
            )
        else:
            feet_col, inch_col = st.columns(2)
            with feet_col:
                feet = st.number_input("Feet", 3, 7, 5, 1)
            with inch_col:
                inches = st.number_input("Inches", 0, 11, 7, 1)
            height_cm = feet_inches_to_cm(feet, inches)

    with right:
        weight_unit = st.selectbox("Weight Unit", ["kg", "lbs"])
        weight_input = st.number_input(
            "Current Weight", 20.0, 300.0, 65.0, 0.5
        )
        activity = st.selectbox("Activity Level", list(ACTIVITY_LEVELS))

    st.markdown("### 🍛 Current Daily Food Intake")
    food_intake = st.multiselect(
        "Select foods you regularly consume",
        DESI_FOODS,
        default=["Roti / Chapati", "Daal Chawal", "Milk"],
    )
    other_foods = st.text_input(
        "Other foods (optional)",
        placeholder="For example: fish, vegetables, dates",
    )
    if other_foods.strip():
        food_intake += [
            item.strip() for item in other_foods.split(",") if item.strip()
        ]

    if st.button("Calculate My Nutrition Profile", use_container_width=True):
        weight_kg = convert_weight_to_kg(weight_input, weight_unit)
        if height_cm <= 0 or weight_kg <= 0:
            st.error("Please enter valid height and weight.")
            return

        profile = {
            "gender": gender,
            "age": int(age),
            "height_cm": float(height_cm),
            "weight_kg": float(weight_kg),
            "activity": activity,
            "food_intake": food_intake,
        }

        if age >= 18:
            bmi = calculate_bmi(weight_kg, height_cm)
            bmr = calculate_bmr(age, gender, weight_kg, height_cm)
            profile.update({
                "bmi": bmi,
                "category": get_bmi_category(bmi),
                "bmr": bmr,
                "tdee": calculate_tdee(bmr, activity),
            })

        st.session_state.profile = profile
        st.session_state.ai_plan = None
        st.rerun()


def display_target_inputs(profile):
    st.markdown("### 🎯 Your Nutrition Goal")
    col1, col2 = st.columns(2)

    with col1:
        target_unit = st.selectbox("Target Weight Unit", ["kg", "lbs"])
        target_value = st.number_input(
            "Desired Target Weight",
            min_value=20.0,
            max_value=300.0,
            value=min(300.0, profile["weight_kg"] + 3.0),
            step=0.5,
        )

    with col2:
        duration_unit = st.selectbox("Plan Duration Unit", ["Weeks", "Months"])
        duration = st.number_input(
            "Plan Duration", min_value=1, max_value=24, value=8, step=1
        )

    target_kg = convert_weight_to_kg(target_value, target_unit)
    weeks = duration_in_weeks(duration, duration_unit)

    if target_kg <= profile["weight_kg"]:
        st.warning("For a weight-gain goal, target weight must exceed current weight.")
        return

    weekly_change = (target_kg - profile["weight_kg"]) / weeks
    st.write(f"Requested change: **{weekly_change:.2f} kg per week**")

    if weekly_change > 0.25:
        st.warning(
            "This is a relatively rapid target. Consider a longer timeframe "
            "and discuss an appropriate goal with a registered dietitian. "
            "DesiFit will not prescribe an aggressive calorie surplus."
        )
    else:
        st.info("A gradual approach is preferable; actual changes will vary.")

    if st.button("Save My Nutrition Goal", use_container_width=True):
        profile["target_weight_kg"] = target_kg
        profile["duration_label"] = f"{duration} {duration_unit}"
        profile["duration_value"] = int(duration)
        profile["duration_unit"] = duration_unit
        profile["goal_type"] = "Gradual adult weight gain"
        st.session_state.profile = profile
        st.session_state.ai_plan = None
        st.success("Your nutrition goal has been saved.")


def display_bmi_results():
    profile = st.session_state.profile
    if not profile:
        st.info("Complete your profile and calculate your nutrition information first.")
        return

    if profile["age"] < 18:
        st.markdown(
            """
            <div class="status-info">
              <b>Growing teenager</b><br><br>
              Adult BMI categories and calorie-based weight targets are not
              appropriate for people under 18. A healthcare professional can
              assess growth using age- and sex-specific growth charts.
              Focus on regular balanced meals, adequate sleep, enjoyable
              activity, and overall wellbeing.
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    bmi = profile["bmi"]
    category = profile["category"]

    st.markdown("### Your Adult BMI Results")
    c1, c2, c3 = st.columns(3)
    c1.metric("Your BMI", f"{bmi:.2f}")
    c2.metric("BMI Category", category)
    c3.metric("Current Weight", f"{profile['weight_kg']:.1f} kg")

    if category == "Underweight":
        minimum = healthy_minimum_weight(profile["height_cm"])
        st.markdown(
            f"""
            <div class="status-warning">
              <b>Below the standard adult BMI reference range</b><br><br>
              Your BMI is below 18.5. The lower boundary of the adult BMI
              reference range corresponds to approximately
              <b>{minimum:.1f} kg</b> at your height. Consider discussing
              unexplained low weight with a healthcare professional.
            </div>
            """,
            unsafe_allow_html=True,
        )
        display_target_inputs(profile)

    elif category == "Normal Weight":
        st.markdown(
            """
            <div class="status-success">
              <b>Your BMI is within the standard adult reference range.</b><br><br>
              Your BMI is normal! If you still want to gain weight or muscle,
              enter a desired target and timeframe below. A gradual approach
              is preferable.
            </div>
            """,
            unsafe_allow_html=True,
        )
        display_target_inputs(profile)

    else:
        st.markdown(
            """
            <div class="status-warning">
              <b>Your BMI is above the standard adult reference range.</b><br><br>
              Aggressive weight gain is not recommended. DesiFit can provide
              balanced nutrition and maintenance guidance. Consider consulting
              a registered dietitian before changing your weight.
            </div>
            """,
            unsafe_allow_html=True,
        )
        profile["goal_type"] = "Balanced nutrition and maintenance"
        profile.pop("target_weight_kg", None)
        profile.pop("duration_label", None)
        st.session_state.profile = profile


def display_profile_summary():
    profile = st.session_state.profile
    if not profile:
        return

    st.markdown("### Saved Profile Summary")
    c1, c2, c3 = st.columns(3)
    c1.metric("Age", f"{profile['age']} years")
    c2.metric("Height", f"{profile['height_cm']:.1f} cm")
    c3.metric("Current Weight", f"{profile['weight_kg']:.1f} kg")

    if profile["age"] >= 18:
        c4, c5 = st.columns(2)
        c4.metric("Estimated BMR", f"{profile['bmr']:.0f} kcal/day")
        c5.metric("Estimated TDEE", f"{profile['tdee']:.0f} kcal/day")


# ------------------------------------------------------------
# Tab 2: AI meal plan
# ------------------------------------------------------------

def display_ai_plan(api_key):
    st.subheader("🍛 AI-Powered Desi Pakistani Weight-Gain Plan")
    profile = st.session_state.profile

    if not profile:
        st.info("First complete your profile in the Profile & BMI Check tab.")
        return
    if profile["age"] < 18:
        st.markdown(
            """
            <div class="status-info">
              Personalized weight-gain targets, calorie surpluses and adult
              macronutrient prescriptions are unavailable for users under 18.
              Focus on varied, regular meals and consult a qualified healthcare
              professional for individual growth or nutrition concerns.
            </div>
            """,
            unsafe_allow_html=True,
        )
        return
    if not profile.get("goal_type"):
        st.info("Save your nutrition goal in the Profile & BMI Check tab first.")
        return
    if profile["goal_type"] == "Gradual adult weight gain" and not profile.get("target_weight_kg"):
        st.warning("Please save your target weight and duration first.")
        return

    st.markdown("### Your plan includes")
    features = st.columns(3)
    features[0].markdown("**1. Energy & macros**\n\nBMR, TDEE and cautious adult nutrition estimates.")
    features[1].markdown("**2. Full duration plan**\n\nPhases and illustrative weight milestones.")
    features[2].markdown("**3. Seven-day menu**\n\nSix Pakistani meal occasions per day.")

    if profile.get("target_weight_kg"):
        guidance = estimate_adult_gain_guidance(profile)
        st.markdown("### Goal overview")
        a, b, c, d = st.columns(4)
        a.metric("Maintenance estimate", f"{profile['tdee']:.0f} kcal/day")
        b.metric("Target weight", f"{profile['target_weight_kg']:.1f} kg")
        c.metric("Requested duration", profile.get("duration_label", "—"))
        d.metric("Requested weekly change", f"{guidance['weekly_rate']:.2f} kg")
        if guidance["estimated_daily_energy"] is not None:
            st.info(
                f"For a gradual requested rate, the app uses an illustrative "
                f"starting estimate of about {guidance['estimated_daily_energy']:.0f} "
                f"kcal/day (maintenance estimate plus 200 kcal). This is not a "
                f"medical prescription; actual needs vary."
            )
        else:
            st.warning(
                "The requested timeline is relatively ambitious. The AI report "
                "will not recommend an aggressive surplus; consider extending "
                "the timeframe and seeking dietitian guidance."
            )
        st.markdown("### Illustrative plan milestones")
        for item in build_weight_milestones(profile):
            st.write(
                f"**{item['phase']} — around week {item['week']}:** "
                f"{item['weight']:.1f} kg (illustrative, not guaranteed)"
            )

    st.divider()
    if st.button("🍛 Generate My Complete Weight-Gain Plan", use_container_width=True):
        try:
            with st.spinner("Groq AI is building your full Desi meal and progress plan..."):
                st.session_state.ai_plan = generate_ai_plan(profile, api_key)
        except ValueError as error:
            st.error(str(error))
        except Exception as error:
            st.error(
                "Unable to generate the plan. Check your Groq API key, "
                "internet connection, and Groq account limits."
            )
            st.caption(f"Technical details: {str(error)[:300]}")

    if st.session_state.ai_plan:
        st.divider()
        st.markdown("## Your Complete DesiFit Report")
        st.markdown(st.session_state.ai_plan)


# ------------------------------------------------------------
# Tab 3: Visual progress and tips
# ------------------------------------------------------------

def display_progress_tab():
    st.subheader("💪 Visual Progress & Healthy Tips")
    profile = st.session_state.profile
    current = profile.get("weight_kg") if profile else None
    target = profile.get("target_weight_kg") if profile else None
    st.write(
        "Track nutrition habits and plan milestones. The animated visual is "
        "an abstract progress illustration, not a body-shape simulation."
    )
    components.html(
        f"""
        <!DOCTYPE html><html><body style="margin:0;padding:0;background:#F8FAFC;font-family:Arial">
        {generate_progress_svg(current, target)}
        </body></html>
        """,
        height=260,
        scrolling=False,
    )

    if profile and profile.get("age", 0) >= 18:
        st.markdown("### Your saved progress details")
        c1, c2, c3 = st.columns(3)
        c1.metric("Current weight", f"{profile['weight_kg']:.1f} kg")
        if target is not None:
            c2.metric("Selected target", f"{target:.1f} kg")
            c3.metric("Plan duration", profile.get("duration_label", "—"))
            st.caption(
                "A target is a planning reference, not a guarantee. Do not "
                "force weight changes to meet a deadline."
            )
        else:
            c2.metric("BMI category", profile.get("category", "—"))
            c3.metric("Activity", profile.get("activity", "—"))
    elif profile:
        st.info("For users under 18, this dashboard focuses on habits rather than weight targets.")

    st.markdown("### 🌱 Your Daily Health Checklist")
    habits = [
        "Eat regular, balanced meals.",
        "Include protein-rich foods in meals.",
        "Eat seasonal fruits and vegetables.",
        "Drink water throughout the day.",
        "Get adequate and consistent sleep.",
        "Include enjoyable physical activity.",
        "Limit excessive sugary drinks.",
        "Maintain consistent eating habits.",
    ]
    completed = 0
    left, right = st.columns(2)
    for index, habit in enumerate(habits):
        target_col = left if index % 2 == 0 else right
        with target_col:
            if st.checkbox(habit, key=f"habit_{index}"):
                completed += 1
    st.divider()
    st.markdown("### Daily Habit Progress")
    st.progress(completed / len(habits))
    st.write(f"You completed {completed} out of {len(habits)} healthy habits.")

    st.markdown("### 🥗 Affordable Pakistani Nutrition Ideas")
    tips = [
        ("Eggs", "An affordable source of high-quality protein."),
        ("Daal and Chana", "Provide protein, carbohydrates, and dietary fibre."),
        ("Milk and Dahi", "Provide protein and calcium."),
        ("Bananas and Dates", "Convenient sources of energy and carbohydrates."),
        ("Peanuts and Almonds", "Provide unsaturated fats and additional nutrients."),
        ("Seasonal Vegetables", "Help provide vitamins, minerals, and fibre."),
        ("Chicken and Fish", "Provide high-quality protein."),
        ("Roti and Rice", "Provide energy through carbohydrates."),
    ]
    for title, description in tips:
        with st.expander(title):
            st.write(description)

    st.markdown("### Important Health Advice")
    st.markdown(
        """
        - Avoid extreme dietary changes.
        - Do not rely on supplements as meal replacements.
        - Discuss persistent appetite or weight changes with a qualified
          healthcare professional.
        - Consider allergies, medical conditions, and dietary restrictions
          before following a meal plan.
        """
    )


# ------------------------------------------------------------
# Main application
# ------------------------------------------------------------

def main():
    initialize_session_state()
    load_custom_css()
    display_header()
    api_key = display_sidebar()

    tab1, tab2, tab3 = st.tabs([
        "📊 Profile & BMI Check",
        "🍛 Desi Weight Gain Plan",
        "💪 Visual Transformation & Tips",
    ])

    with tab1:
        display_profile_form()
        st.divider()
        if st.session_state.profile:
            display_profile_summary()
            st.divider()
            display_bmi_results()

    with tab2:
        display_ai_plan(api_key)

    with tab3:
        display_progress_tab()

    st.divider()
    st.markdown(
        """
        <div class="footer">
          <b>DesiFit</b> | AI Weight Gain & Nutrition Planner<br><br>
          Built with Python, Streamlit, and Groq AI.<br>
          Educational information only; not a substitute for individualized
          medical or dietetic advice.
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
