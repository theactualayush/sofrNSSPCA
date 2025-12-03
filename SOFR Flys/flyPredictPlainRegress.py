import numpy as np
import pandas as pd
from scipy.interpolate import UnivariateSpline   # or use sklearn PCA

# F: pandas Series of curve values indexed by tenor in years (sorted)
def central_fly(F):
    # returns flies for i = 1 .. n-2
    f = F.values
    flies = f[:-2] - 2*f[1:-1] + f[2:]
    tenors = F.index[1:-1]
    return pd.Series(flies, index=tenors)

# Example usage
F = pd.Series([100.0, 98.0, 97.0, 96.8], index=[0.25, 0.5, 0.75, 1.0])  # tenors in years
flies = central_fly(F)

# Fit a spline to get smooth curve
spline = UnivariateSpline(F.index.values, F.values, k=3, s=1e-4)
F_hat = pd.Series(spline(F.index.values), index=F.index)
flies_hat = central_fly(F_hat)

residuals = flies - flies_hat

# z-scores with historical window (assume hist_resid_df is a DataFrame of past residuals, columns = tenors)
# z = (current - hist_mean)/hist_std
