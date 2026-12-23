#!/usr/bin/env python3
"""Report structural counts and consistency checks for one edition JSON."""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NUMBER = re.compile(r"\d+(?:\.\d+)+")
CANCELLED_TEXT = re.compile(r"^požadavek\s+zrušen\.?$", re.IGNORECASE)
REFERENCE = re.compile(
    r"((?:požadav(?:ku|ky|ků|cích|ek)(?:\s+č\.)?|NSESSS)\s+)"
    r"((?:\d+\.)+\d+(?:(?:\s*[,;]\s*|\s+až\s+|\s+a\s+)(?:\d+\.)+\d+)*)",
    re.IGNORECASE,
)


def descendants(values):
    for value in values or []:
        if not isinstance(value, dict):
            continue
        yield value
        yield from descendants(value.get("children", []))
        yield from descendants(value.get("requirements", []))


def numbering_problems(values, parent_label=""):
    problems = []
    for node in values or []:
        if not isinstance(node, dict):
            continue
        kind = node.get("targetType")
        label = node.get("originalLabel", "")
        if kind == "chapter":
            parent = label
        elif kind == "chapter-section":
            if parent_label and label and not label.startswith(parent_label + "."):
                problems.append(f"{node.get('id')}: section {label} does not belong to chapter {parent_label}")
            parent = label or parent_label
        else:
            parent = parent_label
        if kind == "requirement" and label and parent and not label.startswith(parent + "."):
            problems.append(f"{node.get('id')}: requirement {label} does not belong to section {parent}")
        for layout_break in node.get("textLayout", {}).get("breaks", []):
            offset = layout_break.get("offset")
            if layout_break.get("kind") not in {"paragraph", "list-group", "page-break"} or not isinstance(offset, int) or not 0 <= offset <= len(node.get("text", "")):
                problems.append(f"{node.get('id')}: invalid textLayout break {layout_break}")
        problems.extend(numbering_problems(node.get("children", []), parent))
        problems.extend(numbering_problems(node.get("requirements", []), parent))
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("edition_id", help="Edition id from data/editions.json")
    args = parser.parse_args()
    editions = json.loads((ROOT / "data/editions.json").read_text(encoding="utf-8"))
    edition = next((item for item in editions if item.get("id") == args.edition_id), None)
    if not edition:
        parser.error(f"unknown edition: {args.edition_id}")
    content = json.loads((ROOT / edition["contentUrl"]).read_text(encoding="utf-8"))
    nodes = list(descendants(content.get("chapters", []))) + list(descendants(content.get("elements", [])))
    requirements = [node for node in nodes if node.get("targetType") == "requirement"]
    numbered = [node for node in requirements if isinstance(node.get("originalLabel"), str) and node["originalLabel"].strip()]
    unnumbered = [node for node in requirements if node not in numbered]
    cancelled = [node for node in requirements if node.get("status") == "zrušen" or CANCELLED_TEXT.fullmatch(str(node.get("text", "")).strip())]
    cancelled_ids = {node.get("id") for node in cancelled}
    active = [node for node in requirements if node.get("id") not in cancelled_ids]
    labels = Counter(node.get("originalLabel") for node in numbered)
    problems: list[str] = numbering_problems(content.get("chapters", []))
    source_warnings: list[str] = []

    for node in requirements:
        label = node.get("originalLabel") or node.get("id")
        text_is_cancelled = bool(CANCELLED_TEXT.fullmatch(str(node.get("text", "")).strip()))
        status_is_cancelled = node.get("status") == "zrušen"
        if text_is_cancelled != status_is_cancelled:
            problems.append(f"{label}: cancellation text and status disagree")
        if not isinstance(node.get("id"), str) or not node["id"].strip():
            problems.append(f"{label}: missing stable id")
        if node.get("originalLabel") and not NUMBER.fullmatch(node["originalLabel"]):
            problems.append(f"{label}: invalid originalLabel")
    for label, count in labels.items():
        if count > 1:
            problems.append(f"duplicate requirement label {label} ({count} records)")

    requirement_labels = {node.get("originalLabel") for node in requirements if node.get("originalLabel")}
    missing_references = []
    for node in nodes:
        for match in REFERENCE.finditer(str(node.get("text", ""))):
            for label in NUMBER.findall(match.group(2)):
                if label not in requirement_labels:
                    missing_references.append((node.get("originalLabel") or node.get("id"), label))
    for source, target in missing_references:
        problems.append(f"{source}: internal reference {target} has no requirement target")
    for node in nodes:
        text = str(node.get("text", ""))
        if "Chyba! Nenalezen zdroj odkazů." in text:
            source_warnings.append(
                f"{node.get('originalLabel') or node.get('id')}: PDF text layer contains "
                "'Chyba! Nenalezen zdroj odkazů.'; verify against the page image"
            )

    attachments = content.get("attachments", [])
    for attachment in attachments:
        source_file = attachment.get("sourceFile")
        if source_file and not (ROOT / source_file).is_file():
            problems.append(f"attachment source file is missing: {source_file}")
        if not attachment.get("description"):
            problems.append(f"appendix {attachment.get('originalLabel', attachment.get('id'))}: missing source description")

    print(f"Vydání: {edition['title']} ({args.edition_id})")
    print(f"Kapitoly: {sum(node.get('targetType') == 'chapter' for node in nodes)}")
    print(f"Podkapitoly: {sum(node.get('targetType') == 'chapter-section' for node in nodes)}")
    print(f"Definice: {sum(node.get('targetType') == 'definition' for node in nodes)}")
    print(f"Záznamy požadavků: {len(requirements)}")
    print(f"  číslované: {len(numbered)}; nečíslované: {len(unnumbered)}")
    print(f"  zrušené: {len(cancelled)}; aktivní: {len(active)}")
    print("Zrušená označení: " + (", ".join(node.get("originalLabel", node.get("id", "?")) for node in cancelled) or "žádná"))
    print(f"Přílohy: {len(attachments)}")
    if source_warnings:
        print("Vizuální upozornění převzatá ze zdroje:")
        for warning in source_warnings:
            print(f"- {warning}")
    if problems:
        print("Kontrolní problémy:")
        for problem in problems:
            print(f"- {problem}")
        return 1
    print("Kontroly číslování, ID, zrušených položek, interních odkazů a souborů/poznámek příloh: bez zjištěného problému.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
