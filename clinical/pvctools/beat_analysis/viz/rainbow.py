
import numpy as np
import pandas as pd

import plotly.express as px
import plotly.graph_objects as go
from plotly.express.colors import qualitative as cols

def make_rainbow_plot(df_beats, nbins=50, total_beats_thresh=50,show_total_beats=False):
    
    # Ensure the input DataFrame has the required columns
    required_columns = ["time (s)", "beat_type", "ts_approx (s)","nib","is_interpolated"]
    for col in required_columns:
        if col not in df_beats.columns:
            raise ValueError(f"Input DataFrame must contain column: {col}")
    
    # Consider only beats that are N or V
    df_beats = df_beats[df_beats["beat_type"].isin(["N", "V"])]

    # Add option to subtract 1 from the NIB value if preceding PVC is interpolated
    # TODO
    

    ts_min = df_beats["ts_approx (s)"].min()
    ts_max = df_beats["ts_approx (s)"].max()
    # bins = np.linspace(ts_min, ts_max, nbins + 1)
    bins = np.linspace(0, 2, nbins + 1) # consistent bins for every record

    # Create a new DataFrame to hold the histogram data
    list_dict = []
    for i in range(len(bins) - 1):
        bin_start = bins[i]
        bin_end = bins[i + 1]
        bin_mask = (df_beats["ts_approx (s)"] >= bin_start) & (df_beats["ts_approx (s)"] < bin_end)
        
        # Count the total number of beats
        total_beats = df_beats[bin_mask].shape[0]

        # If no beats in bin, continue to next bin
        if total_beats == 0:
            continue

        # Count the number of V beats
        v_count = df_beats[bin_mask & (df_beats["beat_type"] == "V")].shape[0]
        
        # Count the number of V beats in each NIB rhythm
        v_count_nib0 = df_beats[bin_mask & (df_beats["beat_type"] == "V") & (df_beats["nib"] == 0)].shape[0]
        v_count_nib1 = df_beats[bin_mask & (df_beats["beat_type"] == "V") & (df_beats["nib"] == 1)].shape[0]
        v_count_nib2 = df_beats[bin_mask & (df_beats["beat_type"] == "V") & (df_beats["nib"] == 2)].shape[0]
        v_count_nib3 = df_beats[bin_mask & (df_beats["beat_type"] == "V") & (df_beats["nib"] == 3)].shape[0]
        v_count_nib4 = df_beats[bin_mask & (df_beats["beat_type"] == "V") & (df_beats["nib"] == 4)].shape[0]
        v_count_nib5_plus = df_beats[bin_mask & (df_beats["beat_type"] == "V") & (df_beats["nib"] >= 5)].shape[0]
        
        # Compute proportion of V beats in each NIB rhythm
        v_proportion = v_count / total_beats
        v_proportion_nib0 = v_count_nib0 / total_beats
        v_proportion_nib1 = v_count_nib1 / total_beats
        v_proportion_nib2 = v_count_nib2 / total_beats
        v_proportion_nib3 = v_count_nib3 / total_beats
        v_proportion_nib4 = v_count_nib4 / total_beats
        v_proportion_nib5_plus = v_count_nib5_plus / total_beats
        
        
        # Add data to dictionary
        list_dict.append({
            "bin_start": bin_start,
            "bin_end": bin_end,
            "bin_centre": (bin_start + bin_end) / 2,
            "total_beats": total_beats,
            "v_proportion": v_proportion,
            "v_proportion_nib0": v_proportion_nib0,
            "v_proportion_nib1": v_proportion_nib1,
            "v_proportion_nib2": v_proportion_nib2,
            "v_proportion_nib3": v_proportion_nib3,
            "v_proportion_nib4": v_proportion_nib4,
            "v_proportion_nib5_plus": v_proportion_nib5_plus,
        })
    
    
    df = pd.DataFrame(list_dict)
    
    # If no data to plot, return an empty figure
    if df.empty:
        fig = go.Figure()
        fig.update_layout(
            height=400,
            title="No data to plot",
            font={"family": "HelveticaNeue", "size": 14},
        )
        return fig
    
    # Create the figure using plotly express
    df_plot = df.melt(id_vars=["bin_centre", "total_beats", "v_proportion"],
                      value_vars=["v_proportion_nib0", "v_proportion_nib1", "v_proportion_nib2", "v_proportion_nib3", "v_proportion_nib4", "v_proportion_nib5_plus"],
                      var_name="NIB",
                      value_name="%PVC")
    
    # Only plot bins that have greater than total_beats_thresh beats
    df_plot = df_plot[df_plot["total_beats"] >= total_beats_thresh]
    
    fig = px.bar(
        df_plot,
        x="bin_centre",
        y="%PVC",
        color="NIB",
        hover_data=['total_beats'],
    )
    
    
    if show_total_beats:
        # Add a trace for total_beats that uses a separate y-axis
        fig.add_trace(
            go.Scatter(
                x=df["bin_centre"],
                y=df["total_beats"],
                mode="lines",
                name="Total beats",
                line=dict(color='black', width=2,dash='dash'),
                yaxis='y2',
            )
        )
        
        fig.update_layout(
            yaxis2=dict(
                title="Total beats",
                overlaying="y",
                side="right",
                range=[-(0.02/0.65)*1.02*(df['total_beats'].max()), 1.02*df["total_beats"].max()],
                ),
            # shift legend to the right
            legend=dict(
                x=1.15,    # just right of the plot area
                y=1,       # top-aligned
                xanchor="left",
                yanchor="top"
            ),
        )
    
    fig.update_layout(
        bargap=0,
    )
    fig.update_layout(
        xaxis=dict(title='ts approx (s)',range=[ts_min-0.1, ts_max+0.1]),
        yaxis = dict(title='Proportion PVC', range=[-0.02,0.65]))
    
    # Update legend labels
    fig.for_each_trace(lambda t: t.update(name=t.name.replace("v_proportion_nib", "")))
    
    return fig



