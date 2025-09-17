# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    fit_parasystole_to_clinical.py                     :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/06/18 15:36:08 by tbury             #+#    #+#              #
#    Updated: 2025/08/10 10:23:55 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #


"""

Functions to fit parasystole models to Holter data.

"""

import numpy as np
import pandas as pd
import os
from functools import partial

from scipy.stats import ks_2samp, ks_1samp
from itertools import product

import time

start_time = time.time()

from scipy.stats import linregress, pearsonr

# from hyppo.ksample import Energy

import sys
import random 

# sys.path.append("dash_mp_humanPRC")

import plotly.express as px
import plotly.graph_objects as go
import plotly.express.colors as cols
from plotly.subplots import make_subplots

from pvctools.core.patient import PatientRecord

from pvctools.parasystole.prc import prc_piecewise_poly, prc_linear
from pvctools.parasystole.simulation import simulate_phase_map, phase_to_time
from pvctools.parasystole.maps import map_modpara_delay
from pvctools.utils.constants import PRC_PARAMS_PIECEWISE_POLY_A


def fit_parasystole_poly_prc_to_clinical(
    df_beats_patient,
    ts=None,
    te_range=(1.2, 3.0, 0.05),
    tlag_range=(0, 0.6, 0.05),
    theta_range=0.45,
    S_range=0.80,
    phi_r_range=0.71,
    interpolated_range=False,
    similarity_measures=["mae_intervals", "mae_labels"],
    tmax=100,
    tburn=100,
    phi0=0.2,
    stop_within_tol=False,
    stop_within_tol_params=dict(measure="mae_intervals", tol=0.05),
    **kwargs,
):
    """
    Fit the modulated parasystole model with the piecewise polynomial PRC to a section of clinical data.
    
    Parameters
    ----------
    df_beats_patient : pd.DataFrame
        DataFrame with columns ['time (s)', 'beat_type', 'rr_interval (s)'].
    ts : float, optional
        Sinus cycle length of model. If None, will be determined from the data.
    te_range : tuple or float
        Range of ectopic cycle lengths to test (start, stop, step) or single float.
    tlag_range : tuple or float
        Range of lag times to test (start, stop, step) or single float
    theta_range :  tuple or float
        Range of theta values to test (start, stop, step) or single float.
    S_range : tuple or float
        Range of S values to test (start, stop, step) or single float.
    phi_r_range : tuple or float
        Range of phi_r values to test (start, stop, step) or single float.
    interpolated_range : tuple or bool
        If True, will use model that permits interpolated beats. If False, will use model that does not permit interpolated beats.
    similarity_measures : list of str
        List of error measures to use for fitting. Options are 'mae_intervals', 'mae_labels', 'ks_test',
    tmax : int
        Number of iterations of model to run for each parameter combination.
    tburn : int
        Number of iterations to discard at the start of the model run (burn-in period).
    phi0 : float
        Initial condition for the model
    stop_within_tol : bool
        Whether to stop fitting when the error is within a certain tolerance.
    stop_within_tol_params : dict
        Parameters for stopping within tolerance. Should contain 'measure' (str) and 'tol' (float).
    **kwargs : dict
        Additional keyword arguments to the similarity scores function
    
    """
    
        # -------- Get parameter values to loop through
    def generate_values(val):
        """Helper function to generate values from a range or return a fixed value."""
        if isinstance(val, tuple):
            return np.arange(*val)
        return [val]  # Return as a single-element list if it's a constant

    te_vals = generate_values(te_range)
    tlag_vals = generate_values(tlag_range)
    theta_vals = generate_values(theta_range)
    S_vals = generate_values(S_range)
    phi_r_vals = generate_values(phi_r_range)

    if interpolated_range == True:
        interpolated_vals = [True]
    elif interpolated_range == False:
        interpolated_vals = [False]
    else:
        interpolated_vals = [True, False]


    num_param_combos = (
        len(te_vals)
        * len(tlag_vals)
        * len(theta_vals)
        * len(S_vals)
        * len(phi_r_vals)
        * len(interpolated_vals)
    )
    print(f"number param combinations = {num_param_combos}")
    list_scores = []

    # Loop through all combinations of parameters
    all_combinations = list(product(te_vals, tlag_vals, theta_vals, S_vals, phi_r_vals, interpolated_vals))

    if stop_within_tol is True:
        # Shuffle the list of parameter values if stopping when reached some tolerance
        random.shuffle(all_combinations)

    for te, tlag, theta, S, phi_r, allow_interpolated in all_combinations:

        prc_params = PRC_PARAMS_PIECEWISE_POLY_A
        prc_params.update(dict(S=S, phi_r=phi_r))

        phase_map = partial(map_modpara_delay, ts=ts,te=te, theta=theta,
                            tlag=tlag, allow_interpolated=allow_interpolated,
                            prc_fn = prc_piecewise_poly,
                            prc_params = prc_params
        )
        # Simulate model
        phi_traj = simulate_phase_map(phase_map, phi0=phi0, tmax=tmax, tburn=tburn)  

        # Get beat time series from phase data
        df_beats_model = phase_to_time(
            phi_traj,
            ts=ts,
            te=te,
            theta=theta,
            allow_interpolated=allow_interpolated,
        )
        
        # Add a sample frequency column to mimic Holter recording
        df_beats_model['sample'] = df_beats_model['time'] * 250  # Assuming sample frequency of 250 Hz
        
        # Process the beats
        p_model = PatientRecord(df_beats=df_beats_model, sample_freq=250, verbose=0)
        p_model.process_intervals()
        df_beats_model = p_model.df_beats.copy()
        df_beats_model['time (s)'] = df_beats_model['sample'] / p_model.sample_freq  # Convert to seconds
        df_beats_model['rr_interval (s)'] = df_beats_model['rr_interval'] / p_model.sample_freq  # Convert to seconds

        scores = compute_similarity_scores(
            df_beats_patient,
            df_beats_model,
            measures=similarity_measures,
            **kwargs,
        )
        
        scores["te"] = te
        scores["tlag"] = tlag
        scores["theta"] = theta
        scores["S"] = S
        scores["phi_r"] = phi_r
        scores["allow_interpolated"] = allow_interpolated
        list_scores.append(scores)

        # Check if the stopping condition is met
        if stop_within_tol:
            if scores[stop_within_tol_params["measure"]] < stop_within_tol_params["tol"]:
                print(f"Stopping early at te={te}, tlag={tlag}, theta={theta}, S={S}, phi_r={phi_r}")
                break

    df_scores = pd.DataFrame(list_scores)
    return df_scores


