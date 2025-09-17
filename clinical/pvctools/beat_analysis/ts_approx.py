# src/pvctools/beat_analysis/heart_rate.py

"""Functions to compute average heart rate"""

import numpy as np


def compute_ts_approx(df):
    """
    Compute an approximation for the sinus cycle length
    based on the RR intervals and their types.

    """

    df = df.copy()

    # Ensure the input DataFrame has the required columns
    required_columns = ["rr_interval", "rr_interval_type", "is_interpolated"]
    for col in required_columns:
        if col not in df.columns:
            raise ValueError(f"Input DataFrame must contain column: {col}")


    # Shift rows to access subsequent values
    df["rr_interval_next"] = df["rr_interval"].shift(-1)
    df["rr_interval_type_next"] = df["rr_interval_type"].shift(-1)
    df["rr_interval_previous"] = df["rr_interval"].shift(1)
    df["rr_interval_type_previous"] = df["rr_interval_type"].shift(1)
    # df['is_interpolated_previous'] = df['is_interpolated'].shift(1)
    

    def get_nnavg(row):
        """
        Helper function to compute nn_avg for a given row
        """
        # Get the current, next and previous interval values
        interval = row["rr_interval"]
        interval_next = row["rr_interval_next"]
        interval_previous = row["rr_interval_previous"]
        interval_type = row["rr_interval_type"]
        interval_type_next = row["rr_interval_type_next"]
        interval_type_previous = row["rr_interval_type_previous"]
        is_interpolated = row['is_interpolated'] 
        # is_interpolated_previous = row['is_interpolated_previous']

        if interval_type == "NN":
            return interval

        elif interval_type == "NV":
            # Check if the next interval is VN
            if interval_type_next == "VN":
                # Check if interpolated beat
                if is_interpolated:
                    return interval + interval_next
                else:
                    return (interval + interval_next) / 2

            # Check if the next interval is VV
            elif interval_type_next == "VV":
                return np.nan

            else:
                return np.nan

        elif interval_type == "VN":
            # Check if the previous interval is NV
            if interval_type_previous == "NV":
                # Check if from an interpolated pvc
                if is_interpolated:
                    return interval + interval_previous
                else:
                    return (interval + interval_previous) / 2
            # Check if the previous interval is VV
            elif interval_type_previous == "VV":
                return np.nan

            else:
                return np.nan

        elif interval_type == "VV":
            return np.nan

        else:
            return np.nan

    # Apply the function to each row
    df["ts_approx"] = df.apply(get_nnavg, axis=1)



    # Compute the rolling average of ts_approx
    # Otherwise vulnerable to outliers
    df["ts_approx"] = df["ts_approx"].rolling(window=5, min_periods=1, center=True).mean()
    
    # Use forward fill then badkward fill to cover NaN values where e.g. NIB=0
    df["ts_approx"] = df["ts_approx"].ffill()
    df["ts_approx"] = df["ts_approx"].bfill()
    # In places where the beat is not N or V, set ts_approx to NaN
    df.loc[~df["rr_interval_type"].isin(["NN", "NV", "VN","VV"]), "ts_approx"] = np.nan
    

    # Drop the temporary columns used for calculations
    df.drop(
        columns=[
            "rr_interval_next",
            "rr_interval_type_next",
            "rr_interval_previous",
            "rr_interval_type_previous",
        ],
        inplace=True,
    )

    return df


