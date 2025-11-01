import argparse
import os
import pandas as pd

from src.data_loader import load_crime_csv
from src.tiling import assign_cells
from src.features import aggregate_to_cell_day, add_lag_features
from src.modeling import train_time_aware, forecast_next_days
from src.mapping import make_hotspot_map
from src.utils import ensure_dir

def run_pipeline(inputs, cities, scheme: str, grid_size_deg: float, h3_res: int, geohash_prec: int, horizon_days: int):
    processed_dir = "data/processed"
    ensure_dir(processed_dir)

    all_preds = []
    for path, city in zip(inputs, cities):
        print(f"[City] {city} → Load: {path}")
        df = load_crime_csv(path)
        df['city'] = city
        print(f"Loaded {len(df)} rows")

        print(f"Assign cells: scheme={scheme}")
        df = assign_cells(df, scheme=scheme, grid_size_deg=grid_size_deg, h3_res=h3_res, geohash_prec=geohash_prec)

        print("Aggregate daily per cell & features")
        g = aggregate_to_cell_day(df)
        g = add_lag_features(g)

        metrics = train_time_aware(g, model_out_path=os.path.join(processed_dir, f"rf_model_{city}.joblib"))
        print("Metrics:", metrics)

        last_known_df = g[g["date"] == g["date"].max()].copy()
        preds = forecast_next_days(os.path.join(processed_dir, f"rf_model_{city}.joblib"), last_known_df, horizon_days=horizon_days)
        preds['city'] = city
        all_preds.append(preds)

    all_preds = pd.concat(all_preds, ignore_index=True)
    preds_out = os.path.join(processed_dir, f"predictions_next_{horizon_days}d_all_cities.csv")
    all_preds.to_csv(preds_out, index=False)
    print(f"Saved multi-city predictions → {preds_out}")

    # Build one map per city
    for city in set(cities):
        m = make_hotspot_map(all_preds[all_preds['city']==city], top_k=150, zoom_start=11)
        map_out = os.path.join(processed_dir, f"predictions_map_{city}.html")
        m.save(map_out)
        print(f"Saved map → {map_out}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Crime Hotspot Forecast v2 (multi-city + H3/Geohash)")
    parser.add_argument("--inputs", nargs='+', required=True, help="List of input CSVs (one per city)" )
    parser.add_argument("--cities", nargs='+', required=True, help="List of city names (same length as inputs)")
    parser.add_argument("--scheme", type=str, default="grid", choices=["grid","h3","geohash"], help="Spatial tiling scheme")
    parser.add_argument("--grid_size_deg", type=float, default=0.01, help="Grid resolution in degrees (grid scheme only)")
    parser.add_argument("--h3_res", type=int, default=8, help="H3 resolution (h3 scheme only)" )
    parser.add_argument("--geohash_prec", type=int, default=6, help="Geohash precision (geohash scheme only)" )
    parser.add_argument("--horizon_days", type=int, default=7, help="Forecast horizon in days" )
    args = parser.parse_args()
    if len(args.inputs) != len(args.cities):
        raise ValueError("--inputs and --cities must have same length")
    run_pipeline(args.inputs, args.cities, args.scheme, args.grid_size_deg, args.h3_res, args.geohash_prec, args.horizon_days)
