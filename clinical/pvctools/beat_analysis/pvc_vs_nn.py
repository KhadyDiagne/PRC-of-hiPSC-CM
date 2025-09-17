# src/pvctools/beat_analysis/pvc_vs_nn.py

"""
Functions to compute PVC freqency and NIB values as a function of NN

"""

import numpy as np
import pandas as pd
import os

from pvctools.utils.constants import map_nib_seq_to_beat_seq


def get_repeating_seq(str_beat_seq):
    """
    Determine if str_beat_seq has a repeating sequence of NIBs

    Args:
        str_beat_seq: string of N and V e.g. "NVNNNVNNVNVN"
        
    Returns:
        str: repeating sequence if found, otherwise "no repeat"
    
    For example:
        "NNNNNNNNNN" -> "no PVC"
        "NVNVNV" -> "(1)"
        "VNVNNVNVNNVNVNN" -> "(1,2)"
    
    """

    # Potential repeating NIB sequences
    max_len_rep_seq = 200

    dict_repeating_seq = dict()
    for key, value in map_nib_seq_to_beat_seq.items():
        # Create a repeating sequence of the correct length
        dict_repeating_seq[key] = value * int(max_len_rep_seq / len(value))

    for key, value in dict_repeating_seq.items():
        # Check if the provided string is containe withiin any of the repeating sequences
        if str_beat_seq in dict_repeating_seq[key]:
            return key

    return "no repeat"



