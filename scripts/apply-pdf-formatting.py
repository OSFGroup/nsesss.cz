#!/usr/bin/env python3
"""Map PDFKit font traits onto existing, source-ordered NSESSS text fields.
Input runs are produced by extract-pdf-runs.swift. Unmatched text is left intact
and reported; this tool never edits text content.
"""
import json, re, sys
from pathlib import Path

content_path = Path(sys.argv[1])
runs_path = Path(sys.argv[2])
data = json.loads(content_path.read_text(encoding='utf-8'))
source = json.loads(runs_path.read_text(encoding='utf-8'))
edition_match = re.fullmatch(r'vestnik-(\d+)-(\d{4})', data.get('editionId', ''))
if not edition_match:
    raise SystemExit(f"Unsupported edition id: {data.get('editionId')!r}")
bulletin, year = edition_match.groups()
first_page = 7
page_range = data.get('sourceReference', {}).get('standardPages', '')
page_match = re.match(r'\s*(\d+)', page_range)
if page_match:
    first_page = int(page_match.group(1))

# Build a normalized source string with corresponding font flags per character.
chars, styles = [], []
header = re.compile(rf'VMV čá\.\s*{bulletin}/{year} \(část II\)\s*Strana \d+|Číslo Požadavek')
for page in source['pages'][first_page - 1:]:
    page_text = ''.join(run['text'] for run in page['runs'])
    page_styles = [run for run in page['runs'] for _ in run['text']]
    skipped = [False] * len(page_text)
    for match in header.finditer(page_text):
        skipped[match.start():match.end()] = [True] * (match.end() - match.start())
    for index, char in enumerate(page_text):
        if skipped[index]:
            continue
        style = page_styles[index]
        if char.isspace():
            next_char = page_text[index + 1] if index + 1 < len(page_text) else ''
            current_token = ''.join(chars).rsplit(' ', 1)[-1] if chars else ''
            if chars and chars[-1] == '„' and next_char == '–':
                continue
            if current_token.startswith(('https://', 'http://')) and current_token.endswith('-') and next_char:
                continue
            if chars and chars[-1] == ' ':
                continue
            chars.append(' '); styles.append((bool(style['bold']), bool(style['italic'])))
        else:
            chars.append(char); styles.append((bool(style['bold']), bool(style['italic'])))
raw_source_text = ''.join(chars)
left_trim = len(raw_source_text) - len(raw_source_text.lstrip())
right_trim = len(raw_source_text) - len(raw_source_text.rstrip())
source_text = raw_source_text.strip()
styles = styles[left_trim:len(styles) - right_trim if right_trim else len(styles)]

def norm(value):
    return re.sub(r'\s+', ' ', value).strip()

def normalize_pdf_soft_wraps(value):
    """Remove extraction-only blank lines inside a continued sentence/list.

    PDF text extraction may represent a wrapped line as a blank paragraph.
    Keep genuine paragraph and list-group gaps, but collapse a blank line when
    the previous line ends in a connector and the next line continues with a
    lower-case word or a)–z) list item. The original wording remains intact.
    """
    value = re.sub(r'(?<=„)\n(?=–)', '', value)
    connector = re.compile(r'(?:\bnebo|\ba|\bi|\bže|\bpodle|\bsprávě|\bna|\bve|\bv|\bz|\bdo|\bpro|\bkterá|\bkteré|\bkterý)\s*[,;:]?$', re.IGNORECASE)
    def collapse(match):
        before = value[:match.start()].rsplit('\n', 1)[-1].strip()
        after = value[match.end():].split('\n', 1)[0].strip()
        if re.match(r'^[a-z]\)', after, re.IGNORECASE) and connector.search(before):
            return '\n'
        if after and after[0].islower() and not re.search(r'[.!?:;]$', before):
            return '\n'
        return match.group(0)
    return re.sub(r'\n{2,}', collapse, value)

def keep_supplementary_sentence_punctuation(runs):
    """Keep a terminal period with the italic supplementary-comment run.

    PDFKit occasionally assigns a sentence-final period a separate regular
    font run. The period is part of the italic sentence and must stay inside
    its visual note block in the reader.
    """
    result = []
    index = 0
    while index < len(runs):
        run = dict(runs[index])
        if run.get('italic') and index + 1 < len(runs) and runs[index + 1].get('text') in {'.', '!', '?'}:
            run['text'] += runs[index + 1]['text']
            result.append(run)
            index += 2
            continue
        result.append(run)
        index += 1
    return result

def infer_text_layout(value):
    """Classify preserved blank lines without changing the authentic text.

    A single newline remains an ordinary source line break. A blank line is a
    paragraph boundary unless both surrounding lines begin with list markers,
    in which case it marks a deliberate group boundary within that list.
    Offsets point to the first character after the line break sequence.
    """
    breaks = []
    marker = re.compile(r'^(?:[a-z]\)|\d+[.)])\s+', re.IGNORECASE)
    for match in re.finditer(r'\n{2,}', value):
        before = value[:match.start()].rsplit('\n', 1)[-1].strip()
        after = value[match.end():].split('\n', 1)[0].strip()
        kind = 'list-group' if marker.match(before) and marker.match(after) else 'paragraph'
        breaks.append({'offset': match.end(), 'kind': kind})
    return {'breaks': breaks} if breaks else None

def requirement_number(value):
    match = re.fullmatch(r'\s*(\d+(?:\.\d+)+)\s*', str(value or ''))
    return match.group(1) if match else None

