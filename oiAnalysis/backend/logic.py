import pandas as pd
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional

def load_and_process_data(file_content: bytes) -> pd.DataFrame:
    """
    Loads Excel data, parses dates, and sets the index.
    """
    try:
        df = pd.read_excel(file_content)
    except Exception as e:
        raise ValueError(f"Failed to read Excel file: {str(e)}")

    # Identify timestamp column (first column)
    ts_col = df.columns[0]

    # Date parsing strategies
    if df[ts_col].dtype == 'object':
        df[ts_col] = pd.to_datetime(df[ts_col], format='%m/%d/%Y', errors='coerce')
        if df[ts_col].isna().all():
            df[ts_col] = pd.to_datetime(df[ts_col], format='%d/%m/%Y', errors='coerce')
        if df[ts_col].isna().all():
            df[ts_col] = pd.to_datetime(df[ts_col], errors='coerce')
    else:
        df[ts_col] = pd.to_datetime(df[ts_col], errors='coerce')

    df = df.set_index(ts_col)
    df = df[df.index.notna()]
    
    return df

def get_available_contracts(df: pd.DataFrame) -> List[str]:
    """
    Extracts contract names from column headers.
    """
    contracts = []
    for col in df.columns:
        col_str = str(col)
        if '_Price' in col_str or '_OI' in col_str:
            contract = col_str.split('_')[0]
            if contract not in contracts:
                contracts.append(contract)
        elif ' Price' in col_str or ' OI' in col_str:
            contract = col_str.split(' ')[0]
            if contract not in contracts:
                contracts.append(contract)
    return sorted(contracts)

def classify_roll(delta_front, delta_back):
    """Classify roll based on OI changes"""
    if pd.isna(delta_front) or pd.isna(delta_back):
        return "NO_DATA"
    if delta_front < 0 and delta_back > 0:
        return "MECHANICAL"
    if delta_front < 0 and delta_back < 0:
        return "EXIT"
    if delta_front > 0 and delta_back > 0:
        return "BUILD"
    if delta_front > 0 and delta_back < 0:
        return "CURVE"
    return "NEUTRAL"

def classify_sentiment(dp_f, dp_b):
    """Classify sentiment based on price changes"""
    if pd.isna(dp_f) or pd.isna(dp_b):
        return "NO_DATA"
    if dp_f > 0 and dp_b > 0:
        return "BULL"
    if dp_f < 0 and dp_b < 0:
        return "BEAR"
    if abs(dp_f) < 0.001 and abs(dp_b) < 0.001:
        return "FLAT"
    return "RV"

def analyze_roll(df: pd.DataFrame, front: str, back: str, start_date: str, end_date: str) -> Dict[str, Any]:
    """
    Performs the roll analysis for the selected contracts and date range.
    """
    # Filter by date
    start = pd.Timestamp(start_date)
    end = pd.Timestamp(end_date) + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)
    df_win = df.loc[start:end].copy()

    # Identify columns
    price_col_front = f"{front}_Price"
    oi_col_front = f"{front}_OI"
    price_col_back = f"{back}_Price"
    oi_col_back = f"{back}_OI"

    if price_col_front not in df_win.columns:
        price_col_front = f"{front} Price"
        oi_col_front = f"{front} OI"
        price_col_back = f"{back} Price"
        oi_col_back = f"{back} OI"

    # Check if columns exist
    required_cols = [price_col_front, oi_col_front, price_col_back, oi_col_back]
    missing_cols = [col for col in required_cols if col not in df_win.columns]
    if missing_cols:
        raise ValueError(f"Missing columns: {', '.join(missing_cols)}")

    # Extract data
    price_front = df_win[price_col_front]
    price_back = df_win[price_col_back]
    oi_front = df_win[oi_col_front]
    oi_back = df_win[oi_col_back]

    # Build result DataFrame
    out = pd.DataFrame(index=df_win.index)
    out["ΔOI_Front"] = oi_front
    out["ΔOI_Back"] = oi_back
    out["ΔPrice_Front"] = price_front
    out["ΔPrice_Back"] = price_back
    
    # Classifications
    out["Roll_Type"] = out.apply(lambda row: classify_roll(row["ΔOI_Front"], row["ΔOI_Back"]), axis=1)
    out["Sentiment"] = out.apply(lambda row: classify_sentiment(row["ΔPrice_Front"], row["ΔPrice_Back"]), axis=1)
    out["Roll_Spread"] = price_front - price_back

    # Prepare response data
    # Convert index to string for JSON serialization
    out.reset_index(inplace=True)
    out.rename(columns={out.columns[0]: "Date"}, inplace=True)
    out["Date"] = out["Date"].dt.strftime('%Y-%m-%d')
    
    # Replace NaN with None/null for JSON
    out = out.replace({np.nan: None})

    # Summary stats
    summary = out.groupby(["Roll_Type"]).size().to_dict()
    
    return {
        "data": out.to_dict(orient="records"),
        "summary": summary,
        "contracts": {
            "front": front,
            "back": back
        },
        "date_range": {
            "start": start_date,
            "end": end_date
        }
    }
