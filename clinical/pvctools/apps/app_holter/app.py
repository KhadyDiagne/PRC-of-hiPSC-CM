import dash
from dash import html, dcc, Output, Input, State
import dash_bootstrap_components as dbc
import plotly.express as px
import pandas as pd

from pathlib import Path


from pvctools.core.patient import PatientRecord
from pvctools.data.loader import ECGRecordLoader
from pvctools.utils.constants import DATA_ROOT_TMB_MAC, PROJECT_ROOT_TMB_MAC, COHORTS


import os
import pandas as pd

import time

# Check to see if running app locally or on a Railway server
if os.environ.get('RAILWAY_ENVIRONMENT') == 'production':
    # Running on Railway server
    print("Running on Railway server")
    # Set data root to the environment variable
    data_root = '/data/holter_data_wfdb/'
else:
    # Running locally
    print("Running locally")
    # Set data root to the local path
    data_root = DATA_ROOT_TMB_MAC


cohorts_to_load = list(COHORTS.keys())

# # Just load physionet cohorts
# cohorts_to_load = [cohort for cohort in cohorts_to_load if COHORTS[cohort].get('pn_dir') is not None]

# Get record_IDs for each cohort to populate dropdown boxes
dict_record_ids = {}
for cohort in cohorts_to_load:
    remote = COHORTS[cohort].get('pn_dir') is not None
    records = ECGRecordLoader.get_available_records(cohort, remote, data_root)
    dict_record_ids[cohort] = records
    
# # print len of list of records for each cohort
# for cohort, records in dict_record_ids.items():
#     print(f"{cohort}: {len(records)} records available")
    
# Default parameters for app
cohort_default = "ubc_registry"  # Default cohort to UBC registry
record_id_default = 'AC5137'  # Default record ID for the UBC registry
tmin_hour_default = 0  # Default start time in hours
tmax_hour_default = 1  # Default end time in hours
panels_default = ["rr", "ecg", "heartprint", "rainbow"]  # Default selected panels
panels_default = ["rr"]

max_ecg_trange = 0.01 # Maximum time range for ECG plot in hours (20 minutes)

# App setup
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP],
                # suppress_callback_exceptions=True,
                )
# Expose the Flask server for Gunicorn
server = app.server

app.title = "Holter PVC Analysis"

app.layout = dbc.Container([
    html.H1("Holter PVC Analysis", className="text-center mt-4 mb-4"),

    dbc.Row([
        # dbc.Col([], width=1),  # <-- this adds horizontal space (adjust width as needed)
        
        dbc.Col([
            html.Label("Cohort"),
            dcc.Dropdown(
                id="cohort-dropdown",
                options=[{'label': COHORTS[cohort]['name'] + f" (n={len(dict_record_ids[cohort])})", 'value': cohort} for cohort in cohorts_to_load],
                value=cohort_default,
                clearable=False,
                # style={"maxHeight": "400px", "overflow": "auto"},
            )
        ], width=3),

        dbc.Col([
            html.Label("Record ID"),
            dcc.Dropdown(
                id="record-dropdown",
                options=[{"label": record_id, "value": record_id} for record_id in dict_record_ids[cohort_default]],
                value=record_id_default,
                clearable=False,
            )
        ], width=2),

        dbc.Col([
            html.Label("Show Panels"),
            dcc.Dropdown(
                id="panel-dropdown",
                options=[
                    {"label": "RR Intervals", "value": "rr"},
                    {"label": "ECG", "value": "ecg"},
                    {"label": "Heartprint", "value": "heartprint"},
                    {"label": "Rainbow", "value": "rainbow"},
                ],
                value=panels_default,  # Default selected panels
                multi=True
            )
        ], width=4),

        dbc.Col([
            html.Label("Start (hrs)"),
            dbc.Input(
                id="start-time",
                type="number",
                value=tmin_hour_default,
                min=0,
                max=144,
                step=0.01,
            )
        ], width=1),

        dbc.Col([
            html.Label("End (hrs)"),
            dbc.Input(
                id="end-time",
                type="number",
                value=tmax_hour_default,
                min=0,
                max=144,
                step=0.01,
            )
        ], width=1),

        dbc.Col([
            html.Label("Run", style={"visibility": "hidden"}),  # keep height aligned with labels
            dbc.Button(
                "Run",
                id="run-button",
                color="primary",
                size="md",
                className="w-100",
                style={
                    "borderRadius": "6px",
                    "boxShadow": "0 2px 6px rgba(0, 0, 0, 0.1)"
                }
            )
        ], width=1),
        
        # dbc.Col([], width=0.5),  # <-- this adds horizontal space (adjust width as needed)
        
    ], className="mb-4"),
            
    # Spinner-wrapped output container
    dcc.Loading(
        id="loading-spinner",
        type="circle",
        color="#007bff",
        children= html.Div([
            dcc.Graph(id="fig-rr", style={"display": "none"}),
            dcc.Graph(id="fig-ecg", style={"display": "none"}),
            dcc.Graph(id="fig-heartprint", style={"display": "none"}),
            dcc.Graph(id="fig-rainbow", style={"display": "none"}),
    ])
    ),

    html.Footer([
        html.Hr(),
        html.P([
            "Created by ",
            html.A("Thomas Bury", href="https://thomasbury.net", target="_blank"),
            " with ",
            html.A("Dash", href="https://dash.plotly.com/", target="_blank"),
        ], className="text-center text-muted")
    ], className="mt-5")
], fluid=True)


