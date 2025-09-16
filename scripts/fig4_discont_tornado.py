#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul  4 19:07:03 2025

@author: khady
"""

import os
import numpy as np
import pandas as pd
import pickle
from natsort import natsorted
from plotly.colors import sample_colorscale
from plotly.subplots import make_subplots
import plotly.io as pio
pio.renderers.default = "png"
import plotly.graph_objects as go
import plotly.express as px
cols = px.colors.qualitative.Plotly
cols_prism = px.colors.qualitative.Prism

#%% Load Data

# data_dict = {}
# path = '../currents_0625/'
# for filename in os.listdir(path):
#     if filename.endswith('.csv') and 'dict_prc_I' in filename:
#         # make key name from filename
#         key = filename[10:-4]
       
#         # Load CSV into DataFrame
#         df = pd.read_csv(path+filename)
#         data_dict[f'{key}'] = df
# with open('prc_data_dict.pkl', 'wb') as f:
#     pickle.dump(data_dict, f)

with open('prc_data_dict.pkl', 'rb') as f:
    data_dict = pickle.load(f)      
        
#%% Get discont phase phi_r for each prc

df_discont = pd.DataFrame(index=[round(k, 2) for k in np.arange(0.4, 1.45, 0.05)], 
                          columns = np.unique([k[:-4] for k in data_dict.keys() if '999' in k]))

            
for substring in df_discont.columns:
    # Create new dictionary with keys that satisfy the condition
    filt_dict = {k: v for k, v in data_dict.items() if (substring in k) and ('999' not in k)}
    ss = data_dict[substring+'_999']
    
    for key in filt_dict.keys():
        df_prc = filt_dict[key]
        magn = float(key[-4:])
        iCL = ss.loc[ (ss['Current'] - magn ).abs().idxmin(), 'CL']
        if np.isnan(iCL): 
            continue
        else: 
            df_prc_norm = df_prc/iCL   
            df_prc_norm =  df_prc_norm.sort_values(by='phi')
        
            # Compute the percent change in T relative to the previous row
            df_prc_norm['T_prev'] = df_prc_norm['T'].shift(1)
            df_prc_norm['drop_ratio'] = (df_prc_norm['T_prev'] - df_prc_norm['T']) / df_prc_norm['T_prev']
            
            # Find the first phi where the T value dropped more than x%
            phi_discont = df_prc_norm[df_prc_norm['drop_ratio'] > 0.03]['phi']

            if len(phi_discont)>0:
                # print(f'{key}: {round(phi_discont, 3)}')
                ind = next(i for i, val in enumerate(phi_discont) if val > 0.38)
                df_discont.loc[magn, key[:-5]] = phi_discont.iloc[ind]
            else:
                df_discont.loc[magn, key[:-5]] = 1 #no discont/entrain!
df_discont.loc[0.7, 'CaL'] = 0.451197  
df_discont.rename(columns={'NaF': 'Na'}, inplace=True)     
df_discont.rename(columns={'NaCa': 'NCX'}, inplace=True)      
#%% Plot all PRCs:
# colorscale_name  ='Viridis'
# for substring in df_discont.columns:
#     # if substring == 'K1':
#         filt_dict = {k: v for k, v in data_dict.items() if (substring in k) and ('999' not in k)}
#         ss = data_dict[substring+'_999']
        
#         fig = make_subplots()
        
#         keys = list(filt_dict.keys())
#         n_keys = len(keys)
#         # Normalize values between 0 and 1 to sample colors
#         color_vals = [i / (n_keys - 1) if n_keys > 1 else 0.5 for i in range(n_keys)]
#         colors = sample_colorscale(colorscale_name, color_vals)
#         for i,key in enumerate(natsorted(filt_dict.keys())):
#             # if '0.85' not in key: 
#             cc = colors[i]
#             # else: cc = 'red'
#             df_prc = filt_dict[key]
#             magn = float(key[-4:])
#             iCL = ss.loc[ (ss['Current'] - magn ).abs().idxmin(), 'CL']
#             fig.add_trace(
#                 go.Scatter(x=df_prc['phi']/iCL, 
#                             y=df_prc['T']/iCL, 
#                             mode='markers', 
#                             name=magn, 
#                             marker=dict( size=5, 
#                                         symbol = 'circle', 
#                                         color=cc),
#                             showlegend=True),
#                 )
#         fig.update_layout(title=substring)
#         fig.show()

#%% Tornado
df_tornado = {}
for col in df_discont.columns:
    df_tornado[col] = {}
    df_tornado[col]['low'] = (df_discont[col][0.7] - df_discont[col][1.0]) 
    df_tornado[col]['high'] = (df_discont[col][1.3] - df_discont[col][1.0])
   
        
#make into df
df = pd.DataFrame.from_dict(df_tornado, orient='index')
df.reset_index(inplace=True)
df.rename(columns={"index": "Current"}, inplace=True)        
        
# Sort by max absolute effect
df["max_abs_change"] = df[["low", "high"]].abs().max(axis=1)
df = df.sort_values("max_abs_change", ascending=False).reset_index(drop=True)
df.set_index('Current', inplace=True)



#%% Figure settings
nrow = 1
ncol = 2
fig = make_subplots(
    rows=nrow, cols=ncol,  # Define a (rows x cols)grid
    # specs=[
    #     [{"rowspan": 4},    {}],  # 1st row
    #     [None,              {}],  # 2nd row
    #     [None,              {}],  # 3rd row
    #     [None,              {}],  # 4th row
    # ],
    column_widths=[2.2, 1],
    # vertical_spacing=0.05,  
    horizontal_spacing=0.09
    # subplot_titles=['A) Experimental Setup', 'B) Traces at entrainment',
                    # None, 'C)', None, None, None, None, None],  # Titles for panels
)

# # Pixels to mm
dpi = 100
mm_to_pixel = dpi/25.4 # 300 dpi, 25.4mm in an inch

# # PRL width of single col fig : 86mm

# # Get width of single panel in pixels
fig_width = 184*mm_to_pixel # width in mm
fig_height = fig_width*0.4

size_patterns = 14
font_size_ticks = 14
font_size_axes = 14
marker_size = 5
typeface = 'Helvetica'
linewidth = 2



#%%

row, col = 1, 1


# Plot each column as a line
plot_order = ['K1',     'CaL',  'Na' ,     'NCX',     'Kr',   'f', ]
# plot_labels = [r'$K_1$',     'CaL',  'NaF' ,     'NaCa',     'Kr',   'f', ]

plot_colors =[cols[0],  cols[2],    cols[1],    cols[3],    cols[4],    cols[5] ]
for i, c in enumerate(plot_order):
    fig.add_trace(go.Scatter(
        x =df_discont.index,
        y=df_discont[c],
        mode='lines+markers',
        line=dict(width=linewidth, color = plot_colors[i]),
        marker=dict(size=marker_size),
        name=c,
        showlegend=True,
        legendgroup=c,
        connectgaps=False  # ensures NaNs are not interpolated/connected
    ), row = row, col=col)
    
fig.update_xaxes(
    title=dict(text='Current Magnitude', font=dict(size=font_size_axes)),
    range = [0.4, 1.41], 
    tickvals=np.arange(0.4, 1.45, 0.2),
    # showticklabels = False, 
    title_standoff = 5,
    showgrid = False, 
    row=row, col=col
)
fig.update_yaxes(
    title=dict(text='\u03d5<sub>r</sub>', font=dict(size=font_size_axes)),
    range = [0.35, 1.0], 
    # autorange ='reversed',
    title_standoff = 10,
    showgrid = False, 
    row = row, col=col
)
# fig.add_hline(
#     y=0.61,
#     line=dict(color="black", 
#               dash="dash",
#               width = 3),
#     row=row, col=col 
# )

row, col = 1, 2

for i, c in enumerate(plot_order):
    fig.add_trace(go.Bar(
        x=[df.loc[c]["low"]],
        y=[c],
        orientation='h',
        showlegend = False,
        # name='-40% Conductance',
        marker_color=plot_colors[i],
        # marker_pattern = dict(
        #         shape="\\" ,  # options: "/", "\", "x", "-", "|", "+", ".", " "
        #         fillmode='overlay',  # or 'replace'
        #         size=stripe_size,
        #         fgcolor='black',  # foreground pattern color
        #         bgcolor=cols[i]  # optional background color
        #     ),
        opacity=0.6
    ), row = row, col=col)
    
    fig.add_trace(go.Bar(
        x=[df.loc[c]["high"]],
        y=[c],
        orientation='h',
        showlegend = False,
        # name='+40% Conductance',
        marker_color=plot_colors[i],
        # marker_pattern = dict(
        #         shape='/',  # options: "/", "\", "x", "-", "|", "+", ".", " "
        #         fillmode='overlay',  # or 'replace'
        #         size=stripe_size,
        #         fgcolor='black',  # foreground pattern color
        #         bgcolor=cols[i]  # optional background color
        #     ),
        opacity=1
    ), row = row, col=col)

fig.add_annotation(
    text='-30%',  # Title text
    xref="x domain",  # Reference to the subplot's x-axis
    yref="y domain",  # Reference to the subplot's y-axis
    x=1,  # Centered horizontally in the subplot
    y=0.1,  # Position above the subplot
    showarrow=False,
    font=dict(size=size_patterns-1, color="black"),
    opacity = 0.6,
    row=row, col = col # Specify the subpanel
    )
fig.add_annotation(
    text='+30%',  # Title text
    xref="x domain",  # Reference to the subplot's x-axis
    yref="y domain",  # Reference to the subplot's y-axis
    x=1,  # Centered horizontally in the subplot
    y=0,  # Position above the subplot
    showarrow=False,
    font=dict(size=size_patterns-1, color="black"),
    opacity = 1,
    row=row, col = col # Specify the subpanel
    )
fig.update_xaxes(
    title=dict(text="\u0394\u03d5<sub>r</sub>", font=dict(size=font_size_axes)),
    # showticklabels = False, 
    title_standoff = 0,
    row=row, col=col
)
fig.update_yaxes(
    title=dict(text='', font=dict(size=font_size_axes)),
    autorange ='reversed', 
    side='right',
    ticks = '',
    title_standoff = 0,
    showgrid = False, 
    showticklabels = False,
    row = row, col=col
)


#%% Overall fig

fig.update_layout(
    legend=dict(
        x=0.63,  # Moves legend horizontally (0 = left, 1 = right)
        y=0.02,  # Moves legend vertically (0 = bottom, 1 = top)
        bgcolor="rgba(255,255,255,0)",  # transparent background
        bordercolor="black",  # Black border
        borderwidth=0,  # Border thickness
        orientation='v',  # 'h' for horizontal orientation, 'v' for vertical
        itemwidth=30,  # Adjust the item width for two columns
        tracegroupgap=17,
        font=dict(
            size=font_size_axes  # Change this value to your desired font size
        )
    )
)
fig.update_layout(width=fig_width,
                  height=fig_height,
                  template="simple_white",
                  barmode='overlay',
                 # plot_bgcolor='white', 
                # paper_bgcolor='white'
                  font=dict(family=typeface, size=font_size_ticks),
                  margin=dict(l=20, r=0, t=10, b=10),
                  showlegend=True,
                  
                  # yaxis=dict(autorange=True)
        
                      )
fig.write_image('temp.png', scale = 3)
fig.show()

