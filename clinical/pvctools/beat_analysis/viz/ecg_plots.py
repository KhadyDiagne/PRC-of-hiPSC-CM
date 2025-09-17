
import numpy as np
import pandas as pd

import plotly.express as px
import plotly.graph_objects as go
import plotly.express.colors as cols

from plotly.subplots import make_subplots



def make_ecg_plot(df_signal, subplots=False, reset_time=False):
    """
    Make a simple ECG plot with time on x-axis and signal on y-axis.
    If the DataFrame contains multiple channels, it will be used to either
    color the lines or create subplots for each channel.
    
    Parameters
    ----------
    df_signal : pd.DataFrame
        DataFrame with columns ['time', 'signal', 'channel'].
    subplots : bool, optional
        If True, create subplots for each channel. Default is False.
    reset_time : bool, optional
        If True, reset the time to start from 0. Default is False.
        
    Returns
    -------
    fig : plotly.graph_objects.Figure
    """
    
    # Ensure the input DataFrame has the required columns
    if not all(col in df_signal.columns for col in ["time", "signal", "channel"]):
        raise ValueError("Input DataFrame must contain columns: 'time', 'signal'")
    
    # Reset time if requested
    if reset_time:
        df_signal["time"] = df_signal["time"] - df_signal["time"].min()
    
    if not subplots:
        fig = px.line(df_signal, x="time", y="signal", color='channel', title="ECG Signal")
        fig.update_layout(
            height=400,
            font={"family": "HelveticaNeue", "size": 14},
        )
        fig.update_xaxes(title="Time")
        fig.update_yaxes(title="Signal")
        
    else:
        fig = px.line(
            df_signal,
            x="time",
            y="signal",
            color='channel',
            facet_row="channel",
        )
        
        # Remove the title for each subplot
        fig.for_each_annotation(lambda a: a.update(text=""))
        
        # Remove matching y axis
        fig.update_yaxes(matches=None)


        # fig.update_xaxes(title="Time")
        fig.update_yaxes(title="Signal")

    return fig




def make_rr_ecg_plot_express(df_beats, df_signal, show_vn_inter=True,
                     panel_order="rr-ecg", use_symbols=False):
    """
    Makes a grid plot that contains:
        - RR interval plot
        - ECG plot

    Use plotly express for the RR interval plot as faster generation time for large datasets
    
    
    Parameters
    ----------
    df_beats : pd.DataFrame
        DataFrame with columns ["time", "rr_interval", "rr_interval_type", "aux", "is_interpolated", "nib"].
        If 'ts_approx' is present, it will be plotted as well.
    df_signal : pd.DataFrame
        DataFrame with columns ['time', 'signal', 'channel'].
    show_vn_inter : bool, optional
        If True, VN intervals from interpolated PVCs will be shown as VN_inter. Default is True.
    panel_order : str, optional
        The order of the panels in the plot. Options are "rr-ecg" or "ecg-rr". Default is "rr-ecg".
        
    Returns
    -------
    fig : plotly.graph_objects.Figure
    """
    
    if panel_order == "rr-ecg":
        rr_row, ecg_row = 1, 2
        rr_yaxis= 'y2'
        ecg_yaxis='y'
        ecg_xaxis='x'
        
    elif panel_order == "ecg-rr":
        rr_row, ecg_row = 2, 1
        rr_yaxis='y'
        ecg_yaxis='y2'
        ecg_xaxis='x2'
    else:
        raise ValueError("panel_order must be either 'rr-ecg' or 'ecg-rr'")

    # Ensure df_beats DataFrame has the required columns
    required_columns = ["time", "rr_interval", "rr_interval_type", "aux", "is_interpolated", "nib"]
    for col in required_columns:
        if col not in df_beats.columns:
            raise ValueError(f"Input DataFrame must contain column: {col}")

    if not all(col in df_signal.columns for col in ["time", "signal"]):
        raise ValueError("Input DataFrame must contain columns: 'time', 'signal'")
    
    
    tmin = df_beats['time'].min()
    tmax = df_beats['time'].max()
    trange = tmax-tmin
    
    symbol_map = dict(NN="circle", NV="square", VN="diamond", VV="triangle-up")
    
    color_map = {
        "NN": cols.qualitative.Plotly[0],
        "NV": cols.qualitative.Plotly[1],
        "VN": cols.qualitative.Plotly[2],
        "VV": cols.qualitative.Plotly[3],
        "VN_inter": cols.qualitative.Plotly[5],
        "ts_approx": cols.qualitative.Plotly[4],
    }

 
    # Check if the DataFrame is empty
    if df_beats.empty:
        raise ValueError("Input DataFrame is empty. Cannot create RR plot.")
    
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
    
    # Add a dummy row to create a second row for the ECG plot
    df_plot['row'] = rr_row
    df_plot2= df_plot.iloc[:1].copy()  # Create an empty DataFrame with the same columns
    df_plot2['rr_interval'] = np.nan
    df_plot2['row'] = ecg_row  # Assign row number for the second row
    
    df_plot = pd.concat([df_plot, df_plot2], ignore_index=True).sort_values(by='row')
    print(df_plot['row'].value_counts())

    
    fig = px.scatter(df_plot, x="time", y="rr_interval",
                     facet_row="row",
                     color="rr_interval_type",
                     color_discrete_map=color_map,
                     symbol_map=symbol_map if use_symbols else None,  
                     hover_data=['nib',"aux"],
    )
    
    # Make ts_approx off by default
    fig.for_each_trace(
        lambda t: t.update(visible="legendonly") if t.name == "ts_approx" else None
    )    

    fig.update_layout(
        height=400,
        title="Beat-to-beat interval plot",
        font={"family": "HelveticaNeue", "size": 14},
    )

    ########## Add the ECG signal trace on lower panel
    fig.add_trace(
        go.Scatter(
            x=df_signal["time"],
            y=df_signal["signal"],
            mode="lines",
            name="ECG Signal",
            line=dict(color=cols.qualitative.Plotly[0]),
            xaxis=ecg_xaxis,
            yaxis=ecg_yaxis,
        ),
    )
    
    # Axes properties
    fig.layout.yaxis = {'anchor':'x',
                   'domain':[0.0, 0.485],
                   'fixedrange': True,
                   'title': "ECG Signal" if panel_order == "rr-ecg" else "RR interval (s)",
                   'range': [-0.5, 0.5] if panel_order == "rr-ecg" else [0, 2],
                    }
    
    fig.layout.yaxis2 =   {'anchor':'x',
                   'domain':[0.515, 1.0],
                   'fixedrange': True,
                   'title': "RR interval (s)" if panel_order == "rr-ecg" else "ECG Signal",
                   'range': [0, 2] if panel_order == "rr-ecg" else [-0.5, 0.5],
                    }
                   
    fig.for_each_annotation(lambda a: a.update(text=''))

    return fig



