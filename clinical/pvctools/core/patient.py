# src/holter_pvc_dynamics/core/patient.py

import pandas as pd
import numpy as np
import os
import json
import yaml
from pathlib import Path

from typing import Optional


from pvctools.utils.constants import DATA_ROOT_TMB_MAC, PROJECT_ROOT_TMB_MAC, WFDB_NON_BEAT_ANNOTATIONS
from pvctools.data.loader import ECGRecordLoader

from pvctools.beat_analysis.intervals import compute_rr_nib, determine_if_interpolated
from pvctools.beat_analysis.pvc_vs_nn import compute_pvc_nn_1hr, compute_pvc_nn_1min, compute_pvc_nn_30s

from pvctools.beat_analysis.ts_approx import compute_ts_approx

from pvctools.beat_analysis.viz.rr_plots import make_rr_plot, make_rr_nib_nv_plot
from pvctools.beat_analysis.viz.ecg_plots import make_ecg_plot, make_rr_ecg_plot
from pvctools.beat_analysis.viz.pvc_vs_nn import make_fig_pvc_nn_repeating
from pvctools.beat_analysis.viz.heartprint import make_heartprint
from pvctools.beat_analysis.viz.rainbow import make_rainbow_plot, make_fig_beats_vs_ts_with_nib
from pvctools.beat_analysis.viz.ridgleplot import make_ridgeplot_ci_distributions
from pvctools.beat_analysis.viz.prc import make_prc_plot

from pvctools.utils.helpers import filter_df_by_sample

# make_beat_type_pie, make_morphology_pie, make_nib_barplot

