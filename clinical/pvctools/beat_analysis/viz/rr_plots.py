import numpy as np
import pandas as pd

import plotly.express as px
import plotly.graph_objects as go
import plotly.express.colors as cols

from plotly.subplots import make_subplots



def make_rr_plot(df_beats, show_vn_inter=True, use_symbols=False,
                 reset_time=False):
    """
    Make a dot plot of beat-to-beat intervals and their type.
    Use plotly express as this optimizes performance for large datasets.

    Parameters
    ----------
    df_beats : pd.DataFrame
        DataFrame with columns ["time", "rr_interval", "rr_interval_type", "aux", "is_interpolated", "nib"].
        If 'ts_approx' is present, it will be plotted as well.
    show_vn_inter : bool, optional
        If True, VN intervals that are interpolated will be shown as VN_inter. Default is True.
    use_symbols : bool, optional
        If True, different symbols will be used for each rr_interval_type. Default is False.
    reset_time : bool, optional
        If True, reset the time to start from 0. Default is False.

    """

    

    
    symbol_map = dict(NN="circle", NV="square", VN="diamond", VV="triangle-up")
    
    color_map = {
        "NN": cols.qualitative.Plotly[0],
        "NV": cols.qualitative.Plotly[1],
        "VN": cols.qualitative.Plotly[2],
        "VV": cols.qualitative.Plotly[3],
        "VN_inter": cols.qualitative.Plotly[5],
        "ts_approx": cols.qualitative.Plotly[4],
    }

    # Ensure the input DataFrame has the required columns
    required_columns = ["time", "rr_interval", "rr_interval_type","aux", "is_interpolated", "nib"]
    for col in required_columns:
        if col not in df_beats.columns:
            raise ValueError(f"Input DataFrame must contain column: {col}")
    # # If dataframe is empty, return an empty figure
    # if df_beats.empty:
    #     return go.Figure()
    
    if show_vn_inter:
        # If is_interpolated is true, replace VN with VN_inter
        df_beats.loc[df_beats["is_interpolated"] & (df_beats["rr_interval_type"] == "VN"), "rr_interval_type"] = "VN_inter"
    
    # If ts_approx is in the columns, include it as a variable in rr_interval_type
    if "ts_approx" in df_beats.columns:
        ts_approx = df_beats[['time', "ts_approx"]].copy()
        ts_approx['rr_interval'] = ts_approx['ts_approx']
        ts_approx['rr_interval_type'] = "ts_approx"
        
        df_beats = pd.concat([df_beats, ts_approx], axis=0, ignore_index=True)

    df_plot = df_beats[df_beats['rr_interval_type'].isin(["NN", "NV", "VN", "VV", "VN_inter", "ts_approx"])].copy()
    

    # If reset time is True, reset the time to start from 0
    if reset_time:
        df_plot['time'] = df_plot['time'] - df_plot['time'].min()
    
    tmin = df_plot['time'].min()
    tmax = df_plot['time'].max()
    trange = tmax-tmin
        
    

    fig = px.scatter(df_plot, x="time", y="rr_interval",
                     color="rr_interval_type",
                     color_discrete_map=color_map,
                     symbol_map=symbol_map if use_symbols else None,  
                     hover_data=['nib',"aux"], 
    )
    
    # Make ts_approx off by default
    fig.for_each_trace(
        lambda t: t.update(visible="legendonly") if t.name == "ts_approx" else None
    )    

    # Inteval axes
    fig.update_yaxes(range=[0,2], fixedrange=True, title="RR interval")

    fig.update_xaxes(title="time", range=[tmin-trange*0.05, tmax+trange*0.05])

    fig.update_layout(
        height=400,
        title="Beat-to-beat interval plot",
        font={"family": "HelveticaNeue", "size": 14},
    )

    return fig


