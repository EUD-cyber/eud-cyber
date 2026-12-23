"use strict";
document.getElementById('refreshReportsButton')?.addEventListener('click', () => refreshReports());
// Existing local Master mutations share the same administrator/CSRF boundary.
window.mrnFetch = async (url, options = {}) => {
    if (document.body.dataset.masterAdmin !== 'true') return fetch(url, options);
    const target = new URL(url, location.href);
    if (target.origin !== location.origin) throw new Error('Same-origin requests only.');
    const headers = new Headers(options.headers || {});
    const method = (options.method || 'GET').toUpperCase();
    if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
        const result = await fetch('/api/master/admin/session', {cache:'no-store', credentials:'same-origin', redirect:'error'});
        if (!result.ok) throw new Error('Administrator login required at /master/admin.');
        const session = await result.json();
        if (session.lab_mode && !session.web_job_control) throw new Error('Lab controls are temporarily unavailable. Refresh and retry.');
        if (!session.authenticated || typeof session.csrf !== 'string') throw new Error('Administrator session unavailable.');
        headers.set('X-CSRF-Token', session.csrf);
    }
    return fetch(url, {...options, headers, credentials:'same-origin', redirect:'error'});
};

// Explicit Lab Mode opens controls automatically; no login or activation step.
if (document.getElementById('labAccessStatus')) {
    window.mrnLabSessionReady = fetch('/api/master/admin/session', {cache:'no-store', credentials:'same-origin', redirect:'error'})
        .then(async result => {
            if (!result.ok) throw new Error('Access status unavailable');
            const access = await result.json();
            document.getElementById('labAccessStatus').textContent = access.web_job_control === true
                ? 'Lab Mode: controls are ready. No login or activation is required.'
                : 'Lab Mode: controls are unavailable. Refresh and retry.';
        }).catch(() => {
            document.getElementById('labAccessStatus').textContent = 'Lab Mode: access status unavailable. Refresh and retry.';
        });
}

/*
============================================================
 Nordic Manufacturing A/S
 MrNobody Incident Platform

 Web GUI Controller
============================================================
*/


// ==========================================================
// ELEMENTS
// ==========================================================

const startButton =
    document.getElementById("startButton");

const stopButton =
    document.getElementById("stopButton");

const refreshInventoryButton =
    document.getElementById("refreshInventoryButton");

const refreshLogButton =
    document.getElementById("refreshLogButton");

const systemStatus =
    document.getElementById("systemStatus");

const incidentId =
    document.getElementById("incidentId");

const messageBox =
    document.getElementById("messageBox");

const campaignLog =
    document.getElementById("campaignLog");

const inventoryTable =
    document.getElementById("inventoryTable");

const phaseGrid =
    document.getElementById("phaseGrid");

const phaseDetail =
    document.getElementById("phaseDetail");

const updateButton =
    document.getElementById("updateButton");

// ==========================================================
// POLLING
// ==========================================================

const STATUS_INTERVAL = 2000;
const INVENTORY_INTERVAL = 3000;
const LOG_INTERVAL = 2000;

let statusTimer = null;
let inventoryTimer = null;
let logTimer = null;

let campaignWasRunning = false;
let selectedScenario = null;
let campaignLiveReady = false;

function configureCampaignLiveLab(deployment, reset = false) {
    if (deployment !== undefined) campaignLiveReady = deployment?.role === 'agent'
        && deployment.config_status === 'loaded' && deployment.master_url_configured === true;
    const full = !selectedScenario || selectedScenario.id === 'full-incident';
    const section = document.getElementById('campaignLiveLabFields');
    if (!section) return;
    section.hidden = !full || !campaignLiveReady;
    for (const id of ['campaignP06LiveLab', 'campaignP11LiveLab']) {
        const field = document.getElementById(id);
        if (reset || !full || !campaignLiveReady) field.checked = false;
        field.disabled = !full || !campaignLiveReady;
    }
    for (const [id, value] of [['campaignBeaconInterval',30], ['campaignBeaconDuration',180], ['campaignBeaconCount',6]]) {
        const field = document.getElementById(id);
        if (reset) field.value = value;
        field.disabled = !full || !campaignLiveReady || !document.getElementById('campaignP11LiveLab').checked;
    }
    document.getElementById('campaignLiveLabStatus').textContent = campaignLiveReady
        ? 'Paired Agent configuration is present; Master connectivity and identity are verified at execution. Runtime-only choices, never saved in a scenario or schedule.'
        : 'Run this on a configured paired Slave Agent. Master/standalone or unavailable configuration cannot enable campaign Live Lab.';
}

function campaignLiveSelection() {
    const full = !selectedScenario || selectedScenario.id === 'full-incident';
    const result = {p06_live_lab: full && document.getElementById('campaignP06LiveLab')?.checked === true,
                    p11_live_lab: full && document.getElementById('campaignP11LiveLab')?.checked === true};
    if ((result.p06_live_lab || result.p11_live_lab) && !campaignLiveReady) throw new Error('A configured paired Slave Agent is required for Live Lab.');
    if (result.p11_live_lab) {
        for (const [key,id,min,max] of [['beacon_interval','campaignBeaconInterval',10,300],
                ['beacon_duration','campaignBeaconDuration',60,1800], ['beacon_count','campaignBeaconCount',1,60]]) {
            const value = Number(document.getElementById(id).value);
            if (!Number.isInteger(value) || value < min || value > max) throw new Error(key + ' must be ' + min + '–' + max + '.');
            result[key] = value;
        }
        if (result.beacon_interval > result.beacon_duration) throw new Error('Beacon interval must fit its duration.');
    }
    return result;
}
for (const id of ['campaignP06LiveLab', 'campaignP11LiveLab']) {
    document.getElementById(id)?.addEventListener('change', () => configureCampaignLiveLab());
}


// ==========================================================
// API
// ==========================================================

async function apiGet(url) {

    const response = await fetch(
        url,
        {
            cache: "no-store"
        }
    );

    if (!response.ok) {

        throw new Error(
            `HTTP ${response.status}`
        );
    }

    return await response.json();
}


async function apiPost(url, data = {}, timeoutMs = 0) {

    const response = await (window.mrnFetch || fetch)(
        url,
        {
            method: "POST",

            headers: {
                "Content-Type":
                    "application/json"
            },

            body: JSON.stringify(data),
            ...(timeoutMs ? {signal: AbortSignal.timeout(timeoutMs)} : {})
        }
    );

    let result;
    try { result = await response.json(); }
    catch (_) { throw new Error(`HTTP ${response.status}: server returned an invalid response. Check the web service and proxy.`); }

    if (!response.ok) {

        throw new Error(
            result.message ||
            result.error ||
            `HTTP ${response.status}`
        );
    }

    return result;
}

async function apiPostForm(url, formData) {

    const response = await (window.mrnFetch || fetch)(
        url,
        {
            method: "POST",
            body: formData
        }
    );

    const result =
        await response.json();

    if (!response.ok) {

        throw new Error(
            result.message ||
            result.error ||
            `HTTP ${response.status}`
        );
    }

    return result;
}

// ==========================================================
// MESSAGES
// ==========================================================

function showMessage(
    message,
    type = "info"
) {

    if (!messageBox) {
        return;
    }

    messageBox.textContent =
        message;

    messageBox.className =
        `message-box message-${type}`;

    messageBox.classList.remove(
        "hidden"
    );
}


function hideMessage() {

    if (!messageBox) {
        return;
    }

    messageBox.classList.add(
        "hidden"
    );
}


// ==========================================================
// CONFIGURATION
// ==========================================================

// Mark edits before the asynchronous config request, including an intentional clear.
const exfilDestination = document.getElementById("incidentIp");
exfilDestination?.addEventListener("input", () => { exfilDestination.dataset.edited = "true"; });

function suggestReceiverDestination(input, value) {
    if (input && !input.value && input.dataset.edited !== "true") {
        input.value = typeof value === "string" ? value : "";
    }
}

async function loadConfiguration() {

    try {

        const config =
            await apiGet(
                "/api/config"
            );


        // --------------------------------------------------
        // General
        // --------------------------------------------------

        const incidentIp =
            document.getElementById(
                "incidentIp"
            );

        const webPorts =
            document.getElementById(
                "webPorts"
            );

        const exfilPort =
            document.getElementById(
                "exfilPort"
            );


        // --------------------------------------------------
        // Linux / SSH
        // --------------------------------------------------

        const sshUser =
            document.getElementById(
                "sshUser"
            );

        const sshPort =
            document.getElementById(
                "sshPort"
            );


        // --------------------------------------------------
        // Windows / RDP
        // --------------------------------------------------

        const rdpUser =
            document.getElementById(
                "rdpUser"
            );

        const rdpPort =
            document.getElementById(
                "rdpPort"
            );


        // --------------------------------------------------
        // Populate general defaults
        // --------------------------------------------------

        suggestReceiverDestination(incidentIp, config.receiver_suggestions?.ipv4);


        if (webPorts) {

            webPorts.value =
                config.web_ports ||
                "80,443,3010,8080,8443";
        }


        if (exfilPort) {

            exfilPort.value =
                config.exfil_port ||
                "9090";
        }


        // --------------------------------------------------
        // Populate Linux defaults
        // --------------------------------------------------

        if (sshUser) {

            sshUser.value =
                config.ssh_username ||
                "ubuntu";
        }


        if (sshPort) {

            sshPort.value =
                config.ssh_port ||
                "22";
        }


        // --------------------------------------------------
        // Populate Windows defaults
        // --------------------------------------------------

        if (rdpUser) {

            rdpUser.value =
                config.rdp_username ||
                "Administrator";
        }


        if (rdpPort) {

            rdpPort.value =
                config.rdp_port ||
                "3389";
        }

    }

    catch (error) {

        console.error(
            "Configuration error:",
            error
        );

        showMessage(
            "Unable to load campaign configuration.",
            "error"
        );
    }
}


// ==========================================================
// SYSTEM STATUS
// ==========================================================

function setSystemStatus(status) {

    if (!systemStatus) {
        return;
    }

    const normalized =
        String(status || "idle")
            .toLowerCase();

    systemStatus.className =
        "status-badge";

    switch (normalized) {

        case "running":

            systemStatus.textContent =
                "RUNNING";

            systemStatus.classList.add(
                "status-running"
            );

            break;


        case "complete":

            systemStatus.textContent =
                "COMPLETE";

            systemStatus.classList.add(
                "status-complete"
            );

            break;


        case "failed":

            systemStatus.textContent =
                "FAILED";

            systemStatus.classList.add(
                "status-failed"
            );

            break;


        case "stopped":

            systemStatus.textContent =
                "STOPPED";

            systemStatus.classList.add(
                "status-stopped"
            );

            break;


        default:

            systemStatus.textContent =
                "IDLE";

            systemStatus.classList.add(
                "status-idle"
            );
    }
}

// ==========================================================
// PHASE DISCOVERY
// ==========================================================