class PatientRecord:
    """
    Represents a single Holter ECG recording, encapsulating its data,
    metadata, and analysis results.
    """

    def __init__(self,
                record_id: str,
                cohort: str,
                remote: bool = False,
                data_root: Optional[str] = None,
                df_beats: Optional[pd.DataFrame] = None,
                sample_freq: Optional[int] = None,
                patient_id: Optional[str] = None,
                update_mislabels: bool = False,
                remove_non_beat_annotations: bool = True,
                verbose: int = 1):

        """
        Initializes a PatientRecord object.

        Provide exactly one source:
        - `df_beats`: Manual annotations (source="manual")
        - `remote=True`: Load remotely from Physionet (source="remote")
        - Neither of the above: Load locally from file (source="file")        
       
        Args:
            record_id: Unique identifier for the recording (e.g., 'AC5137').
            cohort: Cohort name (e.g., 'ubc_registry').
            remote: Whether to load data remotely (Physionet).
            data_root: Root directory for local data files (if remote is False).
            df_beats: DataFrame containing beat annotations.
            sample_freq: Sampling frequency of the recording (e.g., 250 Hz).
            patient_id: Unique identifier for the patient.
            update_mislabels: Whether to update mislabeled beats.
            remove_non_beat_annotations: Whether to remove non-beat annotations.
            verbose: Verbosity level (0=silent, 1=basic, 2=detailed).       
       
        """
        
        
        ### Checks
        
        # Validate data source
        if sum([df_beats is not None, remote]) > 1:
            raise ValueError("Specify only one source: df_beats OR remote=True OR file mode.")
        
        if df_beats is not None:
            self.source = "manual"

        elif remote:
            self.source = "remote"
        else:
            self.source = "file"     
            if data_root is None:
                raise ValueError("In file mode, data_root must be provided.")   
    
        # Store metadata
        self.record_id = record_id
        self.cohort = cohort
        self.remote = remote
        self.data_root = data_root
        self.df_beats = df_beats
        self.signal = None
        self.df_pvc_nn = None
        self.info = {
            "record_id": record_id,
            "patient_id": patient_id,
            "sample_freq": sample_freq,
            "cohort": cohort
        }
        self.update_mislabels = update_mislabels
        self.remove_non_beat_annotations = remove_non_beat_annotations
        self.verbose = verbose
        
        # Initialize loader if source is not manual
        if self.source != "manual":
            self._loader = ECGRecordLoader(
                record_id=record_id,
                cohort=cohort,
                remote=remote,
                data_root=data_root,
                verbose=verbose,
            )
        else:
            self._loader = None
        
        if verbose > 0:
            print(f"[PatientRecord] Initialized {record_id} in {self.source} mode.")


    def load_hea_file(self):
        """
        Load metadata from a wfdb header file
        """

        info = self._loader.load_header()
        self.info.update(info)
        if self.verbose >= 1:
            print(f"Loaded header data for record: {self.info.get('record_id', 'N/A')}")
    
    def _update_mislabels(self):
        yaml_path = Path(__file__).resolve().parent.parent / "data" / "mislabels.yaml"
        with open(yaml_path) as f:
            mislabels = yaml.safe_load(f)

        entries = mislabels.get(self.info['cohort'], {}).get(self.info['record_id'], [])
        for beat in entries:
            if self.verbose >= 1:
                print(f"Updating mislabeled beat: {beat['sample']} -> {beat['true_label']}")
            self.df_beats.loc[self.df_beats['sample'] == beat["sample"], 'beat_type'] = beat["true_label"]

    def _remove_non_beat_annotations(self):
        """
        Removes non-beat annotations from the DataFrame.
        Non-beat annotations are defined as those with beat_type in WFDB_NON_BEAT_ANNOTATIONS.
        """
        if self.df_beats is not None:
            len_before = len(self.df_beats)
            self.df_beats = self.df_beats[~self.df_beats["beat_type"].isin(WFDB_NON_BEAT_ANNOTATIONS)].reset_index(drop=True)
            len_after = len(self.df_beats)
            if self.verbose >= 1:
                print('Removed {} non-beat annotations from DataFrame for record: {}'.format(len_before - len_after, self.info.get('record_id', 'N/A')))




    def load_ann_file(self, sampfrom=0, sampto=None):
        """
        Loads the annotation file associated with this record.
        Args:
            sampfrom (int): Starting sample index for loading annotations
            sampto (int): Ending sample index for loading annotations
        """
        self.sampfrom_ann = sampfrom
        self.sampto_ann = sampto
        
        self.df_beats = self._loader.load_annotations(sampfrom=sampfrom, sampto=sampto)
        
        if self.verbose>=1:
            print(f"Loaded annotation data for record: {self.info.get('record_id', 'N/A')} from {sampfrom} to {sampto if sampto is not None else 'end'} samples")
            
        # Update mislabels if requested
        if self.update_mislabels:
            if not self.info.get("cohort") or not self.info.get("record_id"):
                raise ValueError("Cannot update mislabeled beats without cohort and record_id.")
            self._update_mislabels()

        # Remove non-beat annotations if requested
        if self.remove_non_beat_annotations:
            self._remove_non_beat_annotations()


    

    def load_dat_file(self, sampfrom=0, sampto=None):
        """
        Loads the data file associated with this record.
        Args:
            sampfrom (int): Starting sample index for loading data
            sampto (int): Ending sample index for loading data
        Returns:
            None if the data file does not exist or if the signal length is 1 or less.
            Otherwise, loads the data into self.signal.
        """
        
        self.signal = self._loader.load_signal(sampfrom=sampfrom, sampto=sampto)
        self.sampfrom_ecg = sampfrom
        self.sampto_ecg = sampto
        
        if self.signal is None:
            print(f"[WARNING] ECG data not loaded for record: {self.info.get('record_id', 'N/A')}")
                 
        else:
            if self.verbose>=1:
                print(f"Loaded ECG data for record: {self.info.get('record_id', 'N/A')} from {sampfrom} to {sampto if sampto is not None else 'end'} samples")
           
           
           
           


    def process_intervals(self):
        """
        Processes intervals:
            - Computes RR intervals
            - Computes NIB values
            - Determines which PVCs are interpolated
            - Computes ts approximation
        Modifies self.df_beats in place to include the following new columns
            - rr_interval
            - rr_interval_type
            - nib
            - ts_approx
            - is_interpolated

        """

        if self.df_beats is None or self.df_beats.empty:
            print(
                f"No beat data available for {self.info.get('record_id', 'N/A')}. Cannot compute RR intervals and NIB values."
            )
            return

        # Call the compute_rr_nib function to process the DataFrame
        self.df_beats = compute_rr_nib(self.df_beats)
        if self.verbose>=1:
            print(f"Computed RR intervals and NIB values for record: {self.info.get('record_id', 'N/A')}")
        
        # Determine which PVCs are interpolated
        self.df_beats = determine_if_interpolated(self.df_beats)
        if self.verbose>=1:
            print(f"Determined interpolated beats for record: {self.info.get('record_id', 'N/A')}")

        # Call the compute_ts_approx function to process the DataFrame
        self.df_beats = compute_ts_approx(self.df_beats)
        if self.verbose>=1:
            print(f"Computed ts approximation for record: {self.info.get('record_id', 'N/A')}")


    def compute_pvc_nn(self, window="1hr"):
        """
        Computes the PVC statistics as a function of NN over a window of a given size
        """
        
        if self.df_beats is None or self.df_beats.empty:
            print(
                f"No beat data available for {self.info.get('record_id', 'N/A')}. Cannot compute PVC vs NN analysis."
            )
            return

        # Compute PVC vs NN
        if window=="1hr":
            self.df_pvc_nn = compute_pvc_nn_1hr(self.df_beats, self.sample_freq)
            if self.verbose>=1:
                print(f"Computed PVC vs NN analysis over 1 hr window for record: {self.info.get('record_id', 'N/A')}")
        elif window=="1min":
            self.df_pvc_nn = compute_pvc_nn_1min(self.df_beats, self.sample_freq)
            if self.verbose>=1:
                print(f"Computed PVC vs NN analysis over 1 min window for record: {self.info.get('record_id', 'N/A')}")
        elif window=="30s":
            self.df_pvc_nn = compute_pvc_nn_30s(self.df_beats, self.sample_freq)
            if self.verbose>=1:
                print(f"Computed PVC vs NN analysis over 30 s window for record: {self.info.get('record_id', 'N/A')}")
        else:
            raise ValueError("Invalid window size. Use '1hr', '1min', or '30s'.")
                
    def compute_beat_stats(self):
        """
        Returns basic statistics about the beats in this record and updates the info dictionary.
        """
        if self.df_beats is None or self.df_beats.empty:
            print(
                f"No beat data available for {self.info.get('record_id', 'N/A')}. Cannot compute beat statistics."
            )
            return

        beat_counts = self.df_beats["beat_type"].value_counts()
        self.info["beat_types"] = sorted(beat_counts.index)

        # Count total numbers for each type of beat
        for ann in ["N", "V", "S", "Q"]:
            if ann not in beat_counts.index:
                self.info[ann] = 0
            else:
                self.info[ann] = int(beat_counts[ann])

        # Count total classified beats
        total_beats = 0
        for label in ["N", "V", "S"]:
            if label in beat_counts.index:
                total_beats += beat_counts[label]

        # Proportion of PVCs
        if "V" not in beat_counts.index:
            prop_v = 0
        else:
            prop_v = float(beat_counts["V"] / total_beats)

        # Proportion of PACs
        if "S" not in beat_counts.index:
            prop_s = 0
        else:
            prop_s = float(beat_counts["S"] / total_beats)

        # Fraction of data points that are noise labels
        if "O" not in beat_counts.index:
            prop_o = 0
        else:
            prop_o = float(beat_counts["O"] / len(self.df_beats))

        self.info["prop_v"] = prop_v
        self.info["prop_s"] = prop_s
        self.info["prop_o"] = prop_o

        # Count each type of morphology
        morph_counts = self.df_beats["aux"].value_counts()
        # Drop morphology 0 (not a PVC)
        if "0" in morph_counts.index:
            morph_counts = morph_counts.drop("0")
        self.info["morph_types"] = list(morph_counts.sort_index().index.values)
        self.info["morph_counts"] = [int(count) for count in morph_counts.sort_index().values]

        # Number of PVCs that are interpoalted
        if "is_interpolated" in self.df_beats.columns:
            num_interpolated = self.df_beats["is_interpolated"].sum()
            self.info["num_interpolated"] = int(num_interpolated)

    def compute_interval_stats(self):
        """
        Computes statistics on RR intervals and NIB values.
        Updates the info dictionary.

        """
        if self.df_beats is None or self.df_beats.empty:
            print(
                f"No beat data available for {self.info.get('record_id', 'N/A')}. Cannot compute interval statistics."
            )
            return

        # Stats on coupling interval
        interval_type = "NV"
        nv_mean = float(
            self.df_beats[self.df_beats["rr_interval_type"] == interval_type]["rr_interval"].mean()
            / self.sample_freq
        )
        nv_std = float(
            self.df_beats[self.df_beats["rr_interval_type"] == interval_type]["rr_interval"].std()
            / self.sample_freq
        )

        self.info["nv_mean"] = nv_mean
        self.info["nv_std"] = nv_std


        # Get NIB counts (only count once e.g. [3,3,3,3] is one count of NIB 3)
        nib_counts = self.df_beats["nib"].value_counts()

        for idx in range(10):
            if idx in nib_counts.index:
                num_nib = nib_counts[idx] / (idx + 1)
                self.info[f"nib_{idx}"] = int(num_nib)
            else:
                self.info[f"nib_{idx}"] = 0

    def save_metadata(self, filename):
        """
        Saves the metadata stored in self.info to a JSON file.

        Args:
            filename (str): Path to save the metadata file.
        """
        path_out = os.path.abspath(filename)
        os.makedirs(os.path.dirname(path_out), exist_ok=True)

        with open(path_out, "w", encoding="utf-8") as f:
            json.dump(self.info, f, indent=4, ensure_ascii=False)

        print(f"[INFO] Metadata saved to: {path_out}")

    #-----------
    ### Plot methods
    #-----------
    def make_rr_plot(self, plotfrom=None, plotto=None, time_unit="s", **kwargs):
        
        # Convert to time unit
        if time_unit == "s":
            samples_per_unit = self.sample_freq
        elif time_unit == "min":
            samples_per_unit = self.sample_freq * 60
        elif time_unit == "hr":
            samples_per_unit = self.sample_freq * 3600
        else:
            raise ValueError("Invalid time unit. Use 's', 'min', or 'hr'.")


        if self.df_beats is None or self.df_beats.empty:
            # Make empty plot from sampfrom to sampto
            df_plot = pd.DataFrame(columns=["time", "rr_interval", "rr_interval_type","aux", "is_interpolated", "nib"])
            fig = make_rr_plot(df_plot)
            fig.update_layout(title=f"RR Intervals for {self.record_id}")
            fig.update_xaxes(title=f"Time ({time_unit})", 
                             range=[self.sampfrom_ann/samples_per_unit,
                                    self.sampto_ann/samples_per_unit],
            )
            fig.update_yaxes(title="RR Interval", range=[0,2])
            return fig
            
        # Get plot data and filter by sample range if provided
        df_plot = self.df_beats.copy()
        df_plot = filter_df_by_sample(df_plot, sampfrom=plotfrom, sampto=plotto)
        
        # If "aux" not in columns, set to zero
        if "aux" not in df_plot.columns:
            df_plot["aux"] = 0


        df_plot["time"] = df_plot["sample"] / samples_per_unit

        # Convert RR interval and ts_approx to seconds
        df_plot["rr_interval"] = df_plot["rr_interval"] / self.sample_freq
        df_plot["ts_approx"] = df_plot["ts_approx"] / self.sample_freq

        fig = make_rr_plot(df_plot, **kwargs)
        fig.update_layout(title=f"RR Intervals for {self.record_id}")
        fig.update_xaxes(title=f"Time ({time_unit})")
        fig.update_yaxes(title="RR Interval")

        return fig

    def make_rr_ecg_plot(self, plotfrom=None, plotto=None, time_unit="s", **kwargs):
        """
        Makes a grid plot with RR intervals in top panel and ECG in bottom panel
        Assumes that load_ann_file and load_dat_file have been called
        
        Args:
            plotfrom (int): Starting sample index for the plot. If None, use the range already loaded.
            plotto (int): Ending sample index for the plot. If None, use the range already loaded.
            time_unit (str): Time unit for the x-axis ('s', 'min', or 'hr')
            **kwargs: Additional arguments to pass to the plotting function.
        """
        
        # Convert to time unit
        if time_unit == "s":
            samples_per_unit = self.sample_freq
        elif time_unit == "min":
            samples_per_unit = self.sample_freq * 60
        elif time_unit == "hr":
            samples_per_unit = self.sample_freq * 3600
        else:
            raise ValueError("Invalid time unit. Use 's', 'min', or 'hr'.")

        # Prepare DataFrame for RR intervals
        df_beats = self.df_beats.copy()
        df_beats = filter_df_by_sample(df_beats, sampfrom=plotfrom, sampto=plotto)
        time_vector = df_beats['sample'] / samples_per_unit
        df_beats['time'] = time_vector
        df_beats['rr_interval'] = df_beats['rr_interval'] / self.sample_freq
        df_beats['ts_approx'] = df_beats['ts_approx'] / self.sample_freq
        
        # # If self.signal is None, load data. Else slice the signal
        # if self.signal is None:
        #     self.load_dat_file(sampfrom=plotfrom, sampto=plotto)
        # else:
        
        # If no signal data, make empty dataframe
        if self.signal is None:
            print("No ECG data loaded.")
            df_signal = pd.DataFrame()
            df_signal['time'] = np.arange(self.sampfrom_ann, self.sampto_ann) / samples_per_unit
            df_signal['signal'] = np.nan  # Placeholder for signal data
            df_signal['channel'] = np.nan
 
        # Slice the signal to within plot range
        if self.signal is not None:
            self.signal = self.signal[plotfrom:plotto]
        
            # Prepare DataFrame for signal data
            df_signal = pd.DataFrame()
            time_vector = np.arange(self.sampfrom_ecg, self.sampto_ecg) / samples_per_unit
            df_signal['time'] = time_vector
            for channel_idx, channel_data in enumerate(self.signal.T):
                df_signal[f'signal_{channel_idx}'] = channel_data
            df_signal = df_signal.melt(
                id_vars=['time'],
                var_name='channel',
                value_name='signal'
            )
        
        # Create the plot
        fig = make_rr_ecg_plot(df_beats, df_signal, **kwargs)
        fig.update_layout(title=f"ECG Signal for {self.record_id}")
        
        # get number of rows and cols
        rows, _cols = fig._get_subplot_rows_columns()
        fig.update_xaxes(title=f"Time ({time_unit})", row=rows[-1])
        
        return fig


    def make_ecg_plot(self, plotfrom=None, plotto=None, time_unit="s", subplots=False,
                      reset_time=False):
        """
        Makes a plot of the ECG signal.
        
        Args:
            plotfrom (int): Starting sample index for the plot
            sampto (int): Ending sample index for the plot
            time_unit (str): Time unit for the x-axis ('s', 'min', or 'hr')
            subplots: bool: If True, create subplots for each channel. Default is False.
            reset_time: bool: If True, reset the time to start from 0. Default is False.
        """
        
        # Convert to time unit
        if time_unit == "s":
            samples_per_unit = self.sample_freq
        elif time_unit == "min":
            samples_per_unit = self.sample_freq * 60
        elif time_unit == "hr":
            samples_per_unit = self.sample_freq * 3600
        else:
            raise ValueError("Invalid time unit. Use 's', 'min', or 'hr'.")

        # If no signal data, make empty fig
        if self.signal is None or len(self.signal)<=1:
            print("No ECG data loaded.")
            df_signal = pd.DataFrame(columns=['time', 'signal', 'channel'])
            fig = make_ecg_plot(df_signal)
            fig.update_layout(title=f"ECG Signal for {self.record_id}")
            fig.update_xaxes(title=f"Time ({time_unit})",
                                range=[self.sampfrom_ecg/samples_per_unit,
                                        self.sampto_ecg/samples_per_unit],
                )
            return fig
            
        # Slice the signal to within plot range
        self.signal = self.signal[plotfrom:plotto]
    
        # Prepare DataFrame for signal data
        df_signal = pd.DataFrame()
        time_vector = np.arange(self.sampfrom_ecg, self.sampto_ecg) / samples_per_unit
        df_signal['time'] = time_vector
        for channel_idx, channel_data in enumerate(self.signal.T):
            df_signal[f'signal_{channel_idx}'] = channel_data
        df_signal = df_signal.melt(
            id_vars=['time'],
            var_name='channel',
            value_name='signal'
        )

        fig = make_ecg_plot(df_signal, subplots, reset_time)
        fig.update_layout(title=f"ECG Signal for {self.record_id}")
        if subplots:
            fig.update_xaxes(title=f"Time ({time_unit})", row=1, col=1)
        else:
            fig.update_xaxes(title=f"Time ({time_unit})")
        
        return fig


    def make_rr_nib_nv_plot(self, plotfrom=None, plotto=None, time_unit="s", nib_range=[0, 10], nv_range=[0.2, 1.2], nv_bins=20):
        
        df_plot = self.df_beats.copy()
        df_plot = filter_df_by_sample(df_plot, sampfrom=plotfrom, sampto=plotto)
        
        # Convert to time unit
        if time_unit == "s":
            samples_per_unit = self.sample_freq
        elif time_unit == "min":
            samples_per_unit = self.sample_freq * 60
        elif time_unit == "hr":
            samples_per_unit = self.sample_freq * 3600
        else:
            raise ValueError("Invalid time unit. Use 's', 'min', or 'hr'.")

        df_plot["time"] = self.df_beats["sample"] / samples_per_unit

        # Convert RR interval and ts_approx to seconds
        df_plot["rr_interval"] = self.df_beats["rr_interval"] / self.sample_freq
        df_plot["ts_approx)"] = self.df_beats["ts_approx"] / self.sample_freq

        fig = make_rr_nib_nv_plot(df_plot, nib_range=nib_range, nv_range=nv_range, nv_bins=nv_bins)
        fig.update_layout(title=f"RR Intervals for {self.record_id}")
        fig.update_xaxes(title=f"Time ({time_unit})", row=1)
        fig.update_yaxes(title="RR Interval (s)", row=1)
        
        return fig


    def make_heartprint(self, plotfrom=None, plotto=None, **kwargs):
        """
        Creates a heartprint plot for the patient record.
        
        Args:
            plotfrom (int): Starting sample index for the plot. If None, use the range already loaded.
            sampto (int): Ending sample index for the plot. If None, use the range already loaded.
            **kwargs: Additional arguments to pass to the plotting function.
        """
        
        df_plot = self.df_beats.copy()
        df_plot = filter_df_by_sample(df_plot, sampfrom=plotfrom, sampto=plotto)

        df_plot["time"] = df_plot["sample"] / self.sample_freq
        df_plot["rr_interval"] = df_plot["rr_interval"] / self.sample_freq
        df_plot["ts_approx"] = df_plot["ts_approx"] / self.sample_freq
        
        fig = make_heartprint(df_plot, **kwargs)
        fig.update_layout(title=f"Heartprint for {self.record_id}")
        
        return fig

    def make_fig_beats_vs_ts_with_nib(self, plotfrom=None, plotto=None, **kwargs):       
        df_plot = self.df_beats.copy()
        df_plot = filter_df_by_sample(df_plot, sampfrom=plotfrom, sampto=plotto)
        df_plot['ts_approx'] = df_plot['ts_approx'] / self.sample_freq
        fig = make_fig_beats_vs_ts_with_nib(df_plot, **kwargs)
        fig.update_layout(title=f"Record {self.record_id}: Number of beats at each NIB as a function of ts approximation")
        return fig

    def make_rainbow_plot(self,plotfrom=None, plotto=None, **kwargs):
        """
        Creates a rainbow plot of beats vs ts approximation.
        Args:
            **kwargs: Additional arguments to pass to the plotting function.
        """
        df_plot = self.df_beats.copy()
        df_plot = filter_df_by_sample(df_plot, sampfrom=plotfrom, sampto=plotto)
        df_plot['ts_approx (s)'] = df_plot['ts_approx'] / self.sample_freq
        df_plot['time (s)'] = df_plot['sample'].values / self.sample_freq

        fig = make_rainbow_plot(df_plot, **kwargs)
        fig.update_layout(title=f"Rainbow Plot for {self.record_id}")
        return fig


    def make_fig_pvc_nn_repeating(self, window='1min', **kwargs):
        """
        Creates a scatter plot of PVC count vs NN avg
        with color denoting repeating NIB sequence
        and gray denoting non-repeating NIB sequence.
                
        Args:
            window (str): Time window for averaging NN intervals. Can be '1min' or '30s'
            **kwargs: Additional arguments to pass to the plotting function.
        """
        
        print(f"Creating PVC vs NN plot for {self.record_id} with window: {window}")
        # If df_pvc_nn does not yet exist
        if self.df_pvc_nn is None:
            print('Computing PVC vs NN for record:', self.record_id)
            if window=='1min':
                self.df_pvc_nn = compute_pvc_nn_1min(self.df_beats, self.sample_freq)
            elif window=='30s':
                self.df_pvc_nn = compute_pvc_nn_30s(self.df_beats, self.sample_freq)
        
        fig = make_fig_pvc_nn_repeating(self.df_pvc_nn, **kwargs)
        fig.update_layout(title=f"{self.record_id}: PVC vs NN using window {window}")
        
        return fig


    def make_ridgeplot_ci_distributions(self, plotfrom=None, plotto=None, use_dominant_morph=False, return_scatter=False):
        """
        Creates a ridgeplot of the coupling interval (CI) distributions
        Args:
            use_dominant_morph (bool): If True, uses the dominant morphology for each beat type.
                                       If False, uses all morphologies.
            return_scatter (bool): If True, returns a scatter plot of the 5th percentile of CI and regression stats
            
        Returns:
            fig_ridgeplot (plotly.graph_objects.Figure): Ridgeplot of CI distributions
            fig_scatter (plotly.graph_objects.Figure): Scatter plot of 5th percentile of CI
            slope (float): Slope of the linear regression line
            intercept (float): Intercept of the linear regression line
            r2 (float): R-squared value of the linear regression
            
        
        """
                
        df_plot = self.df_beats.copy()
        df_plot = filter_df_by_sample(df_plot, sampfrom=plotfrom, sampto=plotto)

        df_plot['ts_approx'] = df_plot['ts_approx'] / self.sample_freq
        df_plot['rr_interval'] = df_plot['rr_interval'] / self.sample_freq
        
        
        fig_ridgeplot, fig_scatter, slope, intercept, r2 = make_ridgeplot_ci_distributions(df_plot, use_dominant_morph=use_dominant_morph)

        fig_ridgeplot.update_layout(title=f"{self.record_id}: Ridgeplot of CI")
        fig_scatter.update_layout(title= f"{self.record_id}: 5th percentile of CI")
        
        if return_scatter:
            return fig_ridgeplot, fig_scatter, slope, intercept, r2
        else:
            return fig_ridgeplot
    
    
    def make_prc_plot(self, plotfrom=None, plotto=None, **kwargs):
        """
        Construct a PRC plot for the patient record.
        
        """
        
        df_beats = self.df_beats.copy()
        df_beats = filter_df_by_sample(df_beats, sampfrom=plotfrom, sampto=plotto)

        # Convert cols to seconds
        df_beats['rr_interval'] = df_beats['rr_interval'] / self.sample_freq
    
        fig = make_prc_plot(df_beats, **kwargs)
        fig.update_layout(title=f"PRC Plot for {self.record_id}")
        
        return fig
        
        
        
        
        
    
    ### Properties to access metadata and statistics ###


    @property
    def patient_id(self):
        """
        Returns the patient ID associated with this record.
        """
        return self.info.get("patient_id", None)

    @property
    def sample_freq(self):
        """
        Returns the sample frequency of the recording.
        """
        return self.info.get("sample_freq", None)

    @property
    def prop_v(self):
        return self.info.get("prop_v", "N/A")

    @property
    def df_signal(self):
        """
        Returns the ECG signal as a DataFrame with columns ['sample', 'channel', 'signal'].
        """
        if self.signal is None:
            return None
        
        df_signal = pd.DataFrame()
        sample_vector = np.arange(self.sampfrom_ecg, self.sampto_ecg)
        df_signal['sample'] = sample_vector
        for channel_idx, channel_data in enumerate(self.signal.T):
            df_signal[f'signal_{channel_idx}'] = channel_data
        df_signal = df_signal.melt(
            id_vars=['sample'],
            var_name='channel',
            value_name='signal'
        )
        return df_signal





