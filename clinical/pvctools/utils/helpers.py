# src/pvctools/utils/helpers.py

import numpy as np
import pandas as pd


def get_periodicity(list_phi, tol=1e-5, max_period=10):
    """
    Check if list_phi is approximately periodic with a period <= max_period.
    If periodic, return the period. Otherwise, return 0.

    Parameters:
    - list_phi: list or 1D array of values
    - tol: numerical tolerance
    - max_period: maximum period to test

    Returns:
    - int: period if detected, else 0
    """

    list_phi = np.asarray(list_phi)
    n = len(list_phi)

    for period in range(1, max_period + 1):
        if n <= period:
            continue  # Not enough data to test this period

        # Compare last value to value one period back
        if np.abs(list_phi[-1] - list_phi[-(period + 1)]) < tol:
            return period

    return 0


def filter_df_by_sample(df, sampfrom=None, sampto=None):
    """
    Filter a DataFrame by sample number range.

    Args:
        df (pd.DataFrame): Must contain a 'sample' column.
        sampfrom (int, optional): Minimum sample number (inclusive).
        sampto (int, optional): Maximum sample number (inclusive).

    Returns:
        pd.DataFrame: Filtered DataFrame with reset index.
    """

    sample_min = df['sample'].min()
    sample_max = df['sample'].max()

    if sampfrom is not None and sampfrom < sample_min:
        print(f"[WARNING] sampfrom {sampfrom} is less than the minimum sample {sample_min}.")
    if sampto is not None and sampto > sample_max:
        print(f"[WARNING] sampto {sampto} is greater than the maximum sample {sample_max}.")

    mask = pd.Series(True, index=df.index)
    if sampfrom is not None:
        mask &= df['sample'] >= sampfrom
    if sampto is not None:
        mask &= df['sample'] <= sampto

    return df[mask].reset_index(drop=True)
