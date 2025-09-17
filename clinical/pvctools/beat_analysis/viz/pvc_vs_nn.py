

import numpy as np
import pandas as pd

import plotly.express as px
import plotly.graph_objects as go
import plotly.express.colors as cols

from pvctools.utils.constants import map_nib_seq_to_beat_seq


def make_fig_pvc_nn_repeating(df_pvc_nn):
    """
    Make scatter plot of PVC count vs NN avg
    Color determines repeating NIB sequence - gray if not repeating
    
    """
    # Assign categories to repeaeting_seq
    categories = ['no repeat']+ list(map_nib_seq_to_beat_seq.keys())
    df_pvc_nn["repeating_seq"] = pd.Categorical(
        df_pvc_nn["repeating_seq"], categories=categories
    )

    df_pvc_nn_contig = df_pvc_nn[df_pvc_nn["is_contin"]]
    df_pvc_nn_repeating = df_pvc_nn[
        df_pvc_nn["repeating_seq"] != "no repeat"
    ].sort_values("repeating_seq")

    # Get proportion of min segments that are continuous
    prop_min_contig = len(df_pvc_nn_contig) / len(df_pvc_nn)
    prop_min_repeating = len(df_pvc_nn_repeating) / len(df_pvc_nn_contig)

    # Fig with trace for repeating NIB seq
    fig = px.scatter(
        df_pvc_nn_repeating,
        x="nn_avg (s)",
        y="num_v",
        color="repeating_seq",
        opacity=1,
        hover_data=["idx", "prop_v", "num_v", "num_beats", "repeating_seq"],
    )
    fig.update_traces(marker_size=5)

    # Trace for contiguous minutes that are NOT repeating NIB seq
    # drop idx that are in nib repeating
    idx_repeating = df_pvc_nn_repeating["idx"].values
    df_plot = df_pvc_nn_contig.set_index("idx").drop(idx_repeating)
    fig.add_trace(
        go.Scatter(
            # x=df_plot["hr_avg"],
            x=df_plot["nn_avg (s)"],
            y=df_plot["num_v"],
            marker=dict(color="gray"),
            mode="markers",
            opacity=0.25,
            name="non-repeating",
            text=df_plot.index,
        )
    )

    fig.add_annotation(
        text="prop_contiguous={:.2f}".format(prop_min_contig),
        x=0.5,
        y=0.99,
        xref="paper",
        yref="paper",
        showarrow=False,
    )
    fig.add_annotation(
        text="prop_repeating={:.2f}".format(prop_min_repeating),
        x=0.5,
        y=0.96,
        xref="paper",
        yref="paper",
        showarrow=False,
    )

    return fig



