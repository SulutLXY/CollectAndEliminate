"""Compatibility entry: shared-master import is the only dorm runtime pipeline."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).with_name('import-dorm-shared.py')),run_name='__main__')
