#!/usr/bin/env python3
"""Generate and verify local, synthetic file integrity events."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import stat
import sys
from uuid import uuid4


PHASES = {
    'FIM-01': ('Stored Data Manipulation', 'T1565.001', ('modified', 'added')),
    'FIM-02': ('File Deletion', 'T1070.004', ('deleted',)),
}
FILES = {'modified': 'inventory', 'added': 'adjustment', 'deleted': 'fixture'}
ALERT_LIMIT = 4 * 1024 * 1024


def now():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def digest(contents):
    return hashlib.sha256(contents).hexdigest()


def fixture(run_id, event, stage):
    return f'MRNOBODY FIM TEST ONLY\nrun={run_id}\nfile={FILES[event]}\nstate={stage}\n'.encode()


def known_contents(path, *expected):
    checked(path)
    with path.open('rb') as stream:
        return stream.read(max(map(len, expected)) + 1) in expected


def checked(path, directory=False):
    info = path.lstat()
    valid_type = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    if not valid_type or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f'Unexpected file type or link: {path}')
    if not directory and info.st_nlink != 1:
        raise ValueError(f'Unexpected hard link: {path}')
    if hasattr(os, 'getuid') and (info.st_uid != os.getuid() or info.st_mode & 0o022):
        raise ValueError(f'Unexpected file owner or writable permissions: {path}')


class Workspace:
    def __init__(self, home):
        self.root = home.resolve() / 'mrnobody-fim-lab'
        self.files = self.root / 'files'
        self.runs = self.root / 'runs'
        for directory in (self.root, self.files, self.runs):
            directory.mkdir(mode=0o700, exist_ok=True)
            checked(directory, directory=True)

    def state_path(self, run_id):
        if not re.fullmatch(r'[0-9a-f]{32}', run_id):
            raise ValueError('Use the run ID printed by prepare.')
        return self.runs / f'{run_id}.json'

    def path(self, run_id, event):
        return self.files / f'{run_id}-{FILES[event]}.txt'

    def save(self, state):
        target = self.state_path(state['run_id'])
        temp = target.with_suffix(f'.{uuid4().hex}.tmp')
        try:
            with temp.open('x', encoding='utf-8') as stream:
                json.dump(state, stream, indent=2)
                stream.write('\n')
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)

    def load(self, run_id):
        target = self.state_path(run_id)
        checked(target)
        state = json.loads(target.read_text(encoding='utf-8'))
        if state['run_id'] != run_id or state['phase_id'] not in PHASES:
            raise ValueError('Phase state does not match the run.')
        return state

    @contextmanager
    def lock(self, run_id):
        lock = self.state_path(run_id).with_suffix('.lock')
        try:
            with lock.open('x', encoding='utf-8') as stream:
                stream.write(str(os.getpid()))
        except FileExistsError as error:
            raise ValueError(f'Run is locked: {lock}') from error
        try:
            yield
        finally:
            lock.unlink()

    def prepare(self, phase):
        run_id = uuid4().hex
        name, technique, events = PHASES[phase]
        state = dict(schema_version=1, phase_id=phase, run_id=run_id, name=name,
                     mitre_attack=[technique], endpoint=socket.gethostname(),
                     status='preparing', prepared_at=now(), actions=[])
        with self.lock(run_id):
            self.save(state)
            for event in events:
                if event != 'added':
                    with self.path(run_id, event).open('xb') as stream:
                        stream.write(fixture(run_id, event, 'baseline'))
            state['status'] = 'prepared'
            self.save(state)
        return {**state, 'watch_path': str(self.files),
                'expected_files': [str(self.path(run_id, event)) for event in events]}

    def run(self, run_id):
        with self.lock(run_id):
            state = self.load(run_id)
            if state['status'] != 'prepared':
                raise ValueError('Use a prepared run. Prepare a new run to repeat a phase.')
            events = PHASES[state['phase_id']][2]
            for event in events:
                path = self.path(run_id, event)
                if event == 'added':
                    if os.path.lexists(path):
                        raise ValueError(f'Must not overwrite an existing file: {path}')
                elif not known_contents(path, fixture(run_id, event, 'baseline')):
                    raise ValueError(f'Synthetic baseline changed: {path}')

            state.update(status='running', started_at=now())
            self.save(state)
            try:
                for event in events:
                    path = self.path(run_id, event)
                    action = dict(event=event, path=str(path), timestamp=now())
                    before = fixture(run_id, event, 'baseline')
                    after = fixture(run_id, event, 'changed')
                    if event != 'added':
                        action['sha256_before'] = digest(before)
                    if event == 'deleted':
                        path.unlink()
                    else:
                        with path.open('xb' if event == 'added' else 'wb') as stream:
                            stream.write(after)
                        action['sha256_after'] = digest(after)
                    state['actions'].append(action)
                    self.save(state)
                state['status'] = 'completed'
            finally:
                if state['status'] != 'completed':
                    state['status'] = 'failed'
                state['finished_at'] = now()
                self.save(state)
        return state

    def cleanup(self, run_id):
        with self.lock(run_id):
            state = self.load(run_id)
            for event in PHASES[state['phase_id']][2]:
                path = self.path(run_id, event)
                if os.path.lexists(path):
                    expected = [fixture(run_id, event, stage) for stage in ('baseline', 'changed')]
                    if not known_contents(path, *expected):
                        raise ValueError(f'Synthetic file changed outside the phase: {path}')
                    path.unlink()
        return {'run_id': run_id, 'files_removed': True, 'report': str(self.state_path(run_id))}


def alerts(path):
    with path.open('rb') as stream:
        raw = stream.read(ALERT_LIMIT + 1)
    if len(raw) > ALERT_LIMIT:
        raise ValueError('Export a smaller Wazuh alert slice (maximum 4 MiB).')
    text = raw.decode('utf-8-sig').strip()
    if not text:
        return []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        data = [json.loads(line) for line in text.splitlines() if line.strip()]
    if isinstance(data, dict):
        data = data.get('hits', {}).get('hits', [data])
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError('Use Wazuh alert JSON or NDJSON.')
    return data


def alert_path(path):
    # Read a Windows alert export from Linux as well as on its source endpoint.
    if re.match(r'^[A-Za-z]:[\\/]', path):
        return path.replace('\\', '/').casefold()
    return path


def verify(state, agent, records):
    if state['status'] != 'completed':
        raise ValueError('Run the phase successfully before verifying Wazuh evidence.')
    results = []
    for action in state['actions']:
        identifiers = set()
        expected_time = datetime.fromisoformat(action['timestamp']) - timedelta(seconds=1)
        for item in records:
            row = item.get('_source', item)
            fim = row.get('syscheck', {})
            if str(row.get('agent', {}).get('id', '')) != agent or fim.get('event') != action['event']:
                continue
            path = fim.get('path')
            if not isinstance(path, str) or alert_path(path) != alert_path(action['path']):
                continue
            try:
                timestamp = (row.get('timestamp') or row['@timestamp']).replace('Z', '+00:00')
                timestamp = re.sub(r'([+-]\d{2})(\d{2})$', r'\1:\2', timestamp)
                collected_at = datetime.fromisoformat(timestamp)
                if collected_at < expected_time or int(row['rule']['level']) <= 0:
                    continue
            except (KeyError, TypeError, ValueError):
                continue
            hashes = {key: action[key] for key in ('sha256_before', 'sha256_after') if key in action}
            if any(str(fim.get(key, '')).lower() != value for key, value in hashes.items()):
                continue
            alert_id = row.get('id') or item.get('_id')
            if alert_id is not None:
                identifiers.add(str(alert_id))
        results.append({'event': action['event'], 'path': action['path'], 'alert_ids': sorted(identifiers)})
    return dict(schema_version=1, phase_id=state['phase_id'], run_id=state['run_id'],
                mitre_attack=state['mitre_attack'], agent_id=agent, evidence=results,
                status='matched' if all(row['alert_ids'] for row in results) else 'evidence_missing')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('init')
    prepare = commands.add_parser('prepare')
    prepare.add_argument('phase', choices=PHASES)
    for name in ('run', 'verify', 'cleanup'):
        command = commands.add_parser(name)
        command.add_argument('run_id')
        if name == 'verify':
            command.add_argument('--agent-id', required=True)
            command.add_argument('--alerts', type=Path, required=True)
    args = parser.parse_args()
    try:
        workspace = Workspace(Path.home())
        if args.command == 'init':
            result = {'watch_path': str(workspace.files)}
        elif args.command == 'prepare':
            result = workspace.prepare(args.phase)
        elif args.command == 'verify':
            result = verify(workspace.load(args.run_id), args.agent_id, alerts(args.alerts))
        else:
            result = getattr(workspace, args.command)(args.run_id)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f'FIM phase: {error}\n')
    print(json.dumps(result, indent=2))
    return 2 if result.get('status') == 'evidence_missing' else 0


if __name__ == '__main__':
    sys.exit(main())
