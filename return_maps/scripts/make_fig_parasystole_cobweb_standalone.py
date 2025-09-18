# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    make_fig_parasystole_cobweb_standalone.py          :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/07/26 21:04:25 by tbury             #+#    #+#              #
#    Updated: 2025/07/26 22:01:55 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

#updated 2025-08-01 by kdiagne

"""

Make fig of cobweb plots for parasystole model
Using ts values from patient record
Publication quality

Make standalone script that runs without dependencies on other scripts.
"""

import numpy as np
import pandas as pd
from functools import partial
import plotly.express as px
import plotly.graph_objects as go
import plotly.express as px
cols = px.colors.qualitative.Plotly

def prc_piecewise_poly(phi, A=60, phi_r=0.71, B=50, S=0.80):
    """
    Piecewise polynomial phase response curve.
    See Desmos for online demonstration:
    https://www.desmos.com/calculator/tbirvmozh9
    
    This function is a piecewise polynomial that is continuous and differentiable
    on the delay and advance regions, with a discontinuity at phi_r.
    
    Default PRC parameters are those fit to experimental data by Khady Diagne (first experiment)
    
    Input: 
        phi: phase (between 0 and 1)
        A: coefficient for the x^4 polynomial in the delay region
        B: coefficient for the x^2 polynomial in the advance region
        S: slope of the linear polynomial in the advance region
        phi_r: phase where discontinuity occurs
    """

    # check that phase is between 0 and 1
    assert phi // 1 == 0, f"phi must be between >=0 and <1. Received {phi}"


    # Auxiliary parameters
    delta_phi_hook = 0.04  # Distance from phi_r to the bottom of the hook
    phi1 = phi_r-0.25 # Point on delay branch where x^4 polynomial begins
    phi2 = phi_r + delta_phi_hook  # Point at the trough of the x^2 polynomial
    
    if B > 0:
        phi3 = S/(2*B) + phi2 # Point where linear term begins
    else:
        phi3 = phi2
        
    c = 1 + S*(phi3-1) - B*(phi3-phi2)**2 # Constant to ensure continuity at phi3

    if 0 <= phi < phi1:
        return 1
    elif phi1 <= phi < phi_r:
        return 1 + A * (phi - phi1)**4
    elif phi_r <= phi < phi3:
        return B*(phi-phi2)**2 + c
    elif phi3 <= phi < 1:
        return 1 + S * (phi - 1)
    else:
        # error
        raise ValueError(f"phi must be between 0 and 1. Received {phi}.")

