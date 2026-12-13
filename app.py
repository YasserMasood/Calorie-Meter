"""Desi Calorie Tracker - Streamlit + Groq (free tier).

Run locally:  streamlit run app.py
"""

import json
import os
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

# ----------------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------------
DATA_FILE = Path(__file__).with_name("data.json")
PKT = timezone(timedelta(hours=5))  # Pakistan time (cloud servers run in UTC)
DEFAULT_MODEL = "llama-3.3-70b-versatile"  # free Groq model; override with GROQ_MODEL secret

MEALS = ["Breakfast", "Lunch", "Dinner", "Snacks"]
ICONS = {"Breakfast": "🌅", "Lunch": "☀️", "Dinner": "🌙", "Snacks": "🍎"}

ACTIVITY = {
    "Sedentary (little or no exercise)": 1.2,
    "Lightly active (exercise 1-3 days/week)": 1.375,
    "Moderately active (exercise 3-5 days/week)": 1.55,
    "Very active (hard exercise 6-7 days/week)": 1.725,
}
GOALS = ["Maintain weight", "Gradual loss", "Gradual gain"]
MIN_KCAL = {"Male": 1500, "Female": 1200}  # never plan below these
LOSS_KCAL, LOSS_MAX_PCT, GAIN_KCAL = 500, 0.20, 300

BLOCKED_MSG = (
    "To keep you safe, this app does not set calorie targets for people under 18, "
    "or during pregnancy or breastfeeding. Your body's needs are different and "
    "change over time. Please speak with a registered dietitian or your doctor - "
    "they can give you a plan that is right for you. 💚"
)

# name, household portion, grams, kcal, protein g, carbs g, fat g (per portion, approximate)
FOODS = [
    ("Roti (chapati)", "1 medium", 40, 120, 3.6, 22, 2),
    ("Phulka", "1 small", 30, 90, 3, 18, 0.8),
    ("Naan", "1 medium", 90, 260, 8, 45, 5),
    ("Paratha (plain)", "1 medium", 80, 260, 5, 33, 12),
    ("Aloo paratha", "1 medium", 130, 320, 6, 42, 14),
    ("Puri", "1 piece", 40, 150, 2.5, 17, 8),
    ("Bread slice (white)", "1 slice", 30, 80, 2.5, 15, 1),
    ("Rusk", "1 piece", 10, 40, 1, 7, 1),
    ("Chawal (boiled rice)", "1 cup", 160, 205, 4, 45, 0.4),
    ("Chicken pulao", "1 cup", 180, 300, 12, 40, 10),
    ("Chicken biryani", "1 plate", 350, 550, 24, 70, 19),
    ("Khichdi", "1 bowl", 250, 300, 10, 48, 7),
    ("Daal chana", "1 katori", 150, 200, 10, 25, 7),
    ("Daal masoor", "1 katori", 150, 170, 9, 22, 5),
    ("Daal mash", "1 katori", 150, 200, 11, 22, 7),
    ("Daal moong", "1 katori", 150, 160, 9, 21, 4.5),
    ("Chana masala (chole)", "1 katori", 150, 230, 10, 30, 8),
    ("Aloo gobi", "1 katori", 150, 150, 3, 17, 8),
    ("Aloo salan (potato curry)", "1 katori", 150, 160, 3, 20, 8),
    ("Bhindi (okra)", "1 katori", 150, 130, 3, 11, 9),
    ("Saag (sarson / palak)", "1 katori", 150, 170, 6, 10, 12),
    ("Mixed vegetables", "1 katori", 150, 120, 3, 12, 7),
    ("Salad (kheera, tamatar, pyaz)", "1 plate", 100, 25, 1, 5, 0.2),
    ("Chicken salan (curry)", "1 katori", 150, 250, 20, 6, 16),
    ("Chicken karahi", "1 katori", 150, 280, 22, 5, 19),
    ("Chicken tikka", "1 piece", 100, 165, 24, 3, 6),
    ("Mutton salan", "1 katori", 150, 320, 21, 5, 24),
    ("Beef salan", "1 katori", 150, 300, 22, 5, 21),
    ("Nihari", "1 bowl", 250, 450, 28, 8, 34),
    ("Haleem", "1 bowl", 250, 340, 20, 30, 15),
    ("Seekh kebab", "1 piece", 50, 110, 8, 2, 8),
    ("Chapli kebab", "1 piece", 90, 220, 13, 6, 16),
    ("Fried fish", "1 piece", 100, 220, 20, 6, 13),
    ("Egg (boiled)", "1 egg", 50, 75, 6, 0.5, 5),
    ("Egg (fried)", "1 egg", 50, 95, 6, 0.5, 7),
    ("Omelette (2 eggs)", "1 omelette", 110, 190, 12, 2, 15),
    ("Samosa (aloo)", "1 piece", 70, 180, 3, 20, 10),
    ("Pakora", "4 pieces", 80, 230, 6, 20, 14),
    ("Chana chaat", "1 plate", 150, 220, 9, 33, 5),
    ("Biscuits (tea)", "2 biscuits", 20, 90, 1.2, 14, 3.5),
    ("Halwa (suji)", "1 katori", 100, 300, 3, 42, 13),
    ("Kheer", "1 katori", 150, 240, 6, 36, 8),
    ("Gulab jamun", "1 piece", 40, 150, 2, 22, 6),
    ("Jalebi", "1 piece", 40, 130, 1, 25, 3),
    ("Almonds", "10 pieces", 12, 70, 2.5, 2.5, 6),
    ("Dahi (yogurt)", "1 katori", 100, 60, 3.5, 4.5, 3),
    ("Raita", "1 katori", 100, 55, 3, 5, 2.5),
    ("Doodh (milk)", "1 glass", 240, 150, 8, 12, 8),
    ("Chai (milk and sugar)", "1 cup", 150, 70, 2, 10, 2.5),
    ("Chai (milk, no sugar)", "1 cup", 150, 40, 2, 3, 2),
    ("Lassi (sweet)", "1 glass", 250, 200, 7, 32, 5),
    ("Lassi (salty)", "1 glass", 250, 100, 6, 9, 4),
    ("Cold drink", "1 can", 330, 140, 0, 35, 0),
    ("Apple", "1 medium", 180, 95, 0.5, 25, 0.3),
    ("Banana", "1 medium", 120, 105, 1.3, 27, 0.4),
    ("Mango", "1 cup sliced", 165, 100, 1.4, 25, 0.6),
    ("Orange (malta)", "1 medium", 130, 62, 1.2, 15, 0.2),
    ("Dates (khajoor)", "3 pieces", 24, 66, 0.6, 18, 0),
    ("Oats with milk", "1 bowl", 250, 220, 9, 30, 7),
]
BASE_FOODS = [
    dict(name=n, portion=p, grams=g, kcal=k, protein=pr, carbs=c, fat=f, custom=False)
    for n, p, g, k, pr, c, f in FOODS
]

