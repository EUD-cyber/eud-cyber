"use strict";

(() => {
    const form = document.getElementById('fimActionForm');
    if (!form) return;

    const action = document.getElementById('fimAction');
    const path = document.getElementById('fimPath');
    const os = document.getElementById('fimCliOS');
    const command = document.getElementById('fimCliCommand');
    const mitre = document.getElementById('fimMitre');
    const status = document.getElementById('fimStatus');
    const run = document.getElementById('fimRun');
    const init = document.getElementById('fimInit');
    const report = document.getElementById('fimReport');
    const resultPanel = document.getElementById('fimResult');

    function updateCommand() {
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
        const python = os.value === 'windows' ? 'py -3' : 'python3';
        command.value = valid ? `${python} fim-phase.py file --action ${action.value} --path '${relative}'` : '';
    }

    path.addEventListener('input', updateCommand);
    action.addEventListener('change', updateCommand);
    os.addEventListener('change', updateCommand);
    updateCommand();

    async function submit(actionName, filePath) {
        if (run.disabled) return;
        run.disabled = init.disabled = true;
        resultPanel.hidden = true;
        report.value = '';
        status.textContent = 'Running on this MrNobody VM…';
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
                resultPanel.hidden = false;
                status.textContent = `${result.phase_id} completed on ${result.endpoint}. Run ID ${result.run_id}.`;
            }
        } catch (error) {
            status.textContent = error.message;
        } finally {
            run.disabled = init.disabled = false;
        }
    }

    init.addEventListener('click', () => submit('init', ''));
    form.addEventListener('submit', event => {
        event.preventDefault();
        updateCommand();
        if (form.reportValidity()) submit(action.value, path.value);
    });
})();
