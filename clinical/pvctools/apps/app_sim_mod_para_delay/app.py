# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    app.py                                             :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/06/29 10:04:39 by tbury             #+#    #+#              #
#    Updated: 2025/08/12 09:13:25 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #

"""
Dash app to simulate model for modulated parasystole with delay (Bury et al. Chaos 2023)
Use piecewise polynomial PRC

Show:
    - Sliders - Cobweb plot
    - RR interval plot
    - PRC curve, - NIB dist. - NV dist.

@author: tbury
"""

import dash
import dash_bootstrap_components as dbc
from dash import dcc, html, Input, Output, State

import plotly.graph_objects as go

import numpy as np
import pandas as pd

from functools import partial


from pvctools.core.patient import PatientRecord
from pvctools.utils.constants import PRC_PARAMS_PIECEWISE_POLY_A


from pvctools.parasystole.prc import (
    prc_piecewise_poly,
)
from pvctools.parasystole.maps import map_modpara_delay
from pvctools.parasystole.simulation import simulate_phase_map, phase_to_time
from pvctools.parasystole.viz import (
    make_cobweb_plot_modpara_delay,
    make_prc_plot,
)

from pvctools.beat_analysis.viz import (
    make_rr_plot,
    make_nib_plot,
    make_nv_plot,
)


# -------------
# Launch the dash app
# ---------------

external_stylesheets = ["https://codepen.io/chriddyp/pen/bWLwgP.css"]

# # Get mathjax for latex
# external_scripts = [
#     "https://cdnjs.cloudflare.com/ajax/libs/mathjax/2.7.4/MathJax.js?config=TeX-MML-AM_CHTML"
# ]

app = dash.Dash(
    __name__,
    external_stylesheets=external_stylesheets,
    # external_scripts=external_scripts,
    #               serve_locally=True,
)
print("Launching dash")
server = app.server


# -----------------
# Make figs
#---------

# Default values
ts = 0.8
te = 2.00
theta = 0.4
tlag = 0.43

prc_fn = prc_piecewise_poly
prc_params = PRC_PARAMS_PIECEWISE_POLY_A.copy()

phi0=0.2
tmax = 400
tburn=0


# --------------------
# App layout
# –-------------------

# Font sizes
size_slider_text = "15px"
size_title = "35px"

# Parameter bounds
theta_min = 0
theta_max = 0.6
theta_marks = {x: str(round(x, 2)) for x in np.arange(theta_min, theta_max + 0.01, 0.1)}

te_min = 1
te_max = 3
te_marks = {x: str(round(x, 2)) for x in np.arange(te_min, te_max + 0.01, 0.5)}

ts_min = 0.2
ts_max = 1.4
ts_marks = {x: str(round(x, 2)) for x in np.arange(ts_min, ts_max + 0.01, 0.2)}

tlag_min = 0
tlag_max = 0.8
tlag_marks = {x: str(round(x, 2)) for x in np.arange(tlag_min, tlag_max + 0.01, 0.1)}

A_min = 0
A_max = 100
A_marks = {int(x): str(int(x)) for x in np.arange(A_min, A_max + 0.01, 10)}

phir_min = 0
phir_max = 1
phir_marks = {x: str(round(x, 2)) for x in np.arange(phir_min, phir_max + 0.01, 0.1)}

B_min = 0
B_max = 100
B_marks = {int(x): str(int(x)) for x in np.arange(B_min, B_max + 0.01, 10)}

S_min = 0
S_max = 1
S_marks = {float(x): str(float(round(x,2))) for x in np.arange(S_min, S_max + 0.01, 0.1)}

phi0_min = 0
phi0_max = 1
phi0_marks = {x: str(round(x, 2)) for x in np.arange(phi0_min, phi0_max + 0.01, 0.1)}

