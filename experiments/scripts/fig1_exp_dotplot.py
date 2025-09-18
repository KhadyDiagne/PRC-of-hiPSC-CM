#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 17 19:14:16 2025

@author: Khady Diagne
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

from functions import (parasystole_cl, ps_dotplot, phase_to_time, 
                       run_forced_oscill, get_period)
# Add the directory where the script is located
script_path = '/Users/khady/Documents/SCHOOL/PYTHON/ENTCHEVA - GWU/SCRIPTS '
sys.path.append(script_path)
from gwu_functions import (format_GWU, rois_CL,)   

#%% Load Data
path = '/Users/khady/Documents/SCHOOL/PYTHON/ENTCHEVA - GWU/DATA/2023-08-29/DATA/'
# path = '/Users/khady/Documents/SCHOOL/PhD/LABS/ENTCHEVA/MP/100124/pair 1/'

# file = 'C5_ps_R_1.12.txt'
# tau_exp = 1.2
file = 'C5_entrain_10ms_2.txt'
tau_exp = 0.66
handle = path + file
df_OG = pd.read_csv(handle, sep='\t', encoding='utf_16_le')

#% Preprocessing
HEK_ROI = df_OG.columns[-2]
CM_ROI = df_OG.columns[-1]
df = format_GWU(df_OG, HEK_ROI, CM_ROI)
# df = format_GWU_M(df_OG, HEK_ROI, CM_ROI, nroll=5)

print('Experiment length for {} is {} seconds'.format(file, df.index[-1]))

#% Get CLs
n_avg = 2
df_CL, df_tCL = rois_CL(df, thold = 1, r = 0.5, delay = 70, APD_pct = 0.8, n_avg = n_avg)
nn_max = 2.5
pm1 = np.mean(df_CL['smooth CM'][df_CL['smooth CM origin'] == 1][df_CL['smooth CM']<=nn_max])

if 'sp' in file: 
    print('Mean CL = {}, StDev CL = {}'.format(round(df_CL['smooth CM'].mean(), 3), round(df_CL['smooth CM'].std(), 3)))
    print('Mean APD = {}, StDev APD = {}'.format(round(df_CL['smooth CM APD'][df_CL['smooth CM APD']>0.1].mean(), 3), round(df_CL['smooth CM APD'][df_CL['smooth CM APD']>0.1].std(), 3)))

df_ps = parasystole_cl(df_tCL, delta = 0)
df_ps = df_ps.iloc[1:].reset_index(drop=True)
#%% Run Sim

tau = tau_exp
te = pm1
# tau = 0.54
# te = 2.4
phi_list, rotation = run_forced_oscill(phi_0 = 0.572, t = 5000, t_trans = 4000, 
                                       tau = tau, A = 60, pr = 0.71, B = 50, S = 0.80, var_gauss=0)

df_beats, frac_V = phase_to_time(phi_list[4000:], tau, te)
 #period finding sensitivity
per = get_period(phi_list, t_trans=4000,s=10**(-10))
print(f'the period is {per}')
#%% Init Fig
# Define the figure with a grid layout
nrow = 10
ncol = 3
fig = make_subplots(
    rows=nrow, cols=ncol,  # Define a nrow x ncol grid
    vertical_spacing=0.0, 
    column_widths= [2, 1, 1],
    row_heights=[1,1,1,1,1,1,1,1,1,1.2],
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

color_map = {
    'NN': cols[0],
    'NV': cols[1],
    'VN': cols[2],
    'VV': cols[3]
}

df_ps['color'] = [color_map[k] for k in df_ps['Type']]
df_beats['color'] = [color_map[k] for k in df_beats['Type']]
#%% Select Plotting Params
t_plot =7



params = {'title': '',
          'N:M': '',
          # 'xlim_exp': [505, 505+t_plot], 
          'xlim_exp': [390.5, 390.2+t_plot], 
          'ylim_tr': [-0.45, 2.6],
          'ylim_dot': [-0.15, 2.5],
          'xlim_sim': [245.8, 245.8 + t_plot],
          
          }

#%%

row, col = 9, 1 #Exp Trace

xlim_exp = params['xlim_exp']
ylim_tr = params['ylim_tr']

fig.add_trace(go.Scatter(
    x=df.index,
    y=df['CM sph'],
    mode='lines',
    line=dict(color='black', width=1),
    name="smooth CM",
    showlegend=False
), row=row, col=col)


x = np.asarray(df_tCL['HEK stim'][:])
x = x[~np.isnan(x)]
for xc in x:
    fig.add_trace(go.Scatter(
        x=[xc, xc],
        y=[ylim_tr[1]-0.15, ylim_tr[1]] ,
        mode='lines',
        line=dict(color='blue', width=4),
        showlegend=False
    ), row=row, col=col)


fig.update_yaxes(range=ylim_tr, 
                  visible=False, 
                  showgrid = True,
                  row=row, col=col)
tick_vals = np.arange(xlim_exp[0], xlim_exp[1] + 1, 1)  # actual data x
tick_text = [str(int(v - xlim_exp[0])) for v in tick_vals]      # shifted labels
fig.update_xaxes(range=xlim_exp, 
                  visible=True,
                  showgrid = True,
                  tickvals = tick_vals,
                 showticklabels=False,
                  row=row, col=col)  # Hide x-axis

    #------------Exp Dot Plot------------#
row, col = 10, 1 
xlim_exp = params['xlim_exp']
ylim_dot = params['ylim_dot']

fig.add_trace(go.Scatter(
    x=df_ps['Time (s)'],
    y=df_ps['CL (s)'],
    mode = 'markers',
    marker=dict(size=marker_size, color = df_ps['color']),
), row=row, col=col)

fig.update_yaxes(range=ylim_dot, 
                 title_font=dict(size=font_size_axes),
                 title_text = 'Interval (s)', 
                 title_standoff=2,
                 showgrid = True,
                 tickvals=np.arange(0,2.1, 1 ),
                 row=row, col=col)
tick_vals = np.arange(xlim_exp[0], xlim_exp[1] + 1, 1)  # actual data x
tick_text = [str(int(v - xlim_exp[0])) for v in tick_vals]      # shifted labels
fig.update_xaxes(range=xlim_exp, 
                  title_font=dict(size=font_size_axes),
                   title_text = 'Time (s)', 
                  ticktext = tick_text,
                  tickvals = tick_vals,
                 showticklabels=True,
                 title_standoff=0,
                 showgrid = True,
                 # ticks='',   
                 row=row, col=col)  # Hide x-axis


#%% Overall Layout

# row1 = [0.6, 0.98]
# row2 = [0.3, 0.58]
# row3 = [0.0, 0.28]
# fig.update_layout(
#     yaxis=dict(domain=row1),  # Row 1
#     yaxis2=dict(domain=row2),  # Row 2 
#     yaxis3=dict(domain=row3),  # Row 3

#     )
fig.update_layout(width=fig_width,
                  height=fig_height,
                  # width=650,
                  # height=800,
                  template="simple_white",
                 # plot_bgcolor='white', 
                # paper_bgcolor='white'
                  font=dict(family=typeface, size=font_size_ticks),
                  margin=dict(l=10, r=10, t=30, b=10),
                  showlegend=False,
        
                      )


fig.write_image('temp.png',scale=8)
# Show the figure
fig.show()


#%%
# # Import image with Pil to assert dpi and export - this assigns correct
# # dimensions in mm for fig1ure.
# from PIL import Image
# img = Image.open('temp.png')
# dpi=96*8 # (default dpi) * (scaling factor)
# img.save('fig1_PS21.png', dpi=(dpi,dpi))



























