import folium
import pandas as pd
import branca.colormap as cm
import h3
import pygeohash

try:
    import h3
except Exception:
    h3 = None

def parse_cell(cell_id: str):
    # grid-style fallback: 'lat_lon'
    if '_' in cell_id and not cell_id.isalnum():
        lat_str, lon_str = cell_id.split('_')
        return float(lat_str), float(lon_str)
    # H3: use cell center
    if h3 is not None and (len(cell_id) >= 5 and all(c in '0123456789abcdef' for c in cell_id.lower())):
        lat, lon = h3.cell_to_latlng(cell_id)
        return float(lat), float(lon)
    # Geohash: approximate decode center via external libs would be ideal; here fallback to 0,0 if not decodable
    try:
        import pygeohash as pgh
        lat, lon = pgh.decode(cell_id)
        return float(lat), float(lon)
    except Exception:
        return 0.0, 0.0

def make_hotspot_map(pred_df: pd.DataFrame, top_k: int = 100, zoom_start: int = 11) -> folium.Map:
    agg = pred_df.groupby("cell_id")["pred_count"].sum().reset_index().sort_values("pred_count", ascending=False)
    if len(agg) > top_k:
        agg = agg.iloc[:top_k]

    if len(agg) == 0:
        return folium.Map(location=[0,0], zoom_start=2)

    lats_lons = [parse_cell(cid) for cid in agg["cell_id"]]
    lats = [ll[0] for ll in lats_lons]
    lons = [ll[1] for ll in lats_lons]
    center_lat, center_lon = sum(lats)/len(lats), sum(lons)/len(lons)
    m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_start)

    for (_, row), (lat, lon) in zip(agg.iterrows(), lats_lons):
        val = float(row["pred_count"])
        # folium.CircleMarker(
        #     location=[lat, lon],
        #     radius=3 + min(15, val**0.5),
        #     popup=f"cell={row['cell_id']}, pred_sum={val:.1f}",
        #     fill=True
        # ).add_to(m)

        folium.Marker(
            location=[lat, lon],
            radius=3 + min(15, val**0.5),
            icon=folium.DivIcon(
                html=f"""
                <div style="font-size:10px; color:red; font-weight:bold;">
                {val:.0f}
                </div>
                """
            )
        ).add_to(m)
        
        # # change to color map and data labels
        # cmap = cm.linear.YlOrRd_09.scale(agg["pred_count"].min(), agg["pred_count"].max())

        # folium.CircleMarker(
        #     location=[lat, lon],
        #     radius=3 + min(15, float(val)**0.5),
        #     popup=str(round(val, 1)),
        #     color=cmap(val),
        #     fill=True,
        #     fill_color=cmap(val)
        # ).add_to(m)

        # cmap.add_to(m)



        # 主圆圈
        folium.CircleMarker(
            location=[lat, lon],
            radius=8,
            color="#ff4d4f",
            fill=True,
            fill_opacity=0.7,
            weight=2
        ).add_to(m)

        # 数字徽章 —— 带圆形背景
        folium.map.Marker(
            [lat, lon],
            icon=folium.DivIcon(
                html=f"""
                <div style="
                    background: rgba(255, 77, 79, 0.85);
                    border-radius: 50%;
                    width: 22px;
                    height: 22px;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    color: white;
                    font-size: 11px;
                    font-weight: bold;
                    border: 1px solid white;
                    ">
                    {int(val)}
                </div>
                """
            )
        ).add_to(m)
    return m

# import folium

# def make_hotspot_map(preds, city, top_k=150, zoom_start=11):
#     #  聚合成每 cell 总预测
#     agg = preds.groupby("cell_id")["pred_count"].sum().reset_index().sort_values("pred_count", ascending=False)
#     agg = agg.head(top_k)
    
#     # #  cell 转坐标
#     # def cell_center(cell_id):
#     #     lat, lon = cell_id.split("_")  # 如果是 h3 会自动被转换
#     #     return float(lat), float(lon)
#     def cell_center(cell_id):
#         #  如果 cell_id 是 "lat_lon"
#         if "_" in cell_id:
#             lat_str, lon_str = cell_id.split("_")
#             return float(lat_str), float(lon_str)

#         #  如果是 H3 cell
#         try:
#             lat, lon = h3.h3_to_geo(cell_id)
#             return lat, lon
#         except:
#             pass

#         #  如果是 GeoHash
#         try:
#             lat, lon = geohash.decode(cell_id)
#             return lat, lon
#         except:
#             pass

#         raise ValueError(f"Unknown cell format: {cell_id}")


#     coords = [cell_center(c) for c in agg["cell_id"]]
#     center_lat = sum(c[0] for c in coords) / len(coords)
#     center_lon = sum(c[1] for c in coords) / len(coords)
    
#     m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom_start, tiles="CartoDB positron")

#     # ✅ 色带
#     import branca.colormap as cm
#     cmap = cm.linear.YlOrRd_09.scale(agg["pred_count"].min(), agg["pred_count"].max())

#     for cell, val in zip(agg["cell_id"], agg["pred_count"]):
#         lat, lon = cell_center(cell)

#         # 主圆
#         folium.CircleMarker(
#             location=[lat, lon],
#             radius=6 + min(12, float(val)**0.5),
#             color=cmap(val),
#             fill=True,
#             fill_color=cmap(val),
#             fill_opacity=0.85,
#             weight=2,
#         ).add_to(m)
        
#         # 数字徽章
#         folium.map.Marker(
#             [lat, lon],
#             icon=folium.DivIcon(
#                 html=f"""
#                 <div style="
#                     background: {cmap(val)};
#                     width: 28px;
#                     height: 28px;
#                     border-radius: 50%;
#                     display: flex;
#                     justify-content: center;
#                     align-items: center;
#                     color: white;
#                     font-size: 12px;
#                     font-weight: bold;
#                     border: 2px solid rgba(255,255,255,.9);
#                     box-shadow: 0 0 5px rgba(0,0,0,.5);
#                 ">
#                     {int(val)}
#                 </div>
#                 """
#             )
#         ).add_to(m)

#     cmap.add_to(m)
#     return m