def make_cobweb_plot_modpara_delay(fig, row, col,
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
    prc_fn=prc_piecewise_poly,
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
    fig = make_cobweb_plot(phase_map, fig, row, col, phi0=phi0, tburn=tburn, tmax=tmax, show_periodicity=show_periodicity)

    # Lines and text to indicate regions of the phase map that corresopnd to differnt beat contexts
    linepos_x1 = 0.001 # V (N)
    linepos_x2 = theta / te  # V N (only for interpolated beat)s
    linepos_x3 = (ts - theta) / te # (V) N
    linepos_x4 = ts / te # N
    linepos_x5 = 0.999

    linepos_y = 1.1
    if col == 1: xref, yref = 'x domain', 'y domain'
    else: xref, yref = f"x{col} domain", f"y{col} domain"
    def make_vline(x):
        return {
            "type": "line",
            "x0": x,
            "y0": 1,
            "x1": x,
            "y1": linepos_y,
            'yref': yref,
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
    text_y = 1.12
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
        "xref": xref,
        "yref": yref,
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
        "xref": xref,
        "yref": yref,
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
        "xref": xref,
        "yref": yref,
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
        "xref": xref,
        "yref": yref,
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
            fig.add_annotation(annotation, row = row, col = col)
        for shape in list_shapes:
            fig.add_shape(shape, row = row, col = col)
    
    # ADd top and right axes
    fig.update_yaxes(mirror=True, row = row, col = col)
    fig.update_xaxes(mirror=True, row = row, col = col)

    

    return fig

def map_modpara_delay(
    phi,
    ts=1.0,
    te=2.1,
    theta=0.45,
    tlag=0.4,
    allow_interpolated=True,
    prc_fn=prc_piecewise_poly,
    prc_params=None,
    return_diff=False,
    return_resetting_bool=False,
):
    """
    Function for the difference equation (phase map) phi{i+1} = f(phi_{i})
    for modulated parasystole with delay.

    Taken from Bury et al. 2023, Chaos
    https://pubs.aip.org/aip/cha/article/33/12/123130/2931573/The-inverse-problem-for-cardiac-arrhythmias

    Parameters:
    ----------
    phi: current phase value
    ts: period of sinus pacemaker (s)
    te: period of ectopic pacemaker (s)
    theta: refractory period of heart (s)
    tlag: combined conduction time into and out of the focus (s)
    allow_interpolated: whether to allow for interpolated PVCs. If True, the subsequent sinus beat can be expressed if it lands outside the refractory period of the PVC.
    prc_fn: a callable function for the PRC
    prc_params: dict of parameters for the PRC function.
    return_diff: if True, returns the difference between phi_next and phi before modulo 1 taken (useful for computing rotation number)
    return_resetting_bool: if True, returns a boolean indicating whether resetting occurs (i.e., whether the sinus beat is expressed)

    Returns:
    -------
    phi_next: next phase value after applying the map
    delta_phi: difference between phi_next and phi before modulo 1 taken (if return_diff=True)

    """

    if prc_params is None:
        prc_params = {}

    if allow_interpolated:
        resetting_bound = min(theta / te, (ts - theta) / te)
    else:
        resetting_bound = (ts - theta) / te

    # range where no resetting occurs (sinus blocked)
    if (0 <= phi) and (phi < resetting_bound):
        delta_phi = ts / te

    # range where resetting occurs (sinus expressed)
    elif (resetting_bound <= phi) and (phi < 1):
        delta_phi = ts / te + 1 - prc_fn((phi + tlag / te) % 1, **prc_params)

    else:
        print("Error in map_modpara_delay")
        print("ts", ts, "te", te, "theta", theta, "tlag", tlag, "allow_interpolated", allow_interpolated)
        raise ValueError("Invalid phase value: {}".format(phi))
    
    phi_next = (phi + delta_phi) % 1
    
    outputs = [phi_next]
    if return_diff:
        outputs.append(delta_phi)
    if return_resetting_bool:
        resetting_bool = (phi >= resetting_bound) and (phi < 1)
        outputs.append(resetting_bool)
        
    return tuple(outputs) if len(outputs) > 1 else outputs[0]

def make_cobweb_plot(phase_map,
                     fig, 
                     row, 
                     col,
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

    # # Make plotly figure
    # fig = go.Figure()

    # Trace for phase map
    fig.add_trace(
        go.Scatter(
            x=xVals,
            y=yVals,
            showlegend=False,
            marker=dict(size=1, color=cols[1]),
        ), row = row, col = col
    )

    # Trace for line y=x
    fig.add_trace(
        go.Scatter(
            x=np.linspace(0, 1, 100),
            y=np.linspace(0, 1, 100),
            line=dict(color='black',  dash='dash', width = 0.5),
            showlegend=False,
        ), row = row, col = col
    )

    # Trace for trajectory
    fig.add_trace(
        go.Scatter(
            x=[tup[0] for tup in phi_traj_plot],
            y=[tup[1] for tup in phi_traj_plot],
            showlegend=False,
            line=dict(color='black', width=0.7)
        ), row = row, col = col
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
            ), row = row, col = col
        )

    fig.update_xaxes(title_text='\u03D5<sub>i</sub>', 
                     title_standoff = 0, 
                      range=[0, 1],
                     tickvals=[round(x, 2) for x in list(np.arange(0, 1.1, 0.5))],
                      showline = True,
                      linecolor='black',
                      mirror=True,
                      row = row, col = col
    )

    # fig.update_yaxes(title_text='New Phase',
    #                  title_standoff = 0, 
    #                   range=[0, 1],
    #                   tickvals=[round(x, 2) for x in list(np.arange(0, 1.1, 0.5))],
    #                   showline = True,
    #                   linecolor='black',
    #                   mirror=True,
    #                   row = row, col = col
    # )

    # fig_title = "Phase map"
    # if show_periodicity:
    #     fig_title = "Phase map - period {}".format(period)

    # fig.update_layout(
    #     # margin=dict(t=0),
    #     title=fig_title,
    # )

    return fig


# #### Figure params
# cols = px.colors.qualitative.Plotly
# color_discrete_map = dict(NN=cols[0], NV=cols[1], VN=cols[2], VV=cols[3])
# use_symbols = False

# font_size_axes = 34
# font_size_ticks = 26
# marker_size =10

# img_width_with_axes = 500 # width of each panel
# img_width_wo_axes = img_width_with_axes - 100 # width of each panel without axes

# # List of time ranges for AC5137
# list_trange = [
#     (32.215, 32.2235),  # nib 2
#     (129.835, 129.845),  # nib 1,2 cycling quickly
#     (110.121, 110.1295),  # nib 1,2, cycling slowly
#     (89.670, 89.685),  # nib 1
#     (113.570, 113.580),  # silence
# ]

# list_ts = [0.67, 0.75, 0.793, 0.87, 1.04]

# for idx_plot, ts in enumerate(list_ts):

#     prc_function = prc_piecewise_poly
#     prc_params = None # could define S or phi_r here if not default from experiment

#     # Parameteres for 287-AC5137
#     theta, te, tlag = 0.4, 2.00, 0.43
#     allow_interpolated=False

#     phi0 = 0.2  # initial condition of simulation
#     tmax_sim = 100  # number of sinus beats to simulate
#     tburn = 100

#     fig = make_cobweb_plot_modpara_delay(
#         ts=ts, te=te, theta=theta, tlag=tlag, phi0=phi0,
#         tburn=tburn, tmax=tmax_sim, show_regions=True,
#         show_periodicity=False,
#         allow_interpolated=allow_interpolated,
#         prc_fn=prc_piecewise_poly,
#         prc_params=prc_params,
#         font_size_annotations=font_size_axes-6,
#     )

#     fig.update_layout(
#         title=None,
#         template="simple_white",
#         width=img_width_with_axes,
#         height=500,
#         font=dict(family="Arial", size=font_size_axes),
#         margin=dict(l=30, r=10, t=60, b=30),
#         showlegend=False,
#         xaxis=dict(domain=[0,1])
#     )
#     fig.update_yaxes(title='New phase', title_font=dict(size=font_size_axes),)
    
#     fig.update_xaxes(title='Old phase', title_font=dict(size=font_size_axes),)
        
#     fig.write_image(
#         f"fig_cobweb_{ts:.2f}.png",
#         scale=4,
#     )
    
