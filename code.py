import math
import datetime
import requests
import streamlit as st

# -------------------------------
# CONFIG & HELPERS
# -------------------------------
st.set_page_config(
    page_title="Smart Hydration Reminder",
    page_icon="💧",
    layout="centered",
)

def fetch_weather(city: str, api_key: str):
    """
    Fetch current temperature and humidity from OpenWeatherMap.
    Returns (temp_c, humidity) or (None, None) if failed.
    """
    if not api_key or not city:
        return None, None

    try:
        url = (
            "https://api.openweathermap.org/data/2.5/weather"
            f"?q={city}&appid={api_key}&units=metric"
        )
        resp = requests.get(url, timeout=5)
        data = resp.json()

        if resp.status_code != 200:
            return None, None

        temp_c = data["main"]["temp"]
        humidity = data["main"]["humidity"]
        return temp_c, humidity
    except Exception:
        return None, None


def calculate_daily_water_intake(weight_kg, temp_c, humidity, steps, activity_level):
    """
    Very simple, hackathon-friendly, *approximate* logic.

    Base:     35 ml/kg body weight
    Heat:     +10–20% if hot
    Humidity: +5% if very humid
    Steps:    extra based on steps above 5,000
    Activity: multiplier based on user-selected activity level
    """
    # Base water requirement from weight (ml)
    base_ml = weight_kg * 35  # common rough guideline (30–40 ml/kg)

    # Temperature adjustment
    heat_factor = 0.0
    if temp_c >= 30:
        heat_factor = 0.20      # +20% when very hot
    elif temp_c >= 25:
        heat_factor = 0.10      # +10% when warm

    # Humidity adjustment
    humidity_factor = 0.0
    if humidity >= 70:
        humidity_factor = 0.05  # +5% when very humid

    # Activity level multiplier
    activity_map = {
        "Low (desk job, minimal exercise)": 1.0,
        "Moderate (some walking / light workouts)": 1.15,
        "High (intense workouts / field work)": 1.3,
    }
    activity_factor = activity_map.get(activity_level, 1.0)

    # Steps adjustment (extra ml for steps above 5000)
    extra_steps_ml = 0
    if steps > 5000:
        extra_steps_ml = ((steps - 5000) / 1000) * 80  # +80 ml per extra 1k steps

    # Combine all adjustments
    adjusted_ml = base_ml * (1 + heat_factor + humidity_factor)
    total_ml = (adjusted_ml + extra_steps_ml) * activity_factor

    return round(total_ml, 0)


def compute_reminder_plan(total_ml, awake_hours, glass_size_ml):
    """
    Computes how often to drink and how many 'glasses' per day.
    """
    if glass_size_ml <= 0 or awake_hours <= 0:
        return 0, 0, 0

    num_glasses = math.ceil(total_ml / glass_size_ml)
    if num_glasses <= 0:
        return 0, 0, 0

    interval_minutes = round((awake_hours * 60) / num_glasses, 0)
    return num_glasses, interval_minutes, glass_size_ml


# -------------------------------
# UI – SIDEBAR
# -------------------------------
st.sidebar.title("⚙️ Input Controls")

st.sidebar.markdown("### 1. User Profile")
col_w1, col_w2 = st.sidebar.columns(2)
with col_w1:
    weight = st.number_input("Weight (kg)", min_value=30.0, max_value=200.0, value=60.0, step=1.0)
with col_w2:
    age = st.number_input("Age", min_value=10, max_value=100, value=21, step=1)

activity_level = st.sidebar.selectbox(
    "Activity Level",
    [
        "Low (desk job, minimal exercise)",
        "Moderate (some walking / light workouts)",
        "High (intense workouts / field work)",
    ],
)

st.sidebar.markdown("---")
st.sidebar.markdown("### 2. Daily Activity")
steps = st.sidebar.slider("Steps per day", min_value=0, max_value=30000, value=6000, step=500)

awake_hours = st.sidebar.slider("Awake time per day (hours)", min_value=10, max_value=20, value=16)

st.sidebar.markdown("---")
st.sidebar.markdown("### 3. Weather")

use_live_weather = st.sidebar.checkbox("🌤 Use live weather (OpenWeatherMap)", value=False)

if use_live_weather:
    city = st.sidebar.text_input("City name", value="Bengaluru")
    api_key = st.sidebar.text_input(
        "OpenWeatherMap API Key",
        type="password",
        help="Create a free key at openweathermap.org and paste it here.",
    )
    if city and api_key:
        temp_c, humidity = fetch_weather(city, api_key)
        if temp_c is not None:
            st.sidebar.success(f"Live Weather: {temp_c:.1f}°C, {humidity:.0f}% RH")
        else:
            st.sidebar.error("Could not fetch weather. Check city name / API key.")
            temp_c = st.sidebar.slider("Temperature (°C)", -10.0, 45.0, 28.0, 0.5)
            humidity = st.sidebar.slider("Humidity (%)", 0, 100, 60, 1)
    else:
        temp_c = st.sidebar.slider("Temperature (°C)", -10.0, 45.0, 28.0, 0.5)
        humidity = st.sidebar.slider("Humidity (%)", 0, 100, 60, 1)
