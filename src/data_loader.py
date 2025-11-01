import pandas as pd

def load_crime_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    # Normalize expected columns
    # Rename common variants if needed
    rename_map = {}
    for col in df.columns:
        cl = col.lower().strip()
        if cl in ["date", "datetime", "occurred_on_date", "timestamp"]:
            rename_map[col] = "incident_datetime"
        if cl in ["lat"]:
            rename_map[col] = "latitude"
        if cl in ["lon", "lng", "long", "longitude"]:
            rename_map[col] = "longitude"
        if cl in ["category", "primary_type", "offense_description"]:
            rename_map[col] = "primary_type"
    if rename_map:
        df = df.rename(columns=rename_map)

    # Parse datetime
    if "incident_datetime" not in df.columns:
        raise ValueError("Input CSV must include 'incident_datetime' column.")
    df["incident_datetime"] = pd.to_datetime(df["incident_datetime"], errors="coerce")
    df = df.dropna(subset=["incident_datetime"])

    # Lat/Lon
    if "latitude" not in df.columns or "longitude" not in df.columns:
        raise ValueError("Input CSV must include 'latitude' and 'longitude' columns.")
    df = df.dropna(subset=["latitude", "longitude"])
    return df
