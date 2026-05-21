import pandas as pd
import requests
import numpy as np
import os

print("🌍 Phase 3: Fetching Environmental Data...")

# 1. Load the data from Phase 1 & 2
file_path = 'data/stops_scored.csv'

if not os.path.exists(file_path):
    print(f"❌ Error: Python cannot see '{file_path}'. Make sure you are running this from the main project folder.")
    exit()

df = pd.read_csv(file_path)

# 2. Robust API Call to Open-Meteo
lat, lon = 47.5316, 21.6273
url = f"https://air-quality-api.open-meteo.com/v1/air-quality?latitude={lat}&longitude={lon}&current=european_aqi,pm10,pm2_5"

# We set a default fallback AQI just in case the API is down
current_aqi = 60 

try:
    print(f"Pinging Open-Meteo at: {url}")
    response = requests.get(url, timeout=10)
    
    if response.status_code == 200:
        weather_data = response.json()
        current_aqi = weather_data['current']['european_aqi']
        print(f"✅ Success! Live Debrecen AQI is: {current_aqi}")
    else:
        print(f"⚠️ API Failed with Status Code: {response.status_code}")
        print("Using default fallback AQI of 60 to keep the project moving.")
except Exception as e:
    print(f"⚠️ Connection Error: {e}")
    print("Using default fallback AQI of 60 to keep the project moving.")

# 3. Apply the AQI to the dataset
df['aqi_score'] = current_aqi
df['aqi_penalty'] = (df['aqi_score'] / 100) * 20 # Max 20 point penalty for toxic air

# 4. Calculate Climate-Weighted Distress Score
df['climate_distress'] = df['distress_score'] + df['aqi_penalty']
df['climate_distress'] = df['climate_distress'].clip(upper=100) # Cap at 100

# 5. Assign Stop Classifications for the Map UI
conditions = [
    (df['climate_distress'] >= 70),
    (df['climate_distress'] >= 40) & (df['climate_distress'] < 70),
    (df['climate_distress'] < 40)
]
choices = ['Code Red', 'Code Orange', 'Code Green']
df['climate_class'] = np.select(conditions, choices, default='Code Green')

# Save the final output for Phase 4
output_path = 'data/stops_scored_final.csv'
df.to_csv(output_path, index=False)
print(f"\n✅ Phase 3 Complete! '{output_path}' is ready.")

# Preview the absolute worst stops in Debrecen
print("\n🚨 CRITICAL 'CODE RED' STOPS 🚨")
print(df[df['climate_class'] == 'Code Red'][['Stop_Name', 'climate_distress', 'climate_class']].head())