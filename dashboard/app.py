import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium

# --- PAGE SETUP ---
st.set_page_config(page_title="StopScore Dashboard", layout="wide")
st.title("🚏 StopScore: Passenger Distress Index")
st.markdown("Optimize DKV's infrastructure budget by identifying high-distress stops.")

# --- LOAD DATA ---
@st.cache_data
def load_data():
    df = pd.read_csv("data/stops_roi.csv", encoding="utf-8")
    df = df.dropna(subset=['Lat', 'Lon'])
    
    # --- ADD THIS LINE TO FIX THE REDUNDANCY ---
    # This keeps only the first instance of each stop name, cleaning your UI
    df = df.drop_duplicates(subset=['Stop_Name'], keep='first')
    
    return df

df = load_data()

# --- SIDEBAR: BUDGET OPTIMIZER ---
st.sidebar.header("💰 Budget Optimizer")
st.sidebar.write("DKV has limited CapEx funds. Adjust the slider to allocate upgrades.")

# Slider for number of stops
upgrade_count = st.sidebar.slider("Number of stops to upgrade:", min_value=1, max_value=50, value=15)

# Sort dataset to find the worst stops (Highest stop_score = worst)
df_sorted = df.sort_values(by=['ROI_percent'], ascending=False).reset_index(drop=True)

# Separate the stops into "Priority" (Red) and "Others" (Gray)
df_priority = df_sorted.head(upgrade_count)
df_others = df_sorted.iloc[upgrade_count:]

# --- RECOMMENDATION ENGINE ---
def get_recommendations(row):
    actions = []
    if row['Covered_Val'] == 0: actions.append("Add Shelter")
    if row['Light_Val'] == 0: actions.append("Add Lighting")
    if row['Access_Val'] == 0: actions.append("Add Wheelchair Ramp")
    return " & ".join(actions) if actions else "Regular Maintenance"

# Apply the recommendations to your priority dataset
df_priority = df_priority.copy()
df_priority['Recommended_Upgrade'] = df_priority.apply(get_recommendations, axis=1)

# Calculate estimated cost (Assuming €5,000 average per stop upgrade)
total_cost = upgrade_count * 5000
st.sidebar.success(f"**Estimated Budget Required:** €{total_cost:,}")
st.sidebar.info(f"Targeting these {upgrade_count} stops yields the highest ROI for modal shift.")

# --- MAIN MAP ---
st.subheader("🗺️ Debrecen Priority Map")

# Center map on Debrecen
m = folium.Map(location=[47.5316, 21.6273], zoom_start=12, tiles="CartoDB positron")

# Plot "Other" stops (Small gray dots)
for idx, row in df_others.iterrows():
    folium.CircleMarker(
        location=[row['Lat'], row['Lon']],
        radius=3,
        color="gray",
        fill=True,
        fill_color="gray",
        fill_opacity=0.4,
        popup=f"{row['Stop_Name']} (Score: {row['stop_score']:.1f})"
    ).add_to(m)

# Plot "Priority" stops (Large red dots)
for idx, row in df_priority.iterrows():
    # HTML for the popup Profile Card
    # Update the popup_html block inside the "Plot Priority stops" loop:
    popup_html = f"""
    <div style="font-family: Arial; width: 200px;">
        <h4 style="margin-bottom: 5px; color: #d32f2f;">{row['Stop_Name']}</h4>
        <b>StopScore:</b> {row['stop_score']:.1f} / 100<br>
        <b>Recommended:</b> <span style="color: blue;">{row['Recommended_Upgrade']}</span><br>
        <hr style="margin: 5px 0;">
        <i><b>Action:</b> Smart Hub Upgrade Required</i>
    </div>
    """
    
    folium.CircleMarker(
        location=[row['Lat'], row['Lon']],
        radius=7,
        color="red",
        weight=2,
        fill=True,
        fill_color="red",
        fill_opacity=0.9,
        popup=folium.Popup(popup_html, max_width=300)
    ).add_to(m)

# Render map in Streamlit
st_folium(m, width=1000, height=500)

# --- DATA TABLE ---
st.subheader("📋 Priority Intervention & Financials")

# Sort by ROI percent to match your terminal output exactly
df_display = df_priority.sort_values(by='ROI_percent', ascending=False)

st.dataframe(
    df_display[['Stop_Name', 'stop_score', 'Recommended_Upgrade', 'upgrade_cost', 'ROI_percent']].rename(
        columns={
            'stop_score': 'Distress Score', 
            'Recommended_Upgrade': 'Required Intervention',
            'upgrade_cost': 'Cost (€)', 
            'ROI_percent': '10-Year ROI (%)'
        }
    ),
    width='stretch'
)