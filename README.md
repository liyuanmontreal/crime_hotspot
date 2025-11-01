# Crime Hotspot Forecast 

An end-to-end **crime hotspot forecasting** MVP with:
- data loading & cleaning
- grid-based spatiotemporal features
- time-aware train/validation split
- RandomForest regression to forecast **next 7 days** cell-level incident counts
- Folium map to visualize **predicted hotspots**
- Streamlit app for interactive use

这是一个端到端的**犯罪热点预测**最小可行版本（MVP）：
- 数据读取与清洗
- 基于网格的时空特征构建
- 基于时间的训练/验证划分
- 使用 RandomForest 回归预测**未来 7 天**网格单元的事件数量
- 使用 Folium 输出**热点预测地图**
- 提供 Streamlit 交互式界面

## 1. Quick Start / 快速开始

### A) Using the sample dataset / 使用示例数据集
```bash
# 1) Install deps
pip install -r requirements.txt

# 2) Train & predict
# python main.py --input_csv sample_data/synthetic_crime_chicago_like.csv --city "Chicago-like" --grid_size_deg 0.01 --horizon_days 7

python main.py   --inputs data/montreal.csv data/toronto.csv   --cities Montreal Toronto   --scheme h3 --h3_res 8   --horizon_days 7

# 3) Outputs
# - data/processed/cell_day_features.csv
# - data/processed/predictions_next_7d.csv
# - data/processed/predictions_map.html  (open in browser)
```

### B) Streamlit App / 交互式应用
```bash
streamlit run app/streamlit_app.py
```
Then upload your CSV or use the sample to run the full pipeline.  
上传你的 CSV 或使用示例数据，一键运行全流程。

## 2. Expected CSV Schema / 期望的 CSV 字段
Your input CSV must include at least:
- `incident_datetime` (e.g., "2024-03-21 13:45:00")
- `latitude` (float)
- `longitude` (float)
Optional: `primary_type` (crime category).

你的输入 CSV 至少需要包含：
- `incident_datetime`（例如 "2024-03-21 13:45:00"）
- `latitude`（浮点数）
- `longitude`（浮点数）
可选：`primary_type`（犯罪类别）。

## 3. Project Layout / 项目结构

```
crime_hotspot_forecast_v1/
├── app/
│   └── streamlit_app.py
├── data/
│   ├── processed/
│   └── raw/
├── notebooks/
├── sample_data/
│   └── synthetic_crime_chicago_like.csv
├── src/
│   ├── data_loader.py
│   ├── grid.py
│   ├── features.py
│   ├── modeling.py
│   ├── mapping.py
│   └── utils.py
├── main.py
├── requirements.txt
└── README.md
```

## 4. Notes / 说明
- This MVP uses a simple **lat/lon grid** (e.g., 0.01°) to aggregate incidents.  later can swap to **H3**, **geohash**, or administrative boundaries.
- The model is a baseline **RandomForestRegressor**. Upgrade with **XGBoost/LightGBM**, **Poisson regression**, or **temporal cross-validation**.
- Feature set includes time-of-week seasonality and lagged counts; feel free to add weather, POI density, or socio-economic covariates.

- 本版本使用简单的**经纬度网格**（如 0.01°）来聚合事件。后续可替换为 **H3**、**Geohash** 或行政边界。
- 模型基线为 **RandomForestRegressor**，可升级为 **XGBoost/LightGBM**、**Poisson 回归**或更严谨的**时间交叉验证**。
- 特征包含周内季节性与滞后统计；可拓展天气、POI 密度或社会经济变量作为协变量。

---


- **Multi-city pipeline**: pass multiple `--inputs` and `--cities`
- **Tiling options**: `--scheme grid|h3|geohash`
- **Docker / Streamlit Cloud** ready

### CLI Examples

**H3 tiling (res=8), Montreal + Toronto (示例)**
```bash
python main.py   --inputs data/montreal.csv data/toronto.csv   --cities Montreal Toronto   --scheme h3 --h3_res 8   --horizon_days 7
```

**Geohash tiling (precision=6), Montreal only**
```bash
python main.py   --inputs data/montreal.csv   --cities Montreal   --scheme geohash --geohash_prec 6   --horizon_days 7
```

### Deploy with Docker
```bash
docker build -t crime-forecast:v2 .
docker run -p 8501:8501 crime-forecast:v2
```

### Deploy on Streamlit Cloud
1. Push the repo to GitHub
2. In Streamlit Cloud, choose your repo & branch
3. Set **Main file**: `app/streamlit_app.py`
4. (Optional) Add secrets if you host private data

### Montreal Open Data (下载链接，手动放到 data/ 下)
- SPVM criminal acts (Actes criminels): CSV / GEOJSON available on Montréal open data portal.
  - 主入口（法语/英语均可查看资源）：https://donnees.montreal.ca/dataset/actes-criminels
  - 联邦聚合入口：https://open.canada.ca/data/en/dataset/5829b5b0-ea6f-476f-be94-bc2b8797769a
- 下载后用 `--inputs` 传入该 CSV 文件路径即可。


---

## Toronto (TPS MCI) Ingestion

1) Download **Major Crime Indicators Open Data** (CSV) from Toronto Police Service Public Safety Data Portal.
2) If the CSV does not include `LAT/LONG`, also download **Toronto Neighbourhoods** GeoJSON from the City of Toronto (FeatureServer layer) and provide it to the script.
3) Run:
```bash
python scripts/ingest_toronto_mci.py   --input_csv /path/to/TPS_MCI.csv   --output_csv data/toronto.csv   --neighbourhood_geojson /path/to/toronto_neighbourhoods.geojson   # only if lat/lon missing
```

Then forecast with H3:
```bash
python main.py   --inputs data/montreal.csv data/toronto.csv   --cities Montreal Toronto   --scheme h3 --h3_res 8   --horizon_days 7
```
