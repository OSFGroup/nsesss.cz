# Katalog metadat

`catalog.json` je vyhrazený pro budoucí strukturovaný katalog metadat, zejména tabulkový obsah přílohy 8. Záznam bude mít stabilní interní `id`, `editionId`, `name`, `entity`, `creationMoment` a `targets[]` ve společném tvaru `{ editionId, targetType, targetId }`. Volitelná pole `properties` uchovají typ, povinnost, opakovatelnost, definici a další vlastnosti přesně převzaté ze zdroje.

Vazby na ustanovení se evidují explicitně; katalog se nebude automaticky odvozovat z požadavků. Obousměrné propojení znamená, že z detailu metadat lze přejít na ustanovení a z detailu cíle lze vyhledat metadata přes cílovou identitu. Do importu ověřených tabulek zůstává kolekce prázdná.
