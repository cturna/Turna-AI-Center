#!/usr/bin/env python3
"""Read-only cross-node checks; never generate, pull models or call cloud APIs."""
import argparse
import concurrent.futures
import http.client
import json
import re
import unittest
from pathlib import Path

UUID = re.compile(r'GPU-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}', re.I)


def get(port, path):
    if not ((port == 8765 and path in ('/health', '/gpus')) or
            (11501 <= port <= 11508 and path == '/api/tags')):
        raise ValueError('Endpoint not allowed')
    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=16)
    try:
        conn.request('GET', path)
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError('HTTP %s' % res.status)
        raw = res.read(2**20 + 1)
        if len(raw) > 2**20:
            raise ValueError('Response too large')
        return json.loads(raw)
    finally:
        conn.close()


def validate(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 8:
        raise ValueError('Expected 1–8 instance records')
    ports, ids = set(), set()
    for r in rows:
        if 'uuids' in r:
            pair = r['uuids']
            if (len(rows) != 1 or r['slot'] != 6 or r['port'] != 11506 or 'uuid' in r
                    or not isinstance(pair, list) or len(pair) != 2
                    or not all(isinstance(u, str) and UUID.fullmatch(u) for u in pair)
                    or pair[0].lower() == pair[1].lower()):
                raise ValueError('Invalid shared mapping')
            continue
        slot, port, uid = r['slot'], r['port'], r['uuid']
        if (type(slot) is not int or type(port) is not int or not 1 <= slot <= 8
                or port != 11500 + slot or port in ports or not isinstance(uid, str)
                or not UUID.fullmatch(uid) or uid.lower() in ids):
            raise ValueError('Invalid or duplicate instance mapping')
        ports.add(port); ids.add(uid.lower())
    return sorted(rows, key=lambda r: r['slot'])


def inspect(rows, expected=3, api=get):
    rows = validate(rows)
    def probe(r):
        report = {'port': r['port'], **({'uuids': r['uuids']} if 'uuids' in r else {'uuid': r['uuid']}), 'reachable': False, 'models': []}
        try:
            models = api(r['port'], '/api/tags')['models']
            if not isinstance(models, list): raise ValueError('Bad catalog')
            report['models'] = [{'name': m['name'], 'digest': m.get('digest')} for m in models]
            report['reachable'] = True
        except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException) as e:
            report['error'] = type(e).__name__
        return report
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        instances = list(pool.map(probe, rows))
    try:
        health = api(8765, '/health')
        gpu = api(8765, '/gpus')
        ids = [d['uuid'].lower() for d in gpu['devices']]
        node_ok = (health['service'] == 'turna-node' and health['status'] == 'ok'
                   and gpu['status'] == 'ok' and len(ids) == len(set(ids)) == expected
                   and set(ids) == {u.lower() for r in rows for u in r.get('uuids', [r.get('uuid')])})
    except (OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException):
        node_ok = False
    common = None
    for r in instances:
        pairs = {(m['name'], m['digest']) for m in r['models']
                 if isinstance(m['name'], str) and isinstance(m['digest'], str) and m['digest']
                 and 'cloud' not in m['name'].lower()}
        common = pairs if common is None else common & pairs
    return {'connectivity_ok': node_ok and all(r['reachable'] for r in instances),
            'gpu_mapping_matches_inventory': node_ok, 'instances': instances,
            'common_model_tags_and_digests': sorted(common or set()),
            'gpu_residency_verified': False, 'isolation_verified': False}


def self_test():
    class Tests(unittest.TestCase):
        def setUp(self):
            self.rows = [{'slot': i, 'port': 11500+i, 'uuid': f'GPU-0000000{i}-1111-2222-3333-444444444444'} for i in (1,2,3)]
        def api(self, port, path):
            if path == '/health': return {'service':'turna-node','status':'ok'}
            if path == '/gpus': return {'status':'ok','devices':self.rows}
            return {'models':[{'name':'test:3b','digest':'abc'}]}
        def test_three(self):
            r = inspect(self.rows, api=self.api)
            self.assertTrue(r['connectivity_ok']); self.assertFalse(r['gpu_residency_verified'])
            self.assertEqual(r['common_model_tags_and_digests'], [('test:3b','abc')])
        def test_missing_gpu(self):
            self.assertFalse(inspect(self.rows[:2], api=self.api)['connectivity_ok'])
        def test_duplicate(self):
            with self.assertRaises(ValueError): validate([self.rows[0]]*2)
        def test_port(self):
            with self.assertRaises(ValueError): get(80, '/api/tags')
        def test_offline(self):
            def api(port,path):
                if port == 11502: raise OSError('offline')
                return self.api(port,path)
            r=inspect(self.rows,api=api)
            self.assertFalse(r['connectivity_ok']); self.assertEqual(r['common_model_tags_and_digests'],[])
        def test_digest_difference(self):
            def api(port,path):
                if port == 11503: return {'models':[{'name':'test:3b','digest':'other'}]}
                return self.api(port,path)
            self.assertEqual(inspect(self.rows,api=api)['common_model_tags_and_digests'],[])
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    return 0 if r.wasSuccessful() else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--instances',type=Path)
    p.add_argument('--expected-gpus',type=int,choices=range(1,9),default=2)
    a=p.parse_args()
    if a.self_test: return self_test()
    if not a.instances: p.error('--instances required')
    report=inspect(json.loads(a.instances.read_text(encoding='utf-8')),a.expected_gpus)
    print(json.dumps(report,indent=2))
    return 0 if report['connectivity_ok'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