def compute_similarity_scores(df_beats_patient, df_beats_model, measures=None, max_shift=20):
    """
    Compute similarity scores between RR intervals of patient data and model simulation.

    Model simulation should be contain more beats than patient data to allow
    different shifts to be checked

    Parameters
    ----------
    df_beats_patient : pandas DataFrame
        DataFrame containing the patient's beat data with columns ['beat_type', 'rr_interval_type', 'rr_interval (s)', 'nib']
    df_beats_model : pandas DataFrame
        DataFrame containing the model's beat data with columns ['beat_type', 'rr_interval_type', 'rr_interval (s)', 'nib']
    measures : list of str, optional
        List of similarity scores to compute. Options are:
        - 'mae_intervals': Mean Absolute Error of RR intervals
        - 'mae_labels': Mean Absolute Error of beat labels
        - 'mae_nib': Mean Absolute Error of NIB distribution
        - 'mae_nv': Mean Absolute Error of NV distribution
        - 'victor_purpura': Victor-Purpura distance
        - 'van_rossum': Van Rossum distance
        - 'ks_test': Kolmogorov-Smirnov test statistic
        - 'kl_divergence': Kullback-Leibler divergence
    max_shift : int, optional
        Maximum number of shifts to apply to the model data when comparing with patient data.
        If the model data has more beats than the patient data, this allows for alignment of the two time series.
        
    Returns
    -------
    scores : dict
        Dictionary containing computed similarity scores. Keys are the measure names and values are the computed scores.

    """
    
    # Check the required columns are in the dataframes
    required_columns = ["beat_type", "rr_interval_type", "rr_interval (s)", "nib"]
    for col in required_columns:
        if col not in df_beats_patient.columns:
            raise ValueError(f"Patient DataFrame must contain column '{col}'")
        if col not in df_beats_model.columns:
            raise ValueError(f"Model DataFrame must contain column '{col}'")
    

    # Default to all measures if not specified
    available_measures = [
        "mae_intervals",
        "mae_labels",
        "mae_nib",
        "mae_nv",
        "victor_purpura",
        "van_rossum",
        "ks_test",
        "kl_divergence",
    ]
    if measures is None:
        measures = available_measures

    # Validate requested measures
    for measure in measures:
        if measure not in available_measures:
            raise ValueError(
                f"Invalid measure '{measure}'. Available measures: {available_measures}"
            )

    # Compute selected measures
    scores = {}

    if "mae_nib" in measures:

        # Get NIB distribution of patient
        nib_dist_patient = df_beats_patient["nib"].value_counts()
        nib_dist_patient = nib_dist_patient.reindex(np.arange(10), fill_value=0)
        nib_dist_patient = nib_dist_patient / (nib_dist_patient.index + 1)

        # Get NIB distribution of model
        nib_dist_model = df_beats_model["nib"].value_counts()
        nib_dist_model = nib_dist_model.reindex(np.arange(10), fill_value=0)
        nib_dist_model = nib_dist_model / (nib_dist_model.index + 1)

        # Mean absolute error between NIB distributions
        mae_nib = (abs(nib_dist_model - nib_dist_patient)).sum()
        scores["mae_nib"] = mae_nib

    if "mae_nv" in measures:

        # Get NV distribution of patient
        df_nv = df_beats_patient[df_beats_patient["rr_interval_type"] == "NV"]
        hist, bin_edges = np.histogram(
            df_nv["rr_interval (s)"], bins=20, range=[0.2, 1.2], density=False
        )
        nv_dist_patient = pd.Series(data=hist, index=bin_edges[:-1])

        # Get NV distribution of model
        df_nv = df_beats_model[df_beats_model["rr_interval_type"] == "NV"]
        hist, bin_edges = np.histogram(
            df_nv["rr_interval (s)"], bins=20, range=[0.2, 1.2], density=False
        )
        nv_dist_model = pd.Series(data=hist, index=bin_edges[:-1])

        # Difference in mean and difference in std for CI
        # (this is a better appraoch as NV is a continuous measure, unlike NIB)
        # note: this can be nan if there are no PVCs - in which case does not contribute to overall MSE
        nv_vals_model = df_beats_model[
            df_beats_model["rr_interval_type"] == "NV"
        ]["rr_interval (s)"]
        nv_vals_patient = df_beats_patient[df_beats_patient["rr_interval_type"] == "NV"][
            "rr_interval (s)"
        ]
        # Mean absolute errors
        mae_mean_nv = abs(nv_vals_model.mean() - nv_vals_patient.mean())
        mae_std_nv = abs(nv_vals_model.std() - nv_vals_patient.std())
        mae_nv = mae_mean_nv + mae_std_nv
        scores["mae_nv"] = mae_nv


    if "mae_intervals" in measures:

        # Check that df_beats_model is sufficiently long
        if len(df_beats_model) < len(df_beats_patient) + max_shift:
            raise ValueError(
                "Model DataFrame must have more beats than patient DataFrame plus max_shift"
            )
        
        list_mae_intervals = []
        num_beats = len(df_beats_patient)

        for shift in np.arange(max_shift):
            idx_start = len(df_beats_model) - num_beats - shift
            idx_end = idx_start + num_beats

            # compute MAE in intervals
            mae_intervals = abs(
                df_beats_model.iloc[idx_start:idx_end]["rr_interval (s)"].values
                - df_beats_patient["rr_interval (s)"].values
            ).mean()
            list_mae_intervals.append(mae_intervals)
        min_mae_intervals = min(list_mae_intervals)
        scores["mae_intervals"] = min_mae_intervals

    if "mae_labels" in measures:
        # Check that df_beats_model is sufficiently long
        if len(df_beats_model) < len(df_beats_patient) + max_shift:
            raise ValueError(
                "Model DataFrame must have more beats than patient DataFrame plus max_shift"
            )
            
        list_mae_labels = []
        num_beats = len(df_beats_patient)

        for shift in np.arange(max_shift):
            idx_start = len(df_beats_model) - num_beats - shift
            idx_end = idx_start + num_beats

            mae_labels = (
                (
                    df_beats_model.iloc[idx_start:idx_end]["beat_type"].values
                    != df_beats_patient["beat_type"].values
                )
                .astype(int)
                .mean()
            )
            list_mae_labels.append(mae_labels)

        min_mae_labels = min(list_mae_labels)
        scores["mae_labels"] = min_mae_labels


    if "ks_test" in measures:
        dist_patient = df_beats_patient['rr_interval (s)'].values
        dist_model = df_beats_model['rr_interval (s)'].values
        # Kolmogorov-Smirnov test
        ks_statistic, p_value = ks_2samp(dist_model,dist_patient)
        scores["ks_test"] = ks_statistic
        scores["ks_p_value"] = p_value
        scores["neg_ks_p_value"] = -p_value

    if "kl_divergence" in measures:
        # KL divergence
        hist_patient, _ = np.histogram(df_beats_patient["rr_interval (s)"], bins=20, density=True)
        hist_model, _ = np.histogram(df_beats_model["rr_interval (s)"], bins=20, density=True)

        # Avoid division by zero
        hist_patient[hist_patient == 0] = 1e-10
        hist_model[hist_model == 0] = 1e-10

        kl_divergence = np.sum(hist_patient * np.log(hist_patient / hist_model))
        scores["kl_divergence"] = kl_divergence

    return scores


