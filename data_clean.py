import numpy as np
import pandas as pd

from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

def initial_cleaner(df):

    df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')
    df.base_rent = df.base_rent.str.slice(1).str.replace(',', '').astype('float')
    df['rent_per_sq_ft'] = df['base_rent'] / df['size']

    return df

def locator(df):
    geolocator = Nominatim(user_agent="my_project")
    geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1.5)

    df["geocode"] = df["location"].apply(geocode)

    df["lat"] = df["geocode"].apply(lambda x: x.latitude if x else None)
    df["lon"] = df["geocode"].apply(lambda x: x.longitude if x else None)
    
    return df

def score_preprocessing(df):
    df.counter_space = df.counter_space.map({'Bad': 0, 'Okay': 0.25, 'Good': 1, 'Great': 2})
    df.dishwasher = df.dishwasher.map({'No': 0, 'Yes': 1.5})
    df['kitchen_score'] = df.counter_space + df.dishwasher

    df.laundry = df.laundry.map({'Shared': 0, 'In_Unit': 1})

    df.ac = df.ac.map({'Window': 0.5, 'Wall': 1, 'Central': 2})

    df.parking = df.parking.map({None: 0, 
                                'Fee': 1, 
                                'Street': 1, 
                                'Parking Lot': 2, 
                                'Garage': 2,
                                'Garage, Lot': 2})

    df["building_score"] = (
        df["building_extras"]
        .fillna("")
        .str.count(",")
        .where(df["building_extras"].notna(), 0)
        + df["building_extras"].notna().astype(int)
        - df["level"].notna().astype(int)
    )

    score_data = df[['location', 'lat', 'lon', 'link', 'base_rent', 'size', 'rent_per_sq_ft',
                    'drive_commute',
                    'laundry', 'ac', 'kitchen_score', 'parking', 'building_score']]

    scoring_cols = ['base_rent', 'size', 'rent_per_sq_ft',
                    'drive_commute',
                    'laundry', 'ac', 'kitchen_score', 'parking', 'building_score']

    def z_scorer(col):
        mu = col.mean()
        dev = col.std()

        if np.isclose(dev, 0):
            return pd.Series(0.0, index=col.index)

        return (col - mu) / dev

    score_data[scoring_cols] = score_data[scoring_cols].apply(z_scorer, axis = 0)

    return df, score_data