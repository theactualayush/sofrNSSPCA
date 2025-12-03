import pandas as pd
import matplotlib.pyplot as plt

# === CONFIG ===
CSV_FILE = "TimeAndSales_2025-11-03_17_03_54.csv"
TARGET_LEVEL = -5

# === READ DATA ===
df = pd.read_csv(CSV_FILE)

# Assuming CSV columns: Date, Time, Contract, Price
df.columns = [c.strip() for c in df.columns]
df = df.dropna(subset=['price'])

# === Track prices for each contract ===
prices = {
    'SR3 Dec25': None,
    'SR1 Feb26': None,
    'SR1 Jan26': None
}

records = []
hits = []

for i, row in df.iterrows():
    date, time, contract, price = row['tradeDate'], row['tradeTime'], row['contractName'], row['price']
    if pd.isna(price):
        continue

    if contract in prices:
        prices[contract] = price

    # Only calculate when all prices are available
    if all(prices.values()):
        spread = (2 * prices['SR3 Dec25']) - prices['SR1 Feb26'] - prices['SR1 Jan26']
        timestamp = f"{date} {time}"

        records.append({
            "timestamp": timestamp,
            "spread": spread,
            "SR3": prices['SR3 Dec25'],
            "SR1_Feb": prices['SR1 Feb26'],
            "SR1_Jan": prices['SR1 Jan26']
        })

        # Check if spread crosses below target
        if spread <= TARGET_LEVEL:
            # Check if previous was above target
            if len(records) == 1 or records[-2]['spread'] > TARGET_LEVEL:
                hits.append({
                    "timestamp": timestamp,
                    "spread": spread,
                    "SR3": prices['SR3 Dec25'],
                    "SR1_Feb": prices['SR1 Feb26'],
                    "SR1_Jan": prices['SR1 Jan26']
                })

# === Convert to DataFrame ===
spread_df = pd.DataFrame(records)

# === Calculate statistics ===
if not spread_df.empty:
    min_spread = spread_df['spread'].min()
    max_spread = spread_df['spread'].max()
    avg_spread = spread_df['spread'].mean()
    total_points = len(spread_df)
    times_below = (spread_df['spread'] <= TARGET_LEVEL).sum()

    print("=== Spread Statistics (2×SR3 - SR1_Feb - SR1_Jan) ===")
    print(f"Min Spread: {min_spread:.3f}")
    print(f"Max Spread: {max_spread:.3f}")
    print(f"Avg Spread: {avg_spread:.3f}")
    print(f"Total Data Points: {total_points}")
    print(f"Times ≤ {TARGET_LEVEL}: {times_below}")

    if hits:
        print(f"\nTarget Hit {len(hits)} time(s):")
        for idx, h in enumerate(hits, 1):
            print(f"  #{idx} @ {h['timestamp']} | Spread={h['spread']:.3f}")

    else:
        print(f"\nNo instances found where spread ≤ {TARGET_LEVEL}.")

    # === Plot last 500 points ===
    subset = spread_df.tail(500)

    plt.figure(figsize=(12,6))
    plt.plot(subset.index, subset['spread'], label='Spread (2:-1:-1)', color='blue')
    plt.axhline(TARGET_LEVEL, color='red', linestyle='--', label=f"Target {TARGET_LEVEL}")
    plt.title('Spread Over Time (Last 500 points)')
    plt.xlabel('Data Point')
    plt.ylabel('Spread Price')
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()

else:
    print("No valid spread data found.")


import streamlit as st

st.title("Spread Price Analysis (2×SR3 - SR1_Feb - SR1_Jan)")
st.write(f"Target: Spread ≤ {TARGET_LEVEL}")

if not spread_df.empty:
    st.metric("Min Spread", f"{min_spread:.3f}")
    st.metric("Max Spread", f"{max_spread:.3f}")
    st.metric("Avg Spread", f"{avg_spread:.3f}")
    st.metric("Data Points", total_points)
    st.metric(f"Times ≤ {TARGET_LEVEL}", times_below)

    st.line_chart(spread_df.tail(500).set_index('timestamp')['spread'])

    if hits:
        st.success(f"Target reached at {len(hits)} point(s)")
        st.dataframe(pd.DataFrame(hits))
    else:
        st.warning("No instances found where spread ≤ target.")

