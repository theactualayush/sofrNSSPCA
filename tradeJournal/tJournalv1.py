import pandas as pd

# ---- Step 1: Load Fillbook ----
file_path = "FillBook_2025-09-03_09_53_07.csv"   # replace with your file
df = pd.read_csv(file_path)
df.columns = df.columns.str.strip()

# ---- Step 2: Group by OrderId ----
trades = []

for order_id, group in df.groupby("orderId"):
    contracts = group["contract"].unique().tolist()

    # ---- Parent Contract Detection ----
    parent_contract = None
    for c in contracts:
        if any(x in c for x in ["Spread", "Butterfly", "DFly", "Calendar", "Inter-Product"]):
            parent_contract = c
            break
    if parent_contract is None:
        parent_contract = contracts[0]

    # ---- Strategy Detection ----
    instruments = [c.split()[0] for c in contracts if isinstance(c, str)]
    unique_instr = set(instruments)

    if len(unique_instr) == 1 and len(contracts) == 1:
        strategy = f"{list(unique_instr)[0]} Outright"
    elif len(unique_instr) == 1 and len(contracts) == 2:
        strategy = f"{list(unique_instr)[0]} Spread"
    elif len(unique_instr) > 1 and len(contracts) == 2:
        strategy = "Intermarket Spread"
    elif any("Butterfly" in c or "DFly" in c for c in contracts):
        strategy = f"{list(unique_instr)[0]} Butterfly"
    elif any("Condor" in c for c in contracts):
        strategy = f"{list(unique_instr)[0]} Condor"
    else:
        strategy = "CHECK"

    # ---- Aggregate Trade Info ----
    side = group["side"].iloc[0]  # first side as representative
    qty = group["execQty"].sum()
    avg_price = (group["displayPrice"] * group["execQty"]).sum() / qty
    trade_date = pd.to_datetime(group["transactTime"].iloc[0]).date()

    trades.append({
        "Date": trade_date,
        "Contract": parent_contract,
        "Strategy": strategy,
        "Buy/Sell": side,
        "Lot": qty,
        "Avg Price": round(avg_price, 4),
        "OrderId": order_id
    })

# ---- Step 3: Export ----
journal = pd.DataFrame(trades)
output_file = "trade_journal.xlsx"
journal.to_excel(output_file, index=False)

print(f"Trade Journal saved to {output_file}")
