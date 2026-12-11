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


def generate_ai_plan(profile, api_key):
    if not api_key:
        raise ValueError(
            "Groq API key is missing. Add GROQ_API_KEY to Streamlit "
            "Secrets or enter it in the sidebar."
        )

    client = Groq(api_key=api_key, timeout=60.0, max_retries=2)

    system_prompt = """
You are DesiFit, an evidence-informed Pakistani nutrition assistant.
Write practical, affordable guidance in simple English with familiar
Pakistani food names. This is educational information, not medical care.

Safety requirements:
- Only provide individualized calorie or weight-management estimates
  for adults aged 18 or older.
- Do not prescribe rapid weight gain, extreme calorie surpluses, crash
  diets, or unsafe supplement use.
- Treat BMR, TDEE, and weight projections as estimates, not prescriptions.
- Prioritize ordinary foods and ask users to account for allergies,
  medical conditions, and dietary restrictions.
- Do not diagnose disease or promise a particular body shape.
- Include a brief medical disclaimer.
"""

    goal_details = (
        f"Target weight: {profile.get('target_weight_kg', 'Not supplied')} kg\n"
        f"Duration: {profile.get('duration_label', 'Not supplied')}\n"
        f"Goal: {profile.get('goal_type', 'Balanced nutrition')}"
    )

    user_prompt = f"""
Prepare a personalized Desi Pakistani nutrition report.

PROFILE
Gender: {profile['gender']}
Age: {profile['age']} years
Height: {profile['height_cm']:.1f} cm
Current weight: {profile['weight_kg']:.1f} kg
Activity: {profile['activity']}
BMI: {profile['bmi']:.2f} ({profile['category']})
Estimated BMR: {profile['bmr']:.0f} kcal/day
Estimated TDEE: {profile['tdee']:.0f} kcal/day

CURRENT FOOD HABITS
{', '.join(profile['food_intake']) or 'Not specified'}

GOAL
{goal_details}

REPORT REQUIREMENTS
1. Profile summary and explanation of estimated BMR and TDEE.
2. Appropriate energy and macronutrient guidance. Do not prescribe an
   aggressive surplus. Explain that actual needs vary.
3. A seven-day Pakistani meal plan with Nashta, mid-morning snack,
   Dopehar ka Khana, Shaam ki Chai/Snack, Raat ka Khana, and optional
   before-bed food. Include practical portions and affordable alternatives.
4. Suggestions to improve the user's current food habits.
5. Supplement guidance only where there may be a genuine dietary need.
   Prioritize whole foods and recommend professional advice before use.
6. Sleep, hydration, and enjoyable physical activity guidance.
7. A brief medical disclaimer.

Use foods such as roti, paratha, eggs, daal mash, chana, chicken or beef
boti, dahi, milk, banana, dates, almonds, peanuts, roasted chana,
seasonal vegetables, and homemade banana/date shakes where appropriate.
Use clear headings and readable Markdown tables where helpful.
"""

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.5,
        max_tokens=6000,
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

def generate_progress_svg():
    return """
    <svg viewBox="0 0 700 220" width="100%"
         xmlns="http://www.w3.org/2000/svg">
      <rect x="5" y="5" width="690" height="210" rx="18" fill="#ECFDF5"/>
      <circle cx="100" cy="105" r="48" fill="#D1FAE5"/>
      <g class="pulse">
        <path d="M100 75 C65 90 72 130 100 140 C128 130 135 90 100 75"
              fill="#059669"/>
        <path d="M100 130 V88 M100 105 L85 95 M100 113 L116 100"
              stroke="#FFFFFF" stroke-width="4" fill="none"
              stroke-linecap="round"/>
      </g>
      <text x="190" y="45" font-size="20" font-weight="bold" fill="#064E3B">
        Healthy Habits, Consistent Progress
      </text>
      <text x="190" y="83" font-size="13" fill="#475569">Balanced Nutrition</text>
      <rect x="190" y="95" width="440" height="13" rx="7" fill="#D1FAE5"/>
      <rect x="190" y="95" width="350" height="13" rx="7" fill="#10B981"
            class="bar1"/>
      <text x="190" y="135" font-size="13" fill="#475569">Daily Activity</text>
      <rect x="190" y="147" width="440" height="13" rx="7" fill="#D1FAE5"/>
      <rect x="190" y="147" width="310" height="13" rx="7" fill="#059669"
            class="bar2"/>
      <style>
        .pulse { transform-origin: 100px 105px; animation: pulse 2s infinite; }
        .bar1 { animation: grow1 2s ease-in-out infinite alternate; }
        .bar2 { animation: grow2 2.5s ease-in-out infinite alternate; }
        @keyframes pulse {
          0%,100% { transform: scale(1); }
          50% { transform: scale(1.08); }
        }
        @keyframes grow1 { from { width:320px; } to { width:350px; } }
        @keyframes grow2 { from { width:280px; } to { width:310px; } }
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
    st.subheader("🍛 AI-Powered Desi Pakistani Nutrition Plan")
    profile = st.session_state.profile

    if not profile:
        st.info("First complete your profile in the Profile & BMI Check tab.")
        return

    if profile["age"] < 18:
        st.markdown(
            """
            <div class="status-info">
              Personalized weight-gain and calorie prescriptions are disabled
              for users under 18. Focus on varied meals containing grains,
              vegetables, fruits, and protein foods, and seek advice from a
              qualified healthcare professional if concerned about growth.
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    if not profile.get("goal_type"):
        st.info("Save your nutrition goal in the Profile & BMI Check tab first.")
        return

    if (
        profile["goal_type"] == "Gradual adult weight gain"
        and not profile.get("target_weight_kg")
    ):
        st.warning("Please save your target weight and duration first.")
        return

    st.write(
        "Your report includes estimated energy needs, macronutrient guidance, "
        "a seven-day Pakistani meal plan, food-habit improvements, and "
        "supplement considerations."
    )

    if st.button("🍛 Generate My Complete Nutrition Plan", use_container_width=True):
        try:
            with st.spinner("DesiFit AI is preparing your Pakistani meal plan..."):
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
        st.markdown("## Your DesiFit Nutrition Report")
        st.markdown(st.session_state.ai_plan)


# ------------------------------------------------------------
# Tab 3: Visual progress and tips
# ------------------------------------------------------------

def display_progress_tab():
    st.subheader("💪 Visual Progress & Healthy Tips")
    st.write(
        "This animated illustration represents consistent healthy habits; "
        "it does not predict body shape or physical appearance."
    )

    components.html(
        f"""
        <!DOCTYPE html>
        <html>
        <body style="margin:0;padding:0;background:#F8FAFC;font-family:Arial">
          {generate_progress_svg()}
        </body>
        </html>
        """,
        height=230,
        scrolling=False,
    )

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
        - Consider food allergies, medical conditions, and dietary restrictions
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
