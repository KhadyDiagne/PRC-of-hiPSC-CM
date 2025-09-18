# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    fig5f_parasystole_vary_tlag_phir.py                :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/06/11 11:41:06 by tbury             #+#    #+#              #
#    Updated: 2025/09/18 10:02:11 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

"""
Make heatmaps of entrainment regions for model of modulated parasystole with delay
Vary tlag, vary phir, vary tau
Stationary sims.
"""

import os
import numpy as np
import pandas as pd

import time

start_time = time.time()

import plotly.express as px
import plotly.graph_objects as go


from functools import partial
from itertools import product
from pathlib import Path

from pvctools import PatientRecord

from pvctools.parasystole.prc import (
    prc_courtemanche_e,
    prc_diagne,
    prc_linear,
    prc_piecewise_poly,
)

from pvctools.parasystole.maps import (
    map_modpara_delay,
    map_periodic_stimulation_of_oscillator,
)

from pvctools.parasystole.viz import (
    make_cobweb_plot,
    make_cobweb_plot_modpara_delay,
    make_bifurcation_plot,
    make_prc_plot,
)

from pvctools.utils.constants import (
    PROJECT_ROOT_TMB_MAC,
    DATA_ROOT_TMB_MAC,
    PRC_PARAMS_PIECEWISE_POLY_A,
    PRC_PARAMS_PIECEWISE_POLY_B,
    PRC_PARAMS_PIECEWISE_POLY_C,
    PRC_PARAMS_PIECEWISE_POLY_D,
    PRC_PARAMS_PIECEWISE_POLY_E,
    PRC_PARAMS_PIECEWISE_POLY_F,
)
from pvctools.utils.helpers import get_periodicity

from pvctools.beat_analysis.intervals import get_nib_values

from pvctools.parasystole.simulation import (
    simulate_phase_map,
    phase_to_time,
    simulate_phase_map_varying_param,
    get_prop_v_from_phase,
)


num_param_values = 100  # Numberr of values for each parameter
ts_vals = np.linspace(0.6, 1.1, 10)

tlag_vals = np.linspace(
    0.0, 0.5, int(num_param_values)
)  # reasonable values for polynomial PRC
phi_r_vals = np.linspace(
    0.25, 1.0, int(num_param_values)
)  # reasonable values for polynomial PRC

te = (
    2.0 + np.pi * 1e-5
)  # te is the period of the oscillator, slightly perturbed to avoid numerical issues
theta = 0.5

allow_interpolated = True
prc_fn = prc_piecewise_poly
prc_params = PRC_PARAMS_PIECEWISE_POLY_A.copy()
S = prc_params["S"]

tburn = 100
phi0 = 0.2
tmax = 100

list_dict = []

# Simulate the map at each combination of te and tlag
combinations = product(ts_vals, tlag_vals, phi_r_vals)

for idx, (ts, tlag, phi_r) in enumerate(combinations):

    if idx % 100 == 0:
        print(
            f"Processing combination {idx + 1}/{len(ts_vals)  * len(tlag_vals) * len(phi_r_vals)}: ts={ts},  tlag={tlag}"
        )

    prc_params.update(phi_r=phi_r)

    phase_map = partial(
        map_modpara_delay,
        ts=ts,
        te=te,
        theta=theta,
        tlag=tlag,
        allow_interpolated=allow_interpolated,
        prc_fn=prc_fn,
        prc_params=prc_params,
    )

    # simulate the model, keeping track of differences
    list_phi = []
    list_delta_phi = []

    # Burn in period
    phi = phi0
    for _ in range(tburn):
        phi = phase_map(phi, return_diff=False)

    # Simulation
    list_phi.append(phi)
    for i in range(tmax):
        phi, delta_phi = phase_map(phi, return_diff=True)
        list_phi.append(phi)
        list_delta_phi.append(delta_phi)

    # # # Get periodicity of list_phi
    # period = get_periodicity(list_phi, tol=1e-5, max_period=5)

    # # # Get rotation number for list_delta_phi
    # rotation_number = np.mean(list_delta_phi)

    # Get proportion of V beats using get_prop_v_from_phase
    prop_v = get_prop_v_from_phase(
        list_phi, ts=ts, te=te, theta=theta, allow_interpolated=allow_interpolated
    )

    # # Get NIB values
    # df_beats = phase_to_time(list_phi, ts=ts, te=te, theta=theta, show_skipped_beats=False, allow_interpolated=allow_interpolated)
    # list_nib = get_nib_values(df_beats['beat_type'].values)
    # nib_unique = set(list_nib)
    # nib_unique.discard(-1)  # Remove -1 if present, as it indicates no NIB

    # Create a dictionary for the current combination
    dict_params = {
        "ts": ts,
        "tlag": tlag,
        "te": te,
        "theta": theta,
        "phi_r": phi_r,
        # "period": period,
        # "rotation_number": rotation_number,
        "prop_v": prop_v,
        # "nib_unique": nib_unique,
    }
    list_dict.append(dict_params)

