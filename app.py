"""DesiFit 2.2 — food-choice-led Pakistani meal planning.
Streamlit + ReportLab only; Groq and Gemini use their HTTPS REST APIs.
"""
from __future__ import annotations
import io, json, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import streamlit as st
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, KeepTogether

st.set_page_config(page_title="DesiFit 2.2 | Pakistani Food Planner", page_icon="🥗", layout="wide")
APP_VERSION = "2.2.0"
DATA_DIR = Path(__file__).parent / "data"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
GROQ_MODEL_DEFAULT = "llama-3.3-70b-versatile"
GEMINI_MODEL_DEFAULT = "gemini-2.5-flash"
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SLOTS = ["Breakfast", "Morning snack", "Lunch", "Afternoon snack", "Dinner", "Evening option"]


def load_json(filename: str, fallback: Any) -> Any:
    try:
        with (DATA_DIR / filename).open(encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return fallback

FOODS = load_json("pakistani_foods.json", [])
if not FOODS:
    FOODS = [
        {"id":"roti","en":"Whole-wheat roti","ur":"گندم کی روٹی","category":"Grains","serving":"1 medium","tags":["vegetarian","vegan"]},
        {"id":"rice","en":"Cooked basmati rice","ur":"پکے ہوئے چاول","category":"Grains","serving":"1 cup","tags":["vegetarian","vegan"]},
        {"id":"dal","en":"Mixed daal","ur":"مکس دال","category":"Pulses","serving":"1 cup","tags":["vegetarian","vegan"]},
    ]
FOOD_BY_ID = {f["id"]: f for f in FOODS if f.get("id")}
FOOD_LABELS = {fid: f"{f.get('en', fid)} / {f.get('ur','')}".strip(" /") for fid, f in FOOD_BY_ID.items()}

TEXT = {
    "English": {"tagline":"Build a weekly menu from foods you actually eat.","profile":"Profile & BMI","preferences":"Your food choices","foods":"Food database","swap":"Food substitutions","grocery":"Grocery list","planner":"7-day meal planner","habits":"Weekly habits & progress","settings":"AI settings","age":"Age (years)","save":"Save profile","minor":"For users under 18, this app provides general food and habit education only. It does not calculate BMI, BMR, TDEE, calorie targets, weight targets or personalized macros.","adult_note":"Adult estimates are educational screening information, not a diagnosis or a diet prescription.","generate":"Build my 7-day menu","download":"Download colorful weekly PDF","bmi":"BMI screening result"},
    "اردو": {"tagline":"ان غذاؤں سے ہفتہ وار مینو بنائیں جو آپ واقعی کھاتے ہیں۔","profile":"پروفائل اور BMI","preferences":"آپ کی غذائی ترجیحات","foods":"غذائی ڈیٹابیس","swap":"غذاؤں کے متبادل","grocery":"راشن کی فہرست","planner":"سات دن کا مینو","habits":"ہفتہ وار عادات اور پیش رفت","settings":"اے آئی ترتیبات","age":"عمر (سال)","save":"پروفائل محفوظ کریں","minor":"18 سال سے کم عمر افراد کے لیے صرف عمومی غذائی معلومات ہیں۔ BMI، BMR، TDEE، کیلوریز یا وزن کے ذاتی اہداف نہیں دکھائے جاتے۔","adult_note":"بالغ افراد کے اندازے صرف عمومی معلومات ہیں، طبی تشخیص یا غذائی نسخہ نہیں۔","generate":"میرا سات دن کا مینو بنائیں","download":"رنگین ہفتہ وار PDF حاصل کریں","bmi":"BMI اسکریننگ کا نتیجہ"}
}

def tr(key: str) -> str:
    lang = st.session_state.get("language", "English")
    return TEXT.get(lang, TEXT["English"]).get(key, TEXT["English"].get(key, key))


def secret(name: str) -> str:
    try: return str(st.secrets.get(name, "") or "").strip()
    except Exception: return ""


def call_groq(key: str, prompt: str, model: str) -> str:
    payload = {"model":model,"messages":[{"role":"system","content":"You are DesiFit, a cautious Pakistani food education assistant. Use supplied menu data only. Do not diagnose or prescribe. For users under 18, provide general balanced-eating guidance only and never provide calorie, BMI, BMR, TDEE, weight or macro targets."},{"role":"user","content":prompt}],"temperature":0.35,"max_tokens":1400}
    req = urllib.request.Request(GROQ_URL, data=json.dumps(payload).encode(), headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=45) as response: data = json.loads(response.read().decode())
    return data["choices"][0]["message"]["content"].strip()


def call_gemini(key: str, prompt: str, model: str) -> str:
    url = GEMINI_URL.format(model=urllib.parse.quote(model, safe="-._"), key=urllib.parse.quote(key, safe=""))
    payload = {"contents":[{"parts":[{"text":"You are DesiFit, a cautious Pakistani food education assistant. Use supplied menu data only. Do not diagnose or prescribe. For users under 18, provide general balanced-eating guidance only and never provide calorie, BMI, BMR, TDEE, weight or macro targets.\n\n"+prompt}]}],"generationConfig":{"temperature":0.35,"maxOutputTokens":1400}}
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=45) as response: data = json.loads(response.read().decode())
    return "".join(part.get("text", "") for part in data["candidates"][0]["content"]["parts"]).strip()


