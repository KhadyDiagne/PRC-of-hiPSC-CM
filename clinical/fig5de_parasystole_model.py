# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    fig5de_parasystole_model.py                        :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/06/11 11:41:06 by tbury             #+#    #+#              #
#    Updated: 2025/09/18 09:54:27 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

"""
Make heatmaps of entrainment regions for model of modulated parasystole with delay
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
)
from pvctools.utils.helpers import get_periodicity

from pvctools.beat_analysis.intervals import get_nib_values

from pvctools.parasystole.simulation import (
    simulate_phase_map,
    phase_to_time,
    simulate_phase_map_varying_param,
    get_prop_v_from_phase,
)


num_param_values = 200  # Numberr of values for each parameter
ts_vals = np.linspace(0.0, 2.0, int(num_param_values))
phi_r_vals = np.linspace(
    0.25, 1, int(num_param_values)
)  # reasonable values for polynomial PRC


te = 2.0
theta = 0.45
tlag = 0.46

allow_interpolated = True
prc_fn = prc_piecewise_poly
S = 0.80
# S = 1.0

tburn = 100
phi0 = 0.2
tmax = 100

# fig_name_root = f"clinical/figures/fig5d"

list_dict = []

# Simulate the map at each combination of te and tlag
combinations = product(ts_vals, phi_r_vals)

for idx, (ts, phi_r) in enumerate(combinations):

    if idx % 100 == 0:
        print(
            f"Processing combination {idx + 1}/{len(ts_vals)  * len(phi_r_vals)}: ts={ts},  phi_r={phi_r}"
        )

    prc_params = PRC_PARAMS_PIECEWISE_POLY_A.copy()
    prc_params.update(phi_r=phi_r, S=S)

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

    # # Get periodicity of list_phi
    period = get_periodicity(list_phi, tol=1e-5, max_period=5)

    # # Get rotation number for list_delta_phi
    rotation_number = np.mean(list_delta_phi)

    # Get proportion of V beats using get_prop_v_from_phase
    prop_v = get_prop_v_from_phase(
        list_phi, ts=ts, te=te, theta=theta, allow_interpolated=allow_interpolated
    )

    # Get NIB values
    df_beats = phase_to_time(
        list_phi,
        ts=ts,
        te=te,
        theta=theta,
        show_skipped_beats=False,
        allow_interpolated=allow_interpolated,
    )
    list_nib = get_nib_values(df_beats["beat_type"].values)
    nib_unique = set(list_nib)
    nib_unique.discard(-1)  # Remove -1 if present, as it indicates no NIB

    # Create a dictionary for the current combination
    dict_params = {
        "ts": ts,
        "tlag": tlag,
        "te": te,
        "theta": theta,
        "phi_r": phi_r,
        "period": period,
        "rotation_number": rotation_number,
        "prop_v": prop_v,
        "nib_unique": nib_unique,
    }
    list_dict.append(dict_params)

# Convert the list of dictionaries to a DataFrame
df_results = pd.DataFrame(list_dict)
df_results = df_results[df_results["ts"] < 2.0]
df_results["tau"] = df_results["ts"] / df_results["te"]
df_results["percent_pvc"] = df_results["prop_v"] * 100


# Make nib values hashable
df_results["nib_unique"] = df_results["nib_unique"].apply(lambda x: str(x))

# ------------
# Make heatmap of period
# ------------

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

# Add white line for where patient data lies
fig.add_shape(
    type="line",
    xref="x",
    yref="y",
    x0=0.3,
    x1=0.56,
    y0=0.71,
    y1=0.71,
    line=dict(color="white", width=2),
)

# Add disk on either end
fig.add_trace(
    go.Scatter(
        x=[0.3, 0.56],
        y=[0.71, 0.71],
        mode="markers",
        marker=dict(
            size=8, color="white", line=dict(width=0)  # pixel size, not data units
        ),
        showlegend=False,
        hoverinfo="skip",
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

# fig.update_yaxes(autorange=False, range=[0,1])
fig.update_layout(title=f"Modulated parasystole with delay. PRC: {prc_fn.__name__}")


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
    "clinical/figures/fig5d_parasystole_model.png",
    scale=scale,
    width=fig_width_pixels,
    height=fig_width_pixels * 1.0,
)


# ------------
# Make heatmap of most common NIB values
# ------------

most_common_nib_sets = [
    str(nib_set) for nib_set in df_results["nib_unique"].value_counts().index
]


# Turn set notation into a string
def set_to_string(s):
    """Convert a set to a string representation."""
    if isinstance(s, str):
        return s  # Already a string
    elif isinstance(s, set):
        return ", ".join(sorted(map(str, s)))  # Convert each element to string and join
    else:
        return str(s)  # Fallback for other types


df_results["nib_unique"] = df_results["nib_unique"].apply(set_to_string)

# Pivot the data
df_plot = df_results.pivot(
    index="phi_r",
    columns="tau",
    values="nib_unique",
)

# Extract unique nib sets
n_colors = len(most_common_nib_sets)

# Build color mapping
color_sequence = px.colors.qualitative.Safe
# color_sequence = px.colors.qualitative.Set3

color_map = {
    p: color_sequence[i % len(color_sequence)]
    for i, p in enumerate(most_common_nib_sets)
}

# Map nib values to integers 0, 1, ..., for colorscale indexing
nib_to_index = {p: i for i, p in enumerate(most_common_nib_sets)}
index_to_nib = {i: p for p, i in nib_to_index.items()}
z_indexed = df_plot.replace(nib_to_index)

# Build discrete colorscale for go.Heatmap
colorscale = [[i / (n_colors - 1), color_map[index_to_nib[i]]] for i in range(n_colors)]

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

# Add customdata to show nib sets on hover
fig.update_traces(
    customdata=np.vectorize(index_to_nib.get)(z_indexed.values),
    hovertemplate="<b>phi_r: %{y}</b><br>tau: %{x}<br>NIB set: %{customdata}<extra></extra>",
)

# Add a discrete legend with dummy scatter traces
for i, nib_set in enumerate(most_common_nib_sets):
    fig.add_trace(
        go.Scatter(
            x=[None],
            y=[None],  # dummy invisible points
            mode="markers",
            marker=dict(size=20, color=color_map[nib_set]),
            legendgroup=str(nib_set),
            showlegend=True,
            name=f"{nib_set}",
        )
    )

# Layout with axis titles and legend title
fig.update_layout(
    xaxis_title="Tau",
    yaxis_title="phi_r",
    legend_title="NIB set",
)
fig.update_xaxes(range=[0.01, 1])
# fig.update_yaxes(range=[0.54, 1.58])
fig.update_yaxes(autorange="reversed")

# fig.update_yaxes(autorange=False, range=[0,1])
fig.update_layout(title=f"Modulated parasystole with delay. PRC: {prc_fn.__name__}")
# fig.write_html(fig_name_root + "_nib.html")


# ------------
# Make heatmap of proportion V
# ------------

# Heat map for prop_v
fig = px.imshow(
    df_results.pivot(index="phi_r", columns="tau", values="percent_pvc"),
    labels=dict(x="Tau", y="phi_r", color="%PVC"),
    color_continuous_scale="Viridis",
    aspect="auto",
    zmin=0,
    zmax=50,
)

# Add white line for where patient data lies
fig.add_shape(
    type="line",
    xref="x",
    yref="y",
    x0=0.3,
    x1=0.56,
    y0=0.71,
    y1=0.71,
    line=dict(color="white", width=2),
)

# Add disk on either end
fig.add_trace(
    go.Scatter(
        x=[0.3, 0.56],
        y=[0.71, 0.71],
        mode="markers",
        marker=dict(
            size=8, color="white", line=dict(width=0)  # pixel size, not data units
        ),
        showlegend=False,
        hoverinfo="skip",
    )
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
fig.update_xaxes(title=dict(text="𝜏", standoff=10))
fig.update_yaxes(title="𝜙<sub>r</sub>")
fig.update_layout(coloraxis_showscale=False)

fig.write_image(
    "clinical/figures/fig5e_parasystole_model.png",
    scale=scale,
    width=fig_width_pixels,
    height=fig_width_pixels * 1.0,
)
