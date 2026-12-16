"use strict";

(() => {
    const panel = document.getElementById('fimTechniqueTemplate')?.content.firstElementChild;
    if (!panel) return;
    window.showMrnFimTechnique = container => container.appendChild(panel);
    let lastStatus = '';
    window.mrnFimTechniqueStatus = () => lastStatus;

    const byId = id => panel.querySelector(`#${id}`);
    const form = byId('fimActionForm');
    const action = byId('fimAction');
    const path = byId('fimPath');
    const fullPath = byId('fimFullPath');
    const os = byId('fimCliOS');
    const command = byId('fimCliCommand');
    const mitre = byId('fimMitre');
    const status = byId('fimStatus');
    const run = byId('fimRun');
    const init = byId('fimInit');
    const report = byId('fimReport');
    const resultPanel = byId('fimResult');
    const reportButton = byId('fimOpenReport');

    reportButton.addEventListener('click', () => {
        if (!reportButton.dataset.id) return;
        showPage('reports');
        openReport(reportButton.dataset.id, {reveal: true});
    });

    function setRunStatus(value) {
        lastStatus = value;
        window.dispatchEvent(new Event('mrn-fim-status'));
    }

    function updateForm() {
        const deleting = action.value === 'delete';
        mitre.textContent = deleting ? 'T1070.004 · File Deletion' : 'T1565.001 · Stored Data Manipulation';
        mitre.href = deleting ? 'https://attack.mitre.org/techniques/T1070/004/'
            : 'https://attack.mitre.org/techniques/T1565/001/';

        const relative = path.value.replaceAll('\\', '/');
        const parts = relative.split('/');
        const safePart = /^(?:[A-Za-z0-9_][A-Za-z0-9_. -]{0,62}[A-Za-z0-9_-]|[A-Za-z0-9_])$/;
        const device = /^(?:con|prn|aux|nul|com[0-9]|lpt[0-9])$/i;
        const valid = relative.length <= 160 && parts.length <= 6 && relative.toLowerCase().endsWith('.txt')
            && parts.every(part => safePart.test(part) && !device.test(part.split('.')[0].trimEnd()));
        path.setCustomValidity(!path.value || valid ? '' : 'Enter a relative .txt path such as lesson/inventory.txt.');
        const {watchPath, pathSeparator} = panel.dataset;
        fullPath.textContent = valid ? [watchPath, ...parts].join(pathSeparator) : 'Enter a valid test file path';
        run.disabled = init.disabled || !valid;
        const python = os.value === 'windows' ? 'py -3' : 'python3';
        command.value = valid ? `${python} fim-phase.py file --action ${action.value} --path '${relative}'` : '';
    }

    path.addEventListener('input', updateForm);
    action.addEventListener('change', updateForm);
    os.addEventListener('change', updateForm);
    updateForm();

    async function submit(actionName, filePath) {
        if (init.disabled) return;
        run.disabled = init.disabled = action.disabled = path.disabled = true;
        resultPanel.hidden = true;
        report.value = '';
        status.textContent = 'Running on this MrNobody VM…';
        if (actionName !== 'init') setRunStatus('running');
        try {
            const response = await window.mrnFetch('/api/techniques/fim', {
                method: 'POST', headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({action: actionName, path: filePath}),
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.message || 'The FIM action failed.');
            if (actionName === 'init') {
                status.textContent = `Folder ready. Monitor ${result.watch_path} in Wazuh.`;
            } else {
                report.value = JSON.stringify(result, null, 2);
                reportButton.dataset.id = `MRN-P12-${result.run_id}`;
                resultPanel.hidden = false;
                status.textContent = `${result.phase_id} completed on ${result.endpoint}. Run ID ${result.run_id}.`;
                setRunStatus('complete');
            }
        } catch (error) {
            if (actionName !== 'init') setRunStatus('failed');
            status.textContent = error.message;
        } finally {
            init.disabled = action.disabled = path.disabled = false;
            updateForm();
        }
    }

    init.addEventListener('click', () => submit('init', ''));
    form.addEventListener('submit', event => {
        event.preventDefault();
        updateForm();
        if (!run.disabled && form.reportValidity()) submit(action.value, path.value);
    });
})();
