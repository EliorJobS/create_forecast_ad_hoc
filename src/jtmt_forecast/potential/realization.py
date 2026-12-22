"""Mimoshim realization rates. F2025 is not written by the original loop."""

from __future__ import annotations


def update_f_value(df, status_value, mimoshim_df, column_name, x):
    df.loc[(df["status"] == status_value) & (df["add_aprt"] <= 250), "F{}".format(column_name)] = mimoshim_df.iloc[x][
        column_name
    ]
    df.loc[
        (df["status"] == status_value) & (df["add_aprt"] > 250) & (df["add_aprt"] <= 500),
        "F{}".format(column_name),
    ] = mimoshim_df.iloc[x + 1][column_name]
    df.loc[(df["status"] == status_value) & (df["add_aprt"] > 500), "F{}".format(column_name)] = mimoshim_df.iloc[x + 2][
        column_name
    ]
    df.loc[(df["status"] == status_value) & (df["add_aprt"] == 0), "F{}".format(column_name)] = mimoshim_df.iloc[x + 1][
        column_name
    ]
    return df


def apply_mimoshim(joined_plans_df, mimoshim_jtmt):
    stat_lst = ["מאושר", "הליכים", "פרה_רולינג", "פוטנציאל", "היתר"]
    col_lst = ["2030", "2035", "2040"]
    x = 0
    for i in stat_lst:
        for c in col_lst:
            joined_plans_df = update_f_value(joined_plans_df, i, mimoshim_jtmt, c, x)
        x = x + 3
    col = ["F2025", "F2030", "F2035", "F2040"]
    joined_plans_df["add_aprt_till_2040"] = joined_plans_df["add_aprt"] * joined_plans_df[col].sum(axis=1)
    return joined_plans_df
