# src/pvctools/apps/app_bifurcation_oscillator/app.py
import dash
import dash_bootstrap_components as dbc
from dash import dcc, html, Input, Output, State


import plotly.graph_objects as go


import numpy as np


from pvctools.parasystole.prc import (
    prc_courtemanche_a,
    prc_courtemanche_e,
    prc_courtemanche_modified,
    prc_diagne,
    prc_linear,
    prc_piecewise_poly,
)

from pvctools.parasystole.maps import map_modpara_delay, map_periodic_stimulation_of_oscillator

from pvctools.parasystole.simulation import simulate_phase_map
from pvctools.parasystole.viz import (
    make_cobweb_plot,
    make_bifurcation_plot,
    make_prc_plot,
)

from functools import partial

from pvctools.utils.constants import PRC_PARAMS_COURTEMANCHE_EXP1,PRC_PARAMS_COURTEMANCHE_EXP2, PRC_PARAMS_COURTEMANCHE_A, PRC_PARAMS_COURTEMANCHE_B, PRC_PARAMS_COURTEMANCHE_C, PRC_PARAMS_COURTEMANCHE_D, PRC_PARAMS_DIAGNE_A, PRC_PARAMS_DIAGNE_B, PRC_PARAMS_DIAGNE_C, PRC_PARAMS_DIAGNE_D, PRC_PARAMS_DIAGNE_E,PRC_PARAMS_DIAGNE_F, PRC_PARAMS_PIECEWISE_POLY_A, PRC_PARAMS_PIECEWISE_POLY_B, PRC_PARAMS_PIECEWISE_POLY_C, PRC_PARAMS_PIECEWISE_POLY_D, PRC_PARAMS_PIECEWISE_POLY_E, PRC_PARAMS_PIECEWISE_POLY_F


tau_range = [0.0, 1.0]

dict_prc_fns =   {
        'courtemanche_a': prc_courtemanche_a,
        'courtemanche_b': prc_courtemanche_a, # same function different parameters
        'courtemanche_c': prc_courtemanche_a, # same function different parameters
        'courtemanche_d': prc_courtemanche_a, # same function different parameters
        'courtemanche_e': prc_courtemanche_e,
        'courtemanche_mod': prc_courtemanche_modified,
        'diagne_a': prc_diagne,
        'diagne_b': prc_diagne, # same function different parameters
        'diagne_c': prc_diagne, # same function different parameters
        'diagne_d': prc_diagne, # same function different parameters
        'diagne_e': prc_diagne, # same function different parameters
        'diagne_f': prc_diagne, # same function different parameters
        'linear': prc_linear,
        'prc_poly_a' : prc_piecewise_poly,
        'prc_poly_b' : prc_piecewise_poly,
        'prc_poly_c' : prc_piecewise_poly,
        'prc_poly_d' : prc_piecewise_poly,
        'prc_poly_e' : prc_piecewise_poly,
        'prc_poly_f' : prc_piecewise_poly,
    }

dict_prc_params = {
        'courtemanche_a': PRC_PARAMS_COURTEMANCHE_A,
        'courtemanche_b': PRC_PARAMS_COURTEMANCHE_B, # same function different parameters
        'courtemanche_c': PRC_PARAMS_COURTEMANCHE_C, # same function different parameters
        'courtemanche_d': PRC_PARAMS_COURTEMANCHE_D, # same function different parameters
        'courtemanche_e': None,
        'courtemanche_mod': PRC_PARAMS_COURTEMANCHE_EXP1,
        'diagne_a': PRC_PARAMS_DIAGNE_A,
        'diagne_b': PRC_PARAMS_DIAGNE_B, # same function different parameters
        'diagne_c': PRC_PARAMS_DIAGNE_C, # same function different parameters
        'diagne_d': PRC_PARAMS_DIAGNE_D, # same function different parameters
        'diagne_e': PRC_PARAMS_DIAGNE_E, # same function different parameters
        'diagne_f': PRC_PARAMS_DIAGNE_F, # same function different parameters
        'linear': None, # use default parameters for linear PRC
        'prc_poly_a': PRC_PARAMS_PIECEWISE_POLY_A,
        'prc_poly_b': PRC_PARAMS_PIECEWISE_POLY_B, # same function different parameters
        'prc_poly_c': PRC_PARAMS_PIECEWISE_POLY_C, # same function different parameters
        'prc_poly_d': PRC_PARAMS_PIECEWISE_POLY_D, # same function different parameters
        'prc_poly_e': PRC_PARAMS_PIECEWISE_POLY_E, # same function different parameters
        'prc_poly_f': PRC_PARAMS_PIECEWISE_POLY_F, # same function different parameters
}

# Choose a Bootstrap theme (e.g., LUX)
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.LUX])
server = app.server

