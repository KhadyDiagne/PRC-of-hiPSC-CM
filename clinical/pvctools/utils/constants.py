# Constants for file paths and directories
from pathlib import Path


DATA_ROOT_TMB_MAC = Path("/Users/tbury/Library/CloudStorage/GoogleDrive-tombury182@gmail.com/My Drive/data_storage/holter_data_wfdb/")
PROJECT_ROOT_TMB_MAC = Path("/Users/tbury/Documents/research/postdoc_24_25/pvctools/")

WFDB_BEAT_ANNOTATIONS = {
    "N": "Normal beat",
    "L": "Left bundle branch block beat",
    "R": "Right bundle branch block beat",
    "B": "Bundle branch block beat (unspecified)",
    "A": "Atrial premature beat",
    "a": "Aberrated atrial premature beat",
    "J": "Nodal (junctional) premature beat",
    "S": "Supraventricular premature or ectopic beat (atrial or nodal)",
    "V": "Premature ventricular contraction",
    "r": "R-on-T premature ventricular contraction",
    "F": "Fusion of ventricular and normal beat",
    "e": "Atrial escape beat",
    "j": "Nodal (junctional) escape beat",
    "n": "Supraventricular escape beat (atrial or nodal)",
    "E": "Ventricular escape beat",
    "/": "Paced beat",
    "f": "Fusion of paced and normal beat",
    "Q": "Unclassifiable beat",
    "?": "Beat not classified during learning",
}

WFDB_NON_BEAT_ANNOTATIONS = {
    "[": "Start of ventricular flutter/fibrillation",
    "!": "Ventricular flutter wave",
    "]": "End of ventricular flutter/fibrillation",
    "x": "Non-conducted P-wave (blocked APC)",
    "(": "Waveform onset",
    ")": "Waveform end",
    "p": "Peak of P-wave",
    "t": "Peak of T-wave",
    "u": "Peak of U-wave",
    "'": "PQ junction",
    "’": "J-point",
    "^": "(Non-captured) pacemaker artifact",
    "|": "Isolated QRS-like artifact",
    "~": "Change in signal quality",
    "+": "Rhythm change",
    "s": "ST segment change",
    "T": "T-wave change",
    "*": "Systole",
    "D": "Diastole",
    "=": "Measurement annotation",
    '"': "Comment annotation",
    "@": "Link to external data",
}


