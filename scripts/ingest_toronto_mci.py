
import json
import math
import argparse
import pandas as pd

def simple_polygon_centroid(coords):
    """
    Compute centroid for a single polygon ring using Shoelace formula.
    coords: list of [lon, lat]
    Returns (lat, lon)
    """
    if len(coords) < 3:
        # fallback: mean
        lats = [p[1] for p in coords]
        lons = [p[0] for p in coords]
        return (sum(lats)/len(lats), sum(lons)/len(lons))
    A = 0.0
    Cx = 0.0
    Cy = 0.0
    for i in range(len(coords)-1):
        x0, y0 = coords[i][0], coords[i][1]
        x1, y1 = coords[i+1][0], coords[i+1][1]
        cross = x0*y1 - x1*y0
        A += cross
        Cx += (x0 + x1) * cross
        Cy += (y0 + y1) * cross
    A *= 0.5
    if A == 0:
        lats = [p[1] for p in coords]
        lons = [p[0] for p in coords]
        return (sum(lats)/len(lats), sum(lons)/len(lons))
    Cx /= (6*A)
    Cy /= (6*A)
    # return lat, lon
    return (Cy, Cx)

def load_neighbourhood_centroids(geojson_path, id_field_candidates=("AREA_ID","OBJECTID","AREA_S_CD","AREA_SHORT_CODE","NEIGHBOUR_ID","Neighbourhood")):
    with open(geojson_path, "r", encoding="utf-8") as f:
        gj = json.load(f)
    centroids = {}
    for feat in gj.get("features", []):
        props = feat.get("properties", {})
        geom = feat.get("geometry", {})
        # choose an id field
        hood_id = None
        for cand in id_field_candidates:
            if cand in props:
                hood_id = props[cand]
                break
        if hood_id is None:
            # try 'Neighbourhood Number' often present
            hood_id = props.get("Neighbourhood Number") or props.get("NEIGHBOURHOOD_ID") or props.get("AREA_ID")
        if hood_id is None:
            continue

        if geom.get("type") == "Polygon":
            rings = geom.get("coordinates", [])
            if not rings:
                continue
            lat, lon = simple_polygon_centroid(rings[0])
        elif geom.get("type") == "MultiPolygon":
            # average centroid of parts
            parts = geom.get("coordinates", [])
            lats, lons = [], []
            for poly in parts:
                if not poly:
                    continue
                lat_i, lon_i = simple_polygon_centroid(poly[0])
                lats.append(lat_i); lons.append(lon_i)
            if not lats:
                continue
            lat, lon = sum(lats)/len(lats), sum(lons)/len(lons)
        else:
            continue
        centroids[str(hood_id)] = (lat, lon)
    return centroids

def standardize_tps_mci(input_csv, output_csv, neighbourhood_geojson=None):
    df = pd.read_csv(input_csv)

    # rename common fields
    rename_map = {}
    for col in df.columns:
        cl = col.strip().upper()
        if cl in ["REPORT_DATE","OCC_DATE","OCCURRENCE_DATE","DATE","REPORTED_DATE"]:
            rename_map[col] = "incident_datetime"
        if cl in ["LAT","LATITUDE"]:
            rename_map[col] = "latitude"
        if cl in ["LON","LONGITUDE","LONG"]:
            rename_map[col] = "longitude"
        if cl in ["OFFENCE","CATEGORY","MCI_CATEGORY","PRIMARY_OFFENCE","CRIME_TYPE"]:
            rename_map[col] = "primary_type"
        if cl in ["HOOD_ID","NEIGHBOURHOOD_NUMBER","NEIGHBOURHOOD_ID","NEIGHBOURHOOD NUMBER","NEIGHBOURHOOD"]:
            rename_map[col] = "hood_id"
    if rename_map:
        df = df.rename(columns=rename_map)

    # parse datetime
    if "incident_datetime" not in df.columns:
        raise ValueError("Could not find date column in TPS CSV (e.g., REPORT_DATE/OCC_DATE/DATE).")
    df["incident_datetime"] = pd.to_datetime(df["incident_datetime"], errors="coerce", utc=True).dt.tz_convert(None)
    # normalize to day + 12:00
    df["incident_datetime"] = df["incident_datetime"].dt.floor("D") + pd.Timedelta(hours=12)

    # if lat/lon absent, try neighbourhood centroids
    if ("latitude" not in df.columns or "longitude" not in df.columns) or (df["latitude"].isna().all() or df["longitude"].isna().all()):
        if neighbourhood_geojson is None:
            raise ValueError("Latitude/Longitude not present. Provide --neighbourhood_geojson to map HOOD_ID to centroids.")
        centroids = load_neighbourhood_centroids(neighbourhood_geojson)
        if "hood_id" not in df.columns:
            raise ValueError("No HOOD_ID/NEIGHBOURHOOD field found to map to centroids.")
        # map
        df["hood_id_str"] = df["hood_id"].astype(str)
        df["latlon"] = df["hood_id_str"].map(centroids)
        df = df[df["latlon"].notna()].copy()
        df["latitude"]  = df["latlon"].apply(lambda x: x[0])
        df["longitude"] = df["latlon"].apply(lambda x: x[1])

    # drop missing coords
    df = df.dropna(subset=["latitude","longitude"])

    # keep columns
    cols = ["incident_datetime","latitude","longitude"]
    if "primary_type" in df.columns:
        cols.append("primary_type")
    out = df[cols].copy()
    out.to_csv(output_csv, index=False)
    return {
        "rows_out": len(out),
        "date_min": str(out["incident_datetime"].min()),
        "date_max": str(out["incident_datetime"].max()),
        "columns": cols
    }

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Standardize TPS MCI CSV to project schema")
    ap.add_argument("--input_csv", required=True, help="TPS MCI CSV path")
    ap.add_argument("--output_csv", required=True, help="Standardized CSV path")
    ap.add_argument("--neighbourhood_geojson", help="GeoJSON for Toronto neighbourhoods (needed if lat/lon absent)")
    args = ap.parse_args()
    stats = standardize_tps_mci(args.input_csv, args.output_csv, args.neighbourhood_geojson)
    print(stats)
