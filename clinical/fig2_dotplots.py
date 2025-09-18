# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    fig2_dotplots.py                                   :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/07/22 20:55:36 by tbury             #+#    #+#              #
#    Updated: 2025/09/17 17:54:16 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #


"""

Make fig of
- RR intervals for patient data (column 1)
- RR intervals for model data (column 2)

At different values of ts

Publication quality
"""

import numpy as np
import pandas as pd
import os
import wfdb

import sys

import time
from scipy.stats import linregress, pearsonr

import numpy as np
from pathlib import Path
import os

from functools import partial
from pvctools.core.patient import PatientRecord

from pvctools.parasystole.prc import (
    prc_piecewise_poly,
)
from pvctools.parasystole.maps import (
    map_modpara_delay,
)

from pvctools.parasystole.simulation import phase_to_time
from pvctools.beat_analysis.viz.rr_plots import make_rr_plot

import plotly.graph_objects as go
import plotly.express as px


path_out_figs = Path("clinical/figures/temp_figs")
os.makedirs(path_out_figs, exist_ok=True)

# Clear the output directory
for f in os.listdir(path_out_figs):
    file_path = os.path.join(path_out_figs, f)
    try:
        if os.path.isfile(file_path) or os.path.islink(file_path):
            os.unlink(file_path)
        elif os.path.isdir(file_path):
            os.rmdir(file_path)
    except Exception as e:
        print(f"Failed to delete {file_path}. Reason: {e}")


#### Figure params
cols = px.colors.qualitative.Plotly
color_discrete_map = dict(NN=cols[0], NV=cols[1], VN=cols[2], VV=cols[3])
use_symbols = False

font_size_axes = 14
marker_size = 4


# Save fig as png for paper
dpi = 300  # dots per inch
scale = dpi / 96  # scale factor for high DPI

fig_width_cm = 18.4 / 2  # 1/2 of page width
fig_width_inches = fig_width_cm / 2.54  # convert cm to inches
fig_width_pixels = int(fig_width_inches * 96)
fig_height_pixels = fig_width_pixels * 1.8
print(f"Figure width in pixels: {fig_width_pixels}, scale: {scale}")


img_width_with_axes = fig_width_pixels * 0.55
img_width_wo_axes = fig_width_pixels * 0.45
img_height_wo_axes = fig_height_pixels / 5.2
img_height_with_axes = (fig_height_pixels / 5.2) * 1.2

te_model = 2.0

#### Load and proces patient data
cohort = "ubc_registry"
record_id = "AC5137"
data_root = "clinical/data"

p = PatientRecord(record_id, cohort, data_root=data_root, update_mislabels=True)
p.load_hea_file()

# List of time ranges for AC5137
list_trange = [
    (32.215, 32.2235),  # nib 2
    (129.835, 129.845),  # nib 1,2 cycling quickly
    (110.121, 110.1295),  # nib 1,2, cycling slowly
    (89.670, 89.685),  # nib 1
    (113.570, 113.580),  # silence
]

list_locking_ratios = [
    "3:1",
    "5:2",
    "11:5",
    "2:1",
    "2:1",
]

list_ts = [0.67, 0.75, 0.793, 0.87, 1.04]

