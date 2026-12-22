#!/usr/bin/env python3
"""Exercise cross-edition and many-to-many links using isolated temporary data."""
import importlib.util
import json
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("validate_data", ROOT / "scripts/validate-data.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


with tempfile.TemporaryDirectory(prefix="nsesss-model-") as temporary:
    fixture = Path(temporary)
    shutil.copytree(ROOT / "data", fixture / "data")
    editions = json.loads((fixture / "data/editions.json").read_text(encoding="utf-8"))
    edition_a, edition_b = editions[0]["id"], editions[-1]["id"]
    for edition_id in (edition_a, edition_b):
        content_path = fixture / next(item["contentUrl"] for item in editions if item["id"] == edition_id)
        content = json.loads(content_path.read_text(encoding="utf-8"))
        content["chapters"] = [{"id": "chapter-temp", "title": "Temporary fixture", "requirements": [
            {"id": "req-a", "number": "TEMP-A", "title": "Fixture requirement A"},
            {"id": "req-b", "number": "TEMP-B", "title": "Fixture requirement B"}
        ]}]
        if edition_id == edition_a:
            content["attachments"] = [{"id": "appendix-temp", "number": "TEMP-APP", "title": "Temporary appendix", "elements": [
                {"id": "schema-temp", "targetType": "appendix-schema", "originalLabel": "TEMP.xsd", "title": "Fixture schema", "children": [
                    {"id": "element-temp", "targetType": "technical-element", "originalLabel": "TempElement", "title": "Fixture technical element", "sourceText": "<TEMP/>"}
                ]}
            ]}]
        content_path.write_text(json.dumps(content), encoding="utf-8")

    write(fixture / "data/requirement-groups.json", {"groups": [{"id": "group-temp", "editionId": edition_a, "title": "Fixture group", "requirementIds": ["req-a", "req-b"], "status": "publikovano", "createdAt": "2026-01-01", "updatedAt": "2026-01-01"}]})
    write(fixture / "data/methodology/items.json", {"items": [
        {"id": "method-multi", "title": "Fixture method", "type": "vyklad", "publicationStatus": "publikovano", "body": {"format": "markdown", "value": "TEMP FIXTURE ONLY"}, "createdAt": "2026-01-01", "updatedAt": "2026-01-01", "targets": [{"editionId": edition_a, "targetType": "requirement", "targetId": "req-a"}, {"editionId": edition_a, "targetType": "requirement", "targetId": "req-b"}, {"editionId": edition_b, "targetType": "requirement", "targetId": "req-a"}]},
        {"id": "method-second", "title": "Fixture method two", "type": "poznamka", "publicationStatus": "koncept", "body": {"format": "markdown", "value": "TEMP FIXTURE ONLY"}, "createdAt": "2026-01-01", "updatedAt": "2026-01-01", "targets": [{"editionId": edition_a, "targetType": "chapter", "targetId": "chapter-temp"}, {"editionId": edition_a, "targetType": "appendix-schema", "targetId": "schema-temp"}]}
    ]})
    write(fixture / "data/testing/scenarios.json", {"scenarios": [{"id": "scenario-a", "label": "TEMP-TEST", "title": "Fixture scenario", "status": "publikovano", "createdAt": "2026-01-01", "updatedAt": "2026-01-01"}, {"id": "scenario-b", "label": "TEMP-TEST-2", "title": "Fixture scenario two", "status": "publikovano", "createdAt": "2026-01-01", "updatedAt": "2026-01-01"}]})
    write(fixture / "data/testing/steps.json", {"steps": [{"id": "step-a", "scenarioId": "scenario-a", "order": 1, "title": "Temporary step", "action": "TEMP FIXTURE ONLY", "expectedResult": "TEMP FIXTURE ONLY"}, {"id": "step-b", "scenarioId": "scenario-a", "order": 2, "title": "Temporary step two", "action": "TEMP FIXTURE ONLY", "expectedResult": "TEMP FIXTURE ONLY"}, {"id": "step-c", "scenarioId": "scenario-b", "order": 1, "title": "Temporary step three", "action": "TEMP FIXTURE ONLY", "expectedResult": "TEMP FIXTURE ONLY"}]})
    write(fixture / "data/testing/scenario-target-links.json", {"links": [
        {"scenarioId": "scenario-a", "editionId": edition_a, "requirementId": "req-a"}, {"scenarioId": "scenario-a", "editionId": edition_a, "requirementId": "req-b"}, {"scenarioId": "scenario-b", "editionId": edition_a, "requirementId": "req-a"}, {"scenarioId": "scenario-a", "editionId": edition_b, "requirementId": "req-a"}, {"scenarioId": "scenario-a", "editionId": edition_a, "targetType": "appendix-schema", "targetId": "schema-temp"}
    ]})
    write(fixture / "data/testing/step-target-links.json", {"links": [
        {"stepId": "step-a", "editionId": edition_a, "requirementId": "req-a"}, {"stepId": "step-a", "editionId": edition_a, "requirementId": "req-b"}, {"stepId": "step-b", "editionId": edition_a, "requirementId": "req-a"}, {"stepId": "step-c", "editionId": edition_a, "requirementId": "req-a"}, {"stepId": "step-a", "editionId": edition_a, "targetType": "technical-element", "targetId": "element-temp"}
    ]})
    write(fixture / "data/metadata/catalog.json", {"metadata": [{"id": "metadata-temp", "editionId": edition_a, "name": "TEMP metadata", "entity": "TEMP entity", "creationMoment": "TEMP event", "targets": [{"editionId": edition_a, "targetType": "requirement", "targetId": "req-a"}, {"editionId": edition_a, "targetType": "technical-element", "targetId": "element-temp"}]}]})
    write(fixture / "data/history/element-relations.json", {"relations": [{"id": "relation-temp", "changeType": "changed", "from": [{"editionId": edition_a, "targetType": "requirement", "targetId": "req-a"}], "to": [{"editionId": edition_b, "targetType": "requirement", "targetId": "req-a"}]}]})
    errors = validator.validate(fixture)
    if errors:
        raise SystemExit("Temporary relationship fixture failed:\n- " + "\n- ".join(errors))
    step_links_path = fixture / "data/testing/step-target-links.json"
    step_links = json.loads(step_links_path.read_text(encoding="utf-8"))
    step_links["links"].append({"stepId": "step-b", "editionId": edition_a, "targetType": "appendix-table", "targetId": "missing-temp"})
    write(step_links_path, step_links)
    diagnostics = validator.validate(fixture)
    if not any("unknown appendix-table 'missing-temp'" in error for error in diagnostics):
        raise SystemExit("Validator did not report the missing temporary appendix target clearly.")

print("Temporary relationship fixture passed: generic appendix targets, methods, metadata, history, independent scenario/step links, many-to-many relationships and edition scoping.")
