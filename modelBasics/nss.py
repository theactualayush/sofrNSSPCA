import pandas as pd
import numpy as np
from scipy.optimize import minimize
import matplotlib.pyplot as plt
from datetime import datetime

file_path = "nssCheck1 Live.xlsx"
df = pd.read_excel(file_path, sheet_name="sofrVWAP")

df["Yield"] = (100-df["VWAP"]) / 100

df["T"] = df["MidDate"]/12



def nss(t, beta0, beta1, beta2, beta3, tau1, tau2):
    t = np.array(t)
    term1 = beta0
    term2 = beta1 * ((1 - np.exp(-t / tau1)) / (t / tau1))
    term3 = beta2 * (((1 - np.exp(-t / tau1)) / (t / tau1)) - np.exp(-t / tau1))
    term4 = beta3 * (((1 - np.exp(-t / tau2)) / (t / tau2)) - np.exp(-t / tau2))
    return term1 + term2 + term3 + term4

# Objective function: minimize residuals
def objective(params, t, y_obs):
    return np.sum((nss(t, *params) - y_obs)**2)

### STEP 4: Run Optimization ###
# Initial guesses for beta0, beta1, beta2, beta3, tau1, tau2
initial_guess = [0.01, 0.01, 0.01, 0.01, 1.0, 1.0]

result = minimize(objective, initial_guess, args=(df['T'], df['Yield']), method='L-BFGS-B')

params = result.x
df['NSS'] = nss(df['T'], *params)
df['Residual'] = df['Yield'] - df['NSS']

### STEP 5: Plot the Fit ###
t_grid = np.linspace(0.1, df['T'].max() + 1, 100)
fitted_curve = nss(t_grid, *params)

plt.figure(figsize=(10,6))
plt.plot(df['T'], df['Yield'], 'o', label='Market (Implied)')
plt.plot(t_grid, fitted_curve, '-', label='NSS Fit')
plt.xlabel('Maturity (Years)')
plt.ylabel('SOFR Implied Yield')
plt.title('Nelson-Siegel-Svensson Fit to SOFR Futures')
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()

### STEP 6: Output Table (Optional) ###
print(df[['SOFR', 'T', 'Yield', 'NSS', 'Residual']])