"""Check the frozen Research source, demo, test and generator fingerprints."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'validation' / 'research_core_sha256.json'


def main():
    expected = json.loads(MANIFEST.read_text(encoding='utf-8'))
    actual = {}
    for folder in ('src', 'tests', 'examples', 'validation/generators'):
        for path in (ROOT / folder).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts and not path.name.endswith(('.pyc', '.pyo')) and not any(p.endswith('.egg-info') for p in path.parts):
                actual[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        missing = sorted(set(expected) - set(actual))
        extra = sorted(set(actual) - set(expected))
        changed = sorted(k for k in actual.keys() & expected.keys() if actual[k] != expected[k])
        raise SystemExit(f'Integrity mismatch: missing={missing}, extra={extra}, changed={changed}')
    print(f'Integrity verified: {len(actual)} frozen Research files')


if __name__ == '__main__':
    main()
