"""DesiFit 2.0 — bilingual Pakistani food planner.

Dependencies: Streamlit only. AI providers and PDF export use Python stdlib.
Set GROQ_API_KEY and/or GEMINI_API_KEY in Streamlit Secrets.
"""
from __future__ import annotations

import json
import textwrap
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any

import streamlit as st

st.set_page_config(page_title="DesiFit 2.0 | Pakistani Nutrition Planner", page_icon="🥗", layout="wide")

APP_VERSION = "2.0.0"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
GROQ_MODEL_DEFAULT = "llama-3.3-70b-versatile"
GEMINI_MODEL_DEFAULT = "gemini-2.0-flash"

# Approximate values for the stated household serving. Values vary by recipe,
# cooking method, brand and portion. These are educational reference estimates.
DATA_DIR = Path(__file__).parent / "data"

def load_json_data(filename: str, fallback: Any) -> Any:
    try:
        with (DATA_DIR / filename).open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError):
        return fallback

FOODS = load_json_data("pakistani_foods.json", [])
WEEK_MENU = load_json_data("weekly_menu.json", {})


# The default seven-day menu is maintained in data/weekly_menu.json. AI may
# explain it, but it does not generate nutrient values.


SWAPS = {
"Grain / roti / rice": ["Whole-wheat roti", "Cooked basmati rice", "Oats porridge", "Plain paratha (occasionally)"],
"Protein food": ["Boiled egg", "Mixed daal", "Boiled chana", "Chicken karahi (less oil)", "Grilled fish", "Plain dahi"],
"Fruit": ["Banana", "Apple", "Seasonal fruit", "Dates"],
"Dairy": ["Milk", "Plain dahi", "Plain salted lassi"],
"Vegetables": ["Cooked seasonal vegetables", "Fresh salad", "Aloo bhujia (light oil)"],
}

