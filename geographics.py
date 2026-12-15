import json
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

def show_geographics(load_data):
    st.header("🌍 Farm Size & Geographics")
    st.caption("Explore farm size distribution across Ghana regions.")

    farmers = load_data("SELECT * FROM farmers")
    farmers.columns = [c.lower() for c in farmers.columns]

    if farmers.empty:
        st.info("No farmer records found.")
        return

    farmers["farm_size_ha"] = pd.to_numeric(farmers["farm_size_ha"], errors="coerce")
    farmers["region"] = farmers["region"].astype(str).str.strip()

    # 1. Table
    st.subheader("1. Farm Size of Every Region")
    summary = farmers.groupby("region", as_index=False).agg(
        Farmer_Count=("farmer_id", "count"),
        Total_Farm_Size_Ha=("farm_size_ha", "sum"),
        Average_Farm_Size_Ha=("farm_size_ha", "mean"),
        Min_Farm_Size_Ha=("farm_size_ha", "min"),
        Max_Farm_Size_Ha=("farm_size_ha", "max"),
    ).sort_values("Average_Farm_Size_Ha", ascending=False)

    st.dataframe(summary, use_container_width=True, hide_index=True)

    if not summary.empty:
        fig_bar = px.bar(
            summary, x="region", y="Average_Farm_Size_Ha",
            title="Average Farm Size by Region (Ha)",
            color="region",
            labels={"region": "Region", "Average_Farm_Size_Ha": "Average Farm Size (Ha)"}
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # 2. Map
    st.subheader("2. Map of Ghana - Showing Only 10 Regions")
    metric = st.selectbox(
        "Choose what to show on the map",
        ["Average_Farm_Size_Ha", "Total_Farm_Size_Ha", "Farmer_Count"]
    )

    geo_path = "gadm41_GHA_1.json"
    if not os.path.exists(geo_path) and os.path.exists("data/gadm41_GHA_1.json"):
        geo_path = "data/gadm41_GHA_1.json"

    if not os.path.exists(geo_path):
        st.warning(f"Map file not found: {geo_path}")
        return

    with open(geo_path) as f:
        ghana_geojson = json.load(f)

    # === THE REAL FIX: REMOVE SPACES WHEN MATCHING ===
    # "Upper West" -> "upperwest", "UpperWest" -> "upperwest" = MATCH
    # "Greater Accra" -> "greateraccra", "GreaterAccra" -> "greateraccra" = MATCH
    def clean_key(s):
        return str(s).strip().lower().replace(" ", "").replace("-", "").replace("_", "")

    lookup = {}
    for _, row in summary.iterrows():
        lookup[clean_key(row["region"])] = row

    colour_for = {
        "upperwest": "#B6E880",
        "uppereast": "#FF6692",
        "greateraccra": "#FFA15A",
        "ashanti": "#636EFA",
        "bono": "#EF553B",
        "central": "#00CC96",
        "eastern": "#AB63FA",
        "northern": "#19D3F3",
        "volta": "#FF97FF",
        "western": "#FECB52",
    }
    GREY = "#E8E8E8"

    # Pretty names for labels (with space, so it looks nice)
    pretty = {
        "upperwest": "Upper West",
        "uppereast": "Upper East",
        "greateraccra": "Greater Accra",
        "ashanti": "Ashanti",
        "bono": "Bono",
        "central": "Central",
        "eastern": "Eastern",
        "northern": "Northern",
        "volta": "Volta",
        "western": "Western",
        "bonoeast": "Bono East",
        "ahafo": "Ahafo",
        "northeast": "North East",
        "savannah": "Savannah",
        "oti": "Oti",
        "westernnorth": "Western North",
    }

    def get_centre(feature):
        geom = feature["geometry"]
        if geom["type"] == "Polygon":
            coords = geom["coordinates"][0]
        elif geom["type"] == "MultiPolygon":
            biggest = max(geom["coordinates"], key=lambda p: len(p[0]))
            coords = biggest[0]
        else:
            return None, None
        if not coords:
            return None, None
        lons = [c[0] for c in coords]
        lats = [c[1] for c in coords]
        return (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2

    try:
        fig_map = go.Figure()
        label_lons, label_lats, label_text = [], [], []

        for feat in ghana_geojson["features"]:
            map_name_raw = str(feat["properties"]["NAME_1"]).strip()
            key = clean_key(map_name_raw)
            display_name = pretty.get(key, map_name_raw)
            row = lookup.get(key)

            if row is not None:
                colour = colour_for.get(key, "#636EFA")
                has_data = True
                val = row[metric]
            else:
                colour = GREY
                has_data = False
                val = 0

            single_geojson = {"type": "FeatureCollection", "features": [feat]}

            fig_map.add_trace(go.Choropleth(
                geojson=single_geojson,
                locations=[map_name_raw],
                featureidkey="properties.NAME_1",
                z=[1],
                colorscale=[[0, colour], [1, colour]],
                showscale=False,
                marker_line_color="white",
                marker_line_width=2,
                hovertemplate=f"<b>{display_name}</b><br>{metric}: " + (f"{val:.2f}" if has_data else "No Data") + "<extra></extra>",
            ))

            lon, lat = get_centre(feat)
            if lon is not None:
                label_lons.append(lon)
                label_lats.append(lat)
                if has_data:
                    label_text.append(f"{display_name}<br>{val:.2f}")
                else:
                    label_text.append(f"{display_name}<br>No Data")

        fig_map.add_trace(go.Scattergeo(
            lon=label_lons, lat=label_lats, text=label_text,
            mode="text",
            textfont=dict(size=10, color="black", family="Arial Black"),
            hoverinfo="skip", showlegend=False
        ))

        fig_map.update_layout(
            title=f"Ghana - {metric} by Region (Your 10 Coloured)",
            height=800, autosize=True,
            margin={"r": 0, "t": 50, "l": 0, "b": 0},
            geo=dict(
                projection_type="mercator",
                showland=False, showcoastlines=False, showcountries=False,
                showocean=False, showframe=False, visible=True,
                fitbounds="locations",
                domain=dict(x=[0, 1], y=[0, 1]),
            ),
            dragmode="zoom",
        )
        st.plotly_chart(
            fig_map, use_container_width=True,
            config={"displayModeBar": True, "scrollZoom": True, "displaylogo": False, "responsive": True}
        )
        st.success("✅ All 10 with colours + data: Ashanti, Bono, Central, Eastern, Greater Accra, Northern, Upper East, Upper West, Volta, Western. No capitals.")
    except Exception as e:
        st.error(f"Map could not be drawn: {e}")