CF_DEFAULTS = dict(cf_name="", cf_portion="1 serving", cf_grams=100.0, cf_kcal=0.0,
                   cf_protein=0.0, cf_carbs=0.0, cf_fat=0.0)


# ----------------------------------------------------------------------------
# Storage (JSON file next to app.py)
# ----------------------------------------------------------------------------
def load_data():
    data = {}
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            data = {}
    data.setdefault("profile", {})
    data.setdefault("log", [])
    data.setdefault("custom_foods", [])
    return data


def save_data():
    tmp = DATA_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st.session_state.data, indent=2), encoding="utf-8")
    tmp.replace(DATA_FILE)


def data():
    return st.session_state.data


def today():
    return datetime.now(PKT).date()


# ----------------------------------------------------------------------------
# Calculations
# ----------------------------------------------------------------------------
def calc_target(p):
    """Mifflin-St Jeor x activity factor, adjusted for goal, never below a safe minimum."""
    if p.get("age", 0) < 18:
        return {"blocked": True}
    if p.get("pregnant"):
        return {"blocked": True}

    w, h, a = p["weight_kg"], p["height_cm"], p["age"]
    s = 5 if p["sex"] == "Male" else -161
    bmr = 10 * w + 6.25 * h - 5 * a + s
    factor = ACTIVITY[p["activity"]]
    tdee = bmr * factor

    if p["goal"] == "Gradual loss":
        adjust = -min(LOSS_KCAL, LOSS_MAX_PCT * tdee)
    elif p["goal"] == "Gradual gain":
        adjust = GAIN_KCAL
    else:
        adjust = 0

    wanted = tdee + adjust
    floor = MIN_KCAL[p["sex"]]
    return dict(blocked=False, bmr=bmr, factor=factor, tdee=tdee, adjust=adjust,
                wanted=wanted, floor=floor, raised=wanted < floor,
                target=round(max(wanted, floor)), sign_const=s)


