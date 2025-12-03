import streamlit as st
import pandas as pd
from sklearn.linear_model import LinearRegression
import matplotlib.pyplot as plt

# Load Excel Data
@st.cache_data
def load_data():
    df = pd.read_excel("nssCheck1 Live.xlsx", sheet_name="sofrHistoric")
    df = df.dropna(how="all")
    return df

# Regression Function
def run_regression(df, reference_fly):
    fly_columns = df.columns.dropna()[1:]  # assuming first column is date

    if reference_fly not in fly_columns:
        st.error("Selected fly not found in data.")
        return None

    ref_idx = fly_columns.get_loc(reference_fly)
    relevant_flies = fly_columns[max(0, ref_idx - 1):]

    df_filtered = df[relevant_flies].dropna()
    X = df_filtered[[reference_fly]].values

    results = []
    for fly in relevant_flies:
        if fly == reference_fly:
            continue
        y = df_filtered[fly].values
        model = LinearRegression().fit(X, y)
        results.append({
            "Target Fly": fly,
            "Coef": model.coef_[0],
            "Intercept": model.intercept_,
            "R2": model.score(X, y),
            "Std Error": (model.mse_resid ** 0.5)
        })
    return pd.DataFrame(results)

# Streamlit UI
st.title("SOFR Fly Curve Regression App")

df = load_data()
fly_options = df.columns.dropna()[1:]  # assuming first column is date
selected_fly = st.selectbox("Select the base fly:", fly_options)

if selected_fly:
    regression_df = run_regression(df, selected_fly)
    if regression_df is not None:
        st.subheader(f"Regression Results using {selected_fly} as base fly")
        st.dataframe(regression_df)

        current_price = st.number_input(f"Enter live price for {selected_fly}", value=0.0, step=0.01)

        if st.button("Predict Curve"):
            regression_df["Predicted Price"] = regression_df["Coef"] * current_price + regression_df["Intercept"]
            base_df = pd.DataFrame({
                "Target Fly": [selected_fly],
                "Predicted Price": [current_price]
            })
            full_prediction = pd.concat([base_df, regression_df[["Target Fly", "Predicted Price"]]], ignore_index=True)
            st.subheader("Predicted Prices")
            st.dataframe(full_prediction)

# Optional plot
            st.subheader("Regression Coefficients")
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.bar(regression_df["Target Fly"], regression_df["Coef"])
            ax.set_title(f"Sensitivity of Flies to {selected_fly}")
            ax.set_ylabel("Regression Coefficient")
            ax.tick_params(axis='x', rotation=45)
            ax.grid(True)
            st.pyplot(fig)