def ai_request(prompt: str) -> tuple[str, str]:
    gkey = secret("GROQ_API_KEY") or st.session_state.get("gkey", "")
    mkey = secret("GEMINI_API_KEY") or st.session_state.get("mkey", "")
    order = st.session_state.get("ai_order", "Groq first, Gemini fallback")
    providers = [("Groq", gkey, call_groq, st.session_state.get("gmodel", GROQ_MODEL_DEFAULT)), ("Gemini", mkey, call_gemini, st.session_state.get("mmodel", GEMINI_MODEL_DEFAULT))]
    if order == "Gemini first, Groq fallback": providers.reverse()
    if order == "Groq only": providers = providers[:1]
    if order == "Gemini only": providers = providers[1:]
    errors = []
    for name, key, fn, model in providers:
        if not key: errors.append(name+": API key missing"); continue
        try:
            result = fn(key, prompt, model)
            if result: return result, name
            errors.append(name+": empty response")
        except Exception as exc: errors.append(name+": "+str(exc)[:140])
    raise RuntimeError("No AI provider succeeded. " + " | ".join(errors))

# Each recipe declares every food ID it uses. The planner will only select a recipe
# when ALL of its ingredient IDs are in the user's chosen-food set.
RECIPE_BANK = {
"Breakfast": [
 ("Roti, egg and cucumber plate", ["roti","egg","cucumber"]), ("Oats with milk and banana", ["oats","milk","banana"]),
 ("Chana chaat with dahi", ["chana","yogurt","tomato","cucumber"]), ("Moong daal khichri", ["moong","khichri"]),
 ("Vegetable poha", ["poha","peas","carrot"]), ("Chana and tomato bowl", ["chana","tomato"]),
 ("Dalia with milk", ["dalia","milk"]), ("Paratha with plain yogurt", ["paratha","yogurt"]),
 ("Boiled egg, chapati and tomato", ["egg","chapati","tomato"]), ("Soy drink oats with dates", ["oats","soy","dates"]),
],
"Morning snack": [
 ("Guava and almonds", ["guava","almonds"]), ("Banana and walnuts", ["banana","walnuts"]),
 ("Roasted chana and orange", ["roasted_chana","orange"]), ("Apple and peanuts", ["apple","peanuts"]),
 ("Dates and milk", ["dates","milk"]), ("Melon bowl", ["melon"]), ("Mango slices", ["mango"]),
 ("Corn chaat", ["corn","tomato","cucumber"]), ("Soy yogurt with fruit", ["soy_yogurt","banana"]),
],
"Lunch": [
 ("Masoor daal, roti and salad", ["masoor","roti","salad"]), ("Chicken curry, rice and vegetables", ["chicken","rice","spinach"]),
 ("Lobia curry with chapati", ["lobia","chapati","tomato"]), ("Fish with rice and salad", ["fish","rice","salad"]),
 ("Rajma rice bowl", ["rajma","rice","cucumber"]), ("Daal mash with roti", ["mash","roti","tomato"]),
 ("Paneer with chapati and bhindi", ["paneer","chapati","bhindi"]), ("Tofu and vegetable rice", ["tofu","rice","carrot"]),
 ("Moong daal with brown rice", ["moong","brown_rice","salad"]), ("Chana pulao with yogurt", ["chana","rice","yogurt"]),
 ("Aloo and spinach with roti", ["potato","spinach","roti"]), ("Peas and potato rice", ["peas","potato","rice"]),
],
"Afternoon snack": [
 ("Plain lassi", ["lassi"]), ("Yogurt and apple", ["yogurt","apple"]), ("Hummus with carrot and cucumber", ["hummus","carrot","cucumber"]),
 ("Roasted peanuts and dates", ["peanuts","dates"]), ("Sweet corn bowl", ["corn"]), ("Orange and walnuts", ["orange","walnuts"]),
 ("Soy yogurt and mango", ["soy_yogurt","mango"]), ("Roasted chana", ["roasted_chana"]),
],
"Dinner": [
 ("Chicken karahi with roti and salad", ["chicken","roti","salad"]), ("Moong khichri with yogurt", ["khichri","moong","yogurt"]),
 ("Grilled fish with chapati and vegetables", ["fish","chapati","spinach"]), ("Mixed daal and rice", ["dal","rice","salad"]),
 ("Bhindi with chapati and dahi", ["bhindi","chapati","yogurt"]), ("Tofu vegetable rice", ["tofu","rice","peas"]),
 ("Lobia curry and rice", ["lobia","rice","tomato"]), ("Paneer and spinach with roti", ["paneer","spinach","roti"]),
 ("Rajma with brown rice", ["rajma","brown_rice","salad"]), ("Vegetable khichri", ["khichri","carrot","peas"]),
],
"Evening option": [
 ("Milk", ["milk"]), ("Fortified soy drink", ["soy"]), ("Plain yogurt", ["yogurt"]),
 ("Seasonal fruit", ["banana"]), ("A few dates", ["dates"]), ("No additional snack if not hungry", []),
]
}

