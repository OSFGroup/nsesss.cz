# Historické vztahy prvků

`element-relations.json` uchovává ručně ověřené vztahy mezi stabilními cíli různých vydání. Záznam obsahuje `id`, `changeType`, `from[]` a `to[]`; každá strana je cílová identita `{ editionId, targetType, targetId }`. Podporované druhy: `identical`, `changed`, `split`, `replaced`, `renumbered`, `introduced` a `removed`. `introduced` má prázdné `from`, `removed` prázdné `to`. Shoda čísla ani textového označení nikdy vztah nevytváří automaticky.
