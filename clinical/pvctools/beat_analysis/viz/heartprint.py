import numpy as np
import plotly.graph_objects as go


def make_heartprint(
                df_beats,
                nn_range = None, # [0.4, 1.1],
                nib_range = [0,10], # [0, 10],
                vv_range = [0,5], # [0, 5],
                vn_range = [0, 1.5], # [0.5, 1.4],
                nv_range =[0,0.7], # [0.3, 0.7],
                norm='total',
                bin_width = 0.008,
                ):
    """
    Make heartprint
    Heartprint is a 2D histogram of the nib, VV, VN, NV as a function of NN intervals
    
    Input:
        df_beats: Dataframe of beats and average sinus rhythm.
            Has columns [Time (s), ts_approx]
            
        nib_range: Range of nib values to plot
        nn_range: Range of NN values to plot
        vv_range: Range of VV values to plot
        vn_range: Range of VN values to plot
        nv_range: Range of NV values to plot
        
        title: Title of the heartprint
            
        norm: Method for normalising the frequency occurnece in the
            heatmaps. Options inlclude:
                'total': divide boxes by the total frequency occurence along a particular avg NN row
                'max': divide boxes by maximum frequency occurence along a particular avg NN row
                
        bin_width: Width of histogram bins (s)
            Take as a multiple of precision (0.004 s) to avoid aliasing
    
    Returns:
        fig: Plotly figure of heartprint
    """
    
    
    # Ensure df_beats DataFrame has the required columns
    required_columns = [ "time", "rr_interval", "rr_interval_type", "nib", "ts_approx"]
    for col in required_columns:
        if col not in df_beats.columns:
            raise ValueError(f"Input DataFrame must contain column: {col}")
    
    # Only work with NN, NV, VN, VV intervals
    df_beats = df_beats[df_beats['rr_interval_type'].isin(['NN', 'NV', 'VN', 'VV'])]
    
    # Check if the DataFrame is empty
    if df_beats.empty:
        raise ValueError("Input DataFrame is empty. Cannot create heartprint.")

    if norm not in ['total', 'max']:
        raise ValueError("`norm` must be 'total' or 'max'")

    # Compute time between successive V beats for NIB up to 10
    df_vv = df_beats[df_beats['nib'].isin(np.arange(0, 10, 1))].copy()
    df_vv = df_vv[df_vv['beat_type']=='V']
    df_vv['vv_interval'] = df_vv['time'].diff()
    
    
    # Layout constants
    height_histo = 400 # Height of histogram figures (fixed)
    
    # Relative widths of panels
    width_nib = 1.1
    width_vv = 1
    width_vn = 1
    width_nv = 1
    width_nn = 0.3
    x_spacing = 0.2 # Horizontal distance between heat maps
    y_spacing = 0.05 # Distance between heat maps and histograms
    
    # x-domain sizes
    tot_width = width_nib + width_vv + width_vn + width_nv + width_nn + 3*x_spacing + y_spacing
    domain_nib = np.array([0,width_nib/tot_width])
    domain_vv = domain_nib[1] + x_spacing/tot_width + np.array([0,width_vv])/tot_width
    domain_vn = domain_vv[1] + x_spacing/tot_width + np.array([0,width_vn])/tot_width
    domain_nv = domain_vn[1] + x_spacing/tot_width + np.array([0,width_nv])/tot_width
    domain_nn = domain_nv[1] + y_spacing/tot_width+ np.array([0,width_nn])/tot_width
    domain_nn[1]=1



    # Get ranges from data if not provided
    if nn_range is None:
        # Get min and max value of nn_avg
        nn_min = np.floor(100*df_beats['ts_approx'].min())/100
        nn_max = np.ceil(100*df_beats['ts_approx'].max())/100
        nn_range = [nn_min-0.1,nn_max+0.1]
    
    
    #----------------
    # nib traces
    #–---------------
    
    # Create normalised heatmap data
    nib_min,nib_max = [nib_range[0]-0.5,nib_range[1]+0.5]  # nib range is [0,10] so add 0.5 to each side
    nn_min,nn_max = nn_range
    nib_edges = np.arange(nib_min,nib_max+1,1)  
    nn_edges = np.arange(nn_min, nn_max, bin_width)  
    x=df_beats['nib']
    y=df_beats['ts_approx']
    
    hist_data, nib_edges, nn_edges = np.histogram2d(x, y, bins=(nib_edges, nn_edges))
    hist_data = hist_data.T
    
    # Normalise each row (make sure that total occurence is non zero
    total_occurences = hist_data.sum(axis=1)
    max_occurences = hist_data.max(axis=1)
    # If normalising using total frequency
    if norm == 'total':
        hist_data_norm = np.array(
            [(hist_data[i]/total_occurences[i] if total_occurences[i] else hist_data[i]) for i in range(len(hist_data))
             ])
    # If normalising using maximum frequency
    if norm == 'max':
        hist_data_norm = np.array(
            [(hist_data[i]/max_occurences[i] if max_occurences[i] else hist_data[i]) for i in range(len(hist_data))
             ])
    
   
    # 2D histogram trace
    trace_hist2d_nib = go.Heatmap(
            x=nib_edges,
            y=nn_edges,
            z=hist_data_norm,
            xaxis='x1',
            yaxis='y1',
            colorscale='Blues',
            showscale=False,
            hovertemplate=
                '<b>nib</b>: %{x:i}<br>'+
                '<b>NN</b>: %{y:.3f}<br>'+
                '<b>Freq.</b>: %{z:.3f}'+
                '<extra></extra>',
            hoverlabel=dict(
                bgcolor='gray',
                font={'color':'white'}), 
    )
    

    # nib histogram trace
    trace_nib = go.Histogram(
        x=df_beats['nib'], 
        marker=dict(color='gray'),
        xaxis='x1',
        yaxis='y2',
        xbins=dict(start=nib_min, end=nib_max, size=1),
        hovertemplate=
            '<b>nib</b>: %{x:i}<br>'+
            '<b>Freq.</b>: %{y:i}'+
            '<extra></extra>',
        hoverlabel=dict(
            bgcolor='gray',
            font={'color':'white'}),    
    )
    
    
    #–------------------
    # VV traces
    #–-------------------
    
    # Create normalised heatmap data
    vv_edges = np.arange(vv_range[0]-0.1, vv_range[1]+0.1,bin_width*4)  
    x=df_vv['vv_interval']
    y=df_vv['ts_approx']
    
    hist_data, vv_edges, nn_edges = np.histogram2d(x, y, bins=(vv_edges, nn_edges))
    hist_data = hist_data.T
    
    # Normalise each row (make sure that total occurence is non zero
    total_occurences = hist_data.sum(axis=1)
    max_occurences = hist_data.max(axis=1)
    # If normalising using total frequency
    if norm == 'total':
        hist_data_norm = np.array(
            [(hist_data[i]/total_occurences[i] if total_occurences[i] else hist_data[i]) for i in range(len(hist_data))
             ])
    # If normalising using maximum frequency
    if norm == 'max':
        hist_data_norm = np.array(
            [(hist_data[i]/max_occurences[i] if max_occurences[i] else hist_data[i]) for i in range(len(hist_data))
             ])    
    
    
    trace_hist2d_vv = go.Heatmap(
            x=vv_edges, 
            y=nn_edges, 
            z=hist_data_norm,
            name='density',
            xaxis='x2',
            yaxis='y3',
            colorscale='Blues',
            showscale=False,
            hovertemplate=
                '<b>VV</b>: %{x:.3f}<br>'+
                '<b>NN</b>: %{y:.3f}<br>'+
                '<b>Freq.</b>: %{z:.3f}'+
                '<extra></extra>',
            hoverlabel=dict(
                bgcolor='gray',
                font={'color':'white'}),     
    )
    
    
    trace_vv = go.Histogram(
        x=df_vv['vv_interval'], 
        marker=dict(color='gray'),
        xbins=dict(start=vv_range[0], end=vv_range[1], size=bin_width*4),
        xaxis='x2',
        yaxis='y4',
        hovertemplate=
            '<b>VV</b>: %{x:.3f}<br>'+
            '<b>Freq.</b>: %{y:i}'+
            '<extra></extra>',
        hoverlabel=dict(
            bgcolor='gray',
            font={'color':'white'}),     
    )
    
    
    
    
    #–----------------
    # VN traces
    #–----------------
        
    # Create normalised heatmap data
    vn_edges = np.arange(vn_range[0]-0.025, vn_range[1]+0.025,bin_width*2)  
    x=df_beats[df_beats['rr_interval_type']=='VN']['rr_interval']
    y=df_beats[df_beats['rr_interval_type']=='VN']['ts_approx']
    
    hist_data, vn_edges, nn_edges = np.histogram2d(x, y, bins=(vn_edges, nn_edges))
    hist_data = hist_data.T
    
    # Normalise each row (make sure that total occurence is non zero
    total_occurences = hist_data.sum(axis=1)
    max_occurences = hist_data.max(axis=1)
    # If normalising using total frequency
    if norm == 'total':
        hist_data_norm = np.array(
            [(hist_data[i]/total_occurences[i] if total_occurences[i] else hist_data[i]) for i in range(len(hist_data))
             ])
    # If normalising using maximum frequency
    if norm == 'max':
        hist_data_norm = np.array(
            [(hist_data[i]/max_occurences[i] if max_occurences[i] else hist_data[i]) for i in range(len(hist_data))
             ])   
        
    trace_hist2d_vn = go.Heatmap(
            x=vn_edges, 
            y=nn_edges, 
            z=hist_data_norm,
            xaxis='x3',
            yaxis='y5',
            colorscale='Blues',
            showscale=False,
            hovertemplate=
                '<b>VN</b>: %{x:.3f}<br>'+
                '<b>NN</b>: %{y:.3f}<br>'+
                '<b>Freq.</b>: %{z:.3f}'+
                '<extra></extra>',
            hoverlabel=dict(
                bgcolor='gray',
                font={'color':'white'}),     )
    
    
    trace_vn = go.Histogram(
        x=x,
        marker=dict(color='gray'),
        xbins=dict(start=vn_range[0], end=vn_range[1], size=bin_width*2),
        xaxis='x3',
        yaxis='y6',
        hovertemplate=
            '<b>VN</b>: %{x:.3f}<br>'+
            '<b>Freq.</b>: %{y:i}'+
            '<extra></extra>',
        hoverlabel=dict(
            bgcolor='gray',
            font={'color':'white'}),     
    )
    
    
    
    
    
    #----------------
    # NV plot
    #–---------------
    
    
    # Create normalised heatmap data
    nv_edges = np.arange(nv_range[0]-0.025, nv_range[1]+0.5,bin_width)  
    # Create normalised heatmap data
    x=df_beats[df_beats['rr_interval_type']=='NV']['rr_interval']
    y=df_beats[df_beats['rr_interval_type']=='NV']['ts_approx']
    

    hist_data, nv_edges, nn_edges = np.histogram2d(x, y, bins=(nv_edges, nn_edges))
    hist_data = hist_data.T
    
    # Normalise each row (make sure that total occurence is non zero
    total_occurences = hist_data.sum(axis=1)
    max_occurences = hist_data.max(axis=1)
    # If normalising using total frequency
    if norm == 'total':
        hist_data_norm = np.array(
            [(hist_data[i]/total_occurences[i] if total_occurences[i] else hist_data[i]) for i in range(len(hist_data))
             ])
    # If normalising using maximum frequency
    if norm == 'max':
        hist_data_norm = np.array(
            [(hist_data[i]/max_occurences[i] if max_occurences[i] else hist_data[i]) for i in range(len(hist_data))
             ])
 
      

      
    trace_hist2d_nv = go.Heatmap(
            x=nv_edges, 
            y=nn_edges,
            z=hist_data_norm,
            xaxis='x4',
            yaxis='y7',
            colorscale='Blues',
            showscale=False,
            hovertemplate=
                '<b>NV</b>: %{x:.3f}<br>'+
                '<b>NN</b>: %{y:.3f}<br>'+
                '<b>Freq.</b>: %{z:.3f}'+
                '<extra></extra>',
            hoverlabel=dict(
                bgcolor='gray',
                font={'color':'white'}),     )
    
    
    trace_nv = go.Histogram(
        x=x,
        marker=dict(color='gray'),
        xaxis='x4',
        yaxis='y8',
        xbins=dict(start=nv_range[0], end=nv_range[1], size=bin_width),
        hovertemplate=
            '<b>NV</b>: %{x:.3f}<br>'+
            '<b>Freq.</b>: %{y:i}'+
            '<extra></extra>',
        hoverlabel=dict(
            bgcolor='gray',
            font={'color':'white'}),     
    )
        
    trace_nn = go.Histogram(
        y=df_beats['ts_approx'],
        marker=dict(color='gray'),
        ybins=dict(start=nn_min, end=nn_max, size=bin_width),
        xaxis='x5',
        hovertemplate=
            '<b>NN</b>: %{y:.3f}<br>'+
            '<b>Freq.</b>: %{x:i}'+
            '<extra></extra>',
        hoverlabel=dict(
            bgcolor='gray',
            font={'color':'white'}),     
    )

    
    
    #----------------
    # Set layout (and axes) for plot
    #–----------------
    
    layout = go.Layout(
            
        showlegend=False,
        autosize=True,
        # width=600,
        height=height_histo,
        margin={'l':10,'r':20,'t':40,'b':0},             
        hovermode='closest',
        bargap=0,
        title=None,
        
        # nib plot axes details
        xaxis1=dict(
            domain=domain_nib,
            showgrid=True,
            zeroline=False,
            range=[-0.5,nib_range[1]+0.5],
            tickvals = np.arange(nib_max),
            title='NIB'
        ),
                
        yaxis1=dict(
            domain=[0, 0.75],
            showgrid=True,
            zeroline=False,
            range=[nn_range[0], nn_range[1]],
            title='ts approx (s)'
        ),  
                
        yaxis2=dict(
            domain=[0.8,1],
            showgrid=True,
            # zeroline=False,
            title='Frequency'
        ),
        
        
    
        # VV plot axes details
        xaxis2=dict(
            domain=domain_vv,
            showgrid=True,
            zeroline=False,
            range=[vv_range[0], vv_range[1]],
            title='VV (s)'
        ),
                
        yaxis3=dict(
            domain=[0, 0.75],
            anchor='x2',
            showgrid=True,
            zeroline=False,
            range=[nn_range[0], nn_range[1]],
        ),
            
                
        yaxis4=dict(
            domain=[0.8,1],
            anchor='x2',
            showgrid=True,
            zeroline=True,
        ),
        
        
         # VN plot axes details
        xaxis3=dict(
            domain=domain_vn,
            showgrid=True,
            zeroline=False,
            range=[vn_range[0], vn_range[1]],
            title='VN (s)'
        ),
                
        yaxis5=dict(
            domain=[0, 0.75],
            anchor='x3',
            showgrid=True,
            zeroline=False,
            range=[nn_range[0], nn_range[1]],
        ),  
            
                
        yaxis6=dict(
            domain=[0.8,1],
            anchor='x3',
            showgrid=True,
            zeroline=False,
        ),
        
        
         # NV plot axes details
        xaxis4=dict(
            domain=domain_nv,
            showgrid=True,
            zeroline=False,
            range=[nv_range[0], nv_range[1]],
            title='NV (s)'
        ),
    
                
        yaxis7=dict(
            domain=[0, 0.75],
            anchor='x4',
            showgrid=True,
            zeroline=False,
            range=[nn_range[0], nn_range[1]],
        ),  
            
                
        yaxis8=dict(
            domain=[0.8,1],
            anchor='x4',
            showgrid=True,
            zeroline=False,
        ),
    
        xaxis5=dict(
            domain=domain_nn,
            showgrid=True,
            zeroline=False,
        ),
       
        
    )
    
    #------------------
    # Generate figure
    #--------------------
    
    data = [trace_hist2d_nib, trace_nib,
            trace_hist2d_vv, trace_vv,
            trace_hist2d_vn, trace_vn,
            trace_hist2d_nv, trace_nv,
            trace_nn]   
    fig = go.Figure(data=data, layout=layout)
    
    return fig



