# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    transition_matrix.py                               :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/08/18 09:48:48 by tbury             #+#    #+#              #
#    Updated: 2025/08/19 08:47:13 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #



import numpy as np

from pvctools import PatientRecord
from pvctools.utils.constants import COHORTS, DATA_ROOT_TMB_MAC


import matplotlib.pyplot as plt
import seaborn as sns


data_root = DATA_ROOT_TMB_MAC
cohort = 'ubc_registry'
record_id = 'AC5137'
remote = COHORTS[cohort]['pn_dir'] is not None
p = PatientRecord(record_id, cohort, remote=remote, data_root=data_root)
p.load_hea_file()


sampfrom = int(12.5 * 3600 * p.sample_freq)
sampto = int(14 * 3600 * p.sample_freq)
p.load_ann_file(sampfrom=sampfrom, sampto=sampto)
p.process_intervals()

df_beats = p.df_beats
df_beats['rr_interval'] = df_beats['rr_interval']/ p.sample_freq  # Convert to seconds


def compute_nib_transition_matrix(df_beats, max_nib=5, log_scale=False, normalize_rows=False):
    """
    Compute the NIB transtion matrix from df_beats 
    """

    # Extract NIB values from the DataFrame
    # Note that each NIB is repeated according to the NIB value
    # E.G. NIB=3 is repeated 4 times (the first V and the 3 Ns)
    # We need to extract only one instance of each NIB value
    # First NIB is always listed with a VN value (assuming not VV)
    
    nib_vals = df_beats[df_beats['rr_interval_type']=='VN']['nib'].values
    # nib_vals = []
    # i=0
    # while i < len(df_beats):
    #     if 
    #     nib = int(df_beats.iloc[i]['nib'])
    #     nib_vals.append(nib)
    #     i+=max(1, nib)
    
    # Initialize the transition matrix
    transition_matrix = np.zeros((max_nib+1, max_nib+1), dtype=int)
    # Compute transitions
    for (nib_from, nib_to) in zip(nib_vals[:-1], nib_vals[1:]):
        if 0 <= nib_from <= max_nib and 0 <= nib_to <= max_nib:
            transition_matrix[nib_from, nib_to] += 1
    
    if log_scale:
        # Avoid log(0) by replacing 0 with 1
        transition_matrix = np.where(transition_matrix > 0, transition_matrix, 1)
        transition_matrix = np.log(transition_matrix)
        
    if normalize_rows:
        # Normalize the rows, so that each row sums to 1
        row_sums = transition_matrix.sum(axis=1, keepdims=True)
        transition_matrix = np.divide(transition_matrix, row_sums, where=row_sums != 0)
    
    return transition_matrix



def compute_ci_transition_matrix(df_beats, ci_low=0.4, ci_high=0.8, ci_step=0.1):
    
    df = df_beats.copy()
    # Filter for NIB=1 and rr_interval_type='NV'
    df = df[df['nib']==1]
    df = df[df['rr_interval_type']=='NV']
    
    # Get previous NV
    df_prev_nv = df.loc[df.index - 2]
    
    ci_vals = df['rr_interval'].values

    
    # Initialize the transition matrix
    num_bins = int((ci_high - ci_low) / ci_step) + 1
    transition_matrix = np.zeros((num_bins, num_bins), dtype=int)
    # Compute transitions
    for (ci_from, ci_to) in zip(ci_vals[:-1], ci_vals[1:]):
        bin_from = int((ci_from - ci_low) / ci_step)
        bin_to = int((ci_to - ci_low) / ci_step)
        
        if 0 <= bin_from < num_bins and 0 <= bin_to < num_bins:
            transition_matrix[bin_from, bin_to] += 1
    
    return transition_matrix



# nib_transition_matrix = compute_nib_transition_matrix(df_beats, max_nib=5)
# print(nib_transition_matrix)
# plt.figure(figsize=(8, 6))
# sns.heatmap(nib_transition_matrix, annot=True, fmt='.2f', cmap='Blues',
#             xticklabels=range(0, 6), yticklabels=range(0, 6))
# plt.xlabel('To NIB')
# plt.ylabel('From NIB')
# plt.title(f'NIB Transition Matrix for Record {record_id} in {cohort}')
# plt.show()




ci_transition_matrix = compute_ci_transition_matrix(df_beats)
print(ci_transition_matrix)
xticks = np.arange(0.4, 0.9, 0.1)
xticks = [f"{x:.1f}" for x in xticks]   # format as 0.4, 0.5, …, 0.8

plt.figure(figsize=(8, 6))
sns.heatmap(ci_transition_matrix, annot=True, fmt='.2f', cmap='Blues',
            xticklabels=xticks, yticklabels=xticks)
plt.xlabel('To CI')
plt.ylabel('From CI')
plt.title(f'CI Transition Matrix for Record {record_id} in {cohort}')
plt.show()






# # Normalize the rows, so that each row sums to 1
# row_sums = nib_transition_matrix.sum(axis=1, keepdims=True)
# nib_transition_matrix = np.divide(nib_transition_matrix, row_sums, where=row_sums != 0)

# # use a logarirhtmic scale
# nib_transition_matrix = np.where(nib_transition_matrix > 0, nib_transition_matrix, 1)  # Avoid log(0)
# nib_transition_matrix = np.log(nib_transition_matrix)