def compute_pvc_nn_1hr(df_beats, sample_freq, beats_thresh=10):
    """
    Compute number of PVCs, proportion of beats that are PVCs, and NN avg using 1hr intervals.
    
    Parameters
    -------
    df_beats : pd.DataFrame
        DataFrame containing beat annotations with columns ['sample', 'beat_type', 'rr_interval_type', 'ts_approx']
    sample_freq : int
        Sampling frequency of the data in Hz.
    beats_thresh : int
        Minimum number of beats required in the 1hr interval to compute PVC stats.
    """
    
    list_pvc_data = []
    
    # Add columns in seconds and hours
    df_beats['time (s)'] = df_beats['sample'] / sample_freq
    df_beats['time (hr)'] = df_beats['time (s)'] / 3600
    df_beats["ts_approx (s)"] = df_beats["ts_approx"] / sample_freq
    
    # Add indices for each 1hr interval
    df_beats["idx_1hr"] = (df_beats["time (s)"] // 3600).astype(int)
    
    # Loop through each 1hr interval
    for idx in df_beats["idx_1hr"].unique():
        
        df = df_beats[df_beats['idx_1hr'] == idx].copy()
        
        # Count the number of N and V beats in the interval
        num_n = len(df[df["beat_type"] == "N"])
        num_v = len(df[df["beat_type"] == "V"])
        num_beats = num_n + num_v
        
        # If not enough beats, skip this interval
        if num_beats < beats_thresh:
            continue
        
        nn_avg = df['ts_approx (s)'].mean()  # Average NN interval in seconds
        hr_avg = 60 / nn_avg
        
        if num_beats == 0:
            prop_v = np.nan
        else:
            prop_v = num_v / num_beats
            
        pvc_data = {
            "idx_1hr": idx,
            "nn_avg (s)": nn_avg,
            "hr_avg (bpm)": hr_avg,
            "num_v": num_v,
            "prop_v": prop_v,
            "num_beats": num_beats,
        }
            
        list_pvc_data.append(pvc_data)

    df_pvc_nn = pd.DataFrame(list_pvc_data)
    
    return df_pvc_nn



# def compute_pvc_nn_1hr_contin_30s(df_beats, sample_freq, beats_thresh=10):
#     """
#     Compute number of PVCs, proportion of beats that are PVCs, and NN avg using 1hr intervals.
#     Only consider data that belongs to continuous 30s windows (only 'N' and 'V' beats).
#     Scale up total number of PVCs based on proportion of 30s windows that were continuous
    
    
#     Parameters
#     -------
#     df_beats : pd.DataFrame
#         DataFrame containing beat annotations with columns ['sample', 'beat_type', 'rr_interval_type', 'ts_approx']
#     sample_freq : int
#         Sampling frequency of the data in Hz.
#     beats_thresh : int
#         Minimum number of beats required in the 1hr interval to compute PVC stats.
#     """    
    
#     list_pvc_data = []
    
#     # Add columns in seconds and hours
#     df_beats['time (s)'] = df_beats['sample'] / sample_freq
#     df_beats['time (hr)'] = df_beats['time (s)'] / 3600
#     df_beats["ts_approx (s)"] = df_beats["ts_approx"] / sample_freq

    
#     # Add indices for 1hr and 30s windows
#     df_beats["idx_1hr"] = (df_beats["time (s)"] // 3600).astype(int)
#     df_beats["idx_30s"] = (df_beats["time (s)"] // 30).astype(int)
    
#     # Determine 30s windows that are continuous (only 'N' and 'V' beats)
#     grouped = df_beats.groupby("idx_30s")["beat_type"].apply(lambda x: set(x) == {"N", "V"})
    
#     # Add this back into the dataframe
#     df_beats['is_contin_30s'] = df_beats['idx_30s'].map(grouped).fillna(False)
    

#     list_pvc_data = []
#     # Compute over 1hr intervals
#     for idx_1hr in df_beats["idx_1hr"].unique():

#         # Get all continuous 30s intervals
#         df = df_beats[
#             (df_beats["idx_1hr"] == idx_1hr) & (df_beats["is_contin_30s"])
#         ]
#         # Count number of continuous 30s intervals
#         num_30s_contin = len(df["idx_30s"].unique())

#         # If none, cannot compute
#         if num_30s_contin == 0:
#             continue

#         # Count the number of N and V beats in the interval
#         num_n = len(df[df["beat_type"] == "N"])
#         num_v = len(df[df["beat_type"] == "V"])
#         num_beats = num_n + num_v
        
#         # If not enough beats, skip this interval
#         if num_beats < beats_thresh:
#             continue
        
#         nn_avg = df['ts_approx (s)'].mean()  # Average NN interval in seconds
#         hr_avg = 60 / nn_avg
        
#         if num_beats == 0:
#             prop_v = np.nan
#         else:
#             prop_v = num_v / num_beats
        
#         # Scale number of PVCs to the hour
#         num_v_scaled = num_v * (3600 / (30 * num_30s_contin))
        
#         pvc_data = {
#             "idx_1hr": idx_1hr,
#             "nn_avg (s)": nn_avg,
#             "hr_avg (bpm)": hr_avg,
#             "num_v_scaled": num_v_scaled,
#             "prop_v": prop_v,
#             "num_beats": num_beats,
#         }
        
#         list_pvc_data.append(pvc_data)

#     df_pvc_nn = pd.DataFrame(list_pvc_data)

#     return df_pvc_nn



def compute_pvc_nn_1min(df_beats, sample_freq):
    """
    Compute
        - number of PVCs
        - proportion of beats that are PVCs
        - average NN interval
        - whether data is continuous (only 'N' and 'V' beats)
        - whether data is in a repeating rhythm (e.g. "NVNVNV" or "VNVNNVNN")
    for each 1 minute interval in the data.
    
    Parameters
    ----------
    df_beats : pd.DataFrame
        DataFrame containing beat annotations with columns ['sample', 'beat_type', 'rr_interval_type', 'ts_approx']
    
    """

    # Ensure required columns are present
    required_columns = ['sample', 'beat_type', 'rr_interval_type', 'ts_approx']
    for col in required_columns:
        if col not in df_beats.columns:
            raise ValueError(f"Missing required column: {col} in df_beats")
    
    # Convert columns to seconds
    df_beats['time (s)'] = df_beats['sample'] / sample_freq
    df_beats['ts_approx (s)'] = df_beats['ts_approx'] / sample_freq
    df_beats['rr_interval (s)'] = df_beats['rr_interval'] / sample_freq
    
    # Add indices for 1min intervals
    df_beats["idx_1min"] = (df_beats["time (s)"] // 60).astype(int)

    list_pvc_data = []
    # Compute over 1min intervals
    for idx_1min in df_beats["idx_1min"].unique():
        df = df_beats[df_beats["idx_1min"] == idx_1min].copy()

        # Check to see that ts_approx is defined here (i.e. enough beats to have computed it)
        if np.isnan(df["ts_approx (s)"].iloc[0]):
            continue

        # Check to see if data is continuous (only 'N' and 'V' beats)
        beat_types = df["beat_type"].unique()
        if set(beat_types) - {"N", "V"}:
            is_contin = False
        else:
            is_contin = True

        # Check to see whether data has a repeating pattern of N and V
        if is_contin:
            beat_seq = df["beat_type"].values
            str_beat_seq = "".join(beat_seq)
            repeating_seq = get_repeating_seq(str_beat_seq)
        else:
            repeating_seq = "no repeat"

        # Count PVCs and get stats
        num_n = len(df[df["beat_type"] == "N"])
        num_v = len(df[df["beat_type"] == "V"])
        num_beats = num_n + num_v
        
        nn_avg = df['ts_approx (s)'].mean()  # Average NN interval in seconds
        hr_avg = 60 / nn_avg
        
        if num_beats == 0:
            prop_v = np.nan
        else:
            prop_v = num_v / num_beats
        
        # Get mean and std of coupling interval (if PVCs)
        if num_v > 0:
            nv_mean = (
                df[df["rr_interval_type"] == "NV"]["rr_interval (s)"].mean()
                / sample_freq
            )
            nv_std = (
                df[df["rr_interval_type"] == "NV"]["rr_interval (s)"].std()
                / sample_freq
            )

        else:
            nv_mean = np.nan
            nv_std = np.nan

        pvc_data = {
            "idx": idx_1min,
            "is_contin": is_contin,
            "repeating_seq": repeating_seq,
            "nn_avg (s)": nn_avg,
            "hr_avg (bpm)": hr_avg,
            "num_v": num_v,
            "prop_v": prop_v,
            "num_beats": num_beats,
            "nv_mean (s)": nv_mean,
            "nv_std (s)": nv_std,
        }

        list_pvc_data.append(pvc_data)

    df_pvc_nn = pd.DataFrame(list_pvc_data)

    return df_pvc_nn




def compute_pvc_nn_30s(df_beats, sample_freq):
    """
    Compute
        - number of PVCs
        - proportion of beats that are PVCs
        - average NN interval
        - whether data is continuous (only 'N' and 'V' beats)
        - whether data is in a repeating rhythm (e.g. "NVNVNV" or "VNVNNVNN")
    for each 30 second interval in the data.
    
    Parameters
    ----------
    df_beats : pd.DataFrame
        DataFrame containing beat annotations with columns ['sample', 'beat_type', 'rr_interval_type', 'ts_approx']
    
    """

    # Convert columns to seconds
    df_beats['time (s)'] = df_beats['sample'] / sample_freq
    df_beats['ts_approx (s)'] = df_beats['ts_approx'] / sample_freq
    df_beats['rr_interval (s)'] = df_beats['rr_interval'] / sample_freq
    
    # Add indices for 30s intervals
    df_beats["idx_30s"] = (df_beats["time (s)"] // 30).astype(int)

    list_pvc_data = []
    # Compute over 30s intervals
    for idx_30s in df_beats["idx_30s"].unique():
        df = df_beats[df_beats["idx_30s"] == idx_30s].copy()

        # Check to see that ts_approx is defined here (i.e. enough beats to have computed it)
        if np.isnan(df["ts_approx (s)"].iloc[0]):
            continue

        # Check to see if data is continuous (only 'N' and 'V' beats)
        beat_types = df["beat_type"].unique()
        if set(beat_types) - {"N", "V"}:
            is_contin = False
        else:
            is_contin = True

        # Check to see whether data has a repeating pattern of N and V
        if is_contin:
            beat_seq = df["beat_type"].values
            str_beat_seq = "".join(beat_seq)
            repeating_seq = get_repeating_seq(str_beat_seq)
        else:
            repeating_seq = "no repeat"

        # Count PVCs and get stats
        num_n = len(df[df["beat_type"] == "N"])
        num_v = len(df[df["beat_type"] == "V"])
        num_beats = num_n + num_v
        
        nn_avg = df['ts_approx (s)'].mean()  # Average NN interval in seconds
        hr_avg = 60 / nn_avg
        
        if num_beats == 0:
            prop_v = np.nan
        else:
            prop_v = num_v / num_beats
        
        # Get mean and std of coupling interval (if PVCs)
        if num_v > 0:
            nv_mean = (
                df[df["rr_interval_type"] == "NV"]["rr_interval (s)"].mean()
                / sample_freq
            )
            nv_std = (
                df[df["rr_interval_type"] == "NV"]["rr_interval (s)"].std()
                / sample_freq
            )

        else:
            nv_mean = np.nan
            nv_std = np.nan

        pvc_data = {
            "idx": idx_30s,
            "is_contin": is_contin,
            "repeating_seq": repeating_seq,
            "nn_avg (s)": nn_avg,
            "hr_avg (bpm)": hr_avg,
            "num_v": num_v,
            "prop_v": prop_v,
            "num_beats": num_beats,
            "nv_mean (s)": nv_mean,
            "nv_std (s)": nv_std,
        }

        list_pvc_data.append(pvc_data)

    df_pvc_nn = pd.DataFrame(list_pvc_data)

    return df_pvc_nn




if __name__ == "__main__":
    
    # Example usage
    from pvctools.core.patient import PatientRecord
    from pvctools.utils.constants import DATA_ROOT_TMB_MAC
    
    # Example usage
    cohort = 'ubc_registry'
    record_id = 'AC4182'
    filepath = os.path.join(DATA_ROOT_TMB_MAC, cohort, "wfdb", f"{record_id}.hea")
    p = PatientRecord(filepath=filepath)
    p.load_hea_file()
    p.load_ann_file(sampfrom=0, sampto=250*60*60*24)
    p.process_intervals()
    df_beats = p.df_beats.copy()
    
    print('compute PVC vs NN stats')
    # df_pvc_nn = compute_pvc_nn_1hr_contin_30s(df_beats, p.sample_freq, beats_thresh=10)
    
    df_pvc_nn = compute_pvc_nn_1min(df_beats, p.sample_freq)
    print(df_pvc_nn)
    
    
    
    
    
