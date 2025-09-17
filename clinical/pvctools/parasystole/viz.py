# src/pvctools/parasystole/viz.py

import numpy as np
import pandas as pd

from functools import partial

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
from pvctools.parasystole.maps import map_modpara_delay, map_periodic_stimulation_of_oscillator
from pvctools.parasystole.simulation import simulate_phase_map
from pvctools.utils.helpers import get_periodicity


def make_prc_plot(
        prc_fn =prc_courtemanche_e,
        prc_params=None,
        phases_to_mark=None,
):
    """
    Make plot of phase respnse curve (PRC)

    Input:
        prc_fn: a callable function for the PRC
        prc_params: dict of parameters for the PRC function.
        phases_to_mark: list of phases to mark on the PRC plot that correspond to e.g. a simulation
    
    Returns:
        Plotly fig with PRC function
    """

    if prc_params is None:
        prc_params = {}

    xvals = np.arange(0, 1, 0.002)
    yvals = np.array([prc_fn(x, **prc_params) for x in xvals])

    # Check for discontinuity in the PRC function
    threshold = 0.1
    dy = np.abs(np.diff(yvals))
    discontinuities = np.insert(dy > threshold, 0, False)  # mark where to break

    # Insert None where there's a large jump
    x_plot = []
    y_plot = []
    for xi, yi, is_break in zip(xvals, yvals, discontinuities):
        if is_break:
            x_plot.append(None)
            y_plot.append(None)
        x_plot.append(xi)
        y_plot.append(yi)

    fig = go.Figure()

    # plot PRC trace
    fig.add_trace(
        go.Scatter(
            x=x_plot,
            y=y_plot,
            showlegend=False,
            marker=dict(color=cols.qualitative.Plotly[0]),
        )
    )

    # Mark individual phases
    if phases_to_mark is not None:
        xvals = phases_to_mark
        yvals = np.array([prc_fn(x,**prc_params) for x in xvals])

        fig.add_trace(
            go.Scatter(
                x=xvals,
                y=yvals,
                showlegend=False,
                marker=dict(color=cols.qualitative.Plotly[1]),
                mode="markers",
            )
        )

    fig.update_xaxes(range=[0, 1],title='Phase')
    fig.update_yaxes(
        range=[0.5, 1.5],
        title="Resetting (T/T0)"
        # scaleanchor='x',
        # scaleratio=1,
    )
    fig.update_layout(
        title="PRC function",
    )

    return fig




def make_cobweb_plot(phase_map,
                     phi_traj=None,
                     phi0=0.2,
                     tburn=0,
                     tmax=100,
                     show_periodicity=False,
):

    """
    Make a cobweb plot of a phase map in Plotly

    Parameters:
    ----------
    phase_map: function that takes a phase value and returns the next phase value. phi_{i+1} = phase_map(phi_i)
    phi_traj: optional, if provided, will plot the simulation phases as points on the cobweb plot.
        Else, will run a simulation of the phase map.
    phi0: initial phase value
    tburn: number of initial time points to burn (not plot)
    tmax: number of time points to simulate
    show_periodicity: whether to show periodicity of trajectory (red trace that overlays the trajectory)
    """

    # Create values for plot of phase map
    xVals = np.linspace(0, 0.999, 2_000)
    yVals = np.array([phase_map(x) for x in xVals])

    # Insert nan at discontinuities
    pos = np.where(np.abs(np.diff(yVals)) >= 0.01)[0]
    xVals[pos] = np.nan
    yVals[pos] = np.nan

    # Simulate a phase trajectory
    if phi_traj is None:
        # Run burn in period
        if tburn > 0:
            for _ in range(tburn):
                phi0 = phase_map(phi0)
        # Run simulation
        phi_traj = [phi0]
        for i in range(tmax):
            phi0 = phase_map(phi0)
            phi_traj.append(phi0)

    # Check for periodicity
    if show_periodicity:
        period = get_periodicity(phi_traj, tol=1e-5, max_period=100)
    else:
        period = None

    # Put phi trajectory into form for plotting
    phi_traj_plot = []
    for i in range(len(phi_traj) - 1):
        phi_traj_plot.append((phi_traj[i], phi_traj[i + 1]))
        phi_traj_plot.append((phi_traj[i + 1], phi_traj[i + 1]))

    # Make plotly figure
    fig = go.Figure()

    # Trace for phase map
    fig.add_trace(
        go.Scatter(
            x=xVals,
            y=yVals,
            showlegend=False,
            line={"color": "black"},
        )
    )

    # Trace for line y=x
    fig.add_trace(
        go.Scatter(
            x=np.linspace(0, 1, 100),
            y=np.linspace(0, 1, 100),
            line={"dash": "dash", "color": "gray"},
            showlegend=False,
        )
    )

    # Trace for trajectory
    fig.add_trace(
        go.Scatter(
            x=[tup[0] for tup in phi_traj_plot],
            y=[tup[1] for tup in phi_traj_plot],
            showlegend=False,
            line={"color": "royalblue"},
        )
    )

    # Trace for periodic section of trajectory if exists (red)
    if (period !=0) and (period is not None):
        phi_traj_period = phi_traj_plot[-2*period-1:]
        # print(phi_traj_period)
        fig.add_trace(
            go.Scatter(
                x=[tup[0] for tup in phi_traj_period],
                y=[tup[1] for tup in phi_traj_period],
                showlegend=False,
                mode="lines",
                line={"color": "red"},
            )
        )

    fig.update_xaxes(
        range=[0, 1],
        title="Old phase",
    )

    fig.update_yaxes(
        range=[0, 1],
        title="New phase",
    )

    fig_title = "Phase map"
    if show_periodicity:
        fig_title = "Phase map - period {}".format(period)

    fig.update_layout(
        # margin=dict(t=0),
        title=fig_title,
    )

    return fig



