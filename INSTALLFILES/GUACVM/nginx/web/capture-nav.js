/* Optional feature: no tab is rendered on installations without capture. */
(async () => {
  try {
    const response = await fetch('/api/capture', {cache:'no-store'});
    if (!response.ok || !(await response.json()).enabled) return;
    const nav = document.querySelector('nav.tabs');
    if (!nav || nav.querySelector('[data-capture-nav]')) return;
    const link = document.createElement('a');
    link.href='/pages/capture.html'; link.textContent='Packet Capture';
    link.dataset.captureNav='true';
    if (location.pathname==='/pages/capture.html') link.className='active';
    const settings=nav.querySelector('[href="/pages/settings.html"]');
    nav.insertBefore(link,settings);
  } catch (_) { /* A missing optional backend must not affect other pages. */ }
})();
