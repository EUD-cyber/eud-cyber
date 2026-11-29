"""Bounded adapter for installed P01 Discovery, using the shared execution lock."""
import json
import os
from pathlib import Path
import signal
import subprocess
import time

from planning_api import launch
from remote_job_spec import discovery_parameters, RUNTIME_LIMIT
from reports import load_report

BASE = Path('/opt/nordic-attack')


def terminate(process):
    # A shell child can outlive its leader; always address the whole process group.
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait(timeout=5)


def run_discovery(config, ident, parameters, *, stop, record, base=BASE, limit=RUNTIME_LIMIT):
    from master_jobs import JOB_ID
    if not isinstance(ident, str) or not JOB_ID.fullmatch(ident):
        raise ValueError('Invalid job ID.')
    parameters = discovery_parameters(parameters)  # Revalidate on the executing Agent.
    base = Path(base)
    runner = base / 'scripts/run-phase.sh'
    if not runner.is_file() or not (base / 'scripts/01-discovery.sh').is_file():
        raise ValueError('Installed P01 runner is unavailable.')
    # No inherited phase options, credentials, hooks or Master-supplied env values.
    env = {key: os.environ[key] for key in ('PATH', 'LANG', 'LC_ALL', 'TZ') if key in os.environ}
    env.update(NORDIC_BASE_DIR=str(base), NORDIC_INCIDENT_ID=ident,
               NMAP_UNPRIVILEGED='1',
               MRN_OVERVIEW=json.dumps(dict(type='phase', id='01', name='Discovery',
                   profile={'mode':'normal', 'duration':0}, phases=[{'id':'01'}])))
    directory = base / 'logs/remote-jobs'
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    process = None
    deadline = time.monotonic() + min(RUNTIME_LIMIT, max(0, limit))
    try:
        if stop.is_set() or time.monotonic() >= deadline:
            return 1
        with (directory / (ident + '.log')).open('ab') as log:
            process = launch(base, ['/usr/bin/bash', str(runner), '01', '--subnet', parameters['subnet']],
                cwd=str(base), env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            while process.poll() is None:
                if stop.wait(.1) or time.monotonic() >= deadline:
                    return 1
            if stop.is_set() or process.returncode != 0:
                return 1
            report = load_report(base / 'reports', ident, enrich=False)
            if (report.get('report_type') != 'standalone_phase'
                    or report.get('incident', {}).get('id') != ident
                    or report.get('incident', {}).get('status') != 'complete'
                    or not any(p.get('id') == '01' and p.get('status') == 'success'
                               for p in report.get('phases', []))):
                return 1
            record('P01_JOB_COMPLETE', report_id=ident, verified=True)
            return 0
    finally:
        if process is not None:
            terminate(process)
