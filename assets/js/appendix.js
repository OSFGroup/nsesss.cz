const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const query = new URLSearchParams(location.search);
const editionId = query.get('edition') || '';
const attachmentKey = query.get('attachment') || query.get('id') || '';
const $ = selector => document.querySelector(selector);
async function load(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Soubor ${url} není dostupný.`);
  return response.json();
}
function renderText(item) {
  const blocks = item.elements || item.children || [];
  const html = blocks.map(node => {
    const level = Math.min(5, Math.max(2, Number(node.level || 2)));
    const heading = node.title || node.name || '';
    const text = node.text || node.body || '';
    const children = (node.children || []).map(child => `<section class="appendix-text-section"><h3>${esc(child.originalLabel || '')} ${esc(child.title || child.name || '')}</h3><p>${esc(child.text || child.body || '')}</p></section>`).join('');
    return `<section class="appendix-text-section"><h${level}>${esc(node.originalLabel || '')} ${esc(heading)}</h${level}>${text ? `<p>${esc(text)}</p>` : ''}${node.rows?.length ? renderTable(node) : ''}${children}</section>`;
  }).join('');
  return html || (item.sourceText || item.text || item.description ? `<pre class="appendix-extracted-text">${esc(item.sourceText || item.text || item.description)}</pre>` : '<p class="appendix-empty">Textový přepis této přílohy není součástí aktuálních dat. K dispozici je originální soubor.</p>');
}
function renderTable(node) {
  const columns = node.columns || Object.keys(node.rows[0] || {});
  return `<div class="table-scroll"><table><thead><tr>${columns.map(column => `<th>${esc(typeof column === 'object' ? column.title || column.name : column)}</th>`).join('')}</tr></thead><tbody>${node.rows.map(row => `<tr>${columns.map(column => { const key = typeof column === 'object' ? column.id || column.name : column; return `<td>${esc(row[key] ?? '')}</td>`; }).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function xmlTree(xml) {
  const doc = new DOMParser().parseFromString(xml, 'application/xml');
  if (doc.querySelector('parsererror')) return '<p class="appendix-empty">Strukturovaný pohled XML se nepodařilo sestavit; použijte zdrojový kód.</p>';
  const render = element => `<li><details open><summary>&lt;${esc(element.tagName)}&gt;</summary>${element.attributes.length ? `<ul>${[...element.attributes].map(attr => `<li><code>${esc(attr.name)}="${esc(attr.value)}"</code></li>`).join('')}</ul>` : ''}${[...element.children].length ? `<ul>${[...element.children].map(render).join('')}</ul>` : ''}</details></li>`;
  return `<ul class="xml-tree">${render(doc.documentElement)}</ul>`;
}
function highlightXml(xml) {
  const tokens = xml.match(/<!--[\s\S]*?-->|<\?[\s\S]*?\?>|<![\s\S]*?>|<\/?[\w:.-]+|\s+[\w:.-]+(?=\s*=)|="[^"]*"|\s*\/?>|[^<]+/g) || [];
  return tokens.map(token => {
    const safe = esc(token);
    if (/^<!--/.test(token)) return `<span class="xml-comment">${safe}</span>`;
    if (/^<\?/.test(token) || /^<!/.test(token)) return `<span class="xml-declaration">${safe}</span>`;
    if (/^<\/?/.test(token) || /^\s*\/?>$/.test(token)) return `<span class="xml-tag">${safe}</span>`;
    if (/^\s+[\w:.-]+$/.test(token)) return `<span class="xml-attribute">${safe}</span>`;
    if (/^="/.test(token)) return `<span class="xml-value">${safe}</span>`;
    return safe;
  }).join('');
}
function renderPdfShell(file, title) {
  $('#appendix-content').innerHTML = `<section class="pdf-viewer" aria-label="Integrovaná čtečka PDF">
    <div class="pdf-toolbar">
      <button type="button" id="pdf-thumbnails-toggle" aria-expanded="true">Náhledy</button>
      <div class="pdf-page-controls"><button type="button" id="pdf-prev" aria-label="Předchozí strana">‹</button><label for="pdf-page">Strana</label><input id="pdf-page" type="number" min="1" value="1"><span id="pdf-page-count">/ …</span><button type="button" id="pdf-next" aria-label="Další strana">›</button></div>
      <div class="pdf-zoom-controls"><button type="button" id="pdf-zoom-out" aria-label="Oddálit">−</button><span id="pdf-zoom-label">100 %</span><button type="button" id="pdf-zoom-in" aria-label="Přiblížit">+</button></div>
      <label class="pdf-search"><span class="sr-only">Hledat v příloze</span><input id="pdf-search-input" type="search" placeholder="Hledat v textu PDF"></label>
      <span class="pdf-search-status" id="pdf-search-status" aria-live="polite"></span>
      <button type="button" id="pdf-fullscreen">Celá plocha</button>
    </div>
    <div class="pdf-viewer-body">
      <aside class="pdf-thumbnails" id="pdf-thumbnails" aria-label="Náhledy stran"></aside>
      <div class="pdf-stage" id="pdf-stage"><div class="pdf-page-wrap"><canvas id="pdf-canvas" aria-label="Zobrazená strana PDF"></canvas></div><p class="pdf-loading" id="pdf-loading">Načítám originální PDF…</p></div>
    </div>
  </section>`;
  const viewer = $('#appendix-content .pdf-viewer');
  const state = { pdf: null, page: 1, zoom: 1, pageMatches: [], activeMatch: -1, query: '', renderToken: 0, thumbObserver: null };
  const canvas = $('#pdf-canvas');
  const ctx = canvas.getContext('2d', { alpha: false });
  const clampPage = page => Math.max(1, Math.min(state.pdf?.numPages || 1, Number(page) || 1));
  const loadPdfJs = () => import('https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.min.mjs');
  const updateControls = () => {
    $('#pdf-page').value = state.page;
    $('#pdf-page-count').textContent = `/ ${state.pdf.numPages}`;
    $('#pdf-zoom-label').textContent = `${Math.round(state.zoom * 100)} %`;
    $('#pdf-prev').disabled = state.page <= 1;
    $('#pdf-next').disabled = state.page >= state.pdf.numPages;
    $('#pdf-thumbnails').querySelectorAll('button').forEach(button => button.setAttribute('aria-current', String(Number(button.dataset.page) === state.page)));
  };
  const renderPage = async pageNumber => {
    state.page = clampPage(pageNumber);
    const token = ++state.renderToken;
    updateControls();
    const page = await state.pdf.getPage(state.page);
    const baseViewport = page.getViewport({ scale: 1 });
    const availableWidth = Math.max(240, $('#pdf-stage').clientWidth - 36);
    const fitScale = Math.min(1.35, availableWidth / baseViewport.width);
    const viewport = page.getViewport({ scale: fitScale * state.zoom });
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.ceil(viewport.width * dpr);
    canvas.height = Math.ceil(viewport.height * dpr);
    canvas.style.width = `${Math.ceil(viewport.width)}px`;
    canvas.style.height = `${Math.ceil(viewport.height)}px`;
    if (token !== state.renderToken) return;
    await page.render({ canvasContext: ctx, viewport, transform: dpr === 1 ? null : [dpr, 0, 0, dpr, 0, 0] }).promise;
    if (token !== state.renderToken) return;
    if (state.query && state.pageMatches.includes(state.page)) {
      const content = await page.getTextContent();
      const queryText = state.query.toLocaleLowerCase();
      ctx.save();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = 'rgba(255, 213, 77, .48)';
      for (const item of content.items) {
        if (!item.str?.toLocaleLowerCase().includes(queryText)) continue;
        const [x, y] = viewport.convertToViewportPoint(item.transform[4], item.transform[5]);
        ctx.fillRect(x, y - item.height * viewport.scale, item.width * viewport.scale, item.height * viewport.scale);
      }
      ctx.restore();
    }
    $('#pdf-loading').hidden = true;
  };
  const findMatches = async search => {
    state.query = search.trim();
    state.pageMatches = [];
    state.activeMatch = -1;
    if (!state.query) { $('#pdf-search-status').textContent = ''; renderPage(state.page); return; }
    const needle = state.query.toLocaleLowerCase();
    for (let number = 1; number <= state.pdf.numPages; number += 1) {
      const page = await state.pdf.getPage(number);
      const text = await page.getTextContent();
      if (text.items.some(item => item.str?.toLocaleLowerCase().includes(needle))) state.pageMatches.push(number);
    }
    if (!state.pageMatches.length) {
      $('#pdf-search-status').textContent = 'Nenalezeno';
      renderPage(state.page);
      return;
    }
    state.activeMatch = 0;
    $('#pdf-search-status').textContent = `Strana ${state.pageMatches[0]} z ${state.pageMatches.length}`;
    renderPage(state.pageMatches[0]);
  };
  const showMatch = direction => {
    if (!state.pageMatches.length) return;
    state.activeMatch = (state.activeMatch + direction + state.pageMatches.length) % state.pageMatches.length;
    const page = state.pageMatches[state.activeMatch];
    $('#pdf-search-status').textContent = `Strana ${page} · ${state.activeMatch + 1}/${state.pageMatches.length}`;
    renderPage(page);
  };
  let searchTimer;
  $('#pdf-prev').addEventListener('click', () => renderPage(state.page - 1));
  $('#pdf-next').addEventListener('click', () => renderPage(state.page + 1));
  $('#pdf-page').addEventListener('change', event => renderPage(event.target.value));
  $('#pdf-zoom-out').addEventListener('click', () => { state.zoom = Math.max(.5, state.zoom - .15); renderPage(state.page); });
  $('#pdf-zoom-in').addEventListener('click', () => { state.zoom = Math.min(2.5, state.zoom + .15); renderPage(state.page); });
  $('#pdf-search-input').addEventListener('keydown', event => {
    if (event.key === 'Enter') {
      event.preventDefault();
      if (state.pageMatches.length) showMatch(event.shiftKey ? -1 : 1);
      else findMatches(event.currentTarget.value);
    }
  });
  $('#pdf-search-input').addEventListener('input', event => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => findMatches(event.target.value), 300);
  });
  $('#pdf-search-input').addEventListener('change', event => findMatches(event.target.value));
  $('#pdf-search-input').addEventListener('search', event => findMatches(event.target.value));
  $('#pdf-thumbnails-toggle').addEventListener('click', event => {
    const open = $('#pdf-thumbnails').hidden;
    $('#pdf-thumbnails').hidden = !open;
    event.currentTarget.setAttribute('aria-expanded', String(open));
    viewer.classList.toggle('pdf-thumbnails-hidden', !open);
    renderPage(state.page);
  });
  $('#pdf-fullscreen').addEventListener('click', async () => {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await viewer.requestFullscreen?.();
    renderPage(state.page);
  });
  document.addEventListener('fullscreenchange', () => renderPage(state.page));
  const renderThumb = async button => {
    const pageNumber = Number(button.dataset.page);
    const page = await state.pdf.getPage(pageNumber);
    const viewport = page.getViewport({ scale: 104 / page.getViewport({ scale: 1 }).width });
    const thumbCanvas = button.querySelector('canvas');
    const thumbCtx = thumbCanvas.getContext('2d', { alpha: false });
    thumbCanvas.width = Math.ceil(viewport.width);
    thumbCanvas.height = Math.ceil(viewport.height);
    await page.render({ canvasContext: thumbCtx, viewport }).promise;
    button.dataset.rendered = 'true';
  };
  loadPdfJs().then(pdfjsLib => {
    pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.worker.min.mjs';
    return pdfjsLib.getDocument(file).promise;
  }).then(pdf => {
    state.pdf = pdf;
    $('#pdf-thumbnails').innerHTML = Array.from({ length: pdf.numPages }, (_, index) => `<button type="button" class="pdf-thumbnail" data-page="${index + 1}" aria-label="Přejít na stranu ${index + 1}" aria-current="false"><canvas></canvas><span>${index + 1}</span></button>`).join('');
    $('#pdf-thumbnails').addEventListener('click', event => {
      const button = event.target.closest('.pdf-thumbnail');
      if (button) renderPage(button.dataset.page);
    });
    const thumbs = [...$('#pdf-thumbnails').querySelectorAll('.pdf-thumbnail')];
    state.thumbObserver = new IntersectionObserver(entries => entries.forEach(entry => {
      if (entry.isIntersecting && entry.target.dataset.rendered !== 'true') renderThumb(entry.target);
    }), { root: $('#pdf-thumbnails'), rootMargin: '120px' });
    thumbs.forEach(button => state.thumbObserver.observe(button));
    updateControls();
    return renderPage(1);
  }).catch(error => {
    $('#pdf-loading').hidden = false;
    $('#pdf-loading').textContent = `PDF se nepodařilo vykreslit: ${error.message}`;
    $('#pdf-loading').classList.add('pdf-error');
  });
  let resizeFrame;
  window.addEventListener('resize', () => { cancelAnimationFrame(resizeFrame); resizeFrame = requestAnimationFrame(() => state.pdf && renderPage(state.page)); });
}
async function main() {
  const editions = await load('data/editions.json');
  const edition = editions.find(item => item.id === editionId);
  if (!edition) throw new Error('Vydání nebylo nalezeno.');
  const content = await load(edition.contentUrl);
  const parent = [...(content.appendices || []), ...(content.attachments || [])].find(attachment => attachment.id === attachmentKey || String(attachment.originalLabel || attachment.number || '') === attachmentKey || (attachment.files || []).some(file => String(file.originalLabel) === attachmentKey));
  if (!parent) throw new Error('Příloha nebyla v tomto vydání nalezena.');
  const filePart = (parent.files || []).find(file => String(file.originalLabel) === attachmentKey);
  const item = filePart ? { ...parent, ...filePart, parentOriginalLabel: parent.originalLabel, parentTitle: parent.title } : parent;
  const file = item.sourceFile || '';
  const fileName = item.fileName || file.split('/').pop() || '';
  const isXml = /\.(?:xml|xsd|wsdl)$/i.test(fileName);
  const isPdf = (item.mimeType || item.fileType || '').toLowerCase().includes('pdf') || /\.pdf$/i.test(fileName);
  const title = item.title || `Příloha ${item.originalLabel || item.number || ''}`;
  const number = item.originalLabel || item.number || '';
  $('#appendix-back').href = `index.html?edition=${encodeURIComponent(editionId)}#${encodeURIComponent(parent.id)}`;
  $('#appendix-meta').textContent = `Věstník MV č. ${edition.bulletinNumber}/${edition.year} · Příloha ${number}`;
  $('#appendix-title').textContent = title;
  $('#appendix-description').textContent = item.description || '';
  $('#appendix-description').hidden = !item.description;
  const typeLabels = { 'technické-xml-schéma': 'Technické XML schéma', 'textová-příloha': 'Textová příloha', 'datový-model-a-metadata': 'Datový model a metadata' };
  const extension = fileName.split('.').pop()?.toUpperCase();
  $('#appendix-type').textContent = `${typeLabels[item.type] || item.type || 'Příloha'}${extension ? ` · ${extension}` : ''}`;
  $('#appendix-actions').innerHTML = file ? `<a class="toolbar-download" href="${esc(file)}" download="${esc(fileName)}">Stáhnout originální soubor ↓</a>` : '<span class="appendix-empty">Originální soubor není pro tuto přílohu připojen.</span>';
  if (isPdf && file) {
    renderPdfShell(file, title);
  } else if (isXml && file) {
    const response = await fetch(file);
    if (!response.ok) throw new Error('Zdrojový XML soubor se nepodařilo načíst.');
    const xml = await response.text();
    $('#appendix-switch').hidden = false;
    $('#appendix-switch').innerHTML = '<button type="button" data-mode="tree" aria-pressed="true">Struktura</button><button type="button" data-mode="source" aria-pressed="false">Zdrojový kód</button>';
    const show = mode => {
      $('#appendix-switch').querySelectorAll('button').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.mode === mode)));
      $('#appendix-content').innerHTML = mode === 'tree' ? xmlTree(xml) : `<div class="technical-source-wrap"><button class="copy-source" type="button">Kopírovat XML</button><pre class="technical-source"><code>${highlightXml(xml)}</code></pre></div>`;
      $('#appendix-content .copy-source')?.addEventListener('click', async event => {
        await navigator.clipboard.writeText(xml);
        event.currentTarget.textContent = 'Zkopírováno';
      });
    };
    $('#appendix-switch').addEventListener('click', event => { const mode = event.target.closest('button')?.dataset.mode; if (mode) show(mode); });
    show('tree');
  } else {
    $('#appendix-content').innerHTML = `<details class="appendix-imported-text"><summary>Textový pohled přílohy</summary>${renderText(item)}</details>`;
  }
}
main().catch(error => { $('#appendix-title').textContent = 'Přílohu se nepodařilo otevřít'; $('#appendix-content').innerHTML = `<p class="appendix-empty">${esc(error.message)}</p>`; });
