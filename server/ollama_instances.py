#!/usr/bin/env python3
"""Generate one shared dual-GPU user systemd unit; never start it automatically."""
import argparse
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

UUID = re.compile(r'GPU-[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}')


def plan(devices):
    if not isinstance(devices, list) or len(devices) != 2:
        raise ValueError('Expected exactly two detected GPUs')
    seen = set()
    for d in devices:
        key = d.get('uuid')
        if not isinstance(key, str) or not UUID.fullmatch(key) or key.lower() in seen:
            raise ValueError('Invalid or duplicate GPU UUID')
        seen.add(key.lower())
    ordered = sorted(devices, key=lambda x: x['uuid'].lower())
    return [{'slot': 6, 'port': 11506, 'uuids': [d['uuid'] for d in ordered],
             'names': [d.get('name', '') for d in ordered]}]


def unit(row):
    return f'''[Unit]
Description=Turna shared dual-GPU Ollama worker

[Service]
Type=simple
Environment=CUDA_VISIBLE_DEVICES={','.join(row['uuids'])}
Environment=OLLAMA_HOST=127.0.0.1:11506
Environment=OLLAMA_NO_CLOUD=1
Environment=OLLAMA_NOPRUNE=1
Environment=OLLAMA_SCHED_SPREAD=1
Environment=OLLAMA_VULKAN=0
Environment=OLLAMA_NUM_PARALLEL=1
Environment=OLLAMA_MAX_LOADED_MODELS=1
Environment=OLLAMA_CONTEXT_LENGTH=2048
Environment=OLLAMA_MODELS=%h/.local/share/turna-ai/models/shared
ExecStart=/usr/local/bin/ollama serve
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
UMask=0077

[Install]
WantedBy=default.target
'''


def stage_models(target):
    source = Path('/usr/share/ollama/.ollama/models')
    target.mkdir(mode=0o700, parents=True, exist_ok=False)
    (target/'blobs').mkdir()
    for tag in ('4b', '27b-q8_0'):
        path = Path('manifests/registry.ollama.ai/library/qwen3.5') / tag
        raw = (source/path).read_bytes()
        manifest = json.loads(raw)
        for layer in [manifest['config'], *manifest['layers']]:
            if not re.fullmatch('sha256:[a-f0-9]{64}', layer['digest']):
                raise ValueError('Invalid blob digest')
            blob = Path('blobs') / layer['digest'].replace(':', '-')
            with (source/blob).open('rb') as f:
                if f.seek(0, 2) != layer['size']:
                    raise ValueError('Incomplete blob')
            if not (target/blob).exists():
                (target/blob).symlink_to(source/blob)
        (target/path).parent.mkdir(parents=True, exist_ok=True)
        (target/path).write_bytes(raw)


def write_plan(rows, target):
    # Refuse existing directories: no silent remapping or overwrite.
    target.mkdir(mode=0o700, parents=False, exist_ok=False)
    (target / 'instances.json').write_text(json.dumps(rows, indent=2)+'\n', encoding='utf-8')
    for row in rows:
        (target / f"turna-ollama-{row['slot']}.service").write_text(unit(row), encoding='utf-8')


def self_test():
    class Tests(unittest.TestCase):
        def setUp(self):
            self.cards = [{'uuid': f'GPU-0000000{i}-1111-2222-3333-444444444444', 'name': str(i)} for i in (3,1,2)]
        def test_stable_mapping(self):
            self.assertEqual(plan(self.cards[:2]), plan(list(reversed(self.cards[:2]))))
        def test_shared_worker(self):
            row=plan(self.cards[:2])[0]
            self.assertEqual(row['port'],11506)
            self.assertEqual(len(row['uuids']),2)
        def test_duplicate(self):
            with self.assertRaises(ValueError): plan([self.cards[0]]*2)
        def test_invalid_uuid(self):
            with self.assertRaises(ValueError): plan([{'uuid':'GPU-bad\nExecStart=bad'}])
        def test_count(self):
            with self.assertRaises(ValueError): plan([])
            with self.assertRaises(ValueError): plan(self.cards)
        def test_unit(self):
            row=plan(self.cards[:2])[0]; text=unit(row)
            for s in ('CUDA_VISIBLE_DEVICES='+','.join(row['uuids']), 'OLLAMA_HOST=127.0.0.1:11506', 'OLLAMA_NO_CLOUD=1', 'OLLAMA_NUM_PARALLEL=1', 'OLLAMA_MODELS=%h/.local/share/turna-ai/models/shared'):
                self.assertIn(s, text)
        def test_write_and_no_overwrite(self):
            with tempfile.TemporaryDirectory() as d:
                target=Path(d)/'units'; rows=plan(self.cards[:2]); write_plan(rows,target)
                self.assertEqual(json.loads((target/'instances.json').read_text()),rows)
                self.assertEqual(len(list(target.glob('*.service'))),1)
                with self.assertRaises(FileExistsError): write_plan(rows,target)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    return 0 if result.wasSuccessful() else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--stage-models', action='store_true')
    p.add_argument('--output',type=Path,help='New directory for generated files; omit for preview')
    a=p.parse_args()
    if a.self_test: return self_test()
    script=Path(__file__).resolve().parents[1]/'tools'/'gpu_inventory.py'
    data=json.loads(subprocess.run([sys.executable,str(script)],capture_output=True,text=True,timeout=15,check=True).stdout)
    if data.get('status')!='ok': raise RuntimeError('GPU inventory unavailable')
    rows=plan(data['devices'])
    if a.stage_models:
        stage_models(Path.home()/'.local/share/turna-ai/models/shared')
    if a.output: write_plan(rows,a.output)
    print(json.dumps(rows,indent=2))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