### Test the function
if __name__ == "__main__":
    
    from pvctools.core.patient import PatientRecord
    from pvctools.utils.constants import DATA_ROOT_TMB_MAC, PROJECT_ROOT_TMB_MAC, COHORTS

    from pvctools.beat_analysis.viz import make_fig_beats_vs_ts_with_nib

    import os
    import pandas as pd

    import time

    cohort = 'ubc_registry'
    # record_id = 'AC5137'
    record_id = 'AC4182'
    filepath = os.path.join(DATA_ROOT_TMB_MAC,cohort, "wfdb", f"{record_id}.hea")
    pn_dir=None
    

    t0 = time.time()

    p = PatientRecord(filepath=filepath, pn_dir=pn_dir)
    p.load_hea_file()

    sampfrom=p.sample_freq*60*60*0
    sampto=p.sample_freq*60*60*1
    p.load_ann_file(sampfrom=sampfrom, sampto=sampto)
    t1 = time.time()
    print(f"Time to load annotations: {t1 - t0:.2f} seconds")
    t0 = t1
    p.process_intervals()

    t1 = time.time()
    print(f"Time to load and process data: {t1 - t0:.2f} seconds")
    t0 = t1    
    
    df_beats = p.df_beats
    df_beats['time'] = df_beats['sample']/p.sample_freq
    df_beats['rr_interval'] = df_beats['rr_interval']/p.sample_freq
    df_beats['ts_approx'] = df_beats['ts_approx']/p.sample_freq  # Convert to seconds
        
    # Call the function
    fig = make_heartprint(df_beats)