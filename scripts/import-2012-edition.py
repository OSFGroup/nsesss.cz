#!/usr/bin/env python3
"""Build the 64/2012 reader content from extract-pdf-text.swift JSON."""
import argparse
import json
import re
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pages", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--runs", type=Path, help="PDFKit font runs from extract-pdf-runs.swift")
args = parser.parse_args()
pages = json.loads(args.pages.read_text())["pages"]
chapters = [
    "ZÁKLADNÍ POJMY", "PŘEHLED POŽADAVKŮ NA ERMS",
    "SPISOVÝ PLÁN A ORGANIZACE SPISŮ", "KONTROLA A BEZPEČNOST",
    "UKLÁDÁNÍ A VYŘAZOVÁNÍ DOKUMENTŮ", "PŘÍJEM A EVIDENCE DOKUMENTŮ",
    "ODKAZOVÁNÍ MEZI ENTITAMI", "VYHLEDÁNÍ, VÝBĚR A ZNÁZORNĚNÍ",
    "SPRÁVCOVSKÉ FUNKCE", "ÚČELOVÉ MODULY",
    "DOKUMENTACE ŽIVOTNÍHO CYKLU ERMS", "METADATA"
]
sections = {
 2: ["Model vztahů mezi entitami", "Model kontroly přístupu"],
 3: ["Konfigurace spisového plánu", "Věcné skupiny, spisy a typové spisy", "Díly a součásti", "Udržování spisového plánu"],
 4: ["Přístup", "Transakční protokol", "Záloha a obnova", "Nezbytné dokumenty", "Škodlivý kód"],
 5: ["Skartační režimy", "Posouzení skartačních operací (odborná prohlídka)", "Přenos, export a zničení"],
 6: ["Příjem", "Hromadný import", "Správa e-mailů", "Typy dokumentů", "Skenování a zobrazování", "Datové schránky", "Evidence dokumentů"],
 7: ["Spisové znaky, jednoduché spisové znaky a plně určené spisové znaky", "Jednoznačné identifikátory"],
 8: ["Vyhledání a výběr", "Znázornění: zobrazení dokumentů", "Znázornění: vytištění", "Znázornění (jiné)"],
 9: ["Všeobecná správa", "Hlášení o stavu ERMS", "Změny, smazání a redakce dokumentů"],
 10: ["Evidence analogových spisů a dokumentů", "Využití ERMS k podpoře vyřazování dokumentů v analogové podobě", "Správa záznamů a dálkový přístup k záznamům a dokumentům", "Pracovní postupy", "Práce s typovými spisy", "Integrace se systémy pro správu obsahu", "Elektronický podpis", "Šifrování", "Ochrana duševního vlastnictví digitálního obsahu", "Distribuované systémy ERMS", "Práce off-line a vzdálený přístup", "Integrace faxu", "Bezpečnostní kategorie", "Další požadavky na ERMS"],
 11: ["Dokumentace ERMS"],
 12: ["Obecné požadavky na metadata", "Schémata XML"]
}
prefix = "nse-64-2012"
roots, headings = [], {}
for n, title in enumerate(chapters, 1):
    node = dict(id=f"{prefix}-chapter-{n:02}", targetType="chapter", originalLabel=str(n), title=title, order=n, children=[])
    roots.append(node)
    headings[str(n)] = node
    for j, subtitle in enumerate(sections.get(n, []), 1):
        label = f"{n}.{j}"
        child = dict(id=f"{prefix}-section-{n}-{j}", targetType="chapter-section", originalLabel=label, title=subtitle, order=j, children=[])
        node["children"].append(child)
        headings[label] = child

