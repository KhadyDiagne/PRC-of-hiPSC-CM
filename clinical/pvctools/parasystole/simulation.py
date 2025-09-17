# src/pvctools/parasystole/simulation.py

import numpy as np
import pandas as pd

import plotly.express as px
import plotly.graph_objects as go
import plotly.express.colors as cols

import inspect

from datetime import datetime

from pvctools.parasystole.prc import (
    prc_courtemanche_e,
    prc_diagne,
    prc_linear,
)

from pvctools.parasystole.maps import map_modpara_delay


def simulate_phase_map(
        phase_map,
        phi0=0.2,
        tburn=100,
        tmax=100,
        ):
    """
    Simulate a phase map
    Generate a phase trajectory by iterating the function phase_map.

    Input:
        phase_map: function phi_{i+1} = f(phi_{i})
        phi0: initial condition
        tburn: number of iterations to burn in
        tmax: number of iterations

    Output:
        list_phi: list of phase values after nmax iterations
    """

    list_phi = []
    phi = phi0

    # Run burn in period
    for _ in range(tburn):
        phi = phase_map(phi)
    list_phi.append(phi)

    # Loop through tmax iterations
    for n in range(tmax):
        phi = phase_map(phi)
        list_phi.append(phi)
    
    return list_phi


# function to simulate a phase map, but where a parameter of the phase map can vary over time
def simulate_phase_map_varying_param(
        phase_map,
        param_values,
        phi0=0.2,
        ):
    """
    Simulate a phase map with a varying parameter
    Generate a phase trajectory by iterating the function phase_map with varying parameters.
    Input:
        phase_map: function phi_{i+1} = f(phi_{i}, param)
        param_values: list of parameter values for each iteration. If np.nan, map returns np.nan and phase is passed forward.
        phi0: initial condition
        tburn: number of iterations to burn in
        tmax: number of iterations
    Output:
        list_phi: list of phase values after nmax iterations
    """

    list_phi = []
    phi = phi0
    # Loop through iterations
    for n in range(len(param_values)):
        if np.isnan(param_values[n]):
            # If parameter is NaN, skip this iteration
            list_phi.append(np.nan)
            continue
        # Update phase
        phi = phase_map(phi, param_values[n])
        list_phi.append(phi)
    return list_phi