/* Registry-driven product views. These projections never change execution state. */
const MrnUI = (() => {
    let techniques = [], selected = null, dashboardPending = false, dashboardLoaded = 0, executionStatuses = {};
    const byId = id => document.getElementById(id);
    function node(parent, tag, text, cls) {
        const el = document.createElement(tag);
        if (text !== undefined && text !== null) el.textContent = String(text);
        if (cls) el.className = cls;
        if (parent) parent.appendChild(el);
        return el;
    }
    const education = item => item.education || {};
    const tactics = item => education(item).tactics || String(item.mitre?.tactic || '').split(/[,|]/).map(x => x.trim()).filter(Boolean);
    const all = get => [...new Set(techniques.flatMap(get))].sort();
    const filters = {techniqueTactic: tactics, techniquePlatform: x => education(x).platforms || [], techniqueMode: x => education(x).supported_modes || [], techniqueReadiness: x => [education(x).readiness || 'Unknown']};
    const tacticIds = {'Reconnaissance':'TA0043','Resource Development':'TA0042','Initial Access':'TA0001','Execution':'TA0002','Persistence':'TA0003','Privilege Escalation':'TA0004','Stealth':'TA0005','Defense Evasion':'TA0005','Defense Impairment':'TA0112','Credential Access':'TA0006','Discovery':'TA0007','Lateral Movement':'TA0008','Collection':'TA0009','Command and Control':'TA0011','Exfiltration':'TA0010','Impact':'TA0040'};
    function badge(parent, text, type = 'platform') {
        const tone = type === 'tactic' ? /Impact|Impairment|Access/.test(text) ? 'red' : /Discovery|Collection/.test(text) ? 'yellow' : 'purple' : 'neutral';
        return node(parent, 'span', text, `tech-badge badge-${tone}`);
    }
    function action(parent, text, callback, cls = 'button') {
        const b = node(parent, 'button', text, cls); b.type = 'button'; b.addEventListener('click', callback); return b;
    }
    function external(parent, text, href) {
        const a = node(parent, 'a', text); a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a;
    }
    function select(item, focus = false) {
        const values = Object.fromEntries(Object.keys(filters).map(key => [key, byId(key)?.value || '']));
        if (!matches(item, byId('techniqueSearch')?.value || '', values)) {
            for (const key of Object.keys(filters)) if (byId(key)) byId(key).value = '';
            if (byId('techniqueSearch')) byId('techniqueSearch').value = '';
        }
        selected = item.id;
        renderPhaseDetail(item);
        renderList();
        if (focus) byId('phaseDetail')?.focus();
    }
    function matches(item, query, values) {
        const e = education(item);
        const haystack = [item.id, `P${item.id}`, item.name, e.description, ...tactics(item), ...(item.mitre?.techniques || [])].join(' ').toLowerCase();
        return (!query || haystack.includes(query.trim().toLowerCase())) && Object.entries(filters).every(([key, get]) => !values[key] || get(item).includes(values[key]));
    }
    function renderList() {
        const root = byId('phaseGrid'); if (!root) return;
        const scroll = root.scrollTop;
        root.replaceChildren();
        const values = Object.fromEntries(Object.keys(filters).map(key => [key, byId(key)?.value || '']));
        const items = techniques.filter(item => matches(item, byId('techniqueSearch')?.value || '', values));
        const count = byId('techniqueResultCount'); if (count) count.textContent = `${items.length} of ${techniques.length} Attack Techniques`;
        if (!items.length) node(root, 'p', 'No Attack Techniques match these filters. Clear a filter or try another search.', 'empty-state');
        items.forEach(item => {
            const e = education(item);
            const card = action(root, '', () => select(item), 'phase-card technique-card' + (selected === item.id ? ' phase-selected' : ''));
            card.dataset.phase = item.id; card.setAttribute('aria-pressed', String(selected === item.id));
            node(card, 'span', `P${item.id}`, 'phase-number');
            const info = node(card, 'span', undefined, 'phase-info');
            node(info, 'strong', item.name);
            const badges = node(info, 'span', undefined, 'tech-badges');
            tactics(item).forEach(t => badge(badges, t, 'tactic'));
            (e.platforms || []).forEach(p => badge(badges, p));
            node(info, 'span', e.description || 'Description not yet documented.', 'tech-description');
            node(info, 'span', e.readiness || 'Unknown', 'readiness-label');
            const state = item.execution_kind === 'local_fim' ? window.mrnFimTechniqueStatus?.() : executionStatuses[item.id];
            const label = {running:'Running',complete:'Complete',failed:'Failed',skipped:'Skipped',disabled:'Skipped',partial:'Partial',interrupted:'Interrupted'}[state] || 'Not run';
            node(card, 'span', label, 'phase-status');
            if (['running','complete','failed','skipped','partial','interrupted'].includes(state)) card.classList.add(`phase-${state}`);
        });
        root.scrollTop = scroll;
    }
    window.addEventListener?.('mrn-fim-status', renderList);
    function applyTactic(tactic) {
        for (const key of Object.keys(filters)) if (byId(key)) byId(key).value = '';
        if (byId('techniqueSearch')) byId('techniqueSearch').value = '';
        if (byId('techniqueTactic')) byId('techniqueTactic').value = tactic;
        showPage('phases'); renderList(); byId('techniqueTactic')?.focus();
    }
    function coverage() {
        const counts = byId('catalogTactics');
        if (counts) {
            counts.replaceChildren();
            action(counts, `All tactics · ${techniques.length}`, () => applyTactic(''), 'tactic-count');
        }
        const root = byId('mitreCoverage'); if (root) root.replaceChildren();
        const total = byId('mitreSummary'); if (total) {
            total.replaceChildren();
            for (const [label,value] of [['MrNobody Attack Techniques', techniques.length], ['Mapped tactics', all(tactics).length], ['Unique ATT&CK techniques / sub-techniques', all(x => x.mitre?.techniques || []).length]]) {
                const metric = node(total,'div',undefined,'report-metric'); node(metric,'strong',value); node(metric,'span',label);
            }
        }
        all(tactics).forEach(tactic => {
            const mapped = techniques.filter(item => tactics(item).includes(tactic));
            if (counts) action(counts, `${tactic} · ${mapped.length}`, () => applyTactic(tactic), 'tactic-count');
            if (!root) return;
            const section = node(root, 'section', undefined, 'mitre-tactic');
            const head = node(section, 'div', undefined, 'panel-header'); node(head,'h2',tactic); badge(head,`${mapped.length} mapped`);
            if (tacticIds[tactic]) external(section, `${tacticIds[tactic]} · Official tactic ↗`, `https://attack.mitre.org/tactics/${tacticIds[tactic]}/`);
            node(section,'p',`${new Set(mapped.flatMap(x => x.mitre?.techniques || [])).size} associated ATT&CK techniques / sub-techniques`, 'muted');
            mapped.forEach(item => action(section, `P${item.id} · ${item.name}`, () => {showPage('phases'); select(item,true);}, 'mapped-technique'));
            action(section,'Explore tactic →',()=>applyTactic(tactic),'button button-small');
        });
        if (root && !techniques.length) node(root, 'p', 'No installed technique mappings are available.');
    }
    function setCatalogue(items) {
        techniques = Array.isArray(items) ? items : [];
        for (const [id, get] of Object.entries(filters)) {
            const select = byId(id); if (!select) continue;
            const previous = select.value;
            while (select.options.length > 1) select.remove(1);
            all(get).forEach(value => {const option = node(select, 'option', value); option.value = value;});
            select.value = previous;
            if (!select.dataset.bound) {select.addEventListener('change', renderList); select.dataset.bound = 'true';}
        }
        const search = byId('techniqueSearch');
        if (search && !search.dataset.bound) {search.addEventListener('input',renderList); search.dataset.bound = 'true';}
        renderList(); coverage();
        if (!selected && techniques.length) select(techniques[0]);
        const reportFilter = byId('reportPhaseFilter');
        if (reportFilter) {
            const previous = reportFilter.value;
            // Keep historical IDs even when their runtime script is no longer installed.
            const entries = new Map(REPORT_PHASES);
            techniques.forEach(item => entries.set(item.execution_kind === 'local_fim' ? 'P12' : item.id, item.name));
            reportFilter.replaceChildren(); node(reportFilter,'option','All Attack Techniques').value = '';
            [...entries].sort(([a],[b])=>a.localeCompare(b)).forEach(([id,name])=>{node(reportFilter,'option',`${phaseCode(id)} · ${name}`).value=id;});
            reportFilter.value = previous;
        }
    }
    function detail(parent, item) {
        const e = education(item);
        const localFim = item.execution_kind === 'local_fim';
        node(parent,'p',e.description || 'Description not yet documented.','technique-lead');
        const badges = node(parent,'div',undefined,'tech-badges');
        badge(badges,e.readiness || 'Unknown'); tactics(item).forEach(t=>badge(badges,t,'tactic')); (e.platforms || []).forEach(p=>badge(badges,p));
        if (!localFim) node(parent,'p','Installed describes registry availability. Target readiness is checked at execution time.','muted');
        const grid = node(parent,'div',undefined,'technique-sections');
        const section = (title,text) => {const s=node(grid,'section',undefined,'technique-section'); node(s,'h3',title); if(text)node(s,'p',text); return s;};
        section('What does it do?', e.description || 'Not yet documented.');
        const detect = section('What should students detect?');
        if (e.detection_focus?.length) {const ul=node(detect,'ul');e.detection_focus.forEach(t=>node(ul,'li',t));} else node(detect,'p','Detection focus not yet documented.');
        section('Teaching purpose', e.teaching_purpose || 'Not yet documented.');
        const mitre = section('MITRE ATT&CK');
        tactics(item).forEach(t => {const p=node(mitre,'p');badge(p,t,'tactic');if(tacticIds[t])external(p,' Official tactic ↗',`https://attack.mitre.org/tactics/${tacticIds[t]}/`);});
        (e.technique_details || []).forEach(t => {if(/^T\d{4}(?:\.\d{3})?$/.test(t.id))external(node(mitre,'p'),`${t.id} · ${t.name || 'ATT&CK technique'} ↗`,`https://attack.mitre.org/techniques/${t.id.replace('.', '/')}/`);});
        if (!e.technique_details?.length) node(mitre,'p','No detailed ATT&CK mappings documented.');
        const execution=section('Execution');
        const dl=node(execution,'dl',undefined,'overview-fields');
        const pair=(label,value)=>{node(dl,'dt',label);node(dl,'dd',value || 'Not documented');};
        pair('Supported modes',(e.supported_modes || []).join(' · '));
        pair('Platform',(e.platforms || []).join(' · '));pair('Target type',e.target_type);
        pair('Prerequisites',e.prerequisites);
        pair('Auto dependencies',(e.dependencies || []).map(id=>'P'+id).join(' → ') || 'None declared');
        pair('Runtime state',e.runtime_state || (item.campaign_state || []).join(' · ') || 'None declared');
        pair(localFim ? 'Required fields' : 'Required fixed-target fields',(e.required_fields || []).map(key=>e.configuration?.[key]?.label || phaseFieldLabel(key)).join(' · ') || 'None declared');
        pair('Cleanup / restore',e.cleanup);
        if (!localFim) node(execution,'p','Optional techniques can be skipped by Full Incident when their inputs or prerequisites are absent.','muted');
        const related=techniques.filter(t=>!localFim && t.id!==item.id && ((e.dependencies || []).includes(t.id) || tactics(t).some(x=>tactics(item).includes(x))));
        if(related.length){const group=section('Related Attack Techniques');related.forEach(t=>action(group,`P${t.id} · ${t.name}`,()=>select(t,true),'mapped-technique'));}
        node(parent,'h3','Standalone configuration');
        if (!localFim) node(parent,'p','Runtime credentials are used only for this execution. Review prerequisites and cleanup behavior before running.','muted');
    }
    const setText = (id,text) => {const el=byId(id);if(el)el.textContent=text;};
    async function get(url) {const response=await fetch(url);if(!response.ok)throw new Error('Unavailable');return response.json();}
    let masterAgentsRequest = 0, masterAgentsTimer = null, selectedMasterAgent = null, masterControlCapabilities = null;
    const initialAgentsHash = (window.location?.hash || '').match(/^#agents(?:[/]([a-z0-9][a-z0-9_-]{0,63}))?$/);
    let initialAgentsNavigation = Boolean(initialAgentsHash);
    if (initialAgentsHash?.[1]) selectedMasterAgent = initialAgentsHash[1];
    function parkAgentJobs() {
        const workspace = byId('masterJobWorkspace'), host = byId('agentJobsHost');
        if (workspace && host) host.appendChild(workspace);
        return workspace;
    }
    function selectAgentJobs(agent) {
        const workspace = byId('masterJobWorkspace');
        if (!workspace) return;
        const context = agent ? {agent_id:agent.agent_id,name:agent.name,status:agent.status} : null;
        workspace.dataset.agentContext = JSON.stringify(context);
        workspace.hidden = !context;
        window.dispatchEvent?.(new CustomEvent('mrn-agent-selected', {detail:context}));
    }
    if (byId('masterJobWorkspace')) {
        const controller = document.createElement('script');
        controller.src = '/static/master_admin.js'; controller.id = 'masterJobController';
        document.body.appendChild(controller);
    }
    let masterRemovalBusy = false, masterRemovalNotice = '', removedMasterAgents = [];
    function renderMasterAgents(agents) {
        const root = byId('masterAgentsRuntime');
        const workspace = parkAgentJobs();
        const capabilitiesOpen = byId('masterControlReadiness')?.open === true;
        root.replaceChildren();
        if (masterRemovalNotice) {
            const notice = node(root, 'p', masterRemovalNotice);
            notice.setAttribute('role', 'status');
        }
        const control = node(root, 'details', undefined, 'empty-state');
        control.id = 'masterControlReadiness';
        control.open = capabilitiesOpen;
        node(control, 'summary', 'Remote control capabilities');
        node(control, 'h3', 'Campaign control prerequisites');
        node(control, 'p', 'Online indicates heartbeat contact only. It does not confirm remote start, stop or cleanup.');
        const labels = {
            remote_phase_start: 'Remote phase start', remote_phase_stop: 'Remote phase stop',
            remote_scenario_start: 'Remote scenario start', remote_scenario_stop: 'Remote scenario stop',
            execution_job_polling: 'Execution job polling', multi_agent_campaigns: 'Multi-agent campaigns'
        };
        for (const [key, label] of Object.entries(labels)) {
            const value = masterControlCapabilities?.[key];
            node(control, 'p', label + (key.startsWith('remote_phase_') && masterControlCapabilities?.remote_discovery_job === true ? ' (all phases)' : '') + ': ' + (key === 'execution_job_polling' && value === true ? (masterControlCapabilities?.remote_discovery_job === true ? 'P01/P02/P03 and fixed P11; updated worker required' : 'Fixed synthetic P11 only; opt-in worker required') : value === false ? 'Not implemented' : 'Unverified'));
        }
        if (masterControlCapabilities?.fixed_p11_live_lab_job === true) node(control, 'p', 'Sprint 1: local Master CLI can queue, inspect and stop one synthetic P11 beacon job. No remote campaign or general phase execution. Guide: docs/master-remote-sprint1.md');
        if (masterControlCapabilities?.remote_discovery_job === true && masterControlCapabilities?.remote_phase_ids?.includes('01')) node(control, 'p', 'Remote P01 Discovery start/stop: one explicit private subnet on one Agent. Execution budget: 100 seconds, plus bounded shutdown. Update both Master and Slave.');
        if (masterControlCapabilities?.remote_phase_ids?.includes('02')) node(control, 'p', 'Remote P02/P03: open this Agent’s Remote jobs, then Configure. Uses the same form and phase API as locally on Slave. Both sides require explicit Lab Mode. P04–P10 and remote scenarios remain unavailable.');
        node(control, 'p', 'Remote campaign submission is unavailable in this version. Existing local runs and synchronized reports remain available.');
        node(control, 'p', 'Authenticated Master control supports allowlisted jobs on one Agent. Heartbeat does not confirm that the opt-in job worker is running.');
        node(control, 'p', 'Select an Agent below to view its remote jobs and history.');
        const timestamp = value => Number.isFinite(value) && value > 0
            && !Number.isNaN(new Date(value * 1000).getTime())
            ? new Date(value * 1000).toLocaleString() : 'Never';
        function fields(parent, agent) {
            const row = node(parent, 'dl', undefined, 'overview-fields');
            const status = {pending:'Pending registration', online:'Online', offline:'Offline', revoked:'Revoked', removed:'Removed'}[agent.status] || 'Unknown';
            for (const [label, value] of [['Agent ID', agent.agent_id], ['Name', agent.name || 'Not registered'],
                    ['Status', status], ['Last heartbeat', timestamp(agent.last_seen_at)]]) {
                node(row, 'dt', label);
                node(row, 'dd', String(value ?? 'Unavailable'));
            }
        }
        if (selectedMasterAgent !== null) {
            const detail = node(root, 'section');
            detail.id = 'masterAgentDetail';
            detail.setAttribute('aria-labelledby', 'masterAgentDetailTitle');
            const heading = node(detail, 'h3', 'Agent details');
            heading.id = 'masterAgentDetailTitle';
            heading.tabIndex = -1;
            const back = node(detail, 'button', 'Back to agents', 'button button-small');
            back.type = 'button';
            back.onclick = () => {
                const previous = selectedMasterAgent;
                selectedMasterAgent = null;
                window.history?.replaceState(null, '', '#agents');
                renderMasterAgents(agents);
                Array.from(root.querySelectorAll('[data-agent-id]')).find(button => button.dataset.agentId === previous)?.focus();
            };
            const agent = [...agents, ...removedMasterAgents].find(item => item.agent_id === selectedMasterAgent);
            if (agent) {
                fields(detail, agent);
                if (workspace) detail.appendChild(workspace);
                selectAgentJobs(agent);
                window.history?.replaceState(null, '', '#agents/' + encodeURIComponent(agent.agent_id));
            } else selectAgentJobs(null);
            if (!agent) node(detail, 'p', 'This agent is no longer available in the registry.', 'empty-state');
            if (agent?.removal) {
                node(detail, 'p', `Removed: ${timestamp(agent.removal.removed_at)} by ${agent.removal.actor}. Old credentials are revoked; this ID cannot enroll again.`, 'muted');
                const events = node(detail, 'a', 'View retained Receiver events');
                events.href = '/api/master/receiver/events?agent_id=' + encodeURIComponent(agent.agent_id);
            }
            node(detail, 'h4', 'Slave reports');
            if (agent?.reports_synced_at) {
                node(detail, 'p', `Last metadata sync: ${timestamp(agent.reports_synced_at)}. Latest synchronized reports (up to 50).`, 'muted');
                const reports = Array.isArray(agent.reports) ? agent.reports : [];
                if (!reports.length) node(detail, 'p', 'No report metadata available.', 'empty-state');
                for (const report of reports) {
                    node(detail, 'p', `${report.id} · ${report.report_type} · ${report.status} · ${report.phase_id ? 'P' + report.phase_id : 'Campaign'} · ${report.started || 'Time unavailable'}`);
                    if (agent.status !== 'revoked' && (agent.available_reports || []).includes(report.id)) {
                        const url = '/api/master/agents/' + encodeURIComponent(agent.agent_id) + '/reports/' + encodeURIComponent(report.id);
                        const view = node(detail, 'a', 'View report', 'button button-small');
                        view.href = url; view.target = '_blank'; view.rel = 'noopener';
                        const download = node(detail, 'a', 'Download JSON', 'button button-small');
                        download.href = url + '?download=1';
                    } else node(detail, 'p', agent.status === 'removed' ? 'No finalized snapshot was synchronized before removal.' : report.status === 'running' ? 'Report is still running.' : 'Waiting for Slave report sync. Update the Slave if this persists.', 'muted');
                }
            } else node(detail, 'p', agent?.status === 'removed' ? 'No report metadata was synchronized before removal.' : 'Report metadata has not been synchronized. Update the Slave and wait for its next heartbeat.', 'muted');
            node(detail, 'p', 'Finalized JSON snapshots sync one per heartbeat. Report copies persist on Master; no connection into the Slave is required.', 'muted');
        }
        if (selectedMasterAgent === null) selectAgentJobs(null);
        if (!agents.length) {
            node(root, 'p', 'No agents registered yet. Slaves appear here after enrollment with this Master.', 'empty-state');
        }
        const list = node(root, 'div');
        for (const agent of agents) {
            const entry = node(list, 'div');
            const button = node(entry, 'button', `View agent ${agent.agent_id}`, 'button button-small');
            button.type = 'button';
            button.dataset.agentId = agent.agent_id;
            button.setAttribute('aria-expanded', String(agent.agent_id === selectedMasterAgent));
            button.onclick = () => {
                selectedMasterAgent = agent.agent_id;
                renderMasterAgents(agents);
                byId('masterAgentDetailTitle').focus();
            };
            const remove = node(entry, 'button', 'Remove', 'button button-small');
            remove.type = 'button';
            remove.setAttribute('aria-label', `Remove agent ${agent.agent_id}`);
            remove.disabled = agent.status !== 'offline' || masterRemovalBusy;
            remove.title = agent.status === 'offline'
                ? 'Remove this offline registration; active jobs will block removal.'
                : 'Only offline agents can be removed.';
            remove.onclick = async () => {
                if (masterRemovalBusy) return;
                const confirmation = window.prompt(`Remove offline agent ${agent.name || agent.agent_id}?\nAgent ID: ${agent.agent_id}\nOld credentials will be permanently revoked, even if the VM returns. Jobs, events and synchronized reports will be retained. Active jobs block removal.\n\nType the exact Agent ID to confirm:`);
                if (confirmation === null) return;
                if (confirmation !== agent.agent_id) {
                    masterRemovalNotice = 'Removal cancelled: Agent ID did not match.';
                    renderMasterAgents(agents);
                    return;
                }
                masterRemovalBusy = true;
                renderMasterAgents(agents);
                try {
                    const response = await window.mrnFetch('/api/master/admin/agents/' + encodeURIComponent(agent.agent_id) + '/remove', {
                        method: 'POST', headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({confirm_agent_id: confirmation})
                    });
                    const result = await response.json();
                    if (!response.ok) throw new Error(result.message || 'Removal refused.');
                    masterRemovalNotice = `Removed ${agent.agent_id}. Credentials revoked; history retained.`;
                    if (selectedMasterAgent === agent.agent_id) selectedMasterAgent = null;
                } catch (error) {
                    masterRemovalNotice = `Could not remove ${agent.agent_id}: ${error.message} Refresh agents before retrying.`;
                } finally {
                    masterRemovalBusy = false;
                    await refreshMasterAgents();
                }
            };
            fields(entry, agent);
        }
        const archive = node(root, 'section');
        node(archive, 'h3', 'Removed agents / retained history');
        const loadArchive = node(archive, 'button', 'Load removed agents', 'button button-small');
        loadArchive.type = 'button';
        loadArchive.onclick = async () => {
            loadArchive.disabled = true;
            try {
                const data = await get('/api/master/admin/removed-agents');
                if (!Array.isArray(data.agents)) throw new Error('Invalid archive');
                removedMasterAgents = data.agents;
                renderMasterAgents(agents);
            } catch {
                node(archive, 'p', 'Removed agent history unavailable. Retry after refreshing agents.');
                loadArchive.disabled = false;
            }
        };
        for (const agent of removedMasterAgents) {
            const view = node(archive, 'button', `View removed agent ${agent.agent_id}`, 'button button-small');
            view.type = 'button';
            view.onclick = () => {
                selectedMasterAgent = agent.agent_id;
                renderMasterAgents(agents);
                byId('masterAgentDetailTitle').focus();
            };
        }
    }
    async function refreshMasterAgents() {
        const panel = byId('masterAgentsPanel'), root = byId('masterAgentsRuntime');
        if (!panel || panel.hidden || !root) return;
        const request = ++masterAgentsRequest;
        parkAgentJobs();
        root.replaceChildren();
        node(root, 'p', 'Loading agents…', 'muted');
        try {
            const data = await get('/api/master/agents');
            if (request !== masterAgentsRequest || panel.hidden) return;
            if (!Array.isArray(data.agents)) throw new Error('Invalid agent list');
            masterControlCapabilities = data.control_capabilities;
            renderMasterAgents(data.agents);
        } catch {
            if (request === masterAgentsRequest && !panel.hidden) {
                selectAgentJobs(null);
                setText('masterAgentsRuntime', 'Agent registry unavailable. Use Refresh agents to retry.');
            }
        }
    }
    function configureMasterAgents(deployment) {
        const panel = byId('masterAgentsPanel'), tab = byId('masterAgentsTab'), page = byId('page-agents');
        if (!panel || !tab || !page) return;
        panel.hidden = !(deployment?.role === 'master' && deployment.config_status === 'loaded');
        tab.hidden = page.hidden = panel.hidden;
        if (panel.hidden) {
            clearInterval(masterAgentsTimer);
            masterAgentsTimer = null;
            masterAgentsRequest++;
            selectedMasterAgent = null;
            masterControlCapabilities = null;
            parkAgentJobs(); selectAgentJobs(null);
            byId('masterAgentsRuntime')?.replaceChildren();
            if (page.classList.contains('app-page-active')) showPage('dashboard');
            return;
        }
        if (initialAgentsNavigation) { initialAgentsNavigation = false; showPage('agents'); }
        byId('masterAgentsRefresh').onclick = refreshMasterAgents;
        if (masterAgentsTimer === null) masterAgentsTimer = setInterval(() => {
            if (!document.hidden && page.classList.contains('app-page-active')) refreshMasterAgents();
        }, 30000);
        refreshMasterAgents();
    }
    let receiverRequest = 0, receiverTimer = null, receiverBefore = null, receiverNext = null;
    let receiverFilters = {};
    async function refreshMasterReceiver() {
        const panel = byId('masterReceiverPanel'), root = byId('masterReceiverRuntime');
        if (!panel || panel.hidden || !root) return;
        const request = ++receiverRequest;
        byId('masterReceiverOlder').disabled = true;
        const params = new URLSearchParams({limit: '50', ...receiverFilters});
        if (receiverBefore !== null) params.set('before', String(receiverBefore));
        try {
            const data = await get('/api/master/receiver/events?' + params);
            if (request !== receiverRequest || panel.hidden) return;
            if (!Array.isArray(data.events) || data.events.length > 50
                    || !(data.next_before === null || Number.isSafeInteger(data.next_before) && data.next_before > 0))
                throw new Error('Invalid receiver page');
            root.replaceChildren();
            receiverNext = data.next_before;
            if (!data.events.length) node(root, 'p', 'No receiver events match these filters.', 'empty-state');
            for (const event of data.events) {
                const entry = node(root, 'section');
                node(entry, 'h3', 'Event ' + event.id);
                const fields = node(entry, 'dl', undefined, 'overview-fields');
                const received = Number.isFinite(event.received_at)
                    ? new Date(event.received_at * 1000).toISOString() : 'Unavailable';
                for (const [label, value] of [['Agent', event.agent_id], ['Campaign', event.campaign_id],
                        ['event_type', event.event_type], ['Event timestamp (UTC)', event.timestamp],
                        ['received_at (UTC)', received], ['Declared synthetic bytes', event.bytes], ['Status', event.status], ['Phase', event.phase || 'Metadata event'], ['Verification', event.verification || event.sha256 || 'Not verified'], ['Beacon sequence', event.sequence ?? '—'], ['Received file bytes', event.received_size ?? 'Not verified']]) {
                    node(fields, 'dt', label); node(fields, 'dd', String(value ?? 'Unavailable'));
                }
            }
            byId('masterReceiverOlder').disabled = receiverNext === null;
        } catch {
            if (request === receiverRequest && !panel.hidden) {
                receiverNext = null;
                setText('masterReceiverRuntime', 'Receiver unavailable. Use Latest events to retry.');
            }
        }
    }
    function configureMasterReceiver(deployment) {
        const panel = byId('masterReceiverPanel'), tab = byId('masterReceiverTab'), page = byId('page-receiver');
        if (!panel || !tab || !page) return;
        panel.hidden = !(deployment?.role === 'master' && deployment.config_status === 'loaded');
        tab.hidden = page.hidden = panel.hidden;
        if (panel.hidden) {
            clearInterval(receiverTimer); receiverTimer = null; receiverRequest++;
            receiverBefore = receiverNext = null; receiverFilters = {};
            byId('masterReceiverRuntime').replaceChildren();
            if (page.classList.contains('app-page-active')) showPage('dashboard');
            return;
        }
        byId('masterReceiverRefresh').onclick = () => {receiverBefore = null; refreshMasterReceiver();};
        byId('masterReceiverFilters').onsubmit = event => {
            event.preventDefault(); receiverFilters = {};
            for (const [key, id] of [['agent_id', 'masterReceiverAgent'], ['campaign_id', 'masterReceiverCampaign']]) {
                const value = byId(id).value.trim(); if (value) receiverFilters[key] = value;
            }
            receiverBefore = null; refreshMasterReceiver();
        };
        byId('masterReceiverOlder').onclick = () => {
            if (receiverNext === null) return;
            receiverBefore = receiverNext; refreshMasterReceiver();
        };
        if (receiverTimer === null) receiverTimer = setInterval(() => {
            if (!document.hidden && page.classList.contains('app-page-active')) refreshMasterReceiver();
        }, 30000);
        if (!document.hidden && page.classList.contains('app-page-active')) refreshMasterReceiver();
    }
    function renderDeploymentStatus(deployment) {
        const root = byId('deploymentRuntime');
        if (!root) return;
        root.replaceChildren();
        if (!deployment || !['standalone', 'agent', 'master'].includes(deployment.role)
                || !['default', 'loaded', 'invalid'].includes(deployment.config_status)) {
            node(root, 'p', 'Deployment status is unavailable from this backend.', 'muted');
            return;
        }
        const invalid = deployment.config_status === 'invalid';
        const role = invalid ? 'Standalone (fallback)' : {standalone:'Standalone', agent:'Agent', master:'Master'}[deployment.role];
        const configuration = deployment.config_status === 'default' ? 'Local defaults'
            : invalid ? 'Invalid — local defaults in use' : 'Loaded';
        const masterUrl = typeof deployment.master_url_configured === 'boolean'
            ? deployment.master_url_configured ? 'Configured' : 'Not configured' : 'Unavailable';
        // Configuration is not connection telemetry. Never infer "Connected".
        const connection = deployment.transport_enabled === false ? 'Not enabled'
            : deployment.transport_enabled === null ? 'Not monitored' : 'Unavailable';
        const mode = invalid ? 'Unavailable' : deployment.role === 'standalone' ? 'Local only'
            : deployment.role === 'master' ? deployment.lab_http_enabled === true ? 'HTTPS and HTTP (lab)' : 'HTTPS'
            : deployment.master_scheme === 'https' ? 'HTTPS'
            : deployment.master_scheme === 'http' && deployment.lab_http_enabled === true ? 'HTTP (lab)'
            : deployment.master_url_configured === false ? 'Not configured' : 'Unavailable';
        const fields = node(root, 'dl', undefined, 'overview-fields');
        const statusFields = [['Deployment role', role], ['Configuration', configuration]];
        if (deployment.role !== 'standalone') {
            statusFields.push(['Master URL', masterUrl], ['Master connection', connection], ['Agent transport', mode]);
        }
        for (const [label, value] of statusFields) {
            node(fields, 'dt', label);
            node(fields, 'dd', value);
        }
    }
    async function refreshDashboard(force=false) {
        if(dashboardPending || (!force && Date.now()-dashboardLoaded<30000))return;
        dashboardPending=true;
        try {
            await Promise.allSettled([
                get('/api/health').then(health=>{
                    setText('dashboardHealth',health.status==='ok'?'Online':health.status || 'Unknown');
                    renderDeploymentStatus(health.deployment);
                    configureMasterAgents(health.deployment);
                    configureMasterReceiver(health.deployment);
                    configureCampaignLiveLab(health.deployment);
                    const root=byId('settingsRuntime');if(root){root.replaceChildren();const dl=node(root,'dl',undefined,'overview-fields');for(const [label,value] of [['Service',health.service],['Version',health.version],['API health',health.status],['Transport',window.location?.protocol === 'https:' ? 'HTTPS (current browser connection)' : 'HTTP (current browser connection)']]){node(dl,'dt',label);node(dl,'dd',value || 'Unavailable');}}
                }).catch(()=>{configureMasterAgents(null);configureMasterReceiver(null);configureCampaignLiveLab(null);setText('dashboardHealth','Unavailable');setText('settingsRuntime','Application health unavailable. Retry by opening Settings again.');setText('deploymentRuntime','Deployment status unavailable. Retry by opening Settings again.');}),
                get('/api/scenarios').then(data=>setText('dashboardScenarioCount',data.scenarios.length)).catch(()=>setText('dashboardScenarioCount','Unavailable')),
                get('/api/schedules').then(data=>{setText('dashboardScheduleCount',data.schedules.length);setText('dashboardScheduleEnabled',`${data.schedules.filter(x=>x.enabled).length} enabled`);}).catch(()=>{setText('dashboardScheduleCount','Unavailable');setText('dashboardScheduleEnabled','Schedule status unavailable');}),
                get('/api/reports').then(data=>{
                    const root=byId('recentIncidents');if(!root)return;root.replaceChildren();
                    const reports=(data.reports || []).slice(0,5);
                    if(!reports.length)node(root,'p','No incidents recorded yet. Start a scenario to collect evidence.','empty-state');
                    reports.forEach(r=>{const row=node(root,'div',undefined,'recent-incident');action(row,r.id,()=>{showPage('reports');openReport(r.id);},'mapped-technique');badge(row,r.status || 'Unknown');node(row,'span',r.started ? new Date(r.started).toLocaleString() : 'Time unavailable','muted');});
                }).catch(()=>setText('recentIncidents','Incident history unavailable. Open Reports to retry.'))
            ]);
        } finally {dashboardLoaded=Date.now();dashboardPending=false;}
    }
    return {setCatalogue, renderList, detail, matches, refreshDashboard, tactics, node, badge, setExecutionStatuses: value => {executionStatuses = value || {};}};
})();
window.MrnUI = MrnUI;

function renderPhases(phases) { MrnUI.setCatalogue(phases); }

async function loadPhases() {

    if (!phaseGrid) {
        return;
    }

    try {

        const data =
            await apiGet(
                "/api/phases"
            );

        const phases = [...(data.phases || []), ...(data.local_techniques || [])];

        renderPhases(
            phases
        );


const dashboardPhaseCount =
    document.getElementById(
        "dashboardPhaseCount"
    );

if (dashboardPhaseCount) {

    dashboardPhaseCount.textContent =
        phases.length;
}

    }

    catch (error) {

        console.error(
            "Attack Technique discovery error:",
            error
        );

        phaseGrid.innerHTML = `
            <div class="phase-card">
                <div class="phase-info">
                    <strong>Unable to load attack techniques</strong>
                    <span>Check /api/phases</span>
                </div>
            </div>
        `;
    }
}

// ==========================================================
// SCENARIOS
// ==========================================================

function renderScenarios(scenarios) {
    scenarios = Array.isArray(scenarios) ? scenarios.filter(scenario => !scenario.custom) : [];

    const scenarioGrid =
        document.getElementById(
            "scenarioGrid"
        );

    const scenarioDetail =
        document.getElementById(
            "scenarioDetail"
        );


    if (!scenarioGrid) {
        return;
    }


    scenarioGrid.innerHTML = "";


    if (
        !Array.isArray(scenarios) ||
        scenarios.length === 0
    ) {

        scenarioGrid.innerHTML = `
            <div class="phase-card">
                <div class="phase-info">
                    <strong>No scenarios available</strong>
                    <span>No scenario definitions were discovered.</span>
                </div>
            </div>
        `;

        return;
    }


    scenarios.filter(scenario => !scenario.custom).forEach(scenario => {

        const card =
            document.createElement(
                "div"
            );

        card.className =
            "phase-card";


        const info =
            document.createElement(
                "div"
            );

        info.className =
            "phase-info";


        const name =
            document.createElement(
                "strong"
            );

        name.textContent =
            scenario.name;


        const description =
            document.createElement(
                "span"
            );

        description.textContent =
            scenario.description || (scenario.custom ? "Custom scenario" : "Built-in scenario");


        info.appendChild(
            name
        );

        info.appendChild(
            description
        );


        const status =
            document.createElement(
                "div"
            );

        status.className =
            "phase-status";

        status.textContent =
            `${scenario.phases?.length || 0} ATTACK TECHNIQUES`;


        card.appendChild(
            info
        );

        card.appendChild(
            status
        );


        card.tabIndex = 0;
        card.setAttribute("role", "button");
        card.addEventListener("keydown", event => {if (["Enter", " "].includes(event.key)) {event.preventDefault(); card.click();}});
        const extra = document.createElement("span"); extra.className = "scenario-flow";
        extra.textContent = (scenario.phases || []).map(id => "P" + id).join(" → ") || "No Attack Techniques defined";
        info.appendChild(extra);
        const meta = document.createElement("span");
        const profile = scenario.profile;
        meta.textContent = `${scenario.custom ? "Custom" : "Built-in"} · ${scenario.target_mode === "fixed" ? "Fixed Targets" : "Auto Discovery"}${profile?.mode ? " · " + profile.mode : ""}${profile?.duration ? " · target " + profile.duration + " s" : ""}`;
        info.appendChild(meta);
        if (scenario.custom && scenario.readiness) {
            const notice = document.createElement("p"); notice.className = "planning-error"; notice.textContent = scenario.readiness; info.appendChild(notice);
        }
        if (scenario.preset) {
            if (scenario.estimated_seconds) {const estimate = document.createElement("span"); estimate.textContent = `Estimated activity: about ${scenario.estimated_seconds} s plus discovery/access (best effort)`; info.appendChild(estimate);}
            const readiness = document.createElement("span");
            readiness.className = scenario.runnable ? "planning-badge" : "planning-error";
            readiness.textContent = scenario.readiness;
            info.appendChild(readiness);
            const actions = document.createElement("div"); actions.className = "planning-row";
            for (const label of ["Run", "Duplicate", "Edit"]) {
                const control = document.createElement("button"); control.type = "button"; control.className = "button button-small";
                control.textContent = label; control.disabled = label === "Run" && !scenario.runnable;
                control.addEventListener("click", event => {event.stopPropagation(); window.MrnPlanning.openPreset(scenario.id, label === "Run").catch(error => showMessage(error.message, "error"));});
                actions.appendChild(control);
            }
            info.appendChild(actions);
        }
        if (Number.isInteger(scenario.schedule_count)) {
            const scheduled = document.createElement("span");
            scheduled.textContent = `${scenario.schedule_count} scheduled jobs · ${scenario.enabled_schedule_count || 0} enabled`;
            info.appendChild(scheduled);
        }
        card.addEventListener(
            "click",
            () => {

                document
                    .querySelectorAll(
                        "#scenarioGrid .phase-card"
                    )
                    .forEach(item => {

                        item.classList.remove(
                            "phase-selected"
                        );
                    });


                card.classList.add(
                    "phase-selected"
                );


                renderScenarioDetail(
                    scenario
                );
            }
        );


        scenarioGrid.appendChild(
            card
        );
    });


    if (
        scenarios.length === 1 &&
        scenarioDetail
    ) {

        renderScenarioDetail(
            scenarios[0]
        );
    }
}


function renderScenarioDetail(
    scenario
) {
    if (scenario.preset) {
        const parent = document.getElementById("scenarioDetail");
        if (!parent) return;
        parent.replaceChildren();
        for (const [tag, text] of [["h2", scenario.name], ["p", scenario.description], ["p", scenario.teaching_objective], ["p", `Attack Technique order: ${(scenario.phases || []).map(id => "P" + id).join(" → ")}`], ["p", scenario.readiness], ...(scenario.required_inputs || []).map(text => ["p", text])]) {
            const item = document.createElement(tag); item.textContent = text; parent.appendChild(item);
        }
        for (const label of ["Run", "Duplicate", "Edit"]) {
            const control = document.createElement("button"); control.type = "button"; control.className = "button"; control.textContent = label;
            control.disabled = label === "Run" && !scenario.runnable;
            control.addEventListener("click", () => window.MrnPlanning.openPreset(scenario.id, label === "Run").catch(error => showMessage(error.message, "error")));
            parent.appendChild(control);
        }
        return;
    }
    const originalScenario = scenario;
    scenario = {...scenario, ...Object.fromEntries(["name","id","description","script"].map(key => [key, String(scenario[key] || "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#39;"})[c])]))};

    const scenarioDetail =
        document.getElementById(
            "scenarioDetail"
        );


    if (!scenarioDetail) {
        return;
    }


    const phases =
        Array.isArray(
            scenario.phases
        )
            ? scenario.phases
            : [];


    scenarioDetail.innerHTML = `
        <div class="panel-header">

            <h2>
                ${scenario.name}
            </h2>

            <span class="panel-tag">
                ${scenario.id}
            </span>

        </div>

        <p>
            ${scenario.description || ""}
        </p>

        <p class="muted">
            Script:
            <strong>${scenario.script}</strong>
        </p>

        <p class="muted">
            Attack Technique order:
            <strong>
                ${phases.length
                    ? phases.map(
                        phase => `P${phase}`
                    ).join(" → ")
                    : "No attack techniques defined"}
            </strong>
        </p>
    `;

    const runButton = document.createElement("button");
    runButton.type = "button";
    runButton.className = "button button-start";
    runButton.textContent = "RUN";
    runButton.disabled = originalScenario.runnable === false;
    if (originalScenario.readiness) {const notice = document.createElement("p"); notice.textContent = originalScenario.readiness; scenarioDetail.appendChild(notice);}
    runButton.addEventListener("click", () => {
        configureScenario(originalScenario);
    });
    scenarioDetail.appendChild(runButton);

}


