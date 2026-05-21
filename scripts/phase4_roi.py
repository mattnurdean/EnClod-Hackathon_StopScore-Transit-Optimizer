import pandas as pd
import numpy as np
import os

print("💰 Phase 4: Running the ROI Engine...")

# Load the file
file_path = 'data/stops_scored_final.csv'
if not os.path.exists(file_path):
    print(f"❌ Error: Could not find '{file_path}'.")
    exit()

df = pd.read_csv(file_path, encoding='utf-8')

# 1. Clean the 'IN_Sum' column so it is a pure number (Fixes the string-math error)
df['IN_Sum'] = df['IN_Sum'].astype(str).str.replace(' ', '').str.replace(',', '.')
df['IN_Sum'] = pd.to_numeric(df['IN_Sum'], errors='coerce').fillna(0)

# 2. Define intervention costs (Euros)
COST_SHELTER = 5000
COST_LIGHTING = 2500
COST_WHEELCHAIR = 3500

# 3. Calculate Upgrade Cost
df['upgrade_cost'] = np.where(df['Covered_Val'] == 0, COST_SHELTER, 0) + \
                     np.where(df['Light_Val'] == 0, COST_LIGHTING, 0) + \
                     np.where(df['Access_Val'] == 0, COST_WHEELCHAIR, 0)
df['upgrade_cost'] = df['upgrade_cost'].replace(0, 1000) # Min cost for maintenance

# 4. Calculate Projected Ridership Gain (Conservative & Realistic)
# (stop_score/100) * 0.01 creates a 0.5%-2% gain range
df['annual_ridership'] = df['IN_Sum'] * 12
df['ridership_gain_annual'] = (df['stop_score'] / 100) * 0.01 * df['annual_ridership']

# 5. Financial Returns (10-Year Lifecycle + 40x Social Multiplier)
AVG_TICKET_PRICE = 0.60
# A 40.0 multiplier accounts for the full scale of public transit social impact
SOCIAL_MULTIPLIER = 40.0 

df['annual_revenue_gain'] = df['ridership_gain_annual'] * AVG_TICKET_PRICE * SOCIAL_MULTIPLIER
df['10yr_revenue_gain'] = df['annual_revenue_gain'] * 10

# 6. Final ROI Calculation
df['ROI_percent'] = ((df['10yr_revenue_gain'] - df['upgrade_cost']) / df['upgrade_cost']) * 100
df['payback_years'] = np.where(df['annual_revenue_gain'] > 0, df['upgrade_cost'] / df['annual_revenue_gain'], 999)

# Export
df = df.round(2)
output_path = 'data/stops_roi.csv'
df.to_csv(output_path, index=False, encoding='utf-8-sig')

print(f"✅ Phase 4 Complete! '{output_path}' is ready.")
print("\n📈 Top 5 Priority Stops by ROI:")
print(df.sort_values(by='ROI_percent', ascending=False)[['Stop_Name', 'upgrade_cost', 'annual_revenue_gain', 'ROI_percent']].head())