def phase_to_time(phi_traj, ts=0.8, te=1.75, theta=0.4, show_skipped_beats=False, allow_interpolated=True):
    """
    Generate a beat time series from a list of phase values.
    Assumes the modulated parasystole with delay model from Bury et al. 2023. Chaos.

    Parameters:
    ----------
    phi_traj : list or np.ndarray
        List of phase values (normalized to [0, 1)) for each beat.
    ts : float or list/np.ndarray
        Sinus cycle length (can vary per beat).
    te : float
        Ectopic cycle length.
    theta : float
        Refractory period.
    show_skipped_beats : bool
        Whether to show beats that were suppressed/skipped.
    allow_interpolated : bool
        Whether to use allow_interpolated boundaries for PVC categories.

    Returns:
    -------
    pd.DataFrame
        DataFrame with columns ['time', 'beat_type'] where beat_type is one of:
        'N', 'V', 'xN', or 'xV'.
    """

    phi_traj = np.asarray(phi_traj)
    nmax = len(phi_traj)

    # Handle possibly varying ts values
    if isinstance(ts, (list, np.ndarray)):
        ts_vals = np.asarray(ts)[np.arange(nmax) % len(ts)]
    else:
        ts_vals = np.full(nmax, ts)

    # Initialise list of beats to have form (time, type)
    list_beats = []
    # Initial time
    t = 0
    

    for i in range(nmax):
        phi = phi_traj[i]
        ts_i = ts_vals[i]

        if allow_interpolated:
            resetting_bound = min(theta / te, (ts_i - theta) / te)
        else:
            resetting_bound = (ts_i - theta) / te

        # If phase is NaN
        if np.isnan(phi):
            # Add an unclassified beat
            list_beats.append((t, "Q"))
            t += 1
            continue
        
        # print(ts_i, phi)
        # Beat combo : V (N)
        if (phi >= 0) & (phi < resetting_bound):
            # Sinus beat
            t_sinus = t
            type_sinus = "xN"
            # Ectopic beat
            t_ectopic = t - phi * te
            type_ectopic = "V"

            # Append list
            list_beats.append((t_ectopic, type_ectopic))
            if show_skipped_beats:
                list_beats.append((t_sinus, type_sinus))

            # Update time
            t += ts_i
            continue

        # Beat combo : V N (interpolated PVC)
        if allow_interpolated:
            if (phi >= theta / te) & (phi < (ts_i - theta) / te):
                # Sinus beat
                t_sinus = t
                type_sinus = "N"
                # Ectopic beat
                t_ectopic = t - phi * te
                type_ectopic = "V"

                # Append list
                list_beats.append((t_ectopic, type_ectopic))
                list_beats.append((t_sinus, type_sinus))

                # Update time
                t += ts_i
                continue

        # Beat combo : (V) N
        if (phi >= (ts_i - theta) / te) & (phi < ts_i / te):
            # Sinus beat
            t_sinus = t
            type_sinus = "N"
            # Ectopic beat
            t_ectopic = t - phi * te
            type_ectopic = "xV"

            # Append list
            if show_skipped_beats:
                list_beats.append((t_ectopic, type_ectopic))
            list_beats.append((t_sinus, type_sinus))

            # Update time
            t += ts_i
            continue

        # Beat combo : N
        if (phi >= ts_i / te) & (phi < 1):
            # Sinus beat
            t_sinus = t
            type_sinus = "N"
            # Ectopic beat
            # None

            # Append list
            list_beats.append((t_sinus, type_sinus))

            # Update time
            t += ts_i
            continue

    # Make dataframe for beat data
    df_beats = pd.DataFrame(
        {
            "time": [tup[0] for tup in list_beats],
            "beat_type": [tup[1] for tup in list_beats],
        }
    )

    return df_beats



def get_prop_v_from_phase(phi_traj, ts=0.8, te=1.75, theta=0.4, allow_interpolated=True):
    """
    Calculate the proportion of V beats in a phase trajectory.
    This function is faster than using phase_to_time as it runs using parallelization. 
    
    Input:
        phi_traj: list or np.ndarray of phase values
        ts: sinus cycle length (can vary per beat)
        te: ectopic cycle length
        theta: refractory period
        allow_interpolated: whether to allow for interpolated PVCs
    Output:
        prop_v: proportion of V beats in the phase trajectory
    """
    
    arr_phi = np.asarray(phi_traj)
    
    if allow_interpolated:
        
        resetting_bound = min(theta / te, (ts - theta) / te)

        
        region_v_xn = (0 <= arr_phi) & (arr_phi < resetting_bound)
        region_v_n = (resetting_bound <= arr_phi) & (arr_phi < ((ts - theta) / te))
        region_xv_n = ((ts - theta) / te <= arr_phi) & (arr_phi < ts / te)
        region_n = (ts / te <= arr_phi) & (arr_phi < 1)
        arr_nan = np.isnan(arr_phi)
        
        # Count the number of V beats
        num_v = np.sum(region_v_xn) + np.sum(region_v_n)
        # Count then mber of N beats
        num_n = np.sum(region_v_n) + np.sum(region_xv_n) + np.sum(region_n)
        # Get proportion V
        prop_v = num_v / (num_n + num_v) if (num_n + num_v) > 0 else np.nan
        
        
    else:
        
        resetting_bound = (ts - theta) / te      
          
        region_v_xn = (0 <= arr_phi) & (arr_phi < resetting_bound)
        region_xv_n = (resetting_bound <=arr_phi) & (arr_phi < ts / te)
        region_n = ( ts / te <=arr_phi) & (arr_phi < 1)
        arr_nan = np.isnan(arr_phi)
        
        # Count the number of V beats
        num_v = np.sum(region_v_xn) 
        # Count then mber of N beats
        num_n = np.sum(region_xv_n) + np.sum(region_n)
        # Get proportion V
        prop_v = num_v / (num_n + num_v) if (num_n + num_v) > 0 else np.nan
        
    return prop_v