app.layout = html.Div(
    [
        # Title section of app
        html.Div(
            [
                html.H1(
                    "Model: Modulated parasystole with delay. PRC: Piecewise polynomial.",
                    style={
                        "textAlign": "center",
                        "fontSize": size_title,
                        "color": "black",
                    },
                ),
                # html.P(model_text,
                #        style={'fontSize':15,
                #               'color':'black',
                #               # 'textAlign':'left',
                #               }),
            ],
            style={
                "width": "90%",
                "height": "50px",
                "padding-top": "20px",
                "padding-left": "5%",
                "padding-right": "5%",
                "vertical-align": "middle",
                "display": "inline-block",
            },
        ),
        # Dropdown menu and sliders
        html.Div(
            [
                html.Br(),
                # Checkbox to toggle interpolated beats allowed or not
                html.Div(
                    [
                        dcc.Checklist(
                            id="interpolated-checkbox",
                            options=[
                                {
                                    "label": " Interpolated beats allowed",
                                    "value": "interpolated",
                                }
                            ],
                            value=["interpolated"],  # Default to "on"
                        ),
                    ],
                    style={"margin-bottom": "20px"},
                ),
                # Slider for ts
                html.Label(
                    "ts = {}".format(ts),
                    id="ts_slider_text",
                    style={"fontSize": size_slider_text},
                ),
                dcc.Slider(
                    id="ts_slider",
                    min=ts_min,
                    max=ts_max,
                    step=0.001,
                    marks=ts_marks,
                    value=ts,
                ),
                # 		html.Br(),
                # Slider for te
                html.Label(
                    "te = {}".format(te),
                    id="te_slider_text",
                    style={"fontSize": size_slider_text},
                ),
                dcc.Slider(
                    id="te_slider",
                    min=te_min,
                    max=te_max,
                    step=0.001,
                    marks=te_marks,
                    value=te,
                ),
                # 		html.Br(),
                # Slider for theta
                html.Label(
                    "theta = {}".format(theta),
                    id="theta_slider_text",
                    style={"fontSize": size_slider_text},
                ),
                dcc.Slider(
                    id="theta_slider",
                    min=theta_min,
                    max=theta_max,
                    step=0.001,
                    marks=theta_marks,
                    value=theta,
                ),
                # 		html.Br(),
                # Slider for tlag
                html.Label(
                    "tlag = {}".format(tlag),
                    id="tlag_slider_text",
                    style={"fontSize": size_slider_text},
                ),
                dcc.Slider(
                    id="tlag_slider",
                    min=tlag_min,
                    max=tlag_max,
                    step=0.001,
                    marks=tlag_marks,
                    value=tlag,
                ),
                # Slider for A
                html.Label(
                    "A = {}".format(prc_params['A']),
                    id="A_slider_text",
                    style={"fontSize": size_slider_text},
                ),
                dcc.Slider(
                    id="A_slider",
                    min=A_min,
                    max=A_max,
                    step=0.1,
                    marks=A_marks,
                    value=prc_params['A'],
                ),
                # Slider for phi_r
                html.Label(
                    "phi_r = {}".format(prc_params['phi_r']),
                    id="phir_slider_text",
                    style={"fontSize": size_slider_text},
                ),
                dcc.Slider(
                    id="phir_slider",
                    min=phir_min,
                    max=phir_max,
                    step=0.001,
                    marks=phir_marks,
                    value=prc_params['phi_r'],
                ),                
                # Slider for B
                html.Label(
                    "B = {}".format(prc_params['B']),
                    id="B_slider_text",
                    style={"fontSize": size_slider_text},
                ),
                dcc.Slider(
                    id="B_slider",
                    min=B_min,
                    max=B_max,
                    step=0.1,
                    marks=B_marks,
                    value=prc_params['B'],
                ),
                # Slider for S
                html.Label(
                    "S = {}".format(prc_params['S']),
                    id="S_slider_text",
                    style={"fontSize": size_slider_text},
                ),
                dcc.Slider(
                    id="S_slider",
                    min=S_min,
                    max=S_max,
                    step=0.001,
                    marks=S_marks,
                    value=prc_params['S'],
                ),
                # Slider for phi0
                html.Label(
                    "phi0 = {}".format(phi0),
                    id="phi0_slider_text",
                    style={"fontSize": size_slider_text},
                ),
                dcc.Slider(
                    id="phi0_slider",
                    min=phi0_min,
                    max=phi0_max,
                    step=0.001,
                    marks=phi0_marks,
                    value=phi0,
                ),
            ],
            style={
                "width": "30%",
                "height": "650px",
                "fontSize": "10px",
                "padding-left": "5%",
                "padding-right": "0%",
                "padding-bottom": "0px",
                "vertical-align": "middle",
                "display": "inline-block",
            },
        ),
        # Phase map figure
        html.Div(
            [
                dcc.Graph(
                    id="cobweb_plot",
                    # figure=fig_cobweb,
                    # config={'displayModeBar': False},
                ),
            ],
            style={
                "width": "60%",
                "height": "650px",
                "fontSize": "10px",
                "padding-left": "5%",
                "padding-right": "0%",
                "vertical-align": "middle",
                "display": "inline-block",
            },
        ),
        # RR interval plot
        html.Div(
            [
                dcc.Graph(
                    id="rr_plot",
                    # figure=fig_rr,
                    # config={'displayModeBar': False},
                ),
            ],
            style={
                "width": "95%",
                "height": "300px",
                "fontSize": "10px",
                "padding-top": "0px",
                "padding-bottom": "0px",
                "padding-left": "2.5%",
                "padding-right": "2.5%",
                "vertical-align": "middle",
                "display": "inline-block",
            },
        ),
        # PRC function
        html.Div(
            [
                dcc.Graph(
                    id="fig_prc",
                    # figure=fig_prc,
                    # config={'displayModeBar': False},
                ),
            ],
            style={
                "width": "32%",
                "height": "450px",
                "fontSize": "10px",
                "padding-top": "0px",
                "padding-bottom": "0px",
                "padding-left": "2%",
                "padding-right": "0%",
                "vertical-align": "middle",
                "display": "inline-block",
            },
        ),
        # NIB plot
        html.Div(
            [
                dcc.Graph(
                    id="fig_nib",
                    # figure=fig_nib,
                    # config={'displayModeBar': False},
                ),
            ],
            style={
                "width": "32%",
                "height": "450px",
                "fontSize": "10px",
                "padding-top": "0px",
                "padding-bottom": "0px",
                "padding-left": "0%",
                "padding-right": "0%",
                "vertical-align": "middle",
                "display": "inline-block",
            },
        ),
        # NV plot
        html.Div(
            [
                dcc.Graph(
                    id="fig_nv",
                    # figure=fig_nv,
                    # config={'displayModeBar': False},
                ),
            ],
            style={
                "width": "32%",
                "height": "450px",
                "fontSize": "10px",
                "padding-top": "0px",
                "padding-bottom": "0px",
                "padding-left": "0%",
                "padding-right": "2%",
                "vertical-align": "middle",
                "display": "inline-block",
            },
        ),
    ]
)