function configureScenario(scenario) {
    configureCampaignLiveLab(undefined, true);
    if (scenario?.runnable === false) {showMessage(scenario.readiness || "Scenario unavailable.", "error"); return;}
    if (scenario?.custom && window.MrnPlanning && !scenario.phases?.includes("08")) {
        window.MrnPlanning.runCustom(scenario.id).catch(error => showMessage(error.message, "error"));
        return;
    }
    selectedScenario = scenario;
    configureCampaignLiveLab();

    if (startButton) {
        startButton.textContent = scenario
            ? `START ${scenario.name}`
            : "START FULL INCIDENT";
    }

    let resetButton = document.getElementById("resetScenarioButton");
    if (!resetButton && startButton) {
        resetButton = document.createElement("button");
        resetButton.id = "resetScenarioButton";
        resetButton.type = "button";
        resetButton.className = "button button-small";
        resetButton.textContent = "USE DEFAULT SCENARIO";
        resetButton.addEventListener("click", () => {
            configureScenario(null);
        });
        startButton.parentElement.appendChild(resetButton);
    }
    if (resetButton) {
        resetButton.hidden = !scenario;
    }

    showPage("campaigns");
    showMessage(
        scenario
            ? `Configure ${scenario.name}, then press START to run it.`
            : "Full Incident selected. Review the configuration before starting.",
        "info"
    );
}


async function loadScenarios() {

    try {

        const data =
            await apiGet(
                "/api/scenarios"
            );


        renderScenarios(
            data.scenarios || []
        );

    }

    catch (error) {

        console.error(
            "Scenario discovery error:",
            error
        );


        const scenarioGrid =
            document.getElementById(
                "scenarioGrid"
            );


        if (scenarioGrid) {

            scenarioGrid.innerHTML = `
                <div class="phase-card">
                    <div class="phase-info">
                        <strong>Unable to load scenarios</strong>
                        <span>Check /api/scenarios</span>
                    </div>
                </div>
            `;
        }
    }
}


// MRN_STANDALONE_REPORT
/* Retain only run identity, never form values or credentials. Report readiness
 * is checked by exact ID; the shared execution overview is only a status hint. */
const MrnStandaloneReport = (() => {
    const key = "mrn.standalone-reports.v1";
    const runs = new Map();
    const validPhase = id => typeof id === "string" && /^\d{2,4}$/.test(id);
    const validId = id => typeof id === "string" && /^MRN-[A-Za-z0-9_-]{1,120}$/.test(id);
    let selected = null, root = null, timer = null, version = 0;
    try {
        const saved = JSON.parse(window.localStorage.getItem(key) || "{}");
        for (const [phase, id] of Object.entries(saved || {})) {
            if (validPhase(phase) && validId(id)) runs.set(phase, {id});
        }
    } catch { /* Storage can be unavailable; in-memory tracking still works. */ }
    function persist() {
        try { window.localStorage.setItem(key, JSON.stringify(Object.fromEntries([...runs].map(([phase, run]) => [phase, run.id])))); }
        catch { /* Private browsing / storage quota must not break execution. */ }
    }
    function render() {
        if (!root) return;
        root.replaceChildren();
        const run = runs.get(selected);
        if (!run) return;
        const status = document.createElement("p");
        status.setAttribute("role", "status");
        status.textContent = `P${selected} · ${run.id} · ${run.message || "Waiting for report…"}`;
        root.appendChild(status);
        const controls = document.createElement("div");
        controls.className = "campaign-controls";
        root.appendChild(controls);
        const button = document.createElement("button");
        button.type = "button";
        button.className = "button button-start";
        button.textContent = "View Report";
        button.disabled = !run.ready;
        button.addEventListener("click", () => {
            if (!run.ready) return;
            showPage("reports");
            openReport(run.id);
            document.getElementById("reportDetail")?.scrollIntoView?.({block: "start"});
        });
        controls.appendChild(button);
        if (!run.ready) {
            const retry = document.createElement("button");
            retry.type = "button";
            retry.className = "button button-small";
            retry.textContent = "Check report";
            retry.addEventListener("click", refresh);
            controls.appendChild(retry);
        }
    }
    async function check(phase, run, token) {
        let report, error;
        try { report = await fetchReport(run.id); }
        catch (failure) { error = failure; }
        if (token !== version || runs.get(phase) !== run) return;
        if (report) {
            if (report.incident?.id === run.id && report.report_type === "standalone_phase" && report.phase_id === phase) {
                run.ready = true;
                run.message = "Report ready · Investigation View and Ground Truth available.";
            } else {
                run.ready = false;
                run.message = "Report identity does not match this run. Check report generation.";
            }
        } else {
            run.ready = false;
            let job;
            try { job = await apiGet("/api/execution-status"); } catch { /* Exact report lookup can still succeed next time. */ }
            if (token !== version || runs.get(phase) !== run) return;
            if (error?.message !== "HTTP 404") {
                run.message = "Unable to check report. Retrying; use Check report to retry now.";
            } else if (job?.incident_id === run.id && job.active) {
                run.message = "Running · report pending.";
            } else if (job?.incident_id === run.id) {
                run.message = `${job.status} · No readable report yet. Report generation may have failed; retrying.`;
            } else {
                run.message = "Report not available yet; this run's job status is unavailable. Retrying.";
            }
        }
        render();
        if (!run.ready && selected === phase) timer = setTimeout(refresh, 3000);
    }
    function refresh() {
        clearTimeout(timer);
        const run = runs.get(selected), token = ++version;
        if (run) return check(selected, run, token);
    }
    function mount(parent, phase) {
        clearTimeout(timer);
        ++version;
        selected = phase;
        root = document.createElement("section");
        root.className = "standalone-report-status";
        root.setAttribute("aria-label", "Standalone execution report");
        parent.appendChild(root);
        render();
        refresh();
    }
    function track(phase, id) {
        if (!validPhase(phase) || !validId(id)) return;
        runs.set(phase, {id});
        persist();
        if (selected === phase) { render(); refresh(); }
    }
    return {mount, track};
})();
// MRN_STANDALONE_REPORT_END

let p06Feedback = {message: "", type: "info", pending: false};
function showP06Feedback(message, type = "info") {
    p06Feedback.message = message; p06Feedback.type = type;
    const box = document.getElementById("phase-06-feedback");
    if (box) {
        box.textContent = message; box.className = `message-box message-${type}`;
        box.hidden = !message;
    }
}
async function followP06Job(id) {
    try {
        const job = await apiGet("/api/execution-status");
        if (job.incident_id !== id) throw new Error("P06 job status no longer matches this submission. Inspect Reports and live output.");
        if (job.active) {
            showP06Feedback(`P06 running · ${id}. See live output for progress.`);
            setTimeout(() => followP06Job(id), 1000);
            return;
        }
        p06Feedback.pending = false;
        showP06Feedback(`P06 ${job.status} · ${id}. Inspect Reports and live output for transfer evidence.`,
            job.status === "complete" ? "success" : "error");
    } catch (error) {
        p06Feedback.pending = false;
        showP06Feedback(`P06 status unavailable: ${error.message}. Check live output before submitting again.`, "error");
    }
}


