import pandas as pd
import statsmodels.api as sm

# 1. Load Data
df = pd.read_excel("sr1ZQ Check.xlsx")
df = df.dropna(how="all")
df = df.set_index("Date")

# 2. Select base spread
base_spread = "S1RFF3"   # <-- change this to your actual column name

# 3. Regression Function
def run_regression(df, base_spread, live_price=None):
    spread_columns = df.columns.tolist()
    if base_spread not in spread_columns:
        raise ValueError(f"{base_spread} not found in data")

    results = []
    for target_spread in spread_columns:
        if target_spread == base_spread:
            continue

        combined_df = df[[base_spread, target_spread]].dropna()

        if combined_df[target_spread].nunique() < 2:
            continue

        X = sm.add_constant(combined_df[[base_spread]])
        y = combined_df[target_spread]
        model = sm.OLS(y, X).fit()
        std_error = (model.mse_resid ** 0.5)

        row = {
            "Target Spread": target_spread,
            "Coef": model.params[base_spread],
            "Intercept": model.params["const"],
            "R2": model.rsquared,
            "Std Error": std_error
        }

        if live_price is not None:
            predicted = row["Coef"] * live_price + row["Intercept"]
            row["Predicted Price"] = predicted
            row["Upper Bound"] = predicted + 0.3 * std_error
            row["Lower Bound"] = predicted - 0.3 * std_error

        results.append(row)

    return pd.DataFrame(results)

# 4. Run regression
live_price_input = -5.0   # <-- put today’s live price here if you want predictions
regression_df = run_regression(df, base_spread, live_price=live_price_input)

# 5. Export to Excel
output_file = "sr1_zq_regression_results.xlsx"
regression_df.to_excel(output_file, index=False)
print(f"Results exported to {output_file}")