# Rich substitution map: every choice is an explicit food ID from the local database.
SUBSTITUTIONS = {
 "Grains and breads": {"roti":["chapati","brown_rice","rice","dalia","oats","poha","khichri"],"chapati":["roti","brown_rice","rice","poha","khichri"],"rice":["brown_rice","roti","chapati","dalia","khichri","poha"],"paratha":["roti","chapati","oats","poha"],"oats":["dalia","poha","roti","brown_rice"],"dalia":["oats","poha","roti","rice"]},
 "Pulses and beans": {"dal":["masoor","moong","mash","chana","lobia","rajma","roasted_chana"],"masoor":["dal","moong","mash","chana","lobia","rajma"],"moong":["dal","masoor","mash","chana","lobia"],"chana":["lobia","rajma","dal","masoor","moong","roasted_chana"],"lobia":["chana","rajma","dal","masoor","moong"],"rajma":["lobia","chana","dal","masoor"]},
 "Protein foods": {"egg":["chicken","fish","paneer","tofu","chana","lobia","rajma"],"chicken":["fish","egg","paneer","tofu","chana","lobia","rajma"],"fish":["chicken","egg","paneer","tofu","chana","lobia"],"paneer":["tofu","egg","chicken","fish","chana"],"tofu":["paneer","egg","chicken","fish","chana","lobia"]},
 "Dairy and alternatives": {"milk":["soy","yogurt","soy_yogurt","lassi"],"yogurt":["soy_yogurt","milk","lassi","soy"],"lassi":["yogurt","soy_yogurt","soy","milk"],"soy":["milk","lassi","yogurt","soy_yogurt"],"soy_yogurt":["yogurt","lassi","soy"]},
 "Fruit": {"banana":["apple","guava","orange","dates","mango","melon"],"apple":["banana","guava","orange","dates","mango","melon"],"guava":["apple","orange","banana","mango","melon"],"orange":["guava","apple","banana","dates"],"dates":["banana","apple","mango","melon"],"mango":["banana","apple","guava","melon"]},
 "Vegetables": {"spinach":["bhindi","carrot","peas","brinjal","cauliflower","potato"],"bhindi":["spinach","brinjal","cauliflower","peas","carrot"],"carrot":["cucumber","tomato","peas","cauliflower","spinach"],"cucumber":["carrot","tomato","salad","peas"],"tomato":["carrot","cucumber","brinjal","cauliflower"],"potato":["peas","carrot","cauliflower","spinach","brinjal"]},
 "Nuts and seeds": {"almonds":["peanuts","walnuts","sesame","pumpkin"],"peanuts":["almonds","walnuts","sesame","pumpkin"],"walnuts":["almonds","peanuts","sesame","pumpkin"]}
}


def css() -> None:
    st.markdown("""<style>
    .block-container{max-width:1480px;padding-top:1.1rem}.hero{padding:1.35rem 1.6rem;border-radius:18px;background:linear-gradient(120deg,#064e3b,#059669);color:white;margin-bottom:1rem}.hero h1{color:white!important;margin:0}.hero p{color:#d1fae5;margin:.35rem 0 0}.stMetric{background:#f5faf7;border:1px solid #dcebe2;padding:12px;border-radius:12px}.small-muted{color:#64748b;font-size:.88rem}
    </style>""", unsafe_allow_html=True)