TEXT = {
"English": {"tagline":"Practical Pakistani food ideas, nutrition education and healthy habits.","profile":"Profile & safety","planner":"7-day meal planner","foods":"Food database","swap":"Food substitutions","grocery":"Grocery list","habits":"Habits & progress","settings":"AI & settings","language":"Language","age":"Age (years)","save":"Save profile","adult":"Adult profile","minor":"Teen profile","adult_note":"Adult estimates are educational only. BMI, BMR and TDEE are not diagnoses or prescriptions.","minor_note":"For people under 18, DesiFit does not calculate BMI, BMR, TDEE, calorie targets, weight targets or personalized macro targets. It provides general balanced-meal ideas and habit education only.","generate":"Ask AI to explain this week's menu","provider":"AI provider order","both":"Groq first, Gemini fallback","gemfirst":"Gemini first, Groq fallback","groq":"Groq only","gemini":"Gemini only","api_missing":"Add one or both API keys in Streamlit Secrets to enable AI. The planner works without AI.","download":"Download meal plan PDF","allergy":"Allergies / foods to avoid (optional)","vegetarian":"Vegetarian meals","meal_note":"Menu is a general example. Adjust to appetite, culture, availability and any professional advice.","habit_title":"Today's healthy habits","habit_help":"Tick the habits you completed. This tracker is temporary to this browser session unless you export it.","profile_saved":"Profile saved.","age_required":"Enter your age to continue.","serving":"Serving","category":"Category","search":"Search foods","show_nutrition":"Show approximate nutrition (adults only)","select_food":"Choose a food","replacement":"Suggested alternatives","build_list":"Build grocery list","pdf_note":"PDF export uses English text for reliable font compatibility; Urdu remains available in the app."},
"اردو": {"tagline":"پاکستانی کھانوں کے عملی مشورے، غذائیت کی معلومات اور صحت مند عادات۔","profile":"پروفائل اور حفاظت","planner":"سات دن کا کھانے کا منصوبہ","foods":"غذائی معلومات","swap":"متبادل غذائیں","grocery":"راشن کی فہرست","habits":"عادات اور پیش رفت","settings":"اے آئی اور ترتیبات","language":"زبان","age":"عمر (سال)","save":"پروفائل محفوظ کریں","adult":"بالغ پروفائل","minor":"نوعمر پروفائل","adult_note":"بالغ افراد کے اعدادوشمار صرف تعلیمی اندازے ہیں، طبی تشخیص یا نسخہ نہیں۔","minor_note":"18 سال سے کم عمر افراد کے لیے BMI، BMR، TDEE، کیلوریز، وزن یا میکروز کے ذاتی اہداف نہیں دکھائے جاتے۔ صرف عمومی متوازن غذا اور صحت مند عادات کی رہنمائی دی جاتی ہے۔","generate":"اس ہفتے کے مینو کی اے آئی سے وضاحت لیں","provider":"اے آئی فراہم کنندہ کی ترتیب","both":"پہلے Groq، پھر Gemini","gemfirst":"پہلے Gemini، پھر Groq","groq":"صرف Groq","gemini":"صرف Gemini","api_missing":"اے آئی کے لیے Streamlit Secrets میں ایک یا دونوں API keys شامل کریں۔ مینو اے آئی کے بغیر بھی کام کرتا ہے۔","download":"کھانے کے منصوبے کی PDF حاصل کریں","allergy":"الرجی یا پرہیز والی غذائیں (اختیاری)","vegetarian":"صرف سبزیوں پر مبنی کھانے","meal_note":"یہ عمومی مثال ہے۔ بھوک، دستیابی، ثقافت اور ماہر کی ہدایات کے مطابق تبدیلی کریں۔","habit_title":"آج کی صحت مند عادات","habit_help":"مکمل عادات پر نشان لگائیں۔ براؤزر سیشن ختم ہونے پر یہ عارضی ریکارڈ ختم ہو سکتا ہے۔","profile_saved":"پروفائل محفوظ ہوگیا۔","age_required":"جاری رکھنے کے لیے عمر درج کریں۔","serving":"مقدار","category":"قسم","search":"غذا تلاش کریں","show_nutrition":"تقریبی غذائی معلومات دکھائیں (صرف بالغ افراد)","select_food":"غذا منتخب کریں","replacement":"متبادل تجاویز","build_list":"راشن کی فہرست بنائیں","pdf_note":"PDF میں فونٹ کی مطابقت کے لیے انگریزی متن ہوگا؛ ایپ میں اردو دستیاب ہے۔"}
}


def tr(key: str) -> str:
    lang = st.session_state.get("language", "English")
    return TEXT.get(lang, TEXT["English"]).get(key, TEXT["English"].get(key, key))


def get_secret(name: str) -> str:
    try:
        return str(st.secrets.get(name, "") or "").strip()
    except Exception:
        return ""


def call_groq(api_key: str, prompt: str, model: str) -> str:
    payload = {"model": model, "messages": [
        {"role":"system","content":"You are DesiFit, an evidence-informed Pakistani food education assistant. Use only the food list supplied by the app. Do not invent precise nutrient data. Never diagnose or prescribe. For under-18 users, provide general balanced-eating guidance only; no calorie, weight, BMI, BMR, TDEE or macro targets. Be concise, practical, culturally relevant, and mention allergies and professional advice when relevant."},
        {"role":"user","content":prompt}], "temperature":0.4, "max_tokens":1800}
    req = urllib.request.Request(GROQ_URL, data=json.dumps(payload).encode(), headers={"Authorization":f"Bearer {api_key}","Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=45) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"].strip()


def call_gemini(api_key: str, prompt: str, model: str) -> str:
    url = GEMINI_URL.format(model=urllib.parse.quote(model, safe="-._"), key=urllib.parse.quote(api_key, safe=""))
    payload = {"contents":[{"parts":[{"text":("You are DesiFit, an evidence-informed Pakistani food education assistant. Use only supplied food data. Do not invent precise nutrient data. Never diagnose or prescribe. For under-18 users, give general balanced-eating guidance only; no calorie, weight, BMI, BMR, TDEE or macro targets. Be concise, practical and culturally relevant.\n\n" + prompt)}]}],"generationConfig":{"temperature":0.4,"maxOutputTokens":1800}}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=45) as response:
        data = json.loads(response.read().decode("utf-8"))
    return "".join(part.get("text", "") for part in data["candidates"][0]["content"]["parts"]).strip()