# Test class and methods
if __name__ == "__main__":
    
    from pvctools.utils.constants import DATA_ROOT_TMB_MAC, PROJECT_ROOT_TMB_MAC, COHORTS
    import os
    import pandas as pd

    import time
    t0 = time.time()

    cohort = 'ubc_registry'
    record_id = 'AC5137'
    filepath = os.path.join(DATA_ROOT_TMB_MAC,cohort, "wfdb", f"{record_id}.hea")
    pn_dir=None

    p = PatientRecord(filepath=filepath, pn_dir=pn_dir)
    p.load_hea_file()

    sampfrom=int(p.sample_freq*60*60*30.5)
    sampto=int(p.sample_freq*60*60*30.53)
    p.load_ann_file(sampfrom=sampfrom, sampto=sampto)
    p.load_dat_file(sampfrom=sampfrom, sampto=sampto)
    p.process_intervals()
    t1 = time.time()
    print(f"Time to load and process data: {t1 - t0:.2f} seconds")
    t0 = t1

    fig_ecg = p.make_ecg_plot(plotfrom=sampfrom, plotto=sampto, time_unit='s')
    fig_ecg.show()
    # fig_rr_ecg = p.make_rr_ecg_plot(time_unit='hr')
    # fig_rr_ecg.show()
        