def next_requirement_number(value):
    number = requirement_number(value)
    if not number:
        return None
    parts = number.split('.')
    parts[-1] = str(int(parts[-1]) + 1)
    return '.'.join(parts)

def split_embedded_requirement(node, existing_labels, edition_prefix):
    """Split an accidentally embedded, immediately following requirement.

    Only a full requirement number at the start of a source line is eligible,
    and only when it is the next sibling number and does not already exist.
    This avoids treating numbered cross-references, lists, and table contents
    as requirement boundaries while recovering short or cancelled entries.
    """
    current = requirement_number(node.get('originalLabel') or node.get('number'))
    expected = next_requirement_number(current)
    if not expected or expected in existing_labels:
        return None
    text = node.get('text') or ''
    boundary = re.search(r'(?m)^\s*(' + re.escape(expected) + r')(?:[ \t]+([^\n]*))?', text)
    if not boundary:
        return None

    prefix = text[:boundary.start()].rstrip('\n ')
    suffix = (boundary.group(2) or '') + text[boundary.end():]
    suffix = suffix.strip('\n')
    if not prefix or not suffix.strip():
        return None
    node['text'] = prefix
    node['textRuns'] = [{'text': prefix, 'bold': False, 'italic': False}]
    order = int(expected.split('.')[-1])
    new_node = {
        'id': edition_prefix + '-requirement-' + expected.replace('.', '-'),
        'targetType': 'requirement',
        'originalLabel': expected,
        'title': expected,
        'order': order,
        'text': suffix,
        'textRuns': [{'text': suffix, 'bold': False, 'italic': False}],
        'titleStyle': {'bold': False, 'italic': False},
    }
    if re.fullmatch(r'(?i)požadavek\s+zrušen\.?', suffix.strip()):
        new_node['status'] = 'zrušen'
    return new_node

def normalize_requirement_boundaries(items, edition_prefix):
    """Recover omitted sibling requirement nodes before font mapping."""
    split_count = 0
    index = 0
    while index < len(items):
        node = items[index]
        if node.get('targetType') == 'requirement':
            labels = {requirement_number(item.get('originalLabel') or item.get('number')) for item in items}
            labels.discard(None)
            inserted = split_embedded_requirement(node, labels, edition_prefix)
            if inserted:
                items.insert(index + 1, inserted)
                split_count += 1
                index += 1
                continue
        if isinstance(node.get('children'), list):
            split_count += normalize_requirement_boundaries(node['children'], edition_prefix)
        index += 1
    return split_count

def walk(items):
    for item in items or []:
        if item.get('text'):
            yield item
        yield from walk(item.get('children'))
def map_runs(value, start_at=0):
    target = norm(value)
    if not target:
        return [], start_at, True
    pos = source_text.find(target, start_at)
    if pos < 0:
        pos = source_text.find(target)
    if pos < 0:
        return [{'text': value, 'bold': False, 'italic': False}], start_at, False
    # Transfer PDF formatting to normalized text characters, then back to the
    # exact original text including whitespace and paragraph breaks.
    normalized_styles = styles[pos:pos + len(target)]
    runs = []
    target_index = 0
    previous_was_whitespace = False
    for char in value:
        if char.isspace() and previous_was_whitespace:
            style = runs[-1]['bold'], runs[-1]['italic']
        else:
            style = normalized_styles[target_index] if target_index < len(normalized_styles) else (False, False)
            target_index += 1
        previous_was_whitespace = char.isspace()
        bold, italic = style
        if runs and runs[-1]['bold'] == bold and runs[-1]['italic'] == italic:
            runs[-1]['text'] += char
        else:
            runs.append({'text': char, 'bold': bold, 'italic': italic})
    return runs, pos + len(target), True

split_count = normalize_requirement_boundaries(data.get('chapters', []), f'nse-{bulletin}-{year}')
matched = 0
unmatched = []
cursor = 0
for node in walk(data.get('chapters')):
    node['text'] = normalize_pdf_soft_wraps(node['text'])
    layout = infer_text_layout(node['text'])
    # Keep page boundaries recorded from the PDF layout pass. They are
    # independent of blank-line paragraph and list-group boundaries.
    existing_page_breaks = [item for item in node.get('textLayout', {}).get('breaks', []) if item.get('kind') == 'page-break']
    if layout:
        layout['breaks'] = existing_page_breaks + layout['breaks']
        node['textLayout'] = layout
    elif existing_page_breaks:
        node['textLayout'] = {'breaks': existing_page_breaks}
    else:
        node.pop('textLayout', None)
    if node.get('sourceRole') == 'unčíslovaný kurzivní vysvětlující řádek tabulky':
        # This source row is known to be explanatory italics, not normative text.
        runs, ok = node.get('textRuns', []), True
    else:
        runs, cursor, ok = map_runs(node['text'], cursor)
        runs = keep_supplementary_sentence_punctuation(runs)
    node['textRuns'] = runs
    if ok:
        matched += 1
    else:
        unmatched.append(node.get('originalLabel', node.get('id')))
    title_runs, _, title_ok = map_runs(node.get('title', ''), 0)
    if title_ok and title_runs:
        node['titleStyle'] = {'bold': any(r['bold'] for r in title_runs), 'italic': any(r['italic'] for r in title_runs)}

content_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'Obnoveno samostatných hranic požadavků: {split_count}')
print(f'Formátování namapováno u {matched} textů; bez přesné shody: {len(unmatched)} {unmatched}')
