import pandas as pd
import numpy as np
from scipy.optimize import minimize
import matplotlib.pyplot as plt

# Load Data
file_path = "nssCheck1 Live.xlsx"
df = pd.read_excel(file_path, sheet_name="sofrVWAP")

# Calculate yield and maturity
df["Yield"] = (100 - df["VWAP"])
df["T"] = df["MidDate"] / 12  # Convert months to years (if MidDate is in months)
df = df.sort_values(by="T").reset_index(drop=True)

# NSS Model
def nss(t, beta0, beta1, beta2, beta3, tau1, tau2):
    t = np.array(t)
    term1 = beta0
    term2 = beta1 * ((1 - np.exp(-t / tau1)) / (t / tau1))
    term3 = beta2 * (((1 - np.exp(-t / tau1)) / (t / tau1)) - np.exp(-t / tau1))
    term4 = beta3 * (((1 - np.exp(-t / tau2)) / (t / tau2)) - np.exp(-t / tau2))
    return term1 + term2 + term3 + term4

def objective(params, t, y_obs):
    return np.sum((nss(t, *params) - y_obs) ** 2)

# Fit NSS Curve
initial_guess = [0.04, -0.02, 0.02, 0.01, 1.0, 3.0]
result = minimize(objective, initial_guess, args=(df['T'], df['Yield']), method='L-BFGS-B')
params = result.x

# Apply model
df['NSS'] = nss(df['T'], *params)
df['Residual'] = df['Yield'] - df['NSS']
df["NSS Price"] = 100 - df['NSS']  # Convert NSS yield to price
df["Price"] = 100 - df['Yield']  # Convert market yield to price
# --- 3-Month Butterflies ---
fly_data = []

for i in range(len(df) - 2):  # loop over 3-contract windows
    near = df.iloc[i]
    belly = df.iloc[i + 1]
    far = df.iloc[i + 2]

    fly_market = 2 * belly['Price'] - near['Price'] - far['Price']
    fly_nss = 2 * belly['NSS Price'] - near['NSS Price'] - far['NSS Price']
    fly_residual = fly_market - fly_nss

    fly_data.append({
        'Near': near['SOFR'],
        'Belly': belly['SOFR'],
        'Far': far['SOFR'],
        'T_Belly': belly['T'],
        'Fly_Market': fly_market,
        'Fly_NSS': fly_nss,
        'Fly_Residual': fly_residual
    })

fly_df = pd.DataFrame(fly_data)

# --- Plot Yield Curve ---
t_grid = np.linspace(0.1, df['T'].max() + 1, 100)
fitted_curve = nss(t_grid, *params)

plt.figure(figsize=(10, 6))
plt.plot(df['T'], df['Price'], 'o', label='Market (Implied)')
#plt.plot(t_grid, fitted_curve, '-', label='NSS Fit')
plt.plot(df['T'], df['NSS Price'], 'x', label='NSS Price', color='orange')
#plt.axhline(100, color='gray', linestyle='--', label='Par Price (100)')
plt.xlabel('Maturity (Years)')
plt.ylabel('SOFR Implied Yield')
plt.title('Nelson-Siegel-Svensson Fit to SOFR Futures')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()


print(df[['SOFR', 'T', 'Yield', 'NSS', 'Residual', 'NSS Price', 'Price']])
# --- Output Fly Table ---
print(fly_df)

# Plot Fly Residuals
plt.figure(figsize=(10, 4))
plt.plot(fly_df['Fly_Market'], marker='o', label='Market Fly', color='blue')
plt.plot(fly_df['Fly_NSS'], marker='_', label='NSS Fly', color='red')
plt.axhline(0, color='gray', linestyle='--')
plt.title("3-Month Butterfly Residuals (Market - NSS)")
plt.xlabel("Belly Maturity (Years)")
plt.ylabel("Fly Residual")
plt.grid(True)
plt.tight_layout()
plt.show()