# Convert the list of dictionaries to a DataFrame
df_results = pd.DataFrame(list_dict)
df_results = df_results[df_results["ts"] < 2.0]
df_results["tau"] = df_results["ts"] / df_results["te"]
df_results["percent_pvc"] = df_results["prop_v"] * 100
# # Make nib values hashable
# df_results['nib_unique'] = df_results['nib_unique'].apply(lambda x: str(x))


# ------------
# Make heatmap of proportion V
# ------------

# Take mean of %PVC over tau values
df_results_mean = df_results.groupby(["phi_r", "tlag"]).mean().reset_index()

# Heat map for prop_v
fig = px.imshow(
    df_results_mean.pivot(index="phi_r", columns="tlag", values="percent_pvc"),
    labels=dict(x="tlag (s)", y="phi_r", color="%PVC"),
    color_continuous_scale="Viridis",
    aspect="auto",
    zmin=0,
    zmax=50,
)


# Add disk where patient data lies
fig.add_trace(
    go.Scatter(
        x=[0.46],
        y=[0.71],
        mode="markers",
        marker=dict(
            size=8, color="white", line=dict(width=0)  # pixel size, not data units
        ),
        showlegend=False,
        hoverinfo="skip",
    )
)

# add arrow to show direction to move to suppress PVCs
fig.add_annotation(
    x=0.2,
    y=0.6,
    ax=0.46,
    ay=0.71,
    xref="x",
    yref="y",
    axref="x",
    ayref="y",
    text=None,
    showarrow=True,
    arrowhead=2,
    arrowsize=1,
    arrowwidth=2,
    arrowcolor="white",
    font=dict(color="white"),
)

fig.update_layout(title=f"Modulated parasystole with delay. PRC: {prc_fn.__name__}")
# fig.update_yaxes(autorange=False, range=[0,1])
# fig.write_html(fig_name_root + "_propv.html")

# fig width in inches
dpi = 300  # dots per inch
scale = dpi / 96  # scale factor for high DPI

fig_width_cm = 18.4 / 3  # 1/3 of page width
fig_width_inches = fig_width_cm / 2.54  # convert cm to inches
fig_width_pixels = int(fig_width_inches * 96)
print(f"Figure width in pixels: {fig_width_pixels}, scale: {scale}")

fig.update_layout(
    # title=f"Periodically forced oscillator. PRC: {prc_linear.__name__}, b={b:.2f}, a={a:.2f}",
    width=fig_width_pixels,
    height=fig_width_pixels * 1.0,
    title=None,
    font=dict(family="Helvetica", size=12),
    margin=dict(l=0, r=5, t=5, b=0),
    showlegend=False,
)
fig.update_xaxes(title=dict(text="t<sub>lag</sub> (s)", standoff=10))
fig.update_yaxes(title="𝜙<sub>r</sub>")
fig.update_layout(coloraxis_showscale=False)

fig.write_image(
    "clinical/figures/fig5f_parasystole_model.png",
    scale=scale,
    height=fig_width_pixels * 1.0,
    width=fig_width_pixels,
)
