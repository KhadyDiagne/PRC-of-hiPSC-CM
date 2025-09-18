# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    fig5c_oscillator_model.py                          :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/06/14 17:14:58 by tbury             #+#    #+#              #
#    Updated: 2025/09/18 09:49:16 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #


"""
Make heatmaps of entrainment regions for periodically paced oscillator
Using piecewise polynomial PRC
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
    prc_sinusoid,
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
    PRC_PARAMS_PIECEWISE_POLY_A,
    PRC_PARAMS_PIECEWISE_POLY_B,
    PRC_PARAMS_PIECEWISE_POLY_C,
    PRC_PARAMS_PIECEWISE_POLY_D,
    PRC_PARAMS_PIECEWISE_POLY_E,
    PRC_PARAMS_PIECEWISE_POLY_F,
)
from pvctools.utils.helpers import get_periodicity

from pvctools.parasystole.simulation import (
    simulate_phase_map,
    phase_to_time,
    simulate_phase_map_varying_param,
    get_prop_v_from_phase,
)


# output_dir = Path(PROJECT_ROOT_TMB_MAC) / "figures" / "parasystole" / "rainbow_plots"
# os.makedirs(output_dir, exist_ok=True)


# params_to_vary = ['tau', 'S']
params_to_vary = ["tau", "phi_r"]

num_param_values = 300  # Number of values for each parameter

prc_params_exp = "A"

if prc_params_exp == "A":
    prc_params = PRC_PARAMS_PIECEWISE_POLY_A
elif prc_params_exp == "B":
    prc_params = PRC_PARAMS_PIECEWISE_POLY_B
elif prc_params_exp == "C":
    prc_params = PRC_PARAMS_PIECEWISE_POLY_C
elif prc_params_exp == "D":
    prc_params = PRC_PARAMS_PIECEWISE_POLY_D
elif prc_params_exp == "E":
    prc_params = PRC_PARAMS_PIECEWISE_POLY_E
elif prc_params_exp == "F":
    prc_params = PRC_PARAMS_PIECEWISE_POLY_F


if "tau" in params_to_vary:
    tau_vals = np.linspace(0, 1, num_param_values)
else:
    tau_vals = [0.3]

if "phi_r" in params_to_vary:
    phi_r_vals = np.linspace(0.25, 1, num_param_values)  # Range of phi_r values
else:
    phi_r_vals = [0.4]

if "S" in params_to_vary:
    S_vals = np.linspace(0, 1, num_param_values)  # Range of S values
else:
    S_vals = [1.0]


prc_fn = prc_piecewise_poly

tburn = 200
phi0 = 0.2
tmax = 10

list_dict = []

# Simulate the map at each combination of te and tlag
combinations = product(tau_vals, phi_r_vals)

for idx, (tau, phi_r) in enumerate(combinations):

    if idx % 100 == 0:
        print(
            f"Processing combination {idx + 1}/{len(tau_vals) * len(phi_r_vals)}: tau={tau}, phi_r={phi_r}"
        )

    prc_params.update({"phi_r": phi_r})

    phase_map = partial(
        map_periodic_stimulation_of_oscillator,
        tau=tau,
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

    # # Get periodicity of list_phi
    period = get_periodicity(list_phi, tol=1e-4, max_period=5)

    # # Get rotation number for list_delta_phi
    rotation_number = np.mean(list_delta_phi)

    # Create a dictionary for the current combination
    dict_params = {
        "tau": tau,
        "phi_r": phi_r,
        "period": period,
        "rotation_number": rotation_number,
    }
    list_dict.append(dict_params)

# Convert the list of dictionaries to a DataFrame
df_results = pd.DataFrame(list_dict)

# Take mean over third parameter if given
if len(params_to_vary) == 3:
    df_results = df_results.groupby(params_to_vary[:2]).mean().reset_index()


# Pivot the data
df_plot = df_results.pivot(
    index="phi_r",
    columns="tau",
    values="period",
)

# Extract unique period values
unique_periods = sorted(df_plot.stack().dropna().unique())
n_colors = len(unique_periods)

# Build color mapping
color_sequence = px.colors.qualitative.Safe
# color_sequence = px.colors.qualitative.Set3

color_map = {
    p: color_sequence[i % len(color_sequence)] for i, p in enumerate(unique_periods)
}

# Map period values to integers 0, 1, ..., for colorscale indexing
period_to_index = {p: i for i, p in enumerate(unique_periods)}
index_to_period = {i: p for p, i in period_to_index.items()}
z_indexed = df_plot.replace(period_to_index)

# Build discrete colorscale for go.Heatmap
colorscale = [
    [i / (n_colors - 1), color_map[index_to_period[i]]] for i in range(n_colors)
]

# Create the heatmap (no colorbar)
fig = go.Figure()

fig.add_trace(
    go.Heatmap(
        z=z_indexed.values,  # Reverse the order of rows for correct y-axis orientation
        x=z_indexed.columns,
        y=z_indexed.index,
        colorscale=colorscale,
        zmin=0,
        zmax=n_colors - 1,
        showscale=False,
    )
)

# Add a discrete legend with dummy scatter traces
for i, period in enumerate(unique_periods):
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],  # dummy invisible points
            mode="markers",
            marker=dict(size=20, color=color_map[period]),
            legendgroup=str(period),
            showlegend=True,
            name=f"{int(period)}",
        )
    )

# Layout with axis titles and legend title
fig.update_layout(
    xaxis_title="Tau",
    yaxis_title="phi_r",
    legend_title="Period",
)
fig.update_xaxes(range=[0.01, 1])
# fig.update_yaxes(range=[0.54, 1.58])
fig.update_yaxes(autorange="reversed")


# # Heatmap for periodicity
# fig_period = px.imshow(
#     df_results.pivot(index='phi_r', columns= 'tau', values="period"),
#     labels=dict(x='tau', y='phi_r', color="period"),
#     # aspect="auto",
# )
# fig.update_yaxes(autorange=False, range=[0,1])
fig.update_layout(
    title=f"Periodically forced oscillator. PRC: {prc_fn.__name__}",
)

# # Heatmap for periodicity
# fig = px.imshow(
#     df_results.pivot(index=params_to_vary[1], columns= params_to_vary[0], values="periodicity"),
#     labels=dict(x=params_to_vary[0], y=params_to_vary[1], color="Periodicity"),
#     # aspect="auto",
# )
fig.update_layout(
    title=f"Periodically forced oscillator. PRC: {prc_fn.__name__} fit to experiment {prc_params_exp}",
)
# fig.write_html(
#     f"figures/heatmap_oscillator_{prc_fn.__name__}_{prc_params_exp}_periodicity.html"
# )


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
    margin=dict(l=0, r=0, t=5, b=0),
    showlegend=False,
)
fig.update_xaxes(title=dict(text="𝜏", standoff=10))
fig.update_yaxes(title="𝜙<sub>r</sub>")
fig.write_image(
    f"clinical/figures/fig5c_oscillator_model.png",
    scale=scale,
    height=fig_width_pixels * 1.0,
    width=fig_width_pixels,
)
