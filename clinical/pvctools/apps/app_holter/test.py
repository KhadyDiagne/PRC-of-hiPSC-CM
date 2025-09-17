from dash import Dash, html, dcc, Input, Output, State, MATCH, ALL, ctx
import dash_bootstrap_components as dbc
import uuid

app = Dash(__name__)

app.layout = html.Div([
    html.Button("Add Graph", id="add-graph-btn", n_clicks=0),
    html.Div(id="plots-container"),
])

# Step 1: Add a graph dynamically
@app.callback(
    Output("plots-container", "children"),
    Input("add-graph-btn", "n_clicks"),
    State("plots-container", "children"),
)
def add_graph(n_clicks, children):
    if n_clicks is None:
        return children

    new_id = str(uuid.uuid4())  # or a more readable index

    new_graph = dcc.Graph(
        id={"type": "dynamic-graph", "index": new_id},
        figure={
            "data": [{"x": [1, 2, 3], "y": [1, 4, 9]}],
            "layout": {"title": f"Graph {n_clicks}"}
        }
    )
    return children + [new_graph]


@app.callback(
    Output("plots-container", "children"),
    Input("add-graph-btn", "n_clicks"),
    State("plots-container", "children"),
)
def add_graph(n_clicks, children):
    if children is None:
        children = []

    new_id = str(uuid.uuid4())

    new_graph = dcc.Graph(
        id={"type": "dynamic-graph", "index": new_id},
        figure={
            "data": [{"x": [1, 2, 3], "y": [1, 4, 9]}],
            "layout": {"title": f"Graph {n_clicks}"}
        }
    )
    return children + [new_graph]


if __name__ == '__main__':
    app.run(debug=True)