def make_heatmap_similarity_scores(df_scores):
    """
    Create a heatmap of similarity scores from a DataFrame of scores.

    Parameters
    ----------
    df_scores : pd.DataFrame
        DataFrame containing the similarity scores with columns ['te', 'tlag', 'theta', 'S', 'phi_r', 'allow_interpolated', 'measure'].
    
    Returns
    -------
    fig : plotly.graph_objects.Figure
        Heatmap figure showing the similarity scores.
    
    """
    raise NotImplementedError("This function is not implemented yet.")





if __name__ == "__main__":
    
    from pvctools.core.patient import PatientRecord
    from pvctools.utils.constants import DATA_ROOT_TMB_MAC
    
    # Example usage
    cohort = 'ubc_registry'
    record_id = 'AC4182'
    filepath = os.path.join(DATA_ROOT_TMB_MAC, cohort, "wfdb", f"{record_id}.hea")
    p = PatientRecord(filepath=filepath)
    p.load_hea_file()
    p.load_ann_file(sampfrom=250*60*60*2, sampto=250*60*60*3)
    p.process_intervals()
    df_beats = p.df_beats.copy()
    df_beats['rr_interval (s)'] = df_beats['rr_interval']/p.sample_freq
    
    # Use sections with no Q beats
    df_beats_patient = df_beats.iloc[-400:-300]
    df_beats_model = df_beats.iloc[-200:-78]

    df_scores = compute_similarity_scores(df_beats_patient, df_beats_model,max_shift=20)
    print(df_scores)
    