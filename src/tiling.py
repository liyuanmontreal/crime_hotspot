import numpy as np
import pandas as pd

# Optional libs for H3 & Geohash
try:
    import h3
except Exception:
    h3 = None

try:
    import pygeohash as pgh
except Exception:
    pgh = None

def assign_cells(df: pd.DataFrame, scheme: str = "grid", grid_size_deg: float = 0.01, h3_res: int = 8, geohash_prec: int = 6) -> pd.DataFrame:
    """Assign spatial cell_id according to scheme.
    scheme in {"grid", "h3", "geohash"}
    """
    df = df.copy()
    if scheme == "grid":
        df["cell_id"] = df.apply(lambda r: _latlon_to_grid(r["latitude"], r["longitude"], grid_size_deg), axis=1)
    elif scheme == "h3":
        if h3 is None:
            raise ImportError("h3 package not installed")
        df["cell_id"] = df.apply(lambda r: h3.latlng_to_cell(r["latitude"], r["longitude"], h3_res), axis=1)
    elif scheme == "geohash":
        if pgh is None:
            raise ImportError("pygeohash package not installed")
        df["cell_id"] = df.apply(lambda r: pgh.encode(r["latitude"], r["longitude"], precision=geohash_prec), axis=1)
    else:
        raise ValueError("Unknown tiling scheme: %s" % scheme)
    return df

def _latlon_to_grid(lat: float, lon: float, grid_size_deg: float = 0.01) -> str:
    rlat = np.round(lat / grid_size_deg) * grid_size_deg
    rlon = np.round(lon / grid_size_deg) * grid_size_deg
    return f"{rlat:.5f}_{rlon:.5f}"
