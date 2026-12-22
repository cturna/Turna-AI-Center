#!/usr/bin/env python3
"""Single-GPU reservation planner. No inference or process launch."""
import argparse
import json
import math
import sqlite3
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path


def choose(devices, occupied, required, reserve=768, max_temp=80):
    if type(required) is not int or required <= 0:
        raise ValueError('required MiB must be a positive integer')
    candidates = []
    seen = set()
    for d in devices:
        key = d.get('uuid')
        if not isinstance(key, str) or not key.startswith('GPU-') or key in seen:
            raise ValueError('Invalid or duplicate GPU UUID')
        seen.add(key)
        if key in occupied:
            continue
        total, used, temp, load = (d.get(k) for k in ('total_mib','used_mib','temperature_c','utilization_pct'))
        if not all(type(v) in (int,float) and math.isfinite(v) for v in (total,used,temp,load)):
            continue
        if not (0 <= used <= total and 0 <= load <= 100 and 0 <= temp < max_temp):
            continue
        free = total - used - reserve
        if free >= required and load <= 10:
            candidates.append((free-required, load, temp, key))
    return min(candidates)[-1] if candidates else None


def connect(path):
    db = sqlite3.connect(path, timeout=20, isolation_level=None)
    db.execute('CREATE TABLE IF NOT EXISTS leases (id TEXT PRIMARY KEY, gpu TEXT UNIQUE NOT NULL, required INTEGER NOT NULL)')
    return db


def reserve_gpu(db, required, inventory):
    db.execute('BEGIN IMMEDIATE')
    try:
        occupied = {r[0] for r in db.execute('SELECT gpu FROM leases')}
        key = choose(inventory(), occupied, required)
        result = {'status':'BLOCKED','reason':'no eligible unreserved GPU'}
        if key:
            lease = uuid.uuid4().hex
            db.execute('INSERT INTO leases VALUES (?, ?, ?)', (lease,key,required))
            result = {'status':'RESERVED','lease':lease,'gpu_uuid':key,'required_mib':required}
        db.commit()
        return result
    except BaseException:
        db.rollback()
        raise


def release(db, lease, confirmed):
    if not confirmed:
        raise ValueError('Confirm the workload has stopped before releasing')
    return db.execute('DELETE FROM leases WHERE id=?',(lease,)).rowcount == 1


def inventory():
    script = Path(__file__).resolve().parents[1] / 'tools' / 'gpu_inventory.py'
    p = subprocess.run([sys.executable,str(script)],capture_output=True,text=True,timeout=15,check=True)
    result = json.loads(p.stdout)
    if result.get('status') != 'ok' or not isinstance(result.get('devices'),list):
        raise ValueError('Inventory unavailable')
    return result['devices']


def self_test():
    def gpu(key,total,**kw):
        return dict(uuid='GPU-'+key,total_mib=total,used_mib=0,temperature_c=40,utilization_pct=0,**kw)
    devices = [gpu('2070',8192),gpu('3050a',6144),gpu('3050b',6144)]
    assert choose(devices,set(),4500) == 'GPU-3050a'
    assert choose(devices,set(),6500) == 'GPU-2070'
    assert choose(devices,set(),10000) is None
    assert choose([dict(devices[0],temperature_c=80)],set(),1000) is None
    assert choose([dict(devices[0],used_mib=None)],set(),1000) is None
    assert choose([dict(devices[0],utilization_pct=25)],set(),1000) is None
    try: choose([devices[0],devices[0]],set(),1000)
    except ValueError: pass
    else: raise AssertionError('duplicate UUID accepted')
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'leases.db'
        a,b = connect(path),connect(path)
        first = reserve_gpu(a,4500,lambda:devices)
        second = reserve_gpu(b,4500,lambda:devices)
        third = reserve_gpu(a,6500,lambda:devices)
        assert len({x['gpu_uuid'] for x in (first,second,third)}) == 3
        assert reserve_gpu(b,1000,lambda:devices)['status'] == 'BLOCKED'
        try: release(a,first['lease'],False)
        except ValueError: pass
        else: raise AssertionError('unconfirmed release')
        a.close(); b.close(); a = connect(path)
        assert release(a,first['lease'],True) and reserve_gpu(a,4500,lambda:devices)['gpu_uuid'] == first['gpu_uuid']
        a.close()
    print('PASS: 11 synthetic checks')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--db',type=Path)
    g = p.add_mutually_exclusive_group()
    g.add_argument('--reserve-mib',type=int); g.add_argument('--release'); g.add_argument('--list',action='store_true')
    p.add_argument('--confirm-stopped',action='store_true')
    a = p.parse_args()
    if a.self_test:
        self_test(); return 0
    if not a.db or (a.reserve_mib is None and not a.release and not a.list):
        p.error('DB and action required')
    a.db.parent.mkdir(parents=True,exist_ok=True)
    db = connect(a.db)
    try:
        if a.reserve_mib is not None:
            result = reserve_gpu(db,a.reserve_mib,inventory)
        elif a.release:
            result = {'status':'RELEASED' if release(db,a.release,a.confirm_stopped) else 'NOT_FOUND'}
        else:
            result = {'status':'OK','leases':list(db.execute('SELECT id,gpu,required FROM leases'))}
        print(json.dumps(result,indent=2))
        return 2 if result['status'] in ('BLOCKED','NOT_FOUND') else 0
    finally:
        db.close()


if __name__ == '__main__':
    raise SystemExit(main())