def make_rr_ecg_plot(df_beats, df_signal, show_vn_inter=True,
                     panel_order="rr-ecg", reset_time=False):
    """
    Makes a grid plot that contains:
        - RR interval plot
        - ECG trace on separate panels

    Parameters
    ----------
    df_beats : pd.DataFrame
        DataFrame with columns ["time", "rr_interval", "rr_interval_type", "aux", "is_interpolated", "nib"].
        If 'ts_approx' is present, it will be plotted as well.
    df_signal : pd.DataFrame
        DataFrame with columns ['time', 'signal', 'channel'].
    show_vn_inter : bool, optional
        If True, VN intervals from interpolated PVCs will be shown as VN_inter. Default is True.
    panel_order : str, optional
        The order of the panels in the plot. Options are "rr-ecg" or "ecg-rr". Default is "rr-ecg".
    reset_time : bool, optional
        If True, reset the time to start from 0. Default is False.
        
        
    Returns
    -------
    fig : plotly.graph_objects.Figure
    """
    

    # Ensure df_beats DataFrame has the required columns
    required_columns = ["time", "rr_interval", "rr_interval_type", "aux", "is_interpolated", "nib"]
    for col in required_columns:
        if col not in df_beats.columns:
            raise ValueError(f"Input DataFrame must contain column: {col}")

    if not all(col in df_signal.columns for col in ["time", "signal", "channel"]):
        raise ValueError("Input DataFrame must contain columns: 'time', 'signal'")
    
    # Reset time if requested
    # Reset by min time in ECG signal
    if reset_time:
        df_beats["time"] = df_beats["time"] - df_signal["time"].min()
        df_signal["time"] = df_signal["time"] - df_signal["time"].min()
    
    # Determine the number of channels in the ECG signal
    num_channels = df_signal['channel'].nunique()
    num_rows = 1 + num_channels
        
    if panel_order == "rr-ecg":
        rr_row = 1
    elif panel_order == "ecg-rr":
        rr_row = num_rows
    else:
        raise ValueError("panel_order must be either 'rr-ecg' or 'ecg-rr'")
        
    # Initialize the figure with subplots
    fig = make_subplots(rows=num_rows, cols=1,
                        shared_xaxes=True,
                        vertical_spacing=0.02)
    
    
    ####### ADD RR INTERVAL TRACES  
    if show_vn_inter:
        # If is_interpolated is true, replace VN with VN_inter
        df_beats.loc[df_beats["is_interpolated"] & (df_beats["rr_interval_type"] == "VN"), "rr_interval_type"] = "VN_inter"
        
    # Hover template
    hovertemplate = ("Time: %{x}<br>" +
                    "RR interval: %{y}<br>" +
                    "RR type" + ": %{customdata[0]}<br>" +
                    "Morphology: %{customdata[1]}<br>" +
                    "Is interpolated: %{customdata[2]}<br>" + 
                    "NIB: %{customdata[3]}<extra></extra>")

    # Trace for NN intervals
    df_trace = df_beats[df_beats["rr_interval_type"] == "NN"]
    customdata = df_trace[["rr_interval_type", "aux", "is_interpolated", "nib"]]
    fig.add_trace(
        go.Scatter(
            x=df_trace["time"],
            y=df_trace["rr_interval"],
            marker=dict(color=cols.qualitative.Plotly[0]),
            mode="markers",
            name="NN",
            customdata=customdata,  # Add extra info
            hovertemplate=hovertemplate,
        ),
        row=rr_row, col=1,
    )

    # Add trace for NV intervals
    df_trace = df_beats[df_beats["rr_interval_type"] == "NV"]
    customdata = df_trace[["rr_interval_type", "aux", "is_interpolated", "nib"]]
    fig.add_trace(
        go.Scatter(
            x = df_trace["time"],
            y = df_trace["rr_interval"],
            marker=dict(color=cols.qualitative.Plotly[1]),
            mode="markers",
            name="NV",
            customdata=customdata,  
            hovertemplate=hovertemplate,
        ),
        row=rr_row, col=1,
    )
    
    # Add trace for VN intervals
    df_trace = df_beats[df_beats["rr_interval_type"] == "VN"]
    customdata = df_trace[["rr_interval_type", "aux", "is_interpolated", "nib"]]
    fig.add_trace(
        go.Scatter(
            x= df_trace["time"],
            y= df_trace["rr_interval"],
            marker=dict(color=cols.qualitative.Plotly[2]),
            mode="markers",
            name="VN",
            customdata=customdata,  
            hovertemplate=hovertemplate,
                            ),
                row=rr_row, col=1,
    )

    # Add trace for VV intervals
    df_trace = df_beats[df_beats["rr_interval_type"] == "VV"]
    customdata = df_trace[["rr_interval_type", "aux", "is_interpolated", "nib"]]
    fig.add_trace(
        go.Scatter(
            x=df_trace["time"],
            y=df_trace["rr_interval"],
            marker=dict(color=cols.qualitative.Plotly[3]),
            mode="markers",
            name="VV",
            customdata=customdata,  
            hovertemplate=hovertemplate,
        ),
        row=rr_row, col=1,
    )
    
    # Add trace for VN_inter intervals
    df_trace = df_beats[df_beats["rr_interval_type"] == "VN_inter"]
    customdata = df_trace[["rr_interval_type", "aux", "is_interpolated", "nib"]]
    fig.add_trace(
        go.Scatter(
            x=df_trace["time"],
            y=df_trace["rr_interval"],
            marker=dict(color=cols.qualitative.Plotly[5]),
            mode="markers",
            name="VN_inter",
            customdata=customdata,  
            hovertemplate=hovertemplate,
        ),
        row=rr_row, col=1,
    )
    

    # If ts_approx in the columns
    if "ts_approx" in df_beats.columns:
        customdata = df_beats[["rr_interval_type","aux", "is_interpolated", "nib"]]
        fig.add_trace(
            go.Scatter(
                x=df_beats["time"],
                y=df_beats["ts_approx"],
                marker=dict(color=cols.qualitative.Plotly[4]),
                mode="markers",
                name="ts_approx",
                customdata=customdata,  
                hovertemplate=hovertemplate,                
            ),
            row=rr_row, col=1,
        )    
        

    ########## Add the ECG signal traces
    for idx, channel in enumerate(df_signal['channel'].unique()):
        row = idx + 1 if panel_order == "ecg-rr" else idx+2
        df_channel = df_signal[df_signal['channel'] == channel]
        # Add a trace for each channel
        fig.add_trace(
            go.Scatter(
                x=df_channel["time"],
                y=df_channel["signal"],
                mode="lines",
                name=channel,
                line=dict(color=cols.qualitative.Plotly[idx]),
            ),
            row=row, col=1
        )
        fig.update_yaxes(title='Signal', row=row, col=1)
    
    # Make ts_approx off by default
    fig.for_each_trace(
        lambda t: t.update(visible="legendonly") if t.name == "ts_approx" else None
    )   
    
    # Axes properties for RR interval plot
    fig.update_yaxes(range=[0,2], fixedrange=True, title="RR interval (s)", row=rr_row, col=1)
    
    # Axes properties for  ECG signal plot
    # fig.update_yaxes(range=[-0.5,0.5], fixedrange=True, title="ECG Signal", row=ecg_row, col=1)

    fig.update_layout(
        font={"family": "HelveticaNeue", "size": 14},
    )

    return fig

