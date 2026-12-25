const groupRoot = document.querySelector('#group-detail');
const escGroup = NSESSSData.escapeHtml;
const groupId = new URLSearchParams(location.search).get('id');

function groupMethodMarkup(data, group) {
  const records = NSESSSData.publishedMethods(data, group.editionId, 'requirement-group', group.id);
  if (!records.length) return '<section class="detail-section"><h3>Metodika</h3><p class="empty-layer">Ke skupině zatím není přiřazen publikovaný metodický materiál.</p></section>';
  return `<section class="detail-section"><h3>Metodika přímo přiřazená skupině</h3>${records.map(item => `<article class="method-record"><div class="method-type">${escGroup(item.type)}${item.author ? ` · ${escGroup(item.author)}` : ''}</div><h4>${escGroup(item.title)}</h4><div class="method-body">${NSESSSData.renderMarkdown(item.body?.value || '')}</div>${item.updatedAt ? `<div class="method-meta">Aktualizováno ${escGroup(item.updatedAt)}</div>` : ''}${(item.references || []).length ? `<ul class="method-references">${item.references.map(ref => `<li>${NSESSSData.safeUrl(ref.url) ? `<a href="${NSESSSData.safeUrl(ref.url)}" target="_blank" rel="noopener noreferrer">${escGroup(ref.title || ref.citation || ref.url)} ↗</a>` : escGroup(ref.title || ref.citation || 'Zdroj')}</li>`).join('')}</ul>` : ''}</article>`).join('')}</section>`;
}
async function renderGroup() {
  try {
    const data = await NSESSSData.load();
    const group = data.groups.groups.find(item => item.id === groupId && item.status === 'publikovano');
    if (!group) {
      groupRoot.innerHTML = '<div class="empty-layer">Tato skupina neexistuje nebo není publikovaná.</div>';
      return;
    }
    const edition = data.editions.find(item => item.id === group.editionId);
    const requirements = await Promise.all((group.requirementIds || []).map(async requirementId => {
      const content = await NSESSSData.contentForEdition(data, group.editionId);
      const requirement = NSESSSData.targetRecord(content, 'requirement', requirementId);
      if (!requirement) return `<li class="missing-target">Požadavek ${escGroup(requirementId)} — cíl nenalezen</li>`;
      return `<li><a href="index.html?edition=${encodeURIComponent(group.editionId)}#${encodeURIComponent(requirement.id)}"><span>${escGroup(requirement.number || 'Požadavek')}</span>${escGroup(requirement.title || requirement.text || requirement.id)} ↗</a><small>${escGroup(requirement.chapterTitle || '')}</small></li>`;
    }));
    groupRoot.innerHTML = `<div class="detail-eyebrow">Redakční skupina · ${escGroup(edition?.title || group.editionId)}</div><h2>${escGroup(group.title || group.name)}</h2>${group.description ? NSESSSData.renderMarkdown(group.description) : ''}<dl class="detail-meta">${group.author ? `<div><dt>Garant</dt><dd>${escGroup(group.author)}</dd></div>` : ''}${group.updatedAt ? `<div><dt>Aktualizováno</dt><dd>${escGroup(group.updatedAt)}</dd></div>` : ''}</dl><section class="detail-section"><h3>Požadavky ve skupině <span class="count-inline">${requirements.length}</span></h3>${requirements.length ? `<ul class="group-requirements">${requirements.join('')}</ul>` : '<p class="empty-layer">Skupina zatím nemá přiřazené požadavky.</p>'}</section>${groupMethodMarkup(data, group)}`;
  } catch (error) {
    groupRoot.innerHTML = `<div class="empty-layer">Data skupiny se nepodařilo načíst. ${escGroup(error.message)}</div>`;
  }
}
renderGroup();
