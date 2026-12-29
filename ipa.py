"""Convenience entry point for the source checkout."""
import runpy
import sys
from pathlib import Path

scripts = Path(__file__).resolve().parent / "plugins/ipa-builder/skills/ipa-builder/scripts"
sys.path.insert(0, str(scripts))
runpy.run_path(str(scripts / "ipa.py"), run_name="__main__")