header = re.compile(r"^VMV čá\. 64/2012 \(část II\)")
req = re.compile(r"^(\d+\.\d+\.\d+)(?:\s+(.*))?$")
head = re.compile(r"^(\d+(?:\.\d+)?)\s+(.+)$")
current = roots[0]
chunks = []
seen = set()
requirements = []
def format_lines(lines):
    # Join typeset line wraps while retaining the starts of lists.
    out = ""
    for line in lines:
        line = line.strip()
        if not line:
            if out and not out.endswith("\n\n"): out += "\n\n"
            continue
        if not out: out = line
        elif re.match(r"^(?:[a-z]\)|[•])", line):
            out = out.rstrip(" ") + "\n" + line
        elif out.endswith("\n"): out += line
        else: out += " " + line
    return out.strip()
def flush():
    global chunks
    value = format_lines(chunks)
    if value:
        current["text"] = value
        current["textRuns"] = [dict(text=value, bold=False, italic=False)]
    chunks = []

for page_no in range(4, 100):
    lines = pages[page_no - 1]["text"].splitlines()
    for line in lines:
        line = line.strip()
        if header.match(line):
            line = header.sub("", line).strip()
        if not line or re.fullmatch(r"Strana \d+", line):
            continue
        line = re.sub(r"^(\d+)\.\s+(\d+)\s+", r"\1.\2 ", line)
        match = req.match(line)
        if (match and page_no >= 18 and match[1] not in seen
            and match[1].rsplit(".", 1)[0] in headings
            and int(match[1].split(".")[-1]) == len(headings[match[1].rsplit(".", 1)[0]]["children"]) + 1):
            label, rest = match.groups()
            parent = headings.get(label.rsplit(".", 1)[0])
            if not parent or label in seen:
                raise ValueError(f"Unexpected requirement {label} on page {page_no}")
            flush()
            seen.add(label)
            current = dict(id=f"{prefix}-requirement-{label.replace('.', '-')}", targetType="requirement",
                           originalLabel=label, title=label, order=int(label.split(".")[-1]), sourcePage=page_no)
            parent["children"].append(current)
            requirements.append(current)
            if rest and rest != "D": chunks.append(rest)
            elif rest == "D": current["recommendationMark"] = "D"
            continue
        hm = head.match(line)
        if hm and hm[1] in headings:
            label, title = hm.groups()
            target = headings[label]
            if title.strip() == target["title"] or (label == "2.1" and title.strip() == "Model vztahů mezi entitami"):
                flush()
                current = target
                current["sourcePage"] = page_no
                continue
        if line == "D" and current.get("targetType") == "requirement" and not chunks:
            current["recommendationMark"] = "D"
        elif line in ("Číslo Požadavek",):
            continue
        else:
            chunks.append(line)
flush()
# Chapter 12.2 contains a table whose column order cannot be recovered from plain text.
# Retain the source text separately from the verified attachment metadata.
titles = [
 "Schéma XML pro výměnu dokumentů a jejich metadat mezi ERMS",
 "Schéma XML pro zaznamenání popisných metadat uvnitř datového balíčku SIP",
 "Schéma XML pro vytvoření datového balíčku SIP",
 "Schéma XML pro zasílání údajů o rozhodnutí ve skartačním řízení a potvrzení přejímky s identifikátory digitálního archivu původci",
 "Schéma XML pro export a import spisového a skartačního plánu"
]
source_dir = Path("pdf/source/vestnik-64-2012")
attachments = []
for n, title in enumerate(titles, 1):
    file, = source_dir.glob(f"*_c_{n}-*.pdf")
    attachments.append(dict(id=f"{prefix}-appendix-{n}", targetType="appendix", originalLabel=str(n),
      title=title, description=title, order=n, type="XML schéma (PDF)", fileName=file.name, sourceFile=str(file)))
