"""DesiFit 2.1 - bilingual Pakistani food education and meal planner.
Dependencies: Streamlit only. Groq/Gemini called through their REST APIs.
"""
from __future__ import annotations
import json, textwrap, urllib.error, urllib.parse, urllib.request
from datetime import date
from pathlib import Path
from typing import Any
import streamlit as st

st.set_page_config(page_title="DesiFit 2.1 | Pakistani Food Planner", page_icon="🥗", layout="wide")
APP_VERSION = "2.1.0"
DATA_DIR = Path(__file__).parent / "data"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
GROQ_MODEL_DEFAULT = "llama-3.3-70b-versatile"
GEMINI_MODEL_DEFAULT = "gemini-2.5-flash"


def load_json(filename: str, fallback: Any) -> Any:
    try:
        with (DATA_DIR / filename).open(encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return fallback

FOODS = load_json("pakistani_foods.json", [])
if not FOODS:
    FOODS = [
      {"id":"roti","en":"Whole-wheat roti","ur":"گندم کی روٹی","category":"Grains","serving":"1 medium","kcal":120,"protein":4,"carbs":24,"fat":1.5,"fiber":3.5,"tags":["vegetarian","vegan"]},
      {"id":"rice","en":"Cooked basmati rice","ur":"پکے ہوئے چاول","category":"Grains","serving":"1 cup","kcal":205,"protein":4.3,"carbs":45,"fat":0.4,"fiber":0.6,"tags":["vegetarian","vegan"]},
    ]

TEXT = {
"English":{"tagline":"Pakistani food ideas, practical meal planning and healthy habits.","profile":"Profile & BMI","preferences":"Food preferences","foods":"Food database","swap":"Food substitutions","grocery":"Grocery builder","planner":"7-day meal planner","habits":"Habits & progress","settings":"AI settings","age":"Age (years)","save":"Save profile","minor":"For users under 18, this app provides general food and habit education only. It does not calculate BMI, BMR, TDEE, calorie targets, weight targets or personalized macros.","adult_note":"Adult estimates are educational screening information, not a diagnosis or a diet prescription.","planner_note":"Choose your preferences, review foods, substitutions and grocery items first. Then generate your menu here.","generate":"Generate my 7-day menu","download":"Download 7-day meal-plan PDF","search":"Search foods in English or Urdu","category":"Food category","all":"All categories","serving":"Household serving","nutrition":"Show approximate nutrition (adults only)","provider":"AI provider order","allergy":"Allergies / foods to avoid","saved":"Profile saved.","bmr":"Energy used at rest","tdee":"Estimated daily energy use","bmi":"BMI screening result"},
"اردو":{"tagline":"پاکستانی کھانے، ہفتہ وار منصوبہ بندی اور صحت مند عادات۔","profile":"پروفائل اور BMI","preferences":"غذائی ترجیحات","foods":"غذائی ڈیٹابیس","swap":"متبادل غذائیں","grocery":"راشن کی فہرست","planner":"سات دن کا مینو","habits":"عادات اور پیش رفت","settings":"اے آئی ترتیبات","age":"عمر (سال)","save":"پروفائل محفوظ کریں","minor":"18 سال سے کم عمر افراد کے لیے یہ ایپ صرف عمومی غذائی اور صحت مند عادات کی معلومات دیتی ہے۔ BMI، BMR، TDEE یا وزن اور کیلوریز کے ذاتی اہداف نہیں دکھائے جاتے۔","adult_note":"بالغ افراد کے اعدادوشمار صرف عمومی معلومات اور اسکریننگ کے لیے ہیں، طبی تشخیص یا غذائی نسخہ نہیں۔","planner_note":"پہلے اپنی ترجیحات منتخب کریں، غذاؤں اور متبادل کا جائزہ لیں اور راشن بنائیں۔ پھر یہاں مینو تیار کریں۔","generate":"میرا سات دن کا مینو بنائیں","download":"سات دن کے مینو کی PDF حاصل کریں","search":"انگریزی یا اردو میں غذا تلاش کریں","category":"غذا کی قسم","all":"تمام اقسام","serving":"گھریلو مقدار","nutrition":"تقریبی غذائی معلومات دکھائیں (صرف بالغ)","provider":"اے آئی فراہم کنندہ کی ترتیب","allergy":"الرجی یا پرہیز والی غذائیں","saved":"پروفائل محفوظ ہوگیا۔","bmr":"آرام کی حالت میں جسم کی توانائی","tdee":"روزانہ توانائی کا اندازہ","bmi":"BMI اسکریننگ کا نتیجہ"}}

def tr(key: str) -> str:
    return TEXT.get(st.session_state.get("language","English"), TEXT["English"]).get(key, TEXT["English"].get(key,key))

def secret(name: str) -> str:
    try: return str(st.secrets.get(name, "") or "").strip()
    except Exception: return ""

def call_groq(key: str, prompt: str, model: str) -> str:
    payload={"model":model,"messages":[{"role":"system","content":"You are DesiFit, a cautious Pakistani food education assistant. Use supplied food data only. Do not diagnose or prescribe. For users under 18, give general balanced-eating guidance only and never provide calorie, BMI, BMR, TDEE, weight or macro targets."},{"role":"user","content":prompt}],"temperature":0.35,"max_tokens":1600}
    req=urllib.request.Request(GROQ_URL,data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=45) as r: data=json.loads(r.read().decode())
    return data["choices"][0]["message"]["content"].strip()

def call_gemini(key: str, prompt: str, model: str) -> str:
    url=GEMINI_URL.format(model=urllib.parse.quote(model,safe="-._"),key=urllib.parse.quote(key,safe=""))
    payload={"contents":[{"parts":[{"text":"You are DesiFit, a cautious Pakistani food education assistant. Use supplied food data only. Do not diagnose or prescribe. For users under 18, give general balanced-eating guidance only and never provide calorie, BMI, BMR, TDEE, weight or macro targets.\n\n"+prompt}]}],"generationConfig":{"temperature":0.35,"maxOutputTokens":1600}}
    req=urllib.request.Request(url,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=45) as r: data=json.loads(r.read().decode())
    return "".join(p.get("text","") for p in data["candidates"][0]["content"]["parts"]).strip()

def ai_request(prompt: str, order: str, gkey: str, mkey: str, gmodel: str, mmodel: str) -> tuple[str,str]:
    choices={"Groq first, Gemini fallback":[("Groq",gkey,call_groq,gmodel),("Gemini",mkey,call_gemini,mmodel)],"Gemini first, Groq fallback":[("Gemini",mkey,call_gemini,mmodel),("Groq",gkey,call_groq,gmodel)],"Groq only":[("Groq",gkey,call_groq,gmodel)],"Gemini only":[("Gemini",mkey,call_gemini,mmodel)]}
    errors=[]
    for name,key,fn,model in choices[order]:
        if not key: errors.append(name+": API key missing"); continue
        try:
            result=fn(key,prompt,model)
            if result: return result,name
            errors.append(name+": empty response")
        except Exception as e: errors.append(name+": "+str(e)[:150])
    raise RuntimeError("No AI provider succeeded. "+" | ".join(errors))

# Menu building blocks are intentionally food-group based, so a selected preference
# changes the menu rather than only changing a label.
MEAL_BANK = {
"Breakfast":["Vegetable omelette + whole-wheat roti","Oats porridge + milk + seasonal fruit","Chana chaat + plain dahi","Dahi + fruit + homemade oats","Besan chilla + mint raita","Boiled eggs + roti + cucumber","Vegetable poha / savoury rice"],
"Mid-morning snack":["Guava or apple","Banana","Seasonal fruit","Roasted chana","Plain yogurt","A small handful of nuts (if safe)"],
"Lunch":["Mixed daal + roti + kachumber","Chicken salan + rice + vegetables","Chana pulao + raita","Bhindi + roti + plain dahi","Fish curry + rice + salad","Lobia curry + roti","Seasonal vegetable curry + daal + roti"],
"Afternoon snack":["Plain lassi + roasted chana","Fruit + plain yogurt","Corn chaat","Homemade yogurt chaat","Milk or fortified alternative","Cucumber and carrot sticks + hummus"],
"Dinner":["Chicken karahi (moderate oil) + roti + salad","Daal chawal + cooked vegetables","Grilled fish + roti + salad","Vegetable khichri + raita","Aloo palak + roti + dahi","Chicken vegetable pulao + salad","Mixed bean curry + rice"],
"Evening option":["Milk or fortified alternative","Seasonal fruit","Plain yogurt","No extra snack needed if not hungry"]}
VEG_REPLACEMENTS={"Chicken salan + rice + vegetables":"Lobia curry + rice + vegetables","Fish curry + rice + salad":"Chana curry + rice + salad","Grilled fish + roti + salad":"Mixed daal + roti + salad","Chicken karahi (moderate oil) + roti + salad":"Paneer or chickpea curry + roti + salad","Chicken vegetable pulao + salad":"Vegetable and chickpea pulao + salad"}
VEGAN_REPLACEMENTS={"Oats porridge + milk + seasonal fruit":"Oats porridge + fortified soy drink + seasonal fruit","Dahi + fruit + homemade oats":"Fortified soy yogurt + fruit + homemade oats","Plain yogurt":"Fortified soy yogurt","Plain lassi + roasted chana":"Unsweetened fortified soy drink + roasted chana","Milk or fortified alternative":"Fortified soy drink","Milk or fortified alternative":"Fortified soy drink"}


def make_menu(preference: str, avoid: list[str], style: str) -> dict[str,list[str]]:
    import random
    rng=random.Random(27)
    menu={}
    days=["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    for day in days:
        meals=[]
        for slot, options in MEAL_BANK.items():
            candidates=list(options)
            if preference in ("Vegetarian", "Egg-friendly vegetarian", "Vegan", "Pescatarian"):
                candidates=[VEG_REPLACEMENTS.get(x,x) for x in candidates if not any(w in x.lower() for w in ["chicken","fish curry","grilled fish"])]
            if preference == "Egg-friendly vegetarian":
                candidates=[x for x in candidates if "egg" not in x.lower() or "omelette" in x.lower()]
            if preference == "Vegan":
                candidates=[VEGAN_REPLACEMENTS.get(x,x) for x in candidates if not any(w in x.lower() for w in ["egg","omelette","dahi","yogurt","raita","milk","lassi","paneer"])]
            if preference == "Pescatarian": candidates=[x for x in candidates if "chicken" not in x.lower()]
            if preference == "Dairy-free":
                candidates=[x.replace("plain dahi","soy yogurt").replace("raita","cucumber salad").replace("milk","fortified soy drink").replace("lassi","fortified soy drink") for x in candidates if not any(w in x.lower() for w in ["paneer","dahi","yogurt","raita","milk","lassi"])]
            if preference == "Gluten-aware":
                candidates=[x.replace("roti","rice cakes or rice").replace("wheat","rice") for x in candidates if not any(w in x.lower() for w in ["roti","paratha","dalia","wheat","chapati"])]
            if preference == "Low-spice":
                candidates=[x for x in candidates if "karahi" not in x.lower() and "chilli" not in x.lower()]
            if style=="Sindhi-inspired": candidates=[x for x in candidates if not ("poha" in x.lower())]
            safe=[]
            for item in candidates:
                if not any(a.lower() in item.lower() for a in avoid): safe.append(item)
            meals.append(rng.choice(safe or candidates or options))
        menu[day]=meals
    return menu


def create_pdf(title: str, menu: dict[str,list[str]], notes: str="") -> bytes:
    """Generate a conservative PDF 1.4 with correct xref offsets for browser viewers."""
    lines=[title,"DesiFit 2.1 | Pakistani food ideas and meal-planning education","","General educational menu; not a medical prescription.","Check ingredients and cross-contact for allergies.","Household portions and recipes vary.",""]
    for day,meals in menu.items():
        lines.append(day)
        for i,meal in enumerate(meals,1): lines.append(f"  {i}. {meal}")
        lines.append("")
    if notes: lines += ["Notes:",notes]
    wrapped=[]
    for line in lines: wrapped += textwrap.wrap(line,width=82) or [""]
    pages=[wrapped[i:i+48] for i in range(0,len(wrapped),48)] or [[]]
    objs={}
    objs[1]=b"<< /Type /Catalog /Pages 2 0 R >>"
    page_ids=[]; next_id=4
    for page_lines in pages:
        content_id=next_id; page_id=next_id+1; next_id+=2
        stream=["BT","/F1 10 Tf","50 790 Td","14 TL"]
        for line in page_lines:
            s=line.encode("ascii","replace").decode("ascii").replace("\\","\\\\").replace("(","\\(").replace(")","\\)")
            stream.extend([f"({s}) Tj","T*"])
        stream.append("ET"); raw="\n".join(stream).encode("ascii")
        objs[content_id]=b"<< /Length "+str(len(raw)).encode()+b" >>\nstream\n"+raw+b"\nendstream"
        objs[page_id]=f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>".encode()
        page_ids.append(page_id)
    objs[2]=f"<< /Type /Pages /Kids [{' '.join(str(x)+' 0 R' for x in page_ids)}] /Count {len(page_ids)} >>".encode()
    objs[3]=b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    out=bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"); offsets={}
    for oid in sorted(objs):
        offsets[oid]=len(out); out.extend(f"{oid} 0 obj\n".encode()+objs[oid]+b"\nendobj\n")
    xref=len(out); maxid=max(objs)
    out.extend(f"xref\n0 {maxid+1}\n0000000000 65535 f \n".encode())
    for oid in range(1,maxid+1): out.extend((f"{offsets[oid]:010d} 00000 n \n" if oid in offsets else "0000000000 00000 f \n").encode())
    out.extend(f"trailer\n<< /Size {maxid+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(out)


def css():
    st.markdown("""<style>.block-container{max-width:1450px;padding-top:1.2rem}.hero{padding:1.4rem 1.6rem;border-radius:18px;background:linear-gradient(120deg,#064e3b,#059669);color:white;margin-bottom:1rem}.hero h1{color:white!important;margin:0}.hero p{color:#d1fae5;margin:.35rem 0 0}.stMetric{background:#f7faf8;border:1px solid #e3ebe6;padding:12px;border-radius:12px}</style>""",unsafe_allow_html=True)


def render_profile():
    st.subheader(tr("profile")); st.caption("BMI categories below apply to adults only. For children and teenagers, BMI must be interpreted using age- and sex-specific growth charts by a qualified professional.")
    with st.form("profile"):
        age=st.number_input(tr("age"),min_value=5,max_value=100,value=int(st.session_state.get("age",13)))
        submitted=st.form_submit_button(tr("save"),use_container_width=True)
    if submitted: st.session_state.age=int(age); st.success(tr("saved"))
    if "age" not in st.session_state: st.info("Save your age to see the appropriate information."); return
    if st.session_state.age<18:
        st.info(tr("minor")); st.write("General guidance: eat a variety of foods, enjoy regular meals, drink water and discuss individual growth or nutrition questions with a parent/guardian and qualified health professional."); return
    st.success(tr("adult_note"))
    with st.form("adult_profile"):
        c1,c2,c3=st.columns(3)
        h=c1.number_input("Height (cm)",100.,230.,float(st.session_state.get("height_cm",170.)),0.5)
        w=c2.number_input("Weight (kg)",30.,300.,float(st.session_state.get("weight_kg",70.)),0.5)
        sex=c3.selectbox("Equation input",["Male","Female"],index=0 if st.session_state.get("sex","Male")=="Male" else 1)
        activity=st.selectbox("Usual activity",["Mostly sitting","Light activity","Moderate activity","Very active"],index=["Mostly sitting","Light activity","Moderate activity","Very active"].index(st.session_state.get("activity","Moderate activity")))
        calc=st.form_submit_button("Calculate estimates",use_container_width=True)
    if calc:
        st.session_state.update(height_cm=h,weight_kg=w,sex=sex,activity=activity)
    if all(k in st.session_state for k in ("height_cm","weight_kg","sex","activity")):
        h=st.session_state.height_cm; w=st.session_state.weight_kg
        bmi=w/(h/100)**2
        bmr=10*w+6.25*h-5*st.session_state.age+(5 if st.session_state.sex=="Male" else -161)
        factor={"Mostly sitting":1.2,"Light activity":1.375,"Moderate activity":1.55,"Very active":1.725}[st.session_state.activity]
        tdee=bmr*factor
        if bmi<18.5: category="Below the usual adult range"
        elif bmi<25: category="Within the usual adult range"
        elif bmi<30: category="Above the usual adult range"
        else: category="High BMI range"
        st.markdown("### Adult BMI screening")
        a,b=st.columns([1,2]); a.metric("BMI",f"{bmi:.1f}"); a.info(category)
        b.markdown("**Adult BMI reference ranges**\n\n- Below 18.5: lower than usual range\n- 18.5–24.9: usual reference range\n- 25.0–29.9: above usual range\n- 30.0 and above: high BMI range")
        st.caption("For South Asian adults, health risks can increase at lower BMI values; commonly used action points are 23 and 27.5. BMI is only a screening tool and does not assess body composition or diagnose illness.")
        x,y=st.columns(2); x.metric("Energy used while resting (BMR estimate)",f"{bmr:.0f} kcal/day",help="Approximate energy your body uses for basic functions at rest."); y.metric("Estimated energy used in a usual day (TDEE)",f"{tdee:.0f} kcal/day",help="Approximate total daily energy use, including normal activity.")
        st.caption("These estimates are not calorie goals, recommended intake levels or weight-change prescriptions.")

PREFS=["No preference","Vegetarian","Egg-friendly vegetarian","Vegan","Pescatarian","Halal, no pork","Dairy-free","Gluten-aware","Low-spice","Sindhi-inspired","Punjabi-inspired","Simple budget-friendly meals"]
FOOD_GROUPS={"Grains & staples":["Whole-wheat roti","Cooked basmati rice","Brown rice","Oats porridge","Dalia (broken wheat)","Plain paratha","Chapati","Khichri"],"Pulses & beans":["Mixed daal","Masoor daal","Moong daal","Chana","Lobia","Rajma","Daal mash"],"Protein foods":["Egg","Chicken","Fish","Paneer","Tofu","Roasted chana"],"Dairy & alternatives":["Milk","Plain dahi","Lassi","Fortified soy drink","Soy yogurt"],"Fruit & vegetables":["Banana","Apple","Guava","Orange","Dates","Mango","Spinach","Bhindi","Aloo","Carrot","Cucumber","Tomato","Cauliflower","Seasonal vegetables"],"Nuts & seeds":["Almonds","Peanuts","Walnuts","Sesame seeds","Pumpkin seeds"]}


def render_preferences():
    st.subheader(tr("preferences")); st.write("Your selections shape the menu and grocery suggestions. These are preferences, not allergy checks.")
    st.session_state.food_pref=st.selectbox("Eating pattern",PREFS,index=PREFS.index(st.session_state.get("food_pref","No preference")))
    st.session_state.cuisine_style=st.selectbox("Meal style",["Mixed Pakistani","Sindhi-inspired","Punjabi-inspired","Simple budget-friendly meals","Quick meals","Home-style traditional"])
    st.session_state.spice=st.select_slider("Spice preference",["Mild","Medium","Spicy"],value=st.session_state.get("spice","Medium"))
    st.session_state.avoid_foods=st.multiselect("Foods you prefer to exclude",[x for vals in FOOD_GROUPS.values() for x in vals],default=st.session_state.get("avoid_foods",[]))
    st.session_state.allergies=st.text_input("Allergies (separate with commas)",value=st.session_state.get("allergies",""),help="Always verify ingredients and cross-contact; this app cannot guarantee allergen safety.")
    st.session_state.servings=st.selectbox("Household meal size",["1 person","2 people","3–4 people","5–6 people"],index=["1 person","2 people","3–4 people","5–6 people"].index(st.session_state.get("servings","1 person")))
    st.success("Preferences saved for this session. Review the food database and substitutions before generating the menu.")


def render_food_database():
    st.subheader(tr("foods")); query=st.text_input(tr("search")); cats=[tr("all")]+sorted({f.get("category","Other") for f in FOODS}); cat=st.selectbox(tr("category"),cats)
    adult=st.session_state.get("age",0)>=18; show=st.checkbox(tr("nutrition"),value=True) if adult else False
    if not adult: st.info("Detailed calorie and macronutrient figures are hidden for users under 18. Food names, groups and household serving examples remain available.")
    matched=0
    for f in FOODS:
        hay=" ".join(str(f.get(k,"")) for k in ("en","ur","category","tags")).lower()
        if query and query.lower() not in hay: continue
        if cat!=tr("all") and f.get("category")!=cat: continue
        matched+=1
        with st.container(border=True):
            c1,c2=st.columns([3,2]); c1.markdown(f"**{f.get('en','')}** · {f.get('ur','')}"); c1.caption(f"{tr('serving')}: {f.get('serving','household portion')} · {f.get('category','Other')}")
            if show and adult: c2.write(f"Energy ~{f.get('kcal','—')} kcal · Protein {f.get('protein','—')} g"); c2.write(f"Carbohydrate {f.get('carbs','—')} g · Fat {f.get('fat','—')} g · Fibre {f.get('fiber','—')} g")
            else: c2.write("A food option to add variety across food groups.")
    if not matched: st.warning("No matching foods. Try a broader search or select all categories.")
    st.caption("Values are approximate household-serving estimates. Actual values vary by recipe, brand, oil and portion size.")

SWAPS={"Grains & staples":{"Roti":["Chapati","Whole-wheat roti","Brown rice","Basmati rice","Dalia","Oats","Khichri"]},"Pulses & beans":{"Daal":["Masoor daal","Moong daal","Chana","Lobia","Rajma","Daal mash"]},"Protein foods":{"Egg / meat / fish":["Egg","Chicken","Fish","Chana","Lobia","Paneer","Tofu"]},"Dairy & alternatives":{"Milk / yogurt":["Milk","Plain dahi","Lassi","Fortified soy drink","Soy yogurt"]},"Fruit":{"Seasonal fruit":["Banana","Apple","Guava","Orange","Mango","Dates","Melon"]},"Vegetables":{"Vegetable side dish":["Spinach","Bhindi","Aloo","Carrot","Cucumber","Tomato","Cauliflower","Mixed seasonal vegetables"]}}

def render_substitutions():
    st.subheader(tr("swap")); group=st.selectbox("Choose food group",list(SWAPS)); source=st.selectbox("Replace this food",list(SWAPS[group].values())[0]); options=[x for x in list(SWAPS[group].values())[0] if x!=source]
    st.markdown("### Possible alternatives")
    cols=st.columns(3)
    for i,item in enumerate(options):
        with cols[i%3]: st.markdown(f"<div style='padding:12px;border:1px solid #dce7df;border-radius:12px;margin-bottom:8px'><b>{item}</b><br><small>Alternative within a similar food group</small></div>",unsafe_allow_html=True)
    st.caption("Alternatives are not nutritionally identical. Consider allergies, religious/cultural needs, medical advice and ingredients. This is not an allergen safety guarantee.")


def ingredient_list(menu: dict[str,list[str]]) -> dict[str,list[str]]:
    text=" ".join(x.lower() for meals in menu.values() for x in meals)
    groups={"Grains & staples":["whole-wheat flour / atta","rice","oats","broken wheat / dalia","paratha / chapati"],"Pulses & beans":["masoor / mixed daal","moong daal","chana / chickpeas","lobia / kidney beans"],"Protein foods":["eggs","chicken","fish","paneer or tofu"],"Dairy & alternatives":["milk","plain yogurt / dahi","lassi","fortified soy drink"],"Fruit":["bananas","apples","guava / seasonal fruit","dates"],"Vegetables & herbs":["onions","tomatoes","cucumbers","spinach / seasonal greens","seasonal vegetables","fresh coriander / mint","lemons"],"Pantry & seasoning":["cooking oil","iodized salt","turmeric","cumin","coriander powder","chilli / black pepper"]}
    return groups

def render_grocery():
    st.subheader(tr("grocery")); menu=st.session_state.get("generated_menu")
    if not menu: st.info("Generate a seven-day menu first. Your grocery checklist will then be prepared from the menu."); return
    groups=ingredient_list(menu); people=int(st.session_state.get("servings","1 person").split()[0]) if st.session_state.get("servings","1 person").split()[0].isdigit() else 1
    st.caption(f"Checklist for {st.session_state.get('servings','1 person')}. Quantities are intentionally left for household adjustment because recipes and appetites vary.")
    chosen=[]
    for group,items in groups.items():
        with st.expander(group,expanded=True):
            for item in items:
                if st.checkbox(item,key="groc_"+item): chosen.append(item)
    st.session_state.grocery_checked=chosen
    if chosen:
        content="DesiFit 2.1 grocery checklist\n\n"+"\n".join("[ ] "+x for x in chosen)
        st.download_button("Download selected grocery items (.txt)",content,"desifit_grocery_checklist.txt","text/plain")
    st.caption("The list is a practical starter checklist, not an exact ingredient/quantity extraction from every recipe.")


def render_planner():
    st.subheader(tr("planner")); st.caption(tr("planner_note"))
    if st.button(tr("generate"),type="primary",use_container_width=True):
        pref=st.session_state.get("food_pref","No preference"); avoid=st.session_state.get("avoid_foods",[])+[x.strip() for x in st.session_state.get("allergies","").split(",") if x.strip()]
        st.session_state.generated_menu=make_menu(pref,avoid,st.session_state.get("cuisine_style","Mixed Pakistani"))
    menu=st.session_state.get("generated_menu")
    if not menu: st.info("Complete the Food preferences tab, explore the food database and substitutions, then generate your menu here."); return
    labels=["Breakfast","Mid-morning snack","Lunch","Afternoon snack","Dinner","Evening option"]
    for day,meals in menu.items():
        with st.expander(day,expanded=(day==date.today().strftime("%A"))):
            for label,meal in zip(labels,meals): st.markdown(f"**{label}:** {meal}")
    st.info("General meal ideas only. Adjust to appetite, availability and professional advice. Check all ingredients for allergies.")
    pdf=create_pdf("DesiFit 2.1 - Seven-day Pakistani meal ideas",menu)
    st.download_button(tr("download"),data=pdf,file_name="desifit_7_day_meal_plan.pdf",mime="application/pdf",use_container_width=True)
    st.caption("PDF uses a standard PDF 1.4 structure and English text for broad browser compatibility.")


def render_habits():
    st.subheader(tr("habits")); today=date.today().isoformat(); habits=["Eat regular meals","Include a pulse, egg or other protein food","Eat fruit","Eat vegetables or salad","Drink water regularly","Get a consistent night's sleep","Enjoy movement or outdoor time","Take a screen break"]
    st.caption("A gentle habit reflection tool, not a score or competition.")
    prev=st.session_state.setdefault("habit_log",{}).get(today,[]); done=[]; cols=st.columns(2)
    for i,h in enumerate(habits):
        with cols[i%2]:
            if st.checkbox(h,value=h in prev,key="habit_"+today+str(i)): done.append(h)
    st.session_state.habit_log[today]=done; st.progress(len(done)/len(habits)); st.write(f"{len(done)} of {len(habits)} habits checked today.")
    history=st.session_state.habit_log
    if history:
        st.markdown("#### Recent consistency")
        for d,vals in sorted(history.items(),reverse=True)[:7]: st.write(f"{d}: {len(vals)} habits checked")
        csv="date,habits_checked\n"+"\n".join(f"{d},{len(v)}" for d,v in sorted(history.items()))
        st.download_button("Export habit history (.csv)",csv,"desifit_habits.csv","text/csv")
    st.caption("History is held in the current Streamlit session; it is not permanent cloud storage.")


def render_ai():
    st.subheader("AI menu assistant"); gkey=secret("GROQ_API_KEY") or st.session_state.get("gkey",""); mkey=secret("GEMINI_API_KEY") or st.session_state.get("mkey","")
    if not gkey and not mkey: st.info("Add Groq and/or Gemini API keys in Streamlit Cloud Secrets. The app works without AI."); return
    if st.button("Ask AI to explain my menu"):
        menu=st.session_state.get("generated_menu")
        if not menu: st.warning("Generate a menu first."); return
        age=st.session_state.get("age",0); guard="Adult user; no medical diagnosis or prescription." if age>=18 else "Under 18; provide general balanced food education only; no calorie, BMI, BMR, TDEE, weight or macro targets."
        prompt=f"Explain this Pakistani meal menu in clear {st.session_state.get('language','English')}. Offer practical variety, food-safety reminders and substitutions, but do not invent nutrition values. User context: {guard}. Preferences: {st.session_state.get('food_pref')}; menu: {json.dumps(menu,ensure_ascii=False)}"
        try:
            with st.spinner("Contacting AI provider..."):
                result,provider=ai_request(prompt,st.session_state.get("ai_order","Groq first, Gemini fallback"),gkey,mkey,st.session_state.get("gmodel",GROQ_MODEL_DEFAULT),st.session_state.get("mmodel",GEMINI_MODEL_DEFAULT))
            st.session_state.ai_result=result; st.session_state.ai_provider=provider
        except Exception as e: st.error(str(e))
    if st.session_state.get("ai_result"): st.caption("Generated by "+st.session_state.get("ai_provider","AI")); st.markdown(st.session_state.ai_result)


def render_settings():
    st.subheader(tr("settings")); g=secret("GROQ_API_KEY") or st.text_input("Groq API key",type="password"); m=secret("GEMINI_API_KEY") or st.text_input("Gemini API key",type="password")
    order=st.selectbox(tr("provider"),["Groq first, Gemini fallback","Gemini first, Groq fallback","Groq only","Gemini only"])
    gm=st.text_input("Groq model ID",GROQ_MODEL_DEFAULT); mm=st.text_input("Gemini model ID",GEMINI_MODEL_DEFAULT)
    st.session_state.update(gkey=g,mkey=m,ai_order=order,gmodel=gm.strip(),mmodel=mm.strip())
    st.write("Groq:","Configured" if g else "Not configured"); st.write("Gemini:","Configured" if m else "Not configured")
    st.caption("Free-tier access and model limits can change. Store keys in Streamlit Secrets, not GitHub. Avoid entering identifiable or sensitive medical information.")


def main():
    st.session_state.setdefault("language","English"); st.session_state.setdefault("habit_log",{}); st.session_state.setdefault("generated_menu",None)
    css()
    with st.sidebar:
        st.markdown("## 🥗 DesiFit 2.1"); st.session_state.language=st.selectbox("Language / زبان",["English","اردو"],index=0 if st.session_state.language=="English" else 1); st.caption("Version "+APP_VERSION)
    st.markdown(f"<div class='hero'><h1>🥗 DesiFit 2.1</h1><p>{tr('tagline')}</p></div>",unsafe_allow_html=True)
    tabs=st.tabs(["👤 "+tr("profile"),"⚙️ "+tr("preferences"),"🥘 "+tr("foods"),"🔁 "+tr("swap"),"🛒 "+tr("grocery"),"📅 "+tr("planner"),"🌱 "+tr("habits"),"✨ AI assistant"])
    with tabs[0]: render_profile()
    with tabs[1]: render_preferences()
    with tabs[2]: render_food_database()
    with tabs[3]: render_substitutions()
    with tabs[4]: render_grocery()
    with tabs[5]: render_planner()
    with tabs[6]: render_habits()
    with tabs[7]: render_settings(); render_ai()
    st.divider(); st.caption("DesiFit is an educational food-planning tool, not a medical device or substitute for advice from a registered dietitian or clinician.")

if __name__=="__main__": main()
