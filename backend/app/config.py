"""Paths and dataset configuration for the PCI DataFlow backend."""
from pathlib import Path

# This file is  pci/backend/app/config.py  ->  repo root is two parents up.
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"

# Logical name -> CSV file name (produced by generate_datasets.py)
DS_FILES = {
    "ds1": "DS1 - PCI Apps_PCI to PCI Dependencies_Final.csv",
    "ds2": "DS2 - PCI Apps_All Downstream Dependencies_Final.csv",
    "ds3": "DS3 - PCI_Upstream_Dependencies_Final.csv",
    "ds4": "DS4 - BAM Report_All Apps with Cardholder Data.csv",
    "ds5": "DS5 - CDE End State Survey Responses.csv",
    "ds6": "DS6 - PCI NO Apps with PAN in Splunk Logs.csv",
}

# Obfuscated environment suffixes embedded in the From/To Application fields.
ENV_SUFFIXES = [
    "KIUKSMLF YEEYVXYM/ICR",  # DISASTER RECOVERY/BCP
    "WRQNUVWUBU",             # PRODUCTION
    "Wrqnuvawbu",             # Production
    "Eskszwuobik",            # Development
    "QEKMVIX",                # PRODFIX
]

# Connection-strength ordering (strong -> weak); used for cycle-breaking.
STRENGTH_RANK = {"Always": 4, "Cluster": 3, "Occasional": 2, "Infrequent": 1}
