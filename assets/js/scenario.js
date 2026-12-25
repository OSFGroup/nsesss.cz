const scenarioRoot = document.querySelector('#scenario-detail');
const escScenario = NSESSSData.escapeHtml;
const queryId = new URLSearchParams(location.search).get('id');
const dateScenario = value => value ? new Date(`${value}T12:00:00`).toLocaleDateString('cs-CZ') : '';

function linkedRequirement(data, link) {
  const edition = data.editions.find(item => item.id === link.editionId);
  return NSESSSData.contentForEdition(data, link.editionId).then(content => {
    const targetType = link.targetType || 'requirement';
    const targetId = link.targetId || link.requirementId;
    const target = NSESSSData.targetRecord(content, targetType, targetId);
    const label = target ? `${target.originalLabel || target.number || ''}${target.originalLabel || target.number ? ' · ' : ''}${target.title || target.name || target.text || target.id}` : `${targetType} ${targetId} (cíl nenalezen)`;
    const anchor = target ? `index.html?edition=${encodeURIComponent(link.editionId)}#${encodeURIComponent(target.id)}` : `index.html?edition=${encodeURIComponent(link.editionId)}`;
    return `<li><a href="${anchor}">${escScenario(edition?.title || link.editionId)} · ${escScenario(label)} ↗</a><small>přímá vazba: ${escScenario(targetType)}</small></li>`;
  });
}
async function renderScenario() {
  try {
    const data = await NSESSSData.load();
    const scenario = data.scenarios.scenarios.find(item => item.id === queryId && item.status === 'publikovano');
    if (!scenario) {
      scenarioRoot.innerHTML = '<div class="empty-layer">Tento testovací scénář není dostupný nebo není publikovaný.</div>';
      return;
    }
    const steps = data.steps.steps.filter(step => step.scenarioId === scenario.id).sort((a, b) => a.order - b.order);
    const scenarioRequirements = await Promise.all(NSESSSData.scenarioRequirements(data, scenario.id).map(linkedRequirement.bind(null, data)));
    const stepSections = await Promise.all(steps.map(async step => {
      const links = NSESSSData.stepRequirements(data, step.id);
      const requirements = await Promise.all(links.map(link => linkedRequirement(data, link)));
      return `<article class="scenario-step detail-step"><div class="step-number">Krok ${step.order}</div><h3>${escScenario(step.title)}</h3><p>${escScenario(step.action)}</p><div class="step-expected"><strong>Očekávaný výsledek</strong><p>${escScenario(step.expectedResult)}</p></div>${step.notes ? `<p class="step-note">${escScenario(step.notes)}</p>` : ''}<div class="step-targets"><strong>Přímo ověřované prvky NSESSS</strong>${requirements.length ? `<ul>${requirements.join('')}</ul>` : '<p class="empty-layer">Krok nemá přímou vazbu na prvek NSESSS.</p>'}</div></article>`;
    }));
    scenarioRoot.innerHTML = `<div class="detail-eyebrow">${escScenario(scenario.label)} · Testovací scénář</div><h2>${escScenario(scenario.title)}</h2>${scenario.purpose ? `<p class="detail-lead">${escScenario(scenario.purpose)}</p>` : ''}${scenario.description ? `<p>${escScenario(scenario.description)}</p>` : ''}<dl class="detail-meta">${scenario.category ? `<div><dt>Kategorie</dt><dd>${escScenario(scenario.category)}</dd></div>` : ''}${scenario.area ? `<div><dt>Oblast</dt><dd>${escScenario(scenario.area)}</dd></div>` : ''}${scenario.version ? `<div><dt>Verze scénáře</dt><dd>${escScenario(scenario.version)}</dd></div>` : ''}${scenario.author ? `<div><dt>Garant</dt><dd>${escScenario(scenario.author)}</dd></div>` : ''}${scenario.updatedAt ? `<div><dt>Aktualizováno</dt><dd>${dateScenario(scenario.updatedAt)}</dd></div>` : ''}</dl>${scenario.preconditions ? `<section class="detail-section"><h3>Předpoklady</h3>${NSESSSData.renderMarkdown(scenario.preconditions)}</section>` : ''}${scenario.inputs ? `<section class="detail-section"><h3>Vstupy a testovací data</h3>${NSESSSData.renderMarkdown(scenario.inputs)}</section>` : ''}${scenario.expectedResult ? `<section class="detail-section"><h3>Očekávaný výsledek scénáře</h3>${NSESSSData.renderMarkdown(scenario.expectedResult)}</section>` : ''}<section class="detail-section"><h3>Ověřované požadavky</h3>${scenarioRequirements.length ? `<ul class="target-list">${scenarioRequirements.join('')}</ul>` : '<p class="empty-layer">Scénář zatím nemá přiřazené požadavky.</p>'}</section><section class="detail-section"><h3>Testovací kroky <span class="count-inline">${steps.length}</span></h3>${steps.length ? stepSections.join('') : '<p class="empty-layer">Scénář zatím neobsahuje kroky.</p>'}</section>`;
  } catch (error) {
    scenarioRoot.innerHTML = `<div class="empty-layer">Data scénáře se nepodařilo načíst. ${escScenario(error.message)}</div>`;
  }
}
renderScenario();