def render_profile() -> None:
    st.subheader(tr("profile"))
    st.caption("BMI categories below apply to adults only. For children and teenagers, BMI must be interpreted using age- and sex-specific growth charts by a qualified professional.")
    with st.form("profile_form"):
        age = st.number_input(tr("age"), min_value=5, max_value=100, value=int(st.session_state.get("age", 16)))
        saved = st.form_submit_button(tr("save"), use_container_width=True)
    if saved: st.session_state.age = int(age); st.success("Profile saved.")
    if "age" not in st.session_state: st.info("Save your age to continue."); return
    if st.session_state.age < 18:
        st.info(tr("minor")); st.write("General guidance: enjoy regular meals, include a variety of food groups, drink water and discuss individual nutrition or growth questions with a parent/guardian and qualified health professional."); return
    st.success(tr("adult_note"))
    with st.form("adult_metrics"):
        a,b,c = st.columns(3)
        height = a.number_input("Height (cm)", 100., 230., float(st.session_state.get("height_cm", 170.)), .5)
        weight = b.number_input("Weight (kg)", 30., 300., float(st.session_state.get("weight_kg", 70.)), .5)
        sex = c.selectbox("Equation input", ["Male","Female"], index=0 if st.session_state.get("sex","Male")=="Male" else 1)
        activity = st.selectbox("Usual activity", ["Mostly sitting","Light activity","Moderate activity","Very active"], index=["Mostly sitting","Light activity","Moderate activity","Very active"].index(st.session_state.get("activity","Moderate activity")))
        calculate = st.form_submit_button("Calculate estimates", use_container_width=True)
    if calculate: st.session_state.update(height_cm=height, weight_kg=weight, sex=sex, activity=activity)
    if all(k in st.session_state for k in ("height_cm","weight_kg","sex","activity")):
        h,w = st.session_state.height_cm, st.session_state.weight_kg
        bmi = w / (h/100)**2
        bmr = 10*w + 6.25*h - 5*st.session_state.age + (5 if st.session_state.sex=="Male" else -161)
        factor = {"Mostly sitting":1.2,"Light activity":1.375,"Moderate activity":1.55,"Very active":1.725}[st.session_state.activity]
        tdee = bmr*factor
        category = "Below the usual adult range" if bmi < 18.5 else "Within the usual adult range" if bmi < 25 else "Above the usual adult range" if bmi < 30 else "High BMI range"
        st.markdown("### Adult BMI screening")
        left,right = st.columns([1,2]); left.metric("BMI", f"{bmi:.1f}"); left.info(category)
        right.markdown("**Adult BMI reference ranges**\n\n- Below 18.5: below usual range\n- 18.5–24.9: usual reference range\n- 25.0–29.9: above usual range\n- 30.0 and above: high BMI range")
        st.caption("For South Asian adults, health-risk action points are sometimes set at BMI 23 and 27.5. BMI is a screening tool, not a diagnosis.")
        x,y = st.columns(2); x.metric("Energy used while resting", f"{bmr:.0f} kcal/day", help="Approximate energy used for basic functions at rest."); y.metric("Estimated energy used in a usual day", f"{tdee:.0f} kcal/day", help="Approximate total energy use including activity. Not a calorie target.")
        st.caption("These figures are educational estimates, not recommended intake levels or weight-change prescriptions.")


def render_preferences() -> None:
    st.subheader(tr("preferences"))
    old_config = (tuple(st.session_state.get("eaten_food_ids", [])), st.session_state.get("food_pref"), st.session_state.get("spice"), st.session_state.get("allergies", ""), st.session_state.get("servings"))
    st.info("The planner is now choice-led: it can only use foods selected below, plus alternatives you explicitly approve in the substitutions tab. Start by selecting foods you eat and can obtain.")
    patterns = ["No specific pattern","Vegetarian","Egg-friendly vegetarian","Vegan","Pescatarian","Halal, no pork","Dairy-free","Gluten-aware","Nut-free"]
    st.session_state.food_pref = st.selectbox("Eating pattern", patterns, index=patterns.index(st.session_state.get("food_pref", patterns[0])))
    st.session_state.cuisine_style = st.selectbox("Cuisine style", ["Mixed Pakistani","Sindhi-inspired","Punjabi-inspired","Balochi-inspired","Home-style traditional","Quick and simple","Budget-conscious"])
    st.session_state.spice = st.select_slider("Spice preference", ["Mild","Medium","Spicy"], value=st.session_state.get("spice","Medium"))
    st.session_state.servings = st.selectbox("Household size", ["1 person","2 people","3–4 people","5–6 people"], index=["1 person","2 people","3–4 people","5–6 people"].index(st.session_state.get("servings","1 person")))
    st.session_state.allergies = st.text_input("Allergies / ingredients to avoid (comma-separated)", value=st.session_state.get("allergies",""), help="The planner can filter written ingredient names, but cannot guarantee allergy safety or prevent cross-contact.")
    st.markdown("#### Select the foods you actually eat")
    selected = st.multiselect("Foods available and acceptable to you", options=list(FOOD_LABELS), format_func=lambda fid: FOOD_LABELS[fid], default=st.session_state.get("eaten_food_ids", []), help="Only selected foods can appear in your menu. Select a useful range across food groups.")
    st.session_state.eaten_food_ids = selected
    if selected:
        cats = {}
        for fid in selected: cats.setdefault(FOOD_BY_ID[fid].get("category","Other"), []).append(FOOD_BY_ID[fid].get("en",fid))
        st.success(f"{len(selected)} foods selected across {len(cats)} food groups.")
        st.write(" · ".join(f"{cat}: {', '.join(items)}" for cat,items in cats.items()))
    else: st.warning("No foods selected yet. The weekly planner will not generate a menu until you choose foods.")
    st.caption("If you have a food allergy, verify every recipe and packaged ingredient with a responsible adult or qualified professional. This tool is not an allergy-management system.")
    new_config = (tuple(st.session_state.get("eaten_food_ids", [])), st.session_state.get("food_pref"), st.session_state.get("spice"), st.session_state.get("allergies", ""), st.session_state.get("servings"))
    if old_config != new_config:
        st.session_state.generated_menu = None