def generate_ai_explanation(prompt: str, order: str, groq_key: str, gemini_key: str, groq_model: str, gemini_model: str) -> tuple[str, str]:
    providers = []
    if order == "Groq first, Gemini fallback":
        providers = [("Groq", groq_key, call_groq, groq_model), ("Gemini", gemini_key, call_gemini, gemini_model)]
    elif order == "Gemini first, Groq fallback":
        providers = [("Gemini", gemini_key, call_gemini, gemini_model), ("Groq", groq_key, call_groq, groq_model)]
    elif order == "Groq only":
        providers = [("Groq", groq_key, call_groq, groq_model)]
    else:
        providers = [("Gemini", gemini_key, call_gemini, gemini_model)]
    errors = []
    for name, key, fn, model in providers:
        if not key:
            errors.append(f"{name}: API key not configured")
            continue
        try:
            result = fn(key, prompt, model)
            if result:
                return result, name
            errors.append(f"{name}: empty response")
        except Exception as exc:
            errors.append(f"{name}: {str(exc)[:180]}")
    raise RuntimeError("No AI provider succeeded. " + " | ".join(errors))


def food_by_name(name: str) -> dict[str, Any] | None:
    for food in FOODS:
        if food["en"].lower() == name.lower() or food["ur"] == name:
            return food
    return None


def build_menu(vegetarian: bool, avoid_text: str) -> dict[str, list[str]]:
    menu = {day: list(meals) for day, meals in WEEK_MENU.items()}
    if vegetarian:
        replacements = {"chicken karahi + rice + vegetables":"mixed daal + rice + vegetables",
                        "fish + rice + vegetables":"chana + rice + vegetables",
                        "chicken + roti + salad":"daal + roti + salad",
                        "fish or chicken + roti + salad":"chana + roti + salad",
                        "chicken vegetable rice":"vegetable and daal rice"}
        for day, meals in menu.items():
            menu[day] = [replacements.get(m, m) for m in meals]
    avoid = [x.strip().lower() for x in avoid_text.split(",") if x.strip()]
    if avoid:
        for day, meals in menu.items():
            menu[day] = ["Choose an allergy-safe alternative from the food database" if any(a in meal.lower() for a in avoid) else meal for meal in meals]
    return menu


