#!/usr/bin/env python3
"""Validate static NSESSS content and methodology/testing relationships."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

TARGET_TYPES = {"requirement", "requirement-group", "chapter", "chapter-section", "definition", "appendix", "appendix-section", "appendix-table", "appendix-schema", "technical-element", "informative-text"}


def load_json(path: Path, errors: list[str]) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(f"Missing file: {path}")
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in {path}: {exc}")
    return {}


def collection(data: Any, key: str, path: Path, errors: list[str]) -> list[dict[str, Any]]:
    values = data.get(key) if isinstance(data, dict) else None
    if not isinstance(values, list):
        errors.append(f"{path}: expected an array named '{key}'")
        return []
    if not all(isinstance(value, dict) for value in values):
        errors.append(f"{path}: all '{key}' entries must be objects")
        return []
    return values


def unique_ids(records: list[dict[str, Any]], label: str, errors: list[str]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for record in records:
        identifier = record.get("id")
        if not isinstance(identifier, str) or not identifier.strip():
            errors.append(f"{label}: record has no non-empty string id")
            continue
        if identifier in result:
            errors.append(f"{label}: duplicate id '{identifier}'")
        result[identifier] = record
    return result


def valid_date(value: Any, label: str, errors: list[str], optional: bool = True) -> None:
    if value is None and optional:
        return
    if not isinstance(value, str):
        errors.append(f"{label}: expected ISO date YYYY-MM-DD")
        return
    try:
        date.fromisoformat(value)
    except ValueError:
        errors.append(f"{label}: invalid ISO date '{value}'")


def validate_element_identity(record: dict[str, Any], edition_id: str, element_type: str, *, context: str, errors: list[str], index_targets: dict[tuple[str, str], set[str]]) -> None:
    """Check optional explicit identity fields while legacy structure inherits edition/type."""
    if record.get("editionId") is not None and record.get("editionId") != edition_id:
        errors.append(f"{context}: editionId does not match containing edition '{edition_id}'")
    if record.get("targetType") is not None and record.get("targetType") != element_type:
        errors.append(f"{context}: targetType conflicts with structural type '{element_type}'")
    order = record.get("order")
    if order is not None and (not isinstance(order, int) or isinstance(order, bool) or order < 0):
        errors.append(f"{context}: order must be a non-negative integer")
    parent_id = record.get("parentId")
    if parent_id is not None and not isinstance(parent_id, str):
        errors.append(f"{context}: parentId must be a string")
    elif parent_id is not None and not any(parent_id in ids for (scope, _), ids in index_targets.items() if scope == edition_id):
        errors.append(f"{context}: parentId '{parent_id}' does not exist in edition '{edition_id}'")


def validate(root: Path) -> list[str]:
    errors: list[str] = []
    editions_file = root / "data/editions.json"
    editions_data = load_json(editions_file, errors)
    if not isinstance(editions_data, list):
        errors.append(f"{editions_file}: expected an array")
        editions_data = []
    editions_by_id: dict[str, dict[str, Any]] = {}
    targets: dict[tuple[str, str], set[str]] = {}

    for edition in editions_data:
        if not isinstance(edition, dict):
            errors.append(f"{editions_file}: edition entries must be objects")
            continue
        edition_id = edition.get("id")
        if not isinstance(edition_id, str) or not edition_id:
            errors.append(f"{editions_file}: edition has no id")
            continue
        if edition_id in editions_by_id:
            errors.append(f"{editions_file}: duplicate edition id '{edition_id}'")
        editions_by_id[edition_id] = edition
        content_path = root / str(edition.get("contentUrl") or "")
        content = load_json(content_path, errors)
        if not isinstance(content, dict):
            errors.append(f"{content_path}: expected an object")
            continue
        if content.get("editionId") != edition_id:
            errors.append(f"{content_path}: editionId does not match '{edition_id}'")

        def add_target(target_type: str, identifier: Any, context: str) -> None:
            if not isinstance(identifier, str) or not identifier:
                errors.append(f"{context}: missing stable id")
                return
            bucket = targets.setdefault((edition_id, target_type), set())
            if identifier in bucket:
                errors.append(f"{context}: duplicate {target_type} id '{identifier}' in {edition_id}")
            bucket.add(identifier)

        def walk_chapters(chapters: Any, context: str, nested: bool = False) -> None:
            if not isinstance(chapters, list):
                errors.append(f"{context}: chapters/children must be arrays")
                return
            for index, chapter in enumerate(chapters):
                if not isinstance(chapter, dict):
                    errors.append(f"{context}[{index}]: chapter must be an object")
                    continue
                element_type = chapter.get("targetType") or ("chapter-section" if nested else "chapter")
                if not isinstance(element_type, str) or element_type not in TARGET_TYPES:
                    errors.append(f"{context}[{index}]: invalid targetType '{element_type}'")
                else:
                    add_target(element_type, chapter.get("id"), f"{context}[{index}]")
                validate_element_identity(chapter, edition_id, element_type, context=f"{context}[{index}]", errors=errors, index_targets=targets)
                for req_index, requirement in enumerate(chapter.get("requirements", [])):
                    if not isinstance(requirement, dict):
                        errors.append(f"{context}[{index}].requirements[{req_index}]: must be an object")
                        continue
                    add_target("requirement", requirement.get("id"), f"{context}[{index}].requirements[{req_index}]")
                    validate_element_identity(requirement, edition_id, "requirement", context=f"{context}[{index}].requirements[{req_index}]", errors=errors, index_targets=targets)
                walk_chapters(chapter.get("children", []), f"{context}[{index}].children", True)

        walk_chapters(content.get("chapters", []), str(content_path))
        def walk_elements(elements: Any, context: str, inherited_type: str | None = None) -> None:
            if not isinstance(elements, list):
                errors.append(f"{context}: expected an array")
                return
            for index, element in enumerate(elements):
                label = f"{context}[{index}]"
                if not isinstance(element, dict):
                    errors.append(f"{label}: element must be an object")
                    continue
                element_type = element.get("targetType") or inherited_type or element.get("type")
                if not isinstance(element_type, str) or element_type not in TARGET_TYPES:
                    errors.append(f"{label}: invalid or missing targetType '{element_type}'")
                else:
                    add_target(element_type, element.get("id"), label)
                    validate_element_identity(element, edition_id, element_type, context=label, errors=errors, index_targets=targets)
                child_type = element.get("childTargetType") or element_type or inherited_type
                walk_elements(element.get("children", []), f"{label}.children", child_type)

        walk_elements(content.get("elements", []), f"{content_path}.elements")
        attachments = content.get("attachments", [])
        if not isinstance(attachments, list):
            errors.append(f"{content_path}: attachments must be an array")
        else:
            for index, attachment in enumerate(attachments):
                if isinstance(attachment, dict):
                    add_target("appendix", attachment.get("id"), f"{content_path}.attachments[{index}]")
                    validate_element_identity(attachment, edition_id, "appendix", context=f"{content_path}.attachments[{index}]", errors=errors, index_targets=targets)
                    walk_elements(attachment.get("elements", attachment.get("children", [])), f"{content_path}.attachments[{index}].elements", "appendix-section")
                else:
                    errors.append(f"{content_path}.attachments[{index}]: must be an object")

    groups_file = root / "data/requirement-groups.json"
    groups = collection(load_json(groups_file, errors), "groups", groups_file, errors)
    groups_by_id = unique_ids(groups, "requirement groups", errors)
    for group in groups:
        group_id = group.get("id", "<missing>")
        edition_id = group.get("editionId")
        if not isinstance(edition_id, str) or edition_id not in editions_by_id:
            errors.append(f"group '{group_id}': unknown editionId '{edition_id}'")
            continue
        requirement_ids = group.get("requirementIds")
        if not isinstance(requirement_ids, list):
            errors.append(f"group '{group_id}': requirementIds must be an array")
            continue
        if not all(isinstance(item, str) and item for item in requirement_ids):
            errors.append(f"group '{group_id}': requirementIds must contain non-empty strings")
            requirement_ids = [item for item in requirement_ids if isinstance(item, str)]
        if len(set(requirement_ids)) != len(requirement_ids):
            errors.append(f"group '{group_id}': duplicate requirementIds")
        if len(requirement_ids) < 2:
            errors.append(f"group '{group_id}': at least two requirements are required")
        for requirement_id in requirement_ids:
            if requirement_id not in targets.get((edition_id, "requirement"), set()):
                errors.append(f"group '{group_id}': unknown requirement '{requirement_id}' in {edition_id}")
        add_group_target = targets.setdefault((edition_id, "requirement-group"), set())
        if group_id in add_group_target:
            errors.append(f"group '{group_id}': duplicate group target in {edition_id}")
        add_group_target.add(group_id)
        if group.get("status") not in {"koncept", "publikovano", "archivovano"}:
            errors.append(f"group '{group_id}': invalid status '{group.get('status')}'")
        valid_date(group.get("createdAt"), f"group '{group_id}'.createdAt", errors)
        valid_date(group.get("updatedAt"), f"group '{group_id}'.updatedAt", errors)

    scenarios_file = root / "data/testing/scenarios.json"
    scenarios = collection(load_json(scenarios_file, errors), "scenarios", scenarios_file, errors)
    scenarios_by_id = unique_ids(scenarios, "scenarios", errors)
    for scenario in scenarios:
        scenario_id = scenario.get("id", "<missing>")
        for field in ("label", "title"):
            if not isinstance(scenario.get(field), str) or not scenario[field].strip():
                errors.append(f"scenario '{scenario_id}': {field} must be a non-empty string")
        if scenario.get("status") not in {"koncept", "publikovano", "archivovano"}:
            errors.append(f"scenario '{scenario_id}': invalid status '{scenario.get('status')}'")
        valid_date(scenario.get("createdAt"), f"scenario '{scenario_id}'.createdAt", errors)
        valid_date(scenario.get("updatedAt"), f"scenario '{scenario_id}'.updatedAt", errors)

    steps_file = root / "data/testing/steps.json"
    steps = collection(load_json(steps_file, errors), "steps", steps_file, errors)
    steps_by_id = unique_ids(steps, "steps", errors)
    order_pairs: set[tuple[str, int]] = set()
    for step in steps:
        step_id = step.get("id", "<missing>")
        scenario_id = step.get("scenarioId")
        if not isinstance(scenario_id, str) or scenario_id not in scenarios_by_id:
            errors.append(f"step '{step_id}': unknown scenarioId '{scenario_id}'")
        for field in ("title", "action", "expectedResult"):
            if not isinstance(step.get(field), str) or not step[field].strip():
                errors.append(f"step '{step_id}': {field} must be a non-empty string")
        order = step.get("order")
        if not isinstance(order, int) or isinstance(order, bool) or order < 1:
            errors.append(f"step '{step_id}': order must be a positive integer")
        else:
            pair = (scenario_id, order)
            if pair in order_pairs:
                errors.append(f"scenario '{scenario_id}': duplicate step order {order}")
            order_pairs.add(pair)

    method_file = root / "data/methodology/items.json"
    methods = collection(load_json(method_file, errors), "items", method_file, errors)
    methods_by_id = unique_ids(methods, "methodological items", errors)
    for method in methods:
        method_id = method.get("id", "<missing>")
        for field in ("title", "type"):
            if not isinstance(method.get(field), str) or not method[field].strip():
                errors.append(f"method '{method_id}': {field} must be a non-empty string")
        if method.get("publicationStatus") not in {"koncept", "publikovano", "archivovano"}:
            errors.append(f"method '{method_id}': invalid publicationStatus '{method.get('publicationStatus')}'")
        body = method.get("body")
        if not isinstance(body, dict) or body.get("format") != "markdown" or not isinstance(body.get("value"), str):
            errors.append(f"method '{method_id}': body must be an object with markdown format and string value")
        valid_date(method.get("createdAt"), f"method '{method_id}'.createdAt", errors)
        valid_date(method.get("updatedAt"), f"method '{method_id}'.updatedAt", errors)
        valid_date(method.get("validFrom"), f"method '{method_id}'.validFrom", errors)
        valid_date(method.get("validTo"), f"method '{method_id}'.validTo", errors)
        if method.get("validFrom") and method.get("validTo") and method["validFrom"] > method["validTo"]:
            errors.append(f"method '{method_id}': validFrom is later than validTo")
        links = method.get("targets", [])
        if not isinstance(links, list):
            errors.append(f"method '{method_id}': targets must be an array")
            continue
        seen_links: set[tuple[str, str, str]] = set()
        for link in links:
            if not isinstance(link, dict):
                errors.append(f"method '{method_id}': each target must be an object")
                continue
            edition_id, target_type, target_id = link.get("editionId"), link.get("targetType"), link.get("targetId")
            if not isinstance(target_type, str) or target_type not in TARGET_TYPES:
                errors.append(f"method '{method_id}': invalid targetType '{target_type}'")
            elif not isinstance(edition_id, str) or edition_id not in editions_by_id:
                errors.append(f"method '{method_id}': unknown target edition '{edition_id}'")
            elif not isinstance(target_id, str) or not target_id:
                errors.append(f"method '{method_id}': targetId must be a non-empty string")
            elif target_id not in targets.get((edition_id, target_type), set()):
                errors.append(f"method '{method_id}': unknown {target_type} '{target_id}' in {edition_id}")
            key = (str(edition_id), str(target_type), str(target_id))
            if key in seen_links:
                errors.append(f"method '{method_id}': duplicate direct target {key}")
            seen_links.add(key)

    def validate_links(path: Path, records: list[dict[str, Any]], entity_key: str, entity_ids: dict[str, Any]) -> None:
        seen: set[tuple[str, str, str]] = set()
        for link in records:
            entity_id = link.get(entity_key)
            edition_id = link.get("editionId")
            target_type = link.get("targetType", "requirement")
            target_id = link.get("targetId", link.get("requirementId"))
            if not isinstance(entity_id, str) or entity_id not in entity_ids:
                errors.append(f"{path}: unknown {entity_key} '{entity_id}'")
            if not isinstance(edition_id, str) or edition_id not in editions_by_id:
                errors.append(f"{path}: unknown editionId '{edition_id}'")
            elif not isinstance(target_type, str) or target_type not in TARGET_TYPES:
                errors.append(f"{path}: invalid targetType '{target_type}'")
            elif not isinstance(target_id, str) or target_id not in targets.get((edition_id, target_type), set()):
                errors.append(f"{path}: unknown {target_type} '{target_id}' in {edition_id}")
            key = (str(entity_id), str(edition_id), f"{target_type}:{target_id}")
            if key in seen:
                errors.append(f"{path}: duplicate link {key}")
            seen.add(key)

    scenario_links_file = root / "data/testing/scenario-target-links.json"
    legacy_scenario_links_file = root / "data/testing/scenario-requirement-links.json"
    scenario_links = collection(load_json(scenario_links_file, errors), "links", scenario_links_file, errors)
    scenario_links += collection(load_json(legacy_scenario_links_file, errors), "links", legacy_scenario_links_file, errors)
    validate_links(scenario_links_file, scenario_links, "scenarioId", scenarios_by_id)
    step_links_file = root / "data/testing/step-target-links.json"
    legacy_step_links_file = root / "data/testing/step-requirement-links.json"
    step_links = collection(load_json(step_links_file, errors), "links", step_links_file, errors)
    step_links += collection(load_json(legacy_step_links_file, errors), "links", legacy_step_links_file, errors)
    validate_links(step_links_file, step_links, "stepId", steps_by_id)

    history_file = root / "data/history/element-relations.json"
    history = collection(load_json(history_file, errors), "relations", history_file, errors)
    unique_ids(history, "history relations", errors)
    valid_changes = {"identical", "changed", "split", "replaced", "renumbered", "introduced", "removed"}
    for relation in history:
        relation_id = relation.get("id", "<missing>")
        change_type = relation.get("changeType")
        if change_type not in valid_changes:
            errors.append(f"history relation '{relation_id}': invalid changeType '{change_type}'")
        sides = {"from": relation.get("from"), "to": relation.get("to")}
        for side, values in sides.items():
            if not isinstance(values, list):
                errors.append(f"history relation '{relation_id}': {side} must be an array")
                continue
            for target in values:
                if not isinstance(target, dict):
                    errors.append(f"history relation '{relation_id}': {side} entries must be target objects")
                    continue
                edition_id, target_type, target_id = target.get("editionId"), target.get("targetType"), target.get("targetId")
                if not isinstance(edition_id, str) or edition_id not in editions_by_id:
                    errors.append(f"history relation '{relation_id}': unknown editionId '{edition_id}'")
                elif not isinstance(target_type, str) or target_type not in TARGET_TYPES or not isinstance(target_id, str) or target_id not in targets.get((edition_id, target_type), set()):
                    errors.append(f"history relation '{relation_id}': unknown {target_type} '{target_id}' in {edition_id}")
        if change_type == "introduced" and sides["from"]:
            errors.append(f"history relation '{relation_id}': introduced relation must have empty from")
        if change_type == "introduced" and not sides["to"]:
            errors.append(f"history relation '{relation_id}': introduced relation needs a to target")
        if change_type == "removed" and sides["to"]:
            errors.append(f"history relation '{relation_id}': removed relation must have empty to")
        if change_type == "removed" and not sides["from"]:
            errors.append(f"history relation '{relation_id}': removed relation needs a from target")
        if change_type not in {"introduced", "removed"} and (not sides["from"] or not sides["to"]):
            errors.append(f"history relation '{relation_id}': {change_type} requires both from and to targets")
        if change_type == "split" and (len(sides["from"]) != 1 or len(sides["to"]) < 2):
            errors.append(f"history relation '{relation_id}': split requires one from target and at least two to targets")

    metadata_file = root / "data/metadata/catalog.json"
    metadata = collection(load_json(metadata_file, errors), "metadata", metadata_file, errors)
    unique_ids(metadata, "metadata records", errors)
    for item in metadata:
        item_id = item.get("id", "<missing>")
        edition_id = item.get("editionId")
        if not isinstance(edition_id, str) or edition_id not in editions_by_id:
            errors.append(f"metadata '{item_id}': unknown editionId '{edition_id}'")
        if not isinstance(item.get("name"), str) or not item["name"].strip():
            errors.append(f"metadata '{item_id}': name must be a non-empty string")
        item_targets = item.get("targets", [])
        if not isinstance(item_targets, list):
            errors.append(f"metadata '{item_id}': targets must be an array")
            continue
        for target in item_targets:
            if not isinstance(target, dict):
                errors.append(f"metadata '{item_id}': target must be an object")
                continue
            target_edition, target_type, target_id = target.get("editionId"), target.get("targetType"), target.get("targetId")
            if not isinstance(target_edition, str) or target_edition not in editions_by_id:
                errors.append(f"metadata '{item_id}': unknown target edition '{target_edition}'")
            elif target_edition != edition_id:
                errors.append(f"metadata '{item_id}': target edition '{target_edition}' does not match record edition '{edition_id}'")
            elif not isinstance(target_type, str) or target_type not in TARGET_TYPES or not isinstance(target_id, str) or target_id not in targets.get((target_edition, target_type), set()):
                errors.append(f"metadata '{item_id}': unknown {target_type} '{target_id}' in {target_edition}")

    # Keep names in scope for readable debugging and assert entity indexes are built.
    _ = groups_by_id, methods_by_id
    return errors


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    errors = validate(root)
    if errors:
        print("Data validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print("Data validation passed: editions, groups, methods, scenarios, steps and links are consistent.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
