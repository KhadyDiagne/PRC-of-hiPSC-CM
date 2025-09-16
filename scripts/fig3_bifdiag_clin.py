#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jul 27 15:11:11 2025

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


#%% Load Data
path = './fig3_data/'
with open(path+'bifdiag_parasystole.pkl', 'rb') as f:
    dict_bifdiag = pickle.load(f)
bifurcation_x, bifurcation_y = dict_bifdiag['tau'], dict_bifdiag['phi']

#%% Init Figure
nrow = 1
ncol = 1
fig = make_subplots(
    rows=nrow, cols=ncol,  # Define a 3x3 grid
    # specs=[
    #     [{'colspan':3},   None, None   ],  # 1st row
    #     [{},            {}, {}   ],  # 2nd row
    #     [{},            {}, {}   ],  # 3nd row
        
    # ],
    # row_heights=[2, 1,1],
    vertical_spacing=0.05, 
)
dpi = 100
mm_to_pixel = dpi/25.4 # 300 dpi, 25.4mm in an inch

# # Science width of 3 cols fig : 184mm

# # Get width of single panel in pixels
fig_width = 184*mm_to_pixel # width in mm
fig_height = fig_width*0.4

size_patterns = 14
font_size_ticks = 14
font_size_axes = 14
typeface = 'Helvetica'
clin_linewidth = 1
bif_size = 1
bif_marker = 'circle'

#%%
  #----------BifDiag----------#

fig.add_trace(
    go.Scattergl( 
        x=bifurcation_x, 
        y=bifurcation_y, 
        mode="markers",
        marker=dict(size=bif_size, 
                    color='black', 
                    opacity=0.1, 
                    symbol=bif_marker),
showlegend=False,
),
row=1, col=1
)

#----------Clinical ranges----------#
# Add vertical lines for tau values where run simulations
te = 2.0
ts_vertical_lines = [0.67, 0.75, 0.793, 0.87, 1.04]
tau_vertical_lines = [ts/te for ts in ts_vertical_lines]
for tau in tau_vertical_lines:
    fig.add_vline(x=tau, 
                  line=dict(color="blue", 
                            width=clin_linewidth, 
                            dash="dash",
                            ),
                  layer='above',
                #   y0=0.8,
                  )
fig.update_xaxes(title_text='Ratio of sinus to ectopic cycle length (𝜏)', 
                 tickvals=[round(x, 2) for x in list(np.arange(0, 2.0, 0.05))],
                 row=1, col=1, 
                 range=[0.6/2, 1.12/2],
                 showline = True,
                 linecolor='black')
fig.update_yaxes(title_text='\u03D5<sub>i</sub>', row=1, col=1, 
                  range=[0, 1],
                  showline = True,
                  linecolor='black')
print('done bif diag')
#%% Overall Layout
fig.update_layout(width=fig_width,
                  height=fig_height,
                  template="simple_white",
                  font=dict(family=typeface, size=font_size_ticks),
                  margin=dict(l=10, r=10, t=10, b=10),
                  showlegend=False,
                  )
fig.update_xaxes(
    title_standoff=0,
    title_font=dict(size=font_size_axes),
    )
fig.update_yaxes(
title_standoff=0,
title_font=dict(size=font_size_axes),
)
# Show the figure
fig.show()
fig.write_image('temp.png',scale=2)
print('Figure Saved!')