def create_pdf(title: str, menu: dict[str, list[str]], notes: str = "") -> bytes:
    """Small dependency-free PDF writer. Uses built-in Helvetica; English content."""
    lines = [title, "DesiFit 2.0 | General meal-planning education", "", "This is a general example, not medical advice.", "Adapt meals for allergies, medical needs and professional guidance.", ""]
    for day, meals in menu.items():
        lines.append(day)
        for idx, meal in enumerate(meals, 1):
            lines.append(f"  {idx}. {meal}")
        lines.append("")
    if notes:
        lines.extend(["Notes:", notes[:500]])
    wrapped = []
    for line in lines:
        wrapped.extend(textwrap.wrap(line, width=88) or [""])
    pages = [wrapped[i:i+48] for i in range(0, len(wrapped), 48)] or [[]]
    objects = []
    page_ids = []
    font_id = 3
    next_id = 4
    page_objs = []
    for page_lines in pages:
        stream = ["BT", "/F1 10 Tf", "50 790 Td", "14 TL"]
        for line in page_lines:
            safe = line.encode("latin-1", "replace").decode("latin-1")
            safe = safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            stream.append(f"({safe}) Tj")
            stream.append("T*")
        stream.append("ET")
        content = "\n".join(stream).encode("latin-1")
        content_id = next_id; next_id += 1
        page_id = next_id; next_id += 1
        objects.append((content_id, b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"\nendstream"))
        page_objs.append((page_id, content_id))
    pages_id = next_id; next_id += 1
    for page_id, content_id in page_objs:
        objects.append((page_id, f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>".encode()))
    objects.extend([(1, b"<< /Type /Catalog /Pages " + str(pages_id).encode() + b" 0 R >>"),
                    (2, f"<< /Type /Pages /Kids [{' '.join(str(pid)+' 0 R' for pid,_ in page_objs)}] /Count {len(page_objs)} >>".encode()),
                    (3, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")])
    objects.sort(key=lambda item: item[0])
    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj_id, body in objects:
        offsets.append(len(output))
        output.extend(f"{obj_id} 0 obj\n".encode() + body + b"\nendobj\n")
    xref = len(output)
    max_id = max(obj_id for obj_id, _ in objects)
    output.extend(f"xref\n0 {max_id+1}\n0000000000 65535 f \n".encode())
    by_id = {obj_id: offset for (obj_id, _), offset in zip(objects, offsets[1:])}
    for obj_id in range(1, max_id+1):
        output.extend(f"{by_id.get(obj_id,0):010d} 00000 n \n".encode())
    output.extend(f"trailer\n<< /Size {max_id+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return bytes(output)


def inject_css() -> None:
    st.markdown("""<style>
    .block-container{padding-top:1.6rem;max-width:1400px}
    [data-testid="stSidebar"]{background:#f7faf8}
    .hero{padding:1.4rem 1.6rem;border-radius:18px;background:linear-gradient(120deg,#064e3b,#059669);color:white;margin-bottom:1rem}
    .hero h1{color:white!important;margin:0;font-size:2.4rem}
    .hero p{color:#d1fae5;margin:.4rem 0 0}
    .soft-card{padding:1rem;border:1px solid #e2e8f0;border-radius:14px;background:white}
    div[data-testid="stMetric"]{background:white;border:1px solid #e5e7eb;padding:12px;border-radius:12px}
    </style>""", unsafe_allow_html=True)


def render_profile() -> None:
    st.subheader(tr("profile"))
    st.caption("DesiFit asks for age first so age-appropriate safeguards can be applied.")
    with st.form("profile_form"):
        age = st.number_input(tr("age"), min_value=5, max_value=100, value=int(st.session_state.get("age", 13)), step=1)
        food_pref = st.selectbox("Food preference", ["No preference", "Vegetarian", "Egg-friendly vegetarian"])
        allergies = st.text_input(tr("allergy"), value=st.session_state.get("allergies", ""), placeholder="e.g. peanuts, milk")
        submitted = st.form_submit_button(tr("save"), use_container_width=True)
    if submitted:
        st.session_state.age = int(age)
        st.session_state.food_pref = food_pref
        st.session_state.allergies = allergies
        st.success(tr("profile_saved"))
    if "age" in st.session_state:
        if st.session_state.age < 18:
            st.info(tr("minor_note"))
            st.markdown("**General guidance:** Eat regular meals, include a variety of grains, pulses, fruit, vegetables and protein foods, drink water, and seek advice from a parent/guardian and qualified health professional for individual concerns.")
        else:
            st.success(tr("adult_note"))
            st.caption("The following estimates are shown only for adults and are not used to set a target weight or prescribe a diet.")
            with st.form("adult_metrics_form"):
                c1, c2, c3 = st.columns(3)
                height_cm = c1.number_input("Height (cm)", min_value=100.0, max_value=230.0, value=float(st.session_state.get("height_cm", 170.0)), step=0.5)
                weight_kg = c2.number_input("Weight (kg)", min_value=30.0, max_value=300.0, value=float(st.session_state.get("weight_kg", 70.0)), step=0.5)
                sex = c3.selectbox("Mifflin-St Jeor equation input", ["Male", "Female"], index=0 if st.session_state.get("sex", "Male") == "Male" else 1)
                activity = st.selectbox("Typical activity level", ["Sedentary", "Light", "Moderate", "Very active"], index=["Sedentary", "Light", "Moderate", "Very active"].index(st.session_state.get("activity", "Moderate")))
                saved = st.form_submit_button("Calculate adult estimates", use_container_width=True)
            if saved:
                st.session_state.height_cm = height_cm
                st.session_state.weight_kg = weight_kg
                st.session_state.sex = sex
                st.session_state.activity = activity
            if all(k in st.session_state for k in ("height_cm", "weight_kg", "sex", "activity")):
                bmi = st.session_state.weight_kg / ((st.session_state.height_cm / 100) ** 2)
                bmr = 10 * st.session_state.weight_kg + 6.25 * st.session_state.height_cm - 5 * st.session_state.age + (5 if st.session_state.sex == "Male" else -161)
                factors = {"Sedentary":1.2,"Light":1.375,"Moderate":1.55,"Very active":1.725}
                tdee = bmr * factors[st.session_state.activity]
                m1,m2,m3 = st.columns(3)
                m1.metric("Adult BMI estimate", f"{bmi:.1f}")
                m2.metric("Adult BMR estimate", f"{bmr:.0f} kcal/day")
                m3.metric("Adult TDEE estimate", f"{tdee:.0f} kcal/day")
                st.caption("BMI is a screening measure; BMR/TDEE are rough equations, not measured needs. These figures are not a recommended intake or weight-change target.")


def localize_meal(meal: str) -> str:
    if st.session_state.get("language") != "اردو":
        return meal
    translations = {
        "oats":"اوٹس", "milk":"دودھ", "banana":"کیلا", "apple":"سیب",
        "almonds":"بادام", "roti":"روٹی", "mixed daal":"مکس دال",
        "salad":"سلاد", "plain dahi":"سادہ دہی", "chicken karahi":"چکن کڑاہی",
        "rice":"چاول", "vegetables":"سبزیاں", "chana":"چنے",
        "lassi":"لسی", "roasted chana":"بھنے چنے", "fish":"مچھلی",
        "paratha":"پراٹھا", "dates":"کھجور", "seasonal fruit":"موسمی پھل",
        "peanuts":"مونگ پھلی", "daal mash":"دال ماش", "raita":"رائتہ",
        "boiled egg":"ابلا انڈا", "vegetable curry":"سبزی",
        "chicken vegetable rice":"چکن سبزی چاول", "vegetable omelette":"سبزی آملیٹ",
        "homemade chicken pulao":"گھر کا چکن پلاؤ", "optional":"اختیاری",
    }
    result = meal
    for source, target in sorted(translations.items(), key=lambda item: len(item[0]), reverse=True):
        result = result.replace(source, target)
    return result


def render_meal_planner(menu: dict[str, list[str]]) -> None:
    st.subheader(tr("planner"))
    st.caption(tr("meal_note"))
    labels = ["ناشتہ", "درمیانی اسنیک", "دوپہر کا کھانا", "شام کا اسنیک", "رات کا کھانا", "اختیاری" ] if st.session_state.language == "اردو" else ["Breakfast / Nashta", "Mid-morning", "Lunch / Dopehar", "Afternoon snack", "Dinner / Raat", "Optional evening"]
    for day, meals in menu.items():
        day_label = {"Monday":"پیر", "Tuesday":"منگل", "Wednesday":"بدھ", "Thursday":"جمعرات", "Friday":"جمعہ", "Saturday":"ہفتہ", "Sunday":"اتوار"}.get(day, day) if st.session_state.language == "اردو" else day
        with st.expander(day_label, expanded=(day == date.today().strftime("%A"))):
            cols = st.columns(2)
            for i, meal in enumerate(meals):
                with cols[i % 2]:
                    st.markdown(f"**{labels[i]}**")
                    st.write(localize_meal(meal))
    st.info("Household portions and preparation vary. Prefer a mix of food groups; use less salt and deep-frying, and adapt to appetite and professional advice.")


def render_food_database() -> None:
    st.subheader(tr("foods"))
    query = st.text_input(tr("search"), placeholder="roti, daal, دہی…")
    categories = ["All"] + sorted({f["category"] for f in FOODS})
    category = st.selectbox(tr("category"), categories)
    adult = st.session_state.get("age", 0) >= 18
    show_nutrition = False
    if adult:
        show_nutrition = st.checkbox(tr("show_nutrition"), value=True)
    else:
        st.info("Detailed calorie and macronutrient figures are hidden for users under 18. Food descriptions and serving examples remain available.")
    for food in FOODS:
        haystack = (food["en"] + " " + food["ur"] + " " + food["category"]).lower()
        if query and query.lower() not in haystack:
            continue
        if category != "All" and food["category"] != category:
            continue
        with st.container(border=True):
            a, b = st.columns([3, 2])
            a.markdown(f"**{food['en']}** · {food['ur']}")
            a.caption(f"{tr('serving')}: {food['serving']}  |  {food['category']}")
            if adult and show_nutrition:
                b.write(f"Energy: ~{food['kcal']} kcal")
                b.write(f"Protein: {food['protein']} g · Carbs: {food['carbs']} g · Fat: {food['fat']} g")
                b.caption(f"Fibre: {food['fiber']} g. Approximate reference values only.")
            else:
                b.write("A food option for a varied, balanced eating pattern.")


def render_substitutions() -> None:
    st.subheader(tr("swap"))
    group = st.selectbox("Food group", list(SWAPS.keys()))
    chosen = st.selectbox(tr("select_food"), SWAPS[group])
    alternatives = [x for x in SWAPS[group] if x != chosen]
    st.markdown(f"### {tr('replacement')}")
    for item in alternatives:
        st.write(f"- {item}")
    st.caption("Choose alternatives based on allergies, availability, preference and any dietary advice. This is not an allergy-safety guarantee; always check ingredients and cross-contact.")


def render_grocery(menu: dict[str, list[str]]) -> None:
    st.subheader(tr("grocery"))
    if st.button(tr("build_list"), key="make_grocery"):
        joined = " ".join(" ".join(v) for v in menu.values()).lower()
        groups = {
            "Grains": ["roti / whole-wheat flour", "rice", "oats", "paratha"],
            "Pulses": ["mixed daal", "chana", "roasted chana"],
            "Protein foods": ["eggs", "chicken", "fish"],
            "Dairy": ["milk", "plain dahi", "lassi"],
            "Fruit & vegetables": ["banana", "apple / seasonal fruit", "tomato / cucumber / salad vegetables", "seasonal vegetables"],
            "Nuts": ["almonds", "peanuts"],
        }
        items = []
        for group, choices in groups.items():
            selected = []
            for choice in choices:
                tokens = choice.replace(" / ", " ").split()
                if any(token in joined for token in tokens if len(token) > 3):
                    selected.append(choice)
            if selected:
                items.append((group, selected))
        st.session_state.grocery = items
    for group, items in st.session_state.get("grocery", []):
        with st.expander(group, expanded=True):
            for item in items:
                st.checkbox(item, key="grocery_" + item)
    if st.session_state.get("grocery"):
        plain = "\n".join(group + ":\n- " + "\n- ".join(items) for group, items in st.session_state.grocery)
        st.download_button("Download grocery list (.txt)", plain, "desifit_grocery_list.txt", "text/plain")


def render_habits() -> None:
    st.subheader(tr("habits"))
    st.caption(tr("habit_help"))
    habits = ["Eat regular meals", "Include a pulse / egg / dairy / other protein food", "Eat fruit", "Eat vegetables or salad", "Drink water regularly", "Get a consistent night's sleep", "Enjoy some movement or outdoor time", "Take a screen break"]
    today_key = date.today().isoformat()
    st.markdown(f"### {tr('habit_title')} · {today_key}")
    previous = st.session_state.get("habit_log", {}).get(today_key, [])
    completed = []
    cols = st.columns(2)
    for i, habit in enumerate(habits):
        with cols[i % 2]:
            if st.checkbox(habit, value=habit in previous, key="habit_" + today_key + str(i)):
                completed.append(habit)
    st.session_state.setdefault("habit_log", {})[today_key] = completed
    st.progress(len(completed) / len(habits))
    st.write(f"{len(completed)} of {len(habits)} habits checked today.")
    history = st.session_state.habit_log
    if history:
        st.markdown("#### Recent habit history")
        for day in sorted(history.keys(), reverse=True)[:7]:
            st.write(f"**{day}:** {len(history[day])}/{len(habits)} habits")
        export = "Date,Completed habits\n" + "\n".join(f"{d},{len(v)}" for d, v in sorted(history.items()))
        st.download_button("Export habit history (.csv)", export, "desifit_habits.csv", "text/csv")
    st.caption("This is a habit-awareness tool, not a performance score. Missing a habit is normal; restart when convenient.")


def render_ai(menu: dict[str, list[str]], groq_key: str, gemini_key: str, groq_model: str, gemini_model: str, order: str) -> None:
    st.subheader("AI meal-plan assistant")
    st.caption("AI provides explanations and ideas; the local food database remains the reference for listed foods.")
    if not groq_key and not gemini_key:
        st.warning(tr("api_missing"))
        return
    if st.button(tr("generate"), use_container_width=True):
        profile_age = st.session_state.get("age", 0)
        audience_note = "Adult user. Do not give weight-change prescriptions or diagnose." if profile_age >= 18 else "User under 18. Strictly provide general balanced-eating information only; no calorie counts, BMI, BMR, TDEE, weight targets or macro targets."
        prompt = f"Explain and improve this seven-day Pakistani balanced menu in {st.session_state.language}. Keep the foods practical and affordable. Suggest ingredient substitutions, food safety and variety. Respect these preferences: {st.session_state.get('food_pref','No preference')}. Foods to avoid: {st.session_state.get('allergies','Not specified')}. User context: {audience_note}. Do not assume allergies are safe; advise label and cross-contact checks. Menu: {json.dumps(menu, ensure_ascii=False)}"
        with st.spinner("Contacting configured AI provider…"):
            try:
                result, provider = generate_ai_explanation(prompt, order, groq_key, gemini_key, groq_model, gemini_model)
                st.session_state.ai_result = result
                st.session_state.ai_provider_used = provider
            except Exception as exc:
                st.error(str(exc))
    if st.session_state.get("ai_result"):
        st.caption(f"Generated with {st.session_state.get('ai_provider_used', 'AI')}")
        st.markdown(st.session_state.ai_result)


def render_settings() -> tuple[str, str, str, str, str]:
    st.subheader(tr("settings"))
    groq_key = get_secret("GROQ_API_KEY") or st.text_input("Groq API key", type="password", help="Prefer Streamlit Secrets for deployment.")
    gemini_key = get_secret("GEMINI_API_KEY") or st.text_input("Gemini API key", type="password", help="Prefer Streamlit Secrets for deployment.")
    order_label = st.selectbox(tr("provider"), [tr("both"), tr("gemfirst"), tr("groq"), tr("gemini")])
    order_map = {tr("both"):"Groq first, Gemini fallback", tr("gemfirst"):"Gemini first, Groq fallback", tr("groq"):"Groq only", tr("gemini"):"Gemini only"}
    groq_model = st.text_input("Groq model ID", value=GROQ_MODEL_DEFAULT, help="Check the provider's current model catalogue if this model is unavailable.")
    gemini_model = st.text_input("Gemini model ID", value=GEMINI_MODEL_DEFAULT)
    st.session_state.groq_key = groq_key
    st.session_state.gemini_key = gemini_key
    st.session_state.groq_model = groq_model.strip()
    st.session_state.gemini_model = gemini_model.strip()
    st.session_state.ai_order = order_map[order_label]
    st.caption("Free-tier access, model availability, rate limits and data-use terms vary by provider and can change. Do not enter personal medical details or identifying information into AI prompts.")
    return groq_key, gemini_key, groq_model.strip(), gemini_model.strip(), order_map[order_label]


def main() -> None:
    st.session_state.setdefault("language", "English")
    st.session_state.setdefault("grocery", [])
    st.session_state.setdefault("habit_log", {})
    st.session_state.setdefault("ai_result", "")
    inject_css()
    with st.sidebar:
        st.markdown("## 🥗 DesiFit 2.0")
        st.session_state.language = st.selectbox(tr("language"), ["English", "اردو"], index=0 if st.session_state.language == "English" else 1)
        st.caption(f"Version {APP_VERSION}")
        st.divider()
        st.markdown("**Quick navigation**")
        st.caption("Use the tabs in the main area to explore the planner.")
    st.markdown(f"<div class='hero'><h1>🥗 DesiFit 2.0</h1><p>{tr('tagline')}</p></div>", unsafe_allow_html=True)
    profile_tab, planner_tab, foods_tab, swap_tab, grocery_tab, habits_tab, ai_tab, settings_tab = st.tabs([
        "👤 " + tr("profile"), "📅 " + tr("planner"), "🥘 " + tr("foods"), "🔁 " + tr("swap"), "🛒 " + tr("grocery"), "🌱 " + tr("habits"), "✨ AI assistant", "⚙️ " + tr("settings")])
    with profile_tab:
        render_profile()
    menu = build_menu(st.session_state.get("food_pref") == "Vegetarian", st.session_state.get("allergies", ""))
    with planner_tab:
        render_meal_planner(menu)
        st.download_button(tr("download"), create_pdf("DesiFit 2.0 — Seven-day Pakistani balanced meal ideas", menu), "desifit_7_day_meal_plan.pdf", "application/pdf", use_container_width=True)
        st.caption(tr("pdf_note"))
    with foods_tab:
        render_food_database()
    with swap_tab:
        render_substitutions()
    with grocery_tab:
        render_grocery(menu)
    with habits_tab:
        render_habits()
    with ai_tab:
        groq_key, gemini_key, groq_model, gemini_model, order = render_settings_compact()
        render_ai(menu, groq_key, gemini_key, groq_model, gemini_model, order)
    with settings_tab:
        groq_key, gemini_key, groq_model, gemini_model, order = render_settings()
        st.markdown("**Provider status**")
        st.write("Groq key:", "Configured" if groq_key else "Not configured")
        st.write("Gemini key:", "Configured" if gemini_key else "Not configured")
        st.write("Selected order:", order)
    st.divider()
    st.caption("DesiFit is an educational food-planning tool, not a medical device or a substitute for individualized advice from a registered dietitian or clinician.")


def render_settings_compact() -> tuple[str, str, str, str, str]:
    # Sidebar settings are intentionally lightweight; secrets are read first.
    groq_key = get_secret("GROQ_API_KEY") or st.session_state.get("groq_key", "")
    gemini_key = get_secret("GEMINI_API_KEY") or st.session_state.get("gemini_key", "")
    groq_model = st.session_state.get("groq_model", GROQ_MODEL_DEFAULT)
    gemini_model = st.session_state.get("gemini_model", GEMINI_MODEL_DEFAULT)
    order = st.session_state.get("ai_order", "Groq first, Gemini fallback")
    if not groq_key and not gemini_key:
        st.info("Configure your API keys in the AI & settings tab. The meal planner, substitutions and PDF work without AI.")
    return groq_key, gemini_key, groq_model, gemini_model, order


if __name__ == "__main__":
    main()