const p09Feedback = {message: "", type: "info", pending: false, lines: []};
function showP09Feedback(message, type = "info") {
    p09Feedback.message = message; p09Feedback.type = type;
    p09Feedback.lines.push("[P09 UI] " + message);
    p09Feedback.lines = p09Feedback.lines.slice(-30);
    const box = document.getElementById("phase-09-feedback");
    if (box) { box.textContent = message; box.className = `message-box message-${type}`; box.hidden = false; }
    document.querySelectorAll('[data-p09-control]').forEach(button => { button.disabled = p09Feedback.pending; });
    refreshLog();
}
async function followP09Job(id) {
    try {
        const job = await apiGet("/api/execution-status");
        if (job.incident_id !== id) throw new Error("Job changed; inspect Reports and Logs/Output before retrying.");
        if (job.active) {
            if (!p09Feedback.message.includes("running")) showP09Feedback(`P09 running · ${id}. See Logs/Output for progress.`);
            setTimeout(() => followP09Job(id), 1000); return;
        }
        p09Feedback.pending = false;
        showP09Feedback(`P09 ${job.status} · ${id}. See Logs/Output and Reports for the result.`,
            job.status === "complete" ? "success" : "error");
    } catch (_) {
        p09Feedback.pending = false;
        showP09Feedback("P09 status unavailable or job changed. Inspect Logs/Output and Reports before retrying.", "error");
    }
}

function phaseFieldLabel(parameter) {

    const labels = {
        auto: "Automatic Discovery",
        subnet: "Subnet",
        source: "Source Host",
        target: "Target Host",
        port: "Port",
        protocol: "Protocol",
        username: "Username",
        password: "Password",
        powershell: "P10 remote command (PowerShell / Bash) (runtime only, never saved)",
        timeout: "Action timeout (seconds, 5–300)",
        persistence_cpu: "P11 process CPU activity (idle / low / medium)",
        persistence_dns: "P11 periodic DNS activity",
        persistence_domain: "P11 reserved test domain (.test)",
        persistence_resolver: "P11 internal non-forwarding lab DNS resolver",
        persistence_interval: "P11 DNS interval (10–3600 seconds)",
        persistence_duration: "P11 activity lifetime (60–14400 seconds; manual artifact cleanup)",
        file: "File",
        staging_incident: "Staging incident ID (optional; only for P05 reuse)",
        platform: "Execution platform",
        method: "Method",
    };

    return labels[parameter] || parameter;
}


function phaseFieldPlaceholder(parameter) {

    const placeholders = {
        subnet: "192.168.1.0/24",
        source: "192.168.1.20",
        target: "192.168.1.20",
        port: "22",
        protocol: "ssh",
        username: "ubuntu",
        password: "Password",
    };

    return placeholders[parameter] || "";
}


const standalonePorts = {ssh: 22, rdp: 3389, winrm: 5985, "winrm-http": 5985, "winrm-https": 5986, http: 80, https: 443};
// P09 has a fixed endpoint contract. P03 resolves its manual port in the form.
const usesStandalonePort = phase => ["04", "05", "06", "07", "08", "10", "11"].includes(phase.id)
    && phase.parameters?.includes("protocol") && phase.parameters?.includes("port");

function mountStandalonePort(phase, form) {
    const protocol = document.getElementById(`phase-${phase.id}-protocol`);
    const port = document.getElementById(`phase-${phase.id}-port`);
    const username = document.getElementById(`phase-${phase.id}-username`);
    const group = document.createElement("div"); group.className = "form-group";
    const label = document.createElement("label"); label.textContent = "Port mode";
    const mode = document.createElement("select"); mode.id = `phase-${phase.id}-port-mode`;
    label.htmlFor = mode.id;
    for (const [value, text] of [["auto", "Auto (protocol default)"], ["custom", "Custom"]]) {
        const option = document.createElement("option"); option.value = value; option.textContent = text; mode.appendChild(option);
    }
    mode.value = "auto"; group.appendChild(label); group.appendChild(mode); form.appendChild(group);
    port.min = "1"; port.max = "65535"; port.step = "1";
    let customPort = "";
    const sync = () => {
        port.readOnly = mode.value === "auto";
        if (port.readOnly) port.value = standalonePorts[protocol.value] || "";
        port.placeholder = String(standalonePorts[protocol.value] || "");
        if (username) username.placeholder = /^(winrm|rdp)/.test(protocol.value) ? "Administrator" : "ubuntu";
    };
    protocol.addEventListener("change", sync);
    document.getElementById(`phase-${phase.id}-platform`)?.addEventListener("change", sync);
    mode.addEventListener("change", () => {
        if (mode.value === "auto") customPort = port.value;
        else port.value = customPort || port.value;
        sync();
    });
    sync();
}


const p11MethodPlatforms = {"scheduled-task": "windows", service: "windows", "task-service": "windows",
    cron: "linux", systemd: "linux", "cron-systemd": "linux", "cron-systemd-process": "linux", process: "linux", "process-dns": "linux"};
function mountP11Standalone(form) {
    const field = key => document.getElementById(`phase-11-${key}`);
    const help = (key, text) => {
        const note = document.createElement("small");
        note.id = `phase-11-${key}-help`; note.textContent = text;
        field(key).setAttribute("aria-describedby", note.id);
        field(key).parentElement.appendChild(note);
        return note;
    };
    help("artifact", "Editable suffix: telemetry gives mrnobody-p11-telemetry (Linux service: mrnobody-p11-telemetry.service). Use 1–32 lowercase letters, digits or hyphens; start with a letter or digit.");
    help("action", "create creates the selected artifacts. inspect refreshes Linux service/process evidence. cleanup removes them: use the same target, username, method and artifact suffix as create.");
    const methodHelp = help("method", "");
    help("persistence_duration", "Service/process activity stops at the fixed deadline. Process lifetime: 300, 900, 1800 or 3600 seconds (5/15/30/60 minutes). Artifacts remain until cleanup.");
    help("persistence_resolver", "Internal non-forwarding lab DNS resolver; queries originate from the target.");
    const lifetimes = document.createElement("datalist");
    lifetimes.id = "p11-process-lifetimes";
    for (const minutes of [5,15,30,60]) {
        const option = document.createElement("option");
        option.value = String(minutes * 60); option.label = minutes + " minutes";
        lifetimes.appendChild(option);
    }
    form.appendChild(lifetimes);
    const platform = field("platform"), protocol = field("protocol"), method = field("method");
    const sync = (platformChanged = false) => {
        if (platformChanged && platform.value !== "auto" &&
                (protocol.value === "ssh" ? "linux" : "windows") !== platform.value) {
            protocol.value = platform.value === "linux" ? "ssh" : "winrm-http";
        } else if (!platformChanged && platform.value !== "auto") {
            platform.value = protocol.value === "ssh" ? "linux" : "windows";
        }
        const effective = protocol.value === "ssh" ? "linux" : "windows";
        const paired = effective === "linux" ? "cron-systemd" : "task-service";
        for (const option of method.options) {
            option.disabled = option.value !== "auto" && p11MethodPlatforms[option.value] !== effective;
        }
        method.options[0].textContent = `Auto (${paired})`;
        methodHelp.textContent = method.value === "auto"
            ? `Auto uses ${paired} for ${effective}. Manual methods remain selectable.`
            : "Manual method selected. It must match the transport platform.";
        const process = ["process", "process-dns"].includes(method.value);
        if (field("persistence_cpu")) field("persistence_cpu").parentElement.hidden = !process;
        field("persistence_duration").setAttribute("list", process ? "p11-process-lifetimes" : "");
        if (method.value === "process-dns") {
            field("persistence_dns").value = "enabled";
            field("persistence_domain").value = "evilcorp.test";
        }
        field("persistence_dns").disabled = process;
        if (method.value === "process") field("persistence_dns").value = "disabled";
        field("persistence_domain").readOnly = method.value === "process-dns";
        if (process && ![300,900,1800,3600].includes(+field("persistence_duration").value)) field("persistence_duration").value = 3600;
        if (process) methodHelp.textContent = "Visible bounded process; no service, cron, reboot persistence or automatic restart. CPU: idle 0%, low ~2%, medium ~10% of one core. Inspect refreshes PID and DNS counters.";
        const dns = field("persistence_dns").value === "enabled";
        for (const key of ["persistence_domain", "persistence_resolver", "persistence_interval"]) {
            field(key).parentElement.hidden = !dns;
        }
    };
    platform.addEventListener("change", () => sync(true));
    for (const key of ["protocol", "method", "persistence_dns"]) field(key).addEventListener("change", () => sync());
    sync();
}