def render_food_database() -> None:
    st.subheader(tr("foods")); query = st.text_input("Search foods in English or Urdu")
    categories = ["All"] + sorted({f.get("category","Other") for f in FOODS}); category = st.selectbox("Category", categories)
    selected = set(st.session_state.get("eaten_food_ids", [])); age = st.session_state.get("age", 0); show_nutrition = age >= 18 and st.checkbox("Show approximate nutrition values (adults only)", value=True)
    if age < 18: st.info("Detailed calorie and macronutrient figures are hidden for users under 18.")
    matches = 0
    for food in FOODS:
        hay = " ".join(str(food.get(k,"")) for k in ("en","ur","category","tags")).lower()
        if query and query.lower() not in hay: continue
        if category != "All" and food.get("category") != category: continue
        matches += 1
        with st.container(border=True):
            a,b = st.columns([3,2]); a.markdown(f"**{food.get('en','')}** · {food.get('ur','')}"); a.caption(f"{food.get('category','Other')} · {food.get('serving','household portion')}")
            if food.get("id") in selected: a.success("Selected for your meal planner")
            if show_nutrition: b.write(f"Energy ~{food.get('kcal','—')} kcal · Protein {food.get('protein','—')} g"); b.write(f"Carbohydrate {food.get('carbs','—')} g · Fat {food.get('fat','—')} g · Fibre {food.get('fiber','—')} g")
            else: b.write("Food option for meal variety.")
    if not matches: st.warning("No matching foods. Try another search or category.")
    st.caption("Nutrition values are approximate household-serving estimates and vary with recipe and portion size.")


def render_substitutions() -> None:
    st.subheader(tr("swap")); st.write("Choose substitutions you are happy to eat. Approved alternatives become available to the weekly planner; unapproved alternatives are never inserted.")
    old_choices = {k: tuple(v) for k, v in st.session_state.get("approved_swaps", {}).items()}
    all_choices = {}
    for group, mapping in SUBSTITUTIONS.items():
        with st.expander(group, expanded=False):
            for source, targets in mapping.items():
                if source not in FOOD_BY_ID: continue
                valid = [t for t in targets if t in FOOD_BY_ID]
                if not valid: continue
                label = FOOD_LABELS[source]
                chosen = st.multiselect(f"Alternatives for {label}", valid, default=st.session_state.get("approved_swaps", {}).get(source, []), format_func=lambda fid: FOOD_LABELS[fid], key="swap_"+source)
                if chosen: all_choices[source] = chosen
    st.session_state.approved_swaps = all_choices
    if old_choices != {k: tuple(v) for k, v in all_choices.items()}:
        st.session_state.generated_menu = None
    approved = sorted({alt for values in all_choices.values() for alt in values})
    if approved: st.success(f"{len(approved)} alternative foods approved for your planner.")
    else: st.info("No substitutions approved yet. Your planner will use only your original food selections.")
    st.caption("Alternatives belong to broadly similar food groups but are not nutritionally identical. Do not use substitutions to manage a diagnosed allergy without professional guidance.")


