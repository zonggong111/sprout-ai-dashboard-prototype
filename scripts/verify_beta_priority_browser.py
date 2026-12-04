"""Compatibility entry point for the current master revision viewport checks."""
import runpy
from pathlib import Path
runpy.run_path(str(Path(__file__).with_name("verify_master_revision_browser.py")),run_name="__main__")
