import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
import joblib

FEATURES = [
    "month","day","hour","dow","is_weekend","dow_sin","dow_cos","hour_sin","hour_cos",
    "lag_1","lag_7","lag_14","roll7_mean","roll14_mean","roll7_sum","roll14_sum"
]

def train_time_aware(df_features: pd.DataFrame, model_out_path: str):
    # Use a chronological split: last 20% as holdout
    df_sorted = df_features.sort_values(["date"]).reset_index(drop=True)
    split_idx = int(len(df_sorted)*0.8)
    train_df = df_sorted.iloc[:split_idx]
    test_df  = df_sorted.iloc[split_idx:]

    X_train = train_df[FEATURES]
    y_train = train_df["count"]
    X_test  = test_df[FEATURES]
    y_test  = test_df["count"]

    model = RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    mae = mean_absolute_error(y_test, preds)

    joblib.dump(model, model_out_path)

    return {
        "train_size": len(train_df),
        "test_size": len(test_df),
        "mae": float(mae),
        "feature_importances": {k: float(v) for k, v in zip(FEATURES, model.feature_importances_)}
    }

def forecast_next_days(model_path: str, last_known_df: pd.DataFrame, horizon_days: int = 7) -> pd.DataFrame:
    # last_known_df should contain the latest available daily rows per cell with all features (including lags/rollings).
    # For v1 simplicity, we do a naive approach: we take the last day's rows as the base
    # and only roll the 'date' and cyclical features forward without updating lag windows dynamically.
    import joblib
    from datetime import timedelta
    import numpy as np

    model = joblib.load(model_path)

    all_forecasts = []
    if last_known_df.empty:
        return pd.DataFrame()

    last_date = last_known_df["date"].max()
    base = last_known_df.copy()

    for h in range(1, horizon_days+1):
        target_date = last_date + timedelta(days=h)
        step = base.copy()
        step["date"] = target_date
        # recompute calendar/cyclical features for the new date; keep lags/rolls as last-known (naive v1)
        step["incident_datetime"] = pd.to_datetime(step["date"])
        step["year"] = step["incident_datetime"].dt.year
        step["month"] = step["incident_datetime"].dt.month
        step["day"] = step["incident_datetime"].dt.day
        step["hour"] = 12  # daily agg → set a constant hour for cyclical enc.
        step["dow"] = step["incident_datetime"].dt.dayofweek
        step["is_weekend"] = (step["dow"] >= 5).astype(int)
        step["dow_sin"] = np.sin(2*np.pi*step["dow"]/7)
        step["dow_cos"] = np.cos(2*np.pi*step["dow"]/7)
        step["hour_sin"] = np.sin(2*np.pi*step["hour"]/24)
        step["hour_cos"] = np.cos(2*np.pi*step["hour"]/24)

        X = step[[
            "month","day","hour","dow","is_weekend","dow_sin","dow_cos","hour_sin","hour_cos",
            "lag_1","lag_7","lag_14","roll7_mean","roll14_mean","roll7_sum","roll14_sum"
        ]]
        step["pred_count"] = model.predict(X)
        step["horizon_day"] = h
        all_forecasts.append(step[["cell_id","date","pred_count","horizon_day"]])

    return pd.concat(all_forecasts, ignore_index=True)
