import pandas as pd

# Example trade data
data = [
    {'time': '10:00:00.001', 'price': 99.005, 'size': 50, 'bid': 99.000, 'ask': 99.005},
    {'time': '10:00:00.150', 'price': 99.000, 'size': 40, 'bid': 99.000, 'ask': 99.005},
    {'time': '10:00:00.300', 'price': 99.005, 'size': 60, 'bid': 99.000, 'ask': 99.005},
]
df = pd.DataFrame(data)

# Determine trade side
df['side'] = df.apply(lambda x: 'buy' if x['price'] == x['ask'] else 'sell', axis=1)

# Calculate aggression
buy_aggression = df[df['side'] == 'buy']['size'].sum()
sell_aggression = df[df['side'] == 'sell']['size'].sum()
aggression_ratio = buy_aggression / max(sell_aggression, 1)  # avoid division by zero

print(f"Buy Agg: {buy_aggression}, Sell Agg: {sell_aggression}, Ratio: {aggression_ratio:.2f}")
