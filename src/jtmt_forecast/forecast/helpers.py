"""Ad-hoc helpers ported from root global_functions.py."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from jtmt_forecast.io.gis import load_excel


def find_geographic_layers(folder_path, pattern, suffix):
    """Find matching layers in an existing directory.

    A missing directory raises, matching original ``os.listdir`` behavior.
    An existing directory with no matching files returns an empty list, which
    is the original "no TAZ_V layer" path and may use the packaged baseline.
    """
    folder_path = str(folder_path)
    return [
        os.path.join(folder_path, file)
        for file in os.listdir(folder_path)
        if pattern in file and file.endswith(suffix)
    ]


def delete_and_add_by_TAZ(forecast, df):
    lst_of_taz = list(forecast.TAZ)
    df = df.loc[~(df["TAZ"].isin(lst_of_taz))]
    return pd.concat([df, forecast[list(df)]], axis=0)


def change_Muni_Heb_to_Muni_Eng(english_names_path, forecast):
    muni_english = pd.read_excel(english_names_path)
    muni_heb_mapping = muni_english.set_index("Muni_Heb")
    forecast = forecast.merge(muni_heb_mapping, how="left", left_on="Muni_Heb", right_index=True)
    forecast["Muni_Eng"] = forecast["Muni_Eng"].fillna("Unknown")
    return forecast


def load_packaged_2020(background_dir: Path) -> pd.DataFrame:
    return load_excel(background_dir, "2020_jtmt_forcast_full_250226")
