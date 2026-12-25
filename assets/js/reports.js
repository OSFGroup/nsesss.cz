(function () {
  'use strict';
  const types = [
    ['transcription', 'Chyba v přepisu textu standardu'],
    ['formatting', 'Chyba ve formátování nebo struktuře standardu'],
    ['methodology', 'Chyba v metodickém výkladu'],
    ['link', 'Nefunkční odkaz nebo příloha'],
    ['technical', 'Funkční nebo technická chyba portálu'],
    ['suggestion', 'Námět na zlepšení'], ['other', 'Jiné']
  ];
  const labels = { chapter: 'Kapitola', 'chapter-section': 'Podkapitola', requirement: 'Požadavek',
    definition: 'Základní pojem', appendix: 'Příloha', methodology: 'Metodický výklad' };
  const make = (tag, text) => { const el = document.createElement(tag); if (text) el.textContent = text; return el; };
  function field(form, label, name, tag, attrs = {}) {
    const wrap = make('label', label); const input = make(tag);
    input.name = name;
    Object.entries(attrs).forEach(([key, val]) => input.setAttribute(key, val));
    wrap.append(input); form.append(wrap); return input;
  }
  async function mount(host, context = {}) {
    const form = make('form'); form.className = 'report-form';
    const type = field(form, 'Typ hlášení *', 'type', 'select', { required: '' });
    type.append(new Option('Vyberte typ hlášení', ''));
    types.forEach(([key, label]) => type.append(new Option(label, key)));
    type.value = context.type === 'methodology' ? 'methodology' : context.type === 'appendix' ? 'link' : context.type ? 'formatting' : '';
    const edition = field(form, 'Vydání NSESSS', 'edition', 'select');
    edition.append(new Option('Netýká se konkrétního vydání', ''));
    const affected = field(form, 'Dotčená část standardu', 'affected', 'input', { maxlength: '300' });
    affected.value = (context.label || '').slice(0, 300);
    field(form, 'Stručný název hlášení *', 'title', 'input', { required: '', maxlength: '150' });
    field(form, 'Popis *', 'description', 'textarea', { required: '', maxlength: '5000', rows: '6' });
    field(form, 'Kontaktní e-mail', 'email', 'input', { type: 'email', maxlength: '254', autocomplete: 'email' });
    form.append(make('small', 'Kontaktní e-mail bude využit výhradně pro případné upřesnění nebo vyřízení tohoto hlášení.'));
    const trap = make('input'); trap.name = 'website'; trap.tabIndex = -1; trap.autocomplete = 'off'; trap.className = 'report-trap'; trap.setAttribute('aria-hidden', 'true'); form.append(trap);
    const submit = make('button', 'Odeslat hlášení'); submit.type = 'submit';
    const status = make('p'); status.className = 'report-status'; status.setAttribute('role', 'status');
    form.append(submit, status); host.replaceChildren(form);
    form.addEventListener('submit', async event => {
      event.preventDefault(); if (!form.reportValidity()) return;
      const data = Object.fromEntries(new FormData(form));
      // Drop the original target when the reporter changes the edition or affected part.
      if (edition.value === context.edition && affected.value === (context.label || '').slice(0, 300)) {
        data.targetType = context.type || ''; data.targetId = context.id || '';
      }
      submit.disabled = true; status.textContent = 'Odesílám hlášení…';
      try {
        const response = await fetch('api/reports.php', { method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-NSESSS-Report': '1' }, body: JSON.stringify(data) });
        const result = await response.json().catch(() => null);
        if (!response.ok || !result?.id) throw new Error(result?.error || 'Příjem hlášení není dostupný. Zkuste to později.');
        status.textContent = 'Hlášení bylo přijato. Evidenční číslo ' + result.id;
        form.reset(); submit.disabled = false;
      } catch (error) {
        status.textContent = error.message || 'Hlášení se nepodařilo odeslat.'; submit.disabled = false;
      }
    });
    try {
      const response = await fetch('data/editions.json');
      if (!response.ok) throw new Error();
      const editions = await response.json();
      editions.forEach(e => edition.append(new Option(e.bulletinNumber + '/' + e.year, e.id)));
      if (editions.some(e => e.id === context.edition)) edition.value = context.edition;
    } catch { status.textContent = 'Seznam vydání se nepodařilo načíst. Zkuste stránku obnovit.'; }
  }
  function open(context) {
    let dialog = document.querySelector('#report-dialog');
    if (!dialog) {
      dialog = make('dialog'); dialog.id = 'report-dialog'; dialog.className = 'report-dialog';
      const close = make('button', 'Zavřít'); close.type = 'button'; close.className = 'report-close';
      close.addEventListener('click', () => dialog.close());
      const heading = make('h2', 'Nahlásit chybu'); heading.id = 'report-dialog-title';
      dialog.setAttribute('aria-labelledby', heading.id);
      const host = make('div'); host.className = 'report-dialog-host';
      dialog.append(close, heading, host); document.body.append(dialog);
    }
    mount(dialog.querySelector('.report-dialog-host'), context);
    if (!dialog.open) dialog.showModal();
  }
  function decorate(nodes, edition) {
    for (const node of nodes) {
      const type = node.targetType || node.kind || node.type;
      if (!labels[type] || !node.id) continue;
      const target = document.getElementById(node.id);
      if (!target || target.querySelector(':scope > .report-context')) continue;
      const button = make('button', '⚑'); button.type = 'button'; button.className = 'report-context';
      const number = node.originalLabel || node.number || '';
      const title = node.title || node.name || '';
      const label = [labels[type], number, title !== number ? title : ''].filter(Boolean).join(' ');
      button.title = 'Nahlásit chybu'; button.setAttribute('aria-label', 'Nahlásit chybu · ' + label);
      button.addEventListener('click', event => { event.preventDefault(); event.stopPropagation(); open({ type, id: node.id, label, edition }); });
      if (target.tagName === 'DETAILS' && target.querySelector(':scope > summary')) {
        target.querySelector(':scope > summary').append(button);
      } else target.prepend(button);
    }
    document.querySelectorAll('#doc-content .method-record[data-report-method]').forEach(target => {
      if (target.querySelector(':scope > .report-context')) return;
      const button = make('button', '⚑'); button.type = 'button'; button.className = 'report-context';
      button.title = 'Nahlásit chybu'; button.setAttribute('aria-label', 'Nahlásit chybu v metodickém výkladu');
      button.addEventListener('click', () => open({ type: 'methodology', id: target.dataset.reportMethod,
        label: 'Metodický výklad ' + (target.querySelector('h4')?.textContent || ''), edition }));
      target.prepend(button);
    });
  }
  window.NSESSSReports = { mount, open, decorate };
  document.addEventListener('DOMContentLoaded', () => {
    const host = document.querySelector('#report-form-host');
    if (host) mount(host);
  });
})();
