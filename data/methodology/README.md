# Metodické záznamy

`items.json` používá obálku `{ "items": [] }`. Každý metodický záznam je samostatný od normativních souborů vydání a má přímé vazby v poli `targets`:

```json
{
  "id": "stabilni-id-zaznamu",
  "title": "Název materiálu",
  "type": "vyklad | poznamka | priklad | stanovisko | externi-zdroj",
  "body": { "format": "markdown", "value": "" },
  "author": "Autor nebo garant",
  "publicationStatus": "koncept | publikovano | archivovano",
  "createdAt": "YYYY-MM-DD",
  "updatedAt": "YYYY-MM-DD",
  "validFrom": null,
  "validTo": null,
  "targets": [
    { "editionId": "ID-vydani", "targetType": "requirement | requirement-group | chapter | chapter-section | definition | appendix | appendix-section | appendix-table | appendix-schema | technical-element | informative-text", "targetId": "ID-cile" }
  ],
  "references": [],
  "attachmentIds": []
}
```

Identita cíle je složená z vydání, typu a stabilního ID prvku. `targets` obsahují jen přímé vazby. Materiál přiřazený kapitole se automaticky nedědí požadavky této kapitoly. Veřejná čtečka zobrazuje pouze stav `publikovano`.

`references` jsou záznamy s `id`, `type` (`legislation` nebo `external`), `title`, volitelným `citation`, `url` a `attachmentId`. Markdown se vykresluje bezpečným omezeným převodem; HTML se nepřebírá jako důvěryhodné.

Přílohy patří do `attachments/`; produkční text a odkazy se přidávají až z doložených zdrojů. Pole `version`/historie lze později doplnit bez změny cílových vazeb.
