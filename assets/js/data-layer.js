(function (global) {
  const files = {
    editions: 'data/editions.json',
    groups: 'data/requirement-groups.json',
    methods: 'data/methodology/items.json',
    scenarios: 'data/testing/scenarios.json',
    steps: 'data/testing/steps.json',
    scenarioLinks: 'data/testing/scenario-target-links.json',
    stepLinks: 'data/testing/step-target-links.json',
    legacyScenarioLinks: 'data/testing/scenario-requirement-links.json',
    legacyStepLinks: 'data/testing/step-requirement-links.json',
    metadata: 'data/metadata/catalog.json',
    history: 'data/history/element-relations.json'
  };
  let cache;
  const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
  const safeUrl = value => {
    if (!value) return '';
    try { return ['http:', 'https:'].includes(new URL(value, location.origin).protocol) ? escapeHtml(value) : ''; }
    catch { return ''; }
  };
  const fetchJson = async path => {
    const response = await fetch(path);
    if (!response.ok) throw new Error(`Soubor ${path} se nepodařilo načíst.`);
    return response.json();
  };
  function load() {
    if (!cache) cache = Promise.all(Object.entries(files).map(async ([key, path]) => [key, await fetchJson(path)])).then(entries => {
      const data = Object.fromEntries(entries);
      data.scenarioLinks.links = [...(data.scenarioLinks.links || []), ...(data.legacyScenarioLinks.links || [])];
      data.stepLinks.links = [...(data.stepLinks.links || []), ...(data.legacyStepLinks.links || [])];
      return data;
    });
    return cache;
  }
  function requirementNodes(content) {
    const output = [];
    const visit = chapters => (chapters || []).forEach(chapter => {
      (chapter.requirements || []).forEach(requirement => output.push({ ...requirement, chapterId: chapter.id, chapterTitle: chapter.title }));
      visit(chapter.children);
    });
    visit(content?.chapters);
    return output;
  }
  function allNodes(content) {
    const output = [];
    const visit = (chapters, parent) => (chapters || []).forEach((chapter, index) => {
      output.push({ ...chapter, editionId: chapter.editionId || content?.editionId, targetType: chapter.targetType || (parent ? 'chapter-section' : 'chapter'), originalLabel: chapter.originalLabel || chapter.number || '', order: chapter.order ?? index + 1, parentId: chapter.parentId || parent?.id || null });
      (chapter.requirements || []).forEach((requirement, requirementIndex) => output.push({ ...requirement, editionId: requirement.editionId || content?.editionId, targetType: 'requirement', originalLabel: requirement.originalLabel || requirement.number || '', order: requirement.order ?? requirementIndex + 1, parentId: chapter.id, chapterId: chapter.id, chapterTitle: chapter.title }));
      visit(chapter.children, chapter);
    });
    visit(content?.chapters, null);
    const walkElements = (elements, parent, inheritedType) => (elements || []).forEach((element, index) => {
      const targetType = element.targetType || element.type || inheritedType;
      output.push({ ...element, editionId: element.editionId || content?.editionId, targetType, originalLabel: element.originalLabel || element.number || '', order: element.order ?? index + 1, parentId: element.parentId || parent?.id || null });
      walkElements(element.children, element, element.childTargetType || targetType);
    });
    walkElements(content?.elements, null);
    (content?.attachments || content?.appendices || []).forEach((attachment, index) => {
      output.push({ ...attachment, editionId: attachment.editionId || content?.editionId, targetType: 'appendix', originalLabel: attachment.originalLabel || attachment.number || '', order: attachment.order ?? index + 1, parentId: null });
      walkElements(attachment.elements || attachment.children, attachment, 'appendix-section');
    });
    return output;
  }
  const targetTypes = ['requirement', 'requirement-group', 'chapter', 'chapter-section', 'definition', 'appendix', 'appendix-section', 'appendix-table', 'appendix-schema', 'technical-element', 'informative-text'];
  const targetIdentity = (editionId, targetType, targetId) => ({ editionId, targetType, targetId });
  const targetKey = identity => `${identity.editionId}\u001f${identity.targetType}\u001f${identity.targetId}`;
  async function targetIndex(data) {
    const index = new Map();
    for (const edition of data.editions || []) {
      const content = await contentForEdition(data, edition.id);
      for (const node of allNodes(content)) index.set(targetKey(targetIdentity(edition.id, node.targetType, node.id)), node);
      for (const group of data.groups?.groups || []) if (group.editionId === edition.id) index.set(targetKey(targetIdentity(edition.id, 'requirement-group', group.id)), group);
    }
    return index;
  }
  function publishedMethods(data, editionId, targetType, targetId) {
    return (data.methods?.items || []).filter(item => item.publicationStatus === 'publikovano' && (item.targets || []).some(target => target.editionId === editionId && target.targetType === targetType && target.targetId === targetId));
  }
  function groupsForRequirement(data, editionId, requirementId) {
    return (data.groups?.groups || []).filter(group => group.editionId === editionId && group.status === 'publikovano' && (group.requirementIds || []).includes(requirementId));
  }
  function scenariosForRequirement(data, editionId, requirementId) {
    const scenarioIds = new Set((data.scenarioLinks?.links || []).filter(link => link.editionId === editionId && (link.targetType || 'requirement') === 'requirement' && (link.targetId || link.requirementId) === requirementId).map(link => link.scenarioId));
    return (data.scenarios?.scenarios || []).filter(scenario => scenarioIds.has(scenario.id) && scenario.status === 'publikovano').map(scenario => {
      const stepIds = new Set((data.stepLinks?.links || []).filter(link => link.editionId === editionId && (link.targetType || 'requirement') === 'requirement' && (link.targetId || link.requirementId) === requirementId).map(link => link.stepId));
      const matchingSteps = (data.steps?.steps || []).filter(step => step.scenarioId === scenario.id && stepIds.has(step.id)).sort((a, b) => a.order - b.order);
      return { scenario, matchingSteps };
    });
  }
  function scenarioRequirements(data, scenarioId) {
    return (data.scenarioLinks?.links || []).filter(link => link.scenarioId === scenarioId);
  }
  function stepRequirements(data, stepId) {
    return (data.stepLinks?.links || []).filter(link => link.stepId === stepId);
  }
  async function contentForEdition(data, editionId) {
    const edition = (data.editions || []).find(item => item.id === editionId);
    if (!edition?.contentUrl) return null;
    return fetchJson(edition.contentUrl);
  }
  function targetRecord(content, targetType, targetId) {
    return allNodes(content).find(node => node.targetType === targetType && node.id === targetId) || null;
  }
  function renderMarkdown(value) {
    const inline = source => escapeHtml(source)
      .replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) => `<a href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${label}</a>`)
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
  global.NSESSSData = { load, requirementNodes, allNodes, targetTypes, targetIdentity, targetKey, targetIndex, publishedMethods, groupsForRequirement, scenariosForRequirement, scenarioRequirements, stepRequirements, contentForEdition, targetRecord, renderMarkdown, escapeHtml, safeUrl };
})(window);
