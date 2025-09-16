#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jul 27 13:00:17 2025

@author: khady
"""
import sys
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from PIL import Image
import plotly.express as px
cols = px.colors.qualitative.Plotly
import numpy as np
import pickle
import pandas as pd
import plotly.io as pio
pio.renderers.default = 'png'
# Add the directory where the script is located
script_path = '/Users/khady/Documents/SCHOOL/PYTHON/GWU FIGS/PAPER/TMB/Archive'
sys.path.append(script_path)

# Now you can import like normal
from make_fig_parasystole_cobweb_standalone import (prc_piecewise_poly, 
                                                    make_cobweb_plot_modpara_delay)


#%% Init Fig
# Define the figure with a grid layout
nrow = 1
ncol = 5
fig = make_subplots(
    rows=nrow, cols=ncol,  # Define a nrow x ncol grid
    shared_yaxes=True,
    # specs=[
    #     [{}, {}, {}, {}, {}],  # 1st row
        
    # ],
    horizontal_spacing = 0.02, 
    # row_heights=[2,1],
    # horizontal_spacing=0.05  
    # subplot_titles=['A) Experimental Setup', 'B) Traces at entrainment',
                    # None, 'C)', None, None, None, None, None],  # Titles for panels
)
# # Pixels to mm
dpi = 100
mm_to_pixel = dpi/25.4 # 300 dpi, 25.4mm in an inch

# # Science width of 3 cols fig : 184mm

# # Get width of single panel in pixels
fig_width = 184*mm_to_pixel # width in mm
fig_height = fig_width*0.28

size_patterns = 14
font_size_ticks = 14
font_size_axes = 14
typeface = 'Helvetica'
#%% Plot data

# Parameteres for 287-AC5137
theta, te, tlag = 0.4, 2.00, 0.43
allow_interpolated=False

phi0 = 0.2  # initial condition of simulation
tmax_sim = 100  # number of sinus beats to simulate
tburn = 100
prc_function = prc_piecewise_poly
prc_params = None # could define S or phi_r here if not default from experiment
list_ts = [0.67, 0.75, 0.793, 0.87, 1.04]
tau_vertical_lines = [ts/te for ts in list_ts]
row = 1
col = 0
for idx_plot, ts in enumerate(list_ts[:]):
    col+=1
    title = f'𝜏 = {round(ts/te,2)}'
    fig = make_cobweb_plot_modpara_delay(fig, row, col, 
        ts=ts, te=te, theta=theta, tlag=tlag, phi0=phi0,
        tburn=tburn, tmax=tmax_sim, show_regions=True,
        show_periodicity=False,
        allow_interpolated=allow_interpolated,
        prc_fn=prc_piecewise_poly,
        prc_params=prc_params,
        font_size_annotations=font_size_axes-5,
    )
    
    if col != 1:
        fig.add_annotation(
             text=title,  # Title text
             xref="x domain",  # Reference to the subplot's x-axis
             yref="y domain",  # Reference to the subplot's y-axis
             x = 0.5,  # Centered horizontally in the subplot
             y=1.25,  # Position above the subplot
             showarrow=False,
             font=dict(size=size_patterns, color="black"),
             row = row, col = col
             )
fig.add_annotation(
    text='Eq. 2: 𝜏 = 0.34',  # Title text
    xref="x domain",  # Reference to the subplot's x-axis
    yref="y domain",  # Reference to the subplot's y-axis
    x = 0,  # Centered horizontally in the subplot
    y=1.25,  # Position above the subplot
    showarrow=False,
    font=dict(size=size_patterns, color="black"),
    row=1, col=1, )
fig.update_yaxes(title_text='\u03D5<sub>i+1</sub>',
                 title_standoff = 0, 
                  range=[0, 1],
                  tickvals=[round(x, 2) for x in list(np.arange(0, 1.1, 0.5))],
                  showline = True,
                  linecolor='black',
                  mirror=True,
                  row = 1, col = 1
)
fig.update_layout(
    title=None,
    template="simple_white",
    width=fig_width,
    height=fig_height,
    font=dict(family=typeface, size=font_size_ticks),
   margin=dict(l=10, r=10, t=33, b=10),
    showlegend=False,

)
fig.show()
fig.write_image(
    'temp.png',
    scale=2,
)

