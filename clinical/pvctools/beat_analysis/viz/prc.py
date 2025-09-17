import pandas as pd
import plotly.express as px


def make_prc_plot(df_beats, S=0.8, tlag=0.46):
    """
    Construct phase response curve (PRC) from clinical data
    
    Parameters
    ----------
    df_beats : pd.DataFrame
        DataFrame with columns ["rr_interval", "rr_interval_type"].
    
    Returns
    -------
    fig : plotly.graph_objects.Figure
        Figure with PRC plot.
    
    """
    
    # Set up columns for operations
    df_temp = df_beats.copy()
    df_temp['rr_interval_shift1'] = df_temp['rr_interval'].shift(-1)
    df_temp['rr_interval_shift2'] = df_temp['rr_interval'].shift(-2)

    df_temp['rr_interval_type_shift1'] = df_temp['rr_interval_type'].shift(-1)
    df_temp['rr_interval_type_shift2'] = df_temp['rr_interval_type'].shift(-2)

    list_df = []
    
    
    # Add VV-VN data from bigeminy sections
    df_bigeminy = df_temp[
        (df_temp['rr_interval_type'] == 'VN') & \
        (df_temp['rr_interval_type_shift1'] == 'NV') 
    ]
    vn1_values_bigeminy = df_bigeminy['rr_interval'].values
    vv1_values_bigeminy = df_bigeminy['rr_interval'] + df_bigeminy['rr_interval_shift1']
    df_plot = pd.DataFrame({
        'vn': vn1_values_bigeminy,
        'vv': vv1_values_bigeminy,
        # 'idx_1min': df_bigeminy['idx_1min'].values.astype('str'),
        'rhythm': 'bigeminy',
    })
    list_df.append(df_plot)
    
    
    # VV-VN data for trigeminy
    df_trigeminy = df_temp[
        (df_temp['rr_interval_type'] == 'VN') & \
        (df_temp['rr_interval_type_shift1'] == 'NN') & \
        (df_temp['rr_interval_type_shift2'] == 'NV')]
    vn1_values_trigeminy = df_trigeminy['rr_interval']
    vn2_values_trigeminy = df_trigeminy['rr_interval'] + df_trigeminy['rr_interval_shift1']
    vv2_values_trigeminy = (df_trigeminy['rr_interval'] + df_trigeminy['rr_interval_shift1'] + df_trigeminy['rr_interval_shift2'])

    # Inferred vv1 values in trigeminy sequences
    vv1_values_trigeminy = (vv2_values_trigeminy - S*(vn2_values_trigeminy + tlag))/(1-S)

    df_plot = pd.DataFrame({
        'vn': vn1_values_trigeminy,
        'vv': vv1_values_trigeminy,
        # 'idx_1min': df_trigeminy['idx_1min'].values.astype('str'),
        'rhythm':'trigeminy',
    })
    
    list_df.append(df_plot)


    # Make plot
    df_plot = pd.concat(list_df, ignore_index=True)
    
    fig = px.scatter(
        df_plot, x='vn', y='vv', color='rhythm',
        labels={'vn': 'VN interval (s)', 'vv': 'VV interval (s)'},
    )
    

    return fig



