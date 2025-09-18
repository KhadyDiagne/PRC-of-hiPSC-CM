#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Jul 17 19:14:16 2025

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

from functions import (parasystole_cl, ps_dotplot, phase_to_time, 
                       run_forced_oscill, get_period, process_exp)
# Add the directory where the script is located
script_path = '/Users/khady/Documents/SCHOOL/PYTHON/ENTCHEVA - GWU/SCRIPTS '
sys.path.append(script_path)
from gwu_functions import (format_GWU, rois_CL,)   

#%% Load Data

# path = '/Users/khady/Documents/SCHOOL/PhD/LABS/ENTCHEVA/MP/100124/pair 1/'


 #period finding sensitivity
# per = get_period(phi_list, t_trans=4000,s=10**(-10))
# print(f'the period is {per}')
#%% Init Fig
# Define the figure with a grid layout

nrow = 5
ncol = 3
fig = make_subplots(
    rows=nrow, cols=ncol,  # Define a nrow x ncol grid
    shared_yaxes=True,
    # shared_xaxes=True,
    vertical_spacing=0.06, 
    column_widths= [2, 1, 1],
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

#%% Select Plotting Params
t_plot =32

list_params = [
    {'file': 'C5_entrain_10ms_2.txt', 'tau_exp': 0.38,
     'title':  '𝜏 = 0.38',
          'N:M': '(5:2)',
          # 'xlim_exp': [505, 505+t_plot], 
          'xlim_exp': [750, 750+t_plot], 
          'ylim_tr': [-0.8, 1.1],
          'ylim_dot': [0,2.5],
          'xlim_sim': [244, 244 + t_plot],
          
          },
    {'file': 'C5_entrain_10ms_2.txt', 'tau_exp': 0.53,
     'title': '𝜏 = 0.53',
          'N:M': '(2:1)',
          # 'xlim_exp': [505, 505+t_plot], 
          'xlim_exp': [510.4, 510.4+t_plot], 
          'ylim_tr': [-0.8, 2.9],
          'ylim_dot': [0, 2.5],
          'xlim_sim': [245.5, 245.5 + t_plot],
          
          },
    {'file': 'C5_entrain_10ms_2.txt', 'tau_exp': 0.66,
     'title': '𝜏 = 0.66',
          'N:M': '(3:2)',
          # 'xlim_exp': [505, 505+t_plot], 
          'xlim_exp': [390.2, 390.2+t_plot], 
          'ylim_tr': [-0.8, 2.9],
          'ylim_dot': [0, 2.5],
          'xlim_sim': [245.8, 245.8 + t_plot],
          
          },
    {'file': 'C5_ps_R_1.12.txt', 'tau_exp': 1.2,
     'title': '𝜏 = 1.20',
          'N:M': '(aperiodic)',
            'xlim_exp': [396.4, 396.4+t_plot],
          # 'xlim_exp': [390, 390+t_plot], 
          'ylim_tr': [-0.5, 2.5],
          'ylim_dot': [0, 2.5],
          'xlim_sim': [270.6, 270.6 + t_plot],
          
          },
    {'file': 'C5_ps_R_1.7.txt', 'tau_exp': 1.74,
     'title': '𝜏 = 1.74',
          'N:M': '(8:14)',
            'xlim_exp': [330, 330 + t_plot], 
            # 'xlim_exp': [454, 454 + t_plot], 
          'ylim_tr' : [-0.2, 3],
          'ylim_dot': [0, 2.5],
          'xlim_sim': [228, 228 + t_plot],
          
          }
    ]

# params = {'title': '\u03C4 = 2.42',
#           'xlim_exp': [416.2, 416.2+t_plot], 
#           'ylim_tr': [-0.5, 2.5],
#           'ylim_dot': [0, 2.5],
#           'xlim_sim': [244, 244 + t_plot],
          
#           }

# params = {'title': '\u03C4 = 0.38',
#           'xlim_exp': [743, 742+t_plot], 
#           'ylim_tr': [-0.8, 2.9],
#           'ylim_dot': [0, 2.5],
#           'xlim_sim': [244, 244 + t_plot],
          
#           }

# params = {'title': '\u03C4 = 0.29',
#           'xlim_exp': [803, 803+t_plot], 
#           'ylim_tr': [-0.8, 2.9],
#           'ylim_dot': [0, 2.5],
#           'xlim_sim': [244, 244 + t_plot],
          
#           }

# params = {'title': '\u03C4 = 0.84',
#           'xlim_exp': [268, 268+t_plot], 
#           'ylim_tr': [-0.5, 2.9],
#           'ylim_dot': [0, 2.5],
#           'xlim_sim': [245.5, 245.5 + t_plot],
          
#           }

#%%
path = '/Users/khady/Documents/SCHOOL/PYTHON/ENTCHEVA - GWU/DATA/2023-08-29/DATA/'
nn_max = 2.5
for idx, params in enumerate(list_params):
    file = params['file']
    tau_exp = params['tau_exp']
    #load Data
    df, df_CL, df_tCL = process_exp(path, file)
    pm1 = np.mean(df_CL['smooth CM'][df_CL['smooth CM origin'] == 1][df_CL['smooth CM']<=nn_max])
    # pm1 = 2.4
    df_ps = parasystole_cl(df_tCL, delta = 0)
    df_ps = df_ps.iloc[1:].reset_index(drop=True)
    df_ps['color'] = [color_map[k] for k in df_ps['Type']]
    
    #% Run Sim
    tau = tau_exp
    te = pm1
    # tau = 0.54
    # te = 2.4
    phi_list, rotation = run_forced_oscill(phi_0 = 0.572, t = 5000, t_trans = 4000, 
                                           tau = tau, A = 60, pr = 0.71, B = 50, S = 0.80, var_gauss=0)

    df_beats, frac_V = phase_to_time(phi_list[4000:], tau, te)
    df_beats['color'] = [color_map[k] for k in df_beats['Type']]
        #------------Exp Dot Plot------------#
    row, col = idx+1, 2 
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
                     showticklabels=True,
                     tickvals=np.arange(ylim_dot[0], ylim_dot[1], 1 ),
                     row=row, col=col)
    tick_vals = np.arange(xlim_exp[0], xlim_exp[1] + 1, 10)  # actual data x
    tick_text = [str(int(v - xlim_exp[0])) for v in tick_vals]      # shifted labels
    fig.update_xaxes(range=xlim_exp, 
    #                    ticktext = tick_text,
                      tickvals = tick_vals,
                        showticklabels=False, 
    #                   ticks='outside',
    #                   # ticklen=5, 
                      row=row, col=col)  # Hide x-axis
    
    fig.add_annotation(
        text=params['title'],  # Title text
        xref="x domain",  # Reference to the subplot's x-axis
        yref="y domain",  # Reference to the subplot's y-axis
        x=0.5,  # Centered horizontally in the subplot
        y=1.2,  # Position above the subplot
        showarrow=False,
        font=dict(size=size_patterns, color="black"),
        row=row, col = col # Specify the subpanel
        )
    
         #------------Sim Dot Plot------------#
    row, col = idx+1, 3
    xlim_sim = params['xlim_sim']
    
    
    fig.add_trace(go.Scatter(
        x=df_beats['Time (s)'],
        y=df_beats['CL (s)'],
        mode = 'markers',
        marker=dict(size=marker_size, color = df_beats['color']),
    ), row=row, col=col)
    
    fig.update_yaxes(range=ylim_dot, 
                      title_font=dict(size=font_size_axes), 
                      # title_text = 'Interval (s)', 
                      title_standoff=0,
                      tickvals=np.arange(ylim_dot[0], ylim_dot[1], 1 ),
                      row=row, col=col)
    
    tick_vals = np.arange(xlim_sim[0], xlim_sim[1] + 1, 10)  # actual data x
    tick_text = [str(int(v - xlim_sim[0])) for v in tick_vals]      # shifted labels
    fig.update_xaxes(range=xlim_sim, 
                      tickvals = tick_vals,
                      showticklabels=False,
                      # ticks='',   
                      row=row, col=col)  # Hide x-axis
    fig.add_annotation(
        text=params['title']+' '+params['N:M'],  # Title text
        xref="x domain",  # Reference to the subplot's x-axis
        yref="y domain",  # Reference to the subplot's y-axis
        x=0.5,  # Centered horizontally in the subplot
        y=1.2,  # Position above the subplot
        showarrow=False,
        font=dict(size=size_patterns, color="black"),
        row=row, col = col # Specify the subpanel
    )
