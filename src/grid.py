import numpy as np
import pandas as pd

def latlon_to_cell(lat: float, lon: float, grid_size_deg: float = 0.01) -> str:
    # Simple rounding-based grid cell id
    rlat = np.round(lat / grid_size_deg) * grid_size_deg
    rlon = np.round(lon / grid_size_deg) * grid_size_deg
    return f"{rlat:.5f}_{rlon:.5f}"

def assign_grid_cells(df: pd.DataFrame, grid_size_deg: float = 0.01) -> pd.DataFrame:
    df = df.copy()
    df["cell_id"] = df.apply(lambda r: latlon_to_cell(r["latitude"], r["longitude"], grid_size_deg), axis=1)
    return df
