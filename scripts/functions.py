#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jul  9 15:40:02 2025

@author: khady
"""
import sys
import numpy as np
import pandas as pd
import math
import matplotlib.pyplot as plt
import plotly.express as px
cols = px.colors.qualitative.Plotly
import plotly.graph_objects as go
import plotly.io as pio
pio.renderers.default = "png"

# Add the directory where the script is located
script_path = '/Users/khady/Documents/SCHOOL/PYTHON/ENTCHEVA - GWU/SCRIPTS '
sys.path.append(script_path)
from gwu_functions import (format_GWU, rois_CL,)   

def process_exp(path, file):
    handle = path+file
    df_OG = pd.read_csv(handle, sep='\t', encoding='utf_16_le')
    
    #% Preprocessing
    HEK_ROI = df_OG.columns[-2]
    CM_ROI = df_OG.columns[-1]
    df = format_GWU(df_OG, HEK_ROI, CM_ROI)
    # df = format_GWU_M(df_OG, HEK_ROI, CM_ROI, nroll=5)
    
    print('Experiment length for {} is {} seconds'.format(file, df.index[-1]))
    
    #% Get CLs
    df_CL, df_tCL = rois_CL(df, thold = 1, r = 0.5, delay = 70, APD_pct = 0.8, n_avg = 2)
    return df, df_CL, df_tCL


def prc_2025(phi, m, p, r, S, phi_r, N):
    # a = phi_r - 0.7
    if (phi>=0) and (phi<phi_r):
        T = 1 + phi**p*((m*(r - phi))**-1) 
    if (phi>=phi_r) and (phi<=1):
        T = 1 + S*(phi - 1)*( phi**N/ (phi**N + phi_r**N))
    return T

def prc(p, A=60, pr=0.71, B=50, S=0.80):
    p1 = pr - 1/4
    p2 = pr + 0.04
    p3 = p2 + S/(2*B)
    C = 1 - S*(1-p3) - B*(p3 - p2)**2
    if (p>=0) and (p<p1):
        return 1
    elif (p>=p1) and (p<pr):
        return 1 + A*(p-p1)**4
    elif (p>=pr) and (p<p3):
        return B*(p-p2)**2 + C
    elif (p>=p3) and (p<1):
        return 1 + S*(p-1)
    
def lin_prc(phi, a, b, phi_c):
    if (phi>=0) and (phi<phi_c):
        T = 1 + a*phi
    if (phi>=phi_c) and (phi<=1):
        T = 1 + b*(phi-1)
    return T

def th_prc(n, A, pr, B, S):
    phi = np.linspace(0, 1, n)
    T = np.zeros(len(phi))
    for i,p in enumerate(phi):
        T[i] = prc(p, A, pr, B, S)
    
    df_th = pd.DataFrame({'phi': phi,
                          'T': T})
    return df_th

def plot_exp_v_th_prc(exp_prc, adj, A, pr, B, S, xlim, ylim):   

    df_th = th_prc(1000, A, pr, B, S)
    fig, ax = plt.subplots() 
    ax.scatter(
        x = (exp_prc['CL stim (s)']+adj) %1, 
        y = exp_prc['CL (s)'], 
        s = 5,
        marker = ',',
        label = 'Exp',
        color = 'black',
        )
    ax.scatter(
        x = df_th['phi'], 
        y = df_th['T'], 
        marker = ',',
        s = 1,
        label = 'Eqn',
        color = 'red',
        )
       
    ax.legend()
    # ax.set_title(version+' PRC')
    ax.set_xlabel(r'$\phi_i$', fontsize = 16)
    ax.set_ylabel(r'$\dfrac{T_i}{T}$', fontsize = 12)
    ax.set_ylim(ylim)
    ax.set_xlim(xlim)
    ax.yaxis.grid(True)
    ax.xaxis.grid(True)
    
    plt.show()

    return

def poincare(exp_phis, tau_exp, title, A, pr, B, S, n_phi, j, xlim, ylim):
    
    df_th = th_prc(1000, A, pr, B, S)
    df_th['Pcare'] = ((1-df_th['T'])+df_th['phi']+tau_exp)%1
        
    fig = go.Figure()
    
    # Red dots: full th poincaré
    fig.add_trace(go.Scatter(
        x=df_th['phi'],
        y=df_th['Pcare'],
        mode='markers',
        marker=dict(size=2, color='red'),
        name='df_th'
    ))
    
    # Black identity line (x=y)
    fig.add_trace(go.Scatter(
        x=np.linspace(0, 1, 100),
        y=np.linspace(0, 1, 100),
        mode='markers',
        marker=dict(size=1, color='black'),
        name='identity'
    ))
    
    # Blue 'x' markers from exp_phis
    x = exp_phis[-n_phi:-j]
    y = exp_phis[-n_phi+j:]
    fig.add_trace(go.Scatter(
        x=x,
        y=y,
        mode='markers',
        marker=dict(symbol='x', size=8, color='blue'),
        name='Exp (sim fp)'
    ))
    
    # Horizontal and vertical lines between exp_phis
    phis = np.asarray(exp_phis)
    t1_exp = len(phis) - n_phi
    t2_exp = len(phis) - 1
    
    for i in range(t1_exp, t2_exp):
        # Horizontal line from phi[i] to phi[i+1]
        fig.add_trace(go.Scatter(
            x=[min(phis[i], phis[i+1]), max(phis[i], phis[i+1])],
            y=[phis[i+1], phis[i+1]],
            mode='lines',
            line=dict(color='blue', width=1),
            showlegend=False
        ))
    
        # Vertical line from phi[i-1] to phi[i]
        fig.add_trace(go.Scatter(
            x=[phis[i-1], phis[i-1]],
            y=[min(phis[i], phis[i-1]), max(phis[i], phis[i-1])],
            mode='lines',
            line=dict(color='blue', width=1),
            showlegend=False
        ))
    
    # Layout: title, axes, limits, grid, aspect ratio
    fig.update_layout(
        title=title,
        xaxis=dict(
            title=r'$\phi_i$',
            range=xlim,
            showgrid=True,
            scaleanchor="y",  # This ensures equal aspect ratio
            scaleratio=1
        ),
        yaxis=dict(
            title=r'$\phi_{i+}$' + rf'$_{{{j}}}$',
            range=ylim,
            showgrid=True,
        ),
        showlegend=False,
        margin=dict(l=10, r=10, t=30, b=10),
        template="simple_white",
        width=600,
        height=600
    )
    
    fig.show()

    return 

def glass1984(phi_0, T, tau, var_gauss):

    #Now determine phi_1 and rotation number
    phi_1 = 1 + phi_0 - T + tau +  np.random.normal(0, np.sqrt(var_gauss))
    rot = phi_1 - phi_0
    phi_1 = phi_1%1
    return phi_1, rot

def run_forced_oscill(phi_0, t, t_trans, tau, A, pr, B, S, var_gauss):
    
    phi_list = np.zeros(t+1)
    phi_list[0] = phi_0
        
    rot_list = np.zeros(t+1)
    rot = 0
    
    for i in range(1,t+1):
        phi_0 = phi_list[i-1]
        T = prc(phi_0%1, A, pr, B, S)
        phi_list[i], rot_list[i] = glass1984(phi_0, T, tau, var_gauss)
        
        if i> t_trans: 
            rot+=rot_list[i]
             
    rotation = rot/(t-t_trans)
    return phi_list, rotation

def modpara(phi,
            ts=1.0,
            te=2.1,
            theta=0.45,
            tlag=0.4,
            allow_interpolated=True,
            prc_fn=prc,
            prc_params=None,
            return_diff=False,
            return_resetting_bool=False,):
    resetting_bound = min(theta / te, (ts - theta) / te)
    # range where no resetting occurs (sinus blocked)
    if (0 <= phi) and (phi < resetting_bound):
        delta_phi = ts / te

    # range where resetting occurs (sinus expressed)
    elif (resetting_bound <= phi) and (phi < 1):
        delta_phi = ts / te + 1 - prc_fn((phi + tlag / te) % 1, **prc_params)
    return

def run_forced_oscill_lin(phi_0, t, t_trans, tau, a, b, phi_c, var_gauss):
    
    phi_list = np.zeros(t+1)
    phi_list[0] = phi_0
        
    rot_list = np.zeros(t+1)
    rot = 0
    
    for i in range(1,t+1):
        phi_0 = phi_list[i-1]
        T = lin_prc(phi_0%1, a, b, phi_c)
        phi_list[i], rot_list[i] = glass1984(phi_0, T, tau, var_gauss)
        
        if i> t_trans: 
            rot+=rot_list[i]
             
    rotation = rot/(t-t_trans)
    return phi_list, rotation

def get_period(phi_list, t_trans,s):
    phis = phi_list[t_trans:]
    per = 0
    p = phis[-1]
    for i in range(2, len(phis)):
        q = phis[-i]
        if np.abs(p - q) < s:
            per += 1
            return per
        else:
            per +=1
    return np.nan


def parasystole_cl(df_tCL, delta):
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
    df_long = df_tCL[['HEK stim', 'smooth CM']].copy()
    df_long = df_long.rename(columns={'HEK stim': 'N', 'smooth CM': 'V'})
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

    df_ps = df_filtered[['Time (s)', 'Origin', 'CL (s)', 'Type']].copy()
    return df_ps


def ps_dotplot(df_ps, xlim, ylim, title, typeface, font_size_ticks, font_size_axes, w, h):

    color_map = {
        'NN': cols[0],
        'NV': cols[1],
        'VN': cols[2],
        'VV': cols[3]
    }
    
    # Plot with Plotly Express
    fig = px.scatter(
        df_ps.dropna(),  # drop the first row where CL is NaN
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

    return fig

def phase_to_time(phis, tau, te):

    '''
    By Tom M. Bury
    From a list of phases, output a beat time series.
    
    Output:
        pd.DataFrame with cols ['Time (s)', 'Type']
        
    Edited by Khady Diagne
    '''
    
    
    # Initialise list of beats to have form (time, type)
    # list_beats = []
    df_beats = pd.DataFrame(columns = ['Time (s)', 'Origin'])
    # Initial time 
    t=0
    ts = tau*te
    for phi in phis:
        if (phi>=0) & (phi<tau):
            # Ectopic beat
            t_ectopic = t - phi*te
            type_ectopic = 'V'
            # list_beats.append((t_ectopic, type_ectopic))
            new_row = {'Time (s)': t_ectopic, 'Origin': type_ectopic}
            df_beats = pd.concat([df_beats, pd.DataFrame([new_row])], ignore_index=True)
            
            if tau > 1:    
                n = 1
                # Ectopic beat
                t_ectopic = t - phi*te -n*te
                while t_ectopic > t - ts: 
                    # Append list
                    # list_beats.append((t_ectopic, type_ectopic))
                    new_row = {'Time (s)': t_ectopic, 'Origin': type_ectopic}
                    df_beats = pd.concat([df_beats, pd.DataFrame([new_row])], ignore_index=True)
                    n += 1
                    t_ectopic = t - phi*te -n*te
            
            # Sinus beat
            t_sinus = t
            type_sinus = 'N'
            # list_beats.append((t_sinus, type_sinus))
            new_row = {'Time (s)': t_sinus, 'Origin': type_sinus}
            df_beats = pd.concat([df_beats, pd.DataFrame([new_row])], ignore_index=True)
        if (phi>tau) & (phi<1):
            # Sinus beat
            t_sinus = t
            type_sinus = 'N'
            # list_beats.append((t_sinus, type_sinus))
            new_row = {'Time (s)': t_sinus, 'Origin': type_sinus}
            df_beats = pd.concat([df_beats, pd.DataFrame([new_row])], ignore_index=True)
         
        # Update time
        t += ts
    
    df_beats = df_beats.sort_values(by='Time (s)', ignore_index=True)
    
    

    df = pd.DataFrame(columns = ['Time (s)','Origin', 'CL (s)', 'Type'])
    for i in range(1, len(df_beats)):
        current = df_beats.iloc[i]
        previous = df_beats.iloc[i - 1]
        if current['Time (s)'] - previous['Time (s)'] > 0.00: 
            new_row = {'Time (s)': current['Time (s)'],
                       'Origin' : current['Origin'], 
                       'CL (s)': current['Time (s)'] - previous['Time (s)'], 
                       'Type': previous['Origin'] + current['Origin']}
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

    #frq of V beats
    number_V = df_beats[df_beats['Origin'] == 'V']['Origin'].count()
    frac_V = number_V/df_beats['Origin'].count()
    
    #periodicity
    # df_per = df_beats.iloc[t_trans:,1:]
    return df, frac_V

def get_phis(df_tCL, df_CL, te):
    df = pd.DataFrame({'N': df_tCL['HEK stim'],
                       'V': df_tCL['smooth CM']})
    phis = []
    t_stim = []
    cl_stim = []
    (A, pr, B, S) = (60, 0.71, 50, 0.8)
    
    for i in df.index[2:]:
        V_current = df.loc[i,'V']
        V_previous = df.loc[i-1,'V']
        stims = df[df['N']<V_current]['N']
        stims = stims[stims>V_previous]
        for j, N in enumerate(stims):
            VN = N - V_previous
            t_stim.append(N)
            phis.append(VN/te)
            if (df['N'] - N).abs().idxmin() >0:
                cl_stim.append(df_CL.loc[ (df['N'] - N).abs().idxmin()-1, 'HEK stim']/te)
            else: cl_stim.append(np.nan)
            
            if j+1<len(stims):
                T = prc(VN/te, A, pr, B, S)
                # print(f'stim at {round(N,2)} resets to T =  {round(T,2)}')
                V_previous = V_previous + (T-1)*te
                # print(f'stim at {round(N,2)} resets V to {round(V_previous,2)}')
    
    df_phis = pd.DataFrame({'Time (s)': t_stim, 
                            'phi' : phis, 
                            'tau': cl_stim})
    return df_phis