COHORTS = {
    "ubc_registry": {
        "name": "UBC PVC Registry",
        "description": "University of British Columbia PVC registry",
        # "data_root": DATA_ROOT_TMB_MAC,
        "pn_dir": None,
        "path_fn": lambda record_id: Path(),
        "sort_key": str, # Sort by string record ID
    },
    "cornell_registry": {
        "name": "Cornell PVC Registry",
        "description": "Cornell PVC registry",
        # "data_root": DATA_ROOT_TMB_MAC,
        "pn_dir": None,
        "path_fn": lambda record_id: Path(),
        "sort_key": int,  # Sort by integer record ID
    },
    "ats": {
        "name": "Andersen-Tawil Syndrome patients",
        "description": "Records provided by Claudia Lerma",
        # "data_root": DATA_ROOT_TMB_MAC,
        "pn_dir": None,
        "path_fn": lambda record_id: Path(),
        "sort_key": str,
    },
    "german_shepherd": {
        "name": "German Shepherd dogs",
        "description": "Inherited arrhythmias in German Shepherd dogs",
        # "data_root": DATA_ROOT_TMB_MAC,
        "pn_dir": None,
        "path_fn": lambda record_id: Path(),
        "sort_key": str,
    },
    "carisma": {
        "name": "CARISMA",
        "description": "Cardiac Arrhythmias and Risk Stratification After MI",
        # "data_root": DATA_ROOT_TMB_MAC,
        "pn_dir": None,
        "path_fn": lambda record_id: Path(),
        "sort_key": str,
    },
    "icentia11k": {
        "name": "Icentia 11k",
        "description": "Icentia 11k PVC dataset",
        # "data_root": None,  # Local not used; we load remote
        "pn_dir": "icentia11k-continuous-ecg/1.0/",
        "path_fn": lambda record_id: Path(record_id.split('_')[0][:3]) / record_id.split('_')[0][:6],
        "sort_key": str,  # Sort by string record ID
    },
    'mitdb': {
        "name": "MIT-BIH Arrhythmia Database",
        "description": "MIT-BIH arrhythmia database",
        # "data_root": None,  # Local not used; we load remote
        "pn_dir": "mitdb",
        "path_fn": lambda record_id: Path(),
        "sort_key": int,  # Sort by integer record ID
    },
    'sddb': {
        "name": "Sudden Cardiac Death Holter Database",
        "description": "Sudden Cardiac Death Holter Database on Physionet",
        # "data_root": None,  # Local not used; we load remote
        "pn_dir": "sddb",
        "path_fn": lambda record_id: Path(),
        "sort_key": int,  # Sort by integer record ID
    },
    'ltdb': {
        "name": "MIT-BIH Long-Term ECG Database",
        "description": "7 long-duration ECGs with manual annotations. Collaborative effort between the Massachusetts Institute of Technology (MIT) and the Beth Israel Hospital (BIH)",
        # "data_root": None,  # Local not used; we load remote
        "pn_dir": "ltdb",
        "path_fn": lambda record_id: Path(),
        "sort_key": int,  # Sort by integer record ID
    },
    # 'vfdb': {
    #     "name": "MIT-BIH Ventricular Ectopy Database",
    #     "description": "22 half-hour ECG recordings of subjects who experienced episodes of sustained ventricular tachycardia, ventricular flutter, and ventricular fibrillation. The reference annotation (.atr) files contain only rhythm labels (no beat labels).",
    #     # "data_root": None,  # Local not used; we load remote
    #     "pn_dir": "vfdb",
    #     "path_fn": lambda record_id: Path(),
    #     "sort_key": int,  # Sort by integer record ID
    # }, ### note this dataset does not contain beat labels, only rhythm change labels
    # 'wearable-exercise-frailty': {
    #     "name": "Sokas 2022 - post heart surgery",
    #     "description": "Wearable-based signals during physical exercises from patients with frailty after open-heart surgery",
    #     # "data_root": None,
    #     "pn_dir": "wearable-exercise-frailty",
    #     "path_fn": lambda record_id: Path("ecg"),
    #     "sort_key": str,  # Sort by string record ID
    # }, ### not beat labels - only annotations for exercise tests and ecgs
    # 'shdb-af': {
    #     "name": "SHDB-AF: Japanese Holter afib",
    #     "description": "Holter ECG database from Japan, containing data from 122 unique subjects with paroxysmal atrial fibrillation.",
    #     # "data_root": None,  # Local not used; we load remote
    #     "pn_dir": "shdb-af",
    #     "path_fn": lambda record_id: Path(),
    #     "sort_key": str,  # Sort by string record ID
    # }, # no beat annotations, just rhythm annotations and ECG
    'incartdb': {
        "name": "St Petersburg INCART 12-lead",
        "description": "patients undergoing tests for coronary artery disease.",
        # "data_root": None,  # Local not used; we load remote
        "pn_dir": "incartdb",
        "path_fn": lambda record_id: Path(),
        "sort_key": str,  # Sort by string record ID
    },
    'cpsc2021': {
        "name": "CPSC 2021 Challenge",
        "description": "Paroxysmal Atrial Fibrillation Events Detection from Dynamic ECG Recordings: The 4th China Physiological Signal Challenge 2021",
        # "data_root": None,  # Local not used; we load remote
        "pn_dir": "cpsc2021",
        "path_fn": lambda record_id: Path("Training_set_I"),
        "sort_key": str,  # Sort by string record ID
    }
}




# Mapping from Icentia to WFDB recommended annotation symbols
# https://physionet.org/physiotools/wpg/wpg_36.htm
map_icentia_to_wfdb = {
    "N": "N",  # Normal beat
    "V": "V",  # Premature ventricular contraction (PVC)
    "S": "S",  # Premature atrial contraction (PAC)
    "O": "Q",  # Unclassifiable beat
}
map_ats_to_wfdb = {
    "N": "N",  # Normal beat
    "V": "V",  # Premature ventricular contraction (PVC)
    "S": "S",  # Premature atrial contraction (PAC)
    "?": "Q",  # Unclassifiable beat
}
map_german_shepherd_to_wfdb = {
    "N": "N",  # Normal beat
    "V": "V",  # Premature ventricular contraction (PVC)
    "S": "S",  # Premature atrial contraction (PAC)
    "?": "Q",  # Unclassifiable beat
}

map_carisma_to_wfdb = {
    "N": "N",  # Normal beat
    "V": "V",  # Premature ventricular contraction (PVC)
    "S": "S",  # Premature atrial contraction (PAC)
    "?": "Q",  # Unclassifiable beat
}

map_cornell_to_wfdb = {
    0: "N",  # Normal beat
    1: "S",  # Supraventricular ectopic beat
    2: "V",  # Ventricular ectopic beat
    3: "F",  # Fusion beat
    4: "/",  # Paced beat
    5: "E",  # Ventricular escape beat
    6: "Q", # Atrial fibrillation or flutter - wfdb does not have aspecific symbol for AFIB, so we use 'Q' (unclassifiable beat)
    8: "Q"  # Artifact
}