source = source_dir / "2012-64_VMV.pdf"
data = dict(editionId="vestnik-64-2012", contentStatus="čeká-na-vizuální-kontrolu",
    sourceReference=dict(document=source.name, sourceFile=str(source), pages=len(pages), standardPages="4–100"),
    publicationNotice=dict(issueLabel="VMV částka 64/2012", sourcePage=1,
      title="Oznámení Ministerstva vnitra, kterým se zveřejňuje národní standard pro elektronické systémy spisové služby",
      paragraphs=[
        "Ministerstvo vnitra zveřejňuje na základě § 70 odst. 2 zákona č. 499/2004 Sb., o archivnictví a spisové službě a o změně některých zákonů, ve znění pozdějších předpisů, národní standard pro elektronické systémy spisové služby (dále jen „národní standard“).",
        "Nové znění národního standardu bylo oproti dosavadnímu znění upraveno především v rozsahu provedení změn v modelu vztahů mezi entitami, upřesnění definice pojmu „Typový spis“, nahrazení metadatového modelu souborem většího počtu upřesněných schémat XML umožňující praktickou aplikaci jednotlivých požadavků, jejichž provázání s příslušnými schématy XML je upřesněno v části 2. kapitoly 12 (12.2). Úprava národního standardu zahrnuje rovněž terminologické změny vycházející z novely zákona č. 499/2004 Sb. provedené zákonem č. 167/2012 Sb., kterým se mění zákon č. 499/2004 Sb., o archivnictví a spisové službě a o změně některých zákonů, ve znění pozdějších předpisů, zákon č. 227/2000 Sb., o elektronickém podpisu a o změně některých dalších zákonů (zákon o elektronickém podpisu), ve znění pozdějších předpisů, a další související zákony. V textu pak byly odstraněny nedostatky, na které upozornili původci a obchodní společnosti, zabývající se vývojem elektronických systémů spisové služby, s přihlédnutím k tříletým zkušenostem s aplikací národního standardu, jež v případě jejich důsledného respektování brání výkonu spisové služby v elektronických systémech spisové služby, pokud by tyto systémy byly plně kompatibilní s dosavadním zněním národního standardu.",
        "Znění národního standardu s vyznačenými změnami je zpřístupněno způsobem umožňujícím dálkový přístup na internetových stránkách Ministerstva vnitra v sekci „O nás“, ve složce „Archivnictví a spisová služba“.",
        "Národní standard nabývá účinnosti dnem 11. července 2012, týmž dnem se zrušuje národní standard pro elektronické systémy spisové služby zveřejněný ve Věstníku Ministerstva vnitra čá. 101/2010.",
        "Č. j. MV-74291-3/AS-2012",
        "Ředitel odboru archivní správy a spisové služby PhDr. Jiří ÚLOVEC v. r."
      ]),
    chapters=roots, attachments=attachments, elements=[],
    importCounts=dict(chapters=len(roots), sections=sum(map(len, sections.values())),
      requirements=len(requirements), numberedRequirements=len(requirements), unnumberedRequirements=0,
      recommendedRequirements=sum(n.get("recommendationMark") == "D" for n in requirements), appendices=len(attachments)))
