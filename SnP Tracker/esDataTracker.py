"""
ES Spread vs Outright Opportunity Analysis
------------------------------------------
- Input: CSV with 3 blocks side-by-side [Spread | Sep25 | Dec25]
- Output: opportunities.csv + plots
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# ========= USER INPUTS =========
FILE_PATH = r"ES 15th Sep - Cleaned Data.csv"   # <-- update if needed
TICK_SIZE = 0.25
PAYUPS    = [0, 3, 5, 8]   # payup scenarios in ticks

# ========= STEP 1: LOAD & CLEAN =========
df = pd.read_csv(FILE_PATH)

# Drop unwanted columns
drop_cols = [c for c in df.columns if "Unnamed" in c or c in ["ESU5Z5","ESU5","ESZ5"]]
df = df.drop(columns=drop_cols)

# Split into 3 equal blocks
ncols       = df.shape[1] // 3
spread_cols = df.columns[0:ncols]
sep_cols    = df.columns[ncols:2*ncols]
dec_cols    = df.columns[2*ncols:3*ncols]

std_cols = ["Time","Bid_Size","Bid","Ask","Ask_Size","Traded_Price","Traded_Qty"]
df_spread, df_sep, df_dec = [d.copy() for d in (df[spread_cols], df[sep_cols], df[dec_cols])]
df_spread.columns = df_sep.columns = df_dec.columns = std_cols

# Parse Time
for d in [df_spread, df_sep, df_dec]:
    d["Time"] = pd.to_datetime(d["Time"], errors="coerce")
    d.dropna(subset=["Time"], inplace=True)
    d.sort_values("Time", inplace=True)

# ========= STEP 2: MERGE =========
merged = pd.merge_asof(df_spread, df_sep, on="Time", direction="backward", suffixes=("", "_Sep"))
merged = pd.merge_asof(merged, df_dec, on="Time", direction="backward", suffixes=("", "_Dec"))

# ========= STEP 3: THEORETICAL SPREAD =========
# Convention: Spread = Dec – Sep
merged["Theo_Bid"] = merged["Bid_Dec"] - merged["Ask_Sep"]
merged["Theo_Ask"] = merged["Ask_Dec"] - merged["Bid_Sep"]

# ========= STEP 4: OPPORTUNITY DETECTION =========
def detect_opportunities(df, payup_ticks=0):
    payup = payup_ticks * TICK_SIZE
    out = df.copy()
    out["Bid_Improv"] = (out["Bid"] - out["Theo_Bid"] - payup) / TICK_SIZE
    out["Ask_Improv"] = (out["Theo_Ask"] - out["Ask"] - payup) / TICK_SIZE
    opps = out[(out["Bid_Improv"] > 0) | (out["Ask_Improv"] > 0)].copy()
    opps["Payup"] = payup_ticks
    return opps

opps_all = pd.concat([detect_opportunities(merged, p) for p in PAYUPS], ignore_index=True)

# ========= STEP 5: SUMMARY =========
summary = opps_all.groupby("Payup")[["Bid_Improv","Ask_Improv"]].agg(["count","mean","max"])
print("\n[SUMMARY STATS]\n", summary, "\n")

# ========= STEP 6: EXPORT =========
out_csv = Path("opportunities.csv")
opps_all.to_csv(out_csv, index=False)
print(f"Exported opportunities to {out_csv.resolve()}")

# ========= STEP 7: VISUALS =========
plt.figure(figsize=(10,5))
plt.plot(merged["Time"], merged["Bid"], label="Market Spread Bid")
plt.plot(merged["Time"], merged["Theo_Bid"], "--", label="Theo Spread Bid")
plt.legend(); plt.title("Market vs Theoretical Spread Bid")
plt.xlabel("Time"); plt.ylabel("Spread Price")
plt.xticks(rotation=45); plt.tight_layout()
plt.savefig("spread_vs_theo.png")

plt.figure(figsize=(8,5))
improvements = pd.concat([opps_all["Bid_Improv"], opps_all["Ask_Improv"]]).dropna()
plt.hist(improvements, bins=20, edgecolor="k")
plt.title("Histogram of Improvement Opportunities (ticks)")
plt.xlabel("Improvement (ticks)"); plt.ylabel("Frequency")
plt.tight_layout(); plt.savefig("improvement_hist.png")

opps_all["Hour"] = opps_all["Time"].dt.hour
heatmap_data = opps_all.groupby(["Hour","Payup"]).size().unstack(fill_value=0)
plt.figure(figsize=(8,6))
sns.heatmap(heatmap_data, annot=True, fmt="d", cmap="Blues")
plt.title("Opportunities by Hour & Payup")
plt.savefig("opportunity_heatmap.png")

plt.show()
