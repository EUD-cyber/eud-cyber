'use strict';
(() => {
    const byId = id => document.getElementById(id);
    const workspace = byId('masterJobWorkspace');
    if (!workspace) return;
    const embedded = workspace.dataset.embedded === 'true';
    const form = byId('adminLogin'), input = byId('adminCredential'), logout = byId('adminLogout');
    const message = byId('adminMessage'), control = byId('jobControl'), select = byId('jobAgent');
    const start = byId('jobStart'), refresh = byId('jobRefresh'), list = byId('jobList'), info = byId('jobMessage');
    const discoveryStart = byId('discoveryStart'), subnet = byId('discoverySubnet');
    const remoteKey = 'mrn-phase-pending-v1';
    let remotePending = null, remoteCredentials = null;
    try {
        const saved = JSON.parse(sessionStorage.getItem(remoteKey));
        if (saved && /^[a-z0-9][a-z0-9_-]{0,63}$/.test(saved.agent_id)
                && /^web-[a-f0-9-]{36}$/.test(saved.request_key)
                && ['phase-02-web','phase-03-access'].includes(saved.operation)
                && saved.parameters && typeof saved.parameters === 'object'
                && !Object.hasOwn(saved.parameters, 'password')) remotePending = saved;
    } catch {}
    function saveRemote(value) {
        remotePending = value;
        if (!value) remoteCredentials = null;
        try { if (value) sessionStorage.setItem(remoteKey, JSON.stringify(value)); else sessionStorage.removeItem(remoteKey); } catch {}
    }
    const remoteButtons = ['remoteP02', 'remoteP03'].map(byId);
    const names = {'phase-01-discovery':'P01 Discovery', 'phase-02-web':'P02 Web Discovery', 'phase-03-access':'P03 Initial Access'};
    const terminal = new Set(['succeeded', 'failed', 'stopped']);
    const pendingKey = 'mrn-fixed-p11-pending'; // Request identity only, never an administrator/Agent token.
    let csrf = null, canControl = true, labMode = false, busy = false, loading = false, working = false, agents = [], jobs = [], pending = null;
    let selectedAgent = null, activeJob = null, generation = 0;
    if (embedded) byId('jobAgentPicker').hidden = true;
    try {
        const value = JSON.parse(sessionStorage.getItem(pendingKey));
        if (value && /^[a-z0-9][a-z0-9_-]{0,63}$/.test(value.agent_id)
                && /^web-[a-f0-9-]{36}$/.test(value.request_key)
                && (value.parameters === undefined || (Object.keys(value.parameters || {}).join() === 'subnet'
                    && typeof value.parameters.subnet === 'string' && value.parameters.subnet.length <= 32))) pending = value;
    } catch { /* A new request remains in memory if browser storage is unavailable. */ }
    function savePending(value) {
        pending = value;
        try { if (value) sessionStorage.setItem(pendingKey, JSON.stringify(value)); else sessionStorage.removeItem(pendingKey); } catch {}
    }
    function signedOut(text) {
        csrf = null; control.hidden = true; form.hidden = labMode; logout.hidden = true;
        list.replaceChildren(); agents = []; jobs = []; message.textContent = text;
    }
    function buttons() {
        const online = agents.some(agent => agent.agent_id === select.value && agent.status === 'online');
        const mismatch = embedded && (!selectedAgent || (pending && pending.agent_id !== selectedAgent.agent_id));
        const unavailable = !canControl || !csrf || working || loading || mismatch || (!pending && (!online || activeJob || jobs.some(job => !terminal.has(job.status))));
        start.disabled = unavailable || Boolean(pending?.parameters) || Boolean(remotePending);
        start.textContent = pending && !pending.parameters ? 'Retry the same start request' : 'Start fixed P11 job';
        discoveryStart.disabled = unavailable || Boolean(remotePending) || Boolean(pending && !pending.parameters) || (!pending && !subnet.value.trim());
        discoveryStart.textContent = pending?.parameters ? 'Retry the same P01 request' : 'Start P01 Discovery job';
        subnet.disabled = working || Boolean(pending);
        select.disabled = working || Boolean(pending);
        refresh.disabled = working || loading;
        remoteButtons.forEach((button, index) => {
            const operation = index === 0 ? 'phase-02-web' : 'phase-03-access';
            const retry = remotePending && remotePending.agent_id === select.value && remotePending.operation === operation;
            button.disabled = !labMode || Boolean(pending) || (retry
                ? !csrf || working || loading || !canControl
                : unavailable || Boolean(remotePending));
            button.textContent = retry ? `Retry P${index === 0 ? '02' : '03'} configuration` : index === 0 ? 'Configure P02 Web Discovery' : 'Configure P03 Initial Access';
        });
    }
    async function api(url, options = {}) {
        const transport = embedded && window.mrnFetch && url !== '/api/master/admin/session' ? window.mrnFetch : fetch;
        const result = await transport(url, {credentials:'same-origin', cache:'no-store', redirect:'error', ...options,
            headers:{...(options.body ? {'Content-Type':'application/json', 'X-CSRF-Token':csrf || ''} : {}), ...(options.headers || {})}});
        let body;
        try { body = await result.json(); } catch { throw new Error('Invalid server response. Refresh or retry the same request.'); }
        if (!result.ok) {
            if (result.status === 401) signedOut('Session expired. Log in again to continue.');
            if (result.status === 503) signedOut('Service or administrator credential unavailable. Resolve locally and log in again.');
            const error = new Error(result.status === 429 ? 'Request limit reached; wait at least one minute.' : body.message || 'Request failed.');
            error.status = result.status; throw error;
        }
        return body;
    }
    function node(parent, tag, text, className) {
        const item = document.createElement(tag); if (text !== undefined) item.textContent = text;
        if (className) item.className = className; parent.append(item); return item;
    }
    function renderJobs() {
        list.replaceChildren();
        const visible = embedded ? jobs.filter(job => job.agent_id === selectedAgent?.agent_id) : jobs;
        if (!visible.length) node(list, 'p', 'No remote jobs recorded for this Agent.');
        for (const job of visible) {
            const card = node(list, 'article', undefined, 'report-artifact');
            card.dataset.jobId = job.job_id;
            node(card, 'h3', job.job_id);
            node(card, 'p', 'Agent: ' + job.agent_id);
            node(card, 'p', 'Operation: ' + (names[job.operation] || 'Fixed P11 beacons'));
            node(card, 'p', 'Status: ' + job.status + (job.stop_requested ? ' · stop requested' : ''));
            node(card, 'p', 'Deadline: ' + new Date(job.deadline * 1000).toLocaleString());
            if (job.reason) node(card, 'p', 'Reason: ' + job.reason);
            if (names[job.operation]) {
                node(card, 'p', 'Inputs: ' + JSON.stringify(job.parameters || {}));
                node(card, 'p', 'Incident ID: ' + job.incident_id);
                node(card, 'p', 'Report may take a heartbeat/report sync to arrive. Job status alone is not sensor detection evidence.');
                const report = node(card, job.parameters?.dry_run ? 'span' : 'a', job.parameters?.dry_run ? 'Dry Run preview only; no phase report is produced, as on the local Slave.' : job.operation === 'phase-01-discovery' ? 'View synchronized P01 report' : 'View synchronized phase report');
                report.href = '/api/master/agents/' + encodeURIComponent(job.agent_id) + '/reports/' + encodeURIComponent(job.incident_id);
            } else {
            const link = node(card, 'a', 'View Receiver events for this job');
            link.href = '/api/master/receiver/events?' + new URLSearchParams({agent_id:job.agent_id, campaign_id:job.job_id});
            link.target = '_blank'; link.rel = 'noopener noreferrer';
            const validation = node(card, 'a', 'Compare imported sensor evidence for this job');
            validation.href = '/master/validation?' + new URLSearchParams({agent_id:job.agent_id, campaign_id:job.job_id});
            }
            const stop = node(card, 'button', 'Stop this job', 'button button-stop'); stop.type = 'button';
            stop.disabled = !canControl || working || terminal.has(job.status) || job.stop_requested;
            stop.addEventListener('click', async () => {
                if (!canControl || working || (embedded && job.agent_id !== selectedAgent?.agent_id)
                        || !confirm('Stop remote job ' + job.job_id + ' on ' + job.agent_id + '?')) return;
                working = true; buttons(); renderJobs();
                try {
                    const body = await api('/api/master/admin/jobs/' + encodeURIComponent(job.job_id) + '/stop',
                        {method:'POST', body:JSON.stringify({confirm_job_id:job.job_id})});
                    info.textContent = body.job.status === 'stopped' ? 'Job stopped. Inspect its retained report or Receiver evidence.'
                        : 'Stop requested. Waiting for the Agent or deadline; inspect evidence before assuming execution has stopped.';
                } catch (error) { info.textContent = error.message; }
                finally { working = false; await load(); }
            });
        }
    }
    async function load() {
        if (!csrf || loading || working || (embedded && !selectedAgent)) return;
        const current = ++generation, target = selectedAgent?.agent_id;
        loading = true; buttons();
        try {
            const [agentData, jobData] = await Promise.all([api('/api/master/agents'), api('/api/master/admin/jobs'
                + (embedded ? '?agent_id=' + encodeURIComponent(target) : ''))]);
            if (!csrf || current !== generation) return;
            if (!Array.isArray(agentData.agents) || !Array.isArray(jobData.jobs)) throw new Error('Invalid inventory response.');
            agents = agentData.agents; jobs = jobData.jobs;
            activeJob = embedded ? jobData.active_job || null : null;
            const selected = embedded ? target : pending ? pending.agent_id : select.value;
            select.replaceChildren(); const empty = node(select, 'option', 'Select one online Agent'); empty.value = '';
            for (const agent of agents) {
                const item = node(select, 'option', (agent.name || agent.agent_id) + ' · ' + agent.agent_id + ' · ' + agent.status);
                item.value = agent.agent_id; item.disabled = agent.status !== 'online';
            }
            if (agents.some(agent => agent.agent_id === selected)) select.value = selected;
            if (embedded) byId('jobAgentScope').textContent = 'Agent: ' + (selectedAgent.name || target) + ' · ' + target + ' · ' + selectedAgent.status;
            if (pending) info.textContent = 'Unresolved start for ' + pending.agent_id
                + (embedded && pending.agent_id !== target ? '. Open that Agent to retry; the request cannot be moved to another Agent.'
                    : '. Retry uses the same request key and cannot create a second job.');
            else if (activeJob && activeJob.agent_id !== target) info.textContent = 'Remote queue busy: Agent ' + activeJob.agent_id + ' has an active job.';
            renderJobs();
            byId('jobRefreshStatus').textContent = 'Refreshed ' + new Date().toLocaleTimeString() + ' · every 5 seconds while visible';
        } catch (error) {
            if (current !== generation) return;
            agents = []; jobs = []; select.replaceChildren(); list.replaceChildren();
            info.textContent = error.message + ' Inventory is unavailable; no start was sent.';
        } finally { if (current === generation) { loading = false; buttons(); } }
    }
    async function session(method = 'GET', credential) {
        if (busy || working) return;
        busy = true; form.querySelector('button').disabled = true; logout.disabled = true; input.value = '';
        try {
            const body = await api('/api/master/admin/session', method === 'GET' ? {} :
                {method, body:JSON.stringify(method === 'POST' ? {credential} : {})});
            if (body.authenticated === true && typeof body.csrf === 'string') {
                if (!embedded && document.body.dataset.loginRedirect) {
                    location.assign(document.body.dataset.loginRedirect);
                    return;
                }
                labMode = body.lab_mode === true;
                canControl = body.web_job_control !== false;
                csrf = body.csrf; form.hidden = canControl; logout.hidden = !canControl; control.hidden = false;
                if (body.lab_mode === true) {
                    form.hidden = true; logout.hidden = true;
                    byId('adminSessionHint').textContent = 'Lab Mode has no login session or activation step. All visitors to this Master can control its registered Slaves.';
                    const hint = byId('adminAccessHint');
                    hint.textContent = 'Lab Mode controls are available automatically. Select a registered online Slave and choose an allowlisted P01, P02, P03 or fixed P11 job.';
                    byId('jobWorkerHint').textContent = 'Lab Mode automatically enables the allowlisted job worker on configured Slaves. Online still proves heartbeat contact only. A queued job expires after 180 seconds.';
                }
                message.textContent = body.lab_mode === true ? (canControl
                    ? 'Lab Mode: controls ready. No login or activation required. Remote jobs support P01/P02/P03 and fixed P11.'
                    : 'Lab Mode: control service unavailable. Refresh and retry.')
                    : 'Administrator authenticated. Remote jobs support P01/P02/P03 and fixed P11.';
                if (embedded) {
                    byId('adminAccessHint').hidden = true;
                    byId('adminSessionHint').hidden = true;
                    message.textContent = 'P01/P02/P03 and fixed P11 jobs for the selected Agent.';
                }
                await load();
            } else signedOut('Logged out.');
        } catch (error) { signedOut(error.status === 503 ? 'Administrator authentication is not configured or unavailable. Provision it locally on Master.' : error.message); }
        finally { busy = false; form.querySelector('button').disabled = false; logout.disabled = false; }
    }
    form.addEventListener('submit', event => { event.preventDefault(); session('POST', input.value); });
    logout.addEventListener('click', () => session('DELETE'));
    select.addEventListener('change', buttons);
    refresh.addEventListener('click', load);
    async function startJob(discovery) {
        if ((discovery ? discoveryStart : start).disabled || working) return;
        if (discovery && !pending && !confirm('Start P01 Discovery on Agent ' + select.value + ' for ' + subnet.value.trim()
                + '?\nThis sends TCP discovery traffic from the Slave. Maximum runtime: 100 seconds.')) return;
        working = true; buttons(); renderJobs();
        const firstAttempt = !pending;
        if (!pending) savePending({agent_id:select.value, request_key:'web-' + Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2,'0')).join('')
            .replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, '$1-$2-$3-$4-$5'),
            ...(discovery ? {parameters:{subnet:subnet.value.trim()}} : {})});
        try {
            const request = pending;
            const body = await api(request.parameters ? '/api/master/admin/phase-jobs' : '/api/master/admin/jobs', {method:'POST', body:JSON.stringify(request)});
            if (!body.job || typeof body.job.job_id !== 'string' || body.job.agent_id !== request.agent_id) throw new Error('Start response was not verified; retry the same request.');
            savePending(null); info.textContent = 'Agent ' + request.agent_id + ' · Job ' + body.job.job_id + ': ' + body.job.status + '. Waiting for Agent polling.';
        } catch (error) {
            // A rejected retry says nothing about an earlier ambiguous attempt.
            if (firstAttempt && [400, 403, 409].includes(error.status)) savePending(null);
            info.textContent = error.message;
        } finally { working = false; await load(); }
    }
    start.addEventListener('click', () => startJob(false));
    discoveryStart.addEventListener('click', () => startJob(true));
    subnet.addEventListener('input', buttons);
    remoteButtons.forEach((button, index) => button.addEventListener('click', async () => {
        try {
            const agent = agents.find(item => item.agent_id === select.value);
            if (!agent || button.disabled) return;
            await window.mrnConfigureRemotePhase(agent, index === 0 ? '02' : '03');
            if (remotePending) {
                const pid = index === 0 ? '02' : '03';
                for (const [key, value] of Object.entries(remotePending.parameters)) {
                    const input = byId(`phase-${pid}-${key}`);
                    if (input) input.value = String(value);
                }
                byId('remotePhaseScope').textContent += ' Unresolved start: retry uses the original inputs and request key. Re-enter the password after a page reload.';
            }
        } catch (error) { byId('remotePhaseMessage').textContent = error.message; }
    }));
    window.mrnStartRemotePhase = async (agent, phase, data) => {
        if (!labMode || !csrf || !canControl || working || pending) throw new Error('Remote controls unavailable. Open this Agent and refresh.');
        if (!['02', '03'].includes(phase.id)) throw new Error('Phase outside this batch.');
        if (remotePending && (remotePending.agent_id !== agent.agent_id || remotePending.operation !== (phase.id === '02' ? 'phase-02-web' : 'phase-03-access'))) {
            throw new Error('An unresolved start belongs to another Agent/phase. Retry there first.');
        }
        const parameters = {...data}, credentials = {};
        if (Object.hasOwn(parameters, 'password')) { credentials.password = parameters.password; delete parameters.password; }
        if (!remotePending) {
            saveRemote({agent_id:agent.agent_id, request_key:'web-' + crypto.randomUUID(),
                operation:phase.id === '02' ? 'phase-02-web' : 'phase-03-access', parameters});
            remoteCredentials = credentials;
        }
        if (!remoteCredentials) remoteCredentials = credentials; // Re-enter after reload; only public inputs were persisted.
        working = true; buttons();
        try {
            const result = await api('/api/master/admin/phase-jobs', {method:'POST', body:JSON.stringify({...remotePending, credentials:remoteCredentials})});
            if (!result.job || !/^MRN-job-[0-9a-f]{32}$/.test(result.job.job_id)
                    || result.job.agent_id !== agent.agent_id || result.job.operation !== remotePending.operation) throw new Error('Unverified start response. Retry the same request.');
            saveRemote(null);
            return result.job;
        } catch (error) {
            if ([400, 403, 409].includes(error.status)) saveRemote(null);
            throw error;
        } finally { working = false; buttons(); }
    };
    const visible = () => !document.hidden && (!embedded || (!workspace.hidden && byId('page-agents')?.classList.contains('app-page-active')));
    const refreshVisible = () => { if (visible()) {
        if (embedded && selectedAgent && !csrf) selectContext(selectedAgent);
        else load();
    }};
    document.addEventListener('visibilitychange', refreshVisible);
    setInterval(refreshVisible, 5000);
    async function selectContext(agent) {
        if (!embedded) return;
        const changed = selectedAgent?.agent_id !== agent?.agent_id;
        selectedAgent = agent; generation++; loading = false;
        workspace.hidden = !agent;
        if (changed) {
            jobs = []; activeJob = null; list.replaceChildren(); info.textContent = '';
            if (!pending) subnet.value = '';
        }
        if (pending?.parameters && pending.agent_id === agent?.agent_id) subnet.value = pending.parameters.subnet;
        buttons();
        if (!agent || !visible()) return;
        if (!csrf) { await window.mrnLabSessionReady; await session(); }
        else await load();
    }
    if (embedded) {
        window.addEventListener('mrn-agent-selected', event => selectContext(event.detail));
        try { selectContext(JSON.parse(workspace.dataset.agentContext || 'null')); } catch {}
    } else session();
})();