# The role matrix spans PDF pages 16–17. Read its columns from the page images.
matrix = headings["2.2"]
legend = matrix["text"].split("Legenda k matici", 1)[1].strip()
matrix.pop("text", None)
matrix.pop("textRuns", None)
matrix["afterTable"] = "Legenda k matici\n" + legend
matrix_rows = [
 ("Přidávat nové věcné skupiny", "Ne Ne Ano Ano"),
 ("Tvořit nové spisy", "Ano Ne Ne Ne"),
 ("Měnit metadata spisu", "Ne Ano Ano Ano"),
 ("Udržovat spisový plán", "Ne Ano Ano Ano"),
 ("Smazat spisy", "Ne Ano Ano Ano"),
 ("Přijímat dokumenty", "Ano Ne Ne Ne"),
 ("Přetřídit dokument do seskupení", "Ano Ano Ano Ano"),
 ("Vyhledávat a číst dokumenty", "Ano Ano Ano Ano"),
 ("Měnit obsah dokumentů", "Ne Ne Ne Ne"),
 ("Měnit metadata dokumentů", "Ne Ano Ano Ano"),
 ("Smazat dokumenty", "Ne Ano Ano Ano"),
 ("Zavést nebo odstranit pozastavení skartační operace", "Ne Ano Ano Ano"),
 ("Změna skartačního režimu", "Ne Ano Ne Ne"),
 ("Zničení nebo přenos dokumentu nebo seskupení", "Ne Ano Ne Ne"),
 ("Exportovat a importovat seskupení a dokumenty", "Ne Ano Ano Ano"),
 ("Prohlížet transakční protokoly", "Ne Ano Ano Ano"),
 ("Konfigurovat a spravovat transakční protokol", "Ne Ne Ne Ano"),
 ("Měnit údaje transakčního protokolu", "Ne Ne Ne Ne"),
 ("Přesunout data transakčního protokolu do off-line paměťových médií", "Ne Ne Ano Ano"),
 ("Provádět všechny operace související s uživateli a jejich přístupovými právy", "Ne Ne Ano Ano"),
 ("Přidělovat přístupová práva místním správcům", "Ne Ne Ne Ano"),
 ("Přidělovat vlastní přístupová práva jiným uživatelům", "Ne Ano Ano Ano"),
 ("Zřizovat a spravovat role pro správu typových spisů", "Ne Ne Ne Ano"),
 ("Udržovat systémové parametry", "Ne Ne Ne Ano"),
 ("Definovat a prohlížet systémové zprávy", "Ne Ano Ano Ano")
]
matrix["sourceTable"] = dict(caption="Matice příkladů rolí v rámci ERMS",
 columns=["Funkce", "Běžný uživatel", "Posuzovatel skartačních operací", "Místní správce", "Ústřední správce"],
 groups=[["Uživatelské", 1], ["Správcovské", 3]], rowHeaders=True,
 rows=[[name, *values.split()] for name, values in matrix_rows])

# Figures are cropped from the original PDF pages and kept as separate images.
def figure(number, caption, page):
    return dict(src=f"assets/img/vestnik-64-2012/obrazek-{number}.png", caption=caption, page=page)
headings["2.1"]["sourceFigures"] = [figure(2, "Obrázek č. 2 – model vztahů mezi entitami", 15)]
headings["7"]["sourceFigures"] = [
    figure(3, "Obrázek č. 3 – názvy věcných skupin", 54),
    figure(4, "Obrázek č. 4 – jednoznačné identifikátory", 55),
    figure(5, "Obrázek č. 5 – spisové znaky", 55)]

# The final two pages contain a table. Its columns are transcribed from the
# page images so that references and notes do not become running text.
xml_section = headings["12.2"]
xml_section["text"] = ("Na schémata XML, která tvoří přílohu 1 až 5 národního standardu, zajišťují export, "
    "import a přenos entit a jejich metadat. Pro naplnění příslušných požadavků národního standardu")
xml_section["textRuns"] = [dict(text=xml_section["text"], bold=False, italic=False)]
references = [
 "3.1.11; 3.1.17 až 3.1.22; 3.2.2; 3.2.16; 5.3.4; 5.3.6; 6.1.11; 6.2.1; 11.1.11",
 "3.1.11; 3.2.2; 5.3.4; 5.3.6; 6.1.11; 11.1.11",
 "3.1.11; 3.2.2; 5.3.4; 5.3.6; 6.1.11; 11.1.11",
 "5.2.5 až 5.2.7; 5.3.20; 11.1.11", "3.1.17 až 3.1.22; 11.1.11"
]
notes = ["", "", "Schéma vychází ze standardu METS",
 "Schéma je určeno pro zasílání seznamu entit vybraných jako archiválie nebo entit určených ke zničení. Poskytuje tak informace pro doplnění metadat příslušných entit v ERMS. Druhou funkcí schématu je zaslání identifikátoru digitálního archivu po provedení přenosu nebo exportu k zaznamenání do ERMS.",
 "Umožňuje export spisového plánu, metadat věcných skupin a jejich skartačních režimů"]
