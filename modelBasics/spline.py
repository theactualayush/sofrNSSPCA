import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import UnivariateSpline

# Load data
file_path = "nssCheck1 Live.xlsx"
df = pd.read_excel(file_path, sheet_name="sofrVWAP")

# Calculate yield from price (VWAP)
df["Yield"] = (100 - df["VWAP"]) / 100
df["T"] = df["MidDate"] / 12  # assuming MidDate is in months

# Sort by maturity just to be safe
df = df.sort_values("T").reset_index(drop=True)

# Fit cubic spline
spline = UnivariateSpline(df['T'], df['Yield'], s=0.0001)
df['Spline'] = spline(df['T'])


# Compute flys: 3-month flies for all inner points
fly_market = []
fly_model = []

for i in range(1, len(df)-1):
    near = df.loc[i-1, "Yield"]
    belly = df.loc[i, "Yield"]
    far = df.loc[i+1, "Yield"]
    fly = 2 * belly - near - far
    fly_market.append(fly)

    near_s = df.loc[i-1, "Spline"]
    belly_s = df.loc[i, "Spline"]
    far_s = df.loc[i+1, "Spline"]
    fly_spline = 2 * belly_s - near_s - far_s
    fly_model.append(fly_spline)

# Shifted maturity values to align flys with the belly leg
fly_T = df["T"].iloc[1:-1]

# Plot yield curve
plt.figure(figsize=(10, 5))
plt.plot(df["T"], df["Yield"], 'o', label='Market Yield')
plt.plot(df["T"], df["Spline"], '-', label='Cubic Spline Fit')
plt.xlabel("Maturity (Years)")
plt.ylabel("Yield")
plt.title("SOFR Yield Curve - Cubic Spline")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()

# Plot flys
plt.figure(figsize=(10, 5))
plt.plot(fly_T, fly_market, 'o-', label='Market Fly (3M)')
plt.plot(fly_T, fly_model, 's--', label='Spline Fit Fly (3M)')
plt.xlabel("Maturity (Years)")
plt.ylabel("3-Month Butterfly Spread")
plt.title("SOFR 3M Butterfly Spreads - Market vs Cubic Spline")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()

# Optional: print flys
fly_df = pd.DataFrame({
    "T": fly_T,
    "Market Fly": fly_market,
    "Spline Fly": fly_model,
    "Fly Residual": np.array(fly_market) - np.array(fly_model)
})

print(fly_df.round(6))
