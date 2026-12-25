#!/usr/bin/env python3
"""Import text/runs for 101/2010. Review the generated content against the PDF."""
import argparse
import json
import re
import unicodedata
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pages", type=Path)
parser.add_argument("runs", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
pages = json.loads(args.pages.read_text())["pages"]
run_pages = json.loads(args.runs.read_text())["pages"]
if len(pages) != 98 or "101/2010" not in pages[0]["text"]:
    raise SystemExit("Očekáván originál 101/2010 o 98 stranách")

# Section inventory checked against the 2010 table of contents.
section_counts = {2: 2, 3: 4, 4: 5, 5: 3, 6: 7, 7: 2, 8: 4, 9: 3, 10: 14, 11: 1, 12: 1}
expected_sections = {f"{n}.{j}" for n, count in section_counts.items() for j in range(1, count + 1)}
prefix = "nse-101-2010"
roots, heads, requirements = [], {}, []
current, lines = None, []
warnings = []
header = re.compile(r"^VMV čá\. 101/2010 Strana \d+\s*")
def clean_lines(text):
    return [header.sub("", line).strip() for line in text.splitlines() if not header.match(line)]
def join_lines(values):
    result = ""
    for line in values:
        line = line.strip()
        if not line:
            if result and not result.endswith("\n\n"): result += "\n\n"
        elif not result: result = line
        elif re.match(r"^(?:[a-z]\)|•|–)\s*", line): result = result.rstrip() + "\n" + line
        elif result.endswith("\n"): result += line
        else: result += " " + line
    return result.strip()
def flush():
    global lines
    if current is not None:
        text = join_lines(lines)
        if text: current["text"] = text
    lines = []
def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", value).encode("ascii","ignore").decode().lower()).strip("-")
def figure(page, caption):
    return dict(src=f"assets/img/vestnik-101-2010/figure-{page}.png", caption=caption, page=55 if page == 56 else page)

# Glossary headings were checked against pages 4–14 of this edition.
# Matching the complete line avoids interpreting italic translations as new terms.
terms = json.loads((Path(__file__).parent / "2010-glossary-headings.json").read_text())
definitions = []
definition = None
def_lines = []
for page in pages[3:14]:
    for value in clean_lines(page["text"]):
        if value in ("1 ZÁKLADNÍ POJMY", "1", "ZÁKLADNÍ POJMY", "Obrázek č. 1 – schéma spisového plánu"):
            continue
        if len(definitions) < len(terms) and value == terms[len(definitions)]:
            if definition: definition["text"] = join_lines(def_lines)
            definition = dict(id=f"{prefix}-definition-{slug(value)}", targetType="definition",
                              title=value, order=len(definitions)+1, sourcePage=page["page"])
            definitions.append(definition); def_lines = []
        elif definition: def_lines.append(value)
if definition: definition["text"] = join_lines(def_lines)
if len(definitions) != len(terms):
    raise ValueError(f"Nenalezený pojem: {terms[len(definitions)]}")
root = dict(id=f"{prefix}-chapter-01", targetType="chapter", originalLabel="1",
            title="ZÁKLADNÍ POJMY", order=1, sourcePage=4, children=definitions)
roots.append(root); heads["1"] = root
root["sourceFigures"] = [figure(11, "Obrázek č. 1 – schéma spisového plánu")]

# The D flag sits in a separate left-hand column, sometimes beside a continuation line.
recommended = set()
last_label = None
for page in pages[17:]:
    for line in clean_lines(page["text"]):
        match = re.match(r"^(\d{1,2}\.\d{1,2}\.\d{1,3})(?:\s|$)", line)
        if match: last_label = match[1]
        if re.match(r"^D(?:\s|$)", line) and last_label: recommended.add(last_label)
current = None
seen_req = set()
matrix = False
for page in pages[14:]:
    n = page["page"]
    for raw in clean_lines(page["text"]):
        line = re.sub(r"^(\d+)\.\s+(\d+)\s+", r"\1.\2 ", raw)
        if n == 16 and line.startswith("Matice příkladů rolí"): matrix = True
        if matrix:
            if line == "Legenda k matici":
                matrix = False
                lines.append(line)
            continue
        if line.startswith("Obrázek č.") and re.match(r"Obrázek č\. \d+\s*[–-]", line):
            continue
        heading = re.match(r"^(\d{1,2}(?:\.\d{1,2})?)\s+(.+)$", line)
        if heading:
            label, title = heading.groups()
            chapter = "." not in label
            is_heading = (chapter and 2 <= int(label) <= 12 and title.isupper()) or (
                not chapter and label in expected_sections and label not in heads
                and title[0].isupper() and len(title) < 110)
            if is_heading and label not in heads:
                flush()
                if chapter:
                    node = dict(id=f"{prefix}-chapter-{int(label):02}", targetType="chapter",
                                originalLabel=label, title=title, order=int(label), sourcePage=n, children=[])
                    roots.append(node)
                else:
                    parent = heads.get(label.split(".")[0])
                    if not parent: raise ValueError(f"Chybí rodič {label} na straně {n}")
                    node = dict(id=f"{prefix}-section-{label.replace('.', '-')}", targetType="chapter-section",
                                originalLabel=label, title=title, order=int(label.split(".")[1]), sourcePage=n, children=[])
                    parent["children"].append(node)
                heads[label] = node; current = node
                continue
        match = re.match(r"^(\d{1,2}\.\d{1,2}\.\d{1,3})(?:\s+(.*))?$", line)
        if match:
            label, rest = match.groups()
            parent = heads.get(label.rsplit(".", 1)[0])
            if parent and label not in seen_req:
                # A line starting with a reference is not necessarily a new requirement.
                previous = [r for r in requirements if r["originalLabel"].rsplit(".", 1)[0] == label.rsplit(".", 1)[0]]
                expected = len(previous) + 1
                if int(label.rsplit(".", 1)[1]) == expected:
                    flush()
                    current = dict(id=f"{prefix}-requirement-{label.replace('.', '-')}", targetType="requirement",
                                   originalLabel=label, title=label, order=expected, sourcePage=n)
                    if label in recommended: current["recommendationMark"] = "D"
                    parent["children"].append(current); requirements.append(current); seen_req.add(label)
                    if rest == "D": current["recommendationMark"] = "D"
                    elif rest: lines.append(rest)
                    continue
        if current is None: continue
        if line == "Číslo Požadavek": continue
        if re.match(r"^D(?:\s|$)", line) and current.get("targetType") == "requirement":
            line = re.sub(r"^D(?:\s+|$)", "", line)
            if not line: continue
        lines.append(line)
flush()
if len(roots) != 12: warnings.append(f"Identifikováno {len(roots)} kapitol místo 12.")
missing = sorted(expected_sections - heads.keys())
if missing: warnings.append("Nenalezené podkapitoly: " + ", ".join(missing))
for key, images in {
    "2.1": [(15, "Obrázek č. 2 – model vztahů mezi entitami")],
    "2.2": [(16, "Matice příkladů rolí v rámci ERMS"), (17, "Matice příkladů rolí v rámci ERMS – pokračování")],
    "3": [(18, "Obrázek č. 3 – příjem a zatřídění dokumentů")],
    "7": [(54, "Obrázek č. 4 – názvy věcných skupin"), (55, "Obrázek č. 5 – jednoznačné identifikátory"), (56, "Obrázek č. 6 – spisové znaky")],
    "10.6": [(83, "Obrázek č. 7 – vztah CMS a ERMS")],
}.items():
    if key in heads: heads[key]["sourceFigures"] = [figure(n, cap) for n, cap in images]

# Attach font runs only when the normalized text matches the PDF text layer.
source, styles, starts = [], [], []
for page in run_pages:
    starts.append(len(source))
    raw = "".join(r["text"] for r in page["runs"])
    flags = [(r["bold"], r["italic"]) for r in page["runs"] for _ in r["text"]]
    for ch, flag in zip(raw, flags):
        if ch.isspace():
            if not source or source[-1] == " ": continue
            ch = " "
        source.append(ch); styles.append(flag)
    if source and source[-1] != " ": source.append(" "); styles.append((False,False))
source = "".join(source)
def apply(node):
    value = node.get("text", "")
    if value:
        normalized = re.sub(r"\s+", " ", value).strip()
        pos = source.find(normalized, starts[max(0,node.get("sourcePage",4)-1)])
        if pos >= 0:
            runs, offset, previous_space = [], 0, False
            for ch in value:
                if ch.isspace() and previous_space:
                    flag = styles[max(pos, pos+offset-1)]
                else:
                    flag = styles[min(len(styles)-1,pos+offset)]; offset += 1
                previous_space = ch.isspace()
                if runs and (runs[-1]["bold"],runs[-1]["italic"]) == flag: runs[-1]["text"] += ch
                else: runs.append(dict(text=ch,bold=flag[0],italic=flag[1]))
            node["textRuns"] = runs
        else: node["formatReviewRequired"] = True
    for child in node.get("children",[]): apply(child)
for node in roots: apply(node)
notice_text = re.sub(r"\s+", " ", pages[0]["text"])
start = notice_text.index("Ministerstvo vnitra zveřejňuje")
notice_text = notice_text[start:]
paragraphs = [x.strip() for x in re.split(
    r"(?=Národní standard stanoví|Národní standard nabývá|Č\. j\. |Ředitel odboru)", notice_text) if x.strip()]
attachments = json.loads((Path(__file__).parent / "2010-attachments.json").read_text())
data = dict(editionId="vestnik-101-2010", contentStatus="čeká-na-vizuální-kontrolu",
    sourceReference=dict(document="2010-101_VMV.pdf", sourceFile="pdf/source/vestnik-101-2010/2010-101_VMV.pdf",
                         pages=98, standardPages="4–98"),
    publicationNotice=dict(issueLabel="VMV částka 101/2010", sourcePage=1,
      title="Oznámení Ministerstva vnitra, kterým se zveřejňuje národní standard pro elektronické systémy spisové služby",
      paragraphs=paragraphs),
    chapters=roots, attachments=attachments, elements=[],
    importCounts=dict(chapters=len(roots), sections=len(heads)-len(roots), requirements=len(requirements),
                      numberedRequirements=len(requirements), unnumberedRequirements=0,
                      recommendedRequirements=sum(r.get("recommendationMark")=="D" for r in requirements), appendices=len(attachments)),
    importWarnings=warnings)
args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
print(data["importCounts"], warnings)
