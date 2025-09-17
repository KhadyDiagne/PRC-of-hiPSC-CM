# src/holter_pvc_dynamics/data/loader.py

import os
import numpy as np
import pandas as pd
import wfdb
from datetime import datetime

from pathlib import Path

from pvctools.utils.constants import DATA_ROOT_TMB_MAC, COHORTS


class ECGRecordLoader:
    def __init__(self, record_id, cohort, remote=True, data_root=None, verbose=1):
        """
        Args:
            record_id: e.g. 'AC4182', '100'
            cohort: e.g., 'mitdb', 'ubc_registry'
            remote: If True, fetch from PhysioNet. If False, check local files.
            data_root: Where to look for local files
            verbose: Verbosity level for logging (default is 1, higher means more verbose)
        """
        
        if cohort not in COHORTS:
            raise ValueError(f"Unknown cohort: {cohort}")

        self.record_id = record_id
        self.cohort = cohort
        self.remote = remote
        self.cohort_info = COHORTS[cohort]
        self.verbose=verbose
        
        self.metadata=None
        
        # Resolve base data root
        base_root = (
            Path(data_root).expanduser().resolve()
            if data_root
            else self.cohort_info.get("data_root")
        )

        if not remote:
            if base_root is None:
                raise ValueError(f"No local data_root defined for cohort '{cohort}'")
            self.local_path = base_root / self.cohort / self.record_id
        else:
            self.local_path = None
            path_fn = self.cohort_info.get("path_fn", lambda rid: Path(rid))
            self.pn_dir = self.cohort_info.get("pn_dir") / path_fn(record_id)
           
    
    def load_header(self):
        """
        Load wfdb header file.
        Returns the metadata in a dict.
        """
        if not self.remote:
            header =  wfdb.rdheader(str(self.local_path))
            if self.verbose >=1:
                print(f"Loading header for record {self.record_id} from local path: {self.local_path}")
        else:
            header =  wfdb.rdheader(str(self.record_id), pn_dir=str(self.pn_dir))
            if self.verbose >=1:
                print(f"Loading header for record {self.record_id} from PhysioNet dataset: {self.cohort}")

        metadata = {
            "record_id": header.record_name,
            "start_date": header.base_date.strftime("%Y-%m-%d") if header.base_date else None,
            "start_time": header.base_time.strftime("%H:%M:%S") if header.base_time else None,
            "sample_freq": header.fs,
            "n_sig": header.n_sig,
            "sig_len": header.sig_len,
        }
        
        self.metadata = metadata

        return metadata
           
           
           
            
    
    def load_signal(self, sampfrom=0, sampto=None):
        """
        Load signal data between sampfrom and sampto, safely handling
        cases where the requested indices are out of range.
        
        Args:
            sampfrom (int): Starting sample index for reading data.
            sampto (int, optional): Ending sample index for reading data. 
                                    If None, reads to the end of the file.

        Returns:
            np.ndarray: 2D array of shape (num_samples, num_channels)
        """        
        
        if self.metadata is None:
            self.load_header()
                    
        # If sampfrom is larger than signal length, return empty record
        if sampfrom >= self.metadata['sig_len']:
            return None

        if not self.remote:
            record = wfdb.rdrecord(self.local_path, sampfrom=sampfrom, sampto=sampto)
            if self.verbose >=1:
                print(f"Loading record {self.record_id} from local path: {self.local_path}")

        else:
            record =  wfdb.rdrecord(self.record_id, pn_dir=str(self.pn_dir), sampfrom=sampfrom, sampto=sampto)
            if self.verbose >=1:
                print(f"Loading record {self.record_id} from PhysioNet dataset: {self.cohort}")
        return record.p_signal
    
    
    def load_annotations(self, sampfrom=0, sampto=None):
        """
        Loads wfdb annotation file and returns its content as a pd.DataFrame.
        Annotation file could be a .atr file or a .ari file
        .atr are audited annotations
        .ari are un-audited annotations

        Args:
            sampfrom (int): Starting sample index for reading annotations.
            sampto (int, optional): Ending sample index for reading annotations. If None, reads to the end of the file.

        Returns:
            pd.DataFrame: DataFrame containing the annotations with columns for sample, type, and morphology.
        """
        
        if not self.remote:
            ann = wfdb.rdann(str(self.local_path), extension="atr", sampfrom=sampfrom, sampto=sampto)
            if self.verbose >= 1:
                print(f"Loading annotations for record {self.record_id} from local path: {self.local_path}")
            
        else:
            if self.verbose >= 1:
                print(f"Loading annotations for record {self.record_id} from PhysioNet dataset: {self.cohort}")
            # First try loading an atr file, if it exists
            try:
                ann = wfdb.rdann(str(self.record_id), extension="atr", pn_dir=str(self.pn_dir), sampfrom=sampfrom, sampto=sampto)
            except Exception as e1:
                try:
                    ann = wfdb.rdann(str(self.record_id), extension="ari", pn_dir=str(self.pn_dir), sampfrom=sampfrom, sampto=sampto)
                except Exception as e2:
                    raise ValueError(f"Could not load annotations for record {self.record_id}: {e1} or {e2}")
        
        # Create DataFrame from annotations
        df_beats = pd.DataFrame(
            {
                "sample": ann.sample,
                "beat_type": ann.symbol,
                "aux": ann.aux_note if ann.aux_note is not None else [None] * len(ann.sample),
            }
        )

        return df_beats
            


    def summary(self):
        return {
            "record_id": self.record_id,
            "cohort": self.cohort,
            "remote": self.remote,
            "path": str(self.local_path),
            **self.load_header()
        }


    @staticmethod
    def get_available_records(cohort: str, remote=True, data_root=None):
        """
        Get list of available record names from either:
        - Local dataset (based on .hea files), or
        - Remote PhysioNet dataset (via wfdb.get_record_list)

        Args:
            cohort (str): e.g., 'mitdb'
            remote (bool): If True, fetch from PhysioNet. If False, check local files.
            data_root (Path or str): Local root data directory

        Returns:
            List[str]: List of record names
        """
        
        this_dir = Path(__file__).parent
        
        if cohort not in COHORTS:
            raise ValueError(f"Unknown cohort: {cohort}")

        cohort_info = COHORTS[cohort]
                
        if remote: 
            if cohort=='icentia11k':
                # Special case for Icentia 11k, which uses a different structure
                # Record names with >5% PVCs are  listed in csv file
                records_file = this_dir / "icentia11k_greater_5percent_pvc.csv"
                with open(records_file, "r") as f:
                    lines = f.read().splitlines()
                    records = [line.split(',')[0] for line in lines[1:] if line.strip()]
                    record_segments = [f"p{int(record):05d}_s{segment:02d}" for record in records for segment in range(50)]
                    # return sorted(records, key=cohort_info.get("sort_key"))
                    return record_segments
                
            if cohort=='wearable-exercise-frailty':
                physionet_records = wfdb.get_record_list(cohort_info.get("pn_dir"))
                # just keep ecg files and extract record id
                records = [s.split('/')[-1] for s in physionet_records if s.endswith('_ecg')]
                # return sorted(records, key=cohort_info.get("sort_key"))
                return records

            
            if cohort=='shdb-af':
                # Load record names
                records_file = this_dir / "shdb_af_records.txt"
                with open(records_file, "r") as f:
                    records = f.read().splitlines()
                    # return sorted(records, key=cohort_info.get("sort_key"))
                    return records
                
            if cohort=='cpsc2021':
                physionet_records = wfdb.get_record_list(cohort_info.get("pn_dir"))
                # just load records in trainingset I
                records = [s.split('/')[-1] for s in physionet_records if s.startswith('Training_set_I/')]
                # return sorted(records, key=cohort_info.get("sort_key"))
                return records
            
            # For other cohorts, use wfdb to get record list
            records = wfdb.get_record_list(cohort_info.get("pn_dir"))
            # return sorted(records, key=cohort_info.get("sort_key"))
            return records

        else:
            dataset_path = Path(data_root).expanduser().resolve() / cohort
            if not dataset_path.exists():
                print(f"Local dataset path does not exist: {dataset_path}")
                return []
            # Locate RECORDS file
            records_file = dataset_path / "RECORDS"
            if records_file.exists():
                with open(records_file, "r") as f:
                    records = f.read().splitlines()
                    # return sorted(records, key=cohort_info.get("sort_key"))
                    return records
            else:
                print(f"No RECORDS file found in {dataset_path}")
                return []
                
        
    


