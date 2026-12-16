import streamlit as st
import requests, json, math
from datetime import date

# ---------- PAGE CONFIG ----------
st.set_page_config(page_title="Pak Health & Meal Planner", page_icon="🥗", layout="wide", initial_sidebar_state="expanded")

# ---------- CSS - PREMIUM LOOK + BIG TABS ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700;800&display=swap');
* {font-family: 'Poppins', sans-serif !important;}
.stApp {background: linear-gradient(135deg, #e8f8f0 0%, #ffffff 50%, #e0f2ff 100%);}
div[data-testid="stTabs"] button {font-size: 20px !important; font-weight: 700 !important; padding: 16px 28px !important; border-radius: 16px !important; background: white !important; border: 2px solid #e0e0e0 !important; margin-right: 10px !important;}
div[data-testid="stTabs"] button[aria-selected="true"] {background: linear-gradient(90deg,#00b894,#00cec9) !important; color: white !important; border: none !important; transform: scale(1.05);}
.metric-card {background: white; padding: 20px; border-radius: 20px; box-shadow: 0 8px 25px rgba(0,0,0,0.08); text-align:center; border: 1px solid #f0f0f0;}
.big-btn button {font-size: 20px !important; padding: 14px !important; border-radius: 14px !important; font-weight: 700 !important;}
.food-card {background: white; padding: 12px; border-radius: 14px; border: 1px solid #eee;}
</style>
""", unsafe_allow_html=True)

# ---------- LOTTIE HELPER ----------
def load_lottie(url):
    try:
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            return r.json()
    except: pass
    return None

def show_lottie(url, h=200):
    try:
        from streamlit_lottie import st_lottie
        data = load_lottie(url)
        if data: st_lottie(data, height=h, key=url+h.__str__())
    except: st.write("✨")

# Lottie URLs for body
LOTTIE_BODY = {
    "Underweight": "https://lottie.host/5b3a0e2e-6d3e-4f2a-9c1a-123456789abc/skinny.json",
    "Normal": "https://assets2.lottiefiles.com/packages/lf20_5tkadocs.json",
    "Overweight": "https://assets9.lottiefiles.com/packages/lf20_1a8d3c.json",
    "Obese": "https://assets9.lottiefiles.com/packages/lf20_1a8d3c.json",
}
LOTTIE_WELCOME = "https://assets2.lottiefiles.com/packages/lf20_5tkadocs.json"
LOTTIE_FOOD = "https://assets1.lottiefiles.com/packages/lf20_8wREpI.json"
LOTTIE_PLAN = "https://assets5.lottiefiles.com/packages/lf20_5tkadocs.json"

# ---------- SESSION ----------
for k,v in [("profile",{}),("liked",[]),("disliked",[]),("habits",{}),("plan",""),("chat",[])]:
    if k not in st.session_state: st.session_state[k]=v

# ---------- AI ----------
def call_ai(prompt):
    gemini_key = st.secrets.get("GEMINI_API_KEY","") if hasattr(st,"secrets") else ""
    groq_key = st.secrets.get("GROQ_API_KEY","") if hasattr(st,"secrets") else ""
    # Gemini 2.0 Flash - Free & Updated
    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
            res = requests.post(url, json={"contents":[{"parts":[{"text":prompt}]}]}, timeout=30)
            if res.status_code==200:
                return res.json()["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as e: pass
    # Groq Fallback - llama-3.1-8b-instant
    if groq_key:
        try:
            res = requests.post("https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization":f"Bearer {groq_key}","Content-Type":"application/json"},
                json={"model":"llama-3.1-8b-instant","messages":[{"role":"user","content":prompt}]}, timeout=30)
            if res.status_code==200:
                return res.json()["choices"][0]["message"]["content"]
        except: pass
    return None

# ---------- HEADER ----------
col1, col2 = st.columns([1,3])
with col1: show_lottie(LOTTIE_WELCOME, 120)
with col2:
    st.markdown("# 🥗 Pak Health & Meal Planner")
    st.markdown("### BMI • Pakistani Food • AI Weekly Meal Plan • Habits • AI Assistant")
    st.markdown("**100% Pakistani Taste, Science Based Plan**")

# ---------- BIG TAB BUTTONS ----------
tab1, tab2, tab3, tab4, tab5 = st.tabs(["📏  BMI & GOAL  ", "🍛  MY FOODS  ", "📅  WEEKLY MEAL PLAN  ", "✅  HABITS & PROGRESS  ", "🤖  AI ASSISTANT  "])

# ---------- FOODS DATA - MANY FOODS ----------
PAK_FOODS = {
    "🍳 Breakfast": ["Paratha (Aloo/Plain)","Halwa Puri","Nihari","Paye","Chana Chaat","Anda Paratha","Anda Ghotala","Lassi (Sweet/Salted)","Chai (Doodh Patti)","Siri Paye","Kulcha Chole","Omelette + Toast","French Toast","Dahi + Paratha","Aloo ki Bhujia","Qeema + Paratha","Mango + Paratha","Kheer","Sheer Khurma"],
    "🍛 Lunch / Dinner - Desi": ["Chicken Biryani","Beef Biryani","Sindhi Biryani","Chicken Karahi","Mutton Karahi","Daal Chawal (Masoor/Moong)","Palak Paneer","Aloo Gobi","Bhindi Masala","Karela Gosht","Chicken Tikka","Seekh Kabab","Malai Boti","Haleem","Nihari","Aloo Gosht","Arvi Gosht","Kaddu Gosht","Mixed Sabzi","Daal Makhani","Chana Masala","Rajma","Sarson ka Saag + Makki Roti","Saag Gosht"],
    "🥙 BBQ / Fast Food": ["Chicken Tikka Boti","Zinger Burger","Chicken Shawarma","Beef Burger","Chicken Broast","Loaded Fries","Chicken Paratha Roll","Malai Boti Roll","Beef Chapli Kabab","Shami Kabab","Seekh Kabab Roll","Pizza (Chicken Tikka)","Pasta (White/Red Sauce)"],
    "🥟 Snacks / Street Food": ["Samosa","Pakora (Aloo/Palak)","Dahi Bhalla","Fruit Chaat","Gol Gappay","Chana Chaat","Bhel Puri","Dahi Baray","Aloo Tikki","Chicken Corn Soup","Corn Chaat","Papri Chaat","Jalebi + Doodh","Bun Kabab"],
    "🍞 Roti / Bread": ["Tawa Roti","Naan (Plain/Garlic)","Sheermal","Kulcha","Missi Roti","Makki Roti","Lachha Paratha","Puri"],
    "🍮 Desserts": ["Gulab Jamun","Kheer","Ras Malai","Jalebi","Falooda","Gajar ka Halwa","Suji ka Halwa","Custard","Shahi Tukray","Barfi","Rasgulla","Ice Cream (Mango/Kulfa)"],
    "🥤 Drinks": ["Rooh Afza + Doodh","Mango Lassi","Sugarcane Juice","Fresh Orange Juice","Mint Margarita","Kashmiri Chai","Kehwa","Cold Coffee","Banana Shake","Apple Shake"],
    "🥗 Healthy / Diet": ["Grilled Chicken Salad","Chana Salad","Fruit Salad","Boiled Eggs","Oats + Milk","Yogurt + Honey","Brown Rice + Daal","Steamed Vegetables","Green Tea"],
}

ALL_FOODS = []
for v in PAK_FOODS.values(): ALL_FOODS.extend(v)

# ========== TAB 1 - BMI & GOAL ==========
with tab1:
    st.markdown("## 📏 Step 1: Your Body & Your Goal")
    c1,c2,c3 = st.columns(3)
    with c1:
        age = st.number_input("Age", 10, 90, 22)
        gender = st.selectbox("Gender", ["Male","Female"])
        height = st.number_input("Height (cm)", 120, 220, 170)
    with c2:
        weight = st.number_input("Current Weight (kg)", 30, 180, 60)
        activity = st.selectbox("Activity Level", ["Sedentary (No Exercise)","Light (1-2 days)","Moderate (3-4 days)","Active (5-6 days)","Very Active (Daily)"])
    with c3:
        goal_type = st.selectbox("🎯 Your Goal?", ["Gain Weight","Lose Weight","Maintain Weight"])
        target_weight = st.number_input("Target Weight (kg) - Kitna karna hai?", 30, 180, 70)
        duration = st.number_input("⏳ In How Many Weeks? (Duration)", 2, 52, 8)

    if st.button("🔍 CALCULATE MY BMI & PLAN", use_container_width=True):
        h_m = height/100
        bmi = weight/(h_m*h_m)
        if bmi < 18.5: cat="Underweight"; color="#3498db"; msg="Your BMI is LOW. You need healthy weight gain with high-protein Pakistani food."
        elif bmi < 25: cat="Normal"; color="#00b894"; msg="Great! Your BMI is NORMAL. Maintain with balanced diet."
        elif bmi < 30: cat="Overweight"; color="#f39c12"; msg="Your BMI is HIGH. Slight calorie deficit + walk will help."
        else: cat="Obese"; color="#e74c3c"; msg="Your BMI is HIGH. Focus on portion control and daily activity."

        # BMR + Calories
        if gender=="Male": bmr = 10*weight + 6.25*height - 5*age + 5
        else: bmr = 10*weight + 6.25*height - 5*age - 161
        mult = {"Sedentary (No Exercise)":1.2,"Light (1-2 days)":1.375,"Moderate (3-4 days)":1.55,"Active (5-6 days)":1.725,"Very Active (Daily)":1.9}[activity]
        maintain_cal = int(bmr*mult)
        # Goal calories
        diff = target_weight - weight
        total_cal_change = diff * 7700  # 1kg = 7700 cal
        daily_adj = int(total_cal_change / (duration*7))
        if goal_type=="Gain Weight": daily_adj = abs(daily_adj) + 300
        if goal_type=="Lose Weight": daily_adj = -abs(daily_adj) - 200
        if goal_type=="Maintain Weight": daily_adj = 0
        goal_cal = maintain_cal + daily_adj

        st.session_state.profile = {"age":age,"gender":gender,"height":height,"weight":weight,"activity":activity,"bmi":round(bmi,1),"cat":cat,"goal":goal_type,"target":target_weight,"duration":duration,"cal":goal_cal,"maintain_cal":maintain_cal}

        # BODY ANIMATION SECTION
        st.markdown("---")
        st.markdown("### 🧍 Your Body - Current BMI Animation")
        a1,a2,a3 = st.columns([1,1,1])
        with a1:
            st.markdown(f"<div class='metric-card'><h1 style='color:{color}; font-size:60px;'>{bmi:.1f}</h1><h3>Your BMI</h3><h2 style='color:{color}'>{cat}</h2></div>", unsafe_allow_html=True)
            # Body visual using emoji size
            if cat=="Underweight": st.markdown("<div style='text-align:center; font-size:100px;'>🧍‍♂️</div><p style='text-align:center'>Slim Body - Need Gain</p>", unsafe_allow_html=True)
            elif cat=="Normal": st.markdown("<div style='text-align:center; font-size:110px;'>🧍</div><p style='text-align:center'>Fit Body - Perfect!</p>", unsafe_allow_html=True)
            elif cat=="Overweight": st.markdown("<div style='text-align:center; font-size:130px;'>🧍</div><p style='text-align:center'>Slightly Heavy</p>", unsafe_allow_html=True)
            else: st.markdown("<div style='text-align:center; font-size:150px;'>🧍</div><p style='text-align:center'>Heavy Body - Need Loss</p>", unsafe_allow_html=True)
            show_lottie(LOTTIE_BODY.get(cat, LOTTIE_WELCOME), 150)
        with a2:
            st.markdown(f"<div class='metric-card'><h3>🔥 Daily Calories</h3><h1>{goal_cal} kcal</h1><p>Maintain: {maintain_cal} kcal</p><p>Goal: {goal_type} {weight}kg → {target_weight}kg</p><p>In {duration} Weeks</p></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='metric-card'><h3>🎯 Per Week</h3><h2>{abs(diff)/duration:.2f} kg / week</h2><p>{'Surplus' if daily_adj>0 else 'Deficit' if daily_adj<0 else 'Maintain'}: {daily_adj} kcal/day</p></div>", unsafe_allow_html=True)
        with a3:
            st.markdown("### 📊 BMI Normal Range")
            st.markdown("**Underweight:** < 18.5 🔵\n**Normal:** 18.5 - 24.9 🟢\n**Overweight:** 25 - 29.9 🟡\n**Obese:** 30+ 🔴")
            st.progress(min(bmi/40,1.0))
            st.info(msg)
            st.success(f"**Your Plan:** {goal_type} - {goal_cal} calories daily for {duration} weeks to reach {target_weight}kg")

# ========== TAB 2 - FOODS ==========
with tab2:
    st.markdown("## 🍛 Step 2: Tumhe Kya Pasand Hai?")
    show_lottie(LOTTIE_FOOD, 120)
    for group, foods in PAK_FOODS.items():
        with st.expander(f"{group} - {len(foods)} foods", expanded=False):
            st.multiselect(f"Select from {group}", foods, key=f"like_{group}", default=[])
            # collect
    # Liked / Disliked
    colA, colB = st.columns(2)
    with colA:
        st.markdown("### ❤️ Foods I LOVE")
        liked = st.multiselect("Jo khana pasand karte ho (sab select karo)", ALL_FOODS, key="liked_main")
    with colB:
        st.markdown("### 🚫 Foods I DO NOT EAT")
        disliked = st.multiselect("Jo nahi khate / Allergy hai", ALL_FOODS, key="disliked_main")
    custom = st.text_input("➕ Apna custom food likho (comma se alag): e.g. Mutton Biryani, Aloo Paratha")
    if st.button("💾 SAVE MY FOOD CHOICES", use_container_width=True):
        st.session_state.liked = liked + ([x.strip() for x in custom.split(",")] if custom else [])
        st.session_state.disliked = disliked
        st.success(f"Saved! ❤️ Liked: {len(st.session_state.liked)} foods | 🚫 Disliked: {len(disliked)} foods")
        st.balloons()

# ========== TAB 3 - MEAL PLAN ==========
with tab3:
    st.markdown("## 📅 Step 3: AI Weekly Meal Plan")
    p = st.session_state.profile
    if not p:
        st.warning("⚠️ Pehle Tab 1 me BMI & Goal calculate karo, phir yahan aao.")
    else:
        st.info(f"👤 {p['gender']} | Age {p['age']} | BMI {p['bmi']} ({p['cat']}) | Goal: {p['goal']} {p['weight']}kg → {p['target']}kg in {p['duration']} weeks | Calories: {p['cal']} kcal/day | Liked: {', '.join(st.session_state.liked[:5])}...")
        if st.button("✨ GENERATE MY 7-DAY PAKISTANI MEAL PLAN", use_container_width=True):
            with st.spinner("AI tumhara plan bana raha hai... 🍛"):
                show_lottie(LOTTIE_PLAN, 120)
                prompt = f"""
                You are a Pakistani nutrition expert. Create a 7-day weekly meal plan.
                User: Age {p['age']}, Gender {p['gender']}, Weight {p['weight']}kg, BMI {p['bmi']} ({p['cat']}), Activity {p['activity']}
                Goal: {p['goal']} from {p['weight']}kg to {p['target']}kg in {p['duration']} weeks.
                Daily Target Calories: {p['cal']} kcal. Must be realistic for Pakistan.
                Liked Foods: {st.session_state.liked}
                Disliked / Do NOT Use: {st.session_state.disliked}
                Rules: Use ONLY Pakistani foods. Each day: Breakfast, Lunch, Snack, Dinner. Give dish name, portion, calories, protein.
                Format in clear tables with Monday to Sunday. Use Urdu dish names where needed. Keep budget friendly.
                """
                ai = call_ai(prompt)
                if ai:
                    st.session_state.plan = ai
                    st.markdown(ai)
                else:
                    st.session_state.plan = f"**Offline Template Plan - {p['cal']} kcal/day - Goal {p['goal']}**\n\n**Monday:** Breakfast: Paratha + Anda + Chai ({p['cal']//4} kcal) | Lunch: Daal Chawal + Salad | Snack: Fruit Chaat | Dinner: Chicken Karahi + Roti\n**Tuesday:** Breakfast: Halwa Puri | Lunch: Biryani | Snack: Samosa + Chai | Dinner: Palak Paneer + Roti\n**Wednesday:** Breakfast: Oats + Banana | Lunch: Aloo Gobi + Roti | Snack: Dahi Bhalla | Dinner: Seekh Kabab + Salad\n**Thursday:** Breakfast: Chana Chaat | Lunch: Karahi + Naan | Snack: Pakora | Dinner: Daal + Chawal\n**Friday:** Breakfast: Nihari + Naan | Lunch: Biryani | Snack: Fruit Salad | Dinner: Chicken Tikka + Roti\n**Saturday:** Breakfast: Paratha + Lassi | Lunch: Haleem | Snack: Gol Gappay | Dinner: Mixed Sabzi + Roti\n**Sunday:** Breakfast: Halwa Puri | Lunch: Chicken Karahi + Rice | Snack: Kheer | Dinner: Daal Makhani + Roti\n\n*Note: AI offline hai, is liye template dikhaya hai. API key check karo.*"
                    st.markdown(st.session_state.plan)
            st.success("Plan Ready! 🎉")
        if st.session_state.plan:
            st.download_button("⬇️ Download Meal Plan", st.session_state.plan, file_name="meal_plan.txt")

# ========== TAB 4 - HABITS ==========
with tab4:
    st.markdown("## ✅ Daily Habits & Progress")
    habits = ["💧 8 Glasses Pani Piya","🍽️ 3 Time Ka Khana Time Pe Khaya","🚶 30 Min Walk / Exercise Ki","🚫 Junk Food Nahi Khaya","🥦 Sabzi / Fruit Khaya","😴 7-8 Ghante Soya","📱 Meal Plan Follow Kiya"]
    done=0
    for h in habits:
        if st.checkbox(h, key=h): done+=1
    prog = done/len(habits)
    st.progress(prog)
    st.markdown(f"### Progress: {int(prog*100)}% - {done}/{len(habits)} habits done")
    if prog==1: st.balloons(); st.success("🏆 Perfect Day! Tum ne sab kar liya!")
    elif prog>=0.5: st.info("👍 Good going! Thora aur kar lo.")
    else: st.warning("💪 Start karo, chota step bhi bara hai.")
    st.markdown("### 📈 Weekly Streak")
    st.bar_chart({"Mon":[3,5],"Tue":[4,6],"Wed":[5,7],"Thu":[2,4],"Fri":[6,7],"Sat":[5,6],"Sun":[4,5]})

# ========== TAB 5 - AI ASSISTANT ==========
with tab5:
    st.markdown("## 🤖 AI Health Assistant")
    st.info("Sirf Health, Diet, BMI, Pakistani Food se related sawal pucho.")
    for m in st.session_state.chat:
        with st.chat_message(m["role"]): st.markdown(m["content"])
    q = st.chat_input("e.g. Biryani me kitni calories hoti hain?")
    if q:
        st.session_state.chat.append({"role":"user","content":q})
        with st.chat_message("user"): st.markdown(q)
        with st.chat_message("assistant"):
            ans = call_ai(f"You are a Pakistani health assistant. User profile: {st.session_state.profile}. Liked foods: {st.session_state.liked}. Answer in simple English/Urdu mix. Question: {q}. Only health related. Add disclaimer if needed.")
            if not ans: ans = "AI abhi offline hai. API key check karo. General tip: Paani zyada piyo, walk karo, aur Pakistani ghar ka khana junk food se behtar hai."
            st.markdown(ans)
            st.session_state.chat.append({"role":"assistant","content":ans})

st.markdown("---")
st.markdown("<p style='text-align:center; color:grey;'>⚠️ This is general information, not medical advice. Consult a doctor for serious issues. | Made with ❤️ for Pakistan</p>", unsafe_allow_html=True)