function prepareP11Standalone(data) {
    const effective = data.protocol === "ssh" ? "linux" : "windows";
    if (!["auto", "linux", "windows"].includes(data.platform) ||
            data.platform !== "auto" && data.platform !== effective) return "P11: platform and protocol must match.";
    if (data.method !== "auto" && p11MethodPlatforms[data.method] !== effective) return "P11: method and platform must match.";
    if (!["create", "inspect", "cleanup"].includes(data.action)) return "P11: choose create, inspect or cleanup.";
    if (data.action === "inspect" && !["systemd", "cron-systemd", "cron-systemd-process", "process", "process-dns"].includes(data.method)) return "P11: inspect is available for Linux services and processes.";
    if (["process", "process-dns"].includes(data.method)) {
        data.persistence_dns = data.method === "process-dns" ? "enabled" : "disabled";
        if (data.action === "create" && ![300,900,1800,3600].includes(+data.persistence_duration)) return "P11: process lifetime must be 300, 900, 1800 or 3600 seconds.";
        if (data.method === "process-dns") data.persistence_domain = "evilcorp.test";
    } else { delete data.persistence_cpu; }
    if (!/^[a-z0-9][a-z0-9-]{0,31}$/.test(data.artifact || "")) return "P11: enter an artifact suffix of 1–32 lowercase letters, digits or hyphens.";
    if (!["enabled", "disabled"].includes(data.persistence_dns)) return "P11: choose enabled or disabled DNS activity.";
    const integer = (value, low, high) => /^[0-9]+$/.test(value || "") && +value >= low && +value <= high;
    if (data.timeout && !integer(data.timeout, 5, 300)) return "P11: timeout must be 5–300 seconds.";
    if (data.action !== "create") {
        for (const key of ["persistence_domain", "persistence_resolver", "persistence_interval", "persistence_duration", "persistence_cpu"]) delete data[key];
        return "";
    }
    if (!integer(data.persistence_duration, 60, 14400)) return "P11: activity lifetime must be 60–14400 seconds.";
    if (data.persistence_dns === "disabled" || data.action === "cleanup") {
        // Hidden DNS values stay in the form; inactive settings must not block submission.
        for (const key of ["persistence_domain", "persistence_resolver", "persistence_interval"]) delete data[key];
        return "";
    }
    if (!["auto", "task-service", "cron-systemd", "cron-systemd-process", "systemd", "process-dns"].includes(data.method)) return "P11: DNS requires an Auto, service or process-dns method.";
    if (!integer(data.persistence_interval, 10, 3600) || +data.persistence_interval > +data.persistence_duration) return "P11: DNS interval must be 10–3600 seconds and fit the lifetime.";
    if (!data.persistence_domain || data.persistence_domain.length > 120 ||
            !/^(?:[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?\.)+test$/.test(data.persistence_domain)) return "P11: use a lowercase reserved .test domain.";
    const parts = (data.persistence_resolver || "").split(".");
    const [a, b, , d] = parts.map(Number);
    if (parts.length !== 4 || parts.some(p => !/^(0|[1-9][0-9]{0,2})$/.test(p) || +p > 255) ||
            !(a === 10 || a === 172 && b >= 16 && b <= 31 || a === 192 && b === 168) || d === 0 || d === 255) return "P11: enter an internal unicast private lab DNS resolver.";
    return "";
}

function renderPhaseDetail(phase, remoteAgent = null) {
    const localOutput = document.getElementById('phasesLog')?.closest('section');
    if (localOutput) localOutput.hidden = Boolean(remoteAgent);

    if (!phaseDetail) {
        return;
    }

    phaseDetail.innerHTML = "";

    phaseDetail.classList.remove(
        "hidden"
    );

    const header =
        document.createElement("div");

    header.className =
        "panel-header";


    const title =
        document.createElement("h2");

    title.textContent =
        `P${phase.id} · ${phase.name}`;


    const mitre =
        document.createElement("span");

    mitre.className =
        "panel-tag";

    const techniques =
        Array.isArray(
            phase.mitre?.techniques
        )
            ? phase.mitre.techniques.join(", ")
            : "";

    mitre.textContent =
        techniques
            ? `${phase.mitre?.tactic || "MITRE"} · ${techniques}`
            : phase.mitre?.tactic || "No MITRE mapping";


    header.appendChild(title);
    header.appendChild(mitre);

    phaseDetail.appendChild(header);
    MrnUI.detail(phaseDetail, phase);
    if (phase.execution_kind === 'local_fim') {
        if (!remoteAgent) window.showMrnFimTechnique?.(phaseDetail);
        return;
    }
    if (remoteAgent) {
        const scope = document.createElement('p');
        scope.id = 'remotePhaseScope';
        scope.textContent = `Run on Slave: ${remoteAgent.name || remoteAgent.agent_id} · ${remoteAgent.agent_id}. Same phase and inputs as the local Slave form. Stop and reports: Agents → View agent → Remote jobs.`;
        phaseDetail.appendChild(scope);
    }


    const form =
        document.createElement("div");

    form.className =
        "form-grid";


    const parameters =
        Array.isArray(
            phase.parameters
        )
            ? phase.parameters
            : [];

    const portControls = usesStandalonePort(phase) || phase.id === "03" && !remoteAgent
        && parameters.includes("protocol") && parameters.includes("port");

    const formParameters = phase.id === "06" ? [...parameters, "staging_incident"] : parameters;
    formParameters.forEach(parameter => {

        const group =
            document.createElement("div");

        group.className =
            "form-group";


        const label =
            document.createElement("label");

        label.textContent =
            phaseFieldLabel(parameter);


        let input;


        if (phase.id === "09" && ["protocol", "port"].includes(parameter)) {
            input = document.createElement("input"); input.type = "text"; input.readOnly = true;
            input.value = parameter === "protocol" ? "WinRM HTTP" : "5985";
        } else if (parameter === "auto") {

            input =
                document.createElement("input");

            input.type =
                "checkbox";

        } else if (portControls && parameter === "protocol") {
            input = document.createElement("select");
            (phase.education?.configuration?.protocol?.options || []).forEach(value => {
                const option = document.createElement("option"); option.value = value;
                option.textContent = phase.id === "03" ? value.replace("-", " ").toUpperCase() : value;
                input.appendChild(option);
            });
            if (["10", "11"].includes(phase.id)) input.value = "winrm-http";
        } else if (["10", "11"].includes(phase.id) && ["platform", "method", "action", "protocol"].includes(parameter)) {
            input = document.createElement("select");
            const choices = {platform: ["auto", "windows", "linux"], method: ["auto", "task-service", "cron-systemd", "cron-systemd-process", "scheduled-task", "service", "cron", "systemd", "process", "process-dns"], action: ["create", "inspect", "cleanup"], protocol: ["", "ssh", "winrm-http", "winrm-https"]}[parameter];
            choices.forEach(value => {const option = document.createElement("option"); option.value = value; option.textContent = value || "Choose transport"; input.appendChild(option);});
        } else if (phase.id === "11" && parameter === "persistence_cpu") {
            input = document.createElement("select");
            ["idle", "low", "medium"].forEach(value => {const option = document.createElement("option"); option.value = value; option.textContent = value; input.appendChild(option);});
        } else if (phase.id === "11" && parameter === "persistence_dns") {
            input = document.createElement("select");
            ["disabled", "enabled"].forEach(value => {const option = document.createElement("option"); option.value = value; option.textContent = value; input.appendChild(option);});
        } else if (parameter === "powershell") {
            input = document.createElement("textarea");
            input.rows = 5; input.maxLength = 16384; input.autocomplete = "off";
        } else {

            input =
                document.createElement("input");

            input.type =
                parameter === "password"
                    ? "password"
                    : parameter === "file" && phase.id !== "06"
                        ? "file"
                        : parameter === "port"
                            ? "number"
                            : "text";

            input.placeholder =
                phaseFieldPlaceholder(
                    parameter
                );
        }


        if (phase.id === "11") {
            if (parameter === "artifact") { input.value = "telemetry"; input.maxLength = 32; label.textContent = "Artifact suffix"; }
            if (parameter === "persistence_domain") input.value = "evilcorp.test";
            if (["persistence_interval", "persistence_duration"].includes(parameter)) {
                input.type = "number"; input.step = "1";
                input.value = parameter === "persistence_interval" ? 60 : 3600;
                input.min = parameter === "persistence_interval" ? 10 : 60;
                input.max = parameter === "persistence_interval" ? 3600 : 14400;
            }
        }
        if (phase.id === "09" && parameter === "timeout") { input.type = "number"; input.min = 5; input.max = 300; input.value = 60; }
        input.dataset.parameter =
            parameter;

        input.id =
            `phase-${phase.id}-${parameter}`;


        if (phase.id === "06" && parameter === "file") {
            label.textContent = "Registered P05 synthetic file path (optional)";
            input.placeholder = "Leave empty to generate corporate-secret-data.txt";
        }
        label.htmlFor = input.id;
        group.appendChild(label);
        group.appendChild(input);

        form.appendChild(group);
    });


    phaseDetail.appendChild(form);
    if (phase.id === "08") {
        const notice = document.createElement("div");
        notice.id = "phase-08-feedback"; notice.hidden = true;
        notice.setAttribute("role", "status"); notice.setAttribute("aria-live", "polite");
        phaseDetail.appendChild(notice);
        const file = document.getElementById("phase-08-file");
        if (file) { file.accept = ".txt,text/plain"; }
        const help = document.createElement("p");
        help.textContent = "Upload a non-empty text wordlist (maximum 5 MiB), one password per line. Dry Run previews the command without contacting the target. The upload is stored privately on this MrNobody server for execution.";
        phaseDetail.appendChild(help);
    }
    if (phase.id === "09") {
        const box = document.createElement("div"); box.id = "phase-09-feedback";
        box.setAttribute("role", "status"); box.setAttribute("aria-live", "polite");
        box.textContent = p09Feedback.message; box.className = `message-box message-${p09Feedback.type}`;
        box.hidden = !p09Feedback.message; phaseDetail.appendChild(box);
    }
    if (phase.id === "06") {
        const liveLabel = document.createElement('label');
        const live = document.createElement('input');
        live.type = 'checkbox'; live.id = 'phase-06-live-lab';
        const liveText = document.createElement('span');
        liveText.textContent = ' Live Lab: send the generated test file once from Slave to configured Master (registered Agent required)';
        liveLabel.appendChild(live); liveLabel.appendChild(liveText);
        phaseDetail.appendChild(liveLabel);
        const help = document.createElement("p");
        help.textContent = "Leave file and staging incident empty to create one corporate-secret-data.txt containing explicitly simulated company data on the target. P06 verifies received size and SHA256. To reuse P05 data, enter both its incident ID and exact registered synthetic file path. Existing user files and directories are never collected.";
        phaseDetail.appendChild(help);
        const feedback = document.createElement("div");
        feedback.id = "phase-06-feedback"; feedback.setAttribute("role", "status");
        feedback.setAttribute("aria-live", "polite"); phaseDetail.appendChild(feedback);
        showP06Feedback(p06Feedback.message, p06Feedback.type);
    }
    if (phase.id === "10") {
        const platform = document.getElementById(`phase-${phase.id}-platform`);
        const adapt = () => {
            const mode = platform?.value || "auto";
            for (const key of ["protocol", "method"]) {
                const input = document.getElementById(`phase-${phase.id}-${key}`);
                if (!input) continue;
                for (const option of input.options) {
                    option.hidden = !!option.value && option.value !== "auto" && mode !== "auto" && (["ssh", "cron", "systemd", "cron-systemd", "cron-systemd-process", "process", "process-dns"].includes(option.value)) !== (mode === "linux");
                    option.disabled = option.hidden;
                }
                if (input.selectedOptions[0]?.disabled) input.value = usesStandalonePort(phase) && key === "protocol"
                    ? [...input.options].find(option => !option.disabled)?.value || ""
                    : key === "method" ? "auto" : "";
            }
        };
        platform?.addEventListener("change", adapt); adapt();
    }


    if (phase.id === "11") {
        mountP11Standalone(form);
        const box = document.createElement('div');
        const liveLabel = document.createElement('label');
        const live = document.createElement('input');
        live.type = 'checkbox'; live.id = 'phase-11-live-lab';
        const liveText = document.createElement('span');
        liveText.textContent = ' Live Lab: after successful Create, send fixed HTTP(S) beacons from Slave Agent to configured Master';
        liveLabel.appendChild(live); liveLabel.appendChild(liveText); box.appendChild(liveLabel);
        const help = document.createElement('p');
        help.textContent = 'Simulated/default leaves HTTP beacons off. Existing target persistence and DNS remain unchanged. Stop ends HTTP traffic; use the same target/method/artifact with Cleanup for persistence.';
        box.appendChild(help);
        const beaconInputs = [];
        for (const [key, value, min, max] of [['interval',30,10,300],['duration',180,60,1800],['count',6,1,60]]) {
            const label = document.createElement('label');
            label.textContent = `Beacon ${key}${key === 'count' ? ' (maximum attempts)' : ' (seconds)'} `;
            const input = document.createElement('input');
            Object.assign(input, {type:'number', id:`phase-11-beacon-${key}`, value:String(value), min:String(min), max:String(max), disabled:true});
            label.appendChild(input); box.appendChild(label);
            beaconInputs.push(input);
        }
        live.addEventListener('change', () => {
            beaconInputs.forEach(input => input.disabled = !live.checked);
        });
        phaseDetail.appendChild(box);
    }
    if (portControls) mountStandalonePort(phase, form);

    const controls =
        document.createElement("div");

    controls.className =
        "campaign-controls";


    const runButton =
        document.createElement("button");

    runButton.type =
        "button";

    runButton.className =
        "button button-start";

    runButton.textContent =
        `RUN P${phase.id}${remoteAgent ? " ON SLAVE" : ""}`;


    const dryRunButton =
        document.createElement("button");

    dryRunButton.type =
        "button";

    dryRunButton.className =
        "button button-small";

    dryRunButton.textContent =
        "DRY RUN";


    if (phase.id === "09") { runButton.dataset.p09Control = ""; dryRunButton.dataset.p09Control = ""; }
    runButton.disabled = !phase.standalone || (phase.id === "09" && p09Feedback.pending);
    dryRunButton.disabled = !phase.standalone || (phase.id === "09" && p09Feedback.pending);
    controls.appendChild(runButton);
    controls.appendChild(dryRunButton);

    phaseDetail.appendChild(controls);
    if (!remoteAgent) MrnStandaloneReport.mount(phaseDetail, phase.id);


    runButton.addEventListener(
        "click",
        () => {
            runStandalonePhase(
                phase,
                false, remoteAgent
            );
        }
    );


    dryRunButton.addEventListener(
        "click",
        () => {
            runStandalonePhase(
                phase,
                true, remoteAgent
            );
        }
    );
    }

// ==========================================================
// RUN STANDALONE PHASE
// ==========================================================

async function runStandalonePhase(
    phase,
    dryRun = false, remoteAgent = null
) {

    if (!phase) {
        return;
    }


    if (phase.id === "06" && p06Feedback.pending) {
        showP06Feedback("P06 already submitted. Wait for its job status or inspect live output."); return;
    }
    if (phase.id === "09" && p09Feedback.pending) { showP09Feedback("P09 already submitted; inspect job status and Logs/Output."); return; }
    const data = {
        dry_run: dryRun,
    };
    const feedback = (message, type = "info") => {
        if (phase.id === "08") {
            const box = document.getElementById("phase-08-feedback");
            if (box) { box.textContent = message; box.className = `message-box message-${type}`; box.hidden = false; }
            else showMessage(message, type);
        }
        else if (phase.id === "09") showP09Feedback(message, type);
        else if (phase.id === "06") showP06Feedback(message, type);
        else showMessage(message, type);
    };


    const parameters =
        Array.isArray(
            phase.parameters
        )
            ? phase.parameters
            : [];


    for (const parameter of phase.id === "06" ? [...parameters, "staging_incident"] : parameters) {

        const input =
            document.getElementById(
                `phase-${phase.id}-${parameter}`
            );

        if (!input) {
            continue;
        }


        // --------------------------------------------------
        // Boolean parameters
        // --------------------------------------------------

        if (parameter === "auto") {

            data.auto =
                input.checked === true;

            continue;
        }


        // --------------------------------------------------
        // File parameters
        // --------------------------------------------------

        if (parameter === "file" && phase.id === "08") {
            // Browser file paths cannot be sent as JSON; append the actual File below.
            continue;
        }
        if (parameter === "file" && phase.id !== "06") {

            if (
                input.files &&
                input.files.length > 0
            ) {

                feedback(
                    "File upload for standalone Attack Techniques " +
                    "will be added in the next step.",
                    "info"
                );

                return;
            }

            continue;
        }


        // --------------------------------------------------
        // Normal parameters
        // --------------------------------------------------

        const value =
            String(
                input.value || ""
            );
        const normalized = parameter === "password" ? value : value.trim();

        if (normalized) {

            data[parameter] =
                normalized;
        }
    }


    const portMode = document.getElementById(`phase-${phase.id}-port-mode`);
    if (portMode) {
        if (phase.id !== "03") data.port_mode = portMode.value;
        if (!(data.protocol in standalonePorts)) { feedback("Choose a supported protocol.", "error"); return; }
        if (!/^\d+$/.test(data.port || "") || +data.port < 1 || +data.port > 65535) {
            feedback("Port must be 1–65535.", "error"); return;
        }
        if (portMode.value === "auto") data.port = String(standalonePorts[data.protocol]);
    }

    if (phase.id === "11") {
        data.p11_live_lab = document.getElementById('phase-11-live-lab')?.checked === true;
        if (data.p11_live_lab) {
            if (data.action !== 'create') { feedback('Live Lab requires Create; Stop before Cleanup.', 'error'); return; }
            for (const key of ['interval','duration','count']) {
                const input = document.getElementById(`phase-11-beacon-${key}`);
                if (!input.checkValidity() || !input.value) { feedback('Enter bounded beacon settings.', 'error'); return; }
                data[`beacon_${key}`] = Number(input.value);
            }
            if (data.beacon_interval > data.beacon_duration) { feedback('Beacon interval must fit duration.', 'error'); return; }
        }
        const error = prepareP11Standalone(data);
        if (error) { feedback(error, "error"); return; }
    }

    const action =
        dryRun
            ? "dry run"
            : "run";


    if (phase.id === "06") {
        data.live_lab = document.getElementById('phase-06-live-lab')?.checked === true;
        if (data.live_lab && (data.file || data.staging_incident)) {
            feedback('Live Lab requires the generated P06 test file; leave file and staging incident empty.', 'error'); return;
        }
        const required = ["target", "protocol", "username", "password"];
        const missing = required.filter(key => !data[key] || !data[key].trim());
        if (missing.length) {
            feedback("P06 requires: " + missing.map(phaseFieldLabel).join(", "), "error");
            document.getElementById(`phase-06-${missing[0]}`)?.focus(); return;
        }
        if (Boolean(data.file) !== Boolean(data.staging_incident)) {
            feedback("P06 staged reuse requires both remote file and staging incident ID; leave both empty for simulated data.", "error"); return;
        }
        if (data.port && (!/^\d+$/.test(data.port) || +data.port < 1 || +data.port > 65535)) {
            feedback("P06 port must be 1–65535.", "error"); return;
        }
    }

    if (phase.id === "09") {
        data.protocol = "winrm-http"; data.port = 5985;
        const missing = ["target", "username", "password"].filter(key => !data[key]?.trim());
        if (missing.length) { feedback("P09 requires: " + missing.map(phaseFieldLabel).join(", "), "error");
            document.getElementById(`phase-09-${missing[0]}`)?.focus(); return; }
        if (data.timeout && (!/^\d+$/.test(data.timeout) || +data.timeout < 5 || +data.timeout > 300)) {
            feedback("P09 timeout must be 5–300 seconds.", "error"); return;
        }
    }
    if (phase.id === "08") {
        const file = document.getElementById("phase-08-file")?.files?.[0];
        if (!data.target || !data.username) { feedback("P08 requires a target and at least one username.", "error"); return; }
        if (!file || file.size === 0 || file.size > 5 * 1024 * 1024) {
            feedback("Choose a non-empty wordlist file of at most 5 MiB.", "error"); return;
        }
    }
    if (!dryRun && !["06", "09"].includes(phase.id)) {

        const confirmed =
            window.confirm(
                `Run P${phase.id} · ${phase.name}?`
            );

        if (!confirmed) {
            return;
        }
    }


    feedback(
        `${dryRun ? "Dry running" : "Starting"} ` +
        `P${phase.id} · ${phase.name}...`,
        "info"
    );


    if (remoteAgent) {
        try {
            const job = await window.mrnStartRemotePhase(remoteAgent, phase, data);
            for (const key of ['password']) {
                const field = document.getElementById(`phase-${phase.id}-${key}`);
                if (field) field.value = '';
            }
            feedback(`Slave ${job.agent_id} · ${job.job_id}: ${job.status}. Follow status, Stop and synchronized reports in Agents → View agent → Remote jobs.`, 'success');
        } catch (error) { feedback(error.message, 'error'); }
        return;
    }

    if (phase.id === "09") { p09Feedback.pending = true; feedback("P09 submitting… Waiting for the API."); }
    if (phase.id === "06") p06Feedback.pending = true;
    try {

        let result;
        if (phase.id === "08") {
            const form = new FormData();
            for (const [key, value] of Object.entries(data)) form.append(key, String(value));
            form.append("wordlist_file", document.getElementById("phase-08-file").files[0]);
            result = await apiPostForm(`/api/phase/${phase.id}/run`, form);
        } else {
            result = await apiPost(
                `/api/phase/${phase.id}/run`,
                data, phase.id === "09" ? 20000 : 0
            );
        }


        feedback(
            result.message ||
            `Attack Technique ${phase.id} started.`,
            "success"
        );


        for (const key of dryRun && usesStandalonePort(phase) ? [] : ["password", "powershell"]) {
            const input = document.getElementById(`phase-${phase.id}-${key}`); if (input) input.value = "";
        }
        if (phase.id === "09") {
            if (!result.incident_id) throw new Error("P09 API response missing job ID. Inspect Logs/Output before retrying.");
            feedback(`P09 submitted · ${result.incident_id}. Waiting for job status…`);
            followP09Job(result.incident_id);
        }
        MrnStandaloneReport.track(phase.id, result.incident_id);
        if (phase.id === "06") {
            feedback(`P06 submitted · ${result.incident_id}. Waiting for job status…`);
            followP06Job(result.incident_id);
        }
        await refreshLog();

        console.log(
            "Attack Technique execution:",
            result
        );

    }

    catch (error) {
        if (phase.id === "06") p06Feedback.pending = false;
        if (phase.id === "09") p09Feedback.pending = false;

        console.error(
            "Attack Technique execution error:",
            error
        );


        feedback(
            phase.id === "09" && ["TimeoutError", "TypeError", "AbortError"].includes(error.name)
                ? "P09 submission could not be confirmed: request timed out or connection failed. Inspect Logs/Output and job status before retrying."
                : error.message,
            "error"
        );
    }
}

document.addEventListener("DOMContentLoaded", () => {
    for (const id of ["campaignPowershell", "campaignBash"]) document.getElementById(id)?.addEventListener("input", updateCampaignP10Review);
    updateCampaignP10Review();
    const toggle = document.getElementById("powershellEnabled");
    const fields = document.getElementById("campaignPowershellFields");
    if (toggle && fields) toggle.addEventListener("change", () => {
        fields.hidden = !toggle.checked;
        if (!toggle.checked) {document.getElementById("campaignPowershell").value = ""; document.getElementById("campaignBash").value = "";}
        updateCampaignP10Review();
    });
});

// ==========================================================
// PHASE STATUS
// ==========================================================

function updatePhases(phases) {
    window.MrnUI?.setExecutionStatuses(phases);

    const cards =
        document.querySelectorAll(
            "#phaseGrid .phase-card"
        );

    cards.forEach(card => {

        const phase =
            card.dataset.phase;

        const statusElement =
            card.querySelector(
                ".phase-status"
            );

        if (!statusElement) {
            return;
        }

        const status =
            phases?.[phase] ||
            "pending";

        card.classList.remove(
            "phase-running",
            "phase-complete",
            "phase-failed",
            "phase-skipped", "phase-partial", "phase-interrupted"
        );

        switch (status) {
            case "partial":
            case "interrupted":
                statusElement.textContent = status.toUpperCase();
                card.classList.add(`phase-${status}`);
                break;

            case "skipped":
            case "disabled":
                statusElement.textContent = "SKIPPED";
                card.classList.add("phase-skipped");
                break;

            case "running":

                statusElement.textContent =
                    "RUNNING";

                card.classList.add(
                    "phase-running"
                );

                break;


            case "complete":

                statusElement.textContent =
                    "COMPLETE";

                card.classList.add(
                    "phase-complete"
                );

                break;


            case "failed":

                statusElement.textContent =
                    "FAILED";

                card.classList.add(
                    "phase-failed"
                );

                break;


            default:

                statusElement.textContent =
                    "NOT RUN";
        }
    });
}


// ==========================================================
// STATUS
// ==========================================================

async function refreshStatus() {

    try {

        const data =
            await apiGet(
                "/api/status"
            );
        if (window.MrnOverview) window.MrnOverview.refresh();

        const running =
            Boolean(
                data.process_running ??
                data.running
            );

        setSystemStatus(
            data.status
        );

const dashboardCampaignStatus =
    document.getElementById(
        "dashboardCampaignStatus"
    );

if (dashboardCampaignStatus) {

    dashboardCampaignStatus.textContent =
        String(
            data.status || "idle"
        ).toUpperCase();


    dashboardCampaignStatus.classList.remove(
        "dashboard-good",
        "dashboard-running",
        "dashboard-warning",
        "dashboard-danger"
    );


    switch (
        String(
            data.status || "idle"
        ).toLowerCase()
    ) {

        case "running":

            dashboardCampaignStatus.classList.add(
                "dashboard-running"
            );

            break;


        case "complete":

            dashboardCampaignStatus.classList.add(
                "dashboard-good"
            );

            break;


        case "failed":

            dashboardCampaignStatus.classList.add(
                "dashboard-danger"
            );

            break;


        case "stopped":

            dashboardCampaignStatus.classList.add(
                "dashboard-warning"
            );

            break;
    }
}

        // --------------------------------------------------
        // INCIDENT ID
        // --------------------------------------------------

        const id =
            data.state?.incident_id ||
            data.incident_id;

        if (incidentId && !window.MrnOverview) {

            if (id) {

                incidentId.textContent =
                    id;

            } else {

                incidentId.textContent =
                    "No active incident";
            }
        }


        // --------------------------------------------------
        // ATTACK TECHNIQUES
        // --------------------------------------------------

        if (data.state?.phases) {

            updatePhases(
                data.state.phases
            );

        } else if (data.phases) {

            updatePhases(
                data.phases
            );
        }


        // --------------------------------------------------
        // BUTTONS
        // --------------------------------------------------

        if (startButton) {

            startButton.disabled =
                running;
        }

        if (stopButton) {

            stopButton.disabled =
                !running;
        }


        // --------------------------------------------------
        // CAMPAIGN FINISHED
        // --------------------------------------------------

        if (
            campaignWasRunning &&
            !running
        ) {

            await refreshInventory();
            await refreshLog();

            if (
                data.status ===
                "complete"
            ) {

                showMessage(
                    "MrNobody Incident Platform campaign completed.",
                    "success"
                );
            }
        }

        campaignWasRunning =
            running;

    }

    catch (error) {

        setSystemStatus(
            "failed"
        );

        console.error(
            "Status error:",
            error
        );
    }
}


// ==========================================================
// START CAMPAIGN
// ==========================================================

function campaignP10Summary(powershell, bash) {
    return `P10: PowerShell ${powershell.trim() ? "configured" : "not configured"} / Bash ${bash.trim() ? "configured" : "not configured"}${!powershell.trim() && !bash.trim() ? " - skipped (NOT_CONFIGURED)" : ""}`;
}
function updateCampaignP10Review() {
    const summary = document.getElementById("campaignP10Review");
    if (summary) summary.textContent = campaignP10Summary(document.getElementById("campaignPowershell")?.value || "", document.getElementById("campaignBash")?.value || "");
}

async function startCampaign() {

    // Keep the selected scenario stable throughout this submission.
    const scenario = selectedScenario;
    let liveSelection;
    try { liveSelection = campaignLiveSelection(); }
    catch (error) { showMessage(error.message, 'error'); return; }
    const powershell = document.getElementById("campaignPowershell")?.value || "";
    const bash = document.getElementById("campaignBash")?.value || "";
    const powershellEnabled = !!document.getElementById("powershellEnabled")?.checked;

    hideMessage();



    // ------------------------------------------------------
    // General
    // ------------------------------------------------------

    const incidentIp =
        document
            .getElementById(
                "incidentIp"
            )
            ?.value
            .trim() || "";


    const webPorts =
        document
            .getElementById(
                "webPorts"
            )
            ?.value
            .trim() || "";


    const exfilPort =
        Number(
            document
                .getElementById(
                    "exfilPort"
                )
                ?.value
        );


    // ------------------------------------------------------
    // Linux / SSH
    // ------------------------------------------------------

    const sshUser =
        document
            .getElementById(
                "sshUser"
            )
            ?.value
            .trim() || "";


    const sshPassword =
        document
            .getElementById(
                "sshPassword"
            )
            ?.value || "";


    const sshPort =
        Number(
            document
                .getElementById(
                    "sshPort"
                )
                ?.value
        );


    // ------------------------------------------------------
    // Windows / RDP
    // ------------------------------------------------------

    const rdpUser =
        document
            .getElementById(
                "rdpUser"
            )
            ?.value
            .trim() || "";


    const rdpPassword =
        document
            .getElementById(
                "rdpPassword"
            )
            ?.value || "";


    const rdpPort =
        Number(
            document
                .getElementById(
                    "rdpPort"
                )
                ?.value
        );

    // ------------------------------------------------------
    // Wordlist Authentication
    // ------------------------------------------------------

    const wordlistEnabled =
        document
            .getElementById(
                "wordlistEnabled"
            )
            ?.checked === true;


    const wordlistUsers =
        document
            .getElementById(
                "wordlistUsers"
            )
            ?.value
            .trim() || "";


    const wordlistSource = document.getElementById("wordlistSource")?.value || "upload";
    const wordlistPath = document.getElementById("wordlistPath")?.value.trim() || "";

    const wordlistFile =
        document
            .getElementById(
                "wordlistFile"
            )
            ?.files?.[0] || null;

    // ------------------------------------------------------
    // CLIENT VALIDATION - GENERAL
    // ------------------------------------------------------

    if (!incidentIp) {

        showMessage(
            "IncidentVM IP is required.",
            "error"
        );

        return;
    }


    if (!webPorts) {

        showMessage(
            "At least one web/proxy port is required.",
            "error"
        );

        return;
    }


    // ------------------------------------------------------
    // CLIENT VALIDATION - LINUX
    // ------------------------------------------------------

    if (!sshUser) {

        showMessage(
            "Linux SSH username is required.",
            "error"
        );

        return;
    }


    if (!sshPassword) {

        showMessage(
            "Linux SSH password is required.",
            "error"
        );

        return;
    }


    if (
        !Number.isInteger(sshPort) ||
        sshPort < 1 ||
        sshPort > 65535
    ) {

        showMessage(
            "Valid Linux SSH port is required.",
            "error"
        );

        return;
    }


    // ------------------------------------------------------
    // CLIENT VALIDATION - WINDOWS
    // ------------------------------------------------------

    if (!rdpUser) {

        showMessage(
            "Windows username is required.",
            "error"
        );

        return;
    }


    if (!rdpPassword) {

        showMessage(
            "Windows password is required.",
            "error"
        );

        return;
    }


    if (
        !Number.isInteger(rdpPort) ||
        rdpPort < 1 ||
        rdpPort > 65535
    ) {

        showMessage(
            "Valid Windows RDP port is required.",
            "error"
        );

        return;
    }


        // ------------------------------------------------------
    // CLIENT VALIDATION - WORDLIST
    // ------------------------------------------------------

    if (wordlistEnabled) {

        if (!wordlistUsers) {

            showMessage(
                "At least one wordlist username is required.",
                "error"
            );

            return;
        }


        if (wordlistSource === "server" && !wordlistPath.startsWith("/")) {
            showMessage("Enter an absolute wordlist path on the MrNobody server.", "error"); return;
        }
        if (!["upload", "server"].includes(wordlistSource)) {
            showMessage("Choose a wordlist source.", "error"); return;
        }
        if (wordlistSource === "upload" && !wordlistFile) {

            showMessage(
                "A password wordlist file is required.",
                "error"
            );

            return;
        }
    }

    // ------------------------------------------------------
    // CLIENT VALIDATION - EXFIL
    // ------------------------------------------------------

    if (
        !Number.isInteger(exfilPort) ||
        exfilPort < 1 ||
        exfilPort > 65535
    ) {

        showMessage(
            "Valid exfiltration port is required.",
            "error"
        );

        return;
    }


    // ------------------------------------------------------
    // CONFIRM
    // ------------------------------------------------------

    const confirmed =
    window.confirm(
        (scenario
            ? `Start ${scenario.name}?\n\n`
            : "Start the Full Incident scenario?\n\n") +
        "The campaign will dynamically discover hosts " +
        "and execute the configured simulation attack techniques.\n\n" +
        "Linux targets will use SSH credentials.\n" +
        "Windows targets will use RDP credentials.\n" +
        campaignP10Summary(powershellEnabled ? powershell : "", powershellEnabled ? bash : "") + "\n" +
        (liveSelection.p06_live_lab ? 'P06 Live Lab: one generated file on one verified P03 host; one Master receipt.\n' : 'P06 Live Lab: disabled; existing staging flow.\n') +
        (liveSelection.p11_live_lab ? `P11 Live Lab: up to ${liveSelection.beacon_count} Slave-origin attempts, ${liveSelection.beacon_interval}s interval, ${liveSelection.beacon_duration}s limit.\n` : 'P11 Live Lab: disabled.\n') +
        (
            wordlistEnabled
                ? "Wordlist authentication is ENABLED."
                : "Wordlist authentication is DISABLED."
        )
    );

    if (!confirmed) {
        return;
    }


    if (startButton) {

        startButton.disabled =
            true;
    }


    showMessage(
        "Starting campaign...",
        "info"
    );


    try {

        const formData =
        new FormData();
        for (const [key, value] of Object.entries(liveSelection)) formData.append(key, String(value));


        // --------------------------------------------------
        // General
        // --------------------------------------------------

        formData.append(
            "incident_ip",
            incidentIp
        );

        formData.append(
            "web_ports",
            webPorts
        );


        // --------------------------------------------------
        // Linux / SSH
        // --------------------------------------------------

        formData.append(
            "ssh_username",
            sshUser
        );

        formData.append(
            "ssh_password",
            sshPassword
        );

        formData.append(
            "ssh_port",
            String(sshPort)
        );


        // --------------------------------------------------
        // Windows / RDP
        // --------------------------------------------------
        if (!scenario || scenario.id === "full-incident") {
            const persistence = {};
            document.querySelectorAll("[data-campaign-p11]").forEach(input => {if (input.value) persistence[input.dataset.campaignP11] = input.value;});
            formData.append("persistence", JSON.stringify(persistence));
        }
        formData.append("powershell_enabled", powershellEnabled ? "1" : "0");
        if (powershellEnabled || scenario?.id !== "full-incident" && scenario?.phases?.includes("10")) {
            formData.append("powershell_windows", powershell);
            formData.append("bash", bash);
        }

        formData.append(
            "rdp_username",
            rdpUser
        );

        formData.append(
            "rdp_password",
            rdpPassword
        );

        formData.append(
            "rdp_port",
            String(rdpPort)
        );


        // --------------------------------------------------
        // Wordlist Authentication
        // --------------------------------------------------

        formData.append(
            "wordlist_enabled",
            wordlistEnabled ? "1" : "0"
        );

        formData.append(
            "wordlist_users",
            wordlistUsers
        );

        if (
            wordlistEnabled && wordlistSource === "upload" &&
            wordlistFile
        ) {

            formData.append(
                "wordlist_file",
                wordlistFile
            );
        }


        // --------------------------------------------------
        // Exfiltration
        // --------------------------------------------------
        if (wordlistEnabled && wordlistSource === "server") formData.append("wordlist_path", wordlistPath);

        formData.append(
            "exfil_port",
            String(exfilPort)
        );


        const result =
            await apiPostForm(
                scenario
                    ? `/api/scenario/${encodeURIComponent(scenario.id)}/start`
                    : "/api/start",
                formData
            );


        // --------------------------------------------------
        const powershellField = document.getElementById("campaignPowershell");
        if (powershellField) powershellField.value = "";
        const bashField = document.getElementById("campaignBash");
        if (bashField) bashField.value = "";
        updateCampaignP10Review();
        // Remove passwords immediately after successful
        // submission.
        // --------------------------------------------------

        const sshPasswordField =
            document.getElementById(
                "sshPassword"
            );

        if (sshPasswordField) {

            sshPasswordField.value =
                "";
        }


        const rdpPasswordField =
            document.getElementById(
                "rdpPassword"
            );

        if (rdpPasswordField) {

            rdpPasswordField.value =
                "";
        }


        if (
            incidentId &&
            result.incident_id
        ) {

            incidentId.textContent =
                result.incident_id;
        }


        setSystemStatus(
            "running"
        );


        campaignWasRunning =
            true;


        showMessage(
            result.incident_id
                ? `Campaign ${result.incident_id} started.`
                : (result.message || "MrNobody Incident Platform started."),
            "success"
        );


        await refreshStatus();
        await refreshInventory();
        await refreshLog();

    }

    catch (error) {

        if (startButton) {

            startButton.disabled =
                false;
        }


        showMessage(
            error.message,
            "error"
        );
    }
}


// ==========================================================
// STOP CAMPAIGN
// ==========================================================

async function stopCampaign() {

    const confirmed =
        window.confirm(
            "Stop the running incident campaign?"
        );


    if (!confirmed) {
        return;
    }


    if (stopButton) {

        stopButton.disabled =
            true;
    }


    showMessage(
        "Stopping campaign...",
        "info"
    );


    try {

        await apiPost(
            "/api/stop"
        );


        setSystemStatus(
            "stopped"
        );


        showMessage(
            "Campaign stopped.",
            "success"
        );


        await refreshStatus();
        await refreshInventory();
        await refreshLog();

    }

    catch (error) {

        showMessage(
            error.message,
            "error"
        );

        await refreshStatus();
    }
}


// ==========================================================
// INVENTORY COUNTERS
// ==========================================================

function setCount(
    id,
    value
) {

    const element =
        document.getElementById(
            id
        );

    if (element) {

        element.textContent =
            Number(value || 0);
    }
}


function arrayFromState(
    state,
    key
) {

    if (!state) {
        return [];
    }

    if (
        Array.isArray(
            state[key]
        )
    ) {

        return state[key];
    }

    return [];
}


// ==========================================================
// INVENTORY
// ==========================================================

async function refreshInventory() {

    try {

        const data =
            await apiGet(
                "/api/inventory"
            );


        const networks =
            data.networks?.networks
                ? data.networks.networks
                : [];


        const hosts =
            data.discovered?.hosts
                ? data.discovered.hosts
                : (
                    Array.isArray(data.hosts)
                        ? data.hosts
                        : []
                );


        const webTargets =
            data.web?.targets
                ? data.web.targets
                : [];


        const compromised =
            data.compromised?.hosts
                ? data.compromised.hosts
                : hosts.filter(
                    host =>
                        host.compromised === true
                );


        const transfers =
            data.exfiltration?.transfers
                ? data.exfiltration.transfers
                : [];


        const impacted =
            data.impact?.hosts
                ? data.impact.hosts
                : [];


        // --------------------------------------------------
        // COUNTERS
        // --------------------------------------------------

        setCount(
            "networkCount",
            networks.length
        );

        setCount(
            "hostCount",
            hosts.length
        );

        setCount(
            "webCount",
            webTargets.length
        );

        setCount(
            "compromisedCount",
            compromised.length
        );

        setCount(
            "exfilCount",
            transfers.length
        );

        setCount(
            "impactCount",
            impacted.length
        );


        renderInventory(
            hosts,
            compromised,
            impacted
        );

    }

    catch (error) {

        console.error(
            "Inventory error:",
            error
        );
    }
}


// ==========================================================
// INVENTORY TABLE
// ==========================================================

function renderInventory(
    hosts,
    compromised,
    impacted
) {

    if (!inventoryTable) {
        return;
    }


    inventoryTable.innerHTML =
        "";


    if (!hosts.length) {

        const row =
            document.createElement(
                "tr"
            );

        const cell =
            document.createElement(
                "td"
            );

        cell.colSpan =
            6;

        cell.className =
            "empty-table";

        cell.textContent =
            "No discovery data available.";

        row.appendChild(
            cell
        );

        inventoryTable.appendChild(
            row
        );

        return;
    }


    const compromisedIps =
        new Set(
            compromised.map(
                host =>
                    typeof host === "string"
                        ? host
                        : host.ip
            )
        );


    const impactedIps =
        new Set(
            impacted.map(
                host =>
                    typeof host === "string"
                        ? host
                        : host.ip
            )
        );


    hosts.forEach(host => {

        const row =
            document.createElement(
                "tr"
            );


        // --------------------------------------------------
        // IP
        // --------------------------------------------------

        addCell(
            row,
            host.ip || "-"
        );


        // --------------------------------------------------
        // NETWORK
        // --------------------------------------------------

        addCell(
            row,
            host.network || "-"
        );


        // --------------------------------------------------
        // INTERFACE
        // --------------------------------------------------

        addCell(
            row,
            host.interface || "-"
        );


        // --------------------------------------------------
        // WEB
        // --------------------------------------------------

        addStatusCell(
            row,
            host.web_candidate
                ? "YES"
                : "NO",
            host.web_candidate
                ? "good"
                : "neutral"
        );


        // --------------------------------------------------
        // COMPROMISED
        // --------------------------------------------------

        const isCompromised =
            compromisedIps.has(
                host.ip
            ) ||
            host.compromised === true;


        addStatusCell(
            row,
            isCompromised
                ? "YES"
                : "NO",
            isCompromised
                ? "danger"
                : "neutral"
        );


        // --------------------------------------------------
        // STATUS
        // --------------------------------------------------

        let status =
            "DISCOVERED";

        let statusClass =
            "neutral";


        if (
            impactedIps.has(
                host.ip
            )
        ) {

            status =
                "IMPACTED";

            statusClass =
                "danger";

        } else if (
            isCompromised
        ) {

            status =
                "COMPROMISED";

            statusClass =
                "warning";

        } else if (
            host.web_candidate
        ) {

            status =
                "WEB TARGET";

            statusClass =
                "good";
        }


        addStatusCell(
            row,
            status,
            statusClass
        );


        inventoryTable.appendChild(
            row
        );
    });
}


// ==========================================================
// TABLE HELPERS
// ==========================================================

function addCell(
    row,
    value
) {

    const cell =
        document.createElement(
            "td"
        );

    cell.textContent =
        value;

    row.appendChild(
        cell
    );
}


function addStatusCell(
    row,
    value,
    type
) {

    const cell =
        document.createElement(
            "td"
        );


    const badge =
        document.createElement(
            "span"
        );


    badge.className =
        `table-badge table-${type}`;


    badge.textContent =
        value;


    cell.appendChild(
        badge
    );


    row.appendChild(
        cell
    );
}


// ==========================================================
// CAMPAIGN LOG
// ==========================================================

// One shared request updates visible panels; navigation refreshes newly opened pages.
// Hidden panels keep their content and scroll position. The backend
// streams campaign, standalone Attack Technique and update output into the same log.
let logRefreshInFlight = false;

async function refreshLog() {
    if (logRefreshInFlight) return;
    logRefreshInFlight = true;
    try {
        const data = await apiGet("/api/log");
        document.querySelectorAll("[data-live-log]").forEach(panel => {
            if (panel.clientHeight === 0) return;
            const wasNearBottom =
                panel.scrollHeight - panel.scrollTop - panel.clientHeight < 100;
            panel.textContent = [data.log || "", ...p09Feedback.lines].filter(Boolean).join("\n") || "Waiting for output...";
            if (wasNearBottom) panel.scrollTop = panel.scrollHeight;
        });
        document.querySelectorAll("[data-log-status]").forEach(status => {
            status.textContent = "Live · refreshes every 2 seconds";
        });
    } catch (error) {
        document.querySelectorAll("[data-log-status]").forEach(status => {
            status.textContent = "Unable to refresh output. Retrying automatically; you can also press REFRESH.";
        });
        document.querySelectorAll("[data-live-log]").forEach(panel => {
            if (p09Feedback.lines.length) panel.textContent = p09Feedback.lines.join("\n") + "\nLogs unavailable: check web service/proxy connectivity.";
        });
        console.error("Log error:", error);
    } finally {
        logRefreshInFlight = false;
    }
}


// ==========================================================
// POLLING
// ==========================================================

function startPolling() {

    MrnUI.refreshDashboard();
    if (!statusTimer) {

        statusTimer =
            setInterval(
                refreshStatus,
                STATUS_INTERVAL
            );
    }


    if (!inventoryTimer) {

        inventoryTimer =
            setInterval(
                () => { refreshInventory(); MrnUI.refreshDashboard(); },
                INVENTORY_INTERVAL
            );
    }


    if (!logTimer) {

        logTimer =
            setInterval(
                refreshLog,
                LOG_INTERVAL
            );
    }
}

async function runUpdate() {

    const confirmed =
        window.confirm(
            "Run MrNobody update?"
        );

    if (!confirmed) {
        return;
    }

    if (updateButton) {
        updateButton.disabled = true;
    }

    showMessage(
        "Starting MrNobody update...",
        "info"
    );

    try {

        const result =
            await apiPost(
                "/api/update"
            );

        showMessage(
            result.message ||
            "MrNobody update started.",
            "success"
        );

        await refreshLog();

        setTimeout(
            async () => {
                await loadPhases();
                await refreshLog();

                if (updateButton) {
                    updateButton.disabled = false;
                }
            },
            3000
        );

    }

    catch (error) {

        showMessage(
            error.message,
            "error"
        );

        if (updateButton) {
            updateButton.disabled = false;
        }
    }
}

// ==========================================================
// PAGE NAVIGATION
// ==========================================================

function showPage(pageName) {
    if (window.location && window.history?.replaceState) {
        if (pageName === 'agents' && !window.location.hash.startsWith('#agents')) window.history.replaceState(null, '', '#agents');
        else if (pageName !== 'agents' && window.location.hash.startsWith('#agents')) window.history.replaceState(null, '', window.location.pathname + window.location.search);
    }

    if (pageName) ++reportNavigationVersion;
    if (["dashboard", "system", "agents", "receiver"].includes(pageName)) MrnUI.refreshDashboard(true);
    const primaryPage = {builder: "scenarios", campaigns: "scenarios", inventory: "system"}[pageName] || pageName;

    if (pageName === "reports") refreshReports();

    if (pageName) refreshLog();

    if (!pageName) {
        return;
    }


    const pages =
        document.querySelectorAll(
            ".app-page"
        );


    pages.forEach(page => {

        page.classList.remove(
            "app-page-active"
        );
    });


    const targetPage =
        document.getElementById(
            `page-${pageName}`
        );


    if (targetPage) {

        targetPage.classList.add(
            "app-page-active"
        );
    }


    const navItems =
        document.querySelectorAll(
            ".nav-item"
        );


    navItems.forEach(item => {

        item.classList.toggle("nav-active", item.dataset.page === primaryPage);
        if (item.dataset.page === primaryPage) item.setAttribute("aria-current", "page");
        else item.removeAttribute("aria-current");
    });
}

// Ground truth is rendered as text: evidence can contain host-supplied markup.
function reportNode(tag, text, parent) {
    const node = document.createElement(tag);
    if (text !== undefined && text !== null) node.textContent = String(text);
    if (parent) parent.appendChild(node);
    return node;
}

function reportTable(parent, headers, rows) {
    const container = reportNode("div", null, parent);
    container.className = "table-container";
    const table = reportNode("table", null, container);
    table.className = "inventory-table";
    const heading = reportNode("tr", null, reportNode("thead", null, table));
    headers.forEach(text => reportNode("th", text, heading));
    const body = reportNode("tbody", null, table);
    rows.forEach(values => {
        const row = reportNode("tr", null, body);
        values.forEach(value => reportNode("td", value ?? "Unavailable", row));
    });
    if (!rows.length) {
        const cell = reportNode("td", "No recorded evidence.", reportNode("tr", null, body));
        cell.colSpan = headers.length;
    }
}

function reportType(report) {
    return report.report_type === "standalone_phase" ? `Standalone Attack Technique ${report.phase_id || ""}` : "Campaign";
}

const REPORT_PHASES = [
    ["01", "Discovery"], ["02", "Web"], ["03", "Initial Access"], ["08", "Credential Access"], ["09", "AD Privilege Escalation"], ["10", "Custom Remote Command"], ["11", "Persistence"], ["04", "Internal Discovery"], ["05", "Staging"], ["06", "Exfiltration"], ["07", "Impact"]
];
function phaseCode(id) { return String(id).startsWith('P') ? id : `P${id}`; }
const reportArray = value => Array.isArray(value) ? value : [];
let reportHistory = [];
const reportCache = new Map();
let reportFilterVersion = 0;
let reportOpenVersion = 0;
let reportNavigationVersion = 0;
let reportRefreshVersion = 0;

function reportStatus(value) {
    const status = ({complete: "success", failed: "failure", disabled: "skipped",
        pending: "not_run", running: "interrupted"})[value] || value;
    return ["success", "partial", "failure", "skipped", "interrupted", "not_run"].includes(status) ? status : "unknown";
}

function reportBadge(parent, value) {
    const badge = reportNode("span", value || "Unknown", parent);
    badge.className = `report-status report-status-${reportStatus(value)}`;
    return badge;
}

function reportTechniques(report) {
    const unique = new Map();
    const add = (technique, phaseIds = []) => {
        if (typeof technique === "string") technique = {id: technique};
        if (!technique || !/^T\d{4}(?:\.\d{3})?$/.test(technique.id)) return;
        const existing = unique.get(technique.id) || {id: technique.id, name: technique.name, phases: []};
        if (!existing.name) existing.name = technique.name;
        existing.phases = [...new Set([...existing.phases, ...phaseIds])];
        unique.set(technique.id, existing);
    };
    reportArray(report.mitre_summary).forEach(t => add(t, reportArray(t.phases)));
    reportArray(report.phases).forEach(p => reportArray(p.mitre?.techniques).forEach(t => add(t, [p.id])));
    return [...unique.values()];
}

function reportMitre(parent, techniques) {
    const cards = reportNode("div", null, parent);
    cards.className = "report-mitre-grid";
    techniques.forEach(technique => {
        const card = reportNode("div", null, cards);
        card.className = "report-mitre-card";
        const link = reportNode("a", `${technique.id}${technique.name ? " · " + technique.name : ""}`, card);
        // Construct trusted URLs, never use host-supplied hrefs.
        link.href = `https://attack.mitre.org/techniques/${technique.id.replace(".", "/")}/`;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        reportNode("p", `Mapped Attack Techniques: ${reportArray(technique.phases).join(", ") || "Unrecorded"}`, card);
    });
    if (!techniques.length) reportNode("p", "No technique mappings recorded.", cards);
}

function reportAssets(report) {
    const assets = new Map();
    const mark = (host, state, reference) => {
        if (typeof host === "string") host = {ip: host};
        if (!host || typeof host.ip !== "string" || !host.ip.trim()) return;
        const asset = assets.get(host.ip) || {ip: host.ip, hostname: "", states: new Set(), references: new Set()};
        if (host.hostname) asset.hostname = host.hostname;
        asset.states.add(state);
        asset.references.add(reference);
        assets.set(host.ip, asset);
    };
    reportArray(report.phases).forEach(p => reportArray(p.staging_hosts).forEach(ip => mark({ip}, 'authenticated staging source', 'P05 STAGING_SUCCESS')));
    reportArray(report.phases).filter(p => p.id === '05').forEach(p => reportArray(p.artifacts).forEach(a => {
        mark({ip: a.host}, 'authenticated staging source', 'artifact evidence');
        mark({ip: a.host}, 'staged', 'artifact evidence');
    }));
    const state = report.evidence || {};
    reportArray((report.inventory || state.inventory)?.hosts).forEach(h => mark(h, "discovered", "inventory.hosts"));
    reportArray(state.web_targets?.targets).forEach(h => mark(h, "targeted", "web_targets.targets"));
    reportArray(report.phases).filter(p => p.id === '02').forEach(p => reportArray(p.web_endpoints)
        .forEach(endpoint => mark(endpoint, "web discovery target", "P02 web evidence")));
    reportArray(report.phases).filter(p => p.id === '03').forEach(p => reportArray(p.access_endpoints)
        .forEach(endpoint => mark(endpoint, "access validation target", "P03 access evidence")));
    reportArray((report.compromised_hosts || state.compromised)?.hosts).forEach(h => {
        if (h.compromised !== false) mark(h, "compromised", "compromised_hosts.hosts");
    });
    reportArray(state.staging?.hosts).forEach(h => {
        if (h.staged !== false) mark(h, "staged", "staging.hosts");
    });
    reportArray(state.exfiltration?.transfers).forEach(t => {
        mark({ip: t.destination || t.receiver}, "downstream receiver", "exfiltration.transfers (receiver)");
        mark({ip: t.source}, "targeted", "exfiltration.transfers (source)");
        if (t.successful === true) mark({ip: t.source}, "exfiltrated", "exfiltration.transfers (successful)");
    });
    reportArray(state.impact?.hosts).forEach(h => {
        if (h.impacted !== false) mark(h, "impacted", "impact.hosts");
    });
    // Only explicit action events establish targets/outcomes. Do not treat a
    // receiver as exfiltrated, an open port as compromise, or metadata as activity.
    const events = [...reportArray(report.events), ...reportArray(report.phases).flatMap(p => reportArray(p.events))];
    events.forEach(e => {
        const name = e.event || "";
        const ref = `${name} · ${e.evidence?.path || "ground truth"}${e.evidence?.line ? ":" + e.evidence.line : ""}`;
        if (name.startsWith('INTERNAL_DISCOVERY') && e.target) mark({ip:e.target}, 'scanned target', ref);
        if (name.startsWith('INTERNAL_DISCOVERY') && e.source) mark({ip: e.source}, 'remote execution source', ref);
        if (/^(WEB_|ACCESS_|WORDLIST_|STAGING_|IMPACT_|INTERNAL_DISCOVERY)/.test(name) && e.target)
            mark({ip: e.target}, "targeted", ref);
        if (name === "HOST_DISCOVERED" || name === "Discovered") mark({ip: e.target}, "discovered", ref);
        if (/^EXFIL_/.test(name)) mark({ip: e.source || e.fields?.source}, "targeted", ref);
        if (name === "ACCESS_SUCCESS") mark({ip: e.target}, "compromised", ref);
        if (name === "STAGING_SUCCESS") mark({ip: e.target}, "staged", ref);
        if (/^EXFIL_/.test(name) && e.fields?.destination) mark({ip: e.fields.destination}, "downstream receiver", ref);
        if (name === "EXFIL_SUCCESS") mark({ip: e.source || e.fields?.source}, "exfiltrated", ref);
        if (name === "IMPACT_SUCCESS") mark({ip: e.target}, "impacted", ref);
    });
    return [...assets.values()];
}

function reportMetric(parent, label, value) {
    const card = reportNode("div", null, parent);
    card.className = "report-metric";
    reportNode("strong", value ?? "Unavailable", card);
    reportNode("span", label, card);
}

async function fetchReport(id) {
    if (!reportCache.has(id)) {
        const pending = apiGet(`/api/reports/${encodeURIComponent(id)}`);
        reportCache.set(id, pending);
        pending.catch(() => { if (reportCache.get(id) === pending) reportCache.delete(id); });
    }
    return reportCache.get(id);
}

function reportFilterValue(id) {
    return document.getElementById(id)?.value || "";
}

async function filterReports() {
    const table = document.getElementById("reportTable");
    if (!table) return;
    const version = ++reportFilterVersion;
    const type = reportFilterValue("reportTypeFilter");
    const status = reportFilterValue("reportStatusFilter");
    const phase = reportFilterValue("reportPhaseFilter");
    const query = reportFilterValue("reportSearch").trim().toLowerCase();
    const candidates = reportHistory.filter(r => (!type || (r.report_type || "campaign") === type) && (!status || r.status === status));
    table.replaceChildren();
    reportNode("td", "Filtering reports…", reportNode("tr", null, table)).colSpan = 7;
    let unavailable = 0;
    const results = new Array(candidates.length);
    let next = 0;
    // Bound detail requests for larger histories. Reuse immutable report snapshots.
    await Promise.all(Array.from({length: Math.min(4, candidates.length)}, async () => {
        while (next < candidates.length && version === reportFilterVersion) {
            const index = next++;
            const row = candidates[index];
            const idMatch = String(row.id || "").toLowerCase().includes(query);
            let detail;
            if ((phase && row.report_type !== "standalone_phase") || (query && !idMatch)) {
                try { detail = await fetchReport(row.id); }
                catch { unavailable++; continue; }
            }
            const phaseMatch = !phase || (row.report_type === "standalone_phase" ? row.phase_id === phase :
                reportArray(detail?.phases).some(p => p.id === phase));
            const textMatch = !query || idMatch || reportAssets(detail || {}).some(a =>
                `${a.ip} ${a.hostname}`.toLowerCase().includes(query));
            if (phaseMatch && textMatch) results[index] = row;
        }
    }));
    if (version !== reportFilterVersion) return;
    const reports = results.filter(Boolean);
    table.replaceChildren();
    reports.forEach(report => {
        const row = reportNode("tr", null, table);
        const identity = reportNode("td", report.id, row);
        if (report.scenario_name || report.scenario) reportNode("small", report.scenario_name || report.scenario, identity).className = "report-list-meta";
        if (report.techniques?.length) reportNode("small", report.techniques.map(t => `${phaseCode(t.id)} · ${t.name}`).join(" → "), identity).className = "report-list-meta";
        [reportType(report), report.status, report.started, report.summary?.hosts, report.summary?.compromised]
            .forEach(value => reportNode("td", value ?? "Unavailable", row));
        const button = reportNode("button", "Open report", reportNode("td", null, row));
        button.type = "button";
        button.addEventListener("click", () => openReport(report.id, {reveal: true}));
    });
    if (!reports.length) {
        reportNode("td", reportHistory.length ? "No reports match these filters." :
            "No incident reports available. Run a Full Incident campaign or an individual Attack Technique to create one.",
        reportNode("tr", null, table)).colSpan = 7;
    }
    const notice = document.getElementById("reportFilterNotice");
    if (notice) notice.textContent = `${reports.length} of ${reportHistory.length} reports shown.${unavailable ? ` ${unavailable} reports could not be searched; refresh to retry.` : ""}`;
}

async function refreshReports() {
    const table = document.getElementById("reportTable");
    if (!table) return;
    const version = ++reportRefreshVersion;
    ++reportFilterVersion;
    try {
        const data = await apiGet("/api/reports");
        if (version !== reportRefreshVersion) return;
        reportHistory = reportArray(data.reports);
        for (const [id, key] of [["reportIncidentCount", null], ["reportCompromisedCount", "compromised"],
                                 ["reportExfilCount", "exfiltration"], ["reportImpactCount", "impact"]]) {
            const node = document.getElementById(id);
            if (node) node.textContent = String(key ? reportHistory.reduce((n, r) => n + (Number(r.summary?.[key]) || 0), 0) : reportHistory.length);
        }
        await filterReports();
    } catch (error) {
        if (version !== reportRefreshVersion) return;
        ++reportFilterVersion;
        reportHistory = [];
        table.replaceChildren();
        reportNode("td", `Could not load reports: ${error.message}`, reportNode("tr", null, table)).colSpan = 7;
        for (const id of ["reportIncidentCount", "reportCompromisedCount", "reportExfilCount", "reportImpactCount"]) {
            const node = document.getElementById(id);
            if (node) node.textContent = "Unavailable";
        }
        const notice = document.getElementById("reportFilterNotice");
        if (notice) notice.textContent = "History unavailable. Refresh to retry.";
    }
}

function renderReportArtifacts(parent, phase) {
    if (phase.artifact_overview) reportNode('p', phase.artifact_overview, parent);
    reportArray(phase.artifact_outcomes).forEach(value => reportNode('p', value, parent));
    if (reportArray(phase.artifacts).length) reportNode('h4', phase.id === '05' ? 'Data Staging Findings' : 'Artifact evidence', parent);
    reportArray(phase.artifacts).forEach(artifact => {
        const card = reportNode('article', null, parent);
        card.className = 'report-artifact';
        reportNode('h4', artifact.filename || artifact.name, card);
        reportArray(artifact.display).forEach(([label, value]) => {
            reportNode('strong', label + ': ', card);
            reportNode('p', value, card);
        });
        reportArray(artifact.inspection).forEach(command => reportNode('pre', command, card));
        // Selectable, full text also works when clipboard access is unavailable.
        if (artifact.sha256 && typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
            const copy = reportNode('button', 'Copy SHA256', card);
            copy.type = 'button';
            copy.addEventListener('click', async () => {
                try { await navigator.clipboard.writeText(artifact.sha256); copy.textContent = 'Copied SHA256'; }
                catch { copy.textContent = 'Select the SHA256 above to copy'; }
            });
        }
    });
}

function renderReportPhase(parent, phase, groundTruth = true) {
    const analysis = phase.analysis || {};
    const section = reportNode("section", null, parent);
    section.className = "report-phase-detail";
    reportNode("h3", `${phase.id} · ${phase.name}`, section);
    reportBadge(section, phase.status);
    renderReportArtifacts(section, phase);
    if (phase.id === '01') {
        const ports = reportArray(phase.open_ports);
        reportNode('h4', 'Recorded open TCP ports', section);
        if (ports.length) {
            if (groundTruth) {
                reportNode('p', 'Typical use and CyberLab roles come from the port and lab profile. Verify the listening application separately.', section);
                reportTable(section, ['Host', 'TCP port', 'Typical use', 'CyberLab role', 'OT candidate'],
                    ports.slice(0, 100).map(port => [port.ip, port.port, port.typical_use, port.lab_use, port.ot_candidate ? 'Yes' : '']));
            } else {
                reportNode('p', 'Investigate which services use the recorded ports before comparing your findings in Ground Truth View.', section);
                reportTable(section, ['Host', 'TCP port'], ports.slice(0, 100).map(port => [port.ip, port.port]));
            }
            if (ports.length > 100) reportNode('p', `Showing 100 of ${ports.length} open ports. See the saved inventory for the full list.`, section);
        } else {
            reportNode('p', 'No open TCP ports were recorded.', section);
        }
    }
    const webEndpoints = reportArray(phase.web_endpoints);
    if (webEndpoints.length) {
        reportNode('h4', 'Web Discovery endpoints', section);
        if (groundTruth) {
            reportTable(section, ['Host and port', 'Recorded response', 'Page title'],
                webEndpoints.map(e => [e.endpoint, e.response, e.title || 'Unavailable']));
        } else {
            reportNode('p', webEndpoints.map(e => e.endpoint).join(', '), section);
            reportNode('p', 'Compare the recorded responses in Ground Truth View after investigating.', section);
        }
    }
    if (phase.discovery_overview) {
        reportNode('p', phase.discovery_overview, section);
        if (groundTruth) reportArray(phase.discovery_findings).forEach(detail => reportNode('p', detail, section));
        else reportNode('p', 'Identify source and scanned target separately; correlate ping and TCP results with independent logs. Exact probe answers are in Ground Truth View.', section);
    }
    if (phase.id === '03') {
        const checks = reportArray(phase.access_endpoints);
        reportNode('h4', 'Access validation endpoints', section);
        if (checks.length) {
            const columns = ['Host', 'Protocol', 'Port'];
            const rows = checks.map(e => [e.ip, e.protocol, e.port ?? 'Unavailable']);
            if (groundTruth) {
                columns.push('Recorded result');
                rows.forEach((row, index) => row.push(checks[index].result));
            }
            reportTable(section, columns, [...new Map(rows.map(row => [JSON.stringify(row), row])).values()]);
        } else {
            reportNode('p', 'No access endpoints were recorded.', section);
        }
        if (!groundTruth && phase.action_outcome) reportNode('p', phase.action_outcome, section);
    } else if (phase.action_outcome) {
        reportNode('p', phase.action_outcome, section);
        reportArray(phase.action_evidence).forEach(detail => reportNode('p', detail, section));
    }
    if (phase.prerequisite_outcome) {
        reportNode('p', phase.prerequisite_outcome, section);
        reportArray(phase.prerequisite_evidence).forEach(detail => reportNode('p', detail, section));
    }
    reportNode("p", `${phase.started || "No recorded start"} → ${phase.ended || "No recorded end"}`, section);
    reportNode("h4", "What happened — recorded facts", section);
    reportNode("p", (groundTruth ? analysis.what_happened : "Review collected logs to establish source, target, method and outcome. Attack Technique status describes the run, not the success of each action.") || "Historical report: no educational analysis recorded. Review the available evidence.", section);
    for (const [key, label] of [["findings", "Findings"], ["detection", "Detection in the CyberLab"],
        ["investigation_tasks", "Investigation tasks"], ["prevention", "Prevention / Mitigation"]]) {
        reportNode("h4", label, section);
        const list = reportNode("ul", null, section);
        const items = key === "findings" && !groundTruth ? ["Compare host and network evidence before concluding which actions succeeded."] : reportArray(analysis[key]);
        (items.length ? items : ["Unavailable in this report."]).forEach(item => reportNode("li", item, list));
    }
    reportNode("p", analysis.guidance_notice || "Educational guidance is separate from recorded evidence.", section).className = "muted";
    if (groundTruth) {
    reportNode("h4", "Evidence references", section);
    const refs = reportArray(analysis.evidence);
    refs.forEach(e => reportNode("p", `${e.path} · line ${e.line}`, section));
    if (!refs.length) reportNode("p", "No evidence references recorded.", section);
    }
    reportNode("h4", "MITRE ATT&CK — technique metadata", section);
    reportMitre(section, reportTechniques({phases: [phase]}));
    if (!groundTruth) return;
    const raw = reportNode("details", null, section);
    reportNode("summary", "Technical ground-truth events", raw);
    if (phase.id === "04" && reportArray(phase.events).length > 200) reportNode("p", "Showing 200 events; full evidence is in raw JSON.", raw);
    reportTable(raw, ["Timestamp", "Action", "Source", "Target", "Protocol / method", "Outcome", "Evidence"],
        reportArray(phase.events).slice(0, phase.id === "04" ? 200 : undefined).map(e => [e.timestamp, e.event, e.source, e.target,
            [e.protocol, e.method].filter(Boolean).join(" / "), e.outcome, e.message]));
}

function renderFimReport(detail, report, groundTruth) {
    const incident = report.incident;
    const fim = report.file_integrity;
    reportNode('h2', 'P12 · File Integrity Monitoring', detail);
    reportNode('p', incident.id, detail);
    reportBadge(detail, incident.status);
    reportTable(detail, ['Field', 'Recorded value'], [
        ['Endpoint', fim.endpoint], ['Started (UTC)', incident.started], ['Finished (UTC)', incident.ended],
    ]);
    reportNode('h3', 'Find in Wazuh', detail);
    const steps = reportNode('ol', null, detail);
    for (const step of reportArray(fim.investigation_steps)) reportNode('li', step, steps);
    if (groundTruth) {
        reportNode('h3', 'Recorded file activity', detail);
        for (const action of reportArray(fim.actions)) {
            reportTable(detail, ['Field', 'Recorded value'], [
                ['Event', action.event], ['Path', action.path], ['Timestamp (UTC)', action.timestamp],
                ['SHA-256 before', action.sha256_before || '—'], ['SHA-256 after', action.sha256_after || '—'],
            ]);
        }
        if (!reportArray(fim.actions).length) reportNode('p', 'No completed file action was recorded for this run.', detail);
        reportNode('h3', 'MITRE ATT&CK', detail);
        reportMitre(detail, reportTechniques(report));
    } else {
        reportNode('p', 'Use Ground Truth View to compare the recorded file action and hashes after investigating.', detail);
    }
}

function renderReport(detail, report, id, mode = "investigation", selectedPhase = null) {
    const groundTruth = mode === "ground-truth";
    const controls = reportNode("div", null, detail);
    controls.className = "report-view-controls";
    controls.setAttribute("role", "group");
    controls.setAttribute("aria-label", "Report view");
    for (const [value, label] of [["investigation", "Investigation View"], ["ground-truth", "Ground Truth View"]]) {
        const toggle = reportNode("button", label, controls);
        toggle.type = "button";
        toggle.setAttribute("aria-pressed", String(mode === value));
        toggle.addEventListener("click", () => {
            detail.replaceChildren();
            renderReport(detail, report, id, value, selectedPhase);
        });
    }
    const exports = reportNode("div", null, detail);
    exports.className = "report-export-controls";
    for (const [label, suffix] of [["Download HTML", `/export/html?view=${mode}`], ["Download PDF", `/export/pdf?view=${mode}`], ["Open raw JSON", "?raw=1"]]) {
        const link = reportNode("a", label, exports);
        link.href = `/api/reports/${encodeURIComponent(id)}${suffix}`;
        if (label === "Open raw JSON") { link.target = "_blank"; link.rel = "noopener noreferrer"; }
    }
    if (report.phase_id === 'P12' && report.file_integrity) {
        renderFimReport(detail, report, groundTruth);
        return;
    }
    reportNode("p", groundTruth ? "Ground Truth View: recorded answers and technical evidence." : "Investigation View: investigate independently, then switch freely to Ground Truth View to compare answers. Exports follow this selection.", detail);

    const incident = report.incident || {};
    const assets = reportAssets(report);
    const techniques = reportTechniques(report);
    reportNode("h2", "Incident overview", detail);
    reportNode("h3", incident.id || id, detail);
    reportNode("p", `${reportType(report)} · ${incident.scenario_name || incident.scenario || "Unknown scenario"}`, detail);
    if (report.execution) reportNode("p", `Profile: ${report.execution.profile?.mode || "normal"} · Target duration: ${report.execution.profile?.duration || 0}s · Scenario ID: ${incident.scenario}`, detail);
    reportBadge(detail, incident.status);
    reportNode("p", `Started: ${incident.started || "Unavailable"} · Ended: ${incident.ended || "Unavailable"}`, detail);
    const metrics = reportNode("div", null, detail);
    metrics.className = "report-metrics";
    for (const [label, key, evidence] of [["Hosts discovered", "hosts", report.inventory || report.evidence?.inventory],
        ["Compromised hosts", "compromised", report.compromised_hosts || report.evidence?.compromised],
        ["Exfiltration transfers recorded", "exfiltration", report.evidence?.exfiltration],
        ["Impacted hosts", "impact", report.evidence?.impact]]) {
        const count = report.summary?.[key] ?? (evidence ? reportArray(key === "exfiltration" ? evidence.transfers : evidence.hosts).length : null);
        reportMetric(metrics, label, count);
    }
    if (report.summary?.involved_hosts != null) reportMetric(metrics, "Involved hosts (incident evidence)", report.summary.involved_hosts);
    reportMetric(metrics, "MITRE techniques mapped", techniques.length);
    reportNode("h3", "Attack timeline", detail);
    reportNode("p", "Select a recorded Attack Technique to read its analysis. Status describes the technique run; it does not confirm every action succeeded.", detail);
    const timeline = reportNode("div", null, detail);
    timeline.className = "report-timeline";
    const phases = reportArray(report.phases);
    const phaseDetail = reportNode("div", null);
    phaseDetail.id = "reportPhaseAnalysis";
    phaseDetail.setAttribute("aria-live", "polite");
    const buttons = [];
    const selectPhase = (phase, selected) => {
        buttons.forEach(b => b.setAttribute("aria-pressed", String(b === selected)));
        phaseDetail.replaceChildren();
        selectedPhase = phase.id;
        renderReportPhase(phaseDetail, phase, groundTruth);
    };
    // Historical retired phases use the saved report order, never today's plan.
    const ordered = phases.some(p => Number(p.id) >= 12 && Number(p.id) <= 18) ? phases : [...REPORT_PHASES.filter(([phaseId]) => !["09", "10", "11"].includes(phaseId) || phases.some(p => p.id === phaseId)).map(([phaseId, name]) => phases.find(p => p.id === phaseId) ||
        {id: phaseId, name, status: "not_run", absent: true}), ...phases.filter(p => !REPORT_PHASES.some(([phaseId]) => p.id === phaseId))];
    ordered.forEach(phase => {
        const button = reportNode("button", null, timeline);
        button.type = "button";
        button.className = `report-timeline-step report-status-${reportStatus(phase.status)}`;
        button.setAttribute("aria-controls", "reportPhaseAnalysis");
        button.setAttribute("aria-pressed", "false");
        reportNode("strong", `${phase.id} · ${phase.name}`, button);
        reportBadge(button, phase.status);
        reportNode("small", `${phase.started || "No recorded start"} → ${phase.ended || "No recorded end"}`, button);
        if (phase.absent) reportNode("small", "No technique record in this report", button);
        button.disabled = !!phase.absent;
        button.addEventListener("click", () => selectPhase(phase, button));
        buttons.push(button);
    });
    reportNode("h3", "MITRE ATT&CK summary", detail);
    reportNode("p", "Attack Technique metadata mappings describe relevant techniques; they do not prove every technique executed or succeeded. Verify the evidence below.", detail);
    reportMitre(detail, techniques);
    reportNode("h3", "Affected assets", detail);
    if (groundTruth) {
    reportNode("p", "Recorded states only. — means no supporting evidence, not proof the host was unaffected. Successful transfers mark their source, not the receiver. Snapshot membership records compromise, staging and impact unless explicitly false.", detail);
    const states = ["discovered", "targeted", "compromised", "staged", "exfiltrated", "impacted"];
    if (assets.some(a => a.states.has('authenticated staging source'))) states.push('authenticated staging source');
    if (assets.some(a => a.states.has('downstream receiver'))) states.push('downstream receiver');
    if (assets.some(a => a.states.has('remote execution source'))) states.push('remote execution source', 'scanned target');
    if (assets.some(a => a.states.has('web discovery target'))) states.push('web discovery target');
    if (assets.some(a => a.states.has('access validation target'))) states.push('access validation target');
    if (assets.length > 100) reportNode('p', 'Showing 100 of ' + assets.length + ' involved assets; full evidence remains in raw JSON.', detail);
    reportTable(detail, ["Host", "Hostname", ...states.map(s => s[0].toUpperCase() + s.slice(1)), "Evidence source"],
        assets.slice(0, 100).map(a => [a.ip, a.hostname || "Unavailable", ...states.map(s => a.states.has(s) ? "Recorded" : "—"), [...a.references].slice(0,10).join("; ") + (a.references.size > 10 ? "; references capped; see raw JSON" : "")]));
    } else {
        reportNode("p", "Review the discovered inventory and correlate logs to determine which assets were affected. Confirm compromise, staging, transfer and impact in Ground Truth View after investigating.", detail);
        const roles = ['remote execution source', 'scanned target', 'authenticated staging source', 'downstream receiver', 'web discovery target', 'access validation target'];
        const involved = assets.filter(a => roles.some(s => a.states.has(s)));
        if (involved.length) reportTable(detail, ['Involved host', 'Evidence role'], involved.slice(0,100).map(a => [a.ip, [...a.states].filter(s => roles.includes(s)).join(', ')]));
        const inventory = report.inventory || report.evidence?.inventory;
        const hosts = reportArray(inventory?.hosts);
        if (hosts.length || !involved.length) reportTable(detail, ["Host", "Hostname"], hosts.map(a => [a.ip || a.host, a.hostname || "Unavailable"]));
    }
    reportArray(report.phases).filter(p => p.id === '06').forEach(p => {
        reportArray(p.artifacts).forEach(a => {
            reportNode('h4', 'P06 synthetic source: ' + (a.host || 'unrecorded'), detail);
            reportTable(detail, ['Field', 'Recorded evidence'], reportArray(a.display));
        });
    });
    reportNode("h3", "Attack Technique analysis", detail);
    detail.appendChild(phaseDetail);
    const previous = ordered.findIndex(p => !p.absent && p.id === selectedPhase);
    const first = previous >= 0 ? previous : ordered.findIndex(p => !p.absent);
    if (first >= 0) selectPhase(ordered[first], buttons[first]);
    else reportNode("p", "No technique records available.", phaseDetail);
    if (groundTruth) {
    const raw = reportNode("details", null, detail);
    raw.className = "report-raw";
    reportNode("summary", "Raw technical evidence and JSON", raw);
    const download = reportNode("a", "Open raw JSON", raw);
    download.href = `/api/reports/${encodeURIComponent(id)}?raw=1`;
    download.target = "_blank";
    download.rel = "noopener noreferrer";
    for (const key of ["inventory", "compromised_hosts", "evidence", "events", "sources", "campaign"]) {
        const section = reportNode("details", null, raw);
        reportNode("summary", key, section);
        reportNode("pre", JSON.stringify(report[key] ?? "Unavailable", null, 2).slice(0, reportArray(report.phases).some(p => p.discovery) ? 65536 : undefined), section);
    }
    }
    if (report.evidence_availability && Object.keys(report.evidence_availability).length) {
        reportNode('h3', 'Evidence availability', detail);
        Object.entries(report.evidence_availability).forEach(([key, value]) => reportNode('p', key + ': ' + value, detail));
    }
    if (reportArray(report.warnings).length) {
        reportNode("h3", "Evidence availability", detail);
        report.warnings.forEach(warning => reportNode("p", warning, detail));
    }
}

// Only history-row clicks request a reveal. Recheck after the browser has laid
// out the rendered report: another selection or page navigation cancels it.
function revealReportDetails(version, navigationVersion) {
    window.requestAnimationFrame(() => {
        if (version !== reportOpenVersion || navigationVersion !== reportNavigationVersion) return;
        const heading = document.getElementById("reportDetailsHeading");
        if (!heading || !heading.getClientRects().length) return;
        let inset = 16;
        document.querySelectorAll("header, .topbar, .app-header").forEach(header => {
            const position = window.getComputedStyle(header).position;
            const rect = header.getBoundingClientRect();
            if (["sticky", "fixed"].includes(position) && rect.top <= 0 && rect.bottom > 0) {
                inset = Math.max(inset, rect.bottom + 16);
            }
        });
        heading.style.scrollMarginTop = inset + "px";
        heading.focus({preventScroll: true});
        heading.scrollIntoView({
            block: "start",
            behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth"
        });
    });
}

async function openReport(id, {reveal = false} = {}) {
    const detail = document.getElementById("reportDetail");
    if (!detail) return;
    const version = ++reportOpenVersion;
    const navigationVersion = reportNavigationVersion;
    detail.replaceChildren();
    reportNode("p", "Loading report…", detail);
    try {
        const report = await fetchReport(id);
        if (version !== reportOpenVersion) return;
        if (report.incident?.id !== id) throw new Error("Report identity does not match the selected incident.");
        detail.replaceChildren();
        renderReport(detail, report, id);
        if (reveal) revealReportDetails(version, navigationVersion);
    } catch (error) {
        if (version !== reportOpenVersion) return;
        detail.replaceChildren();
        reportNode("p", `Could not load report: ${error.message}`, detail);
    }
}

for (const id of ["reportTypeFilter", "reportStatusFilter", "reportPhaseFilter", "reportSearch"]) {
    document.getElementById(id)?.addEventListener(id === "reportSearch" ? "input" : "change", filterReports);
}



function initializeNavigation() {

    const navItems =
        document.querySelectorAll(
            ".nav-item"
        );


    navItems.forEach(item => {

        item.addEventListener(
            "click",
            () => {

                showPage(
                    item.dataset.page
                );
            }
        );
    });
}

function initializeDashboardActions() {

    const actionButtons =
        document.querySelectorAll(
            "[data-page-link]"
        );


    actionButtons.forEach(button => {

        button.addEventListener(
            "click",
            () => {

                showPage(
                    button.dataset.pageLink
                );
            }
        );
    });
}

// ==========================================================
// EVENT HANDLERS
// ==========================================================

const wordlistEnabledField =
    document.getElementById(
        "wordlistEnabled"
    );

const wordlistUsersField =
    document.getElementById(
        "wordlistUsers"
    );

const wordlistFileField =
    document.getElementById(
        "wordlistFile"
    );


function updateWordlistFields() {
    const enabledP08 = wordlistEnabledField?.checked === true;
    const fields = document.getElementById("wordlistFields");
    const source = document.getElementById("wordlistSource");
    const path = document.getElementById("wordlistPath");
    const server = source?.value === "server";
    if (fields) {fields.hidden = !enabledP08; fields.classList.toggle("hidden", !enabledP08);}
    if (source) source.disabled = !enabledP08;
    if (path) path.disabled = !enabledP08 || !server;
    const uploadFields = document.getElementById("wordlistUploadFields");
    const serverFields = document.getElementById("wordlistServerFields");
    if (uploadFields) uploadFields.hidden = server;
    if (serverFields) serverFields.hidden = !server;

    const enabled =
        wordlistEnabledField?.checked === true;

    if (wordlistUsersField) {

        wordlistUsersField.disabled =
            !enabled;
    }

    if (wordlistFileField) {

        wordlistFileField.disabled =
            !enabled || server;
    }
}

if (updateButton) {

    updateButton.addEventListener(
        "click",
        runUpdate
    );
}

document.getElementById("wordlistSource")?.addEventListener("change", updateWordlistFields);

if (wordlistEnabledField) {

    wordlistEnabledField.addEventListener(
        "change",
        updateWordlistFields
    );

    updateWordlistFields();
}

if (startButton) {

    startButton.addEventListener(
        "click",
        startCampaign
    );
}


if (stopButton) {

    stopButton.addEventListener(
        "click",
        stopCampaign
    );
}


if (refreshInventoryButton) {

    refreshInventoryButton.addEventListener(
        "click",
        refreshInventory
    );
}


document.querySelectorAll("[data-refresh-log]").forEach(button => {
    button.addEventListener("click", refreshLog);
});

if (refreshLogButton) {

    refreshLogButton.addEventListener(
        "click",
        refreshLog
    );
}


// ==========================================================
// INITIALIZE
// ==========================================================

async function initialize() {

    setSystemStatus(
        "idle"
    );

    initializeNavigation();
    initializeDashboardActions();

    try {

        /*
         * Configuration must be loaded before the other
         * GUI components so the form receives defaults
         * from Flask/defaults.conf.
         */

        await loadConfiguration();
        await loadPhases();
        await loadScenarios();
        MrnUI.refreshDashboard();

        await refreshStatus();
        await refreshInventory();
        await refreshLog();

    }

    catch (error) {

        console.error(
            "Initialization error:",
            error
        );
    }


    startPolling();
}


document.addEventListener(
    "DOMContentLoaded",
    initialize
);




// MRN_EXECUTION_OVERVIEW
/* Read-only Dashboard projection. Refresh is driven by the existing status poll. */
(() => {
    'use strict';
    let pending = false;
    const duration = seconds => {
        if (!Number.isFinite(seconds)) return 'Unavailable';
        const hours = Math.floor(seconds / 3600), minutes = Math.floor(seconds % 3600 / 60);
        return [hours && `${hours} h`, minutes && `${minutes} min`, !hours && !minutes && `${Math.floor(seconds)} s`].filter(Boolean).join(' ');
    };
    function node(parent, tag, text, cls) {
        const value = document.createElement(tag);
        if (text !== undefined) value.textContent = String(text);
        if (cls) value.className = cls;
        parent.appendChild(value);
        return value;
    }
    function render(data) {
        const root = document.getElementById('executionOverview');
        if (!root) return;
        root.replaceChildren();
        const id = document.getElementById('incidentId');
        if (id) id.textContent = data.incident_id || 'No active incident';
        if (typeof setSystemStatus === 'function') setSystemStatus(data.status);
        const card = document.getElementById('dashboardCampaignStatus');
        if (card) {
            card.textContent = String(data.status || 'idle').toUpperCase();
            card.classList.remove('dashboard-good', 'dashboard-running', 'dashboard-warning', 'dashboard-danger');
            const cls = {running: 'dashboard-running', complete: 'dashboard-good', partial: 'dashboard-warning', failed: 'dashboard-danger', interrupted: 'dashboard-warning'}[data.status];
            if (cls) card.classList.add(cls);
        }
        const execution = data.execution;
        if (!execution) {node(root, 'p', 'No active execution', 'muted'); return;}
        const status = data.active ? 'Running' : data.status === 'complete' ? 'Last execution · Complete' : `Last execution · ${data.status}`;
        node(root, 'p', status, 'overview-status');
        if (!data.active) node(root, 'p', 'No active execution', 'muted');
        const fields = node(root, 'dl', undefined, 'overview-fields');
        const pair = (label, value) => {node(fields, 'dt', label); node(fields, 'dd', value);};
        pair({campaign: 'Built-in campaign', custom: 'Custom scenario', phase: 'Standalone Attack Technique'}[execution.type] || 'Execution', `${execution.name || execution.id} · ${execution.id}`);
        pair('Execution profile', {normal: 'Normal', slow: 'Slow', custom: 'Custom'}[execution.profile?.mode] || 'Normal');
        pair('Started', data.started ? new Date(data.started).toLocaleString() : 'Unavailable');
        pair(data.active ? 'Elapsed' : 'Recorded elapsed', duration(data.elapsed_seconds));
        if (data.planned_seconds) pair('Target / planned duration', `${duration(data.planned_seconds)} · best-effort`);
        pair('Triggered by', execution.trigger === 'scheduler' ? `Scheduler · ${execution.schedule_id || 'reference unavailable'}` : 'Manual');
        if (data.current_phase) pair('Current attack technique', `P${data.current_phase.id} · ${data.current_phase.name}`);
        else if (data.active) pair('Current attack technique', 'Preparing / waiting for attack technique state');
        if (data.next_phase) pair('Next planned attack technique', `P${data.next_phase.id} · ${data.next_phase.name}`);
        const progress = data.progress;
        if (progress?.total) {
            node(root, 'p', `${progress.percent}% · ${progress.complete}/${progress.total} executable attack techniques complete`);
            const bar = node(root, 'progress'); bar.max = 100; bar.value = progress.percent;
            bar.setAttribute('aria-label', 'Progress by completed attack techniques');
        }
        node(root, 'p', 'Progress reflects attack technique states. Timing and planned windows are best-effort; actual runtime may extend.', 'muted');
        const timeline = node(root, 'ol', undefined, 'overview-timeline');
        (data.timeline || []).forEach(phase => {
            const row = node(timeline, 'li');
            node(row, 'span', `P${phase.id} · ${phase.name}`);
            const allowed = ['complete', 'partial', 'running', 'pending', 'skipped', 'failed', 'interrupted'];
            const state = allowed.includes(phase.status) ? phase.status : 'pending';
            node(row, 'span', state, `overview-phase overview-${state}`);
            if (phase.activity_notice) node(row, 'small', phase.activity_notice, 'muted');
            if (phase.action_result === 'command_error') node(row, 'small', 'Custom remote command failed', 'muted');
            if (phase.action_result === 'success_with_warning') node(row, 'small', 'Completed with nonfatal stderr/warnings', 'muted');
            if (execution.profile?.mode !== 'normal' && (phase.start_offset !== undefined || phase.duration !== undefined)) {
                node(row, 'small', [phase.start_offset !== undefined && `Planned start +${duration(phase.start_offset)}`, phase.duration !== undefined && `activity window ${duration(phase.duration)}`].filter(Boolean).join(' · '), 'muted');
            }
        });
        if (data.logs?.length) {
            const details = node(root, 'details'); node(details, 'summary', 'Recent lifecycle log');
            details.open = true; node(details, 'pre', data.logs.join('\n'), 'overview-log');
        }
        if (data.report_id && /^(?:MRN|H3)-[A-Za-z0-9_-]+$/.test(data.report_id)) {
            const link = node(root, 'button', 'Open incident report', 'button'); link.type = 'button';
            link.addEventListener('click', () => {showPage('reports'); openReport(data.report_id);});
        }
    }
    async function refresh() {
        if (pending) return;
        pending = true;
        try {
            const response = await fetch('/api/execution-status');
            if (!response.ok) throw new Error('Status unavailable');
            render(await response.json());
        } catch (_) {
            const root = document.getElementById('executionOverview');
            if (root) {root.replaceChildren(); node(root, 'p', 'Execution status unavailable · retrying on next refresh', 'muted');}
        } finally {pending = false;}
    }
    window.MrnOverview = {refresh, render};
})();


window.mrnConfigureRemotePhase = async (agent, phaseId) => {
    const data = await apiGet('/api/phases');
    const phase = data.phases.find(item => item.id === phaseId);
    if (!phase || !['02', '03'].includes(phaseId)) throw new Error('Remote phase unavailable.');
    showPage('phases');
    renderPhaseDetail(phase, Object.freeze({...agent}));
    phaseDetail.scrollIntoView({block: 'start'});
};
