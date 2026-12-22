#!/usr/bin/env python3
"""Read-only catalog and explicit synthetic inference benchmark for local Ollama."""
import argparse
import http.client
import json
import statistics
import time
import unittest
from pathlib import Path

PORTS = range(11501, 11509)
PROMPT = 'List ten common SI units and briefly explain each in English.'


def rate(count, ns):
    if type(count) is not int or type(ns) is not int or count < 0 or ns <= 0:
        return None
    return round(count * 1e9 / ns, 3)


def request(port, path, payload=None, *, timeout=180):
    if port not in PORTS:
        raise ValueError('Only per-GPU loopback ports allowed')
    if path not in ('/api/tags', '/api/ps', '/api/generate', '/api/chat'):
        raise ValueError('Unsupported endpoint')
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout)
    try:
        body = None if payload is None else json.dumps(payload).encode()
        conn.request('GET' if body is None else 'POST', path, body,
                     {'Content-Type': 'application/json'})
        res = conn.getresponse()
        if res.status != 200:
            raise RuntimeError(f'HTTP {res.status}')
        raw = res.read(8 * 1024 * 1024 + 1)
        if len(raw) > 8 * 1024 * 1024:
            raise RuntimeError('Response too large')
        return json.loads(raw)
    finally:
        conn.close()


def benchmark(port, model, repeat, api=request):
    if port not in PORTS or type(repeat) is not int or not 1 <= repeat <= 5:
        raise ValueError('Invalid port or repeat count')
    if not isinstance(model, str) or not model or 'cloud' in model.lower():
        raise ValueError('Choose an approved local model tag')
    tags = api(port, '/api/tags')
    if model not in {m['name'] for m in tags['models']}:
        raise ValueError('Model is not installed on this instance')
    samples = []
    for _ in range(repeat):
        start = time.monotonic()
        r = api(port, '/api/generate', {'model': model, 'prompt': PROMPT,
                'stream': False, 'keep_alive': 0,
                'options': {'num_ctx': 2048, 'num_predict': 128, 'temperature': 0}})
        if r.get('done') is not True or not isinstance(r.get('response'), str):
            raise RuntimeError('Incomplete response')
        samples.append({'tokens': r.get('eval_count'),
                        'generation_tps': rate(r.get('eval_count'), r.get('eval_duration')),
                        'prompt_tps': rate(r.get('prompt_eval_count'), r.get('prompt_eval_duration')),
                        'wall_seconds': round(time.monotonic() - start, 3),
                        'load_ns': r.get('load_duration')})
    speeds = [s['generation_tps'] for s in samples if s['generation_tps'] is not None]
    return {'port': port, 'model': model, 'samples': samples,
            'median_generation_tps': statistics.median(speeds) if speeds else None,
            'gpu_residency_verified': False, 'quality_verified': False}


def self_test():
    class Tests(unittest.TestCase):
        def test_rate(self):
            self.assertEqual(rate(60, 2_000_000_000), 30)
        def test_missing_metric(self):
            self.assertIsNone(rate(1, 0)); self.assertIsNone(rate(None, 1))
        def test_port(self):
            with self.assertRaises(ValueError): benchmark(80, 'test', 1)
        def test_cloud_tag(self):
            with self.assertRaises(ValueError): benchmark(11501, 'test:cloud', 1)
        def test_missing_model(self):
            with self.assertRaises(ValueError): benchmark(11501, 'test', 1, lambda *a: {'models': []})
        def test_benchmark(self):
            def fake(port, path, payload=None):
                if path == '/api/tags': return {'models': [{'name': 'test'}]}
                self.assertEqual(payload['keep_alive'], 0)
                return {'done': True, 'response': 'test', 'eval_count': 50, 'eval_duration': 1_000_000_000}
            r = benchmark(11501, 'test', 2, fake)
            self.assertEqual(r['median_generation_tps'], 50)
            self.assertEqual(len(r['samples']), 2)
            self.assertFalse(r['gpu_residency_verified'])
    r = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    return 0 if r.wasSuccessful() else 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test', action='store_true')
    p.add_argument('--port', type=int, choices=PORTS, default=11501)
    p.add_argument('--model'); p.add_argument('--repeat', type=int, default=3)
    p.add_argument('--confirm-isolated-idle', action='store_true')
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    if a.self_test: return self_test()
    if a.model and not a.confirm_isolated_idle:
        p.error('Confirm isolated local backend and idle instance before benchmarking')
    result = benchmark(a.port, a.model, a.repeat) if a.model else request(a.port, '/api/tags')
    output = json.dumps(result, indent=2)
    if a.output:
        with a.output.open('x', encoding='utf-8') as f: f.write(output+'\n')
    print(output)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
