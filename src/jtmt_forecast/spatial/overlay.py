"""Index-to-TAZ split implementations. Root and baseline versions stay separate."""

from __future__ import annotations

import pandas as pd


def split_index_by_taz_root(index, taz, min_prec, col_name_to_split):
    """Root ad-hoc split: keep_geom_type=False, *_before_split, share_used."""
    index = index.copy()
    taz = taz.copy()
    index["index_area"] = index.area
    taz["taz_area"] = taz.area
    index_taz = index.overlay(taz[["Taz_num", "taz_area", "geometry"]], keep_geom_type=False)
    index_taz["small_area"] = index_taz.area
    index_taz["precent_from_big_index"] = index_taz["small_area"] / index_taz["index_area"]
    index_taz["precent_from_big_taz"] = index_taz["small_area"] / index_taz["taz_area"]
    index_taz = index_taz.loc[
        (index_taz["precent_from_big_index"] > min_prec) | (index_taz["precent_from_big_taz"] > 0.9)
    ]
    index_taz = index_taz[["id", "Taz_num", "precent_from_big_index"]]
    new_big = index_taz.groupby(["id"]).sum()
    index = index.set_index("id")
    index["new_big"] = new_big["precent_from_big_index"]
    index = pd.merge(index.reset_index(), index_taz, on="id")
    index["share_used"] = index["precent_from_big_index"] / index["new_big"]
    for c in col_name_to_split:
        index["{}_before_split".format(c)] = index[c]
        index["{}".format(c)] = index["{}".format(c)] * index["share_used"]
    return index


def split_index_by_taz_baseline(index, taz, min_prec, col_name_to_split):
    """Baseline split: default overlay, no *_before_split or share_used."""
    index = index.copy()
    taz = taz.copy()
    index["index_area"] = index.area
    taz["taz_area"] = taz.area
    index_taz = index.overlay(taz[["Taz_num", "taz_area", "geometry"]])
    index_taz["small_area"] = index_taz.area
    index_taz["precent_from_big_index"] = index_taz["small_area"] / index_taz["index_area"]
    index_taz["precent_from_big_taz"] = index_taz["small_area"] / index_taz["taz_area"]
    index_taz = index_taz.loc[
        (index_taz["precent_from_big_index"] > min_prec) | (index_taz["precent_from_big_taz"] > 0.9)
    ]
    index_taz = index_taz[["id", "Taz_num", "precent_from_big_index"]]
    new_big = index_taz.groupby(["id"]).sum()
    index = index.set_index("id")
    index["new_big"] = new_big["precent_from_big_index"]
    index = pd.merge(index.reset_index(), index_taz, on="id")
    for c in col_name_to_split:
        index["{}".format(c)] = index["{}".format(c)] * (
            index["precent_from_big_index"] / index["new_big"]
        )
    return index
