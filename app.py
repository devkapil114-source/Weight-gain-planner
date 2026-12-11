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
