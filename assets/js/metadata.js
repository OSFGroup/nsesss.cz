const metadataRoot = document.querySelector('#metadata-detail');
const metadataEsc = NSESSSData.escapeHtml;
const metadataId = new URLSearchParams(location.search).get('id');
async function renderMetadataRecord() {
  try {
    const data = await NSESSSData.load();
    const item = (data.metadata?.metadata || []).find(entry => entry.id === metadataId);
    if (!item) {
      metadataRoot.innerHTML = '<p class="empty-layer">Tato položka katalogu není dostupná. Katalog metadat přílohy 8 bude doplněn po strukturovaném importu ověřených tabulek.</p>';
      return;
    }
    const references = await Promise.all((item.targets || []).map(async target => {
      const content = await NSESSSData.contentForEdition(data, target.editionId);
      const node = NSESSSData.targetRecord(content, target.targetType, target.targetId);
      return `<li><a href="index.html?edition=${encodeURIComponent(target.editionId)}#${encodeURIComponent(target.targetId)}">${metadataEsc(node?.originalLabel || node?.number || target.targetType)} · ${metadataEsc(node?.title || node?.name || node?.text || node?.id || target.targetId)} ↗</a></li>`;
    }));
    metadataRoot.innerHTML = `<div class="detail-eyebrow">Katalog metadat · ${metadataEsc(item.editionId)}</div><h2>${metadataEsc(item.name)}</h2><dl class="detail-meta">${item.entity ? `<div><dt>Entita</dt><dd>${metadataEsc(item.entity)}</dd></div>` : ''}${item.creationMoment ? `<div><dt>Okamžik vzniku</dt><dd>${metadataEsc(item.creationMoment)}</dd></div>` : ''}${item.description ? `<div><dt>Popis</dt><dd>${metadataEsc(item.description)}</dd></div>` : ''}</dl><section class="detail-section"><h3>Přímo související ustanovení NSESSS</h3>${references.length ? `<ul class="target-list">${references.join('')}</ul>` : '<p class="empty-layer">K této položce nejsou zatím evidovány ověřené přímé vazby.</p>'}</section>`;
  } catch (error) {
    metadataRoot.innerHTML = `<p class="empty-layer">Katalog metadat se nepodařilo načíst. ${metadataEsc(error.message)}</p>`;
  }
}
renderMetadataRecord();
