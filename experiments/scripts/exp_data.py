#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Sep 17 16:39:44 2025

@author: Khady Diagne
"""

#%% Imports
import numpy as np
import pandas as pd
import plotly.express as px
cols = px.colors.qualitative.Plotly
import matplotlib.pyplot as plt
import plotly.io as pio
pio.renderers.default = "png"

from clean_functions import (format_GWU, rois_CL, ibi_labels, extract_prc, plot_ibi, plot_prc)


#%% Load Data

path = '/Users/khady/Documents/SCHOOL/PhD/LABS/BUB /WRITING/PAPERS/GWU/GitHub/experiments/data_raw/'
file = 'C5_10ms_2.txt'

handle = path + file
df_raw = pd.read_csv(handle, sep='\t', encoding='utf_16_le')

#%% Preprocessing
HEK_ROI = df_raw.columns[-2]
CM_ROI = df_raw.columns[-1]
df_filt = format_GWU(df_raw, HEK_ROI, CM_ROI)
print('Experiment length for {} is {} seconds'.format(file, df_filt.index[-1]))

#%% Plot trace

#203.15 frames/s
frate = 203.15
t1 = 80
t2 = 100

ax = df_filt.plot(#'Time (s)', 
        y=['CM', 'HEK stim' ],
        linewidth = 1.5, 
        ylim = (-0.5,2), 
        xlim = (t1, t2), #in seconds
        grid = False,
        legend = False, 
        title = '', 
        color = ['black', 'red'], 
        # title = path[-11:-5]+file
        )

plt.show()
#%% Get interbeat intervals (IBI)

df_CL, df_tCL = rois_CL(df_filt, thold = 1, r = 0.5, delay = 70, n_avg = 2) 
#adjust thold, r, and delay according to dataset.

df_type = ibi_labels(df_tCL, delta = 0)
df_type = df_type.iloc[1:].reset_index(drop=True)
iCL = np.mean(df_type['CL (s)'][df_type['Type'] == 'VV'])
print(f'hiPSC-CM cycle length is about {round(iCL,2)}s')

plot_ibi(df_type, xlim = [10, 500], ylim = [0, 3], title = file)
#%% Get phase-resetting curve (PRC)
df_prc = extract_prc(df_CL, df_tCL)
plot_prc(df_prc/iCL, file, xlim = [0,1], ylim = [0.7, 1.3])