# –-------------------
# Callback functions
# –--------------------


# Update text for sliders
@app.callback(
    [
        Output("ts_slider_text", "children"),
        Output("te_slider_text", "children"),
        Output("theta_slider_text", "children"),
        Output("tlag_slider_text", "children"),
        Output("A_slider_text", "children"),
        Output("phir_slider_text", "children"),
        Output("B_slider_text", "children"),
        Output("S_slider_text", "children"),
        Output("phi0_slider_text", "children"),
    ],
    [
        Input("ts_slider", "value"),
        Input("te_slider", "value"),
        Input("theta_slider", "value"),
        Input("tlag_slider", "value"),
        Input("A_slider", "value"),
        Input("phir_slider", "value"),
        Input("B_slider", "value"),
        Input("S_slider", "value"),
        Input("phi0_slider", "value"),
    ],
)
def update_slider_text(ts, te, theta, tlag, A, phi_r, B, S, phi0):

    # Slider text update
    text_ts = "ts = {}".format(ts)
    text_te = "te = {}".format(te)
    text_theta = "theta = {}".format(theta)
    text_tlag = "tlag = {}".format(tlag)
    text_A = "A = {}".format(A)
    text_phir = "phi_r = {}".format(phi_r)
    text_B = "B = {}".format(B)
    text_S = "S = {}".format(S)
    text_phi0 = "phi_0 = {}".format(phi0)
    return (
        text_ts,
        text_te,
        text_theta,
        text_tlag,
        text_A,
        text_phir,
        text_B,
        text_S,
        text_phi0,
    )


