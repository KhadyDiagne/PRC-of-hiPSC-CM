#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue May  3 15:53:01 2022

Masks to detect parasystole from Holter data

@author: tbury
"""

import numpy as np
import pandas as pd
import os
import re


def find_parasystole_sequences_march_in(
    df_beats, num_pvc_in_cycle=2, num_nn_btw_marching=1, num_cycles=1
):
    """
    Finds the starting indices of a sequence of beats that "march in"
    Coupling intervals getting longer in bigeminy, until an NN interval occurs
    
    Parameters:
        df_beats: DataFrame with columns 'sample', 'beat_type' and 'rr_interval'
        num_pvc_in_cycle: Number of PVCs in a cycle of bigeminy with increasing coupling intervals
        num_nn_btw_marching: Number of NN intervals between the marching coupling interval sections
        num_cycles: Number of repeating cycles
        
    Returns:
        List of starting indices of valid sequences
    """

    # Check if the input DataFrame has the required columns
    required_columns = ["sample", "beat_type", "rr_interval"]
    if not all(col in df_beats.columns for col in required_columns):
        raise ValueError(f"Input DataFrame must contain the following columns: {required_columns}")
    
    
    mask_single_cycle = "NV" * num_pvc_in_cycle + "N" * num_nn_btw_marching
    mask_beat_seq = mask_single_cycle * num_cycles + "N"
    # print(mask_beat_seq)

    len_mask = len(mask_beat_seq)
    len_single_cycle = len(mask_single_cycle)

    # interval constrains
    def interval_constraints(mask, intervals):
        """
        Checks if the given intervals satisfy the required conditions within a given cycle
        - strictly increasing NV intervals
        - strictly decreasing VN intervals
        - NN is longer than all NV intervals and shorter than all VN intervals
        """

        indices_nv = [match.start() for match in re.finditer(r"NV", mask)]
        nv_intervals = intervals[indices_nv]

        indices_vn = [match.start() for match in re.finditer(r"VN", mask)]
        vn_intervals = intervals[indices_vn]

        indices_nn = [match.start() for match in re.finditer(r"NN", mask)]
        nn_intervals = intervals[indices_nn]

        # condition of strictly increasing NV intervals
        c1 = np.all(np.diff(nv_intervals) > 0)

        # condition of strictly decreasing VN intervals
        c2 = np.all(np.diff(vn_intervals) < 0)

        # condition of NN interval being less than VN and greater than NV intervals
        c3 = np.all(max(nv_intervals) < nn_intervals)
        c4 = np.all(nn_intervals < min(vn_intervals))

        return c1 and c2 and c3 and c4

    # Convert type labels into a single string for fast pattern matching
    str_beats = "".join(df_beats["beat_type"].values)

    indices = []
    n = len(str_beats)

    for i in range(n - len_mask):
        if str_beats[i : i + len_mask] == mask_beat_seq:
            # print("mask found")

            list_bool = []
            # Loop through cycles and check interval condition
            for idx_cycle in range(num_cycles):
                idx_start = i + 1 + idx_cycle * len_single_cycle
                idx_end = i + 1 + (idx_cycle + 1) * len_single_cycle
                intervals_cycle = df_beats["rr_interval"][idx_start:idx_end].values
                # print(intervals_cycle)
                interval_constraints_satisfied = interval_constraints(
                    mask_single_cycle + "N", intervals_cycle
                )
                list_bool.append(interval_constraints_satisfied)

            if np.all(list_bool):
                indices.append(i)

    # Convert indices to sample numbers
    sample_numbers = [df_beats["sample"].iloc[i] for i in indices]
    return sample_numbers


def find_parasystole_sequences_march_out(
    df_beats, num_pvc_in_cycle=2, num_nn_btw_marching=1, num_cycles=1
):
    """
    Finds the starting indices of a sequence of beats that "march out"
    Coupling intervals getting shorter in bigeminy, until an NN interval occurs
    
    Parameters:
        df_beats: DataFrame with columns 'sample', 'beat_type' and 'rr_interval'
        num_pvc_in_cycle: Number of PVCs in a cycle of bigeminy with decreasing coupling intervals
        num_nn_btw_marching: Number of NN intervals between the marching coupling interval sections
        num_cycles: Number of repeating cycles
        
    Returns:
        List of starating sample numbers of valid sequences
    """

    # Check if the input DataFrame has the required columns
    required_columns = ["sample", "beat_type", "rr_interval"]
    if not all(col in df_beats.columns for col in required_columns):
        raise ValueError(f"Input DataFrame must contain the following columns: {required_columns}")
    
    mask_single_cycle = "N" * num_nn_btw_marching + "NV" * num_pvc_in_cycle
    mask_beat_seq = mask_single_cycle * num_cycles + "N"
    # print(mask_beat_seq)

    len_mask = len(mask_beat_seq)
    len_single_cycle = len(mask_single_cycle)

    # interval constrains
    def interval_constraints(mask, intervals):
        """
        Checks if the given intervals satisfy the required conditions within a given cycle
        - strictly decreasing NV intervals
        - strictly increasing VN intervals
        - NN is longer than all NV intervals and shorter than all VN intervals
        """

        indices_nv = [match.start() for match in re.finditer(r"NV", mask)]
        nv_intervals = intervals[indices_nv]

        indices_vn = [match.start() for match in re.finditer(r"VN", mask)]
        vn_intervals = intervals[indices_vn]

        indices_nn = [match.start() for match in re.finditer(r"NN", mask)]
        nn_intervals = intervals[indices_nn]

        # condition of strictly decreasing NV intervals
        c1 = np.all(np.diff(nv_intervals) < 0)

        # condition of strictly increasing VN intervals
        c2 = np.all(np.diff(vn_intervals) > 0)

        # condition of NN interval being less than VN and greater than NV intervals
        c3 = np.all(max(nv_intervals) < nn_intervals)
        c4 = np.all(nn_intervals < min(vn_intervals))

        return c1 and c2 and c3 and c4

    # Convert type labels into a single string for fast pattern matching
    str_beats = "".join(df_beats["beat_type"].values)

    indices = []
    n = len(str_beats)

    for i in range(n - len_mask):
        if str_beats[i : i + len_mask] == mask_beat_seq:
            # print("mask found")

            list_bool = []
            # Loop through cycles and check interval condition
            for idx_cycle in range(num_cycles):
                idx_start = i + 1 + idx_cycle * len_single_cycle
                idx_end = i + 1 + (idx_cycle + 1) * len_single_cycle
                intervals_cycle = df_beats["rr_interval"][idx_start:idx_end].values
                # print(intervals_cycle)
                interval_constraints_satisfied = interval_constraints(
                    mask_single_cycle + "N", intervals_cycle
                )
                list_bool.append(interval_constraints_satisfied)

            if np.all(list_bool):
                indices.append(i)

    # Convert indices to sample numbers
    sample_numbers = [df_beats["sample"].iloc[i] for i in indices]
    
    return sample_numbers

