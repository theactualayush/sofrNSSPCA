import streamlit as st
import pandas as pd
import statsmodels.api as sm

# Load Excel Data
@st.cache_data
def load_data():
    df = pd.read_excel("sr1ZQ Check.xlsx")
    df = df.dropna(how="all")
    df = df.set_index("Date")
    return df

# Regression Function
def run_regression(df, base_spread):
    spread_columns = df.columns.tolist()
    if base_spread not in spread_columns:
        st.error("Selected spread not found in data.")
        return None

    base_index = spread_columns.index(base_spread)
    selected_columns = spread_columns[max(0, base_index - 1):]

    results = []
    for target_spread in selected_columns:
        if target_spread == base_spread:
            continue
        combined_df = df[[base_spread, target_spread]].dropna()

        # Skip if target spread has no variation
        if combined_df[target_spread].nunique() < 2:
            continue

        try:
            X_clean = sm.add_constant(combined_df[[base_spread]])
            y_clean = combined_df[target_spread]

            model = sm.OLS(y_clean, X_clean).fit()
            std_error = (model.mse_resid ** 0.5)

            results.append({
                "Target Spread": target_spread,
                "Coef": model.params[base_spread],
                "Intercept": model.params["const"],
                "R2": model.rsquared,
                "Std Error": std_error
            })
        except Exception as e:
            st.error(f"Regression failed for {target_spread}: {e}")
            continue

    if results:
        return pd.DataFrame(results)
    else:
        st.error("No regressions could be completed.")
        return None

# Streamlit UI
st.title("SR1-ZQ Spread Regression App")

df = load_data()
spread_options = df.columns.tolist()
selected_spread = st.selectbox("Select the base spread:", spread_options)

if selected_spread:
    regression_df = run_regression(df, selected_spread)
    if regression_df is not None:
        st.subheader(f"Regression Results using {selected_spread} as base spread")
        st.dataframe(regression_df)

        current_price = st.number_input(f"Enter live price for {selected_spread}", value=0.0, step=0.01)

        if st.button("Predict Curve"):
            regression_df["Predicted Price"] = regression_df["Coef"] * current_price + regression_df["Intercept"]
            regression_df["Upper Bound"] = regression_df["Predicted Price"] + 0.3 * regression_df["Std Error"]
            regression_df["Lower Bound"] = regression_df["Predicted Price"] - 0.3 * regression_df["Std Error"]
            
            st.subheader("Predicted Spread Prices with Std Error Bounds")
            st.dataframe(regression_df[["Target Spread", "Predicted Price", "Lower Bound", "Upper Bound"]])

            st.line_chart(regression_df.set_index("Target Spread")[["Predicted Price", "Upper Bound", "Lower Bound"]])
            st.download_button(
                label="Download Results as CSV",
                data=regression_df.to_csv(index=False),
                file_name='sr1_zq_regression_results.csv',
                mime='text/csv'
            )
