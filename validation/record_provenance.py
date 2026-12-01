"""Record the exact Git checkout and runtime for a benchmark artifact."""
import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    commit = git('rev-parse', 'HEAD').decode().strip()
    if os.environ.get('GITHUB_SHA', commit) != commit:
        raise SystemExit('GitHub SHA does not match checked-out HEAD')
    if git('status', '--porcelain', '--untracked-files=no').strip():
        raise SystemExit('Tracked files modified before benchmark')
    names = git('ls-files', '-z').decode().split('\0')
    hashes = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
              for name in names if name and (ROOT / name).is_file()}
    data = {
        'commit': commit,
        'git_tree': git('rev-parse', 'HEAD^{tree}').decode().strip(),
        'github': {k: os.environ.get(k) for k in (
            'GITHUB_REPOSITORY', 'GITHUB_RUN_ID', 'GITHUB_RUN_ATTEMPT',
            'GITHUB_WORKFLOW', 'GITHUB_JOB', 'GITHUB_REF', 'GITHUB_SHA',
            'RUNNER_OS', 'RUNNER_ARCH')},
        'python': sys.version,
        'platform': platform.platform(),
        'dependencies': dict(sorted((d.metadata['Name'], d.version)
                                   for d in importlib.metadata.distributions()
                                   if d.metadata['Name'])),
        'tracked_file_sha256': hashes,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(f'Recorded provenance for {commit} ({len(hashes)} tracked files)')

if __name__ == '__main__':
    main()