if __name__ == "__main__":
    
    #### Example usage of local databases
    
    # data_root = DATA_ROOT_TMB_MAC
    # cohort='ubc_registry'
    # record_id = 'AC5137'  # Example record name
    # remote=False
    # sampto_ecg = 10_000
    
    # data_root = DATA_ROOT_TMB_MAC
    # cohort='cornell_registry'
    # record_id = '03'  # Example record name
    # remote=False 
    # sampto_ecg = None   

    
    #### Example usage of  Physionet databases
    
    data_root = DATA_ROOT_TMB_MAC
    cohort='mitdb'
    record_id = '100'  # Example record name
    remote=True
    sampto_ecg = 1000  # Limit to first 1000 samples for testing
    
    data_root = DATA_ROOT_TMB_MAC
    cohort='sddb'
    record_id = '30'  # Example record name
    remote=True
    sampto_ecg= 1000  # Limit to first 1000 samples for testing

    # data_root = DATA_ROOT_TMB_MAC
    # cohort = "icentia11k"
    # record_id = 'p00300_s10'  # Example record name
    # remote=True
    # sampto_ecg = 1000  # Limit to first 1000 samples for testing

    # data_root = DATA_ROOT_TMB_MAC
    # cohort = "ltdb"
    # record_id = '14046'  # Example record name
    # remote=True
    # sampto_ecg = 1000  # Limit to first 1000 samples for testing

    # data_root = DATA_ROOT_TMB_MAC
    # cohort = "vfdb"
    # record_id = '418'  # Example record name
    # remote=True
    # sampto_ecg = 1000  # Limit to first 1000 samples for testing

    # data_root = DATA_ROOT_TMB_MAC
    # cohort = "wearable-exercise-frailty"
    # record_id = '026_1_ecg'  # Example record name
    # remote=True
    # sampto_ecg = 1000  # Limit to first 1000 samples for testing

    # data_root = DATA_ROOT_TMB_MAC
    # cohort = "shdb-af"
    # record_id = '040'  # Example record name
    # remote=True
    # sampto_ecg = 1000  # Limit to first 1000 samples for testing

    # data_root = DATA_ROOT_TMB_MAC
    # cohort = "incartdb"
    # record_id = 'I50'  # Example record name
    # remote=True
    # sampto_ecg = 1000  # Limit to first 1000 samples for testing

    # data_root = DATA_ROOT_TMB_MAC
    # cohort = "cpsc2021"
    # record_id = 'data_41_10'  # Example record name
    # remote=True
    # sampto_ecg = 1000  # Limit to first 1000 samples for testing



    loader = ECGRecordLoader(record_id, cohort, remote = remote, data_root=data_root)
    record = loader.load_signal(sampfrom=0, sampto=sampto_ecg)
    df_beats = loader.load_annotations(sampfrom=0, sampto=None)
    header = loader.load_header()
    print(f"Signal shape: {record.p_signal.shape}")
    print(f"Annotations DataFrame:\n")
    print(df_beats.head(10))  # Display first 10 rows of annotations
    print(f"Header metadata: {header}")
    # Get list of record IDs
    list_record_id = ECGRecordLoader.get_available_records(cohort, remote=remote, data_root=data_root)
    print(list_record_id)