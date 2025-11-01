import os,sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import streamlit as st
import pandas as pd
from tempfile import NamedTemporaryFile
import os

from src.data_loader import load_crime_csv
from src.tiling import assign_cells
from src.features import aggregate_to_cell_day, add_lag_features
from src.modeling import train_time_aware, forecast_next_days
from src.mapping import make_hotspot_map
from src.utils import ensure_dir

st.set_page_config(page_title="Crime Hotspot Forecast ", layout="wide")
st.title("Crime Hotspot Forecasting — Multi-city Demo")

with st.sidebar:
    scheme = st.selectbox("Tiling scheme", ["grid","h3","geohash"], index=1)
    grid_size = st.number_input("Grid size (deg, for grid)", min_value=0.002, max_value=0.05, value=0.01, step=0.002)
    h3_res = st.slider("H3 resolution", 4, 10, 8)
    gh_prec = st.slider("Geohash precision", 4, 8, 6)
    horizon_days = st.slider("Horizon days", 3, 21, 7)

st.write("Upload 1~3 CSVs for city comparison, or use the included sample for Montreal.")
uploads = st.file_uploader("Upload CSV files", type=["csv"], accept_multiple_files=True)
city_names = st.text_input("City names (comma separated, same order as uploads)", "Montreal")

use_mtl_sample = st.checkbox("Use Montreal sample dataset (synthetic)", value=(uploads==[]))

if st.button("Run Multi-city Forecast"):
    ensure_dir("data/processed")
    inputs, cities = [], []

    if use_mtl_sample:
        inputs.append("data/montreal.csv")  
        cities.append("Montreal")

    if uploads:
        provided = [u for u in uploads if u is not None]
        names = [n.strip() for n in city_names.split(",") if n.strip()]
        if len(provided) != len(names):
            st.error("# of uploads must equal # of city names.")
            st.stop()
        for file, name in zip(provided, names):
            with NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
                tmp.write(file.read())
                inputs.append(tmp.name)
                cities.append(name)

    if not inputs:
        st.error("No inputs provided.")
        st.stop()

    # all_preds = []
    # for path, city in zip(inputs, cities):
    #     df = load_crime_csv(path)
    #     df['city'] = city
    #     st.success(f"Loaded {len(df)} rows for {city}")

    #     df = assign_cells(df, scheme=scheme, grid_size_deg=grid_size, h3_res=h3_res, geohash_prec=gh_prec)
    #     g = aggregate_to_cell_day(df)
    #     g = add_lag_features(g)

    #     metrics = train_time_aware(g, model_out_path=f"data/processed/rf_model_{city}.joblib")
    #     # st.subheader(f"Metrics — {city}")
    #     # st.json(metrics)

    #     last_known_df = g[g["date"] == g["date"].max()].copy()
    #     preds = forecast_next_days(f"data/processed/rf_model_{city}.joblib", last_known_df, horizon_days=horizon_days)
    #     preds['city'] = city
    #     all_preds.append(preds)

    #     m = make_hotspot_map(preds, top_k=150, zoom_start=11)
    #     map_out = f"data/processed/predictions_map_{city}.html"
    #     m.save(map_out)
    #     st.success(f"Saved map → {map_out}")
    #     st.components.v1.html(open(map_out, "r", encoding="utf-8").read(), height=600, scrolling=True)


    # # 先处理所有城市 & 生成地图文件
    all_preds = []
    map_paths = {}

    st.markdown("### 🚔 Multi-City Crime Forecast Dashboard")

    with st.spinner("Training models & generating predictions..."):
        for path, city in zip(inputs, cities):
            df = load_crime_csv(path)
            df['city'] = city
            st.success(f"Loaded {len(df)} rows for {city}")

            # 网格/H3映射
            df = assign_cells(df, scheme=scheme, grid_size_deg=grid_size, h3_res=h3_res, geohash_prec=gh_prec)
            g = aggregate_to_cell_day(df)
            g = add_lag_features(g)

            # 训练并预测
            metrics = train_time_aware(g, model_out_path=f"data/processed/rf_model_{city}.joblib")

            last_known_df = g[g["date"] == g["date"].max()].copy()
            preds = forecast_next_days(f"data/processed/rf_model_{city}.joblib", last_known_df, horizon_days=horizon_days)
            preds['city'] = city
            all_preds.append(preds)

            # 生成热点图
            m = make_hotspot_map(preds, top_k=150, zoom_start=11)
            map_out = f"data/processed/predictions_map_{city}.html"
            m.save(map_out)
            map_paths[city] = map_out

    # 并排展示地图
    st.markdown("### 🌍 Forecasted Crime Hotspots")
    #  并排显示（最多两城，如果多城可扩展 grid）
    if len(map_paths) == 2:
        city1, city2 = list(map_paths.keys())
        col1, col2 = st.columns(2)

        with col1:
            st.subheader(f"{city1} Hotspots")
            st.components.v1.html(open(map_paths[city1], "r", encoding="utf-8").read(), height=600, scrolling=True)

        with col2:
                st.subheader(f"{city2} Hotspots")
                st.components.v1.html(open(map_paths[city2], "r", encoding="utf-8").read(), height=600, scrolling=True)

    else:
        # 单城 fallback
        for city, map_out in map_paths.items():
            st.subheader(f"{city} Hotspots")
            st.components.v1.html(open(map_out, "r", encoding="utf-8").read(), height=600, scrolling=True)

    all_preds = pd.concat(all_preds, ignore_index=True)
    st.download_button("Download all predictions CSV", data=all_preds.to_csv(index=False), file_name=f"predictions_all_cities_{horizon_days}d.csv", mime="text/csv")


    # with st.spinner("Training models & generating predictions..."):
    #     for path, city in zip(inputs, cities):
    #         df = load_crime_csv(path)
    #         df['city'] = city
    #         st.success(f"✅ Loaded {len(df)} rows for **{city}**")

    #         df = assign_cells(df, scheme=scheme, grid_size_deg=grid_size, h3_res=h3_res, geohash_prec=gh_prec)
    #         g = aggregate_to_cell_day(df)
    #         g = add_lag_features(g)

    #         metrics = train_time_aware(g, model_out_path=f"data/processed/rf_model_{city}.joblib")
    #         last_known_df = g[g["date"] == g["date"].max()].copy()
    #         preds = forecast_next_days(f"data/processed/rf_model_{city}.joblib", last_known_df, horizon_days=horizon_days)
    #         preds['city'] = city
            
    #         all_preds.append(preds)

    #         m = make_hotspot_map(preds, city)
    #         map_out = f"data/processed/predictions_map_{city}.html"
    #         m.save(map_out)
    #         map_paths[city] = map_out

    # # ✅ 并排展示地图
    # st.markdown("### 🌍 Forecasted Crime Hotspots")

    # if len(map_paths) == 2:
    #     city1, city2 = list(map_paths.keys())
    #     col1, col2 = st.columns(2)

    #     with col1:
    #         st.markdown(f"#### {city1}")
    #         st.components.v1.html(open(map_paths[city1], "r", encoding="utf-8").read(), height=600, scrolling=True)

    #     with col2:
    #         st.markdown(f"#### {city2}")
    #         st.components.v1.html(open(map_paths[city2], "r", encoding="utf-8").read(), height=600, scrolling=True)

    # else:
    #     for city, map_out in map_paths.items():
    #         st.markdown(f"#### {city}")
    #         st.components.v1.html(open(map_out, "r", encoding="utf-8").read(), height=600, scrolling=True)

      