# Callback to update figures based on cohort, record, panel choices and time range
@app.callback(
    Output("fig-rr", "figure"),
    Output("fig-rr", "style"),
    Output("fig-ecg", "figure"),
    Output("fig-ecg", "style"),
    Output("fig-heartprint", "figure"),
    Output("fig-heartprint", "style"),
    Output("fig-rainbow", "figure"),
    Output("fig-rainbow", "style"),
    Input("run-button", "n_clicks"),
    State("cohort-dropdown", "value"),
    State("record-dropdown", "value"),
    State("panel-dropdown", "value"),
    State("start-time", "value"),
    State("end-time", "value"),
    prevent_initial_call=True
)
def update_plots(n_clicks, cohort, record_id, panels, tmin_hour, tmax_hour):
    if None in [tmin_hour, tmax_hour] or tmax_hour <= tmin_hour:
        return html.Div("Please select a valid time range.", className="text-danger")
    
    # Import patient data    
    remote = COHORTS[cohort].get('pn_dir') is not None
    # data_root = COHORTS[cohort].get('data_root')

    p = PatientRecord(record_id=record_id, 
                    cohort=cohort, 
                    remote=remote, 
                    data_root=data_root, 
                    update_mislabels=True)

    p.load_hea_file()
    sampfrom=int(p.sample_freq*tmin_hour*3600)
    sampto=int(p.sample_freq*tmax_hour*3600)
    p.load_ann_file(sampfrom=sampfrom, sampto=sampto)
    p.process_intervals()
    
    
    # Set up list to hold plot panels
    plots = []

    if "rr" in panels:
        fig_rr = p.make_rr_plot(time_unit='hr')
        fig_rr.update_layout(title="RR intervals", height=400, font=dict(size=14),
                             margin={"l": 80, "r": 150, "t": 40, "b": 30})
        show_rr = {"display": "block"}
    else:
        fig_rr = px.line(title="RR intervals")
        fig_rr.update_layout(height=400, font=dict(size=14))
        show_rr = {"display": "none"}

    if "ecg" in panels:
        fig_ecg = px.line(title=f"ECG loads for selection of RR interval plot < {max_ecg_trange} hours")
        fig_ecg.update_layout(yaxis_title="Voltage (mV)",
                              font=dict(size=14),height=400,
                              margin={"l": 80, "r": 160, "t": 40, "b": 30}
                              )
        show_ecg = {"display": "block"}
    else:
        fig_ecg = px.line(title="ECG")
        fig_ecg.update_layout(height=400, font=dict(size=14))
        show_ecg = {"display": "none"}
    
       
    if "heartprint" in panels:
        heartprint_fig = p.make_heartprint(norm='max')
        heartprint_fig.update_layout(title="Heartprint", height=400, font=dict(size=14))
        show_heartprint = {"display": "block"}
    else:
        heartprint_fig = px.line(title="Heartprint")
        heartprint_fig.update_layout(height=400, font=dict(size=14))
        show_heartprint = {"display": "none"}
        
        
    if "rainbow" in panels:
        rainbow_fig = p.make_rainbow_plot()
        rainbow_fig.update_layout(title="Rainbow plot", height=400, font=dict(size=14))
        show_rainbow = {"display": "block"}
    else:
        rainbow_fig = px.line(title="Rainbow plot")
        rainbow_fig.update_layout(height=400, font=dict(size=14))
        show_rainbow = {"display": "none"}

    return fig_rr, show_rr, fig_ecg, show_ecg, heartprint_fig, show_heartprint, rainbow_fig, show_rainbow


