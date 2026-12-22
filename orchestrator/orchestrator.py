#!/usr/bin/env python3
"""Offline route planning and durable job receipts. Never invokes providers."""
import argparse
import json
import sqlite3
import tempfile
import uuid
from pathlib import Path

RISKS = ('low', 'medium', 'high', 'critical')
TASK_KEYS = {'agent', 'risk', 'data', 'min_quality', 'capabilities'}
ROUTE_KEYS = {'id', 'group', 'location', 'available', 'zero_cost_verified',
              'quality', 'max_risk', 'capabilities', 'agents'}

def check(obj, keys):
    if not isinstance(obj, dict) or set(obj) != keys:
        raise ValueError('Missing or unknown fields')

def strings(value):
    return isinstance(value, list) and all(isinstance(x, str) and x for x in value)

def quality(value):
    return type(value) is int and 1 <= value <= 5

def plan(task, routes):
    check(task, TASK_KEYS)
    if (task['risk'] not in RISKS or task['data'] not in ('public', 'private')
        or not quality(task['min_quality']) or not strings(task['capabilities'])
        or not isinstance(task['agent'], str) or not task['agent']):
        raise ValueError('Invalid task')
    if not isinstance(routes, list):
        raise ValueError('Routes must be a list')
    eligible, rejected, seen = [], {}, set()
    for r in routes:
        check(r, ROUTE_KEYS)
        if (not all(isinstance(r[k], str) and r[k] for k in ('id', 'group'))
            or r['id'] in seen or r['location'] not in ('local', 'cloud')
            or type(r['available']) is not bool or type(r['zero_cost_verified']) is not bool
            or not quality(r['quality']) or r['max_risk'] not in RISKS
            or not strings(r['capabilities']) or not strings(r['agents'])):
            raise ValueError('Invalid or duplicate route')
        seen.add(r['id'])
        reasons = []
        if not r['available']: reasons.append('unavailable')
        if not r['zero_cost_verified']: reasons.append('cost-unverified')
        if task['data'] == 'private' and r['location'] != 'local': reasons.append('privacy')
        if r['quality'] < task['min_quality']: reasons.append('quality')
        if RISKS.index(r['max_risk']) < RISKS.index(task['risk']): reasons.append('risk')
        if not set(task['capabilities']) <= set(r['capabilities']): reasons.append('capability')
        if task['agent'] not in r['agents']: reasons.append('agent')
        if reasons: rejected[r['id']] = reasons
        else: eligible.append(r)
    eligible.sort(key=lambda r: (r['location'] != 'local', -r['quality'], r['id']))
    pairs = []
    independent = task['risk'] in ('high', 'critical')
    for r in eligible:
        reviewers = [v for v in eligible if v['group'] != r['group'] and 'review' in v['capabilities']]
        if independent and not reviewers:
            rejected[r['id']] = ['no-independent-reviewer']
            continue
        pairs.append({'executor': r['id'], 'reviewer': reviewers[0]['id'] if independent else None})
    return {'decision_id': uuid.uuid4().hex, 'status': 'PLANNED' if pairs else 'BLOCKED',
            'selected': pairs[0] if pairs else None, 'fallbacks': pairs[1:],
            'rejected': rejected, 'execution_performed': False}

def save(db, receipt):
    with sqlite3.connect(db) as con:
        con.execute('CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        con.execute('INSERT INTO receipts VALUES (?, ?)', (receipt['decision_id'], json.dumps(receipt)))

def self_test():
    t = dict(agent='software-engineer', risk='low', data='public', min_quality=3, capabilities=['code'])
    def route(id, group='a', **kw):
        r = dict(id=id, group=group, location='local', available=True, zero_cost_verified=True,
                 quality=4, max_risk='high', capabilities=['code', 'review'], agents=['software-engineer'])
        r.update(kw)
        return r
    a, b = route('a'), route('b', 'b', location='cloud')
    assert plan(t, [b,a])['selected']['executor'] == 'a'
    assert plan(t, [route('paid', zero_cost_verified=False)])['status'] == 'BLOCKED'
    assert plan(dict(t, data='private'), [b])['status'] == 'BLOCKED'
    assert plan(dict(t, risk='high'), [a])['status'] == 'BLOCKED'
    assert plan(dict(t, risk='high'), [a,b])['selected']['reviewer'] == 'b'
    assert plan(t, [route('down', available=False)])['status'] == 'BLOCKED'
    assert plan(t, [route('weak', quality=2)])['status'] == 'BLOCKED'
    assert plan(t, [route('wrong', capabilities=['review'])])['status'] == 'BLOCKED'
    try: plan(t, [a,a])
    except ValueError: pass
    else: raise AssertionError('duplicate route accepted')
    try: plan(dict(t, typo=True), [a])
    except ValueError: pass
    else: raise AssertionError('unknown field accepted')
    with tempfile.TemporaryDirectory() as d:
        db = Path(d) / 'jobs.db'
        receipt = plan(t, [a,b]); save(db, receipt)
        with sqlite3.connect(db) as con:
            assert json.loads(con.execute('SELECT payload FROM receipts').fetchone()[0]) == receipt
    print('11 synthetic checks passed; no provider calls')

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test', action='store_true')
    p.add_argument('--task', type=Path)
    p.add_argument('--routes', type=Path)
    p.add_argument('--db', type=Path)
    args = p.parse_args()
    if args.self_test:
        self_test(); return 0
    if not all((args.task, args.routes, args.db)):
        p.error('--task, --routes and --db are required')
    receipt = plan(json.loads(args.task.read_text(encoding='utf-8')),
                   json.loads(args.routes.read_text(encoding='utf-8')))
    save(args.db, receipt)
    print(json.dumps(receipt, indent=2))
    return 0 if receipt['status'] == 'PLANNED' else 2

if __name__ == '__main__':
    raise SystemExit(main())
