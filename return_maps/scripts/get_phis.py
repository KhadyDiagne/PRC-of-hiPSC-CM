#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jul 27 21:32:16 2025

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
path = '/Users/khady/Documents/SCHOOL/PYTHON/GWU FIGS/EXP DATA/'
# labels = ['C5', 'F1', 'F4', '01_1', '01_2', '03_1', '03_2', '03_3']
labels = ['C5', 'F1', '01_2', '03_1', '03_2', '03_3']
data_dict={}
for label in labels:
    data_dict[label] ={}
    for filename in os.listdir(path):
            if label in filename :
                file_path = os.path.join(path, filename)            
                with open(file_path, 'rb') as f:
                    data_dict[label][filename[8:-4]]= pickle.load(f)


label = 'C5'

exp = 'entrain_10ms_2'
# exp = 'ps_R_1.12'

if 'ps' in exp:
    exp_prc = data_dict[label][exp]['df_prc']
    exp_phis = exp_prc['CL stim (s)']    
    df_CL = data_dict[label][exp]['df_CL']
    df_tCL = data_dict[label][exp]['df_tCL']
    # tau_exp = df_CL.loc[:,'HEK stim'].mean()/df_CL.loc[2:14,'smooth CM'].mean()
    # tau_exp = round(tau_exp,2)
    tau_exp = 1.2
    n_phi_exp = 50 #number of exp points to plot (starting at the the end)
    
if exp ==  'entrain_10ms_2':
    exp_prc = data_dict[label][exp]['df_prc']
    exp_phis = exp_prc['CL stim (s)']
    
    df_CL = data_dict[label][exp]['df_CL']
    df_tCL = data_dict[label][exp]['df_tCL']
    df_phis = get_phis(df_tCL, df_CL, te = 2.4)
    df_phis = df_phis.dropna().reset_index(drop=True)
    split = {}
    
    exp_taus = [0.28,  0.38,  0.43,  0.46,  0.49,  0.53,  0.59,  
                0.66,  0.724, 0.83,  0.914,  1.05,  1.2 ,  1.45]    
    for tau in exp_taus:
        split[tau] = df_phis[abs(df_phis['tau'] - tau) < 0.01].sort_values(by = ['Time (s)'])
    tau_exp = 0.38
    exp_phis = split[tau_exp]['phi']
    print(len(exp_phis))
    n_phi_exp = 10 #number of exp points to plot (starting at the the end)

if exp ==  'entrain_10ms':
    exp_prc = data_dict[label][exp]['df_prc']
    exp_phis = exp_prc['CL stim (s)']
    
    df_CL = data_dict[label][exp]['df_CL']
    df_tCL = data_dict[label][exp]['df_tCL']
    df_phis = get_phis(df_tCL, df_CL, te = 2.4)
    df_phis = df_phis.dropna().reset_index(drop=True)
    split = {}
    
    exp_taus = [0.28, 0.43, 0.53, 0.724, 0.914,  1.05,  1.2 ,  1.45]    
    for tau in exp_taus:
        split[tau] = df_phis[abs(df_phis['tau'] - tau) < 0.01].sort_values(by = ['Time (s)'])
    tau_exp =0.53
    exp_phis = split[tau_exp]['phi']
    print(len(exp_phis))
    n_phi_exp = 20 #number of exp points to plot (starting at the the end)


# (A, pr, B, S) = (40, 0.57, 10, 0.93) #PRCB-F1
# (A, pr, B, S) = (120, 0.57, 73, 0.8) #PRCC-01_02
# (A, pr, B, S) = (20, 0.42, 10, 0.93) #PRCD-03_01
# (A, pr, B, S) = (25, 0.40, 10, 0.95) #PRCE-03_02
# (A, pr, B, S) = (30, 0.38, 20, 0.95) #PRCF-03_02
# adj = 0.015
# plot_exp_v_th_prc(exp_prc, adj, A, pr, B, S, xlim = [0,1], ylim = [0.4, 1.3])

#% Plot Poincare fig
# poincare(exp_phis, tau_exp, title, A, pr, B, S, 
#           n_phi = 50, j=1, xlim = [0,1], ylim = [0,1])