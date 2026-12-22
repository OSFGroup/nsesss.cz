# Testovací scénáře a kroky

Všechny kolekce používají JSON obálku. Scénáře (`scenarios.json`) a kroky (`steps.json`) jsou samostatné entity. Krok odkazuje na rodičovský scénář přes `scenarioId`; stabilní `id` kroku se při změně pořadí nemění.

```text
scenarios.json                     { "scenarios": [] }
steps.json                         { "steps": [] }
scenario-target-links.json         { "links": [] }
step-target-links.json             { "links": [] }
attachments/                       přílohy a důkazní materiály
```

Scénář obsahuje `id`, `label`, `title`, `purpose`, `description`, `category`, `area`, `preconditions`, `inputs`, `expectedResult`, `version`, `status`, `author`, `createdAt`, `updatedAt`, `attachmentIds`. Krok obsahuje `id`, `scenarioId`, kladné celočíselné `order`, `title`, `action`, `expectedResult`, volitelné `notes` a `attachmentIds`.

Vazby jsou nezávislé:

- vazba scénáře: `{ "scenarioId", "editionId", "targetType", "targetId" }`;
- vazba kroku: `{ "stepId", "editionId", "targetType", "targetId" }`.

Pro zpětnou kompatibilitu se čtou i původní prázdné soubory `scenario-requirement-links.json` a `step-requirement-links.json`; starý záznam s `requirementId` se chápe jako `targetType=requirement` a `targetId=requirementId`. Nové zápisy patří do obecných souborů `*-target-links.json`. Vazba kroku se nikdy automaticky nedědí z vazby scénáře a nemusí být její podmnožinou. `editionId + targetType + targetId` rozlišuje každý cíl, včetně částí příloh a technických prvků. Stav scénáře je `koncept`, `publikovano` nebo `archivovano`; čtečka ukazuje jen publikované scénáře.

Validaci všech vazeb spustíte z kořene repozitáře:

```sh
python3 scripts/validate-data.py
```
