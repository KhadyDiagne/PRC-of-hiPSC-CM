# src/pvctools/data/convert_icentia_to_wfdb.py

import os
import numpy as np
import pandas as pd
import wfdb
from datetime import datetime
from pvctools.utils.constants import DATA_ROOT_TMB_MAC, map_icentia_to_wfdb


def parse_icentia_signal_file(filepath):
    """can take ~ 30 seconds for a 7-day recording"""
    metadata = {}
    signal = []

    with open(filepath, "r") as f:
        # Parse metadata
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("Voltage"):
                # Start reading signal after this line
                break
            if "," in line:
                key, value = line.split(",", 1)
                metadata[key.strip()] = value.strip()
            else:
                # For lines without comma, save as needed
                metadata.setdefault("extra_lines", []).append(line)

        # Parse signal lines as floats, streaming
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                signal.append(float(line))
            except ValueError:
                # ignore or log bad lines
                pass

    # Rename metadata keys to match WFDB format
    activation_time = metadata.get("Recording Activation Time (America/Vancouver)", "1970-01-01")
    metadata["start_date"] = datetime.strptime(activation_time.split(" ")[0], "%Y-%m-%d").date()
    metadata["start_time"] = datetime.strptime(activation_time.split(" ")[-1], "%H:%M:%S").time()
    metadata["sample_freq"] = float(
        metadata.get("Sampling Frequency")
    )  # Default to 250 Hz if not found
    metadata["num_samples"] = len(signal)

    return metadata, signal


def parse_icentia_annotation_file(filepath):

    ### Read annotation data
    with open(filepath) as fo:
        array_lines = fo.read().splitlines()
        fo.close()

    # Get metadata
    start_date = datetime.strptime(array_lines[0].split(" ")[17], "%Y-%m-%d").date()
    start_time = datetime.strptime(array_lines[0].split(" ")[18].split(".")[0], "%H:%M:%S").time()
    sample_freq = float(array_lines[1].split()[-2])

    metadata = {
        "start_date": start_date,
        "start_time": start_time,
        "sample_freq": sample_freq,
        "num_annotations": sum(1 for line in array_lines if line[0] != "#"),
    }

    samples = np.array([int(line[12:21]) for line in array_lines if line[0] != "#"])
    
    # if samples are not monotonically increasing, print the part of the array where it is not
    if not np.all(np.diff(samples) >= 0):
        non_monotonic_indices = np.where(np.diff(samples) < 0)[0]
        print(f"Samples are not monotonically increasing at indices: {non_monotonic_indices}")

    symbols = [line[26] for line in array_lines if line[0] != "#"]
    morph_vals = [line[31] for line in array_lines if line[0] != "#"]

    return samples, symbols, morph_vals, metadata


def convert_icentia_to_wfdb(
    input_filepath_annotations: str,
    output_dir: str,
    record_id: str,
    input_filepath_signals: str = None,
):
    """
    Converts a Holter annotation CSV/TXT file from Icentia format to WFDB format

    Args:
        input_filepath_annotations (str): Path to the input CSV/TXT Icentia annotation file.
        output_dir (str): Directory where the WFDB .atr file will be saved.
        record_id (str): Identifier for the record, used as the base name for the output file.
        input_filepath_signals (str, optional): Path to the input CSV signal file. If None, no signal data is saved.
    """

    os.makedirs(output_dir, exist_ok=True)

    ### Read signal data if provided
    if input_filepath_signals:
        print(f"Loading signal data from {input_filepath_signals}...")
        metadata, signals = parse_icentia_signal_file(input_filepath_signals)
        # Convert to numpy array for WFDB compatibility
        signals = np.array(signals, dtype=np.float32).reshape(
            -1, 1
        )  # Ensure shape is (samples, channels)
        print(signals.max())
        # Save the signal data as a WFDB record
        wfdb.wrsamp(
            record_name=record_id,
            fs=metadata["sample_freq"],
            units=["mV"],
            sig_name=["ECG"],
            p_signal=signals,
            fmt=["16"],  # Assuming float32 for ECG signals
            write_dir=output_dir,
            base_date=metadata["start_date"],
            base_time=metadata["start_time"],
        )
        print(f"Successfully converted signal data to WFDB format: {record_id}.dat")

    ### Read annotation data
    print(f"Loading annotation data from {input_filepath_annotations}...")
    samples, symbols, morph_vals, metadata = parse_icentia_annotation_file(
        input_filepath_annotations
    )

    # If signal data not provided, save metadata from annotations using a dummy signal
    if input_filepath_signals is None:
        wfdb.wrsamp(
            record_name=record_id,
            fs=metadata["sample_freq"],
            units=["mV"],
            sig_name=["ECG"],
            p_signal=np.array([[0.0]]),  # dummy data
            fmt=["16"],
            write_dir=output_dir,
            base_date=metadata["start_date"],
            base_time=metadata["start_time"],
        )

    # Convert Icentia symbols to WFDB symbols
    wfdb_symbols = [map_icentia_to_wfdb.get(sym, "Q") for sym in symbols]

    annotation = wfdb.Annotation(
        record_name=record_id,
        extension="atr",
        sample=samples,
        symbol=wfdb_symbols,
        aux_note=morph_vals,
        fs=metadata["sample_freq"],
    )
    # Save the annotation file
    output_filepath_base = os.path.join(output_dir, record_id)
    annotation.wrann(write_fs=True, write_dir=output_dir)

    print(f"Successfully converted annotation data to WFDB format: '{record_id}.atr'\n")


if __name__ == "__main__":

    # Convert all Icentia files to wfdb format
    cohort = "ubc_registry"    
    data_root = DATA_ROOT_TMB_MAC +"../holter_data/" + cohort + "/"
    output_base_dir = DATA_ROOT_TMB_MAC + cohort + "/"  # where to save the files
    os.makedirs(output_base_dir, exist_ok=True)

    list_record_id = sorted(
        [
            s.split("_")[0]
            for s in os.listdir(data_root + "OriginalDataFiles2024")
            if s.endswith("_annotations.txt")
        ]
    )
    
    # export list of all records as a txt file
    with open(os.path.join(output_base_dir, "RECORDS"), "w") as f:
        for record_id in list_record_id:
            f.write(f"{record_id}\n")
                
    
    # list_record_id = ['AK5869']  # For testing purposes, you can specify a single record ID
    
    for record_id in list_record_id[:]:
        input_filepath_annotations = os.path.join(
            data_root, f"OriginalDatafiles2024/{record_id}_annotations.txt"
        )
        input_filepath_signals = os.path.join(
            data_root, f"OriginalDatafiles2024ECG/{record_id}_signals.csv"
        )

        if not os.path.exists(input_filepath_signals):
            input_filepath_signals = None
            print(f"Signal file not found: {input_filepath_signals}. Skipping signal conversion.")

        try:
            convert_icentia_to_wfdb(
                input_filepath_annotations,
                output_dir=output_base_dir,
                record_id=record_id,
                input_filepath_signals=input_filepath_signals,
            )
        except Exception as e:
            print(f"Error converting {record_id}: {e}")
            continue