def make_fig_beats_vs_ts_with_nib(df_beats, nbins=100, barmode='overlay',nib_ascending=True,plot_mode='lines+bars',nib_cap=10,show_pvc_count=True):
    """
    Make a figure showing the numer of beats at each NIB as a function of ts

    Parameters
    ----------
    df_beats : pd.DataFrame
        DataFrame with columns ['nib', 'ts_approx'].
    nbins : int, optional
        Number of bins for the histogram. Default is 100.
    barmode : str, optional 
        The mode of the histogram bars. Options are 'group', 'overlay', 'relative', or 'stack'. Default is 'stack'.
    nib_ascending : bool, optional
        If True, NIB values are sorted in ascending order. If False, they are sorted in descending order. Default is True.
    plot_mode : str, optional
        The mode of the plot. Options are 'lines', 'bars', or 'lines+bars'. Default is 'lines+bars'.
    nib_cap : int, optional
        The cap for NIB values. If a NIB value is greater than this cap, it will be set to this cap. Default is 10.


    Returns
    -------
    fig : plotly.graph_objects.Figure
        Figure object with the plot.
    
    """

    # Ensure the input DataFrame has the required columns
    if not all(col in df_beats.columns for col in ["nib", "ts_approx"]):
        raise ValueError("Input DataFrame must contain columns:  'nib', 'ts_approx'")


    df_plot = df_beats[['nib','ts_approx']].copy()
    
    # Remove NIB=-1 values
    df_plot = df_plot[df_plot["nib"] >= 0]
    
    # If no NIB values are present, return an empty figure
    if df_plot.empty:
        fig = go.Figure()
        fig.update_layout(
            height=400,
            title="No NIB values available",
            font={"family": "HelveticaNeue", "size": 14},
        )
        return fig
    
    # Set NIB values greater than a certain cap to that cap
    df_plot.loc[df_plot["nib"] >= nib_cap, "nib"] = nib_cap
    
    # Create color map  for NIB values
    color_discrete_map = {'0': cols.qualitative.Plotly[0],
                            '1': cols.qualitative.Plotly[1],
                            '2': cols.qualitative.Plotly[2],
                            '3': cols.qualitative.Plotly[3],
                            '4': cols.qualitative.Plotly[4],
                            str(nib_cap): cols.qualitative.Plotly[5],}
    
    df_plot['nib'] = df_plot['nib'].astype(str)  # Convert NIB to string for categorical plotting 

    # Only plot NIB values in the color map
    df_plot = df_plot[df_plot["nib"].isin(color_discrete_map.keys())]
    
    # make nib columnn categorical
    df_plot['nib'] = pd.Categorical(df_plot['nib'], categories=list(color_discrete_map.keys()), ordered=True)
    df_plot = df_plot.sort_values(by='nib', ascending=nib_ascending)
    
    # get histogram data
    
    # Define bins
    bins = np.linspace(0, 2, nbins+1)
    
    # Compute histogram for each nib
    hist_data = {}
    for nib_value, group in df_plot.groupby('nib',observed=True):
        counts, bin_edges = np.histogram(group['ts_approx'], bins=bins)
        hist_data[nib_value] = {
            'counts': counts,
            'bin_edges': bin_edges
        }

    # Create a DataFrame for the histogram data
    rows = []
    for nib_value, data in hist_data.items():
        bin_edges = data['bin_edges']
        counts = data['counts']
        for i in range(len(counts)):
            rows.append({
                'nib': nib_value,
                'bin_centre':(bin_edges[i]+bin_edges[i+1])/2,
                'count': counts[i]
            })

    hist_df = pd.DataFrame(rows)
    hist_df['nib'] = pd.Categorical(hist_df['nib'], categories=list(color_discrete_map.keys()), ordered=True)

    fig = go.Figure()

    # Add traces for lines
    if plot_mode in ['lines', 'lines+bars']:
        for nib_value, group in hist_df.groupby('nib',observed=True):
            fig.add_trace(
                go.Scatter(
                    x=group['bin_centre'],
                    y=group['count'],
                    mode='lines',
                    name=f'{nib_value}' if nib_value != str(nib_cap) else f'{nib_cap}+',
                    line=dict(color=color_discrete_map[nib_value], width=2),
                )
            )
    # Add traces for bars
    if plot_mode in ['bars', 'lines+bars']:
        for nib_value, group in hist_df.groupby('nib',observed=True):
            fig.add_trace(
                go.Bar(
                    x=group['bin_centre'],
                    y=group['count'],
                    name=f'{nib_value}' if nib_value != str(nib_cap) else f'{nib_cap}+',
                    marker_color=color_discrete_map[nib_value],
                    width=0.02,
                    opacity=0.7,
                    marker_line=dict(width=0),
                )
            )
    
    if show_pvc_count:
        # Add trace for number of PVCs
        df_pvc = df_beats[df_beats["beat_type"] == "V"]
        # Only count PVCs that have a NIB value (to be consistent with NIB histogram)
        df_pvc = df_pvc[df_pvc["nib"] >= 0]
        # Get histogram of PVCs as a function of ts_approx
        pvc_hist, pvc_bin_edges = np.histogram(df_pvc["ts_approx"], bins=bins)
        # Add PVC histogram as a line trace - dotted black
        fig.add_trace(
            go.Scatter(
                x=(pvc_bin_edges[:-1] + pvc_bin_edges[1:]) / 2,
                y=pvc_hist,
                mode='lines',
                name='PVC count',
                line=dict(color='black', width=2, dash='dot'),
            )
        )
    
    
    # Add trace for total number of beats at each ts_approx
    total_counts = hist_df.groupby('bin_centre')['count'].sum().reset_index()
    fig.add_trace(
        go.Scatter(
            x=total_counts['bin_centre'],
            y=total_counts['count'],
            mode='lines',
            name='Total beats',
            line=dict(color='grey', width=2, dash='dash'),
        )
    )
    
    
    # Set bar mode
    fig.update_layout(barmode=barmode, legend_title_text="NIB", title="Number of beats at each NIB as a function of ts_approx")
    
    fig.update_xaxes(title="ts_approx (s)")
    fig.update_yaxes(title="Beat count")
    
    return fig