tick_vals = np.arange(xlim_exp[0], xlim_exp[1] + 1, 10)  # actual data x
tick_text = [str(int(v - xlim_exp[0])) for v in tick_vals]      # shifted labels
fig.update_xaxes(range=xlim_exp, 
                  title_font=dict(size=font_size_axes),
                   title_text = 'Time (s)', 
                  ticktext = tick_text,
                  tickvals = tick_vals,
                 showticklabels=True,
                 title_standoff=0,
                 # ticks='',   
                 row=5) 

fig.update_yaxes(range=[-0.15, 2.5], 
                 title_font=dict(size=font_size_axes),
                 title_text = 'Interval (s)', 
                 title_standoff=2,
                 tickvals=np.arange(ylim_dot[0], ylim_dot[1], 1 ),
                 showticklabels=True,
                 col=1)

fig.add_annotation(
    text='hiPSC-CM spheroid',  # Title text
    xref="x domain",  # Reference to the subplot's x-axis
    yref="y domain",  # Reference to the subplot's y-axis
    x=0.5,  # Centered horizontally in the subplot
    y=1.45,  # Position above the subplot
    showarrow=False,
    font=dict(size=size_patterns+2, color="black"),
    row=1, col = 2 # Specify the subpanel
)

fig.add_annotation(
    text='Model Simulation',  # Title text
    xref="x domain",  # Reference to the subplot's x-axis
    yref="y domain",  # Reference to the subplot's y-axis
    x=0.5,  # Centered horizontally in the subplot
    y=1.45,  # Position above the subplot
    showarrow=False,
    font=dict(size=size_patterns+2, color="black"),
    row=1, col = 3 # Specify the subpanel
)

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
                  margin=dict(l=10, r=10, t=50, b=10),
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



























