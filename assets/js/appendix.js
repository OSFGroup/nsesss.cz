const appendixRoot = document.querySelector('#appendix-detail');
const appendixEsc = NSESSSData.escapeHtml;
const appendixParams = new URLSearchParams(location.search);

function appendixTargetExtras(data, editionId, node) {
  const methods = NSESSSData.publishedMethods(data, editionId, node.targetType, node.id);
  const metadata = (data.metadata?.metadata || []).filter(item => (item.targets || []).some(target => target.editionId === editionId && target.targetType === node.targetType && target.targetId === node.id));
  const scenarios = (data.scenarios?.scenarios || []).filter(scenario => scenario.status === 'publikovano' && (data.scenarioLinks?.links || []).some(link => link.scenarioId === scenario.id && link.editionId === editionId && (link.targetType || 'requirement') === node.targetType && (link.targetId || link.requirementId) === node.id));
  const history = (data.history?.relations || []).flatMap(relation => {
    const same = target => target.editionId === editionId && target.targetType === node.targetType && target.targetId === node.id;
    if ((relation.from || []).some(same)) return (relation.to || []).map(target => ({ relation, target }));
    if ((relation.to || []).some(same)) return (relation.from || []).map(target => ({ relation, target }));
    return [];
  });
  return `${methods.length ? `<section class="methodology"><div class="layer-label"><span>Metodika přímo navázaná</span></div>${methods.map(item => `<article class="method-record"><h4>${appendixEsc(item.title)}</h4><div class="method-body">${NSESSSData.renderMarkdown(item.body?.value || '')}</div></article>`).join('')}</section>` : ''}${metadata.length ? `<section class="metadata-links"><div class="layer-label"><span>Přímo navázaná metadata</span></div><ul>${metadata.map(item => `<li><a href="metadata.html?id=${encodeURIComponent(item.id)}">${appendixEsc(item.name)}</a></li>`).join('')}</ul></section>` : ''}${scenarios.length ? `<section class="metadata-links"><div class="layer-label"><span>Přímo navázané testovací scénáře</span></div><ul>${scenarios.map(item => `<li><a href="scenario.html?id=${encodeURIComponent(item.id)}">${appendixEsc(item.label)} · ${appendixEsc(item.title)} ↗</a></li>`).join('')}</ul></section>` : ''}${history.length ? `<section class="metadata-links"><div class="layer-label"><span>Historické vztahy vydání</span></div><ul>${history.map(({ relation, target }) => `<li><a href="index.html?edition=${encodeURIComponent(target.editionId)}#${encodeURIComponent(target.targetId)}">${appendixEsc(target.targetType)} · ${appendixEsc(target.targetId)} ↗</a> <small>(${appendixEsc(relation.changeType)})</small></li>`).join('')}</ul></section>` : ''}`;
}
function appendixTree(data, editionId, nodes, parentId, depth = 0) {
  const children = nodes.filter(node => node.parentId === parentId).sort((a, b) => a.order - b.order);
  return children.map(node => `<article class="appendix-element" id="${appendixEsc(node.id)}" style="--tree-depth:${Math.min(depth, 8)}"><div class="detail-eyebrow">${appendixEsc(node.targetType)}${node.originalLabel || node.number ? ` · ${appendixEsc(node.originalLabel || node.number)}` : ''}</div><h3>${appendixEsc(node.title || node.name || node.originalLabel || node.id)}</h3>${node.description ? `<p>${appendixEsc(node.description)}</p>` : ''}${node.informativeText ? `<div class="informative-note">${NSESSSData.renderMarkdown(node.informativeText)}</div>` : ''}${node.sourceText || node.code ? `<pre class="technical-source"><code>${appendixEsc(node.sourceText || node.code)}</code></pre>` : ''}${appendixTargetExtras(data, editionId, node)}${appendixTree(data, editionId, nodes, node.id, depth + 1)}</article>`).join('');
}
async function renderAppendix() {
  try {
    const data = await NSESSSData.load();
    const editionId = appendixParams.get('edition') || data.editions.find(item => item.id === 'vestnik-62-2024')?.id || data.editions[0]?.id;
    const content = await NSESSSData.contentForEdition(data, editionId);
    const appendix = NSESSSData.targetRecord(content, 'appendix', appendixParams.get('id'));
    if (!appendix) {
      appendixRoot.innerHTML = '<p class="empty-layer">Detail přílohy není dostupný. Struktura vydání čeká na ověřený import z originálního PDF.</p>';
      return;
    }
    const edition = data.editions.find(item => item.id === editionId);
    const nodes = NSESSSData.allNodes(content);
    appendixRoot.innerHTML = `<div class="detail-eyebrow">${appendixEsc(edition?.title || editionId)} · Příloha ${appendixEsc(appendix.originalLabel || appendix.number || '')}</div><h2>${appendixEsc(appendix.title || appendix.name || appendix.id)}</h2>${appendix.description ? `<p>${appendixEsc(appendix.description)}</p>` : ''}<dl class="detail-meta"><div><dt>Typ prvku</dt><dd>appendix</dd></div>${appendix.sourceReference ? `<div><dt>Zdrojové označení</dt><dd>${appendixEsc(appendix.sourceReference)}</dd></div>` : ''}</dl>${appendixTargetExtras(data, editionId, appendix)}${appendixTree(data, editionId, nodes, appendix.id)}${appendix.sourceText || appendix.code ? `<section class="detail-section"><h3>Technický obsah</h3><pre class="technical-source"><code>${appendixEsc(appendix.sourceText || appendix.code)}</code></pre></section>` : ''}<p class="empty-layer">Technická definice nebo struktura se zobrazí po ověřeném importu přílohy. Zápis kódu zachovává bílé znaky a lze jej kopírovat.</p>`;
  } catch (error) {
    appendixRoot.innerHTML = `<p class="empty-layer">Data přílohy se nepodařilo načíst. ${appendixEsc(error.message)}</p>`;
  }
}
renderAppendix();
