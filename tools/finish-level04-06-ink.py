"""Crop the selected imagegen atlases, preserving the recorded asset mapping."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
jobs = []
for batch in sorted((ROOT / 'outputs').glob('ink-generation-batch-*.json')):
    jobs.extend(json.loads(batch.read_text(encoding='utf-8-sig')))
assert len(jobs) == 34 and len({(j['level'], j['sheet']) for j in jobs}) == 34
assert {(j['level'], j['sheet']) for j in jobs} == {(4, i) for i in range(1, 21)} | {(6, i) for i in range(1, 15)}
for job in sorted(jobs, key=lambda j: (j['level'], j['sheet'])):
    assert Path(job['path']).is_file(), job
    command = [sys.executable, '-X', 'utf8', 'tools/restyle-level-icons.py', 'cut', '--level', str(job['level']), '--sheet', str(job['sheet']), '--generated', job['path']]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(f"Level {job['level']} sheet {job['sheet']}: {'PASS' if result.returncode == 0 else 'FAIL'}", flush=True)
    if result.returncode:
        print(result.stdout)
        print(result.stderr)
        sys.exit(result.returncode)
print('All 34 atlases cropped successfully.', flush=True)
