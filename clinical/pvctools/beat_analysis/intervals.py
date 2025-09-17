# src/pvctools/beat_analysis/nib.py

"""Functions to compute RR intervals and NIB values from beat annotations"""

import numpy as np
import pandas as pd

from pvctools.utils.constants import WFDB_NON_BEAT_ANNOTATIONS

def compute_rr_nib(df_beats, nib_cap=32, 
                   remove_non_beat_annotations=True):
    """
    Compute RR intervals and NIB values

    Parameters
    ----------
    df_beats : pd.DataFrame
        Beat annotation labels.
        Cols ['sample', 'beat_type']
    nib_cap : int, optional
        Maximum NIB value to assign. If None, no cap is applied.
    remove_non_beat_annotations : bool, optional:
        If True, remove annotations that are not beat types (e.g. '|', 'p')
        prior to computing RR intervals.
        Default is True.
        https://www.physionet.org/physiotools/wpg/wpg_36.htm#Annotation-Codes

    Returns
    -------
    DataFrame with added columns: ['interval', 'interval_type']

    """


    df = df_beats.copy()
    

    # Compute RR intervals and RR type (NN, NV etc.)
    df["rr_interval"] = df["sample"].diff()
    df["rr_interval"] = df["rr_interval"].fillna(0)  # Fill NaN with 0 for the first row
    # Set as type int (different between two sample numbers)
    df["rr_interval"] = df["rr_interval"].astype(int)

    prev_beat_type = df["beat_type"].shift(1)
    df["rr_interval_type"] = prev_beat_type + df_beats["beat_type"]

    # Compute NIB values
    list_nib = get_nib_values(df["beat_type"], nib_cap=nib_cap, verbose=0)
    df["nib"] = list_nib
    # df.dropna(inplace=True)

    return df


def get_nib_values(list_labels, nib_cap=None, verbose=0):
    """
    Compute the NIB values for list of beat annotations list_labels
    Every beat is assigned an NIB. The first V beat takes the preceding NIB.
    If an NIB cannot be computed, a value of -1 is assigned.
    
    EG: V N N V N N N V N Q N N V N N V gives [-1,2,2,2,3,3,3,3,-1,-1,-1,-1,-1,2,2,2]
    
    We can set a cap on the NIB value to avoid very 
    large NIB values not being registered due to noise interruption.
    If the NIB value is larger than nib_cap, we set it to nib_cap.

    Parameters:
        list_labels: list of beat annotations
        nib_cap: int, maximum NIB value to assign.
            If None, no cap is applied.
        verbose: int, verbosity level (0: no output, 1: print progress)

    """

    nib = -1
    count = 0
    list_nib = []
    if nib_cap is None:
        nib_cap = np.inf  # No cap if not specified

    for idx, label in enumerate(list_labels):

        if label == "N":
            if (nib < nib_cap) and (nib!=-1):      
                nib += 1
            count+=1
            
            
        elif label == "V":
            list_nib.extend([nib] * (count + 1))

            # Reset counts
            nib = 0
            count = 0

        else: # label that is not N or V (e.g. Q, S)
            if nib == nib_cap:
                list_nib.extend([nib_cap] * count)
                list_nib.extend([-1])  # Add -1 for the label that is not N or V
                count=0
            else:
                count+=1
                
            nib=-1

        if verbose>0:
            if idx % 10000 == 0:
                print("Complete for index {}".format(idx))

    # Add the final labels (must be -1 if remaining)
    l_remaining = len(list_labels) - len(list_nib)
    if l_remaining > 0:
        if verbose>0:
            print("remaining labels: {}".format(l_remaining))
        list_nib.extend([-1] * l_remaining)

    return list_nib