# Callback to update ECG plot based on time window selection on interval plot
@app.callback(
    Output("fig-ecg", "figure", allow_duplicate=True),
    Input("fig-rr", "relayoutData"),
    State("cohort-dropdown", "value"),
    State("record-dropdown", "value"),
    State("panel-dropdown", "value"),
    State("start-time", "value"),
    State("end-time", "value"),
    prevent_initial_call=True,
)
def modify_time_window(relayout_data, cohort, record_id, panels, start_hour, end_hour):

    # if ECG panel not selected don't do anything
    if "ecg" not in panels:
        raise dash.exceptions.PreventUpdate()

    # ctx provides info on which input was triggered
    ctx = dash.callback_context
    # If layout_data was triggered
    # print (ctx.triggered[0])
    print(relayout_data)
    
    if ctx.triggered[0]["prop_id"] == "fig-rr.relayoutData":

        if relayout_data == None:
            relayout_data = {}

        # If neither bound has been changed (due to a click on other button) don't do anything
        if (
            ("xaxis.range[0]" not in relayout_data)
            and ("xaxis.range[1]" not in relayout_data)
            and ("xaxis.autorange" not in relayout_data)
            and ("xaxis.range" not in relayout_data)
        ):
            raise dash.exceptions.PreventUpdate()

        # If range has been auto-ranged
        if "xaxis.autorange" in relayout_data:
            tmin_adjust = start_hour
            tmax_adjust = end_hour

        # If lower bound has been changed
        if "xaxis.range[0]" in relayout_data:
            tmin_adjust = relayout_data["xaxis.range[0]"]
        else:
            tmin_adjust = start_hour

        # If upper bound has been changed
        if "xaxis.range[1]" in relayout_data:
            # Adjusted upper bound
            tmax_adjust = relayout_data["xaxis.range[1]"]
        else:
            tmax_adjust = end_hour
            
        # If range has changed
        if "xaxis.range" in relayout_data:
            tmax_adjust = relayout_data["xaxis.range"][1]
            tmin_adjust = relayout_data["xaxis.range"][0]

    # If record_id or segment_id were triggered
    else:
        tmin_adjust = start_hour
        tmax_adjust = end_hour


    # print(tmin_adjust, tmax_adjust)
    # If time window < 10 min, then import ECG data
    if tmax_adjust - tmin_adjust < max_ecg_trange:
        # Import patient data    
        remote = COHORTS[cohort].get('pn_dir') is not None
        # data_root = COHORTS[cohort].get('data_root')

        p = PatientRecord(record_id=record_id, 
                        cohort=cohort, 
                        remote=remote, 
                        data_root=data_root, 
                        update_mislabels=True)
        p.load_hea_file()
        sampfrom= int(p.sample_freq*tmin_adjust*3600)
        sampto= int(p.sample_freq*tmax_adjust*3600)
        p.load_dat_file(sampfrom=sampfrom, sampto=sampto)
            
        fig_ecg = p.make_ecg_plot(time_unit='hr')
        fig_ecg.update_layout(title='ECG', yaxis_title="Voltage (mV)",
                              font=dict(size=14),height=400,
                              margin={"l": 80, "r": 160, "t": 40, "b": 30}
                              )

    else:
        # Return an empty figure
        fig_ecg = px.line(title=f"ECG loads for selection of RR interval plot < {max_ecg_trange} hours")
        fig_ecg.update_layout(yaxis_title="Voltage (mV)",
                              font=dict(size=14),height=400,
                              margin={"l": 80, "r": 160, "t": 40, "b": 30}
                              )
    return fig_ecg


@app.callback(
    Output("record-dropdown", "options"),
    Output("record-dropdown", "value"),
    Input("cohort-dropdown", "value"),
)
def update_record_dropdown(cohort):
    record_ids = dict_record_ids[cohort]
    options = [{"label": rid, "value": rid} for rid in record_ids]

    # Preserve record_id_default on app load if it's valid for selected cohort
    if cohort == cohort_default and record_id_default in record_ids:
        value = record_id_default
    else:
        value = record_ids[0] if record_ids else None

    return options, value


if __name__ == "__main__":
    app.run(debug=True)
