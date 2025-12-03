import pandas as pd
import statsmodels.api as sm
import openpyxl

# Load data
file_path = "nssCheck1 Live.xlsx"
df = pd.read_excel(file_path, sheet_name="sofrHistoric")
df = df.dropna(how="all")
df = df.set_index("Date")

tolerance = 0.5
output_path = "sofr_regression_all_flies.xlsx"

fly_columns = df.columns.tolist()

all_results = []
all_regression_summaries = []

# Loop over each fly as base fly
for base_fly in fly_columns:
    base_index = fly_columns.index(base_fly)
    # Select 1 before + all after
    selected_flies = []
    if base_index > 0:
        selected_flies.append(fly_columns[base_index - 1])
    selected_flies += fly_columns[base_index:]

    X = df[[base_fly]]

    for target_fly in selected_flies:
        if target_fly == base_fly:
            continue

        y = df[target_fly]
        combined_df = pd.concat([X, y], axis=1).dropna()
        X_clean = sm.add_constant(combined_df[[base_fly]])
        y_clean = combined_df[target_fly]

        model = sm.OLS(y_clean, X_clean).fit()
        std_error = (model.mse_resid ** 0.5)

        # Store regression summary
        all_regression_summaries.append({
            "Base Fly": base_fly,
            "Target Fly": target_fly,
            "Coef": model.params[base_fly],
            "Intercept": model.params["const"],
            "R2": model.rsquared,
            "Std Error": std_error
        })

        # Calculate predicted prices
        preds = model.predict(sm.add_constant(df[[base_fly]]))

        # Calculate differences and days to target
        for date, actual_price in df[target_fly].items():
            if pd.isna(actual_price) or pd.isna(preds.loc[date]):
                continue
            pred_price = preds.loc[date]
            diff = abs(pred_price - actual_price)
            if diff <= tolerance:
                days_to_target = 0
            else:
                # Find when it comes within tolerance
                future_dates = df.loc[date:].index
                days_to_target = None
                for i, future_date in enumerate(future_dates):
                    future_diff = abs(preds.loc[future_date] - df.loc[future_date, target_fly])
                    if future_diff <= tolerance:
                        days_to_target = i
                        break

            all_results.append({
                "Date": date,
                "Base Fly": base_fly,
                "Target Fly": target_fly,
                "Predicted Price": pred_price,
                "Actual Price": actual_price,
                "Within Tolerance": diff <= tolerance,
                "Days To Target": days_to_target
            })

# Convert to DataFrames
results_df = pd.DataFrame(all_results)
regression_df = pd.DataFrame(all_regression_summaries)

# Save to Excel
with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    results_df.to_excel(writer, sheet_name="Predicted vs Actual", index=False)
    regression_df.to_excel(writer, sheet_name="Regression Summary", index=False)

print(f"Results saved to {output_path}")