def make_rr_nib_nv_plot(df_beats, nib_range=[0, 10], nv_range=[0.2, 1.2], nv_bins=20):
    """
    Make a grid plot that contains:
        - Top centre: RR interval plot with different colors for each type of interval
        - Bottom left: NIB distribution
        - Bottom right: NV distribution
    
    Parameters
    ----------
    df_beats : pd.DataFrame
        DataFrame with columns ["time", "rr_interval", "rr_interval_type", "is_interpolated", "nib"]
    nib_range : list, optional
        Range of NIB values to plot. Default is [0, 10].
    nv_range : list, optional
        Range of NV values to plot. Default is [0.2, 1.2].
    nv_bins : int, optional
        Number of bins for the NV distribution histogram. Default is 20.
    
    """
    

    fig = make_subplots(
        rows=2,
        cols=2,
        specs=[[{"colspan": 2}, None], [{}, {}]],
        vertical_spacing=0.2,
    )

    # ------------
    # RR interval plot
    # ------------

    fig.add_trace(
        go.Scatter(
            x=df_beats[df_beats["rr_interval_type"] == "NN"]["time"],
            y=df_beats[df_beats["rr_interval_type"] == "NN"]["rr_interval"],
            marker=dict(color=cols.qualitative.Plotly[0]),
            mode="markers",
            name="NN",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df_beats[df_beats["rr_interval_type"] == "NV"]["time"],
            y=df_beats[df_beats["rr_interval_type"] == "NV"]["rr_interval"],
            marker=dict(color=cols.qualitative.Plotly[1]),
            mode="markers",
            name="NV",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df_beats[df_beats["rr_interval_type"] == "VN"]["time"],
            y=df_beats[df_beats["rr_interval_type"] == "VN"]["rr_interval"],
            marker=dict(color=cols.qualitative.Plotly[2]),
            mode="markers",
            name="VN",
        )
    )

    fig.add_trace(
        go.Scatter(
            x=df_beats[df_beats["rr_interval_type"] == "VV"]["time"],
            y=df_beats[df_beats["rr_interval_type"] == "VV"]["rr_interval"],
            marker=dict(color=cols.qualitative.Plotly[3]),
            mode="markers",
            name="VV",
        ),
        row=1,
        col=1,
    )

    # Inteval axes
    fig.update_yaxes(range=[0, 2], fixedrange=False, title="RR Interval (s)", row=1, col=1)
    fig.update_xaxes(title="Time (s)", row=1, col=1)

    # ------------
    # NIB dist.
    # ------------

    # Get NIB counts (only count once e.g. [3,3,3,3] is one count of NIB 3)
    nib_counts = df_beats["nib"].value_counts()
    nib_counts = nib_counts.reindex(np.arange(*nib_range), fill_value=0)
    nib_counts = nib_counts / (nib_counts.index + 1)

    fig.add_trace(
        go.Bar(
            x=nib_counts.index,
            y=nib_counts,
            width=0.8,
            showlegend=False,
            marker=dict(color=cols.qualitative.Plotly[0]),
        ),
        row=2,
        col=1,
    )
    # NIB axes
    fig.update_xaxes(title="NIB", type="category", row=2, col=1)
    fig.update_yaxes(title="Count", range=[-0.05, 50], row=2, col=1)

    # ------------
    # NV dist
    # ------------
    df_nv = df_beats[df_beats["rr_interval_type"] == "NV"]
    hist, bin_edges = np.histogram(
        df_nv["rr_interval"], bins=nv_bins, range=nv_range, density=False
    )
    # print(len(bin_edges))
    # print(len(hist))

    fig.add_trace(
        go.Bar(x=bin_edges[:-1] + 0.025, y=hist, showlegend=False, width=0.05),
        row=2,
        col=2,
    )
    #  axes
    fig.update_xaxes(title="NV", row=2, col=2)
    fig.update_yaxes(title="Count", range=[-0.05, 50], row=2, col=2)


    return fig




def make_nib_plot(df_beats, max_nib=20):
    """
    Make histogram showing NIB values

    """

    # Get NIB counts (only count once e.g. [3,3,3,3] is one count of NIB 3)
    nib_counts = df_beats["nib"].value_counts()
    nib_counts = nib_counts.reindex(np.arange(max_nib), fill_value=0)
    nib_counts = nib_counts / (nib_counts.index + 1)

    fig = go.Figure()

    fig.add_trace(
        go.Bar(x=nib_counts.index, y=nib_counts, width=0.8, showlegend=False),
    )
    # NIB axes
    fig.update_xaxes(
        title="NIB",
        type="category",
    )
    fig.update_yaxes(
        title="Count",
        # range=[-0.05, 50],
    )
    fig.update_layout(
        height=500,
        width=500,
        title="NIB values",
    )
    return fig


def make_nv_plot(df_beats):
    """
    Make histogram showing NV values

    """

    df_nv = df_beats[df_beats["rr_interval_type"] == "NV"]
    hist, bin_edges = np.histogram(df_nv["rr_interval"], bins=10, range=[0.4, 0.9], density=False)

    fig = go.Figure()

    fig.add_trace(
        go.Bar(x=bin_edges + 0.025, y=hist, showlegend=False),
    )
    # NIB axes
    fig.update_xaxes(
        title="NV",
    )
    fig.update_yaxes(
        title="Count",
        # range=[-0.05, 50],
    )
    fig.update_layout(
        height=500,
        width=500,
        title="NV  values",
    )
    return fig


# Test functions
if __name__ == "__main__":
    
    from pvctools.core.patient import PatientRecord
    from pvctools.utils.constants import DATA_ROOT_TMB_MAC, PROJECT_ROOT_TMB_MAC, COHORTS
    import os
    import pandas as pd

    import time
    t0 = time.time()

    cohort = 'ubc_registry'
    record_id = 'AC5137'
    filepath = os.path.join(DATA_ROOT_TMB_MAC,cohort, "wfdb", f"{record_id}.hea")
    pn_dir=None

    p = PatientRecord(filepath=filepath, pn_dir=pn_dir)
    p.load_hea_file()

    sampfrom=int(p.sample_freq*60*60*30.5)
    sampto=int(p.sample_freq*60*60*30.53)
    p.load_ann_file(sampfrom=sampfrom, sampto=sampto)
    p.load_dat_file(sampfrom=sampfrom, sampto=sampto)
    p.process_intervals()
    t1 = time.time()
    print(f"Time to load and process data: {t1 - t0:.2f} seconds")
    t0 = t1

    # # Make figs
    # fig_rr = p.make_rr_plot(time_unit='hr')   
    # fig_rr.show() 
    df_beats = p.df_beats
    samples_per_unit = p.sample_freq * 3600
    time_vector = df_beats['sample'] / samples_per_unit
    df_beats['time'] = time_vector
    df_beats['rr_interval'] = df_beats['rr_interval'] / p.sample_freq
    df_beats['ts_approx'] = df_beats['ts_approx'] / p.sample_freq
        
    signal = p.signal
    df_signal = pd.DataFrame()
    time_vector = np.arange(p.sampfrom_ecg, p.sampto_ecg) / samples_per_unit
    df_signal['time'] = time_vector
    for channel_idx, channel_data in enumerate(p.signal.T):
        df_signal[f'signal_{channel_idx}'] = channel_data
    df_signal = df_signal.melt(
        id_vars=['time'],
        var_name='channel',
        value_name='signal'
    )

    
    # fig_rr_ecg = p.make_rr_ecg_plot(time_unit='hr')
    # fig_rr_ecg.show()
        
