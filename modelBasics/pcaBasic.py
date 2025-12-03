import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
import matplotlib.pyplot as plt

# Example data: rows = dates, columns = maturities (1Y, 2Y, 5Y)
X = np.array([
    [4.00, 4.10, 4.20],  # Flat curve
    [3.50, 3.90, 4.50],  # Steep curve
    [4.20, 4.10, 4.00],  # Inverted
    [3.80, 3.95, 4.10],  # Mild upward slope
    [4.50, 4.30, 4.10],  # Humped curve
])

maturities = ['1Y', '2Y', '5Y']
df = pd.DataFrame(X, columns=maturities)

# Center the data
mean_curve = X.mean(axis=0)
X_centered = X - mean_curve

print("\nCentered Yield Curve Matrix:")
print(pd.DataFrame(X_centered, columns=maturities))

# Fit PCA
pca = PCA(n_components=3)
pca.fit(X_centered)

# Get the loadings (scores)
scores = pca.transform(X_centered)
print("\nPCA Scores (transformed data):")
print(pd.DataFrame(scores, columns=[f'PC{i+1}' for i in range(scores.shape[1])]))


# Display
print("\nPCA Components (directions of movement):")
print(pca.components_)

print("\nPCA Scores (each curve's projection):")
print(scores)

# Optional: Explained variance
print("\nExplained Variance Ratio:")
print(pca.explained_variance_ratio_)

for i in range(3):
    plt.plot([1, 2, 5], pca.components_[i], label=f'PC{i+1}')
plt.title("Principal Components")
plt.xlabel("Maturity (Years)")
plt.ylabel("Loading")
plt.legend()
plt.grid(True)
plt.show()
