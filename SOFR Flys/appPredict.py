import streamlit as st
import pandas as pd
import statsmodels.api as sm

# Load Excel Data
@st.cache_data
def load_data():
    df = pd.read_excel("nssCheck1 Live.xlsx", sheet_name="sofrHistoric")
    df = df.dropna(how="all")
    df = df.set_index("Date")
    return df

# Regression Function
def run_regression(df, base_fly):
    fly_columns = df.columns.tolist()
    if base_fly not in fly_columns:
        st.error("Selected fly not found in data.")
        return None

    base_index = fly_columns.index(base_fly)
    selected_columns = fly_columns[max(0, base_index - 1):]

    results = []
    for target_fly in selected_columns:
        if target_fly == base_fly:
            continue
        combined_df = df[[base_fly, target_fly]].dropna()

        # Skip if target fly has no variation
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
                "Std Error": std_error
            })
        except Exception as e:
            st.error(f"Regression failed for {target_fly}: {e}")
            continue

    if results:
        return pd.DataFrame(results)
    else:
        st.error("No regressions could be completed.")
        return None


# Streamlit UI
st.title("SOFR Fly Curve Regression App")

df = load_data()
fly_options = df.columns.tolist()
selected_fly = st.selectbox("Select the base fly:", fly_options)

if selected_fly:
    regression_df = run_regression(df, selected_fly)
    if regression_df is not None:
        st.subheader(f"Regression Results using {selected_fly} as base fly")
        st.dataframe(regression_df)

        current_price = st.number_input(f"Enter live price for {selected_fly}", value=0.0, step=0.01)

        if st.button("Predict Curve"):
            regression_df["Predicted Price"] = regression_df["Coef"] * current_price + regression_df["Intercept"]
            regression_df["Upper Bound"] = regression_df["Predicted Price"] + 0.3 * regression_df["Std Error"]
            regression_df["Lower Bound"] = regression_df["Predicted Price"] - 0.3 * regression_df["Std Error"]
            st.subheader("Predicted Prices with Std Error Bounds")
            st.dataframe(regression_df[["Target Fly", "Predicted Price", "Lower Bound", "Upper Bound"]])

            st.line_chart(regression_df.set_index("Target Fly")[["Predicted Price", "Upper Bound", "Lower Bound"]])
            st.download_button(
                label="Download Results as CSV",
                data=regression_df.to_csv(index=False),
                file_name='regression_results.csv',
                mime='text/csv'
            )

