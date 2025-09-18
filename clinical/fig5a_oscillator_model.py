# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    fig5a_oscillator_model.py                          :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/06/13 11:30:06 by tbury             #+#    #+#              #
#    Updated: 2025/09/18 09:49:15 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #


"""
Make heatmaps of entrainment regions for periodically paced oscillator
Using linear PRC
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

from pvctools.parasystole.prc import (
    prc_linear,
)

from pvctools.parasystole.maps import (
    map_modpara_delay,
    map_periodic_stimulation_of_oscillator,
)

from pvctools.utils.constants import (
    PROJECT_ROOT_TMB_MAC,
    PRC_PARAMS_DIAGNE_A,
    DATA_ROOT_TMB_MAC,
)
from pvctools.utils.helpers import get_periodicity


def make_fig_locking_zones(a=0.0, b=1.0, num_param_values=50):

    prc_fn = prc_linear

    tburn = 200
    phi0 = 0.2
    tmax = 10

    list_dict = []

    tau_vals = np.linspace(0, 1.0, num_param_values)
    phi_r_vals = np.linspace(0.25, 1.0, num_param_values)

    # Simulate the map at each combination of te and tlag
    combinations = product(tau_vals, phi_r_vals)

    for idx, (tau, phi_r) in enumerate(combinations):

        if idx % 100 == 0:
            print(f"Processing combination {idx + 1}/{len(tau_vals) * len(phi_r_vals)}")

        prc_params = {"a": a, "b": b, "phi_r": phi_r}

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
            phi = phase_map(phi % 1, return_diff=False)  # type: ignore

        # Simulation
        list_phi.append(phi)
        for i in range(tmax):
            phi, delta_phi = phase_map(phi % 1, return_diff=True)  # type: ignore
            list_phi.append(phi)
            list_delta_phi.append(delta_phi)

        # # Get periodicity of list_phi
        period = get_periodicity(list_phi, tol=1e-5, max_period=5)

        # # Get rotation number for list_delta_phi
        rotation_number = np.mean(list_delta_phi)

        # Create a dictionary for the current combination
        dict_params = {
            "tau": tau,
            "a": a,
            "b": b,
            "phi_r": phi_r,
            "period": period,
            "rotation_number": rotation_number,
        }
        list_dict.append(dict_params)

    # Convert the list of dictionaries to a DataFrame
    df_results = pd.DataFrame(list_dict)

    # Pivot the data
    df_plot = df_results.pivot(
        index="phi_r",
        columns="tau",
        values="period",
    )

    # Extract unique period values
    unique_periods = sorted(df_plot.stack().dropna().unique())  # type: ignore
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
        title=f"Periodically forced oscillator. PRC: {prc_fn.__name__}, b={b:.2f}, a={a:.2f}",
    )

    # # Heatmap for rotation number
    # fig = px.imshow(
    #     df_results.pivot(index=params_to_vary[1], columns= params_to_vary[0], values="rotation_number"),
    #     labels=dict(x=params_to_vary[0], y=params_to_vary[1], color="rotation"),
    #     # aspect="auto",
    # )
    # # fig.update_yaxes(autorange=False, range=[0,1])
    # fig.update_layout(title=f"Periodically forced oscillator. PRC: {prc_fn.__name__}")
    # fig.write_html(f"figures/heatmap_oscillator_{prc_fn.__name__}_rotation.html")

    return fig


a = 0.0
b = 1.0
fig = make_fig_locking_zones(a=a, b=b, num_param_values=200)

# fig.write_html(f"figures/heatmap_oscillator_prc_linear_a_{a:.2f}_b_{b:.2f}_periodicity.html")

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

# # add square box to denote region where ionici model is simulated
# Coordinates for a rectangle path
x0 = 0.3
y0 = 0.35
x1 = 0.995
y1 = 0.9

x_rect = [x0, x1, x1, x0, x0]
y_rect = [y0, y0, y1, y1, y0]

# x_rect = [0.3, 0.99, 0.99, 0.3, 0.3]
# y_rect = [0.35, 0.35, 0.9, 0.9, 0.35]

fig.add_trace(
    go.Scatter(
        x=x_rect,
        y=y_rect,
        mode="lines",
        line=dict(
            color="white", width=1, dash="5px,2px"
        ),  # custom dash pattern: 5px line, 2px gap
        showlegend=False,
        hoverinfo="skip",
    )
)

# Add notation for locking regions
font_size_locking_labels = 10
fig.add_annotation(
    x=0.75,
    y=0.47,
    text="1:1",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)
fig.add_annotation(
    x=0.41,
    y=0.6,
    text="2:1",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)
fig.add_annotation(
    x=0.26,
    y=0.64,
    text="3:1",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)
fig.add_annotation(
    x=0.59,
    y=0.64,
    text="3:2",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)
fig.add_annotation(
    x=0.22,
    y=0.77,
    text="4:1",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)
fig.add_annotation(
    x=0.72,
    y=0.77,
    text="4:3",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)
fig.add_annotation(
    x=0.18,
    y=0.87,
    text="5:1",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)
fig.add_annotation(
    x=0.39,
    y=0.87,
    text="5:2",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)
fig.add_annotation(
    x=0.59,
    y=0.87,
    text="5:3",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)
fig.add_annotation(
    x=0.79,
    y=0.87,
    text="5:4",
    showarrow=False,
    font=dict(color="white", size=font_size_locking_labels),
    xref="x",
    yref="y",
)

fig.update_xaxes(title=dict(text="𝜏", standoff=10))
fig.update_yaxes(title="𝜙<sub>r</sub>")

fig.write_image(
    f"clinical/figures/fig5a_oscillator_model.png",
    scale=scale,
    width=fig_width_pixels,
    height=fig_width_pixels * 1.0,
)
