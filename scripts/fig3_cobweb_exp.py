#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Jul 14 11:36:25 2025

@author: khady
"""

import numpy as np
import pandas as pd
import os
import pickle
import plotly.graph_objects as go
import plotly.express as px
cols = px.colors.qualitative.Plotly
from plotly.subplots import make_subplots
from functions import (run_forced_oscill, poincare,plot_exp_v_th_prc, th_prc, get_phis)


#%% Load Data
path = './fig3_data/'
with open(path+'exp_data.pkl', 'rb') as f:
    data_dict = pickle.load(f)


#%% Th vs Exp PRC

#%% Init Fig
# Define the figure with a grid layout
nrow = 1
ncol = 5
fig = make_subplots(
    rows=nrow, cols=ncol,  # Define a nrow x ncol grid
    shared_yaxes=True,
    # vertical_spacing=0.001, 
    # row_heights=[2,1],
    horizontal_spacing=0.02  
    # subplot_titles=['A) Experimental Setup', 'B) Traces at entrainment',
                    # None, 'C)', None, None, None, None, None],  # Titles for panels
)
# # Pixels to mm
dpi = 100
mm_to_pixel = dpi/25.4 # 300 dpi, 25.4mm in an inch

# # Science width of 3 cols fig : 184mm

# # Get width of single panel in pixels
fig_width = 184*mm_to_pixel # width in mm
fig_height = fig_width*0.25

size_patterns = 14
font_size_ticks = 14
font_size_axes = 14
typeface = 'Helvetica'

#%%

j = 1 #phi_{i} vs phi_{i+j}
exp_size = 5
exp_marker = 'circle-x-open'
n_phi_sim = 30 #number of sim iterates to plot (starting at the the end)

taus = [0.38, 0.53, 0.66, '1.2', '1.74']
(A, pr, B, S) = (60, 0.71, 50, 0.8)  #PRCA-C5

t = 5000
t_trans = 4000
phi_0 = 0.572

# tau = 0.43


row = 1 
col = 0
for tau_exp in taus:
    col+=1
    exp_phis = data_dict[tau_exp]['phi']
    title = f'𝜏 = {tau_exp}'
    if len(exp_phis)<50:
        n_phi_exp = round(len(exp_phis)*0.5)
    else:  n_phi_exp = 30
    # Run sim
    tau = float(tau_exp)
    phi_list, rotation = run_forced_oscill(phi_0, t, t_trans, tau, A, pr, B, S, var_gauss=0)
    sim_phis = phi_list[t_trans:]
    df_th = th_prc(1000, A, pr, B, S)
    df_th['Pcare'] = ((1-df_th['T'])+df_th['phi']+tau)%1
    # Black dashed identity line (x=y)
    fig.add_trace(go.Scatter(
        x=np.linspace(0, 1, 100),
        y=np.linspace(0, 1, 100),
        mode='lines',
        line=dict(color='black',  dash='dash', width = 0.5),
        name='identity'
    ), row = row, col = col)
    #full th poincaré
    fig.add_trace(go.Scatter(
        x=df_th['phi'],
        y=df_th['Pcare'],
        mode='markers',
        marker=dict(size=1, color=cols[1]),
        name='df_th'
    ), row = row, col = col)
    #exp points
    phis = np.asarray(exp_phis)
    t1 = len(phis) - n_phi_exp
    t2 = len(phis) - 1
    fig.add_trace(go.Scatter(
        x=phis[t1:t2],
        y=phis[t1+1:t2+1],
        mode='markers',
        marker=dict(size=exp_size, color=cols[0], symbol=exp_marker, opacity = 1),
        showlegend=False
    ), row = row, col = col)
    # Horizontal and vertical lines between sim_phis    
    phis = np.asarray(sim_phis)
    t1 = len(phis) - n_phi_sim
    t2 = len(phis) - 1
    for i in range(t1, t2):
        # Horizontal line from phi[i] to phi[i+1]
        fig.add_trace(go.Scatter(
            x=[min(phis[i], phis[i+1]), max(phis[i], phis[i+1])],
            y=[phis[i+1], phis[i+1]],
            mode='lines',
            line=dict(color='black', width=0.7),
            showlegend=False
        ), row = row, col = col)
    
        # Vertical line from phi[i-1] to phi[i]
        fig.add_trace(go.Scatter(
            x=[phis[i-1], phis[i-1]],
            y=[min(phis[i], phis[i-1]), max(phis[i], phis[i-1])],
            mode='lines',
            line=dict(color='black', width=0.7),
            showlegend=False
        ), row = row, col = col)
    
    if col != 1:
        #add title
        fig.add_annotation(
            text=title,  # Title text
            xref="x domain",  # Reference to the subplot's x-axis
            yref="y domain",  # Reference to the subplot's y-axis
            x = 0.5,  # Centered horizontally in the subplot
            y=1.18,  # Position above the subplot
            showarrow=False,
            font=dict(size=size_patterns, color="black"),
            row = row, col = col
             # Specify the subpanel
            )
    fig.update_xaxes(title_text='\u03D5<sub>i</sub>', 
                      range=[0, 1],
                      showline = True,
                      linecolor='black',
                      mirror=True,
                      # scaleanchor="y",
                      row=row, col=col)
    fig.update_yaxes(range=[0, 1],
                      showline = True,
                      linecolor='black',
                      mirror=True,
                      row=row, col=col)

fig.update_yaxes(title_text='\u03D5<sub>i+1</sub>',
                  range=[0, 1],
                  showline = True,
                  linecolor='black',
                  mirror=True,
                   # scaleanchor="x",
                  row=1, col=1, )
fig.add_annotation(
    text='Eq. 1: 𝜏 = 0.38',  # Title text
    xref="x domain",  # Reference to the subplot's x-axis
    yref="y domain",  # Reference to the subplot's y-axis
    x = 0,  # Centered horizontally in the subplot
    y=1.18,  # Position above the subplot
    showarrow=False,
    font=dict(size=size_patterns, color="black"),
    row=1, col=1, )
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