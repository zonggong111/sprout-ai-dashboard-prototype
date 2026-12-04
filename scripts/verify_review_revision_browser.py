"""Compatibility entry point for the current Beta-first browser validation."""
import os,runpy
from pathlib import Path
if os.environ.get('REVIEW_INTERACTIONS_ONLY'):os.environ['INTERACTIONS_ONLY']='1'
runpy.run_path(str(Path(__file__).with_name('verify_beta_priority_browser.py')),run_name='__main__')
