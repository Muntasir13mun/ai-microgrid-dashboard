import streamlit as st
import pandas as pd
import numpy as np
import json, time
from sklearn.linear_model import LinearRegression
from datetime import datetime
import paho.mqtt.subscribe as subscribe

st.set_page_config(page_title="AI Microgrid Digital Twin", layout="wide")
st.title("⚡ AI-Driven Microgrid: Live Blender Digital Twin")

BROKER = "broker.hivemq.com"
TOPIC = "muntasir/microgrid/blender_live_2026"

st.sidebar.header("🔗 Connection Source")
source = st.sidebar.radio("Data Source:", ["🔴 Live Blender 3D Sync", "🎛️ Manual Demo Mode"])

if source == "🔴 Live Blender 3D Sync":
    try:
        msg = subscribe.simple(TOPIC, hostname=BROKER, retained=True, msg_count=1)
        data = json.loads(msg.payload.decode("utf-8"))
        st.sidebar.success(f"Connected! Frame: {data.get('frame', 0)} | {data.get('mode', '')}")
    except Exception:
        st.sidebar.warning("Waiting for Blender data... Press Play in Blender.")
        data = {"solar": 3200, "wind": 1400, "hydro": 900, "load": 4100, "soc": 80.0, "fire": False, "mode": "Standby"}
else:
    scenario = st.sidebar.selectbox("Select Scenario:", ["Normal Day", "Evening Peak", "Night Shedding", "Fire Emergency"])
    if scenario == "Normal Day":
        data = {"solar": 3400, "wind": 1300, "hydro": 900, "load": 4000, "soc": 85.0, "fire": False}
    elif scenario == "Evening Peak":
        data = {"solar": 500, "wind": 1200, "hydro": 1300, "load": 5100, "soc": 48.0, "fire": False}
    elif scenario == "Night Shedding":
        data = {"solar": 0, "wind": 1000, "hydro": 1100, "load": 4400, "soc": 23.5, "fire": False}
    else:
        data = {"solar": 1200, "wind": 800, "hydro": 0, "load": 3600, "soc": 62.0, "fire": True}

solar_w, wind_w, hydro_w = data["solar"], data["wind"], data["hydro"]
load_w, soc, fire = data["load"], data["soc"], data["fire"]
net_power = (solar_w + wind_w + hydro_w) - load_w

X_train = np.array([[0], [3], [6], [9], [12], [15]])
rate = (net_power / 5000.0) * 1.8
y_train = np.clip(soc + rate * X_train.flatten(), 5, 100)
model = LinearRegression().fit(X_train, y_train)

future_mins = np.array([[0], [5], [10], [15], [20], [30]])
predicted_soc = np.clip(model.predict(future_mins), 0, 100)
soc_in_15m = round(float(predicted_soc[3]), 1)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("☀️ Solar", f"{solar_w} W")
c2.metric("🌬️ Wind + 💧 Hydro", f"{wind_w + hydro_w} W")
c3.metric("🏭 Total Load", f"{load_w} W", f"{net_power} W Net")
c4.metric("🔋 Battery SoC", f"{soc}%")
c5.metric("🤖 AI Forecast (15m)", f"{soc_in_15m}%", f"{round(soc_in_15m - soc, 1)}%")

st.divider()

left_col, right_col = st.columns([1.3, 1])
with left_col:
    st.subheader("📈 AI Battery Trajectory Forecast")
    chart_df = pd.DataFrame({"Minutes Ahead": future_mins.flatten(), "Predicted SoC (%)": predicted_soc}).set_index("Minutes Ahead")
    st.line_chart(chart_df)

with right_col:
    st.subheader("🤖 Autonomous AI Command Execution")
    now = datetime.now().strftime("%H:%M:%S")
    if fire:
        st.error(f"[{now}] 🚨 FIRE ALERT FROM BLENDER! Emergency Override Active.")
        st.code("CMD_1 >> VALVE_V1_HYDRO = CLOSE (20% Fire Reserve)\nCMD_2 >> PUMP_P0_FIRE = ON (100%)\nCMD_3 >> NON_CRITICAL_LOAD = TRIP", language="bash")
    elif soc_in_15m < 25.0:
        st.warning(f"[{now}] ⚠️ AI Warning: Battery dropping to {soc_in_15m}% (<25%).")
        st.code("CMD_1 >> SHED_NON_CRITICAL = ON\nCMD_2 >> HYDRO_VALVE_V1 = OPEN_MAX\nCMD_3 >> ATS_MODE = CRITICAL_ONLY", language="bash")
    else:
        st.success(f"[{now}] ✅ Grid Balanced. AI Optimizing Power Flow.")
        st.code("CMD_1 >> ALL_LOADS = ACTIVE\nCMD_2 >> BATTERY_CHARGING = OPTIMAL\nCMD_3 >> FIRE_RESERVE = STANDBY", language="bash")

if source == "🔴 Live Blender 3D Sync":
    time.sleep(2)
    st.rerun()
