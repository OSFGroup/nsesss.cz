# NSESSS.cz

Statický odborný portál pro čtení Národního standardu pro elektronické systémy spisové služby. Hlavní stránka je přímo čtečkou; uživatel přepíná historická vydání v horizontální liště.

Informace o projektu jsou na samostatné stránce `about.html`, kontakt na `contact.html`. Veřejná navigace nemá samostatné stránky metodiky ani aktualit.

## Architektura

Projekt používá HTML, CSS a JavaScript bez frameworku, balíčků, databáze nebo sestavovacího kroku. Lze jej provozovat jako statické soubory na VEDOS NoLimit. Data jsou oddělena podle obsahu:

- `data/editions.json` – metadata vydání včetně právní platnosti, zdrojů a ověření.
- `data/content/<edition-id>.json` – struktura kapitol, požadavků a příloh daného vydání.
- `data/attachments/` – originální soubory příloh po importu.
- `data/methodology/items.json` – metodické záznamy nezávislé na normativním textu.
- `data/requirement-groups.json` – redakční skupiny požadavků pro konkrétní vydání.
- `data/testing/` – samostatné scénáře, kroky a oddělené vazby na libovolné cíle NSESSS.
- `data/history/element-relations.json` – explicitní vztahy prvků mezi vydáními.
- `data/metadata/catalog.json` – připravený katalog metadat, zejména pro tabulky přílohy 8.
- `assets/js/data-layer.js` – jednotné dotazy nad normativními a odbornými vrstvami.
- `scripts/validate-data.py` – kontrola identifikátorů, vydání, cílů a vazeb mezi datovými soubory.
- `assets/js/app.js` – obecné vykreslení a interakce, nezávislé na obsahu konkrétního vydání.

Rozhraní používá font Barlow z Google Fonts (s běžnými systémovými náhradami), originální bílé logo OSF Group v `assets/img/` a vektorový motiv dokumentů vložený přímo v HTML. Piktogramy služeb v zápatí jsou vlastní neutrální SVG ikony.

Normativní text, metodika, skupiny, metadata a testovací data jsou oddělené. Všechny moduly používají identitu cíle `(editionId, targetType, targetId)`. Stabilní interní ID není totéž co původní číslo nebo označení v PDF. Přímé metodické vazby ani testovací vazby se nedědí automaticky. Historické vztahy se zapisují samostatně a ručně; stejné číslo v různých vydáních vazbu nevytvoří.

## Audit NSESSS 2024

Hlavní dokument má deset kapitol: kapitolu 1 tvoří definice pojmů 1.1–1.59; kapitoly 2–10 jsou členěny do oddílů a pododdílů. Z toho plyne, že definice jsou svébytné cíle a nesmějí být převedeny na požadavky. Vedle číslovaných požadavků je nutné uchovat normativní ustanovení bez vlastního čísla a oddělit informativní text.

Přílohy mají různé vnitřní modely: příloha 1 obsahuje WSDL a několik XSD; příloha 2 popis METS, vložená metadata a rozsáhlá schémata METS/XLink; příloha 3 popis metadat a XSD; přílohy 4–7 jednotlivé XML specifikace pro skartační řízení, spisový plán, transakční protokol a migraci; příloha 8 tabulky metadat pro různé entity. Proto je struktura přílohy uložena jako typované prvky, nikoli pevně daná sekce nebo seznam XSD elementů. Technické detaily lze doplnit postupně.

Pro tuto kontrolu bylo textově prohledáno všech devět dodaných PDF. Přílohy 1, 2 a 8 obsahují rozsáhlejší strukturované části; přílohy 3–7 jsou výrazně kratší. Ověření jejich vizuální sazby a úplnosti extrakce nenahrazuje textovou inventuru. Zdrojové PDF zůstávají mimo repozitář a nebyl z nich vložen žádný obsah do čtečky.

## Lokální spuštění

V kořeni projektu spusťte:

```sh
python3 -m http.server 8000
```

Otevřete <http://localhost:8000>. JSON data se načítají přes HTTP. Server ukončíte pomocí `Ctrl+C`.

## Stav obsahu a právních údajů

V repozitáři zatím nejsou žádná originální PDF. Všechna vydání proto mají prázdné zdrojové odkazy, data platnosti a obsahové soubory se stavem `ceká-na-import`. Právní stav je `cekajici-na-overeni`; konkrétní datum ani tvrzení o platnosti se nezobrazuje bez doloženého zdroje. `officialUrl` je vyhrazen pro ověřené oficiální zveřejnění MV a `localPdfUrl` pouze pro kopii uloženou v portálu.

