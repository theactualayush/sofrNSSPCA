import pandas as pd
import numpy as np
from sklearn.decomposition import PCA
import matplotlib.pyplot as plt

# 1. Load Excel VWAP data
file_path = "nssCheck1 Live.xlsx"  # change to your filename
df = pd.read_excel(file_path, sheet_name='sofrHistoric',index_col=0)

# 2. Convert VWAP prices to implied yields
# Yield = (100 - price) / 100
yields = (100 - df) / 100

# 3. Run PCA
pca = PCA(n_components=3)
pca.fit(yields)

# 4. Explained Variance
explained_variance = pca.explained_variance_ratio_

# 5. Principal Components (Loadings)
loadings = pd.DataFrame(
    pca.components_.T,
    index=yields.columns,
    columns=['PC1 - Level', 'PC2 - Slope', 'PC3 - Curvature']
)

print(pca.components_[2])

plt.figure(figsize=(10, 5))
plt.plot(range(1, len(pca.components_[2]) + 1), pca.components_[2], marker='o')
plt.title('PC2 Loadings Across Tenors')
plt.xlabel('Contract Number (Tenor Order)')
plt.ylabel('Loading')
plt.grid(True)
plt.axhline(0, color='gray', linestyle='--')
plt.tight_layout()
plt.show()

# 6. Plot Explained Variance
plt.figure(figsize=(6, 4))
plt.bar(range(1, 4), explained_variance * 100, tick_label=['PC1', 'PC2', 'PC3'])
plt.ylabel('Explained Variance (%)')
plt.title('PCA - Explained Variance by Component')
plt.grid(True)
plt.tight_layout()
plt.show()

# 7. Plot Loadings (each PC across maturities)
loadings.plot(kind='bar', figsize=(10, 5))
plt.title('PCA Component Loadings across Maturities')
plt.ylabel('Loading')
plt.grid(True)
plt.tight_layout()
plt.show()

# 8. (Optional) Get time series of projected PCs (scores)
scores = pd.DataFrame(pca.transform(yields), index=yields.index, columns=['PC1', 'PC2', 'PC3'])
print(scores.head())
