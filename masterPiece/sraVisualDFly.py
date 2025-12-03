import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

# Load Excel data
spread_df = pd.read_excel("sraUpdated.xlsx", sheet_name="12-Month Spreads", index_col="Timestamp")
dfly_df = pd.read_excel("sraUpdated.xlsx", sheet_name="3-Month DFlys", index_col="Timestamp")

# Ensure index is datetime and sort
spread_df.index = pd.to_datetime(spread_df.index)
dfly_df.index = pd.to_datetime(dfly_df.index)
spread_df = spread_df.sort_index()
dfly_df = dfly_df.sort_index()

st.title("12-Month Spread vs 3-Month DFlys Dashboard")

spread_names = spread_df.columns.tolist()
selected_spread = st.selectbox("Select 12-Month Spread:", spread_names)

# Get column index
idx = spread_names.index(selected_spread)
dfly_cols = dfly_df.columns[idx:idx+2]
dfly_avg = dfly_df[dfly_cols].mean(axis=1)
spread_series = spread_df[selected_spread]

# Get the most recent date explicitly
latest_date = spread_series.index.max()

# Current values using the latest date
current_spread = spread_series.loc[latest_date]
current_dfly = dfly_avg.loc[latest_date]
current_date = latest_date.strftime('%Y-%m-%d')

# Display current values prominently
col1, col2, col3 = st.columns(3)
with col1:
    st.metric(label="📅 Current Date", value=current_date)
with col2:
    st.metric(label="📊 12-Month Spread", value=f"{current_spread:.2f}")
with col3:
    st.metric(label="🦋 3-Month DFly Avg", value=f"{current_dfly:.2f}")

# Stats
spread_high, spread_low = spread_series.max(), spread_series.min()
spread_high_date, spread_low_date = (
    spread_series.idxmax().strftime('%Y-%m-%d'),
    spread_series.idxmin().strftime('%Y-%m-%d')
)

dfly_high, dfly_low = dfly_avg.max(), dfly_avg.min()
dfly_high_date, dfly_low_date = (
    dfly_avg.idxmax().strftime('%Y-%m-%d'),
    dfly_avg.idxmin().strftime('%Y-%m-%d')
)

# Plot
fig, ax1 = plt.subplots(figsize=(11, 6))
ax2 = ax1.twinx()  # Secondary Y-axis

# First, plot both lines to establish the axis limits
line1, = ax1.plot(spread_series, color='blue', linewidth=1.8, label=f"{selected_spread} Spread", zorder=5)
line2, = ax2.plot(dfly_avg, color='orange', linewidth=1.8, label="3-Month DFly Avg", zorder=5)

# Get the axis limits after plotting
ax1.set_ylabel("12-Month Spread", color='blue', fontsize=11, fontweight='bold')
ax1.tick_params(axis='y', labelcolor='blue')
ax2.set_ylabel("3-Month DFly Avg", color='orange', fontsize=11, fontweight='bold')
ax2.tick_params(axis='y', labelcolor='orange')

# Force draw to get correct axis limits
fig.canvas.draw()

# Now transform dfly_avg from ax2 coordinates to ax1 coordinates for filling
def transform_ax2_to_ax1(y_ax2_values):
    """Transform y values from ax2 scale to ax1 scale"""
    ax1_min, ax1_max = ax1.get_ylim()
    ax2_min, ax2_max = ax2.get_ylim()
    normalized = (y_ax2_values - ax2_min) / (ax2_max - ax2_min)
    return ax1_min + normalized * (ax1_max - ax1_min)

# Transform dfly_avg to ax1's coordinate system
dfly_transformed = transform_ax2_to_ax1(dfly_avg.values)
dfly_transformed_series = pd.Series(dfly_transformed, index=dfly_avg.index)

# Fill between spread and transformed dfly
ax1.fill_between(spread_series.index, spread_series, dfly_transformed_series,
                 where=(spread_series >= dfly_transformed_series), color='green', alpha=0.25, interpolate=True, zorder=2)
ax1.fill_between(spread_series.index, spread_series, dfly_transformed_series,
                 where=(spread_series < dfly_transformed_series), color='red', alpha=0.25, interpolate=True, zorder=2)

# Highlights
ax1.scatter(spread_series.idxmax(), spread_high, color='blue', s=80, zorder=10, edgecolors='white', linewidths=1.5)
ax1.scatter(spread_series.idxmin(), spread_low, color='navy', s=80, zorder=10, edgecolors='white', linewidths=1.5)

ax2.scatter(dfly_avg.idxmax(), dfly_high, color='orange', s=80, marker='^', zorder=10, edgecolors='white', linewidths=1.5)
ax2.scatter(dfly_avg.idxmin(), dfly_low, color='darkorange', s=80, marker='v', zorder=10, edgecolors='white', linewidths=1.5)

# Axis styling
ax1.set_title(f"{selected_spread} vs 3-Month DFlys Average", fontsize=14, fontweight='bold', pad=20)
ax1.grid(alpha=0.3, zorder=0)
fig.tight_layout()

