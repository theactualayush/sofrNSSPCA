import pandas as pd
import statsmodels.api as sm

# 1. Read dataset
df = pd.read_excel("sofrModelv1.xlsx")
df['Date'] = pd.to_datetime(df['Date'])
df = df.sort_values('Date')

# 2. Optional: add calendar dummies
df['MonthEnd'] = (df['Date'] + pd.offsets.BMonthEnd(0) == df['Date']).astype(int)
df['QuarterEnd'] = df['Date'].dt.is_quarter_end.astype(int)

# 3. Choose predictors (no lags)
predictors = [
    'GC', 'ON RRP Balance', 'DTB4Wk',
    'MonthEnd', 'QuarterEnd'
]

X = df[predictors]
y = df['SOFR']
# Remove rows where y or any predictor is NaN or infinite
df = df.replace([float('inf'), float('-inf')], pd.NA)
df = df.dropna(subset=predictors + ['SOFR'])

# Rebuild X and y
X = df[predictors]
y = df['SOFR']
X = sm.add_constant(X)

# 4. Add constant for regression
X = sm.add_constant(X)

# 5. Fit OLS model
model = sm.OLS(y, X).fit()

# 6. Show results
print(model.summary())
