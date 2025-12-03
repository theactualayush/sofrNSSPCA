import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# Load Excel data
spread_df = pd.read_excel("sraUpdated.xlsx", sheet_name="12-Month Spreads", index_col="Timestamp")
fly_df = pd.read_excel("sraUpdated.xlsx", sheet_name="3-Month Flys", index_col="Timestamp")

st.title("12-Month Spread vs 3-Month Flys Dashboard")

spread_names = spread_df.columns.tolist()
selected_spread = st.selectbox("Select 12-Month Spread:", spread_names)

# Get column index
idx = spread_names.index(selected_spread)
fly_cols = fly_df.columns[idx:idx+5]
fly_avg = fly_df[fly_cols].mean(axis=1)
spread_series = spread_df[selected_spread]

# Stats
spread_high, spread_low, spread_latest = spread_series.max(), spread_series.min(), spread_series.iloc[-1]
spread_high_date, spread_low_date, spread_latest_date = (
    spread_series.idxmax().strftime('%Y-%m-%d'),
    spread_series.idxmin().strftime('%Y-%m-%d'),
    spread_series.index[-1].strftime('%Y-%m-%d')
)
fly_high, fly_low, fly_latest = fly_avg.max(), fly_avg.min(), fly_avg.iloc[-1]
fly_high_date, fly_low_date, fly_latest_date = (
    fly_avg.idxmax().strftime('%Y-%m-%d'),
    fly_avg.idxmin().strftime('%Y-%m-%d'),
    fly_avg.index[-1].strftime('%Y-%m-%d')
)

# Plot
fig, ax1 = plt.subplots(figsize=(11, 6))
ax2 = ax1.twinx()  # Secondary Y-axis

# Left axis (Spread)
line1, = ax1.plot(spread_series, color='blue', linewidth=1.8, label=f"{selected_spread} Spread")
ax1.set_ylabel("12-Month Spread", color='blue')
ax1.tick_params(axis='y', labelcolor='blue')

# Right axis (Fly)
line2, = ax2.plot(fly_avg, color='orange', linewidth=1.8, label="3-Month Fly Avg")
ax2.set_ylabel("3-Month Fly Avg", color='orange')
ax2.tick_params(axis='y', labelcolor='orange')

# Fill areas
ax1.fill_between(spread_series.index, spread_series, fly_avg, where=(spread_series > fly_avg),
                 color='green', alpha=0.2)
ax1.fill_between(spread_series.index, spread_series, fly_avg, where=(spread_series < fly_avg),
                 color='red', alpha=0.2)

# Highlights
ax1.scatter(spread_series.idxmax(), spread_high, color='blue', s=50)
ax1.scatter(spread_series.idxmin(), spread_low, color='navy', s=50)
ax1.scatter(spread_series.index[-1], spread_latest, color='cyan', s=50)

ax2.scatter(fly_avg.idxmax(), fly_high, color='orange', s=50, marker='^')
ax2.scatter(fly_avg.idxmin(), fly_low, color='darkorange', s=50, marker='v')
ax2.scatter(fly_avg.index[-1], fly_latest, color='gold', s=50, marker='s')

# Axis styling
ax1.set_title(f"{selected_spread} vs 3-Month Flys Average", fontsize=14)
ax1.grid(alpha=0.3)
fig.tight_layout()

# Show both legends
lines = [line1, line2]
labels = [line1.get_label(), line2.get_label()]
ax1.legend(lines, labels, loc="upper left")

st.pyplot(fig)

# Summary Tables
st.subheader("Summary Statistics")

spread_table = pd.DataFrame({
    "Event": ["Highest", "Lowest", "Most Recent"],
    "Date": [spread_high_date, spread_low_date, spread_latest_date],
    "Price": [spread_high, spread_low, spread_latest]
})

fly_table = pd.DataFrame({
    "Event": ["Highest", "Lowest", "Most Recent"],
    "Date": [fly_high_date, fly_low_date, fly_latest_date],
    "Price": [fly_high, fly_low, fly_latest]
})

col1, col2 = st.columns(2)
with col1:
    st.markdown("### 12-Month Spread")
    st.table(spread_table)
with col2:
    st.markdown("### 3-Month Fly Average")
    st.table(fly_table)

st.markdown(f"""
**Fly components used for averaging:**  
{', '.join(fly_cols)}  

**Interpretation:**  
- Green = Spread > Fly  
- Red = Spread < Fly  
- Left Y-axis: 12-Month Spread  
- Right Y-axis: 3-Month Fly Average  
""")