def all_foods():
    foods = {f["name"]: f for f in BASE_FOODS}
    for f in data()["custom_foods"]:
        foods[f["name"]] = {**f, "custom": True}
    return foods


def day_totals(iso):
    t = dict(kcal=0.0, protein=0.0, carbs=0.0, fat=0.0)
    for e in data()["log"]:
        if e["date"] == iso:
            for k in t:
                t[k] += e[k] * e["servings"]
    return t


# ----------------------------------------------------------------------------
# Groq (free model) - used for food estimates and friendly daily tips
# ----------------------------------------------------------------------------
def get_secret(name, default=None):
    try:
        return st.secrets[name]
    except Exception:
        return os.getenv(name, default)


def ask_groq(system, user, json_mode=False):
    key = get_secret("GROQ_API_KEY")
    if not key:
        raise RuntimeError("AI is not set up yet. Add GROQ_API_KEY in the app secrets.")
    from groq import Groq

    kwargs = dict(
        model=get_secret("GROQ_MODEL", DEFAULT_MODEL),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0.3,
        max_tokens=400,
    )
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    reply = Groq(api_key=key).chat.completions.create(**kwargs)
    return reply.choices[0].message.content.strip()


def estimate_food(description):
    system = (
        "You are a nutrition assistant for Pakistani home-style food. Estimate the nutrition of "
        "ONE household portion of the food described. Reply with JSON only, using exactly these "
        'keys: "name" (string), "portion" (string), "grams" (number), "calories" (number), '
        '"protein" (number), "carbs" (number), "fat" (number). Protein, carbs and fat are grams.'
    )
    raw = ask_groq(system, description, json_mode=True)
    d = json.loads(raw)
    out = dict(
        name=str(d["name"])[:60],
        portion=str(d["portion"])[:40],
        grams=float(d["grams"]),
        kcal=float(d["calories"]),
        protein=float(d["protein"]),
        carbs=float(d["carbs"]),
        fat=float(d["fat"]),
    )
    if not (0 < out["kcal"] <= 3000 and 0 < out["grams"] <= 2000):
        raise ValueError("The estimate looked unrealistic.")
    return out


def friendly_tip(target, totals, foods_eaten):
    system = (
        "You are a warm, encouraging food-tracking buddy for adults who eat Pakistani food. "
        "Write 2 to 3 short sentences about today's food. Be kind and practical. Never shame, "
        "never use words like bad, cheat, guilty, or failure. Do not give medical advice. "
        "Never suggest skipping meals or eating less than the target. If protein looks low, "
        "suggest one easy desi idea (daal, dahi, egg, chicken, chana). Plain text only."
    )
    user = (
        f"Daily target: {target} kcal. Eaten so far: {round(totals['kcal'])} kcal, "
        f"protein {round(totals['protein'])} g, carbs {round(totals['carbs'])} g, "
        f"fat {round(totals['fat'])} g. Foods: {', '.join(foods_eaten)}."
    )
    return ask_groq(system, user)