def eligible_food_ids() -> set[str]:
    allowed = set(st.session_state.get("eaten_food_ids", []))
    for alternatives in st.session_state.get("approved_swaps", {}).values(): allowed.update(alternatives)
    # Apply explicit exclusions from allergies and eating-pattern rules.
    avoid_text = st.session_state.get("allergies", "").lower()
    for fid, food in FOOD_BY_ID.items():
        terms = [food.get("en", "").lower(), fid.replace("_"," ").lower()]
        if any(term and term in avoid_text for term in terms): allowed.discard(fid)
    pattern = st.session_state.get("food_pref", "No specific pattern")
    for fid in list(allowed):
        tags = [str(t).lower() for t in FOOD_BY_ID[fid].get("tags", [])]
        name = FOOD_BY_ID[fid].get("en", "").lower()
        if pattern in ("Vegetarian", "Egg-friendly vegetarian") and ("meat" in tags or "fish" in tags or "chicken" in name or "fish" in name): allowed.discard(fid)
        if pattern == "Vegan" and any(t in tags for t in ("dairy","egg","meat","fish")): allowed.discard(fid)
        if pattern == "Vegan" and any(w in name for w in ("milk","yogurt","lassi","paneer","egg","chicken","fish")): allowed.discard(fid)
        if pattern == "Pescatarian" and ("meat" in tags or "chicken" in name): allowed.discard(fid)
        if pattern == "Halal, no pork" and "pork" in name: allowed.discard(fid)
        if pattern == "Dairy-free" and ("dairy" in tags or any(w in name for w in ("milk", "yogurt", "lassi", "paneer"))): allowed.discard(fid)
        if pattern == "Gluten-aware" and ("gluten" in tags or any(w in name for w in ("wheat", "roti", "chapati", "paratha", "dalia", "broken wheat"))): allowed.discard(fid)
        if pattern == "Nut-free" and ("nuts" in tags or "nuts" in FOOD_BY_ID[fid].get("category", "").lower()): allowed.discard(fid)
    # Free-text allergy filters also understand common allergen group names.
    allergen_tags = {"nuts": {"nuts"}, "peanut": {"nuts"}, "peanuts": {"nuts"}, "dairy": {"dairy"}, "milk": {"dairy"}, "gluten": {"gluten"}, "egg": {"egg"}, "eggs": {"egg"}, "fish": {"fish"}, "soy": {"soy"}}
    allergen_names = {"dairy": ("milk", "yogurt", "lassi", "paneer", "dahi"), "milk": ("milk", "yogurt", "lassi", "paneer", "dahi"), "nuts": ("almond", "peanut", "walnut", "sesame", "pumpkin seed"), "peanut": ("peanut",), "peanuts": ("peanut",), "egg": ("egg",), "eggs": ("egg",), "fish": ("fish",), "soy": ("soy", "tofu"), "gluten": ("wheat", "roti", "chapati", "paratha", "dalia", "broken wheat")}
    requested = {word.strip() for word in avoid_text.replace(";", ",").split(",") if word.strip()}
    blocked_tags = set()
    for word in requested:
        for allergen, tags_for_allergen in allergen_tags.items():
            if allergen in word: blocked_tags.update(tags_for_allergen)
    for fid in list(allowed):
        food = FOOD_BY_ID[fid]
        tags = {str(t).lower() for t in food.get("tags", [])}
        category = food.get("category", "").lower()
        name = food.get("en", "").lower()
        blocked_by_name = any(term in name for word in requested for allergen, terms in allergen_names.items() if allergen in word for term in terms)
        if tags & blocked_tags or ("nuts" in blocked_tags and "nuts" in category) or blocked_by_name: allowed.discard(fid)
    # Mild preference removes dishes explicitly described as strongly spiced.
    if st.session_state.get("spice") == "Mild":
        allowed = {fid for fid in allowed if not any(term in FOOD_BY_ID[fid].get("en", "").lower() for term in ("karahi", "spicy", "chilli"))}
    return allowed


def make_menu() -> dict[str, list[dict[str, Any]]]:
    import random
    allowed = eligible_food_ids()
    if not st.session_state.get("eaten_food_ids"): raise ValueError("Select foods you actually eat in the Food choices tab first.")
    rng = random.Random()
    result: dict[str, list[dict[str, Any]]] = {}
    used = set()
    for day in DAYS:
        day_meals = []
        for slot in SLOTS:
            candidates = []
            for name, ingredient_ids in RECIPE_BANK[slot]:
                if not set(ingredient_ids).issubset(allowed): continue
                if not ingredient_ids and name != "No additional snack if not hungry": continue
                # Vary the plan by avoiding the exact same recipe repeatedly when possible.
                candidates.append((name, ingredient_ids))
            fresh = [r for r in candidates if r[0] not in used]
            pool = fresh or candidates
            if not pool:
                raise ValueError(f"Not enough selected foods to build {slot}. Select more foods or approve additional substitutions. No unselected food will be added automatically.")
            name, ingredient_ids = rng.choice(pool)
            used.add(name)
            day_meals.append({"slot":slot,"name":name,"ingredients":ingredient_ids})
        result[day] = day_meals
    return result


def ingredient_list(menu: dict[str, list[dict[str, Any]]]) -> dict[str, list[str]]:
    used = {fid for meals in menu.values() for meal in meals for fid in meal["ingredients"]}
    groups: dict[str, list[str]] = {}
    for fid in sorted(used):
        food = FOOD_BY_ID.get(fid)
        if not food: continue
        groups.setdefault(food.get("category","Other"), []).append(food.get("en",fid))
    return groups


