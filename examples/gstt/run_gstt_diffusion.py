"""Run an AQUADIFF diffusion QA analysis on one GSTT phantom session.

Usage:
    python run_gstt_diffusion.py <dicom_directory> [config.yaml]

Default config: config/gstt/diffusion_gstt_siemens_vida_3T.yaml
Set temperature_celsius in the config from the phantom thermometer first.
Output (aquadiff_report.pdf, aquadiff_results.xlsx, CSVs, log) goes to the config's
output_directory; the master spreadsheet is updated too.
"""
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(1, str(root))
from mrbias import MRBIAS

if len(sys.argv) < 2:
    sys.exit(__doc__)
dicom_dir = sys.argv[1]
config = sys.argv[2] if len(sys.argv) > 2 else str(root / "config" / "gstt" / "diffusion_gstt_siemens_vida_3T.yaml")
MRBIAS(config, write_to_screen=True).analyse(dicom_dir)
