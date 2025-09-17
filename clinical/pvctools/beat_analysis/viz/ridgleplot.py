import numpy as np
import plotly.graph_objects as go
from ridgeplot import ridgeplot
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score


def make_ridgeplot_ci_distributions(df_beats, use_dominant_morph=False, nv_range=[0.3,0.8]):
    """
    Make
        - ridge plot of NV distributions for different sinus cycle length
        - scatter plot of 5th percentile of NV distributions at each sinus cycle length
            and linear regression of the scatter plot
    
    Parameters
    --------
    df_beats : pd.DataFrame
        DataFrame with columns ["ts_approx (s)", "rr_interval_type", "interval (s)", "aux"].
    use_dominant_morph : bool, optional
        If True, only use the dominant morphology for NV distributions. Default is False.
    
    Returns
    -------
    fig_ridgeplot : plotly.graph_objects.Figure
        Ridge plot of NV distributions.
    fig_scatter : plotly.graph_objects.Figure
        Scatter plot of 5th percentile of NV distributions with linear regression.
    slope : float
        Slope of the linear regression.
    intercept : float
        Intercept of the linear regression.
    r2 : float
        R-squared value of the linear regression.

    """

    min_data_for_ci_dist = 50
    nn_bin_size = 0.1
    nv_quantile_to_approx_theta = 0.05

    # Get dominant morphology
    counts = df_beats["aux"].value_counts()
    dominant_morphpology = counts[counts.index != "0"].idxmax()

    nn_edges = np.arange(0.4, 1.5, nn_bin_size)
    list_samples = []
    column_names = []
    list_nn_values = []
    list_nv_quantile = []

    # Get nv values
    for nn_low in nn_edges:
        nn_high = nn_low + nn_bin_size
        if use_dominant_morph:
            df = df_beats[
                (df_beats["ts_approx (s)"] >= nn_low)
                & (df_beats["ts_approx (s)"] < (nn_high))
                & (df_beats["rr_interval_type"] == "NV")
                & (df_beats["aux"] == dominant_morphpology)
            ]

        else:
            df = df_beats[
                (df_beats["ts_approx (s)"] >= nn_low)
                & (df_beats["ts_approx (s)"] < (nn_high))
                & (df_beats["rr_interval_type"] == "NV")
            ]

        if len(df["rr_interval"].values) > min_data_for_ci_dist:
            list_samples.append(df["rr_interval"].values)

            column_names.append(f"{((nn_low+nn_high)/2):.2f}")

            # Get NV lower bound
            list_nn_values.append((nn_low + nn_high) / 2)
            nv_quantile = df["rr_interval"].quantile(nv_quantile_to_approx_theta)
            list_nv_quantile.append(nv_quantile)

    if len(list_samples) == 0:
        print(f"not enough data")
        return None, None, None, None, None

    # ----------
    # Make ridge plot of distributiosn
    # ----------
    fig_ridgeplot = ridgeplot(
        samples=list_samples[::-1], # loop backwards
        # bandwidth=4,
        kde_points=np.linspace(*nv_range, 500),
        colorscale="viridis",
        colormode="row-index",
        opacity=0.6,
        labels=column_names[::-1],
        spacing=5 / 9,
    )

    fig_ridgeplot.update_layout(
        font_size=18,
        template="simple_white",
        # plot_bgcolor="white",
        # xaxis_tickvals=[-12.5, 0, 12.5, 25, 37.5, 50, 62.5, 75, 87.5, 100, 112.5],
        # xaxis_ticktext=["", "0", "", "25", "", "50", "", "75", "", "100", ""],
        xaxis_gridcolor="rgba(0, 0, 0, 0.1)",
        yaxis_gridcolor="rgba(0, 0, 0, 0.1)",
        xaxis_title="Coupling interval, NV (s)",
        yaxis_title="Sinus cycle length, ts (s)",
        showlegend=False,
    )

    # ----------
    # Make scatter plot of lower bounds and linear regression
    # ----------

    # compute linear regression
    x = np.array(list_nv_quantile)
    y = np.array(list_nn_values)
    # Reshape x for sklearn
    x_reshaped = x.reshape(-1, 1)

    # Linear regression
    model = LinearRegression()
    model.fit(x_reshaped, y)
    y_pred = model.predict(x_reshaped)
    r2 = r2_score(y, y_pred)

    # Regression coefficients
    slope = model.coef_[0]
    intercept = model.intercept_

    # Regression equation
    equation_text = f"y = {slope:.2f}x + {intercept:.2f}<br>R² = {r2:.3f}"

    fig_scatter = go.Figure()
    fig_scatter.add_trace(
        go.Scatter(
            x=list_nv_quantile,
            y=list_nn_values,
            mode="markers",
            marker=dict(size=10),
            showlegend=False,
        )
    )
    # line regression line
    fig_scatter.add_trace(
        go.Scatter(
            x=x,
            y=y_pred,
            mode="lines",
            name="Fit",
            line=dict(color="red"),
            showlegend=False,
        )
    )
    # Add inset text
    fig_scatter.add_annotation(
        x=0.95,
        y=0.05,
        font=dict(size=18),
        xref="paper",
        yref="paper",
        text=equation_text,
        showarrow=False,
        align="left",
        bordercolor="black",
        borderwidth=1,
        bgcolor="white",
        opacity=0.8,
    )

    fig_scatter.update_layout(
        template="simple_white",
        xaxis_title="Coupling interval, NV (s)",
        yaxis_title="Sinus cycle length, ts (s)",
    )


    return fig_ridgeplot, fig_scatter, slope, intercept, r2


