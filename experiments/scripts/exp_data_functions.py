#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Sep 17 16:42:12 2025

@author: Khady Diagne
"""

import numpy as np
import pandas as pd
import statsmodels.api as sm
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
cols = px.colors.qualitative.Plotly

def ts_slope(df):
    df_slope = pd.Series(np.gradient(df), df.index, name='slope smooth CM')
    return df_slope

def format_GWU(df_OG, HEK_ROI, CM_ROI):
    df = df_OG[['Time [s]',HEK_ROI, CM_ROI] ].copy()
    df = df.rename(columns = {'Time [s]': 'Time (s)',
                         HEK_ROI: 'raw HEK', 
                         CM_ROI: 'raw CM'})
    df = df.set_index(['Time (s)'])
    
    #remove linear trends in the timeseries
    for col in df.columns:
        df[col] = sm.tsa.tsatools.detrend(df[col], order=1, axis = 1) #detrend linearly
    #remove stim signal from CM signal
    df['CM'] = df['raw CM'] - df['raw HEK'] 
    df['CM'] = df['CM'].rolling(5).sum() #smooth signal
    df = (df-df.mean())/df.std() #z-score normalization
    
    #filter out stimulus signal
    df['HEK stim'] = np.where(df['raw HEK']>2.5, 2, 0) 
    
    #for plots
    df['HEK stim plot'] = np.where(df['raw HEK']>2.5, 2.5, -1)
    df['CM sph'] = df['raw CM'].rolling(5).sum() #raw signal, just smoothed
    
    return df

def get_NN(df_CL, n_avg):
    
    nn = np.zeros(len(df_CL['CM origin']))
    start = False
    for i in range(len(df_CL['CM origin'])-1):    
        if df_CL['CM origin'][i] in [1, 2]:
            start = True
        if start:
            if df_CL['CM origin'][i] == 1:
                nn[i] = df_CL['CM'][i]
            elif df_CL['CM origin'][i] == 2 and df_CL['CM origin'][i+1] == 3:
                nn[i] = (df_CL['CM'][i]+df_CL['CM'][i+1])/2
                nn[i+1] = (df_CL['CM'][i]+df_CL['CM'][i+1])/2
            elif df_CL['CM origin'][i] == 4 and df_CL['CM origin'][i+1] == 3:
                nn[i] = (df_CL['CM'][i-2]+df_CL['CM'][i-1])/2
                nn[i+1] = (df_CL['CM'][i-2]+df_CL['CM'][i-1])/2
    
    df_CL['NN'] = nn
    nn_avg = np.zeros(len(nn))
    for i in range(n_avg, len(nn)-n_avg):
        nn_avg[i] = np.mean(nn[i-n_avg:i+n_avg][nn[i-n_avg:i+n_avg]>0])   
    # df['nn'] = nn
    df_CL['NN avg'] = nn_avg
    return 

def rois_CL(df, thold, r, delay, n_avg):
    
    df_CL = pd.DataFrame() #gives CLs
    df_tCL = pd.DataFrame() #gives timestamp of CLs
    
    for col in ['HEK stim', 'CM']:
        
        times_CL =[]    
        ind = df.index
        
        origin = []
        
        for i in range(50,len(df[col])):
            if (df[col][ind[i]] > thold) & (df[col][ind[i-1]] < thold): 
                x1 = df.index[i-1]
                y1 = df[col][ind[i-1]]
                x2 = df.index[i]
                y2 = df[col][ind[i]]
                y = thold
                x = x1 + ( (y-y1) * ( (x2-x1)/(y2-y1) ) )
                if len(times_CL) == 0: 
                    times_CL.append(x) #give timepoints where the thold is passed
                    if sum(df['HEK stim'][ind[i-delay]:ind[i]])>0: #look at up to delay frames ahead, if a stim was delivered.  
                        origin.append('V')
                    else: 
                        origin.append('N')
                
                    
                elif (len(times_CL) > 0) & (x > times_CL[-1] + r): 
                    times_CL.append(x) #give timepoints where the thold is passed
                    if sum(df['HEK stim'][ind[i-delay]:ind[i]])>0: #look at up to delay frames ahead, if a stim was delivered.
                        origin.append('V')
                    else: 
                        origin.append('N')
                    
                
        CL = []
        
        for i in range(1,len(times_CL)):
            CL.append( times_CL[i] - times_CL[i-1] ) #give cycle length of AP
            
        df_CL = pd.concat([df_CL, pd.DataFrame( {col : CL} )], axis = 1)
        df_tCL = pd.concat([df_tCL, pd.DataFrame( {col : times_CL} )], axis = 1)
        
       
        if len(origin)>0:
            og = np.zeros(len(origin)-1, dtype = int)
            for i in range(len(origin)-1):
                if (origin[i+1] == 'N' ) & (origin[i] == 'N'):
                    og[i] = 1 #NN
                if (origin[i+1] == 'V' ) & (origin[i] == 'N'):
                    og[i] = 2 #NV
                if (origin[i+1] == 'N' ) & (origin[i] == 'V'):
                    og[i] = 3 #VN
                if (origin[i+1] == 'V' ) & (origin[i] == 'V'):
                    og[i] = 4 #VV'
            df_CL.drop(0)
            df_CL = pd.concat([df_CL, pd.DataFrame( {col+' origin' : og} )], axis = 1)
    
    get_NN(df_CL, n_avg)
    
    return df_CL, df_tCL

def ibi_labels(df_tCL, delta):
    """
    Compute cycle lengths (CL) and type of interval between APs, 
    excluding APs that occur within 'delta' seconds of the previous AP.

    Parameters:
    - df_tCL: DataFrame with 'HEK stim' and 'smooth CM' columns.
    - delta: Minimum time (in seconds) between consecutive APs to consider both.

    Returns:
    - df_ps: DataFrame with columns ['cell', 'tCL', 'CL', 'type']
    """
    # Rename and melt to long format
    df_long = df_tCL[['HEK stim', 'CM']].copy()
    df_long = df_long.rename(columns={'HEK stim': 'N', 'CM': 'V'})
    df_melted = df_long.melt(value_vars=['N', 'V'], 
                             var_name='Origin', 
                             value_name='Time (s)').dropna()

    # Sort by time
    df_melted = df_melted.sort_values('Time (s)').reset_index(drop=True)

    # Filter out APs that occur within delta of the previous one
    filtered_rows = [df_melted.iloc[0]]
    last_tCL = df_melted.iloc[0]['Time (s)']
    for i in range(1, len(df_melted)):
        current_row = df_melted.iloc[i]
        if current_row['Time (s)'] - last_tCL >= delta:
            filtered_rows.append(current_row)
            last_tCL = current_row['Time (s)']

    df_filtered = pd.DataFrame(filtered_rows).reset_index(drop=True)

    # Compute CLs and types
    CLs = [None]
    types = [None]
    for i in range(1, len(df_filtered)):
        current = df_filtered.iloc[i]
        previous = df_filtered.iloc[i - 1]
        CLs.append(current['Time (s)'] - previous['Time (s)'])
        types.append(previous['Origin'][0] + current['Origin'][0])

    df_filtered['CL (s)'] = CLs
    df_filtered['Type'] = types

    df_IBI = df_filtered[['Time (s)', 'Origin', 'CL (s)', 'Type']].copy()
    return df_IBI

def plot_ibi(df_type, xlim, ylim, title, typeface = 'Arial', font_size_ticks = 18, font_size_axes = 20, w = 600, h = 400 ):

    color_map = {
        'NN': cols[0],
        'NV': cols[1],
        'VN': cols[2],
        'VV': cols[3]
    }
    
    # Plot with Plotly Express
    fig = px.scatter(
        df_type.dropna(),  # drop the first row where CL is NaN
        x='Time (s)',
        y='CL (s)',
        color='Type',
        color_discrete_map=color_map,
        # labels={'tCL': 'Time (s)', 'CL': 'Cycle Length (s)', 'Type': 'Interval Type'},
    )
    
    fig.update_traces(marker=dict(size=8))
    fig.update_layout(
        xaxis=dict(
            # title='\u03C6 <sub>i</sub>',
            title_font=dict(size=font_size_axes),
            range=xlim,
            showgrid=True,
        ),
        yaxis=dict(
            title_font=dict(size=font_size_axes),
            range=ylim,
            showgrid=True,
        ),
        title = title,
        showlegend=False,
        font=dict(family=typeface, size=font_size_ticks),
        margin=dict(l=10, r=10, t=60, b=10),
        template="simple_white",
        width=w,
        height=h
    )
    fig.show()

    return 


def extract_prc(df_CL, df_tCL):
    """
    Extracts the Phase Resetting Curve (PRC) from experimental data.
    
    """
    hek_stim_times = df_tCL['HEK stim'].dropna().values
    hek_stim_cl = df_CL['HEK stim'].dropna().values
    cm_times = df_tCL['CM'].dropna().values
    
    times_since_last_osc = []
    new_cycle_lengths = []
    stim_hz_values = []
    t_stim_values = []

    
    for stim, stim_cl in zip(hek_stim_times, hek_stim_cl):
        # Find the closest oscillation before and after the stimulus
        prev_osc = cm_times[cm_times < stim]
        next_osc = cm_times[cm_times > stim]
        
        if len(prev_osc) == 0 or len(next_osc) == 0:
            continue  # Skip if no flanking oscillations
        
        prev_osc = prev_osc[-1]  # Last before stimulus
        next_osc = next_osc[0]   # First after stimulus
        
        # Check if the stimulus is flanked (no other stimuli before next oscillation)
        stim_between = hek_stim_times[(hek_stim_times > prev_osc) & (hek_stim_times < next_osc)]
        if len(stim_between) > 1:
            continue  # More than one stimulus in the interval, skip
        
        # Compute time since last oscillation (not normalized)
        time_since_last_osc = stim - prev_osc
        
        # Compute new cycle length (from prev_osc to next_osc)
        new_cycle_length = next_osc - prev_osc
        
        # Compute stimulus frequency as 1 / corresponding cycle length in df_CL
        stim_hz = 1 / stim_cl if stim_cl !=0 else np.nan
        
        # Get corresponding NN avg value
        # nn_avg = nn_avg_values.get(stim, np.nan)
        
        times_since_last_osc.append(time_since_last_osc)
        new_cycle_lengths.append(new_cycle_length)
        stim_hz_values.append(stim_hz)
        t_stim_values.append(stim)
        # nn_avg_list.append(nn_avg)
    
    # Store results in a DataFrame
    df_prc = pd.DataFrame({'VN': times_since_last_osc, 'VN-NV': new_cycle_lengths, 'Stim (Hz)': stim_hz_values, 't_stim': t_stim_values})
    
    return df_prc



def plot_prc(df_prc, file, xlim, ylim):
    fig = make_subplots()
    fig.add_trace(go.Scatter(
        x=df_prc['VN'],
        y=df_prc['VN-NV'],
        mode='markers',
        marker=dict(
            colorscale='viridis',
            showscale=False,
            colorbar=dict(title='Stim (Hz)')
        ),
        name='PRC Data'
    ))
    fig.update_xaxes(range=xlim)
    fig.update_yaxes(range=ylim)
    
    fig.update_layout(
        title=f'Phase Resetting Curve (PRC) - {file}',
        xaxis_title='Stimulus phase',
        yaxis_title='Normalized Cycle Length',
    )
    fig.show()
    
    return 