def determine_if_interpolated(df_beats):
    """
    Determine for each PVC if it is interpolated or not.

    Conditions for interpolated beat
        - previous beat is N
        - current beat is V
        - next beat is N
        - NV+VN interval is either
            - < 1.5*(centred rolling mean of 10 non-noise intervals)
            - < 1*(centred rolling mean of NN intervals within 10 non-noise intervals)

    Parameters
    ----------
    df_beats : pd.DataFrame
        DataFrame with columns ['sample', 'beat_type', 'rr_interval', 'rr_interval_type'].

    Returns
    -------
    DataFrame with added column 'is_interpolated' indicating if the PVC is interpolated.

    """

    # Ensure necessary columns are present
    required_columns = ["sample", "beat_type", "rr_interval", "rr_interval_type"]
    if not all(col in df_beats.columns for col in required_columns):
        raise ValueError(f"DataFrame must contain columns: {required_columns}")
    
    df = df_beats.copy()

    df['beat_type_prev'] = df['beat_type'].shift(1)
    df['beat_type_next'] = df['beat_type'].shift(-1)
    df['rr_interval_next'] = df['rr_interval'].shift(-1)
    df['rr_interval_type_next'] = df['rr_interval_type'].shift(-1)


    # Make a col that keeps track of the average of the last 10 NN, NV, VN intervals
    standard_intervals = df[df['rr_interval_type'].isin(['NN', 'NV', 'VN'])]['rr_interval']
    standard_intervals_mean = standard_intervals.rolling(window=20, min_periods=1).mean()
    df['rr_interval_rolling_mean'] = standard_intervals_mean
    df['rr_interval_rolling_mean'] = df['rr_interval_rolling_mean'].ffill()
    df['rr_interval_rolling_mean'] = df['rr_interval_rolling_mean'].bfill()
    
    # # Make a col that keep track of average NN value
    # nn_intervals = df[df['rr_interval_type'] == 'NN']['rr_interval']
    # nn_intervals_mean = nn_intervals.rolling(window=30, min_periods=2).mean()
    # df['nn_interval_rolling_mean'] = nn_intervals_mean
    # df['nn_interval_rolling_mean'] = df['nn_interval_rolling_mean'].ffill(limit=10)
    # df['nn_interval_rolling_mean'] = df['nn_interval_rolling_mean'].bfill(limit=10)
    
    

    def is_interpolated(row):
        if row['beat_type_prev'] == 'N'  and row['beat_type'] == 'V' and row['beat_type_next'] == 'N':
            condition1 = row['rr_interval'] + row['rr_interval_next'] < 1.5*row['rr_interval_rolling_mean']
            # condition2 = row['rr_interval_next'] < row['nn_interval_rolling_mean']
            # out_bool= condition1 or condition2
            out_bool = condition1
            return out_bool
        return False
    
    # Apply the function to each row
    df["is_interpolated"] = df.apply(is_interpolated, axis=1)
    # If a PVC is interpolated, set is_interpolated to True for the following N beat too
    df['is_interpolated_prev'] = df["is_interpolated"].shift(1)
    # df['is_interpolated_next'] = df["is_interpolated"].shift(-1)
    df["is_interpolated"] = df["is_interpolated"] | df['is_interpolated_prev']

    # Clean up temporary columns
    df.drop(columns=['beat_type_prev', 'beat_type_next', 'rr_interval_next', 'rr_interval_type_next'], inplace=True)

    return df


if __name__=="__main__":
    list_labels = ["N", "V", "N", "N", "N", "N", "N", "N", "N", "Q", "N", "V", "N", "N", "N", "N", "V", "N", "N", "V",'x']
    # list_labels = ["V", "N", "N", "V", "N", "N","N", "V", "N", "N", "V","N","Q"]
    # list_labels = ['Q','Q','Q','N','N','V','N','V','N','V']
    list_labels = ['N','V','N','V','V','N','N','V']
    nib_values = get_nib_values(list_labels, nib_cap=6, verbose=1)
    df = pd.DataFrame({"beat_type": list_labels, "nib": nib_values})
    print(df)