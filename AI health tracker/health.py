import streamlit as st
import datetime
import matplotlib.pyplot as plt
import pandas as pd
import json
import os
from mistralai import Mistral  # ✅ old client import works for older versions

# ==========================
# CONFIGURATION
# ==========================
st.set_page_config(page_title="AI Health Tracker", layout="wide")

MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")
mistral_ready = False

if MISTRAL_API_KEY:
    try:
        client = Mistral(api_key=MISTRAL_API_KEY)
        mistral_ready = True
        st.sidebar.success("✅ Mistral AI connected successfully!")
    except Exception as e:
        st.sidebar.warning(f"⚠ Could not connect to Mistral: {e}")
else:
    st.sidebar.warning("⚠ MISTRAL_API_KEY not set. AI suggestions will be disabled.")

CSV_FILE = "health_log.csv"
today = datetime.date.today()

st.title("💧 AI Health Tracker & Chat Assistant")
st.write("Track your health, get rule-based tips, and chat with an AI wellness assistant.")

# ==========================
# LOAD PREVIOUS DATA
# ==========================
if os.path.exists(CSV_FILE):
    df_logs = pd.read_csv(CSV_FILE)
    df_logs["date"] = pd.to_datetime(df_logs["date"])
    today_entry = df_logs[df_logs["date"] == pd.to_datetime(today)]
    if not today_entry.empty:
        default = today_entry.iloc[0]
        default_water = float(default["water"])
        default_sleep = float(default["sleep"])
        default_food = default["food"]
        default_exercise = default["exercise"]
        default_symptoms = default["symptoms"]
        default_mood = default["mood"]
    else:
        default_water = default_sleep = 0.0
        default_food = default_exercise = default_symptoms = ""
        default_mood = "🙂 Okay"
else:
    default_water = default_sleep = 0.0
    default_food = default_exercise = default_symptoms = ""
    default_mood = "🙂 Okay"

# ==========================
# SIDEBAR INPUTS
# ==========================
st.sidebar.header("📋 Daily Health Inputs")
water = st.sidebar.number_input("💧 Water (liters)", 0.0, 10.0, step=0.1, value=default_water)
sleep = st.sidebar.number_input("😴 Sleep (hours)", 0.0, 24.0, step=0.5, value=default_sleep)
food = st.sidebar.text_area("🍎 Food Intake", default_food)
exercise = st.sidebar.text_area("🏃 Exercise", default_exercise)
symptoms = st.sidebar.text_area("🤒 Symptoms", default_symptoms)
mood_options = ["😄 Happy", "🙂 Okay", "😐 Neutral", "😔 Tired", "😣 Stressed"]
mood = st.sidebar.selectbox("Mood", mood_options, index=mood_options.index(default_mood))

# ==========================
# RULE-BASED SUGGESTIONS
# ==========================
def rule_based_suggestions(water, sleep, exercise, symptoms, mood):
    tips = []
    if water < 1.5:
        tips.append("💧 Drink more water today.")
    elif water > 2.5:
        tips.append("💧 Well hydrated!")
    else:
        tips.append("💧 Water intake is balanced.")

    if sleep < 6:
        tips.append("🛌 Try to sleep at least 7 hours tonight.")
    elif sleep > 9:
        tips.append("🛌 You might be oversleeping — keep it balanced.")
    else:
        tips.append("🛌 Sleep looks good.")

    if not exercise.strip():
        tips.append("🏃 Add some light physical activity today.")
    else:
        tips.append("🏃 Great job keeping active!")

    if "headache" in symptoms.lower():
        tips.append("🤕 Rest and stay hydrated for your headache.")
    if "tired" in symptoms.lower():
        tips.append("😴 Take a power nap or short rest.")
    if "stress" in symptoms.lower() or "anxious" in symptoms.lower():
        tips.append("🧘 Practice relaxation or deep breathing.")

    if mood in ["😔 Tired", "😣 Stressed"]:
        tips.append("🌿 Try doing something relaxing — music, walk, or journaling.")

    return tips

# ==========================
# SAVE DAILY LOG
# ==========================
if st.sidebar.button("💾 Save Today's Data"):
    entry = {
        "date": str(today),
        "water": water,
        "sleep": sleep,
        "food": food,
        "exercise": exercise,
        "symptoms": symptoms,
        "mood": mood
    }

    if os.path.exists(CSV_FILE):
        df_existing = pd.read_csv(CSV_FILE)
        df_existing = df_existing[df_existing["date"] != str(today)]
        df_updated = pd.concat([df_existing, pd.DataFrame([entry])], ignore_index=True)
    else:
        df_updated = pd.DataFrame([entry])

    df_updated.to_csv(CSV_FILE, index=False)
    st.success("✅ Today's data saved successfully!")

# ==========================
# SHOW RULE-BASED SUGGESTIONS
# ==========================
st.subheader("📝 Rule-Based Suggestions")
for s in rule_based_suggestions(water, sleep, exercise, symptoms, mood):
    st.markdown(f"- {s}")

# ==========================
# VISUALIZATION (Optional)
# ==========================
if os.path.exists(CSV_FILE):
    st.subheader("📊 Weekly Trends")
    df_recent = df_logs.tail(7)
    fig, ax = plt.subplots()
    ax.plot(df_recent["date"], df_recent["water"], label="Water (L)")
    ax.plot(df_recent["date"], df_recent["sleep"], label="Sleep (hrs)")
    ax.legend()
    ax.set_xlabel("Date")
    ax.set_ylabel("Amount")
    ax.set_title("Water & Sleep Trends")
    st.pyplot(fig)

# ==========================
# AI HEALTH CHATBOT (Old API compatible)
# ==========================
st.header("🤖 AI Health Chatbot")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

for msg in st.session_state.chat_history:
    st.chat_message(msg["role"]).markdown(msg["content"])

user_input = st.chat_input("💬 Ask health questions or request suggestions:")

if user_input:
    st.chat_message("user").markdown(user_input)
    st.session_state.chat_history.append({"role": "user", "content": user_input})

    if os.path.exists(CSV_FILE):
        df_logs = pd.read_csv(CSV_FILE)
        context = json.dumps(df_logs.tail(5).to_dict(orient="records"), indent=2)
    else:
        context = "No previous health data available."

    fallback = "\n".join(rule_based_suggestions(water, sleep, exercise, symptoms, mood))
    bot_reply = ""

    if mistral_ready:
        try:
            response = client.chat.complete(
                model="mistral-small-latest",
                messages=[
                    {"role": "system", "content": "You are a kind and practical health assistant."},
                    {"role": "user", "content": f"Recent health data:\n{context}"},
                    {"role": "user", "content": user_input}
                ]
            )
            bot_reply = response.choices[0].message.content
            bot_reply += "\n\n*Rule-based suggestions:*\n" + fallback
        except Exception as e:
            bot_reply = f"⚠️ Mistral API error: {e}\n\n*Rule-based fallback:*\n" + fallback
    else:
        bot_reply = "*Rule-based fallback suggestions:*\n" + fallback

    st.session_state.chat_history.append({"role": "assistant", "content": bot_reply})
    st.chat_message("assistant").markdown(bot_reply)

# ==========================
# DOWNLOAD HEALTH LOG
# ==========================
if os.path.exists(CSV_FILE):
    with open(CSV_FILE, "rb") as f:
        st.download_button("📥 Download Health Log", f, file_name="health_log.csv")) 
