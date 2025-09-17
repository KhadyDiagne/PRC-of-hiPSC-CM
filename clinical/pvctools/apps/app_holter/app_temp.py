from dash.exceptions import PreventUpdate
import dash
from dash import html, dcc, Output, Input, State, no_update
import dash_bootstrap_components as dbc
import plotly.express as px

# --- Your imports ---
from pvctools.core.patient import PatientRecord
from pvctools.data.loader import ECGRecordLoader
from pvctools.utils.constants import DATA_ROOT_TMB_MAC, PROJECT_ROOT_TMB_MAC, COHORTS

# --- Setup ---
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], 
                # suppress_callback_exceptions=True,
                )
app.title = "Holter PVC Analysis"

# Preload record lists
dict_record_ids = {}
for cohort in COHORTS:
    remote = COHORTS[cohort].get('pn_dir') is not None
    data_root = COHORTS[cohort].get('data_root')
    records = ECGRecordLoader.get_available_records(cohort, remote, data_root)
    dict_record_ids[cohort] = records

# Defaults
cohort_default = "ubc_registry"
record_id_default = 'AC5137'
tmin_hour_default = 0
tmax_hour_default = 1
panels_default = ["rr", "ecg"]
max_ecg_trange = 0.2  # hours

# --- Layout ---
app.layout = dbc.Container([
    html.H1("Holter PVC Analysis", className="text-center mt-4 mb-4"),

    # Controls
    dbc.Row([
        dbc.Col([
            html.Label("Cohort"),
            dcc.Dropdown(
                id="cohort-dropdown",
                options=[{'label': COHORTS[cohort]['name'] + f" (n={len(dict_record_ids[cohort])})", 'value': cohort} for cohort in COHORTS],
                value=cohort_default,
                clearable=False
            )
        ], width=3),

        dbc.Col([
            html.Label("Record ID"),
            dcc.Dropdown(
                id="record-dropdown",
                options=[{"label": rid, "value": rid} for rid in dict_record_ids[cohort_default]],
                value=record_id_default,
                clearable=False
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
                value=panels_default,
                multi=True
            )
        ], width=4),

        dbc.Col([
            html.Label("Start Time (hrs)"),
            dbc.Input(id="start-time", type="number", value=tmin_hour_default, min=0, max=144, step=0.01)
        ], width=1),

        dbc.Col([
            html.Label("End Time (hrs)"),
            dbc.Input(id="end-time", type="number", value=tmax_hour_default, min=0, max=144, step=0.01)
        ], width=1),

        dbc.Col([
            html.Label("Run", style={"visibility": "hidden"}),
            dbc.Button("Run", id="run-button", color="primary", className="w-100")
        ], width=1),
    ], className="mb-4"),

    # Dynamic plots
    dcc.Loading(
        id="loading-spinner",
        type="circle",
        children=html.Div(id="plots-container")
    )
], fluid=True)

# --- Dynamic container builder ---
@app.callback(
    Output("plots-container", "children"),
    Input("run-button", "n_clicks"),
    State("panel-dropdown", "value"),
    prevent_initial_call=True
)
def build_plots(n_clicks, panels):
    """Only builds the container shells with known IDs."""
    if not panels:
        return html.Div("No panels selected", className="text-warning")

    plots = []
    if "rr" in panels:
        plots.append(dcc.Graph(id="fig-rr", style={"marginBottom": "40px"}))
    if "ecg" in panels:
        plots.append(dcc.Graph(id="fig-ecg", style={"marginBottom": "40px"}))
    if "heartprint" in panels:
        plots.append(dcc.Graph(id="fig-heartprint", style={"marginBottom": "40px"}))
    if "rainbow" in panels:
        plots.append(dcc.Graph(id="fig-rainbow", style={"marginBottom": "40px"}))

    return plots

# --- Plot generator ---
@app.callback(
    Output("fig-rr", "figure"),
    Output('fig-heartprint', 'figure'),
    Input("run-button", "n_clicks"),
    State("cohort-dropdown", "value"),
    State("record-dropdown", "value"),
    State("start-time", "value"),
    State("end-time", "value"),
    prevent_initial_call=True
)
def update_rr(n_clicks, cohort, record_id, tmin_hour, tmax_hour):
    if None in [tmin_hour, tmax_hour] or tmax_hour <= tmin_hour:
        raise PreventUpdate

    p = PatientRecord(
        record_id=record_id,
        cohort=cohort,
        remote=COHORTS[cohort].get('pn_dir') is not None,
        data_root=COHORTS[cohort].get('data_root'),
        update_mislabels=True
    )
    p.load_hea_file()
    p.load_ann_file(sampfrom=int(p.sample_freq*tmin_hour*3600),
                    sampto=int(p.sample_freq*tmax_hour*3600))
    p.process_intervals()

    fig_rr = p.make_rr_plot(time_unit='hr')
    fig_rr.update_layout(title="RR intervals", height=400, font=dict(size=14))
    
    fig_heartprint = p.make_heartprint_plot(time_unit='hr')
    fig_heartprint.update_layout(title="Heartprint", height=400, font=dict(size=14))
    
    return fig_rr, fig_heartprint




# --- ECG plot generator from RR selection ---
@app.callback(
    Output("fig-ecg", "figure"),
    Input("fig-rr", "relayoutData"),
    State("cohort-dropdown", "value"),
    State("record-dropdown", "value"),
    State("start-time", "value"),
    State("end-time", "value"),
    prevent_initial_call=True
)
def update_ecg(relayout_data, cohort, record_id, start_hour, end_hour):
    if not relayout_data:
        raise PreventUpdate

    # detect range changes
    if not any(k in relayout_data for k in ["xaxis.range[0]", "xaxis.range[1]", "xaxis.range", "xaxis.autorange"]):
        raise PreventUpdate

    if "xaxis.autorange" in relayout_data:
        tmin_adjust, tmax_adjust = start_hour, end_hour
    else:
        if "xaxis.range" in relayout_data:
            tmin_adjust, tmax_adjust = relayout_data["xaxis.range"]
        else:
            tmin_adjust = relayout_data.get("xaxis.range[0]", start_hour)
            tmax_adjust = relayout_data.get("xaxis.range[1]", end_hour)

    if tmax_adjust - tmin_adjust >= max_ecg_trange:
        fig_ecg = px.line(title=f"Zoom to < {max_ecg_trange} h for ECG")
        fig_ecg.update_layout(yaxis_title="Voltage (mV)", height=400)
        return fig_ecg

    p = PatientRecord(
        record_id=record_id,
        cohort=cohort,
        remote=COHORTS[cohort].get('pn_dir') is not None,
        data_root=COHORTS[cohort].get('data_root'),
        update_mislabels=True
    )
    p.load_hea_file()
    p.load_dat_file(sampfrom=int(p.sample_freq*tmin_adjust*3600),
                    sampto=int(p.sample_freq*tmax_adjust*3600))

    fig_ecg = p.make_ecg_plot(time_unit='hr')
    fig_ecg.update_layout(title="ECG", yaxis_title="Voltage (mV)", height=400)
    return fig_ecg

# --- Record dropdown updater ---
@app.callback(
    Output("record-dropdown", "options"),
    Output("record-dropdown", "value"),
    Input("cohort-dropdown", "value"),
)
def update_record_dropdown(cohort):
    record_ids = dict_record_ids[cohort]
    options = [{"label": rid, "value": rid} for rid in record_ids]
    value = record_id_default if (cohort == cohort_default and record_id_default in record_ids) else (record_ids[0] if record_ids else None)
    return options, value

if __name__ == "__main__":
    app.run(debug=True)