def create_pdf(menu: dict[str, list[dict[str, Any]]]) -> bytes:
    """Create a colorful, tabulated landscape PDF using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), rightMargin=12*mm, leftMargin=12*mm, topMargin=13*mm, bottomMargin=13*mm, title="DesiFit 2.2 Weekly Meal Planner", author="DesiFit")
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("DFTitle", parent=styles["Title"], textColor=colors.HexColor("#075E45"), fontSize=20, leading=24, alignment=TA_CENTER, spaceAfter=4)
    subtitle = ParagraphStyle("DFSub", parent=styles["Normal"], textColor=colors.HexColor("#52665D"), fontSize=9, alignment=TA_CENTER, spaceAfter=10)
    cell = ParagraphStyle("DFCell", parent=styles["BodyText"], fontSize=8, leading=10, textColor=colors.HexColor("#26352E"))
    header_cell = ParagraphStyle("DFHeaderCell", parent=cell, textColor=colors.white, fontName="Helvetica-Bold")
    small = ParagraphStyle("DFSmall", parent=cell, fontSize=7, leading=9, textColor=colors.HexColor("#52665D"))
    story = [Paragraph("DesiFit · 7-Day Pakistani Meal Planner", title_style), Paragraph("A menu built only from foods you selected or explicitly approved as substitutions.", subtitle), Paragraph("General food ideas only · Check ingredients and cross-contact · Household recipes and portions vary.", subtitle), Spacer(1, 3*mm)]
    rows = [[Paragraph("DAY", header_cell), Paragraph("MEAL", header_cell), Paragraph("MENU IDEA", header_cell), Paragraph("FOODS USED", header_cell)]]
    for day, meals in menu.items():
        for meal in meals:
            ingredient_names = [FOOD_BY_ID[x].get("en",x) for x in meal["ingredients"] if x in FOOD_BY_ID]
            rows.append([Paragraph(day, cell), Paragraph(meal["slot"], cell), Paragraph(meal["name"], cell), Paragraph(", ".join(ingredient_names) if ingredient_names else "Optional", small)])
    table = Table(rows, colWidths=[25*mm, 32*mm, 75*mm, 135*mm], repeatRows=1, hAlign="LEFT")
    commands = [
        ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#075E45")),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("GRID",(0,0),(-1,-1),0.35,colors.HexColor("#D5E3DB")),
        ("LEFTPADDING",(0,0),(-1,-1),7),("RIGHTPADDING",(0,0),(-1,-1),7),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
    ]
    for row_index in range(1, len(rows)):
        commands.append(("BACKGROUND",(0,row_index),(-1,row_index), colors.HexColor("#F1F8F4") if row_index % 2 else colors.white))
        if (row_index-1) % len(SLOTS) == 0:
            commands.append(("BACKGROUND",(0,row_index),(0,row_index+len(SLOTS)-1),colors.HexColor("#D9EFE3")))
    table.setStyle(TableStyle(commands)); story.append(table)
    story += [Spacer(1, 6*mm), Paragraph("DesiFit is an educational planning tool, not a medical device or individualized diet prescription. Nutritional needs and food suitability vary. Seek qualified advice for allergies, medical conditions or special dietary needs.", small)]
    doc.build(story)
    return buffer.getvalue()


def render_grocery() -> None:
    st.subheader(tr("grocery")); menu = st.session_state.get("generated_menu")
    if not menu: st.info("Build your seven-day menu first. The grocery list is derived from ingredients actually used in that menu."); return
    groups = ingredient_list(menu); st.caption("This list includes only foods used in your current menu. Check items to prepare your shopping reminder.")
    checked = []
    for group, items in groups.items():
        with st.expander(group, expanded=True):
            for item in items:
                if st.checkbox(item, key="shop_"+group+"_"+item): checked.append(item)
    st.session_state.grocery_checked = checked
    if checked:
        txt = "DesiFit grocery reminder\n\n" + "\n".join("[ ] "+x for x in checked)
        st.download_button("Download selected shopping reminder (.txt)", txt, "desifit_grocery_list.txt", "text/plain")


def render_planner() -> None:
    st.subheader(tr("planner")); st.write("Your menu is generated from foods you selected and approved substitutions. The planner will not silently replace missing foods with excluded foods.")
    if st.button(tr("generate"), type="primary", use_container_width=True):
        try:
            st.session_state.generated_menu = make_menu(); st.success("Your menu has been built using your approved food list.")
        except ValueError as exc: st.session_state.generated_menu = None; st.error(str(exc))
    menu = st.session_state.get("generated_menu")
    if not menu: st.info("Select foods you eat, then approve any substitutions you want to include. Return here to generate your week."); return
    for day, meals in menu.items():
        with st.expander(day, expanded=(day == date.today().strftime("%A"))):
            for meal in meals:
                names = [FOOD_BY_ID[x].get("en",x) for x in meal["ingredients"] if x in FOOD_BY_ID]
                st.markdown(f"**{meal['slot']}:** {meal['name']}")
                st.caption("Foods used: " + (", ".join(names) if names else "Optional"))
    st.info("General meal ideas only. Check ingredients and suitability, especially where allergies or medical dietary requirements apply.")
    pdf = create_pdf(menu)
    st.download_button(tr("download"), data=pdf, file_name="desifit_7_day_meal_plan.pdf", mime="application/pdf", use_container_width=True)


def render_habits() -> None:
    st.subheader(tr("habits")); st.caption("Add your daily activities by checking the habits you completed. The line graph shows the number recorded each day over the last seven days.")
    habits = ["Regular meals","Fruit included","Vegetables included","Water breaks","Enjoyable movement / outdoor time","Consistent sleep routine","Screen break","Time with family or friends","Read / learn something","Prepare or help with a meal"]
    history = st.session_state.setdefault("habit_log", {})
    selected_day = st.date_input("Record habits for", value=date.today(), max_value=date.today())
    day_key = selected_day.isoformat(); previous = set(history.get(day_key, [])); completed = []
    cols = st.columns(2)
    for i, habit in enumerate(habits):
        with cols[i % 2]:
            if st.checkbox(habit, value=habit in previous, key=f"habit_{day_key}_{i}"): completed.append(habit)
    history[day_key] = completed
    st.metric("Activities recorded for selected day", f"{len(completed)} / {len(habits)}")
    chart_days = [date.today()-timedelta(days=i) for i in range(6,-1,-1)]
    chart_rows = [{"Day": d.strftime("%a %d"), "Activities completed": len(history.get(d.isoformat(), []))} for d in chart_days]
    st.markdown("#### Weekly activity trend")
    st.line_chart(chart_rows, x="Day", y="Activities completed", use_container_width=True)
    st.caption("The graph reflects only days you recorded. Missing days are shown as zero; this is a reflection aid, not a score or competition. History remains in this Streamlit session and is not permanent cloud storage.")


def render_ai() -> None:
    st.subheader("AI menu assistant")
    gkey = secret("GROQ_API_KEY") or st.session_state.get("gkey", ""); mkey = secret("GEMINI_API_KEY") or st.session_state.get("mkey", "")
    if not gkey and not mkey: st.info("Add Groq and/or Gemini API keys in Streamlit Cloud Secrets. The food planner works without AI."); return
    if st.button("Ask AI to explain my menu"):
        menu = st.session_state.get("generated_menu")
        if not menu: st.warning("Generate a menu first."); return
        age = st.session_state.get("age", 0); guard = "Adult user; no diagnosis or prescription." if age >= 18 else "Under 18; general balanced food education only; no calorie, BMI, BMR, TDEE, weight or macro targets."
        prompt = f"Explain this Pakistani menu in {st.session_state.get('language','English')}. Do not add foods that are not in the menu. Mention practical preparation ideas and food safety. Context: {guard}. Menu: {json.dumps(menu, ensure_ascii=False)}"
        try:
            with st.spinner("Contacting configured AI provider..."):
                result, provider = ai_request(prompt)
            st.session_state.ai_result = result; st.session_state.ai_provider = provider
        except Exception as exc: st.error(str(exc))
    if st.session_state.get("ai_result"):
        st.caption("Generated by " + st.session_state.get("ai_provider", "AI")); st.markdown(st.session_state.ai_result)


def render_settings() -> None:
    st.subheader(tr("settings")); groq = secret("GROQ_API_KEY") or st.text_input("Groq API key", type="password"); gemini = secret("GEMINI_API_KEY") or st.text_input("Gemini API key", type="password")
    order = st.selectbox("Provider order", ["Groq first, Gemini fallback","Gemini first, Groq fallback","Groq only","Gemini only"])
    groq_model = st.text_input("Groq model ID", GROQ_MODEL_DEFAULT); gemini_model = st.text_input("Gemini model ID", GEMINI_MODEL_DEFAULT)
    st.session_state.update(gkey=groq, mkey=gemini, ai_order=order, gmodel=groq_model.strip(), mmodel=gemini_model.strip())
    st.write("Groq:", "Configured" if groq else "Not configured", "· Gemini:", "Configured" if gemini else "Not configured")
    st.caption("Free-tier access and model limits can change. Store keys in Streamlit Secrets, not GitHub. Avoid sending identifiable or sensitive health information to AI providers.")


def main() -> None:
    st.session_state.setdefault("language", "English"); st.session_state.setdefault("habit_log", {}); st.session_state.setdefault("generated_menu", None)
    css()
    with st.sidebar:
        st.markdown("## 🥗 DesiFit 2.2")
        st.session_state.language = st.selectbox("Language / زبان", ["English","اردو"], index=0 if st.session_state.language == "English" else 1)
        st.caption("Version " + APP_VERSION)
    st.markdown(f"<div class='hero'><h1>🥗 DesiFit 2.2</h1><p>{tr('tagline')}</p></div>", unsafe_allow_html=True)
    tabs = st.tabs(["👤 "+tr("profile"),"🥗 "+tr("preferences"),"📚 "+tr("foods"),"🔁 "+tr("swap"),"📅 "+tr("planner"),"🛒 "+tr("grocery"),"📈 "+tr("habits"),"✨ AI assistant"])
    with tabs[0]: render_profile()
    with tabs[1]: render_preferences()
    with tabs[2]: render_food_database()
    with tabs[3]: render_substitutions()
    with tabs[4]: render_planner()
    with tabs[5]: render_grocery()
    with tabs[6]: render_habits()
    with tabs[7]: render_settings(); render_ai()
    st.divider(); st.caption("DesiFit is an educational food-planning tool, not a medical device or substitute for advice from a registered dietitian or clinician.")

if __name__ == "__main__": main()