else:
    temp_c = st.sidebar.slider("Temperature (°C)", -10.0, 45.0, 30.0, 0.5)
    humidity = st.sidebar.slider("Humidity (%)", 0, 100, 70, 1)

st.sidebar.markdown("---")
st.sidebar.markdown("### 4. Drinking Settings")
glass_size_ml = st.sidebar.slider(
    "Glass/bottle size (ml)", min_value=100, max_value=1000, value=250, step=50
)

# -------------------------------
# MAIN PAGE
# -------------------------------
st.title("💧 Smart Hydration Reminder")
st.caption("Personalized water intake based on **weather, body type & daily activity**.")

st.markdown(
    """
This mini app estimates your **ideal daily water intake** using:
- 🌡 **Temperature** & 💧 **Humidity**
- 🚶 **Steps / Activity**
- ⚖️ **Body weight**
    
It then converts that into **simple reminders** you can actually follow during the day.
"""
)

# Calculate intake
total_ml = calculate_daily_water_intake(
    weight_kg=weight,
    temp_c=temp_c,
    humidity=humidity,
    steps=steps,
    activity_level=activity_level,
)
total_liters = round(total_ml / 1000, 2)

num_glasses, interval_minutes, glass_size = compute_reminder_plan(
    total_ml, awake_hours, glass_size_ml
)

# Top KPIs
st.subheader("Your Personalized Hydration Plan")

m1, m2, m3 = st.columns(3)
with m1:
    st.metric("Recommended Intake", f"{total_liters} L / day")
with m2:
    st.metric("Glasses per Day", f"{num_glasses} glasses", help="Based on your glass size")
with m3:
    st.metric("Interval", f"~{interval_minutes} min", help="Time between reminders")

st.progress(min(1.0, total_liters / 4.0))  # crude progress vs 4L max

# Explanation
st.markdown("### How this was calculated (simple hackathon logic)")

with st.expander("Tap to see the logic in plain English"):
    st.write(
        f"""
- **Base water** = 35 ml × your weight  
  → For you: **{weight} kg × 35 ml = {int(weight*35)} ml**
- **Heat adjustment**:
  - Temp = **{temp_c:.1f}°C**
  - Humidity = **{humidity:.0f}%**
  - Hot & humid days increase your needs by **10–25%**.
- **Activity adjustment**:
  - Activity level: **{activity_level}**
  - Steps: **{steps:,}** / day  
  - Extra water added for steps beyond **5,000**.
- All these factors combined → **{total_liters} L / day** (approx).
        """
    )
    st.info(
        "Note: This is NOT medical advice. It’s a simple, transparent model "
        "suited for hackathons and prototypes."
    )

# Reminder schedule idea
st.markdown("### Suggested Reminder Schedule")

if num_glasses > 0 and interval_minutes > 0:
    st.write(
        f"""
- Try to drink **{glass_size} ml** of water  
- **{num_glasses} times per day**  
- Roughly **every {int(interval_minutes)} minutes** during your awake time (**{awake_hours} hours**)  
"""
    )

    # Build a simple timeline
    now = datetime.datetime.now()
    start_time = now.replace(hour=8, minute=0, second=0, microsecond=0)
    # Just for demo, we assume they start drinking at 8 AM
    schedule = []
    for i in range(num_glasses):
        t = start_time + datetime.timedelta(minutes=i * interval_minutes)
        schedule.append(t.strftime("%I:%M %p"))

    st.markdown("**Sample reminder times (assuming you start at 8:00 AM):**")
    st.write(", ".join(schedule[:10]) + (" ..." if len(schedule) > 10 else ""))

else:
    st.warning("Please check your inputs – something seems off in the calculation.")

# Dehydration warning logic
st.markdown("### Dehydration Risk Indicator")

risk_msg = []
if temp_c >= 30:
    risk_msg.append("High temperature")
if humidity >= 70:
    risk_msg.append("High humidity")
if steps >= 10000:
    risk_msg.append("High activity / step count")

if risk_msg:
    st.error(
        "⚠️ **Potential dehydration risk today** due to: "
        + ", ".join(risk_msg)
        + ". Make sure you follow the plan and listen to your body."
    )
else:
    st.success("Risk seems **moderate/low** based on your settings. Still, sip regularly!")

st.markdown("---")
st.caption(
    "Hackathon-ready: you can extend this with push notifications, "
    "phone integration, or smartwatch data for a full-fledged product."
)
