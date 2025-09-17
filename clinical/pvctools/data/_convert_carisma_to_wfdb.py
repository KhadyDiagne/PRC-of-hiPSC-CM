# **************************************************************************** #
#                                                                              #
#                                                         :::      ::::::::    #
#    _convert_carisma_to_wfdb.py                        :+:      :+:    :+:    #
#                                                     +:+ +:+         +:+      #
#    By: tbury <tbury>                              +#+  +:+       +#+         #
#                                                 +#+#+#+#+#+   +#+            #
#    Created: 2025/07/06 23:40:59 by tbury             #+#    #+#              #
#    Updated: 2025/08/17 21:51:45 by tbury            ###   ########.fr        #
#                                                                              #
# **************************************************************************** #


import os
import numpy as np
import pandas as pd
import wfdb
from datetime import datetime
from pvctools.utils.constants import DATA_ROOT_TMB_MAC, map_carisma_to_wfdb

def parse_carisma_annotation_file(filepath):

    df = pd.read_csv(filepath, names=["rr_interval", "symbol"], sep="\t")
    
    # Get cumulative sum of rr interval column
    df['time'] = df['rr_interval'].cumsum()
    
    metadata= {
        "sample_freq":250, # assume 250 Hz sampling rate
        "num_annotations": len(df),
    }
    
    df['sample'] = df['time'] * metadata["sample_freq"] # convert time to samples
    df['sample'] = df['sample'].astype(int)  # Ensure sample is integer type
    
    samples = df["sample"].values
    symbols = df["symbol"].values

    return samples, symbols, metadata


def convert_carisma_to_wfdb(
    input_filepath_annotations: str,
    output_dir: str,
    record_id: str,
    input_filepath_signals: str = None,
):
    """
    Converts a Holter annotation CSV/TXT file from CARISMA recording to WFDB format

    Args:
        input_filepath_annotations (str): Path to the input CSV/TXT annotation file.
        output_dir (str): Directory where the WFDB .atr file will be saved.
        record_id (str): Identifier for the record, used as the base name for the output file.
        input_filepath_signals (str, optional): Path to the input CSV signal file. If None, no signal data is saved.
    """

    os.makedirs(output_dir, exist_ok=True)

    ### Read annotation data
    print(f"Loading annotation data from {input_filepath_annotations}...")
    samples, symbols, metadata = parse_carisma_annotation_file(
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
            # base_date=metadata["start_date"],
            # base_time=metadata["start_time"],
        )

    # Convert symbols to WFDB symbols
    wfdb_symbols = [map_carisma_to_wfdb.get(sym, "Q") for sym in symbols]

    annotation = wfdb.Annotation(
        record_name=record_id,
        extension="atr",
        sample=samples,
        symbol=wfdb_symbols,
        # aux_note=morph_vals,
        fs=metadata["sample_freq"],
    )
    # Save the annotation file
    annotation.wrann(write_fs=True, write_dir=output_dir)

    print(f"Successfully converted annotation data to WFDB format: '{record_id}.atr'\n")


if __name__ == "__main__":

    # Convert all files to wfdb format
    cohort = "carisma"
    data_root = DATA_ROOT_TMB_MAC / "../holter_data/" / cohort
    output_base_dir = DATA_ROOT_TMB_MAC / cohort 
    os.makedirs(output_base_dir, exist_ok=True)

    list_record_id = sorted(
        [
            s.split("_")[0]
            for s in os.listdir(data_root / "Enrollment/data/RRdata")
            if s.endswith(".txt")
        ]
    )
    
    # export list of all records as a txt file
    with open(os.path.join(output_base_dir, "RECORDS"), "w") as f:
        for record_id in list_record_id:
            f.write(f"{record_id}\n")
            
                
    for record_id in list_record_id[7:9]:
        input_filepath_annotations = os.path.join(
            data_root, f"Enrollment/data/RRdata/{record_id}_ENR.txt"
        )
        # input_filepath_signals = os.path.join(
        #     data_root, f"OriginalDatafiles2024ECG/{record_id}_signals.csv"
        # )

        # if not os.path.exists(input_filepath_signals):
        #     input_filepath_signals = None
        #     print(f"Signal file not found: {input_filepath_signals}. Skipping signal conversion.")

        try:
            convert_carisma_to_wfdb(
                input_filepath_annotations,
                output_dir=output_base_dir,
                record_id=record_id,
                input_filepath_signals=None,
            )
        except Exception as e:
            print(f"Error converting {record_id}: {e}")
            continue
