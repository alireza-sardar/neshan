'use strict';
(() => {
  const mode = ready => ready?.authenticated && ready?.toursEnabled && ready?.toursV2Enabled === true ? 'v2' : 'v1';
  if (typeof module !== 'undefined' && module.exports) module.exports = mode;
  if (typeof document === 'undefined') return;
  let started = false;
  const script = path => new Promise((resolve, reject) => {
    const item = document.createElement('script');
    item.src = path;
    item.onload = resolve;
    item.onerror = reject;
    document.head.append(item);
  });
  const stylesheet = path => new Promise((resolve, reject) => {
    const item = document.createElement('link');
    item.rel = 'stylesheet';
    item.href = path;
    item.onload = resolve;
    item.onerror = reject;
    document.head.append(item);
  });
  document.addEventListener('miniapp-ready', async event => {
    if (started) return;
    started = true;
    const ready = event.detail || {};
    const selected = mode(ready);
    const template = document.getElementById(selected === 'v2' ? 'unified-tours-template' : 'legacy-tours-template');
    document.querySelector('main').insertBefore(template.content.cloneNode(true), document.querySelector('main > footer'));
    try {
      if (selected === 'v2') {
        await stylesheet('/assets/unified-tours.css');
        await script('/assets/unified-tours-core.js');
        await script('/assets/unified-tours-adapter.js');
        await script('/assets/unified-tours.js');
      } else await script('/assets/tours.js');
      document.dispatchEvent(new CustomEvent('miniapp-ready', {detail: ready}));
    } catch (error) {
      document.getElementById('tours-tab').disabled = true;
      const alert = document.getElementById('alert');
      alert.textContent = 'نمایش تورها فعلاً در دسترس نیست. دوباره تلاش کنید.';
      alert.hidden = false;
    }
  });
})();
