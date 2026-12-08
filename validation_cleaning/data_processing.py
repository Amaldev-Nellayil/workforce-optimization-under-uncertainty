import pandas as pd
import numpy as np


def load_data(filepath):
    df = pd.read_csv(
        filepath,
        sep="\t",
        dtype={
            "vru.line": "string",
            "call_id": "string",
            "customer_id": "string"
        }
    )

    return df


def validate_data(df, expected_month=None):

    report = {}

    expected_cols = [
        "vru.line", "call_id", "customer_id", "priority",
        "type", "date", "vru_entry", "vru_exit", "vru_time",
        "q_start", "q_exit", "q_time", "outcome",
        "ser_start", "ser_exit", "ser_time",
        "server", "day.of.week"
    ]

    # Dataset structure
    report["Rows"] = len(df)
    report["Columns"] = len(df.columns)
    report["Missing columns"] = list(set(expected_cols) - set(df.columns))
    report["Unexpected columns"] = list(set(df.columns) - set(expected_cols))

    if report["Missing columns"]:
        return pd.Series(report)

    # Missing values and duplicates
    report["Missing values"] = df.isna().sum().sum()
    report["Duplicate rows"] = df.duplicated().sum()

    report["Duplicate composite IDs"] = df.duplicated(
        subset=["vru.line", "call_id"]
    ).sum()

    # VRU line format
    pattern = r"AA0[1-6](?:0[1-9]|1[0-6])"

    report["Invalid VRU lines"] = (
        ~df["vru.line"].str.fullmatch(pattern, na=False)
    ).sum()

    # Date and weekday validation
    dates = pd.to_datetime(
        df["date"].astype(str),
        format="%y%m%d",
        errors="coerce"
    )

    report["Invalid dates"] = dates.isna().sum()

    if expected_month is not None:
        report["Incorrect month or year"] = (
            (dates.dt.month != expected_month)
            | (dates.dt.year != 1999)
        ).sum()

    report["Weekday mismatches"] = (
        dates.dt.day_name().str.lower() != df["day.of.week"]
    ).sum()

    # Categorical validation
    report["Invalid priorities"] = (
        ~df["priority"].isin([0, 1, 2])
    ).sum()

    report["Invalid outcomes"] = (
        ~df["outcome"].isin(["AGENT", "HANG", "PHANTOM"])
    ).sum()

    report["Call types present"] = sorted(df["type"].dropna().unique())

    # Timestamp format validation
    time_cols = [
        "vru_entry", "vru_exit",
        "q_start", "q_exit",
        "ser_start", "ser_exit"
    ]

    time_pattern = r"(?:[01]?\d|2[0-3]):[0-5]\d:[0-5]\d"

    for col in time_cols:
        report[f"{col} format mismatches"] = (
            ~df[col].astype("string").str.fullmatch(
                time_pattern, na=False
            )
        ).sum()

    # Duration validation
    stages = [
        ("vru_entry", "vru_exit", "vru_time"),
        ("q_start", "q_exit", "q_time"),
        ("ser_start", "ser_exit", "ser_time")
    ]

    for start, end, duration in stages:

        recorded = pd.to_numeric(df[duration], errors="coerce")

        calculated = (
            pd.to_timedelta(df[end], errors="coerce")
            - pd.to_timedelta(df[start], errors="coerce")
        ).dt.total_seconds()

        # Identify confirmed midnight rollovers
        rollover = (
            (calculated < 0)
            & (calculated + 86400 == recorded)
            & (recorded >= 0)
        )

        calculated = calculated.where(
            ~rollover, calculated + 86400
        )

        report[f"{duration} midnight rollovers"] = rollover.sum()
        report[f"{duration} negative values"] = (recorded < 0).sum()
        report[f"{duration} mismatches"] = (
            calculated != recorded
        ).sum()

    return pd.Series(report)

def clean_data(df):

    clean_df = df.copy()

    # Data type standardization
    string_cols = ["vru.line", "call_id", "customer_id"]
    int_cols = ["priority", "vru_time", "q_time", "ser_time"]
    cat_cols = ["type", "outcome", "server", "day.of.week"]

    clean_df[string_cols] = clean_df[string_cols].astype("string")
    clean_df[int_cols] = clean_df[int_cols].astype(int)
    clean_df[cat_cols] = clean_df[cat_cols].astype("category")

    clean_df["date"] = pd.to_datetime(
        clean_df["date"].astype(str),
        format="%y%m%d"
    )

    # Combine dates and times
    time_cols = [
        "vru_entry", "vru_exit",
        "q_start", "q_exit",
        "ser_start", "ser_exit"
    ]

    for col in time_cols:
        clean_df[col] = (
            clean_df["date"]
            + pd.to_timedelta(clean_df[col])
        )

    # Identify placeholder timestamps
    no_queue = (
        (clean_df["q_start"] == clean_df["date"])
        & (clean_df["q_exit"] == clean_df["date"])
        & (clean_df["q_time"] == 0)
    )

    no_service = (
        (clean_df["ser_start"] == clean_df["date"])
        & (clean_df["ser_exit"] == clean_df["date"])
        & (clean_df["ser_time"] == 0)
        & (clean_df["server"] == "NO_SERVER")
    )

    clean_df.loc[no_queue, ["q_start", "q_exit"]] = pd.NaT
    clean_df.loc[no_service, ["ser_start", "ser_exit"]] = pd.NaT

    # Midnight rollover handling
    one_day = pd.Timedelta(days=1)
    half_day = pd.Timedelta(hours=12)

    stages = [
        ("vru_entry", "vru_exit", "vru_time"),
        ("q_start", "q_exit", "q_time"),
        ("ser_start", "ser_exit", "ser_time")
    ]

    previous_exit = None

    for start, end, duration in stages:

        # Align stage dates with the preceding stage
        if previous_exit is not None:

            day_offset = (
                previous_exit.dt.normalize() - clean_df["date"]
            ).fillna(pd.Timedelta(0))

            clean_df[start] += day_offset
            clean_df[end] += day_offset

            gap = clean_df[start] - previous_exit

            forward = gap < -half_day
            backward = gap > half_day

            clean_df.loc[forward, [start, end]] += one_day
            clean_df.loc[backward, [start, end]] -= one_day

        # Correct confirmed within-stage midnight rollovers
        calculated = (
            clean_df[end] - clean_df[start]
        ).dt.total_seconds()

        rollover = (
            (calculated < 0)
            & (calculated + 86400 == clean_df[duration])
            & (clean_df[duration] >= 0)
        )

        clean_df.loc[rollover, end] += one_day

        # Retain the last recorded stage if a stage was skipped
        if previous_exit is None:
            previous_exit = clean_df[end].copy()
        else:
            previous_exit = clean_df[end].fillna(previous_exit)

    # Flag negative VRU durations
    clean_df["valid_vru_time"] = clean_df["vru_time"] >= 0

    return clean_df