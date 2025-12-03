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

# Select 5 fly columns from the "3-Month Flys" sheet
fly_cols = fly_df.columns[idx:idx+5]
fly_avg = fly_df[fly_cols].mean(axis=1)

# Extract series
spread_series = spread_df[selected_spread]

# Calculate stats
spread_latest = spread_series.iloc[-1]
spread_high = spread_series.max()
spread_low = spread_series.min()
spread_high_date = spread_series.idxmax().strftime('%Y-%m-%d')
spread_low_date = spread_series.idxmin().strftime('%Y-%m-%d')
spread_latest_date = spread_series.index[-1].strftime('%Y-%m-%d')

fly_latest = fly_avg.iloc[-1]
fly_high = fly_avg.max()
fly_low = fly_avg.min()
fly_high_date = fly_avg.idxmax().strftime('%Y-%m-%d')
fly_low_date = fly_avg.idxmin().strftime('%Y-%m-%d')
fly_latest_date = fly_avg.index[-1].strftime('%Y-%m-%d')

# Create comparison
comparison = spread_series - fly_avg

# Plot
fig, ax = plt.subplots(figsize=(11, 6))
ax.plot(spread_series, label=f"{selected_spread} Spread", color='blue', linewidth=1.8)
ax.plot(fly_avg, label="Fly Average", color='orange', linewidth=1.8)

# Highlight Spread > Fly (Positive)
ax.fill_between(spread_series.index, spread_series, fly_avg, where=(spread_series > fly_avg),
                color='green', alpha=0.2, label="Spread > Fly")
# Highlight Spread < Fly (Negative)
ax.fill_between(spread_series.index, spread_series, fly_avg, where=(spread_series < fly_avg),
                color='red', alpha=0.2, label="Spread < Fly")

# Mark key points
ax.scatter(spread_series.idxmax(), spread_high, color='blue', s=60, label="Spread High")
ax.scatter(spread_series.idxmin(), spread_low, color='navy', s=60, label="Spread Low")
ax.scatter(spread_series.index[-1], spread_latest, color='cyan', s=60, label="Spread Latest")

ax.scatter(fly_avg.idxmax(), fly_high, color='orange', s=60, label="Fly High", marker='^')
ax.scatter(fly_avg.idxmin(), fly_low, color='darkorange', s=60, label="Fly Low", marker='v')
ax.scatter(fly_avg.index[-1], fly_latest, color='gold', s=60, label="Fly Latest", marker='s')

ax.set_title(f"{selected_spread} vs 3M Flys Average", fontsize=14)
ax.set_xlabel("Date")
ax.set_ylabel("Price")
ax.legend()
ax.grid(alpha=0.3)
st.pyplot(fig)

# Summary tables (static tables with prices and dates)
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

# Details
st.markdown(f"""
**Fly components used for averaging:**  
{', '.join(fly_cols)}  

**Interpretation:**  
- Green = Spread > Fly (positive deviation)  
- Red = Spread < Fly (negative deviation)  
- Tables above show the exact dates and prices of highs, lows, and the most recent observations.
""")
