#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue Jul 22 18:33:58 2025

@author: khady
"""

#%% Imports
import sys
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
cols = px.colors.qualitative.Plotly
from plotly.subplots import make_subplots
import numpy as np
import pickle
import plotly.io as pio
pio.renderers.default = "png"

from functions import (prc, parasystole_cl, ps_dotplot, phase_to_time, 
                       run_forced_oscill, get_period, get_phis, process_exp)


 #%% Load Exp
# path = '/Users/khady/Documents/SCHOOL/PYTHON/ENTCHEVA - GWU/DATA/2023-08-29/DATA/'
# # path = '/Users/khady/Documents/SCHOOL/PhD/LABS/ENTCHEVA/MP/100124/pair 1/'
# data_dict = {}

# file = 'C5_ps_R_1.7.txt'
# tau_exp = 1.74
# df_CL, df_tCL = process_exp(path, file)
# data_dict['1.74'] = get_phis(df_tCL, df_CL, te = 2.24).dropna().reset_index(drop=True)

# file = 'C5_ps_R_1.12.txt'
# tau_exp = 1.2
# df_CL, df_tCL = process_exp(path, file)
# data_dict['1.2'] = get_phis(df_tCL, df_CL, te = 2.14).dropna().reset_index(drop=True)

# file = 'C5_ps_R_2.33.txt'
# tau_exp = 2.42
# df_CL, df_tCL = process_exp(path, file)
# data_dict['2.42'] = get_phis(df_tCL, df_CL, te = 2.18).dropna().reset_index(drop=True)

# file = 'C5_entrain_10ms_2.txt'
# df_CL, df_tCL = process_exp(path, file)
# df_phis = get_phis(df_tCL, df_CL, te = 2.4).dropna().reset_index(drop=True)
# split = {}
# exp_taus = [0.28,  0.38,  0.43,  0.46,  0.49,  0.53,  0.59,  
#             0.66,  0.724, 0.83,  0.914,  1.05,  1.2 ,  1.45]    
# for tau in exp_taus:
#     df = df_phis[abs(df_phis['tau'] - tau) < 0.01].sort_values(by = ['Time (s)'])
#     # if len(df)>20: data_dict[tau] = df
#     data_dict[tau] = df
# #% Save data 
# with open('exp_data.pkl', 'wb') as f:
#     pickle.dump(data_dict, f)
#%% Load Data
path = './fig3_data/'
with open(path+'bifdiag_stim_oscill.pkl', 'rb') as f:
    dict_bifdiag = pickle.load(f)
with open(path+'exp_data.pkl', 'rb') as f:
    data_dict = pickle.load(f)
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
fig_height = fig_width*0.45
# letter_size = 20
# size_cl = 14

size_patterns = 14
font_size_ticks = 14
font_size_axes = 14
typeface = 'Helvetica'
exp_size = 4
exp_marker = 'circle-x-open'
bif_size = 1
bif_marker = 'circle'
#%%
  #----------BifDiag----------#
phis = dict_bifdiag['phis']
taus = dict_bifdiag['taus']
dtau = taus[1]-taus[0]
Nphis = 100 #number of saved phis in simulation 
n_phi = 100 #number of phi to plot
# Use NumPy for efficient slicing and color assignment

for j in range(0, int(1.8*(1/dtau)), 1 ):    
    slice_start = (j + 1) * Nphis - n_phi
    slice_end = (j + 1) * Nphis
    fig.add_trace(
        go.Scattergl( 
            x=phis[slice_start:slice_end, 0], 
            y=phis[slice_start:slice_end, 1], 
            mode="markers",
            marker=dict(size=bif_size, 
                        color='black', 
                        opacity=0.1, 
                        symbol=bif_marker),
    showlegend=False,
    ),
    row=1, col=1
    )
        
#----------Experimental data points----------# 
for tau,exp in data_dict.items():
    # if len(exp)<100: n_phi = 20
    # else: n_phi = 30
    n_phi = round(len(exp)*0.6)
    fig.add_trace(
        go.Scatter(
            x=[tau] * len(exp[-n_phi :]),
            y=exp['phi'].iloc[-n_phi :]+0.02,
            mode='markers',
            marker=dict(size=exp_size, 
                        color=cols[0], 
                        symbol=exp_marker, 
                        opacity = 0.6),
            showlegend=True
        ),
        row=1, col=1
    )

#----------Clinical range----------# 
fig.add_shape(
    type="rect",
    x0=0.6/2, x1=1.12/2,
    y0=0, y1=1,
    fillcolor="rgba(0,100,80,0.5)",
    line=dict(width=0),
)

fig.update_xaxes(title_text='Ratio of stimulus to oscillator cycle length (𝜏)', 
                 tickvals=[round(x, 1) for x in list(np.arange(0, 2.0, 0.2))],
                 row=1, col=1, 
                 range=[0.2,1.8],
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
    
    
    
    
    
    
    
    
    
    