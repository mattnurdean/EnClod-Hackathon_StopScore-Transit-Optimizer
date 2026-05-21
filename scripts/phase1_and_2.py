import pandas as pd
import numpy as np
import os

print("🚀 Phase 1 & 2: Initializing StopScore Pipeline...")

# Check if the data folder exists
if not os.path.exists('data'):
    print("❌ Error: Cannot find the 'data' folder. Make sure you are running this from the root project folder.")
    exit()

try:
    # 1. LOAD DATA
    print("Loading CSV files...")
    # Load physical stops using utf-8-sig (Safest for Windows Excel CSVs)
    df_stops = pd.read_csv('data/stops_folder_1.csv', encoding='utf-8-sig')
    
    # Explicitly define the 15 columns for the stats file
    stats_columns = [
        'Stop_Ident', 'Stop_Name', 'Planned_APC', 'Planned_All', 
        'IN_Sum', 'IN Avg', 'OUT_Sum', 'OUT_Avg', 'Freq_Sum', 'Freq_Avg', 
        'Occ_Arr_Sum', 'Occ_Arr_Avg', 'Occ_Dep_Sum', 'Occ_Dep_Avg', 'Delay Ø'
    ]
    
    # Load passenger stats using utf-8-sig
    df_stats = pd.read_csv('data/stats_folder_3.csv', skiprows=8, names=stats_columns, encoding='utf-8-sig')

    # Clean the physical stops column names
    df_stops = df_stops.rename(columns={'Bus stop': 'Stop_Name', 'Wheelchair accessible': 'Accessible'})

    # 2. MERGE DATA
    print("Merging datasets...")
    df_merged = pd.merge(df_stops, df_stats, on='Stop_Name', how='left')
    
    # Drop rows that lack passenger data or coordinates
    df_merged = df_merged.dropna(subset=['IN Avg', 'Coordinates'])

    # Split Coordinates into Lat / Lon for the dashboard map
    df_merged[['Lon', 'Lat']] = df_merged['Coordinates'].str.split(',', expand=True).astype(float)

    # 3. CALCULATE INFRASTRUCTURE SCORE (Max 30)
    print("Calculating Infrastructure & Distress Scores...")
    df_merged['Covered_Val'] = df_merged['Covered'].map({'Yes': 1, 'No': 0}).fillna(0)
    df_merged['Light_Val'] = df_merged['Lightning'].map({'Yes': 1, 'No': 0}).fillna(0)
    df_merged['Access_Val'] = df_merged['Accessible'].map({'Yes': 1, 'No': 0}).fillna(0)
    df_merged['infra_score'] = (df_merged['Covered_Val'] * 15) + (df_merged['Light_Val'] * 10) + (df_merged['Access_Val'] * 5)

    # 4. CALCULATE PASSENGER DISTRESS (The Barta Penalty)
    print("Cleaning passenger strings into pure numbers...")
    
    # Clean 'IN Avg' (Remove any spaces or commas, force to float)
    df_merged['IN Avg'] = df_merged['IN Avg'].astype(str).str.replace(' ', '').str.replace(',', '.')
    df_merged['IN Avg'] = pd.to_numeric(df_merged['IN Avg'], errors='coerce').fillna(0)
    
    # Clean 'Delay Ø' (Convert string '00:03:06' into pure minutes)
    df_merged['Delay Ø'] = pd.to_timedelta(df_merged['Delay Ø'].astype(str), errors='coerce').dt.total_seconds() / 60
    df_merged['Delay Ø'] = df_merged['Delay Ø'].fillna(0)

    print("Normalizing data...")
    # Normalize volume and delay to a 0-1 scale safely
    df_merged['vol_norm'] = (df_merged['IN Avg'] - df_merged['IN Avg'].min()) / (df_merged['IN Avg'].max() - df_merged['IN Avg'].min())
    df_merged['delay_norm'] = (df_merged['Delay Ø'] - df_merged['Delay Ø'].min()) / (df_merged['Delay Ø'].max() - df_merged['Delay Ø'].min())
    
    # Fill any NaNs created by division by zero
    df_merged['vol_norm'] = df_merged['vol_norm'].fillna(0)
    df_merged['delay_norm'] = df_merged['delay_norm'].fillna(0)
    
    # If there is no cover (Covered_Val == 0), distress is multiplied by 3
    df_merged['distress_score'] = np.where(
        df_merged['Covered_Val'] == 0,
        (df_merged['vol_norm'] * df_merged['delay_norm']) * 3,
        (df_merged['vol_norm'] * df_merged['delay_norm']) * 1
    )

    # 5. FINAL STOPSCORE (0-100)
    df_merged['stop_score'] = ((df_merged['distress_score'] * 0.6) + (((30 - df_merged['infra_score']) / 30) * 0.4)) * 100
    df_merged['stop_score'] = df_merged['stop_score'].clip(lower=0, upper=100) # Ensure it doesn't go over 100

    # Export
    output_path = 'data/stops_scored.csv'
    df_merged.to_csv(output_path, index=False)
    print(f"✅ Phase 1 & 2 complete! Output saved to '{output_path}'")
    
    # Show a quick preview of the top 5 worst stops so far
    print("\n📊 Sneak Peek at the Data:")
    preview = df_merged.sort_values(by='stop_score', ascending=False)[['Stop_Name', 'IN Avg', 'Delay Ø', 'stop_score']]
    print(preview.head())

except FileNotFoundError as e:
    print(f"❌ Error loading files: {e}")
    print("Make sure your files are named 'stops_folder_1.csv' and 'stats_folder_3.csv' inside the 'data' folder.")
except Exception as e:
    print(f"❌ An unexpected error occurred: {e}")