xml_section["sourceTable"] = dict(columns=["Příloha č.", "Název schématu XML", "Odkazované požadavky", "Poznámka"],
 rows=[[str(i+1), titles[i], references[i], notes[i]] for i in range(5)])

if args.runs:
    # Bold term lines in the glossary identify individual definitions.
    import unicodedata
    glossary_pages = json.loads(args.runs.read_text())["pages"]
    definitions, definition_lines = [], []
    current_definition = None
    def finish_definition():
        if current_definition:
            current_definition["text"] = format_lines(definition_lines)
            definition_lines.clear()
    for page in glossary_pages[3:14]:
        raw = "".join(r["text"] for r in page["runs"])
        bold = [r["bold"] for r in page["runs"] for _ in r["text"]]
        offset = 0
        for line in raw.splitlines(keepends=True):
            flags = bold[offset:offset+len(line)]
            offset += len(line)
            value = line.strip()
            if not value or value.startswith("VMV čá.") or re.fullmatch(r"Strana \d+", value):
                continue
            if len(value) < 100 and sum(flags) / max(1, len(flags)) > .75:
                finish_definition()
                slug = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
                slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
                current_definition = dict(id=f"{prefix}-definition-{slug}", targetType="definition",
                    title=value, order=len(definitions)+1, sourcePage=page["page"], children=[])
                definitions.append(current_definition)
            elif current_definition:
                definition_lines.append(value)
    finish_definition()
    if definitions:
        roots[0].pop("text", None)
        roots[0].pop("textRuns", None)
        roots[0]["children"] = definitions

for definition in roots[0]["children"]:
    if definition.get("title") == "Spisový plán":
        definition["sourceFigures"] = [figure(1, "Obrázek č. 1 – schéma spisového plánu", 11)]
        definition["text"] = definition["text"].split("\n• Obrázek č. 1", 1)[0].strip()

if args.runs:
    raw_pages = json.loads(args.runs.read_text())["pages"]
    source_chars, source_styles, starts = [], [], []
    strip_header = re.compile(r"VMV čá\. 64/2012 \(část II\)\s*(?:Strana \d+)?")
    for page in raw_pages:
        starts.append(len(source_chars))
        raw = "".join(r["text"] for r in page["runs"])
        flags = [(r["bold"], r["italic"]) for r in page["runs"] for _ in r["text"]]
        skip = set()
        for m in strip_header.finditer(raw):
            skip.update(range(m.start(), m.end()))
        for i, char in enumerate(raw):
            if i in skip: continue
            if char.isspace():
                if not source_chars or source_chars[-1] == " ": continue
                char = " "
            source_chars.append(char)
            source_styles.append(flags[i])
        if source_chars and source_chars[-1] != " ":
            source_chars.append(" "); source_styles.append((False, False))
    source_text = "".join(source_chars)
    def apply_styles(node):
        value = node.get("text", "")
        if value:
            normalized = re.sub(r"\s+", " ", value).strip()
            start = starts[max(0, node.get("sourcePage", 4)-1)]
            pos = source_text.find(normalized, start)
            if pos >= 0:
                runs, offset, whitespace = [], 0, False
                for char in value:
                    if char.isspace() and whitespace:
                        style = source_styles[pos + max(0, offset-1)]
                    else:
                        style = source_styles[pos + offset] if pos + offset < len(source_styles) else (False, False)
                        offset += 1
                    whitespace = char.isspace()
                    if runs and (runs[-1]["bold"], runs[-1]["italic"]) == style:
                        runs[-1]["text"] += char
                    else:
                        runs.append(dict(text=char, bold=style[0], italic=style[1]))
                node["textRuns"] = runs
            else:
                node["formatReviewRequired"] = True
        for child in node.get("children", []): apply_styles(child)
    for root in roots: apply_styles(root)
args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
print(data["importCounts"])