def make_cobweb_plot_modpara_delay(
    ts=0.8,
    te=1.75,
    theta=0.4,
    tlag=0.5,
    phi0=0.2,
    tburn=0,
    tmax=100,
    show_regions=True,
    show_periodicity=False,
    allow_interpolated=True,
    prc_fn=prc_courtemanche_e,
    prc_params=None,
    font_size_annotations = 14,
):
    """
    Make cobweb plot of model for modulated parasystole with delay
    that indicates the beat context for different phases.

    Input:
        ts: period of sinus pacemaker (s)
        te: period of ectopic pacemaker (s)
        theta: refractory period of heart (s)
        tlag: combined conduction time into and out of the focus (s)
        phi0: initial phase value
        tburn: number of initial time points to burn (not plot)
        tmax: number of time points to simulate
        show_regions: whether to show regions of the phase map that correspond to different beat contexts
        show_periodicity: whether to show periodicity of trajectory (red trace that overlays the trajectory)
        allow_interpolated: whether to allow for interpolated PVCs
        prc_fn: a callable function for the PRC
        prc_params: dict of parameters for the PRC function.
        font_size: font size for annotations

    Ouptut:
        Plotly figure with cobweb plot of phase map for modulated parasystole with delay
    """

    # Set up phase map
    phase_map = partial(map_modpara_delay, ts=ts, te=te, theta=theta, tlag=tlag,
                        allow_interpolated=allow_interpolated, prc_fn=prc_fn, prc_params=prc_params)

    # make cobweb plot
    fig = make_cobweb_plot(phase_map, phi0=phi0, tburn=tburn, tmax=tmax, show_periodicity=show_periodicity)

    # Lines and text to indicate regions of the phase map that corresopnd to differnt beat contexts
    linepos_x1 = 0.001 # V (N)
    linepos_x2 = theta / te  # V N (only for interpolated beat)s
    linepos_x3 = (ts - theta) / te # (V) N
    linepos_x4 = ts / te # N
    linepos_x5 = 0.999

    linepos_y = 1.1

    def make_vline(x):
        return {
            "type": "line",
            "x0": x,
            "y0": 1,
            "x1": x,
            "y1": linepos_y,
            'yref': 'paper',
            "line": {"width": 2, "color":"rgba(0, 0, 0, 1)"},
            "layer": "above",
        }

    line1 = make_vline(linepos_x1)     #  Line to the left of V(N) region
    line2 = make_vline(linepos_x2)     #  Line separating V (N) and V N
    line3 = make_vline(linepos_x3)     #  Line separating V (N) and (V) N
    line4 = make_vline(linepos_x4)     #  Line separating (V) N and N
    line5 = make_vline(linepos_x5)     #  Line for right side of fig

    # Text to denote each region
    text_align = "center"
    showarrow = False
    text_y = 1.1
    font_color = "black"
    border_color = "white"
    border_width = 40
    border_xanchor = "center"

    interpolated_possible = allow_interpolated and (linepos_x2 < linepos_x3)
    if interpolated_possible:
        xpos = (linepos_x1 + linepos_x2) / 2
    else:
        xpos = (linepos_x1 + linepos_x3) / 2
    text1 = {
        "x": xpos,
        "y": text_y,
        "xref": "paper",
        "yref": "paper",
        "text": "V(N)",
        "showarrow": showarrow,
        "font": {"color": font_color, "size": font_size_annotations},
        "align": text_align,
        # "width": border_width,
        # 'bordercolor':border_color,
        "xanchor": border_xanchor,
    }

    text2 = {
        "x": (linepos_x2 + linepos_x3) / 2,
        "y": text_y,
        "xref": "paper",
        "yref": "paper",
        "text": "VN",
        "showarrow": showarrow,
        "font": {"color": font_color, "size": font_size_annotations},
        "align": text_align,
        # "width": border_width,
        # 'bordercolor':border_color,
        "xanchor": border_xanchor,
    }

    # Text 3
    text3 = {
        "x": (linepos_x3 + linepos_x4) / 2,
        "y": text_y,
        "xref": "paper",
        "yref": "paper",
        "text": "(V)N",
        "showarrow": showarrow,
        "font": {"color": font_color, "size": font_size_annotations},
        "align": text_align,
        # "width": border_width,
        # 'bordercolor':border_color,
        "xanchor": border_xanchor,
    }

    # Text 4
    text4 = {
        "x": (linepos_x4 + linepos_x5) / 2,
        "y": text_y,
        "xref": "paper",
        "yref": "paper",
        "text": "N",
        "showarrow": showarrow,
        "font": {"color": font_color, "size": font_size_annotations},
        "align": text_align,
        # "width": border_width,
        # 'bordercolor':border_color,
        "xanchor": border_xanchor,
    }

    list_shapes = [line1, line3, line4, line5]
    list_annotations = [text1, text3, text4]

    if allow_interpolated and (linepos_x2 < linepos_x3):
        list_shapes.append(line2)
        list_annotations.append(text2)

    if show_regions:
        for annotation in list_annotations:
            fig.add_annotation(annotation)
        for shape in list_shapes:
            fig.add_shape(shape)
    
    # ADd top and right axes
    fig.update_yaxes(mirror=True)
    fig.update_xaxes(mirror=True)

    

    return fig


