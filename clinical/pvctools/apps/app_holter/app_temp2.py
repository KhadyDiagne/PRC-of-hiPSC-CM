import dash
from dash import dcc, html, Input, Output
import plotly.express as px

app = dash.Dash(__name__)

# Example figures
fig1 = px.scatter(px.data.iris(), x="sepal_width", y="sepal_length")
fig2 = px.histogram(px.data.iris(), x="sepal_width")

app.layout = html.Div([
    dcc.Dropdown(
        id="figure-dropdown",
        options=[
            {"label": "Scatter Plot", "value": "scatter"},
            {"label": "Histogram", "value": "hist"}
        ],
        value=["scatter"],       # default selection
        multi=True               # allow multiple selections
    ),
    
    html.Div([
        dcc.Graph(id="scatter-graph", figure=fig1, style={"display": "block"}),
        dcc.Graph(id="hist-graph", figure=fig2, style={"display": "none"})
    ])
])

@app.callback(
    Output("scatter-graph", "style"),
    Output("hist-graph", "style"),
    Input("figure-dropdown", "value")
)
def toggle_graphs(selected):
    scatter_style = {"display": "block"} if "scatter" in selected else {"display": "none"}
    hist_style    = {"display": "block"} if "hist" in selected else {"display": "none"}
    return scatter_style, hist_style

if __name__ == "__main__":
    app.run(debug=True)