# Parameters from Courtemanche et al. (1989)
PRC_PARAMS_COURTEMANCHE_A = {'C': 0.04, 'phi_m': 0.25, 'sigma': 0.12, 'S': 0.1, 'N': 10, 'phi_r': 0.4}
PRC_PARAMS_COURTEMANCHE_B = {'C': 0.05, 'phi_m': 0.4, 'sigma': 0.12, 'S': 0.5, 'N': 10, 'phi_r': 0.6}
PRC_PARAMS_COURTEMANCHE_C = {'C': 0.1, 'phi_m': 0.3, 'sigma': 0.08, 'S': 0.85, 'N': 40, 'phi_r': 0.4}
PRC_PARAMS_COURTEMANCHE_D = {'C': 0.215, 'phi_m': 0.35, 'sigma': 0.057, 'S': 0.92, 'N': 22.74, 'phi_r': 0.38}

PRC_PARAMS_COURTEMANCHE_EXP1 = {'C':1.1,'phi_m':0.88,'sigma':0.145,'S':0.80,'N':45,'phi_r':0.7}
PRC_PARAMS_COURTEMANCHE_EXP2 = {'C':0.45,'phi_m':0.82,'sigma':0.15,'S':0.80,'N':35,'phi_r':0.71}

# Params used by Diagne in quotient PRC function fitted to experimental data
PRC_PARAMS_DIAGNE_A = {'p': 2.5, 'm': 45, 'r': 0.745, 'S': 0.80, 'N': 35, 'phi_r': 0.71}
PRC_PARAMS_DIAGNE_B = {'p': 5.0, 'm': 45, 'r': 0.745, 'S': 0.93, 'N': 60, 'phi_r': 0.57}
PRC_PARAMS_DIAGNE_C = {'p': 1.3, 'm': 45, 'r': 0.745, 'S': 0.80, 'N': 60, 'phi_r': 0.57}
PRC_PARAMS_DIAGNE_D = {'p': 5.0, 'm': 45, 'r': 0.745, 'S': 0.93, 'N': 60, 'phi_r': 0.42}
PRC_PARAMS_DIAGNE_E = {'p': 4.5, 'm': 45, 'r': 0.745, 'S': 0.95, 'N': 90, 'phi_r': 0.40}
PRC_PARAMS_DIAGNE_F = {'p': 5.0, 'm': 45, 'r': 0.745, 'S': 0.95, 'N': 90, 'phi_r': 0.38}


# Parmas fitted to experiental data for the piecewise polynomial PRC function
PRC_PARAMS_PIECEWISE_POLY_A = {'A':60, 'phi_r':0.71, 'B':50, 'S':0.80}  # C5
PRC_PARAMS_PIECEWISE_POLY_B = {'A':40, 'phi_r':0.57, 'B':10, 'S':0.93}  # F1
PRC_PARAMS_PIECEWISE_POLY_C = {'A':120, 'phi_r':0.57, 'B':73, 'S':0.80}  # 01_2
PRC_PARAMS_PIECEWISE_POLY_D = {'A':20, 'phi_r':0.42, 'B':10, 'S':0.93}  # 03_1
PRC_PARAMS_PIECEWISE_POLY_E = {'A':25, 'phi_r':0.40, 'B':10, 'S':0.95}  # 03_2
PRC_PARAMS_PIECEWISE_POLY_F = {'A':30, 'phi_r':0.38, 'B':20, 'S':0.95}  # 03_3

                               

# Dictionary mapping NIB sequence to corresponding minimal N, V sequence
map_nib_seq_to_beat_seq = {
    "no PVC": "N",
    "(0)": "V",
    "(1)": "VN",
    "(2)": "VNN",
    "(3)": "VNNN",
    "(4)": "VNNNN",
    "(0,1)": "VVN",
    "(0,2)": "VVNN",
    "(0,3)": "VVNNN",
    "(0,4)": "VVNNNN",
    "(1,2)": "VNVNN",
    "(1,3)": "VNVNNN",
    "(1,4)": "VNVNNNN",
    "(2,3)": "VNNVNNN",
    "(2,4)": "VNNVNNNN",
    "(3,4)": "VNNNVNNNN",
    "(0,0,1)": "VVVN",
    "(0,0,2)": "VVVNN",
    "(0,1,1)": "VVNVN",
    "(0,1,2)": "VVNVNN",
    "(0,2,2)": "VVNNVNN",
    "(1,1,2)": "VNVNVNN",
    "(1,2,2)": "VNVNNVNN",
}