for idx_plot, (tmin, tmax) in enumerate(list_trange):
    print(idx_plot)

    sampfrom = int(tmin * 60 * 60 * p.sample_freq)
    sampto = int(tmax * 60 * 60 * p.sample_freq)

    p.load_ann_file(sampfrom=sampfrom, sampto=sampto)
    p.process_intervals()
    assert p.df_beats is not None
    df_beats = p.df_beats.copy()

    # Add columns in seconds
    df_beats["time"] = df_beats["sample"] / (
        p.sample_freq
    )  # Convert sample to time in seconds
    df_beats["rr_interval"] = df_beats["rr_interval"] / p.sample_freq
    df_beats["time (hr)"] = df_beats["sample"] / (p.sample_freq * 60 * 60)
    df_beats["ts_approx"] = df_beats["ts_approx"] / p.sample_freq

    # ---------
    # make plot for patient data
    # -----------

    df_beats_patient = df_beats[
        (df_beats["time (hr)"] >= tmin) & (df_beats["time (hr)"] <= tmax)
    ].copy()

    # reset time
    df_beats_patient["time"] = (
        df_beats_patient["time"] - df_beats_patient["time"].iloc[0]
    )
    df_beats_patient = df_beats_patient[
        df_beats_patient["rr_interval_type"].isin(["NN", "NV", "VN", "VV"])
    ]

    # Only plot up to 30s
    df_beats_patient = df_beats_patient[df_beats_patient["time"] < 30]

    if list_ts is None:
        ts = df_beats_patient["ts_approx"].mean()
    else:
        ts = list_ts[idx_plot]

    # nn_avg = 0.81
    hr_avg = 60 / ts
    print(f"ts={ts}")

    fig = make_rr_plot(df_beats_patient, use_symbols=use_symbols, show_vn_inter=False)

    fig.update_traces(marker=dict(size=marker_size))

    # Add text on top
    fig.add_annotation(
        # text=f"<b>ts = {ts:.2f} s</b>",
        text=f"𝜏 = {ts/te_model:.2f}",
        xref="paper",
        yref="paper",
        x=0.5,
        y=1.2,  # Position slightly above the plot
        showarrow=False,
        font=dict(size=font_size_axes, color="black"),
    )
    fig.update_layout(
        title=None,
        width=img_width_with_axes,
        height=img_height_with_axes,
        template="simple_white",
        font=dict(family="Helvetica", size=font_size_axes),
        margin=dict(l=0, r=0, b=0, t=20),
        showlegend=False,
    )
    fig.update_xaxes(
        range=[-2, 32],
        title_standoff=0,
        title="Time (s)",
        title_font=dict(size=font_size_axes),
    )
    fig.update_yaxes(
        range=[0.3, 1.4],
        title_standoff=0,
        title="Interval (s)",
        # title=None,
        title_font=dict(size=font_size_axes),
    )

    if idx_plot != 4:
        # fig.update_yaxes(title=None,
        #                 showticklabels=False,
        #                 )
        fig.update_xaxes(
            title=None,
            showticklabels=False,
        )
        # Adjust margin to compensate
        fig.update_layout(
            height=img_height_wo_axes,
            margin=dict(b=10),
        )

    fig.write_image(
        path_out_figs / f"fig_ts_{ts:.2f}_trange_{tmin:.3f}_{tmax:.3f}_patient.png",
        scale=scale,
        width=img_width_with_axes,
        height=img_height_with_axes if idx_plot == 4 else img_height_wo_axes,
    )

    print(f"Exported patient fig for ts={ts:.2f} s")

    # ---------
    # make plot for model simulation
    # -----------

    prc_function = prc_piecewise_poly
    prc_params = None  # could define S or phi_r here if not default from experiment

    # Parameteres for 287-AC5137
    theta, te, tlag = 0.4, 2.00, 0.43
    allow_interpolated = False

    # # Parameteres for 265-AC5106
    # theta, te, tlag = 0.45, 1.52, 0.54

    phi0 = 0.2  # initial condition of simulation
    tmax_sim = 100  # number of sinus beats to simulate
    tburn = 100

    #### Simulate model
    phase_map = partial(
        map_modpara_delay,
        ts=ts,
        te=te,
        theta=theta,
        tlag=tlag,
        allow_interpolated=allow_interpolated,
        prc_fn=prc_piecewise_poly,
        prc_params=prc_params,
        return_resetting_bool=True,
    )

    ##### Simulate model, keeping track of the phi values that result in resetting
    list_phi = []
    list_phi_resetting = []
    phi = phi0
    # Run burn in
    for _ in range(tburn):
        phi, _ = phase_map(phi)
    # Loop through tmax iterations
    list_phi.append(phi)
    for n in range(tmax_sim):
        phi_next, resetting_bool = phase_map(phi)
        list_phi.append(phi_next)
        if resetting_bool:
            list_phi_resetting.append(phi)
        phi = phi_next

    # Get beat time series from phase data
    df_beats_model = phase_to_time(
        list_phi,
        ts=ts,
        te=te,
        theta=theta,
        allow_interpolated=allow_interpolated,
    )

    # Add a sample frequency column to mimic Holter recording
    df_beats_model["sample"] = (
        df_beats_model["time"] * 250
    )  # Assuming sample frequency of 250 Hz

    # Process the beats
    p_model = PatientRecord(
        "m1", "model", df_beats=df_beats_model, sample_freq=250, verbose=0
    )
    p_model.process_intervals()
    assert p_model.df_beats is not None
    df_beats_model = p_model.df_beats.copy()

    df_beats_model["time"] = (
        df_beats_model["sample"] / p_model.sample_freq
    )  # Convert to seconds
    df_beats_model["rr_interval"] = (
        df_beats_model["rr_interval"] / p_model.sample_freq
    )  # Convert to seconds
    df_beats_model["aux"] = np.nan

    # Reset time
    df_beats_model["time"] = df_beats_model["time"] - df_beats_model["time"].iloc[0]

    # Only plot up to 30s
    df_beats_model = df_beats_model[df_beats_model["time"] < 30]

    #### Make RR plot
    fig = make_rr_plot(df_beats_model, use_symbols=use_symbols, show_vn_inter=False)
    fig.update_traces(marker=dict(size=marker_size))

    # Add text on top
    fig.add_annotation(
        # text=f"ts = {ts:.2f} s",
        text=f"𝜏 = {ts/te_model:.2f} ({list_locking_ratios[idx_plot]})",
        xref="paper",
        yref="paper",
        x=0.5,
        y=1.2,  # Position slightly above the plot
        showarrow=False,
        font=dict(size=font_size_axes, color="black"),
    )

    fig.update_traces(marker=dict(size=marker_size))

    fig.update_layout(
        title=None,
        width=img_width_wo_axes,
        height=img_height_with_axes,
        template="simple_white",
        font=dict(family="Helvetica", size=font_size_axes),
        margin=dict(l=0, r=0, t=20, b=0),
        showlegend=False,
    )
    fig.update_xaxes(
        range=[-2, 32],
        # title_standoff=0,
        title="Time (s)",
        title_font=dict(size=font_size_axes),
    )
    fig.update_yaxes(
        range=[0.3, 1.4],
        title_standoff=0,
        showticklabels=False,
        # title="Interval (s)",
        title=None,
        title_font=dict(size=font_size_axes),
    )

    if idx_plot != 4:
        fig.update_xaxes(
            title=None,
            showticklabels=False,
        )
        # Adjust margin to compensate
        fig.update_layout(height=img_height_wo_axes, margin=dict(b=10))

    # fig.update_xaxes(title=None)

    fig.write_image(
        path_out_figs / f"fig_ts_{ts:.2f}_trange_{tmin:.3f}_{tmax:.3f}_model.png",
        scale=scale,
        width=img_width_wo_axes,
        height=img_height_with_axes if idx_plot == 4 else img_height_wo_axes,
    )


