#!/usr/bin/env python3
"""Import a structurally compatible NSESSS edition from PDFKit page text.

This edition importer uses an already reviewed edition as a structure template,
then aligns every chapter, section, definition, and numbered requirement to its
own ordered heading in the supplied PDF text. The source PDF remains untouched.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def walk(nodes):
    for node in nodes or []:
        yield node
        yield from walk(node.get("children", []))
        yield from walk(node.get("requirements", []))


def rewrite_ids(value, old_prefix, new_prefix):
    if isinstance(value, dict):
        for key, child in list(value.items()):
            if key == "id" and isinstance(child, str):
                value[key] = child.replace(old_prefix, new_prefix, 1)
            else:
                rewrite_ids(child, old_prefix, new_prefix)
    elif isinstance(value, list):
        for child in value:
            rewrite_ids(child, old_prefix, new_prefix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edition-id", required=True)
    parser.add_argument("--template", required=True, help="Reviewed edition JSON used for hierarchy")
    parser.add_argument("--pages-json", required=True, help="Output of extract-pdf-text.swift")
    parser.add_argument("--source-pdf", required=True, help="PDF path relative to project root")
    parser.add_argument("--output", required=True)
    parser.add_argument("--omit-requirement", action="append", default=[],
                        help="Explicit requirement label absent from this edition's source")
    args = parser.parse_args()

    match = re.fullmatch(r"vestnik-(\d+)-(\d{4})", args.edition_id)
    if not match:
        parser.error("edition id must look like vestnik-NNN-YYYY")
    bulletin, year = match.groups()
    template = json.loads((ROOT / args.template).read_text(encoding="utf-8"))
    pages = json.loads(Path(args.pages_json).read_text(encoding="utf-8"))["pages"]
    content = copy.deepcopy(template)
    content["editionId"] = args.edition_id

    lines = []
    page_number_by_line = []
    header = re.compile(rf"VMV čá\.\s*{bulletin}/{year} \(část II\)")
    page_number = re.compile(r"\bStrana\s+\d+\b")
    for page in pages[6:]:
        for line in page.get("text", "").splitlines():
            line = page_number.sub("", header.sub("", line)).rstrip()
            if line.strip() == "Číslo Požadavek":
                continue
            lines.append(line)
            page_number_by_line.append(page["page"])

    markers = [node for node in walk(content.get("chapters", []))
               if node.get("targetType") in {"chapter", "chapter-section", "definition", "requirement"}
               and str(node.get("originalLabel", "")).strip()]
    matched = []
    omitted_requirements = []
    cursor = 0
    for node in markers:
        label = str(node["originalLabel"])
        kind = node["targetType"]
        pattern = re.compile(r"^\s*" + re.escape(label) + r"(?![\d.])\s+(.*)$")
        found = None
        for index in range(cursor, len(lines)):
            candidate = pattern.match(lines[index])
            if not candidate:
                continue
            remainder = candidate.group(1).strip()
            if kind in {"chapter", "chapter-section", "definition"}:
                title = str(node.get("title", "")).strip()
                if title and not remainder.casefold().startswith(title.casefold()):
                    if kind != "chapter" or not title.casefold().startswith(remainder.casefold()):
                        continue
            found = (index, candidate, remainder)
            break
        if not found:
            # A numbered requirement can be absent in an older or newer
            # edition. Keep the importer strict for headings and definitions,
            # but allow the source edition's requirement inventory to differ.
            if kind == "requirement" and label in args.omit_requirement:
                omitted_requirements.append(node)
                print(f"Omitting requirement absent from source PDF: {label}")
                continue
            raise SystemExit(f"Source heading not found in order: {kind} {label}")
        matched.append((node, *found))
        cursor = found[0] + 1

    used_omissions = {node.get("originalLabel") for node in omitted_requirements}
    unused_omissions = set(args.omit_requirement) - used_omissions
    if unused_omissions:
        raise SystemExit("Explicitly omitted labels were present or not in template: " + ", ".join(sorted(unused_omissions)))

    explanatory_rows = []
    for position, (node, start, candidate, remainder) in enumerate(matched):
        if node["targetType"] != "requirement":
            continue
        end = matched[position + 1][1] if position + 1 < len(matched) else len(lines)
        body = "\n".join([remainder, *lines[start + 1:end]]).strip()
        # A soft line break inside this URL is a PDF layout artefact; joining
        # it restores the single URL already printed in the source.
        body = re.sub(r"(https?://[^\s]+)-\n([^\s]+)", r"\1-\2", body)
        # On p. 58, 9.2.13 is followed by an unnumbered italic row in the
        # source table. It explains the requirement but is not part of it.
        # Keep it as a separate informative element, preserving its wording.
        note_match = re.search(
            r"\n\n(Datové formáty všech komponent předávaných k trvalému uložení.*)$",
            body, re.DOTALL,
        ) if args.edition_id == "vestnik-85-2024" and node.get("originalLabel") == "9.2.13" else None
        if note_match:
            explanatory_rows.append((node, note_match.group(1).strip()))
            body = body[:note_match.start()].rstrip()
        node["text"] = body
        node["textRuns"] = [{"text": body, "bold": False, "italic": False}]
        node.pop("textLayout", None)
        if re.fullmatch(r"(?i)požadavek\s+zrušen\.?", body):
            node["status"] = "zrušen"
        else:
            node.pop("status", None)

    if omitted_requirements:
        omitted_ids = {node.get("id") for node in omitted_requirements}
        def remove_omitted(nodes):
            kept = []
            for node in nodes:
                if node.get("id") in omitted_ids:
                    continue
                node["children"] = remove_omitted(node.get("children", []))
                node["requirements"] = remove_omitted(node.get("requirements", []))
                kept.append(node)
            return kept
        content["chapters"] = remove_omitted(content["chapters"])

    # The unnumbered record in 62/2024 was an import artefact: in this source,
    # the same sentence is visibly the continuation of 9.2.13 before 9.3.
    def remove_unlabelled_requirements(nodes):
        for node in nodes:
            children = node.get("children")
            if isinstance(children, list):
                node["children"] = [child for child in children if not (
                    child.get("targetType") == "requirement" and not child.get("originalLabel")
                )]
                remove_unlabelled_requirements(node["children"])
            remove_unlabelled_requirements(node.get("requirements", []))
    remove_unlabelled_requirements(content["chapters"])

    # Keep source-table explanatory text adjacent to its requirement, with a
    # separate stable identity and presentation type.
    for requirement, note_text in explanatory_rows:
        parent = next((item for item in walk(content["chapters"])
                       if requirement in item.get("children", [])), None)
        if not parent:
            raise SystemExit("Could not locate parent section for explanatory row")
        parent["children"].append({
            "id": f"{requirement['id']}-explanatory-text",
            "targetType": "informative-text",
            "originalLabel": "",
            "title": "",
            "order": requirement.get("order", 0) + 1,
            "text": note_text,
            "textRuns": [{"text": note_text, "bold": False, "italic": True}],
            "sourcePage": 58,
            "sourceRole": "unčíslovaný kurzivní vysvětlující řádek tabulky",
        })

    old_prefix = "nse-62-2024"
    new_prefix = f"nse-{bulletin}-{year}"
    rewrite_ids(content, old_prefix, new_prefix)
    front_text = "\n".join(pages[i - 1].get("text", "").strip() for i in [1, 2])
    summary_start = front_text.find("Přehled revizí národního standardu:")
    summary_end = front_text.find("Znění národního standardu je zpřístupněno")
    change_rows = [
        ("definice 1.58", "změna textu"),
        ("požadavek 2.1.4", "odstranění odkazu na přílohu č. 3"),
        ("požadavek 2.4.2", "změna textu"),
        ("požadavek 2.4.4", "zrušen"), ("požadavek 2.4.5", "zrušen"),
        ("požadavek 2.4.6", "zrušen"), ("požadavek 2.5.1", "změna textu"),
        ("požadavek 2.8.4", "zrušen"), ("požadavek 2.8.6", "změna textu"),
        ("požadavek 2.8.14", "změna textu"), ("požadavek 3.1.9", "změna textu"),
        ("požadavek 3.1.10", "zrušen"), ("požadavek 3.3.4", "změna textu a odstranění kurzivy"),
        ("požadavek 3.3.8", "změna textu"), ("požadavek 3.3.11", "zrušen"),
        ("požadavek 3.4.5", "změna textu"), ("požadavek 4.2.4", "změna textu"),
        ("požadavek 5.1.5", "změna textu"), ("požadavek 5.2.13", "změna textu"),
        ("požadavek 6.1.1", "změna textu"), ("požadavek 6.1.2", "změna textu"),
        ("požadavek 6.1.5", "změna textu"), ("požadavek 6.1.6", "změna textu"),
        ("požadavek 7.1.3", "změna textu"), ("požadavek 7.1.4", "změna textu"),
        ("požadavek 7.3.5", "změna textu"), ("požadavek 7.4.1", "změna textu"),
        ("požadavek 7.4.6", "zrušen"), ("požadavek 7.4.8", "změna textu"),
        ("příloha č. 3", "zrušena"),
    ]
    if summary_start >= 0 and summary_end > summary_start:
        content["changeSummary"] = {
            "id": f"{new_prefix}-change-summary",
            "targetType": "change-summary",
            "title": "Přehled změn vydání",
            "sourcePages": [1, 2],
            "sourceFile": args.source_pdf,
            "text": front_text[summary_start:summary_end].strip(),
            "rows": [{"element": element, "change": change} for element, change in change_rows],
        }
    else:
        content.pop("changeSummary", None)
    italic_note = re.search(
        r"Text psaný obyčejnou kursivou.*?použití požadavku v praxi\.",
        front_text, re.DOTALL,
    )
    if italic_note:
        content["publicationNote"] = {
            "id": f"{new_prefix}-publication-note",
            "title": "Poznámka k vysvětlujícím pasážím",
            "sourcePage": 1,
            "text": italic_note.group(0).strip(),
        }
    # Attachment descriptions are publication metadata transcribed from this
    # edition's table; no separate 85/2024 attachment PDFs were supplied.
    for item in content.get("attachments", []):
        item.pop("sourceFile", None)
        item.pop("fileName", None)
        item.pop("mimeType", None)
        item.pop("sourceText", None)
        item.pop("elements", None)
        item["sourcePage"] = 57 if args.edition_id == "vestnik-42-2023" else 58
        item["availability"] = "metadata-only"
        item["editionId"] = args.edition_id
        item["contentStatus"] = "metadata-only"
        item["reviewRequired"] = "Samostatný soubor přílohy pro toto vydání nebyl dodán."
        if args.edition_id == "vestnik-42-2023" and item.get("originalLabel") == "3":
            item["title"] = "Struktura popisných metadat pro automatizované zpracování dokumentu"
            item["description"] = "Příloha naplňuje požadavky 2.4.3, 2.4.5 a 2.8.5."
            item["type"] = "datový-model-a-metadata"
            item.pop("status", None)
        elif item.get("originalLabel") == "3":
            item["title"] = "příloha zrušena"
            item["description"] = "příloha zrušena"
            item["status"] = "zrušena"
            item["type"] = "zrušena"
        else:
            item["id"] = item["id"].replace(old_prefix, new_prefix, 1)
    appendix_by_label = {str(item.get("originalLabel")): item for item in content.get("attachments", [])}
    for node in walk(content.get("chapters", [])):
        if node.get("targetType") != "chapter-section" or node.get("originalLabel") != "9.3":
            continue
        for row in node.get("rows", []):
            item = appendix_by_label.get(str(row.get("number")))
            if item:
                row["title"] = item["title"]
                row["note"] = item.get("description", "")
                row["appendixId"] = item["id"]
    # Do not publish 62/2024's extracted technical schema text under 85/2024.
    content["elements"] = []

    source_path = ROOT / args.source_pdf
    digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
    standard_pages = "7–59" if args.edition_id == "vestnik-42-2023" else "7–60"
    content["sourceReference"] = {
        "document": source_path.name,
        "pages": len(pages),
        "standardPages": standard_pages,
        "extraction": "Textová vrstva PDFKit; automatický přepis čeká na vizuální kontrolu.",
        "sha256": digest,
    }
    requirements = [n for n in walk(content["chapters"]) if n.get("targetType") == "requirement"]
    cancelled = [n for n in requirements if n.get("status") == "zrušen"]
    content["contentStatus"] = "čeká-na-vizuální-kontrolu"
    content["importCounts"] = {
        "chapters": sum(n.get("targetType") == "chapter" for n in walk(content["chapters"])),
        "definitions": sum(n.get("targetType") == "definition" for n in walk(content["chapters"])),
        "sections": sum(n.get("targetType") == "chapter-section" for n in walk(content["chapters"])),
        "numberedRequirements": sum(bool(n.get("originalLabel")) for n in requirements),
        "unnumberedRequirements": sum(not bool(n.get("originalLabel")) for n in requirements),
        "cancelledRequirements": len(cancelled),
        "appendices": len(content.get("attachments", [])),
    }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Mapped {len(matched)} ordered markers; requirements={len(requirements)}, cancelled={len(cancelled)}")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
