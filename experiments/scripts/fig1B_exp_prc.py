#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jun 25 15:04:38 2025

@author: Khady Diagne
"""
import numpy as np
import pandas as pd

import plotly.graph_objects as go
import plotly.express as px
cols = px.colors.qualitative.Plotly
from plotly.subplots import make_subplots

import plotly.io as pio
pio.renderers.default = "png"

from functions import prc  

#%% Load Data

trace = pd.read_csv('../data/trace_C5.csv', index_col = 0)

df_prc = pd.read_csv('../data/C5_prc.csv', index_col = 0)
df_prc['VN']= (df_prc['VN']+0.02) %1 #adjust for delay (need end PRC at (1.1))


#%% Th PRC

(A, pr, B, S) = (60, 0.71, 50, 0.8)
n = 1000
phi = np.linspace(0, 1, n)
T = np.zeros(n)

for i in range(n):
    T[i] = prc(phi[i], A, pr, B, S)
#%% Init Fig
# Define the figure with a grid layout
nrow = 10
ncol = 3
fig = make_subplots(
    rows=nrow, cols=ncol,  # Define a nrow x ncol grid
    specs=[
        [{}, {}, {}],   # row 1
        [{}, {}, {}],   # row 2
        [{}, {}, {}],   # row 3
        [{}, {}, {}],   # row 4
        [{}, {}, {}],   # row 5
        [{}, {}, {}],  # row 6 → start of spanning subplot at col=1
        [{"rowspan": 3}, {}, {}],            # row 7 → occupied by rowspan
        [None, {}, {}],            # row 8 → occupied by rowspan
        [None, {}, {}],   # row 9
        [{}, {}, {}],   # row10
    ],
    vertical_spacing=0.0, 
    column_widths= [2, 1, 1],
    # row_heights=[2,1],
    horizontal_spacing=0.1  
    # subplot_titles=['A) Experimental Setup', 'B) Traces at entrainment',
                    # None, 'C)', None, None, None, None, None],  # Titles for panels
)

# # Pixels to mm
dpi = 100
mm_to_pixel = dpi/25.4 # 300 dpi, 25.4mm in an inch

# # Science width of 3 cols fig : 184mm

# # Get width of single panel in pixels
fig_width = 184*mm_to_pixel # width in mm
fig_height = fig_width*0.9

size_patterns = 14
font_size_ticks = 14
font_size_axes = 14
marker_size = 4
typeface = 'Helvetica'

#%% Plot Data

#-----------------AP trace-----------------#
row, col = 6, 1
t1, t2 = 19.23, 21.49
fig.add_trace(go.Scatter(
    x=trace.index, 
    y=trace['CM'], 
    mode='lines', 
    name='CM sph', 
    showlegend=False,
    line=dict(color='black', width = 1)
), row=row, col=col) 


fig.update_xaxes(
    range=[t1, t2],    # X-axis range for this subplot
    visible = False,
    row=row, col=col       # Targeting the specific subplot (3,1)
)

y_min = round(min(trace.loc[t1:t2, 'CM']), 2)
y_max = round(max(trace.loc[t1:t2, 'CM']), 2)
fig.update_yaxes(
    range=[y_min, y_max],           # Y-axis range for this subplot
    visible=False,           # Hide y-axis labels and ticks
    row=row, col=col             # Targeting the specific subplot (3,1)
)


 #-----------------PRC Exp and Th-----------------#

row, col = 7, 1
 

# Scatter plot for 'Data'
fig.add_trace(go.Scatter(
    x=df_prc['VN'],
    y=df_prc['VN-NV'],
    mode='markers',
    marker=dict(size=marker_size, color='black', symbol = 'circle'),
    name='Experiments',
    legendgroup='tr',
    showlegend=True
), row=row, col=col)
# Scatter plot for 'Equation'
fig.add_trace(go.Scatter(
    x=phi,
    y=T,
    mode='markers',
    marker=dict(size=marker_size - 2, color='red'),
    name='Fitted Equation',
    legendgroup='tr',
    showlegend=True
), row=row, col=col)


# Set axis labels and limits for the subpanel 
fig.update_xaxes(
    title='Phase of Stimulus',
    title_font=dict(size=font_size_axes),
    title_standoff = 0,
    range=[0, 1],
    showgrid=False, 
    showline = True,
    linecolor='black',
    row=row, col=col 
)

fig.update_yaxes(
    title='Normalized Cycle Length', 
    title_font=dict(size=font_size_axes),
    title_standoff = 0,
    range=[0.74, 1.35], 
    showgrid=False, 
    showline = True,
    linecolor='black',
    row=row, col=col 
    
)


#%% Fig Layout
row1 = [0.8, 1.0]
row2 = [0.0, 0.8]
fig.update_layout(
    yaxis=dict(domain=row1),  # Row 1
    yaxis2=dict(domain=row2),  # Row 2 

    )
fig.update_layout(width=fig_width,
                  height=fig_height,
                  template="simple_white",
                 # plot_bgcolor='white', 
                # paper_bgcolor='white'
                   font=dict(family=typeface, size=font_size_ticks),
                  margin=dict(l=10, r=10, t=30, b=10),
                  showlegend=False,
        
                      )



fig.write_image('../figures/fig1B_prc.png',scale=4)
# Show the figure
fig.show()
