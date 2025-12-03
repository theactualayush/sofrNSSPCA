import streamlit as st
import pandas as pd
import statsmodels.api as sm
from datetime import datetime, timedelta

# Load Excel Data
@st.cache_data
def load_data():
    df = pd.read_excel("nssCheck1 Live.xlsx", sheet_name="sofrHistoric")
    df = df.dropna(how="all")
    df = df.set_index("Date")
    df.index = pd.to_datetime(df.index)  # Ensure datetime index
    return df

# Rolling Regression Function
def run_rolling_regression(df, base_fly, window_days=45):
    """
    Perform rolling regression using the most recent window_days of data
    """
    fly_columns = df.columns.tolist()
    if base_fly not in fly_columns:
        st.error("Selected fly not found in data.")
        return None, None

    # Get the most recent date and calculate window start
    end_date = df.index.max()
    start_date = end_date - timedelta(days=window_days)
    
    # Filter data for the rolling window
    rolling_df = df.loc[start_date:end_date]
    
    st.info(f"Using data from {start_date.date()} to {end_date.date()} ({len(rolling_df)} observations)")
    
    base_index = fly_columns.index(base_fly)
    selected_columns = fly_columns[max(0, base_index - 1):]

    results = []
    for target_fly in selected_columns:
        if target_fly == base_fly:
            continue
        
        combined_df = rolling_df[[base_fly, target_fly]].dropna()

        # Skip if insufficient data or no variation
        if len(combined_df) < 10:
            print(f"Skipping {target_fly} - insufficient data in window ({len(combined_df)} observations).")
            continue
            
        if combined_df[target_fly].nunique() < 2:
            print(f"Skipping {target_fly} due to no variation.")
            continue

        try:
            X_clean = sm.add_constant(combined_df[[base_fly]])
            y_clean = combined_df[target_fly]

            model = sm.OLS(y_clean, X_clean).fit()
            std_error = (model.mse_resid ** 0.5)

            results.append({
                "Target Fly": target_fly,
                "Coef": model.params[base_fly],
                "Intercept": model.params["const"],
                "R2": model.rsquared,
                "Std Error": std_error,
                "Observations": len(combined_df)
            })
        except Exception as e:
            st.error(f"Regression failed for {target_fly}: {e}")
            continue

    if results:
        return pd.DataFrame(results), rolling_df
    else:
        st.error("No regressions could be completed.")
        return None, None


# Alternative: True Rolling Regression (calculates coefficients over time)
def calculate_rolling_coefficients(df, base_fly, target_fly, window_days=45):
    """
    Calculate rolling regression coefficients over time
    Returns a dataframe with date, coefficient, and intercept for each window
    """
    combined_df = df[[base_fly, target_fly]].dropna()
    
    # Calculate rolling regression
    rolling_results = []
    
    for i in range(window_days, len(combined_df)):
        window_data = combined_df.iloc[i-window_days:i]
        
        if window_data[target_fly].nunique() < 2:
            continue
            
        try:
            X = sm.add_constant(window_data[[base_fly]])
            y = window_data[target_fly]
            model = sm.OLS(y, X).fit()
            
            rolling_results.append({
                'Date': combined_df.index[i],
                'Coefficient': model.params[base_fly],
                'Intercept': model.params['const'],
                'R2': model.rsquared
            })
        except:
            continue
    
    return pd.DataFrame(rolling_results)


# Streamlit UI
st.title("SOFR Fly Rolling Regression App")

df = load_data()
fly_options = df.columns.tolist()

# Add window size selector
window_days = st.slider("Select rolling window (days):", min_value=20, max_value=90, value=45, step=5)

selected_fly = st.selectbox("Select the base fly:", fly_options)

# Add regression mode selector
regression_mode = st.radio(
    "Select regression mode:",
    ["Pricing Mode (Most Recent Window)", "Analysis Mode (Rolling Over Time)"]
)

