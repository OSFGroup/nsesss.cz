const DATA_URL = 'data/editions.json';
const $ = selector => document.querySelector(selector);
let editions = [];
let currentEdition;
let currentContent;
let knowledge;
const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const safeHref = value => {
  if (!value) return '';
  try {
    const parsed = new URL(value, location.origin);
    return ['http:', 'https:'].includes(parsed.protocol) ? esc(value) : '';
  } catch { return ''; }
};
const dateLabel = value => value ? new Date(`${value}T12:00:00`).toLocaleDateString('cs-CZ') : 'Čeká na ověření';

async function json(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Soubor ${url} není dostupný`);
  return response.json();
}
function versionLabel(item) { return `${item.bulletinNumber}/${item.year}`; }
function setUrl(item, anchor = '') {
  const url = new URL(location.href);
  url.searchParams.set('edition', item.id);
  url.hash = anchor ? encodeURIComponent(anchor) : '';
  history.replaceState(null, '', url);
}
function renderEditionBar() {
  $('#edition-bar').innerHTML = editions.map(item => `<button type="button" class="edition-tab ${item.id === currentEdition.id ? 'active' : ''}" role="tab" aria-selected="${item.id === currentEdition.id}" data-edition="${esc(item.id)}"><span>${item.bulletinNumber}/${item.year}</span>${item.verificationStatus !== 'ověřeno' ? '<i aria-label="Čeká na ověření"></i>' : ''}</button>`).join('');
  $('#edition-bar').querySelectorAll('[data-edition]').forEach(button => button.addEventListener('click', () => selectEdition(button.dataset.edition)));
}
function renderEditionMetadata(item) {
  $('#edition-heading').textContent = item.title;
  $('#legal-status').textContent = item.status === 'aktualni' ? 'Aktuální' : item.status === 'pozbylo-platnosti' ? 'Pozbylo platnosti' : 'Čeká na ověření';
  $('#legal-status').className = `legal-status ${item.status === 'aktualni' ? 'current' : item.status === 'pozbylo-platnosti' ? 'expired' : 'pending'}`;
  $('#valid-from').textContent = dateLabel(item.validFrom);
  $('#valid-to').textContent = item.validTo ? dateLabel(item.validTo) : item.validFrom ? 'Dosud' : 'Čeká na ověření';
  $('#source-status').textContent = item.verificationStatus === 'ověřeno' ? 'Ověřeno' : 'Neověřeno';
  const official = safeHref(item.officialUrl);
  const localPdf = safeHref(item.localPdfUrl);
  $('#source-links').innerHTML = `${official ? `<a href="${official}" target="_blank" rel="noopener">Oficiální zveřejnění Ministerstva vnitra ↗</a>` : '<span>Oficiální odkaz čeká na doplnění</span>'}${localPdf ? `<a href="${localPdf}" target="_blank" rel="noopener">Originální PDF na portálu ↗</a>` : '<span>Lokální PDF čeká na import</span>'}`;
  $('#footer-edition').textContent = `NSESSS · Věstník MV č. ${versionLabel(item)}`;
  $('#toolbar-actions').innerHTML = `<span class="edition-state">${item.verificationStatus === 'ověřeno' ? 'Metadata ověřena' : 'Metadata čekají na ověření'}</span>`;
}
function chapterNodes(chapters = []) {
  const nodes = [];
  for (const chapter of chapters) {
    nodes.push({ ...chapter, kind: 'chapter' });
    for (const requirement of chapter.requirements || []) nodes.push({ ...requirement, kind: 'requirement', parent: chapter.title });
    nodes.push(...chapterNodes(chapter.children || []));
  }
  return nodes;
}
function renderOutline(chapters = [], depth = 0) {
  return chapters.map(chapter => `<details class="outline-group" ${depth === 0 ? 'open' : ''}><summary>${esc(chapter.number || chapter.originalLabel || '')} ${esc(chapter.title || chapter.name)}</summary><a class="outline-link chapter" data-outline="${esc(chapter.id)}" href="#${encodeURIComponent(chapter.id)}"><span>${esc(chapter.number || '')}</span>${esc(chapter.title || 'Otevřít kapitolu')}</a>${(chapter.requirements || []).map(req => `<a class="outline-link requirement" data-outline="${esc(req.id)}" href="#${encodeURIComponent(req.id)}"><span>${esc(req.number || req.originalLabel || '')}</span>${esc(req.title || req.text?.slice(0, 76) || 'Požadavek')}</a>`).join('')}${renderOutline(chapter.children || [], depth + 1)}</details>`).join('');
}
function elementLabel(node) {
  const labels = { chapter: 'Kapitola', 'chapter-section': 'Podkapitola', requirement: 'Požadavek', definition: 'Definice', appendix: 'Příloha', 'appendix-section': 'Část přílohy', 'appendix-table': 'Tabulka', 'appendix-schema': 'Schéma', 'technical-element': 'Technický prvek', 'informative-text': 'Informace' };
  return labels[node.targetType] || 'Část dokumentu';
}
function normalizedElements(elements = []) {
  const flatten = (list, parentId = null, result = []) => list.forEach(item => {
    result.push({ ...item, parentId: item.parentId ?? parentId });
    flatten(item.children || [], item.id, result);
  });
  const all = [];
  flatten(elements, null, all);
  if (!all.some(item => item.parentId)) return elements;
  const byParent = new Map();
  const knownIds = new Set(all.map(item => item.id));
  all.forEach(item => { const siblings = byParent.get(item.parentId) || []; siblings.push(item); byParent.set(item.parentId, siblings); });
  const build = parentId => (byParent.get(parentId) || []).map(item => ({ ...item, children: build(item.id) }));
  return all.filter(item => !item.parentId || !knownIds.has(item.parentId)).map(item => ({ ...item, children: build(item.id) }));
}
function renderGenericOutline(elements = [], depth = 0) {
  return elements.map(item => {
    const type = item.targetType || item.type;
    const label = elementLabel({ ...item, targetType: type });
    const number = item.originalLabel || item.number || '';
    const title = item.title || item.name || item.text?.slice(0, 74) || label;
    const link = `<a class="outline-link ${type === 'requirement' ? 'requirement' : ''} ${type === 'appendix' ? 'appendix-link' : ''}" data-outline="${esc(item.id)}" href="#${encodeURIComponent(item.id)}"><span>${esc(number || '↳')}</span>${esc(title)}</a>`;
    const children = renderGenericOutline(item.children || [], depth + 1);
    return children ? `<details class="outline-group ${type === 'appendix' ? 'outline-appendix' : ''}" ${depth === 0 ? 'open' : ''}><summary>${esc(number)} ${esc(title)}</summary>${link}${children}</details>` : link;
  }).join('');
}
function renderMarkdown(value) {
  const inline = source => esc(source)
    .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) => `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${label}</a>`)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*]+)\*/g, '<em>$1</em>');
  return String(value || '').trim().split(/\n\s*\n/).filter(Boolean).map(block => {
    const heading = block.match(/^(#{1,3})\s+(.+)$/);
    if (heading) return `<h${heading[1].length + 2}>${inline(heading[2])}</h${heading[1].length + 2}>`;
    const lines = block.split('\n');
    if (lines.every(line => /^\s*[-*]\s+/.test(line))) return `<ul>${lines.map(line => `<li>${inline(line.replace(/^\s*[-*]\s+/, ''))}</li>`).join('')}</ul>`;
    return `<p>${lines.map(inline).join('<br>')}</p>`;
  }).join('');
}
function renderMethods(editionId, targetType, targetId) {
  const entries = NSESSSData.publishedMethods(knowledge, editionId, targetType, targetId);
  if (!entries.length) return '';
  return `<section class="methodology"><div class="layer-label"><span>Přímo navázaná metodika</span></div>${entries.map(entry => `<article class="method-record"><div class="method-type">${esc(entry.type)}${entry.author ? ` · ${esc(entry.author)}` : ''}</div><h4>${esc(entry.title)}</h4><div class="method-body">${renderMarkdown(entry.body?.value || '')}</div>${entry.updatedAt ? `<div class="method-meta">Aktualizováno ${dateLabel(entry.updatedAt)}${entry.validTo ? ` · Platí do ${dateLabel(entry.validTo)}` : ''}</div>` : ''}${(entry.references || []).length ? `<ul class="method-references">${entry.references.map(reference => `<li>${safeHref(reference.url) ? `<a href="${safeHref(reference.url)}" target="_blank" rel="noopener noreferrer">${esc(reference.title || reference.citation || reference.url)} ↗</a>` : esc(reference.title || reference.citation || 'Zdroj')}</li>`).join('')}</ul>` : ''}</article>`).join('')}</section>`;
}
function renderMetadataLinks(editionId, targetType, targetId) {
  const entries = (knowledge.metadata?.metadata || []).filter(item => (item.targets || []).some(target => target.editionId === editionId && target.targetType === targetType && target.targetId === targetId));
  if (!entries.length) return '';
  return `<section class="metadata-links"><div class="layer-label"><span>Související metadata</span></div><ul>${entries.map(item => `<li><a href="metadata.html?id=${encodeURIComponent(item.id)}">${esc(item.name)}</a>${item.entity ? ` · ${esc(item.entity)}` : ''}${item.creationMoment ? ` <small>(${esc(item.creationMoment)})</small>` : ''}</li>`).join('')}</ul></section>`;
}
function renderHistory(editionId, targetType, targetId) {
  const identity = item => item.editionId === editionId && item.targetType === targetType && item.targetId === targetId;
  const relations = (knowledge.history?.relations || []).flatMap(relation => {
    const from = relation.from || [];
    const to = relation.to || [];
    if (from.some(identity)) return to.length ? to.map(target => ({ relation, target })) : [{ relation, target: null }];
    if (to.some(identity)) return from.length ? from.map(target => ({ relation, target })) : [{ relation, target: null }];
    return [];
  });
  if (!relations.length) return '';
  return `<section class="metadata-links"><div class="layer-label"><span>Historické vztahy vydání</span></div><ul>${relations.map(({ relation, target }) => `<li>${target ? `<a href="index.html?edition=${encodeURIComponent(target.editionId)}#${encodeURIComponent(target.targetId)}">${esc(target.targetType)} · ${esc(target.targetId)} ↗</a>` : (relation.changeType === 'removed' ? 'Zrušený prvek' : 'Nově zavedený prvek')} <small>(${esc(relation.changeType)})</small></li>`).join('')}</ul></section>`;
}
function renderRequirementGroups(editionId, requirementId) {
  const groups = NSESSSData.groupsForRequirement(knowledge, editionId, requirementId);
  return groups.length ? `<div class="group-tags"><span>Skupiny:</span>${groups.map(group => `<a href="requirement-group.html?id=${encodeURIComponent(group.id)}">${esc(group.title || group.name)} ↗</a>`).join('')}</div>` : '';
}
function renderTargetTesting(editionId, targetType, targetId) {
  const links = (knowledge.scenarioLinks?.links || []).filter(link => link.editionId === editionId && (link.targetType || 'requirement') === targetType && (link.targetId || link.requirementId) === targetId);
  const ids = new Set(links.map(link => link.scenarioId));
  const scenarios = (knowledge.scenarios?.scenarios || []).filter(scenario => ids.has(scenario.id) && scenario.status === 'publikovano');
  return `<details class="test-scenarios"><summary>Testovací scénáře <span>${scenarios.length}</span></summary>${scenarios.length ? scenarios.map(scenario => {
    const steps = (knowledge.steps?.steps || []).filter(step => step.scenarioId === scenario.id).filter(step => (knowledge.stepLinks?.links || []).some(link => link.stepId === step.id && link.editionId === editionId && (link.targetType || 'requirement') === targetType && (link.targetId || link.requirementId) === targetId)).sort((a,b) => a.order-b.order);
    return `<article class="scenario-card"><div class="scenario-card-head"><span class="scenario-label">${esc(scenario.label)}</span><a href="scenario.html?id=${encodeURIComponent(scenario.id)}">Detail scénáře ↗</a></div><h4>${esc(scenario.title)}</h4>${scenario.description ? `<p>${esc(scenario.description)}</p>` : ''}<div class="scenario-steps">${steps.length ? steps.map(step => `<div class="scenario-step"><span>Krok ${step.order}</span><strong>${esc(step.title)}</strong><p>${esc(step.action)}</p></div>`).join('') : '<p class="muted">Scénář je přiřazen k prvku, ale žádný jednotlivý krok na něj není přímo navázán.</p>'}</div></article>`;
  }).join('') : '<p class="empty-layer">K tomuto prvku zatím není přiřazen publikovaný testovací scénář.</p>'}</details>`;
}
function renderTargetDecorations(editionId, targetType, targetId, includeTests = false) {
  return `${renderMethods(editionId, targetType, targetId)}${renderMetadataLinks(editionId, targetType, targetId)}${renderHistory(editionId, targetType, targetId)}${includeTests ? renderTargetTesting(editionId, targetType, targetId) : ''}`;
}
function renderRequirementTesting(editionId, requirementId) { return renderTargetTesting(editionId, 'requirement', requirementId); }
function renderNode(node) {
  const id = esc(node.id);
  if (node.kind === 'requirement') return `<article class="requirement" id="${id}"><div class="requirement-label">Požadavek ${esc(node.number || '')}<a class="anchor-link" href="#${encodeURIComponent(node.id)}" aria-label="Přímý odkaz na požadavek">¶</a></div><p>${esc(node.text)}</p>${renderRequirementGroups(currentEdition.id, node.id)}${renderMethods(currentEdition.id, 'requirement', node.id)}${renderMetadata(currentEdition.id, 'requirement', node.id)}${renderHistory(currentEdition.id, 'requirement', node.id)}${renderRequirementTesting(currentEdition.id, node.id)}</article>`;
  const headingLevel = Math.min(4, Math.max(2, Number(node.level || 2)));
  const targetType = node.targetType || 'chapter';
  return `<section class="standard-section" id="${id}"><h${headingLevel}>${esc(node.number ? `${node.number} ` : '')}${esc(node.title)}</h${headingLevel}>${node.text ? `<p>${esc(node.text)}</p>` : ''}${renderTargetDecorations(currentEdition.id, targetType, node.id)}</section>`;
}
function renderTechnicalText(value) { return value ? `<pre class="technical-source"><code>${esc(value)}</code></pre>` : ''; }
function renderGenericElement(node, depth = 1) {
  const type = node.targetType || node.type || 'informative-text';
  const number = node.originalLabel || node.number || '';
  const title = node.title || node.name || elementLabel({ targetType: type });
  const text = node.text || node.body || node.description || '';
  const extra = renderTargetDecorations(currentEdition.id, type, node.id, true);
  const children = (node.children || []).map(child => renderGenericElement({ ...child, targetType: child.targetType || child.type || 'chapter-section' }, depth + 1)).join('');
  const rows = Array.isArray(node.rows) && node.rows.length
    ? `<div class="table-scroll"><table><thead><tr><th scope="col">Číslo</th><th scope="col">Název</th><th scope="col">Poznámka</th></tr></thead><tbody>${node.rows.map(row => `<tr><th scope="row"><a href="#${encodeURIComponent(row.appendixId || '')}">${esc(row.number)}</a></th><td><a href="#${encodeURIComponent(row.appendixId || '')}">${esc(row.title)}</a></td><td>${esc(row.note)}</td></tr>`).join('')}</tbody></table></div>`
    : '';
  if (type === 'requirement') return `<article class="requirement" id="${esc(node.id)}"><div class="requirement-label">Požadavek ${esc(number)}<a class="anchor-link" href="#${encodeURIComponent(node.id)}" aria-label="Přímý odkaz na požadavek">¶</a></div>${text ? `<p>${esc(text)}</p>` : ''}${extra}${children}</article>`;
  if (type === 'appendix') return `<article class="appendix" id="${esc(node.id)}"><span class="requirement-label">Příloha ${esc(number)}</span><h3>${esc(title)}</h3>${text ? `<p>${esc(text)}</p>` : ''}${renderTechnicalText(node.sourceText || node.code)}${extra}${children}</article>`;
  if (type === 'appendix-table' && Array.isArray(node.rows) && node.rows.length) {
    const columns = node.columns || Object.keys(node.rows[0]);
    return `<section class="standard-section appendix-table-block" id="${esc(node.id)}"><div class="eyebrow">${esc(elementLabel(node))} ${esc(number)}</div><h${Math.min(depth + 1, 5)}>${esc(title)}</h${Math.min(depth + 1, 5)}><div class="table-scroll"><table><thead><tr>${columns.map(column => `<th scope="col">${esc(typeof column === 'object' ? column.title || column.name : column)}</th>`).join('')}</tr></thead><tbody>${node.rows.map(row => `<tr>${columns.map(column => { const key = typeof column === 'object' ? column.id || column.name : column; return `<td>${esc(row[key] ?? '')}</td>`; }).join('')}</tr>`).join('')}</tbody></table></div>${extra}${children}</section>`;
  }
  const technical = ['appendix-schema', 'technical-element'].includes(type);
  return `<section class="standard-section ${technical ? 'technical-section' : ''}" id="${esc(node.id)}"><div class="eyebrow">${esc(elementLabel(node))}${number ? ` · ${esc(number)}` : ''}</div><h${Math.min(depth + 1, 5)}>${esc(title)}</h${Math.min(depth + 1, 5)}>${text ? `<p>${esc(text)}</p>` : ''}${rows}${renderTechnicalText(node.sourceText || node.code)}${extra}${children}</section>`;
}
function renderAppendixItem(item) {
  const content = item.description || item.text || '';
  const children = (item.elements || item.children || []).map(child => renderGenericElement({ ...child, targetType: child.targetType || child.type || 'appendix-section' }, 2)).join('');
  const review = item.contentStatus === 'čeká-na-vizuální-kontrolu' ? `<p class="review-note"><strong>Čeká na vizuální kontrolu.</strong> ${esc(item.reviewRequired || 'Textová vrstva PDF nebyla dosud ověřena proti stránkovému obrazu.')}</p>` : '';
  return `<article class="appendix" id="${esc(item.id)}"><span class="requirement-label">Příloha ${esc(item.originalLabel || item.number || '')}</span><h3>${esc(item.title || item.name || '')}</h3>${content ? `<p>${esc(content)}</p>` : ''}${review}${renderTechnicalText(item.sourceText || item.code)}${item.sourceFile && safeHref(item.sourceFile) ? `<a href="${safeHref(item.sourceFile)}" target="_blank" rel="noopener">Otevřít originální PDF přílohy ↗</a>` : ''}${renderTargetDecorations(currentEdition.id, 'appendix', item.id, true)}${children}</article>`;
}
function renderAttachments(items = []) {
  if (!items.length) return '';
  return `<section class="appendix-list" id="prilohy"><h2>Přílohy</h2>${items.map(renderAppendixItem).join('')}</section>`;
}
function allSearchNodes(content) {
  const nodes = chapterNodes(content?.chapters || []);
  const visit = elements => (elements || []).forEach(item => {
    const type = item.targetType || item.type || 'informative-text';
    nodes.push({ ...item, kind: type === 'requirement' ? 'requirement' : type, targetType: type });
    visit(item.children);
  });
  visit(content?.elements || []);
  (content?.appendices || content?.attachments || []).forEach(item => {
    nodes.push({ ...item, kind: 'appendix', targetType: 'appendix' });
    visit(item.elements || item.children);
  });
  return nodes;
}
function searchExcerpt(node, term) {
  const text = String(node.text || node.description || node.sourceText || node.title || node.name || '').replace(/\s+/g, ' ').trim();
  const index = text.toLocaleLowerCase('cs').indexOf(term);
  if (text.length <= 190) return text;
  const start = index < 0 ? 0 : Math.max(0, index - 70);
  return `${start ? '…' : ''}${text.slice(start, start + 180)}${start + 180 < text.length ? '…' : ''}`;
}
function renderDocument(content) {
  currentContent = content;
  const nodes = chapterNodes(content.chapters || []);
  const elements = normalizedElements(content.elements || []);
  const appendices = content.appendices || content.attachments || [];
  const outline = $('#outline');
  if (!nodes.length && !elements.length && !appendices.length) outline.innerHTML = '<p class="sidebar-empty">Struktura kapitol, požadavků a příloh čeká na ověřený import z originálního PDF.</p>';
  else {
    const appendixOutline = appendices.map(item => ({ ...item, targetType: 'appendix', children: item.elements || item.children || [] }));
    outline.innerHTML = `${renderOutline(content.chapters || [])}${renderGenericOutline(elements)}${appendices.length ? `<details class="outline-group outline-appendices" open><summary>Přílohy (${appendices.length})</summary>${renderGenericOutline(appendixOutline)}</details>` : ''}`;
    outline.querySelectorAll('a[href^="#"]').forEach(link => link.addEventListener('click', event => { event.preventDefault(); const id = decodeURIComponent(link.hash.slice(1)); document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' }); history.replaceState(null, '', `?edition=${currentEdition.id}#${encodeURIComponent(id)}`); }));
  }
  if (!nodes.length && !elements.length && !appendices.length) {
    $('#doc-content').innerHTML = `<div class="document-intro"><div class="eyebrow muted">Normativní vrstva · Věstník ${versionLabel(currentEdition)}</div><h2>${esc(currentEdition.title)}</h2><p class="empty-notice">Textová část standardu a přílohy čekají na import.</p><p>Obsah bude zpřístupněn po zpracování a ověření originálního PDF. V tomto vydání zatím není vložen žádný normativní ani demonstrační text.</p><div class="source-note"><strong>Právní platnost:</strong> čeká na ověření z oficiálního zdroje.<br><strong>Oficiální odkaz:</strong> čeká na doplnění.</div></div>`;
    return;
  }
  const importNotice = content.contentStatus === 'čeká-na-vizuální-kontrolu' ? '<p class="review-note"><strong>Automatický přepis čeká na vizuální kontrolu.</strong> Text vychází z textové vrstvy dodaných PDF. Původní znění a sazbu ověřte v originálu; problematické tabulky jsou označeny v kontrolním protokolu.</p>' : (content.contentStatus === 'ceká-na-import' ? '<p class="empty-notice">Obsah čeká na import.</p>' : '');
  $('#doc-content').innerHTML = `<div class="document-intro"><div class="eyebrow muted">Normativní vrstva · Věstník ${versionLabel(currentEdition)}</div><h2>${esc(currentEdition.title)}</h2>${importNotice}</div>${nodes.map(renderNode).join('')}${elements.map(item => renderGenericElement(item)).join('')}${renderAttachments(appendices)}`;
  observeActiveNode();
  if (location.hash) setTimeout(() => document.getElementById(decodeURIComponent(location.hash.slice(1)))?.scrollIntoView(), 30);
}
let observer;
function observeActiveNode() {
  observer?.disconnect();
  if (!('IntersectionObserver' in window)) return;
  observer = new IntersectionObserver(entries => {
    const active = entries.filter(entry => entry.isIntersecting).sort((a,b) => a.boundingClientRect.top-b.boundingClientRect.top)[0];
    if (!active) return;
    $('#outline').querySelectorAll('.active').forEach(item => item.classList.remove('active'));
    const link = $('#outline').querySelector(`[data-outline="${CSS.escape(active.target.id)}"]`);
    link?.classList.add('active');
  }, { rootMargin: '-15% 0px -70% 0px' });
  $('#doc-content').querySelectorAll('.standard-section,.requirement,.appendix').forEach(node => observer.observe(node));
}
function runSearch(query) {
  const panel = $('#search-results');
  const term = query.trim().toLocaleLowerCase('cs');
  if (!term) { panel.hidden = true; panel.innerHTML = ''; return; }
  const nodes = allSearchNodes(currentContent);
  const results = nodes.filter(node => `${node.title || ''} ${node.name || ''} ${node.number || ''} ${node.originalLabel || ''} ${node.text || ''} ${node.description || ''} ${node.sourceText || ''}`.toLocaleLowerCase('cs').includes(term));
  panel.hidden = false;
  panel.innerHTML = `<div class="results-heading">${results.length ? `${results.length} výsledků v tomto vydání` : 'Bez výsledků'} <button id="close-results" type="button">Zavřít</button></div>${results.map(node => `<a class="search-result" href="#${encodeURIComponent(node.id)}"><span>${node.kind === 'requirement' ? `Požadavek ${esc(node.originalLabel || node.number || '')}` : `${esc(elementLabel(node))} ${esc(node.originalLabel || node.number || '')}`} · ${esc(node.parent || node.title || node.name || '')}</span><strong>${esc(searchExcerpt(node, term))}</strong></a>`).join('')}`;
  $('#close-results')?.addEventListener('click', () => { panel.hidden = true; $('#search').value = ''; });
  panel.querySelectorAll('.search-result').forEach(link => link.addEventListener('click', event => { event.preventDefault(); const target = document.getElementById(decodeURIComponent(link.hash.slice(1))); target?.scrollIntoView({ behavior: 'smooth' }); setUrl(currentEdition, target?.id || ''); panel.hidden = true; }));
}
async function selectEdition(id) {
  const selected = editions.find(item => item.id === id);
  if (!selected) return;
  currentEdition = selected;
  setUrl(selected);
  renderEditionBar();
  renderEditionMetadata(selected);
  $('#search').value = '';
  $('#search-results').hidden = true;
  $('#doc-content').innerHTML = '<div class="loading">Načítám obsah vydání…</div>';
  try {
    const content = await json(selected.contentUrl);
    renderDocument(content);
  } catch (error) {
    console.error('NSESSS: načtení obsahu vydání selhalo', error);
    $('#outline').innerHTML = '<p class="sidebar-empty">Obsahové soubory čekají na import.</p>';
    $('#doc-content').innerHTML = `<div class="document-intro"><h2>Obsah není dostupný</h2><p>Obsah vydání ${esc(selected.title)} se nepodařilo načíst. ${esc(error.message)}</p></div>`;
  }
}
function setupControls() {
  $('#search').addEventListener('input', event => runSearch(event.target.value));
  $('#search-focus')?.addEventListener('click', () => $('#search').focus());
  const menuToggle = $('#menu-toggle');
  const nav = $('#main-nav');
  const closeMenu = () => {
    nav?.classList.remove('open');
    menuToggle?.setAttribute('aria-expanded', 'false');
  };
  menuToggle?.addEventListener('click', () => {
    const opening = menuToggle.getAttribute('aria-expanded') !== 'true';
    menuToggle.setAttribute('aria-expanded', String(opening));
    nav?.classList.toggle('open', opening);
  });
  nav?.querySelectorAll('a').forEach(link => link.addEventListener('click', closeMenu));
  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeMenu(); });
  $('#outline-toggle').addEventListener('click', event => {
    const collapsed = event.currentTarget.getAttribute('aria-expanded') === 'true';
    event.currentTarget.setAttribute('aria-expanded', String(!collapsed));
    event.currentTarget.textContent = collapsed ? 'Rozbalit vše' : 'Sbalit vše';
    $('#outline').hidden = collapsed;
  });
  if (window.matchMedia('(max-width: 620px)').matches) {
    $('#outline').hidden = true;
    $('#outline-toggle').setAttribute('aria-expanded', 'false');
    $('#outline-toggle').textContent = 'Zobrazit osnovu';
  }
  document.addEventListener('keydown', event => { if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') { event.preventDefault(); $('#search').focus(); } });
}
async function init() {
  setupControls();
  try {
    editions = await json(DATA_URL);
    const shouldFocusSearch = location.hash === '#search';
    const requestedAnchor = location.hash && location.hash !== '#search' ? decodeURIComponent(location.hash.slice(1)) : '';
    const id = new URLSearchParams(location.search).get('edition') || 'vestnik-85-2024';
    const selected = editions.find(item => item.id === id) || editions[0];
    knowledge = await NSESSSData.load();
    await selectEdition(selected.id);
    if (shouldFocusSearch) $('#search').focus();
    if (requestedAnchor) {
      setUrl(selected, requestedAnchor);
      document.getElementById(requestedAnchor)?.scrollIntoView();
    }
  } catch {
    $('#edition-bar').innerHTML = '<span class="loading">Seznam vydání není dostupný.</span>';
    $('#doc-content').innerHTML = '<div class="document-intro"><h2>Data se nepodařilo načíst</h2><p>Zkontrolujte dostupnost statických datových souborů.</p></div>';
  }
}
init();