# Show both legends
lines = [line1, line2]
labels = [line1.get_label(), line2.get_label()]
ax1.legend(lines, labels, loc="upper left", framealpha=0.9)

st.pyplot(fig)

# Summary Tables
st.subheader("Summary Statistics")

spread_table = pd.DataFrame({
    "Event": ["Highest", "Lowest"],
    "Date": [spread_high_date, spread_low_date],
    "Price": [f"{spread_high:.2f}", f"{spread_low:.2f}"]
})

dfly_table = pd.DataFrame({
    "Event": ["Highest", "Lowest"],
    "Date": [dfly_high_date, dfly_low_date],
    "Price": [f"{dfly_high:.2f}", f"{dfly_low:.2f}"]
})

col1, col2 = st.columns(2)
with col1:
    st.markdown("### 12-Month Spread")
    st.table(spread_table)

with col2:
    st.markdown("### 3-Month DFly Average")
    st.table(dfly_table)

st.markdown(f"""
**DFly components used for averaging:**  
{', '.join(dfly_cols)}  

**Interpretation:**  
- 🟢 **Green** = Spread > DFly Average (spread trading rich)
- 🔴 **Red** = Spread < DFly Average (spread trading cheap)  
- **Left Y-axis** (Blue): 12-Month Spread  
- **Right Y-axis** (Orange): 3-Month DFly Average  
""")

# Regression Analysis Section
st.subheader("📈 Regression Analysis")

# Align data and remove NaN values
combined_df = pd.DataFrame({
    'Spread': spread_series,
    'DFly_Avg': dfly_avg
}).dropna()

X = combined_df['DFly_Avg'].values
y = combined_df['Spread'].values

# Perform linear regression
slope, intercept, r_value, p_value, std_err = stats.linregress(X, y)
r_squared = r_value ** 2

# Calculate predicted values and residuals
y_pred = slope * X + intercept
residuals = y - y_pred

# Create regression plot
fig2, (ax3, ax4) = plt.subplots(1, 2, figsize=(12, 5))

# Scatter plot with regression line
ax3.scatter(X, y, alpha=0.5, s=30, color='steelblue', edgecolors='none')
ax3.plot(X, y_pred, color='red', linewidth=2, label=f'y = {slope:.4f}x + {intercept:.4f}')
ax3.set_xlabel('3-Month DFly Average', fontsize=11, fontweight='bold')
ax3.set_ylabel('12-Month Spread', fontsize=11, fontweight='bold')
ax3.set_title('Spread vs DFly Regression', fontsize=12, fontweight='bold')
ax3.legend(framealpha=0.9)
ax3.grid(alpha=0.3)

# Residuals plot
ax4.scatter(y_pred, residuals, alpha=0.5, s=30, color='coral', edgecolors='none')
ax4.axhline(y=0, color='black', linestyle='--', linewidth=1)
ax4.set_xlabel('Fitted Values', fontsize=11, fontweight='bold')
ax4.set_ylabel('Residuals', fontsize=11, fontweight='bold')
ax4.set_title('Residual Plot', fontsize=12, fontweight='bold')
ax4.grid(alpha=0.3)

fig2.tight_layout()
st.pyplot(fig2)

# Regression statistics
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("R-squared", f"{r_squared:.4f}")
with col2:
    st.metric("Slope", f"{slope:.4f}")
with col3:
    st.metric("Intercept", f"{intercept:.4f}")
with col4:
    st.metric("P-value", f"{p_value:.4e}")

st.markdown(f"""
**Regression Interpretation:**
- **R-squared ({r_squared:.4f})**: Proportion of variance in the spread explained by DFly average ({r_squared*100:.2f}%)
- **Slope ({slope:.4f})**: For every 1-unit increase in DFly average, spread changes by {slope:.4f} units
- **P-value ({p_value:.4e})**: Statistical significance of the relationship (< 0.05 is significant)
- **Residuals**: Deviations from the regression line; patterns suggest model improvements needed
""")

# Price Prediction Tool
st.subheader("🔮 Implied DFly Calculator")
st.markdown("Enter a 12-Month Spread price to calculate the implied 3-Month DFly Average based on the regression model:")

user_spread_price = st.number_input(
    "Enter 12-Month Spread Price:",
    value=float(current_spread),
    step=0.01,
    format="%.2f"
)

# Calculate implied DFly from spread using inverse regression
# y = slope * x + intercept => x = (y - intercept) / slope
implied_dfly = (user_spread_price - intercept) / slope

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Input Spread Price", f"{user_spread_price:.2f}")
with col2:
    st.metric("Implied DFly Average", f"{implied_dfly:.2f}")
with col3:
    difference = implied_dfly - current_dfly
    st.metric("vs Current DFly", f"{implied_dfly:.2f}", delta=f"{difference:.2f}")

st.info(f"💡 Based on the regression model, a 12-Month Spread price of **{user_spread_price:.2f}** implies a 3-Month DFly Average of **{implied_dfly:.2f}**")