app.layout = dbc.Container(fluid=True, children=[

    # Banner with title
    dbc.NavbarSimple(
        brand="Bifurcation analysis for periodic stimulation of an oscillator",
        color="primary",
        dark=True,
        fluid=True,
        className="mb-4"
    ),

    # Dropdowns side by side
    dbc.Row([
        dbc.Col([
            dbc.Label("Phase response curve"),
            dcc.Dropdown(
                id='dropdown-1',
                options=[{'label': 'Courtemanche A', 'value': 'courtemanche_a'},
                         {'label': 'Courtemanche B', 'value': 'courtemanche_b'},
                        {'label': 'Courtemanche C', 'value': 'courtemanche_c'},
                        {'label': 'Courtemanche D', 'value': 'courtemanche_d'},
                        {'label': 'Courtemanche E', 'value': 'courtemanche_e'},
                            {'label': 'Courtemanche Modified', 'value': 'courtemanche_mod'},
                            {'label': 'Diagne A', 'value': 'diagne_a'},
                            {'label': 'Diagne B', 'value': 'diagne_b'},
                            {'label': 'Diagne C', 'value': 'diagne_c'},
                            {'label': 'Diagne D', 'value': 'diagne_d'},
                            {'label': 'Diagne E', 'value': 'diagne_e'},
                            {'label': 'Diagne F', 'value': 'diagne_f'},
                            {'label': 'Linear', 'value': 'linear'},
                            {'label': 'Piecewise Poly A', 'value': 'prc_poly_a'},
                            {'label': 'Piecewise Poly B', 'value': 'prc_poly_b'},
                            {'label': 'Piecewise Poly C', 'value': 'prc_poly_c'},
                            {'label': 'Piecewise Poly D', 'value': 'prc_poly_d'},
                            {'label': 'Piecewise Poly E', 'value': 'prc_poly_e'},
                            {'label': 'Piecewise Poly F', 'value': 'prc_poly_f'},],
                value='courtemanche_mod',
                clearable=False,
            )
        ], md=12),
    ], className="mb-4"),

    # Full-width figure panel
    dbc.Row([
        dbc.Col([
            dcc.Graph(id='fig-bifurcation', style={'height': '500px'},
                      config={'staticPlot':True})
        ])
    ], className="mb-4"),

    # Slider
    dbc.Row([
        dbc.Col([
            html.Div([

                html.Div([
                    html.Span("Tau value: "),
                    html.Span(id='slider-value', style={"fontWeight": "bold"})
                ], className="mt-2"),
                dcc.Slider(
                    id='slider',
                    min=tau_range[0],
                    max=tau_range[1],
                    step=0.001,
                    value=1.203,
                    # tooltip={"placement": "bottom", "always_visible": False}
                    marks={i: f"{i:.1f}" for i in np.arange(tau_range[0], tau_range[1] + 0.001, 0.1)}
                ),
            ], style={'paddingLeft': '9%', 'paddingRight': '9%'})
        ])
    ], className="mb-4"),

    # Two figure panels side by side
    dbc.Row([
        dbc.Col([
            dcc.Graph(id='figure-left', style={'height': '450'})
        ], md=4),
        dbc.Col([
            dcc.Graph(id='figure-middle', style={'height': '450'})
        ], md=4),
        dbc.Col([
            dcc.Graph(id='figure-right', style={'height': '450'})
        ], md=4),
    ])
])




@app.callback(
    Output('fig-bifurcation', 'figure'),
    [
    Input('dropdown-1', 'value'),
    #  Input('slider', 'value'),
     ],
)
def update_bifurcation_plot(prc_name):
    prc_fn = dict_prc_fns[prc_name]
    prc_params = dict_prc_params[prc_name]

    param_range = tau_range
    phase_map = partial(map_periodic_stimulation_of_oscillator, prc_fn=prc_fn, prc_params=prc_params)

    fig = make_bifurcation_plot(phase_map,param_range,param_name="tau",n_points=2000,nburn=500,nmax=100)
    fig.update_layout(autosize=True)

    # # Add vertical line for tau
    # fig.add_vline(x=tau, line_width=2, line_dash="dash", line_color="red",
    #               )

    return fig



@app.callback(
        [Output('figure-left', 'figure'),
         Output('figure-middle', 'figure'),
         Output('figure-right', 'figure')],
    [Input('slider', 'value'),
     Input('dropdown-1', 'value')]

)
def update_lower_panels(tau, prc_name):

    prc_fn = dict_prc_fns[prc_name]
    prc_params = dict_prc_params[prc_name]

    phase_map = partial(map_periodic_stimulation_of_oscillator, tau=tau, prc_fn=prc_fn, prc_params=prc_params)

    # make cobweb plot
    fig_cobweb = make_cobweb_plot(phase_map,
                           phi0=0.2,
                           tburn=100,
                           tmax=100,
                           show_periodicity=True)
    fig_cobweb.update_xaxes(title="phi_{i}")
    fig_cobweb.update_yaxes(title="phi_{i+1}")
    
    # make cobweb plot using 4 iterations of phase_map
    def phase_map_4iters(phi):
        phi1= phase_map(phi)
        phi2 = phase_map(phi1)
        phi3 = phase_map(phi2)
        phi4 = phase_map(phi3)
        return phi4

    fig_cobweb_4iters = make_cobweb_plot(phase_map_4iters,
                           phi0=0.2,
                           tburn=100,
                           tmax=100,
                           show_periodicity=True)
    fig_cobweb_4iters.update_xaxes(title="phi_{i}")
    fig_cobweb_4iters.update_yaxes(title="phi_{i+4}")

    # update PRC plot
    fig_prc = make_prc_plot(prc_fn=prc_fn, prc_params=prc_params)
    return fig_cobweb, fig_cobweb_4iters, fig_prc


@app.callback(
    Output('slider-value', 'children'),
    Input('slider', 'value')
)
def update_slider_display(value):
    return f"{value:.3f}"




if __name__ == '__main__':
    app.run(debug=True)