def make_bifurcation_plot(
        f_map,
        param_range,
        phi0=0.2,
        nburn=100,
        nmax=100,
        n_points=200,
        param_name="parameter",
        map_kwargs=None,
        ):
    """
    Generate a bifurcation diagram for a 1D phase map.

    Args:
        f_map: Function of the form f(phi, param, **kwargs) returning the next phi.
        param_range: (min, max) tuple for the parameter sweep.
        phi0: Initial condition for phi.
        nburn: Number of iterations to discard (burn-in).
        nmax: Total iterations to compute.
        n_points: Number of parameter values to evaluate.
        param_name: Name of the varying parameter (for labeling).
        map_kwargs: Dict of other keyword arguments to pass to f_map.

    Returns:
        Plotly Figure object.
    """

    if map_kwargs is None:
        map_kwargs = {}

    param_vals = np.linspace(param_range[0], param_range[1], n_points)
    bifurcation_x = []
    bifurcation_y = []

    for param in param_vals:
        phi = phi0
        orbit = []

        # run burn in period
        for t in range(nburn):
            phi = f_map(phi, param, **map_kwargs)

        # run simulation
        for t in range(nmax):
            phi = f_map(phi, param, **map_kwargs)
            orbit.append(phi)

        bifurcation_x.extend([param] * len(orbit))
        bifurcation_y.extend(orbit)


    fig = go.Figure(
        data=go.Scattergl(
            x=bifurcation_x,
            y=bifurcation_y,
            mode="markers",
            marker=dict(size=1, color="black"),
            showlegend=False,
        )
    )

    fig.update_layout(
        title="Bifurcation Diagram",
        xaxis_title=param_name,
        yaxis_title="Phase",
        template="simple_white",
    )

    return fig