Po získání PDF vložte originál do `pdf/`, ověřte jeho bibliografické a právní údaje, doplňte metadata a následně přepište odpovídající `data/content/<id>.json` strukturou přepsanou z tohoto dokumentu. Čísla kapitol ani požadavků mezi vydáními nesdílejte automaticky.

## Datové formáty

Příklad struktury vydání:

```json
{
  "editionId": "vestnik-85-2024",
  "contentStatus": "ceká-na-import",
  "chapters": [],
  "attachments": []
}
```

Stávající `chapters`, `children`, `requirements` a `attachments` zůstávají podporované. Vydání může vedle nich používat `elements[]` pro další normativní i technické cíle. Záznam prvku obsahuje stabilní `id`, `targetType`, původní `originalLabel`, `title`, volitelný `order`, `parentId`, `text`, `description`, `sourceText` a `children`. Vydání je zděděno z obálky souboru; explicitní `editionId` u prvku lze použít a validátor jej porovná s obálkou. Typy zahrnují `requirement`, `requirement-group`, `chapter`, `chapter-section`, `definition`, `appendix`, `appendix-section`, `appendix-table`, `appendix-schema`, `technical-element` a `informative-text`.

Požadavek je pouze prvek typu `requirement`; z nadpisu, definice, tabulky ani elementu XSD se požadavek automaticky netvoří. `requirement-group` je redakční entita mimo původní strukturu dokumentu. Detail přílohy v `appendix.html` podporuje strom prvků a `<pre><code>` zobrazení technického zápisu s zachovanými bílými znaky. Katalog metadat v `metadata.html` je připraven pro název, entitu, okamžik vzniku, vlastnosti a přímé normativní cíle.

Metodika je popsána v `data/methodology/README.md`, testovací vazby v `data/testing/README.md`, historické vztahy v `data/history/README.md` a katalog metadat v `data/metadata/README.md`.

## Kontrola dat

Spusťte validátor po úpravě JSON:

```sh
python3 scripts/validate-data.py
```

Vztahy mnoha ku mnoha a rozsah vazeb podle vydání ověřují také izolované dočasné testovací fixture. Testovací záznamy se vytvářejí pouze v dočasném adresáři a nezapisují se do produkčních dat:

```sh
python3 scripts/test-data-model.py
```

Stránky `scenario.html?id=<scenario-id>` a `requirement-group.html?id=<group-id>` zobrazují detail publikovaného scénáře nebo skupiny. Nepublikované záznamy se na veřejném webu nezobrazují.

## Redakční workflow

Veřejný web neobsahuje přihlašovací formulář ani zapisovací API. Pro první fázi doporučujeme upravovat JSON v soukromé pracovní větvi GitHubu, kontrolovat změny přes pull request a publikovat schválenou změnu statickým nasazením. Git poskytne historii změn a koncepty zůstanou neveřejné, pokud se nepublikují do nasazované větve. Případné Git-based CMS lze připojit později, ale musí používat spravovaný OAuth flow; tajný token nesmí být uložen ve statickém JavaScriptu a statický hosting sám bezpečnou autentizaci neposkytne.

## Funkce a omezení prototypu

- **Funkční:** výchozí výběr 85/2024, přepínání vydání bez reloadu, právní stav a období z metadat, URL `?edition=<id>`, vykreslení osnovy a požadavků z JSON, kotvy `#<node-id>`, vyhledávání textu aktuálního vydání, přílohy a zobrazení pouze publikované metodiky.
- **Datově připravené:** rozšířené cílové typy, části příloh, XSD/WSDL technický obsah, katalog metadat přílohy 8, obecné vazby testů a explicitní historické vztahy.
- **Čeká na zdrojové dokumenty:** autentický normativní text, právní platnost, oficiální odkazy, skutečné PDF a seznam/obsah příloh. Bez PDF nelze ověřit navigaci nad skutečnými požadavky ani kvalitu fulltextových výsledků.
- **Budoucí vývoj:** tři pohledy na XML (graf, strom, zdroj), ověřené XML soubory, plnohodnotný redakční CMS, historie publikovaných metodických verzí a vazby témat napříč vydáními.

## Nasazení

Publikujte kořen projektu jako statický web. VEDOS nepotřebuje Node.js ani databázi. Po přidání PDF a obsahu aktualizujte relativní cesty v datech. Zachovejte názvy souborů stabilní, aby přímé odkazy zůstaly platné.
