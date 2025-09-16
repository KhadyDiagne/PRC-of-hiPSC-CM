#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jun 27 17:34:14 2025

@author: khady
"""
import os
import plotly.graph_objects as go
import plotly.colors as pc
import plotly.express as px
cols = px.colors.qualitative.Plotly
from plotly.subplots import make_subplots
import numpy as np
import pickle
import pandas as pd
import plotly.io as pio
pio.renderers.default = "png"
from functions import prc_2025, lin_prc  # replace with actual function name

#%% Load Data

    #default PRC  
trace = pd.read_csv('../trace_sim.csv', index_col = 0)
df_prc  = pd.read_csv('../sim_prc_default.csv')
iCL = 1.712

    #-- full traces
data_dict = {}
path = '../traces_full_062925/'
for filename in os.listdir(path):
    if filename.endswith('.csv') and 'dict_trace' in filename:
        # make key name from filename
        key = filename[15:-4]
       
        # Load CSV into DataFrame
        df = pd.read_csv(path+filename)
        data_dict [float(key)] = df
#     #delay PRC  
# trace = pd.read_csv('../trace_sim_delay.csv', index_col = 0)
# df_prc  = pd.read_csv('../sim_prc_delay.csv')
# iCL = 1.39

#%%
# (A, pr, B, S) = (10, 0.6, 120, 0.98)
(a, b, phi_c) = 0.034, 0.95, 0.6
n = 1000
phi = np.linspace(0, 1, n)
T = np.zeros(n)

for i in range(n):
    T[i] = lin_prc(phi[i], a, b, phi_c)
    
#%% Init Fig
# Define the figure with a grid layout
nrow = 2
ncol = 2
fig = make_subplots(
    rows=nrow, cols=ncol,  # Define a (rows x cols)grid
    # specs=[
    #     [{"rowspan": 4},    {}],  # 1st row
    #     [None,              {}],  # 2nd row
    #     [None,              {}],  # 3rd row
    #     [None,              {}],  # 4th row
    # ],
    column_widths=[1.5, 1],
    row_heights=[1, 2,],
    # vertical_spacing=0.05,  
    horizontal_spacing=0.03
    # subplot_titles=['A) Experimental Setup', 'B) Traces at entrainment',
                    # None, 'C)', None, None, None, None, None],  # Titles for panels
)

# # Pixels to mm
dpi = 100
mm_to_pixel = dpi/25.4 # 300 dpi, 25.4mm in an inch

# # PRL width of single col fig : 86mm

# # Get width of single panel in pixels
fig_width = 184*mm_to_pixel # width in mm
fig_height = fig_width*0.45

size_patterns = 14
font_size_ticks = 14
font_size_axes = 14
typeface = 'Helvetica'
marker_size = 4
linewidth_reset = 1
linewidth_nostim = 2

#%% Plot Data

#-----------------AP trace-----------------#
# row, col = 1, 1
# # t1, t2 = 24.25, 25.95 #default
# t1, t2 = 24.26, 25.65 #delay
# fig.add_trace(go.Scatter(
#     x=trace.index, 
#     y=trace['Vm'], 
#     mode='lines', 
#     name='CM sph', 
#     showlegend=False,
#     line=dict(color='black', width = 1)
# ), row=row, col=col) 


# fig.update_xaxes(
#     range=[t1, t2],    # X-axis range for this subplot
#     visible = False,
#     row=row, col=col       # Targeting the specific subplot (3,1)
# )

# y_min = round(min(trace.loc[t1:t2, 'Vm']), 2)-0.01
# y_max = round(max(trace.loc[t1:t2, 'Vm']), 2)
# fig.update_yaxes(
#     range=[y_min, y_max],           # Y-axis range for this subplot
#     visible=False,           # Hide y-axis labels and ticks
#     row=row, col=col             # Targeting the specific subplot (3,1)
# )

row, col = 1, 2

# Sort keys excluding '999'
sorted_keys = sorted([k for k in data_dict.keys() if k != '999' and (k>0.03) and (k<1.66)], key=lambda x: float(x))
# sorted_keys = 

# Prepare color scale: blue to red
skip = 3
n = len(sorted_keys[::skip])
# colors = [f'rgb({int(255*i/n)}, 0, {int(255*(n-i)/n)})' for i in range(n)]  # red to blue
colors = pc.sample_colorscale(pc.sequential.Bluered, [i/(n-1) for i in range(n)])


# Plot sorted keys
for i, key in enumerate(sorted_keys[::skip]):
    df = data_dict[key]
    fig.add_trace(
        go.Scatter(
            x=df['t'], 
            y=df['Vm'], 
            mode='lines', 
            # name=f'Key {key}', 
            line=dict(color=colors[i], width = linewidth_reset)),
        row=row, col=col
    )

# Plot '999' last, in black
df = data_dict[999]
fig.add_trace(
    go.Scatter(
    x=df['t'], 
    y=df['Vm'],
    mode='lines', 
    # name='Key 999', 
    line=dict(color='black', width=linewidth_nostim)),
    row=row, col=col
)


phi_min = 14.69 
phi_max = 16.45
ticks = np.arange(phi_min, phi_max, 0.5)
fig.update_xaxes(
    # title = 'Time (s)',
    range=[phi_min, phi_max],
    nticks=10,
    tickvals=ticks,
    ticktext=[f"{v - phi_min:.2f}" for v in ticks],
    showgrid=False,
    visible=False,
    row=row,
    col=col
)

# x_star = phi_min+1.14 #default
# y_star = -0.052

# # Add an asterisk marker
# fig.add_trace(
#     go.Scatter(
#         x=[x_star],
#         y=[y_star],
#         mode='text',
#         text=['<b>*</b>'],
#         textfont=dict(size=30, color='black'),
#         showlegend=False
#     ),
#     row=row, col=col
# )


y_min = -0.08 
y_max = 0.035
ticks = np.linspace(y_min, y_max, 5)
fig.update_yaxes(
    title="Voltage (V)",     # Y-axis title
    title_standoff = 0,
    range = [y_min, y_max],
    # showticklabels=False,  # Hide tick labels
    # tickvals=ticks,
    # ticktext=[f"{v - phi_min:.2f}" for v in ticks],
    nticks = 3,
    showgrid=False,        # Optional: hide gridlines too
    visible=False,          # Keep the axis line and title visible
    row=row, col=col
)


#-----------------PRC -----------------#

row, col = 2, 2


# Scatter plot for 'Data'
fig.add_trace(go.Scatter(
    x=df_prc['phi']/iCL,
    y=df_prc['T']/iCL,
    mode='markers',
    marker=dict(
        size=marker_size,
        symbol='circle',
        color=df_prc['phi'],           # color mapped from phi
        colorscale='Bluered',           # blue to red (reverse RdBu)
        # colorbar=dict(title='φ'),      # optional colorbar
        # showscale=True                 # show the scale on the plot
    ),
    # marker=dict(size=marker_size, color='black', symbol = 'circle'),
    name='Experiments',
    legendgroup='tr',
    showlegend=True
), row=row, col=col)

# Set axis labels and limits for the subpanel in row 5, column 1
fig.update_xaxes(
    title='Phase of Stimulus',
    title_font=dict(size=font_size_axes),
    title_standoff = 0,
    range=[0, 1],
    tickvals = np.arange(0, 1.1, 0.2 ),
    showgrid=False, 
    showline = True,
    linecolor='black',
    row=row, col=col 
)

fig.update_yaxes(
    title='Normalized Cycle Length', 
    title_font=dict(size=font_size_axes),
    title_standoff = 0,
    range=[0.55, 1.1], 
    showgrid=False, 
    showline = True,
    linecolor='black',
    row=row, col=col 
    
)
fig.add_vline(
    x=0.6,
    line=dict(color="black", 
              dash="dash",
              width = 2),
    row=row, col=col 
)

fig.add_annotation(
    x=0.55, y=0.5,  
    xref="x3 domain", 
    yref = "y3 domain",
    text='\u03D5<sub>r</sub>',
    showarrow=False,
    font=dict(color="black", 
              size = font_size_axes),
    align="center",
    row=row, col=col 
)


#%% Fig Layout
row1 = [0.8, 1.0]
row2 = [0.0, 0.8]
fig.update_layout(
    yaxis2=dict(domain=row1),  # Row 1
    yaxis4=dict(domain=row2),  # Row 2 

    )
fig.update_layout(width=fig_width,
                  height=fig_height,
                  template="simple_white",
                 # plot_bgcolor='white', 
                # paper_bgcolor='white'
                   font=dict(family=typeface, size=font_size_ticks),
                  margin=dict(l=10, r=10, t=10, b=10),
                  showlegend=False,
        
                      )



fig.write_image('temp.png',scale=8)
# Show the figure
fig.show()