if selected_fly:
    if regression_mode == "Pricing Mode (Most Recent Window)":
        # Original functionality with rolling window
        regression_df, rolling_data = run_rolling_regression(df, selected_fly, window_days)
        
        if regression_df is not None:
            st.subheader(f"Regression Results using {selected_fly} as base fly (Last {window_days} days)")
            st.dataframe(regression_df.style.format({
                'Coef': '{:.6f}',
                'Intercept': '{:.6f}',
                'R2': '{:.4f}',
                'Std Error': '{:.6f}'
            }))

            st.divider()
            st.subheader("📊 Price Prediction")
            
            # Price input in columns for better layout
            col1, col2 = st.columns([2, 1])
            
            with col1:
                current_price = st.number_input(
                    f"Enter live price for {selected_fly}:",
                    value=0.0,
                    step=0.001,
                    format="%.4f",
                    help="Enter the current market price for the base fly"
                )
            
            with col2:
                confidence_multiplier = st.number_input(
                    "Std Error Multiplier:",
                    value=0.3,
                    step=0.1,
                    format="%.1f",
                    help="Multiplier for standard error bounds (e.g., 0.3 = 30% of std error)"
                )

            if st.button("🔮 Predict Target Fly Prices", type="primary"):
                # Calculate predicted prices
                regression_df["Predicted Price"] = (
                    regression_df["Coef"] * current_price + regression_df["Intercept"]
                )
                regression_df["Upper Bound"] = (
                    regression_df["Predicted Price"] + confidence_multiplier * regression_df["Std Error"]
                )
                regression_df["Lower Bound"] = (
                    regression_df["Predicted Price"] - confidence_multiplier * regression_df["Std Error"]
                )
                regression_df["Range Width"] = regression_df["Upper Bound"] - regression_df["Lower Bound"]
                
                st.success(f"✅ Predictions generated based on {selected_fly} = {current_price:.4f}")
                
                st.subheader("Predicted Prices with Confidence Bounds")
                
                # Display results with better formatting
                display_df = regression_df[[
                    "Target Fly", "Predicted Price", "Lower Bound", "Upper Bound", 
                    "Range Width", "R2", "Observations"
                ]].copy()
                
                st.dataframe(
                    display_df.style.format({
                        'Predicted Price': '{:.4f}',
                        'Lower Bound': '{:.4f}',
                        'Upper Bound': '{:.4f}',
                        'Range Width': '{:.4f}',
                        'R2': '{:.4f}'
                    }).background_gradient(subset=['R2'], cmap='RdYlGn', vmin=0, vmax=1),
                    use_container_width=True
                )
                
                # Visualization
                st.subheader("📈 Price Predictions Visualization")
                chart_df = regression_df.set_index("Target Fly")[["Predicted Price", "Upper Bound", "Lower Bound"]]
                st.line_chart(chart_df)
                
                # Summary statistics
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Average R²", f"{regression_df['R2'].mean():.4f}")
                with col2:
                    st.metric("Avg Range Width", f"{regression_df['Range Width'].mean():.4f}")
                with col3:
                    st.metric("Total Target Flies", len(regression_df))
                
                # Download button
                st.divider()
                csv_data = regression_df.to_csv(index=False)
                st.download_button(
                    label="⬇️ Download Prediction Results (CSV)",
                    data=csv_data,
                    file_name=f'predictions_{selected_fly}_{current_price:.4f}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv',
                    mime='text/csv'
                )
    
    else:
        # Rolling coefficients over time
        st.subheader(f"Rolling Regression Coefficients Over Time (Base: {selected_fly})")
        
        target_fly = st.selectbox("Select target fly for rolling analysis:", 
                                  [col for col in fly_options if col != selected_fly])
        
        if target_fly:
            rolling_coef_df = calculate_rolling_coefficients(df, selected_fly, target_fly, window_days)
            
            if not rolling_coef_df.empty:
                st.line_chart(rolling_coef_df.set_index('Date')[['Coefficient']], height=300)
                st.caption("Coefficient Evolution Over Time")
                
                st.line_chart(rolling_coef_df.set_index('Date')[['R2']], height=300)
                st.caption("R² Evolution Over Time")
                
                st.subheader("Recent Coefficient Statistics")
                recent_stats = rolling_coef_df.tail(20).describe()
                st.dataframe(recent_stats)
                
                # Add pricing based on most recent coefficients
                st.divider()
                st.subheader("📊 Price Prediction (Using Most Recent Coefficients)")
                
                latest_coef = rolling_coef_df.iloc[-1]
                st.info(f"Using coefficients from: {latest_coef['Date'].date()}")
                
                col1, col2 = st.columns(2)
                with col1:
                    st.metric("Latest Coefficient", f"{latest_coef['Coefficient']:.6f}")
                with col2:
                    st.metric("Latest R²", f"{latest_coef['R2']:.4f}")
                
                base_price = st.number_input(
                    f"Enter live price for {selected_fly}:",
                    value=0.0,
                    step=0.001,
                    format="%.4f"
                )
                
                if st.button("Calculate Target Price"):
                    predicted = latest_coef['Coefficient'] * base_price + latest_coef['Intercept']
                    st.success(f"Predicted price for {target_fly}: **{predicted:.4f}**")
                    st.caption(f"Formula: {predicted:.4f} = {latest_coef['Coefficient']:.6f} × {base_price:.4f} + {latest_coef['Intercept']:.6f}")
                
                st.download_button(
                    label="⬇️ Download Rolling Coefficients (CSV)",
                    data=rolling_coef_df.to_csv(index=False),
                    file_name=f'rolling_coef_{selected_fly}_to_{target_fly}.csv',
                    mime='text/csv'
                )