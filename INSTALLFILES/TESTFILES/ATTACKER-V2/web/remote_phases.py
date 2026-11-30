"""Remote dispatch through the exact local Slave phase API, runner and reports."""
import time
from remote_job_spec import PHASES, DISCOVERY, phase_parameters, runtime_credentials, RUNTIME_LIMIT
from remote_discovery import terminate
from reports import load_report


def run_phase(config, ident, operation, parameters, *, credentials, stop, record, limit=RUNTIME_LIMIT, module=None):
    if operation == DISCOVERY or operation not in PHASES or config.lab_mode is not True or config.role != 'agent':
        raise ValueError('Explicit Agent Lab Mode and supported phase required.')
    parameters = phase_parameters(operation, parameters)
    credentials = runtime_credentials(operation, credentials)
    if stop.is_set() or limit <= 0:
        return 1
    if module is None:
        import app as module
    pid = PHASES[operation]
    deadline = time.monotonic() + min(RUNTIME_LIMIT, limit)
    process = None
    try:
        # A direct function call under a local request context shares validation,
        # argument construction, execution lock, dry-run and protocol behavior.
        # The job ID is a trusted keyword, never accepted from local HTTP input.
        with module.app.test_request_context('/api/phase/' + pid + '/run', method='POST',
                json=dict(parameters, **credentials)):
            result = module.api_run_phase(pid, remote_incident_id=ident)
            response, code = result if isinstance(result, tuple) else (result, result.status_code)
            if code >= 300:
                return 1
            process = module.campaign_process
        if process is None:
            return 1
        while process.poll() is None:
            if stop.wait(.1) or time.monotonic() >= deadline:
                return 1
        if stop.is_set() or process.returncode != 0:
            return 1
        if parameters.get('dry_run'):
            # The shared local runner prints a preview and creates no report.
            record('PHASE_JOB_COMPLETE', verified=True, report_id=ident, dry_run=True)
            return 0
        report = load_report(module.BASE_DIR / 'reports', ident, enrich=False)
        if (report.get('report_type') != 'standalone_phase' or report.get('phase_id') != pid
                or report.get('incident', {}).get('id') != ident
                or report.get('incident', {}).get('status') != 'complete'
                or not any(p.get('id') == pid and p.get('status') == 'success' for p in report.get('phases', []))):
            return 1
        record('PHASE_JOB_COMPLETE', verified=True, report_id=ident)
        return 0
    finally:
        if process is not None:
            terminate(process)
