import numpy as np
import pandas as pd
from data_clean import initial_cleaner, locator, score_preprocessing

import streamlit as st
import folium
from streamlit_folium import st_folium

@st.cache_data
def load_and_process_data(sheet_id, sheet_name):
    url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv&sheet={sheet_name}"

    df = pd.read_csv(url)
    df = initial_cleaner(df)
    df = locator(df)
    df, score_data = score_preprocessing(df)

    return df, score_data

# Replace with your actual spreadsheet ID and worksheet name
SHEET_ID = st.text_input(label = 'Sheet ID', value = "1gtLhVC1_Nnfzt4vv7O6FrRVgxDMzrLiULiycovlb8kc")
SHEET_NAME = st.text_input(label = "Sheet Name", value = "ShortList")

df, score_data = load_and_process_data(
    SHEET_ID,
    SHEET_NAME
)

st.set_page_config(page_title="Apartment Ranker", layout="wide")

st.title("Apartment Ranking Tool")

st.sidebar.header("Category Weights")

group_a_weight = st.sidebar.slider("Core Factors", 0.1, 3.0, 2.0, 0.1)
group_b_weight = st.sidebar.slider("Amenities", 0.1, 3.0, 1.0, 0.1)

st.sidebar.header("Core Factors")

price_weight = st.sidebar.slider("Price", 0.0, 3.0, 1.0, 0.25)
size_weight = st.sidebar.slider("Size", 0.0, 3.0, 1.5, 0.25)
deal_weight = st.sidebar.slider("Value ($/sqft)", 0.0, 3.0, 2.0, 0.25)
driving_weight = st.sidebar.slider("Driving Commute", 0.0, 3.0, 1.5, 0.25)

st.sidebar.header("Amenities")

laundry_weight = st.sidebar.slider("Laundry", 0.0, 3.0, 1.5, 0.25)
ac_weight = st.sidebar.slider("Air Conditioning", 0.0, 3.0, 1.0, 0.25)
parking_weight = st.sidebar.slider("Parking", 0.0, 3.0, 0.75, 0.25)
kitchen_weight = st.sidebar.slider("Kitchen", 0.0, 3.0, 1.5, 0.25)
building_weight = st.sidebar.slider("Building", 0.0, 3.0, 1.0, 0.25)

group_a_true_weight = group_a_weight / (price_weight + size_weight + deal_weight + driving_weight)
group_b_true_weight = group_b_weight / (laundry_weight + ac_weight + parking_weight + kitchen_weight + building_weight)


score_data["score"] = (
    group_a_true_weight * (
        size_weight * score_data.size
        - price_weight * score_data.base_rent
        - deal_weight * score_data.rent_per_sq_ft
        - driving_weight * score_data.drive_commute
    )
    + group_b_true_weight * (
        laundry_weight * score_data.laundry
        + ac_weight * score_data.ac
        + kitchen_weight * score_data.kitchen_score
        + parking_weight * score_data.parking
        + building_weight * score_data.building_score
    )
)

shifted_score = score_data['score'] - score_data['score'].min()
score_data['score'] = 10 * shifted_score / shifted_score.max()

scores = score_data[['location', 'lat', 'lon', 'link', 'score']]
scores = scores.sort_values(by = 'score', ascending = False)

df['score'] = score_data.score

# Create map centered on apartments
center = [score_data["lat"].mean(), score_data["lon"].mean()]
m = folium.Map(location=center, zoom_start=13)

# Count how many apartments are at each coordinate
counts = {}

for _, row in score_data.iterrows():

    key = (row["lat"], row["lon"])

    if key not in counts:
        counts[key] = 0

    counts[key] += 1

# Keep track of which duplicate we're drawing
seen = {}

for _, row in df.iterrows():

    score = round(row["score"], 1)

    key = (row["lat"], row["lon"])

    if key not in seen:
        seen[key] = 0

    i = seen[key]
    n = counts[key]
    seen[key] += 1

    lat = row["lat"]
    lon = row["lon"]

    # Spread duplicates in a small circle
    if n > 1:
        angle = 2 * np.pi * i / n
        radius = 0.00025   # about 20–30 meters

        lat += radius * np.sin(angle)
        lon += radius * np.cos(angle)

    # choose color
    if score >= 8:
        color = "green"
    elif score >= 6:
        color = "blue"
    elif score >= 4:
        color = "orange"
    else:
        color = "red"

    folium.CircleMarker(
    location=[lat, lon],
    radius=8,
    color=color,
    fill=True,
    fill_color=color,
    fill_opacity=0.8,

    tooltip=folium.Tooltip(
        f"{row['location']}<br>"
        f"Score: {score:.1f}/10<br>"
        f"Rent: ${row['base_rent']:.0f}<br>"
        f"Size: {row['size']:.0f} sq ft",
        sticky=True
    )
).add_to(m)

# app
st.subheader("Apartment Scores Map")
st_folium(m, use_container_width=True, height=700)

st.subheader("Top Apartments")

st.dataframe(
    scores[["location", 'link', "score"]]
    .round(2),
    width = 'stretch'
)

