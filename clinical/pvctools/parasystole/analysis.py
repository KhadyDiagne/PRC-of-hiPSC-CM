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

def get_rotation_number(list_phases):
    """
    Calculate the rotation number of a phase trajectory.
    The rotation number is the average change in phase per time step, normalized to 2*pi.
    
    Input:
        list_phases: list of phase values
    
    Output:
        rotation_number: average change in phase per time step, normalized to 2*pi
    """
    if len(list_phases) < 2:
        return np.nan
    
    # Calculate the differences between consecutive phases
    phase_diffs = np.diff(list_phases)
    
    # Normalize the differences to [0, 2*pi]
    phase_diffs = (phase_diffs + np.pi) % (2 * np.pi) - np.pi
    
    # Calculate the average change in phase
    avg_phase_diff = np.mean(phase_diffs)
    
    # Normalize to [0, 1]
    rotation_number = avg_phase_diff / (2 * np.pi)
    
    return rotation_number