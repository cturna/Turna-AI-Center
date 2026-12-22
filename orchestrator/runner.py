#!/usr/bin/env python3
"""Local text inference worker; never runs shell commands or cloud requests."""
import argparse
import http.client
import json
import sqlite3
import tempfile
import uuid
from pathlib import Path


class Retryable(Exception):
    pass


class Ollama:
    def __init__(self, port):
        if port not in (11434, 11435):
            raise ValueError('Only approved loopback ports are allowed')
        self.port = port

    def request(self, method, path, payload=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=120)
        try:
            body = None if payload is None else json.dumps(payload).encode('utf-8')
            conn.request(method, path, body, {'Content-Type': 'application/json'})
            response = conn.getresponse()
            if response.status in (429, 503):
                raise Retryable('provider busy')
            if response.status != 200:
                raise RuntimeError('unexpected HTTP status: %d' % response.status)
            raw = response.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                raise RuntimeError('response exceeds size limit')
            return json.loads(raw)
        finally:
            conn.close()

    def generate(self, model, prompt):
        if not isinstance(model, str) or not model.strip() or 'cloud' in model.lower():
            raise ValueError('Choose an approved local model tag')
        tags = self.request('GET', '/api/tags')
        if model not in {m['name'] for m in tags['models']}:
            raise Retryable('model not installed')
        result = self.request('POST', '/api/generate', {
            'model': model, 'prompt': prompt, 'stream': False,
            'options': {'num_predict': 1024}})
        if result.get('done') is not True or not isinstance(result.get('response'), str):
            raise RuntimeError('invalid generation response')
        return result['response']


def init(db):
    db.execute('CREATE TABLE IF NOT EXISTS jobs (id TEXT PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL, result TEXT)')
    db.execute('CREATE TABLE IF NOT EXISTS attempts (job TEXT, route TEXT, decision TEXT, state TEXT)')
    db.commit()


def enqueue(db, task, prompt):
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 32000:
        raise ValueError('Prompt must contain 1–32000 characters')
    if task.get('risk') not in ('low', 'medium') or set(task.get('capabilities', [])) != {'text'}:
        raise ValueError('Worker supports low/medium risk text tasks only')
    job = uuid.uuid4().hex
    with db:
        db.execute('INSERT INTO jobs VALUES (?, ?, ?, NULL)', (job, json.dumps({'task': task, 'prompt': prompt}), 'QUEUED'))
    return job


def execute(db, job, routes, models, backend, planner):
    with db:
        claimed = db.execute("UPDATE jobs SET state='RUNNING' WHERE id=? AND state IN ('QUEUED','INTERRUPTED','BLOCKED')", (job,)).rowcount
    if not claimed:
        raise ValueError('Job not eligible; RUNNING jobs require manual recovery')
    def finish(state, result=None):
        with db:
            db.execute('UPDATE jobs SET state=?, result=? WHERE id=?', (state, result, job))
        return state
    try:
        payload = json.loads(db.execute('SELECT payload FROM jobs WHERE id=?', (job,)).fetchone()[0])
        task = payload['task']
        if task.get('risk') not in ('low', 'medium') or set(task.get('capabilities', [])) != {'text'}:
            return finish('BLOCKED')
        local = [r for r in routes if r.get('location') == 'local' and isinstance(models.get(r.get('id')), str) and models[r['id']].strip()]
        receipt = planner(task, local)
        if receipt['status'] != 'PLANNED':
            return finish('BLOCKED')
        allowed = {r['id'] for r in local}
        candidates = [receipt['selected']] + receipt['fallbacks']
        for candidate in candidates[:3]:
            route = candidate['executor']
            if route not in allowed or candidate.get('reviewer') is not None:
                return finish('BLOCKED')
            with db:
                db.execute('INSERT INTO attempts VALUES (?, ?, ?, ?)', (job, route, receipt['decision_id'], 'STARTED'))
            try:
                result = backend.generate(models[route], payload['prompt'])
            except Retryable:
                state = 'RETRYABLE'
            except KeyboardInterrupt:
                raise
            except Exception:
                state = 'FAILED'
            else:
                state = 'COMPLETED_UNVERIFIED'
            with db:
                db.execute("UPDATE attempts SET state=? WHERE job=? AND route=? AND decision=? AND state='STARTED'", (state, job, route, receipt['decision_id']))
                if state == 'COMPLETED_UNVERIFIED':
                    db.execute('UPDATE jobs SET state=?, result=? WHERE id=?', (state, result, job))
            if state == 'COMPLETED_UNVERIFIED':
                return state
            if state != 'RETRYABLE':
                return finish('FAILED')
        return finish('BLOCKED')
    except KeyboardInterrupt:
        return finish('INTERRUPTED')
    except Exception:
        return finish('FAILED')


