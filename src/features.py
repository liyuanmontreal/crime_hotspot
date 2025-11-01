import pandas as pd
import numpy as np

def add_time_features(df: pd.DataFrame, ts_col: str = "incident_datetime") -> pd.DataFrame:
    df = df.copy()
    dt = df[ts_col].dt
    df["year"] = dt.year
    df["month"] = dt.month
    df["day"] = dt.day
    df["hour"] = dt.hour
    df["dow"] = dt.dayofweek  # Monday=0
    df["is_weekend"] = (df["dow"] >= 5).astype(int)
    # Cyclical encoding for dow and hour
    df["dow_sin"] = np.sin(2*np.pi*df["dow"]/7)
    df["dow_cos"] = np.cos(2*np.pi*df["dow"]/7)
    df["hour_sin"] = np.sin(2*np.pi*df["hour"]/24)
    df["hour_cos"] = np.cos(2*np.pi*df["hour"]/24)
    return df

def aggregate_to_cell_day(df: pd.DataFrame, ts_col: str = "incident_datetime") -> pd.DataFrame:
    # Aggregate counts per cell per day
    df = df.copy()
    df["date"] = df[ts_col].dt.floor("D")
    g = df.groupby(["cell_id", "date"]).size().reset_index(name="count")
    # Add time features on 'date'
    g["incident_datetime"] = g["date"]
    g = add_time_features(g, ts_col="incident_datetime")
    return g

def add_lag_features(cell_day_df: pd.DataFrame, lags=(1,7,14)) -> pd.DataFrame:
    df = cell_day_df.sort_values(["cell_id", "date"]).copy()
    for L in lags:
        df[f"lag_{L}"] = df.groupby("cell_id")["count"].shift(L)
    df["roll7_mean"] = df.groupby("cell_id")["count"].rolling(window=7, min_periods=1).mean().reset_index(level=0, drop=True)
    df["roll14_mean"] = df.groupby("cell_id")["count"].rolling(window=14, min_periods=1).mean().reset_index(level=0, drop=True)
    df["roll7_sum"] = df.groupby("cell_id")["count"].rolling(window=7, min_periods=1).sum().reset_index(level=0, drop=True)
    df["roll14_sum"] = df.groupby("cell_id")["count"].rolling(window=14, min_periods=1).sum().reset_index(level=0, drop=True)
    df = df.dropna().reset_index(drop=True)
    return df
