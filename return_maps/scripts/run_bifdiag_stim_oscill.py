#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jul 16 13:37:11 2025

@author: khady
"""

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
from functions import run_forced_oscill
#%% Bifurcation Diagram: vary tau
(A, pr, B, S) = (60, 0.71, 50, 0.8)  #PRCA-C5
# (A, pr, B, S) = (40, 0.57, 10, 0.93) #PRCB-F1
# (A, pr, B, S) = (120, 0.57, 73, 0.8) #PRCC-01_02
# (A, pr, B, S) = (20, 0.42, 10, 0.93) #PRCD-03_01
# (A, pr, B, S) = (25, 0.40, 10, 0.95) #PRCE-03_02
# (A, pr, B, S) = (30, 0.38, 20, 0.95) #PRCF-03_02

taus = np.arange(0, 1.8, 0.0001) #np.linspace(0, 2.5, 1000)#parametric space

t = 5000
t_trans = 500
Nphis = 100 #number of phis to save

var_gauss = 0 

phi_0 = 0.572

phi_dict_f = {}
rotations_f = np.zeros((len(taus)))

phis = np.zeros((len(taus)*Nphis, 2))
rs = []
for i in range(len(taus)):
    rs.extend([taus[i] for n in range(Nphis)])
phis[:,0] = rs


for i in range(len(taus)): #forward    
    tau = taus[i] 
    phi_list, rotation = run_forced_oscill(phi_0, t, t_trans, tau, A, pr, B, S, var_gauss)
      
    if i%100 == 0: print(i)
    # phi_0 = phi_list[-1] #allows to see bistability!
    
    count=0
    for mm in phi_list[-Nphis:]:
        phis[i*Nphis+count,1] = mm
        count+=1      
    rotations_f[i] = rotation 

#%% save the db dictionnary

bifdiag = {'phis': phis,
            'taus' : taus}
# save dictionary to db.pkl file
with open('bifdiag_071625.pkl', 'wb') as fp:
    pickle.dump(bifdiag, fp)
    print('dictionary saved successfully to file')

# # # Read dictionary pkl file *in DATA folder*
# # with open('062024_phi_dict_f.pkl', 'rb') as fp:
# #     phi_dict_f = pickle.load(fp)       
    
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

letter_size = 25
letter_x = -0.07
letter_y = 1
font_size_ticks = 20
font_size_axes = 25
font_family = 'Arial'
#%

n_phi = 100 #number of phi to plot
dtau = taus[1]-taus[0]
for j in range(0, int(1.8*(1/dtau)), 1 ):    
    slice_start = (j + 1) * Nphis - n_phi
    slice_end = (j + 1) * Nphis
    fig.add_trace(
        go.Scattergl( 
            x=phis[slice_start:slice_end, 0], 
            y=phis[slice_start:slice_end, 1], 
            mode="markers",
            marker=dict(size=1, color='black', opacity=0.1,),
    showlegend=False,
    ),
    row=1, col=1
    )
        
fig.update_xaxes(title_text='Ratio of stimulus to oscillator cycle length (\u03C4)', 
                 tickvals=[round(x, 1) for x in list(np.arange(0, 2.0, 0.2))],
                 row=1, col=1, 
                 range=[0,1.8],
                 showline = True,
                 linecolor='black')
fig.update_yaxes(title_text='Phase', row=1, col=1, 
                  range=[0, 1],
                  showline = True,
                  linecolor='black')


print('done bif diag')

#% Overall Layout

# Customize layout
fig.update_layout(width=900,
                  height=500,
                    template="simple_white",
                   # plot_bgcolor='white', 
                  # paper_bgcolor='white',
                  font=dict(family=font_family, size=font_size_ticks),
                   margin=dict(l=10, r=20, t=30, b=10),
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


# Formatting

# Show the figure
fig.show()

# fig.write_image('temp.png',scale=4)