# -----------
# combine RR plots
# -----------

from PIL import Image
import numpy as np
import os
import glob

from PIL import Image


def combine_images_grid(
    image_paths, grid_size, save_path=None, x_padding=0, y_padding=0
):
    """
    Combine images into a grid, handling rows with different image heights.

    Parameters:
        image_paths (list of str): List of image file paths.
        grid_size (tuple): Grid size as (rows, cols).
        save_path (str, optional): If provided, saves the output image.
        padding (int, optional): Space between images vertically.

    Returns:
        Image object: Combined image.
    """
    rows, cols = grid_size
    if len(image_paths) != rows * cols:
        raise ValueError("Number of images does not match grid dimensions")

    # Load images
    images = [Image.open(path) for path in image_paths]

    # Organize into rows
    grid = [images[r * cols : (r + 1) * cols] for r in range(rows)]

    # Determine max height per row and max width per column
    row_heights = [max(img.height for img in row) for row in grid]
    col_widths = [max(grid[r][c].width for r in range(rows)) for c in range(cols)]

    # Total grid dimensions
    total_width = sum(col_widths) + x_padding * (cols - 1)
    total_height = sum(row_heights) + y_padding * (rows - 1)

    # Create blank canvas
    combined = Image.new("RGB", (total_width, total_height), "white")

    # Paste images into grid
    y_offset = 0
    for r, row in enumerate(grid):
        x_offset = 0
        for c, img in enumerate(row):
            # Center image vertically within row height
            dx = (col_widths[c] - img.width) // 2
            dy = (row_heights[r] - img.height) // 2
            combined.paste(img, (x_offset + dx, y_offset + dy))
            x_offset += col_widths[c] + x_padding
        y_offset += row_heights[r] + y_padding

    if save_path:
        combined.save(save_path)

    return combined


image_paths_patient = sorted(glob.glob(str(path_out_figs / "fig_ts*_patient.png")))
image_paths_model = sorted(glob.glob(str(path_out_figs / "fig_ts*_model.png")))
image_paths_cobweb = sorted(glob.glob(str(path_out_figs / "fig_cobweb*.png")))
image_paths_prc = sorted(glob.glob(str(path_out_figs / "fig_prc*.png")))


image_paths = []
# Combine patient and model images in pairs
for i in range(len(image_paths_patient)):
    image_paths.append(image_paths_patient[i])
    if i < len(image_paths_model):
        image_paths.append(image_paths_model[i])

grid_image = combine_images_grid(
    image_paths,
    grid_size=(5, 2),
    save_path=path_out_figs / "../fig2_dotplots.png",
    x_padding=0,
    y_padding=0,
)


# Remove temporary images
for f in os.listdir(path_out_figs):
    file_path = os.path.join(path_out_figs, f)
    try:
        if os.path.isfile(file_path) or os.path.islink(file_path):
            os.unlink(file_path)
        elif os.path.isdir(file_path):
            os.rmdir(file_path)
    except Exception as e:
        print(f"Failed to delete {file_path}. Reason: {e}")