def self_test():
    task = {'risk': 'low', 'capabilities': ['text']}
    routes = [{'id': 'a', 'location': 'local'}, {'id': 'b', 'location': 'local'}, {'id': 'c', 'location': 'cloud'}]
    models = {k: k for k in 'abc'}
    def planner(t, rs):
        assert all(r['location'] == 'local' for r in rs)
        return {'status': 'PLANNED', 'decision_id': uuid.uuid4().hex, 'selected': {'executor': 'a'}, 'fallbacks': [{'executor': 'b'}]}
    class Fake:
        def __init__(self, error):
            self.error, self.calls = error, []
        def generate(self, model, prompt):
            self.calls.append(model)
            if model == 'a' and self.error:
                raise self.error
            return 'synthetic result'
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'jobs.db'
        db = sqlite3.connect(path); init(db)
        for error, expected, calls in [(None,'COMPLETED_UNVERIFIED',['a']), (Retryable(),'COMPLETED_UNVERIFIED',['a','b']), (RuntimeError(),'FAILED',['a']), (KeyboardInterrupt(),'INTERRUPTED',['a'])]:
            job = enqueue(db, task, 'test'); fake = Fake(error)
            assert execute(db, job, routes, models, fake, planner) == expected
            assert fake.calls == calls
        db.close(); db = sqlite3.connect(path)
        assert execute(db, job, routes, models, Fake(None), planner) == 'COMPLETED_UNVERIFIED'
        assert db.execute('SELECT result FROM jobs WHERE id=?', (job,)).fetchone()[0] == 'synthetic result'
        try: execute(db, job, routes, models, Fake(None), planner)
        except ValueError: pass
        else: raise AssertionError('duplicate execution')
        try: enqueue(db, dict(task, risk='high'), 'test')
        except ValueError: pass
        else: raise AssertionError('high risk accepted')
        try: Ollama(80)
        except ValueError: pass
        else: raise AssertionError('unexpected port accepted')
        db.close()
    worker = Ollama(11434)
    def deny_request(*args, **kwargs):
        raise AssertionError('Cloud-tag rejection must happen before any request')
    worker.request = deny_request
    try: worker.generate('example:cloud', 'test')
    except ValueError: pass
    else: raise AssertionError('cloud tag accepted')
    print('PASS: success, fallback, stop, interruption, persisted retry, duplicate guard, high-risk guard, port guard, cloud-tag guard')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--self-test', action='store_true')
    p.add_argument('--db', type=Path)
    p.add_argument('--task', type=Path); p.add_argument('--prompt-file', type=Path)
    p.add_argument('--job'); p.add_argument('--routes', type=Path); p.add_argument('--models', type=Path)
    p.add_argument('--port', type=int, choices=(11434,11435), default=11435)
    a = p.parse_args()
    if a.self_test:
        self_test(); return 0
    if not a.db or not a.routes or not a.models or (not a.job and not (a.task and a.prompt_file)):
        p.error('DB, routes, models and job ID or task/prompt file required')
    from orchestrator import plan
    routes = json.loads(a.routes.read_text(encoding='utf-8'))
    models = json.loads(a.models.read_text(encoding='utf-8'))
    a.db.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(a.db) as db:
        init(db)
        job = a.job or enqueue(db, json.loads(a.task.read_text(encoding='utf-8')), a.prompt_file.read_text(encoding='utf-8'))
        print('Job:', job, flush=True)
        state = execute(db, job, routes, models, Ollama(a.port), plan)
        print('State:', state)
        return 0 if state == 'COMPLETED_UNVERIFIED' else 2


if __name__ == '__main__':
    raise SystemExit(main())