# ----------------------------------------------------------------------------
# Look and feel (works in light and dark mode)
# ----------------------------------------------------------------------------
def inject_css():
    st.markdown(
        """
        <style>
        .stButton > button, .stDownloadButton > button {
            width: 100%; min-height: 3.2rem; font-size: 1.05rem; font-weight: 600;
            border-radius: 14px;
        }
        button[data-testid="stBaseButton-primary"], button[kind="primary"] {
            background-color: #2e9e6b; border-color: #2e9e6b; color: #fff;
        }
        div[data-baseweb="select"] > div, .stNumberInput input, .stTextInput input {
            min-height: 3rem; font-size: 1.05rem;
        }
        [data-testid="stMetricValue"] { font-size: 1.9rem; }
        .block-container { max-width: 760px; padding-top: 2rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ----------------------------------------------------------------------------
# Profile tab
# ----------------------------------------------------------------------------
def show_calculation(p, t):
    st.subheader("How your daily target is worked out")
    if t["blocked"]:
        st.warning(BLOCKED_MSG)
        return
    st.markdown(
        f"""
**1. Resting energy (Mifflin-St Jeor)**
`BMR = 10 × {p['weight_kg']:g} kg + 6.25 × {p['height_cm']:g} cm − 5 × {p['age']} {'+ 5' if p['sex'] == 'Male' else '− 161'}`
= **{t['bmr']:,.0f} kcal**

**2. Add your activity** (× {t['factor']})
`{t['bmr']:,.0f} × {t['factor']}` = **{t['tdee']:,.0f} kcal** to maintain your weight

**3. Adjust for your goal** ({p['goal']})
`{t['tdee']:,.0f} {'+' if t['adjust'] >= 0 else '−'} {abs(t['adjust']):,.0f}` = **{t['wanted']:,.0f} kcal**
"""
    )
    if t["raised"]:
        st.info(
            f"That is below the safe minimum of {t['floor']:,} kcal/day, so your target is set to "
            f"{t['floor']:,} kcal. Eating less than this is not recommended without a dietitian."
        )
    st.success(f"Your daily target: **{t['target']:,} kcal**")


def profile_tab():
    p = data()["profile"]
    st.subheader("Your profile")

    c1, c2 = st.columns(2)
    age = c1.number_input("Age (years)", 10, 100, int(p.get("age", 30)))
    sex = c2.radio("Sex (used in the formula)", ["Male", "Female"], horizontal=True,
                   index=0 if p.get("sex", "Male") == "Male" else 1)

    saved_h = min(max(float(p.get("height_cm", 165.0)), 120.0), 230.0)
    unit = st.radio("Height unit", ["cm", "ft / in"], horizontal=True)
    if unit == "cm":
        height = st.number_input("Height (cm)", 120.0, 230.0, saved_h, step=1.0)
    else:
        total_in = saved_h / 2.54
        f1, f2 = st.columns(2)
        ft = f1.number_input("Feet", 3, 7, min(max(int(total_in // 12), 3), 7))
        inch = f2.number_input("Inches", 0, 11, min(int(round(total_in % 12)), 11))
        height = round((ft * 12 + inch) * 2.54, 1)
        st.caption(f"= {height:g} cm")

    weight = st.number_input("Weight (kg)", 30.0, 250.0, float(p.get("weight_kg", 65.0)), step=0.5)
    activity = st.selectbox("Activity level", list(ACTIVITY),
                            index=list(ACTIVITY).index(p.get("activity", list(ACTIVITY)[0])))
    goal = st.selectbox("Goal", GOALS, index=GOALS.index(p.get("goal", GOALS[0])))
    pregnant = False
    if sex == "Female":
        pregnant = st.checkbox("I am pregnant or breastfeeding", value=bool(p.get("pregnant", False)))

    if st.button("💾 Save profile", type="primary"):
        data()["profile"] = dict(age=int(age), sex=sex, height_cm=float(height), weight_kg=float(weight),
                                 activity=activity, goal=goal, pregnant=pregnant)
        save_data()
        st.session_state.flash = "Profile saved ✓"
        st.rerun()

    if p:
        st.divider()
        show_calculation(p, calc_target(p))

    with st.expander("💾 Backup and restore your data"):
        st.caption("Keep a backup file so you never lose your log, even if the app restarts.")
        st.download_button("⬇️ Download backup", json.dumps(data(), indent=2),
                           file_name="calorie-tracker-backup.json", mime="application/json")
        up = st.file_uploader("Restore from a backup file", type="json")
        if up is not None and st.button("♻️ Restore this backup"):
            try:
                new = json.load(up)
                if not (isinstance(new, dict) and isinstance(new.get("profile", {}), dict)
                        and isinstance(new.get("log", []), list)
                        and isinstance(new.get("custom_foods", []), list)):
                    raise ValueError
                new.setdefault("profile", {}); new.setdefault("log", []); new.setdefault("custom_foods", [])
                st.session_state.data = new
                save_data()
                st.session_state.flash = "Backup restored ✓"
                st.rerun()
            except Exception:
                st.error("That file is not a valid backup. Please choose a file you downloaded from this app.")


# ----------------------------------------------------------------------------
# Today (dashboard) tab
# ----------------------------------------------------------------------------
def today_tab(t):
    day = st.session_state.day
    iso = day.isoformat()
    tot = day_totals(iso)
    target = t["target"]
    eaten = round(tot["kcal"])
    left = target - eaten

    c1, c2, c3 = st.columns(3)
    with c1.container(border=True):
        st.metric("Target", f"{target:,}")
    with c2.container(border=True):
        st.metric("Eaten", f"{eaten:,}")
    with c3.container(border=True):
        st.metric("Remaining", f"{max(left, 0):,}")
    st.progress(min(eaten / target, 1.0) if target else 0.0)
    if left < 0:
        st.info(f"You are {abs(left):,} kcal above today's target - that is completely okay. "
                "One day does not define your progress. 💚")
    elif eaten == 0:
        st.caption("Nothing logged yet. Add your first meal in the **Log food** tab.")

    st.subheader("Macros")
    kcal_from = dict(protein=tot["protein"] * 4, carbs=tot["carbs"] * 4, fat=tot["fat"] * 9)
    total_from = sum(kcal_from.values())
    m1, m2, m3 = st.columns(3)
    for col, key, label in ((m1, "protein", "Protein"), (m2, "carbs", "Carbs"), (m3, "fat", "Fat")):
        with col.container(border=True):
            st.metric(label, f"{tot[key]:.0f} g")
            pct = round(100 * kcal_from[key] / total_from) if total_from else 0
            st.caption(f"{pct}% of calories")

    st.subheader("Last 7 days")
    rows = []
    for i in range(6, -1, -1):
        d = day - timedelta(days=i)
        rows.append({"Date": pd.Timestamp(d), "Calories eaten": round(day_totals(d.isoformat())["kcal"])})
    st.bar_chart(pd.DataFrame(rows).set_index("Date"))
    st.caption(f"Daily target: {target:,} kcal")

    st.subheader("Friendly tip")
    entries = [e["food"] for e in data()["log"] if e["date"] == iso]
    if st.button("✨ Get a tip for this day"):
        if not entries:
            st.info("Log a few foods first, then I can give you a tip.")
        else:
            try:
                with st.spinner("Thinking..."):
                    st.session_state[f"tip_{iso}"] = friendly_tip(target, tot, sorted(set(entries)))
            except Exception as err:
                st.error(f"Could not get a tip right now. {err}")
    if f"tip_{iso}" in st.session_state:
        st.success(st.session_state[f"tip_{iso}"])


# ----------------------------------------------------------------------------
# Log food tab
# ----------------------------------------------------------------------------
def log_tab():
    iso = st.session_state.day.isoformat()
    foods = all_foods()

    st.subheader("Add food")
    meal = st.radio("Meal", MEALS, horizontal=True, format_func=lambda m: f"{ICONS[m]} {m}")
    name = st.selectbox("Food (type to search)", list(foods),
                        format_func=lambda n: f"{n} - {foods[n]['portion']}")
    servings = st.number_input("How many portions?", 0.25, 20.0, 1.0, step=0.25)
    f = foods[name]
    st.caption(f"{round(f['kcal'] * servings)} kcal · protein {f['protein'] * servings:.0f} g · "
               f"carbs {f['carbs'] * servings:.0f} g · fat {f['fat'] * servings:.0f} g")

    if st.button("➕ Add to log", type="primary"):
        data()["log"].append(dict(
            id=uuid.uuid4().hex[:10], date=iso, meal=meal, food=name, servings=float(servings),
            kcal=f["kcal"], protein=f["protein"], carbs=f["carbs"], fat=f["fat"]))
        save_data()
        st.toast(f"Added {name} ✓")

    st.divider()
    st.subheader(f"Food log - {st.session_state.day:%d %b %Y}")
    entries = [e for e in data()["log"] if e["date"] == iso]
    if not entries:
        st.info("Nothing logged for this day yet. Add your first food above 🌱")
        return

    for m in MEALS:
        items = [e for e in entries if e["meal"] == m]
        if not items:
            continue
        st.markdown(f"#### {ICONS[m]} {m} - {round(sum(e['kcal'] * e['servings'] for e in items))} kcal")
        for e in items:
            with st.expander(f"{e['food']} × {e['servings']:g} - {round(e['kcal'] * e['servings'])} kcal"):
                a, b = st.columns(2)
                new_s = a.number_input("Portions", 0.25, 20.0, float(e["servings"]), step=0.25, key=f"s_{e['id']}")
                new_m = b.selectbox("Meal", MEALS, index=MEALS.index(e["meal"]), key=f"m_{e['id']}")
                s1, s2 = st.columns(2)
                if s1.button("💾 Save changes", key=f"save_{e['id']}"):
                    e["servings"], e["meal"] = float(new_s), new_m
                    save_data()
                    st.rerun()
                if s2.button("🗑️ Delete", key=f"del_{e['id']}"):
                    data()["log"] = [x for x in data()["log"] if x["id"] != e["id"]]
                    save_data()
                    st.rerun()


# ----------------------------------------------------------------------------
# Foods tab
# ----------------------------------------------------------------------------
def ai_fill():
    desc = st.session_state.get("ai_desc", "").strip()
    if not desc:
        st.session_state.food_msg = ("warning", "Describe the food first, for example: 1 plate chicken pulao.")
        return
    try:
        r = estimate_food(desc)
    except Exception as err:
        st.session_state.food_msg = ("error", f"Could not estimate that food. {err}")
        return
    st.session_state.update(cf_name=r["name"], cf_portion=r["portion"], cf_grams=r["grams"],
                            cf_kcal=r["kcal"], cf_protein=r["protein"], cf_carbs=r["carbs"], cf_fat=r["fat"])
    st.session_state.food_msg = ("info", "AI estimate filled in below. Estimates can be off - please check before saving.")


def save_custom_food():
    s = st.session_state
    name = s.cf_name.strip()
    if not name or s.cf_kcal <= 0:
        s.food_msg = ("error", "Please enter a food name and calories above 0.")
        return
    if name.lower() in {n.lower() for n in all_foods()}:
        s.food_msg = ("error", "A food with this name already exists. Try a different name.")
        return
    data()["custom_foods"].append(dict(name=name, portion=s.cf_portion.strip() or "1 serving",
                                       grams=s.cf_grams, kcal=s.cf_kcal, protein=s.cf_protein,
                                       carbs=s.cf_carbs, fat=s.cf_fat))
    save_data()
    s.update(CF_DEFAULTS)
    s.food_msg = ("success", f"{name} added to your foods ✓")


def foods_tab():
    st.subheader("Food database")
    q = st.text_input("Search foods", placeholder="e.g. daal, roti, biryani")
    rows = [
        {"Food": f["name"] + (" ⭐" if f["custom"] else ""), "Portion": f["portion"], "Grams": f["grams"],
         "kcal": f["kcal"], "Protein g": f["protein"], "Carbs g": f["carbs"], "Fat g": f["fat"]}
        for f in all_foods().values() if q.lower() in f["name"].lower()
    ]
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.caption("Values are typical estimates per household portion. ⭐ = your own foods.")

    st.divider()
    st.subheader("Add your own food")
    for k, v in CF_DEFAULTS.items():
        st.session_state.setdefault(k, v)
    msg = st.session_state.pop("food_msg", None)
    if msg:
        getattr(st, msg[0])(msg[1])

    st.text_input("✨ Describe it and let AI estimate (optional)", key="ai_desc",
                  placeholder="e.g. 1 plate chicken pulao with raita")
    st.button("✨ Estimate with AI", on_click=ai_fill)

    st.text_input("Food name", key="cf_name")
    a, b = st.columns(2)
    a.text_input("Portion (e.g. 1 katori)", key="cf_portion")
    b.number_input("Grams per portion", min_value=0.0, step=5.0, key="cf_grams")
    c, d, e, f = st.columns(4)
    c.number_input("kcal", min_value=0.0, step=5.0, key="cf_kcal")
    d.number_input("Protein g", min_value=0.0, step=0.5, key="cf_protein")
    e.number_input("Carbs g", min_value=0.0, step=0.5, key="cf_carbs")
    f.number_input("Fat g", min_value=0.0, step=0.5, key="cf_fat")
    st.button("💾 Save food", type="primary", on_click=save_custom_food)

    custom = [f["name"] for f in data()["custom_foods"]]
    if custom:
        st.divider()
        st.subheader("Remove one of your foods")
        gone = st.selectbox("Your foods", custom)
        if st.button("🗑️ Delete this food"):
            data()["custom_foods"] = [x for x in data()["custom_foods"] if x["name"] != gone]
            save_data()
            st.rerun()
        st.caption("Past log entries keep their numbers, so your history stays correct.")


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    st.set_page_config(page_title="Desi Calorie Tracker", page_icon="🥗")
    inject_css()
    if "data" not in st.session_state:
        st.session_state.data = load_data()

    st.title("🥗 Desi Calorie Tracker")
    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash)

    p = data()["profile"]
    if not p:
        st.info("Welcome! Fill in your profile to get your daily calorie target.")
        profile_tab()
        return

    t = calc_target(p)
    if t["blocked"]:
        st.warning(BLOCKED_MSG)
        profile_tab()
        return

    st.date_input("📅 Date", value=today(), max_value=today(), key="day")
    tab_today, tab_log, tab_foods, tab_profile = st.tabs(["🏠 Today", "➕ Log food", "🍛 Foods", "👤 Profile"])
    with tab_today:
        today_tab(t)
    with tab_log:
        log_tab()
    with tab_foods:
        foods_tab()
    with tab_profile:
        profile_tab()

    st.caption("For general guidance only - not medical advice. Please see a doctor or dietitian for personal health needs.")


main()