# Update figures
@app.callback(
    [
        Output("fig_prc", "figure"),
        Output("cobweb_plot", "figure"),
        Output("rr_plot", "figure"),
        Output("fig_nib", "figure"),
        Output("fig_nv", "figure"),
    ],
    [
        Input("interpolated-checkbox", "value"),
        Input("ts_slider", "value"),
        Input("te_slider", "value"),
        Input("theta_slider", "value"),
        Input("tlag_slider", "value"),
        Input("A_slider", "value"),
        Input("phir_slider", "value"),
        Input("B_slider", "value"),
        Input("S_slider", "value"),
        Input("phi0_slider", "value"),
    ],
)
def update_figs(interpolated_checkbox, ts, te, theta, tlag, A, phi_r, B, S, phi0):

    allow_interpolated = True if "interpolated" in interpolated_checkbox else False
    prc_params = PRC_PARAMS_PIECEWISE_POLY_A.copy()
    prc_params.update(
        A=A,
        phi_r=phi_r,
        B=B,
        S=S,
    )
        
    phase_map = partial(map_modpara_delay, ts=ts, te=te, theta=theta, tlag=tlag,
                        allow_interpolated=allow_interpolated, prc_fn=prc_fn,
                        prc_params=prc_params, return_diff=False, return_resetting_bool=True)



    list_phi = []
    list_phi_resetting = []
    phi = phi0
    # Run burn in
    for _ in range(tburn):
        phi, _ = phase_map(phi)
    # Loop through tmax iterations
    list_phi.append(phi)
    for n in range(tmax):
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
    df_beats_model['sample'] = df_beats_model['time'] * 250  # Assuming sample frequency of 250 Hz

    # Process the beats
    p_model = PatientRecord(df_beats=df_beats_model, sample_freq=250, verbose=0)
    p_model.process_intervals()
    df_beats_model = p_model.df_beats
    df_beats_model["aux"] = np.nan
    df_beats_model['rr_interval'] = df_beats_model['rr_interval']/p_model.sample_freq  # Convert to seconds

    # Make PRC plot
    fig_prc = make_prc_plot(
        prc_fn=prc_fn,
        prc_params=prc_params,
        phases_to_mark=list_phi_resetting,
    )

    # Make cobweb plot
    fig_cobweb = make_cobweb_plot_modpara_delay(
        ts=ts, te=te, theta=theta, tlag=tlag, phi0=phi0, tburn=tburn, tmax=tmax,
        show_regions=True, show_periodicity=True, allow_interpolated=allow_interpolated,
        prc_fn=prc_fn, prc_params=prc_params,
    )
    fig_cobweb.update_layout(height=650)
        
    # Make plot of rr intervals
    fig_rr = make_rr_plot(df_beats_model)

    # Make plot of NIB dist
    fig_nib = make_nib_plot(df_beats_model)

    # Make plot of NV dist
    fig_nv = make_nv_plot(df_beats_model)

    return fig_prc, fig_cobweb, fig_rr, fig_nib, fig_nv


if __name__ == '__main__':
    app.run(debug=True)
