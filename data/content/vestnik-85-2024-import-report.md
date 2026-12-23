# Kontrolní protokol importu Věstníku MV č. 85/2024

## Zdroj a rozsah

Použitým zdrojem je originální soubor `2024_85-VMV.pdf`, uložený beze změny v `pdf/source/vestnik-85-2024/2024_85-VMV.pdf`. Zdroj i projektová kopie mají SHA-256 `70163efd953ac2bdf46d64a0c7878d45b2a8a00401ed93bcc5facb6fc68f4fc5`. PDF má 60 stran; text standardu je na stranách 7–60. Strany 1–2 tvoří oznámení, právní informace a tabulku revizí. Strany 3–6 jsou obsah.

Vydání nabývá účinnosti 15. prosince 2024 a v oznámení výslovně ruší vydání 62/2024. V metadatech portálu zůstává stav čekající na ověření, protože zatím nebylo nezávisle ověřeno aktuální právní postavení ani oficiální URL.

## Inventura struktury

Požadavek je samostatný uzel `targetType: requirement` s původním `originalLabel`; zrušený zůstává samostatným záznamem. Na straně 58 je za 9.2.13 v tabulce ještě samostatný nečíslovaný kurzivní řádek s vysvětlující informací o formátových pravidlech Národního archivu. Podle sazby originálu nejde o pokračování normativního znění 9.2.13 ani o další požadavek. V datech je proto veden jako samostatný `informative-text` uzel za požadavkem 9.2.13.

- 10 kapitol.
- 29 podkapitol.
- 59 definic.
- **298 číslovaných záznamů požadavků; 0 nečíslovaných.**
- **9 zrušených požadavků:** 2.4.4, 2.4.5, 2.4.6, 2.8.4, 3.1.3, 3.1.10, 3.3.11, 7.3.2 a 7.4.6.
- **289 aktivních požadavků.**
- 8 položek příloh v tabulce vydání; příloha 3 je zrušena, 7 ostatních je aktivních.

## Změny vůči předchozímu vydání

Přehled revizí z první a druhé strany je samostatně uložen a zobrazen jako tabulka. Obsahuje 30 řádků včetně zrušené přílohy 3. U záznamů označených v PDF jako zrušené odpovídá text „požadavek zrušen“ samostatnému uzlu a stavu `zrušen`.

Přehled položek a poznámky příloh na straně 58 jsou zahrnuty do dat. U přílohy 3 se zachovává její zrušené označení. K vydání 85/2024 je nyní připojeno všech osm samostatných originálních PDF příloh pod původními názvy. Portál je otevírá ve vlastní čtečce příloh a nabízí stažení originálních souborů. Příloha 3 je v obsahu vydání označena jako zrušená; připojené PDF zachovává dodaný zdrojový soubor. Obsah příloh zatím nebyl přepisován ani nezávisle vizuálně zkontrolován, proto zůstávají označeny ke kontrole.

## Import a kontroly

Import zachoval stabilní ID odvozená od vydání 85/2024, původní číslování a pořadí. Vstupní struktura odpovídá pořadí v PDF: všech 396 značek kapitol, podkapitol, definic a číslovaných požadavků bylo nalezeno v pořadí zdroje. Devět krátkých zrušených ustanovení je identifikováno samostatně. Texty byly namapovány na 298 požadavků; kontrola cílů interních odkazů a datového modelu probíhá skriptem `scripts/audit-edition.py`.

Formátovací mapování PDFKit našlo přesnou textovou shodu u 357 textových polí; samostatný vysvětlující řádek za 9.2.13 má kurzivu zachovanou podle originální tabulky. Dvě definice, 1.11 a 1.58, se od verze 62/2024 obsahově liší; znění obou je převzato přímo z PDF vydání 85/2024, ale automatické mapování jejich vnitřních typografických řezů je nevyřešené. Je nutné je ověřit vizuálně. Zvláštní pozornost zasluhuje změna požadavku 3.3.4 a odstranění kurzivy v požadavku 3.3.8, které výslovně uvádí přehled revizí.

Poznámka vydavatele na straně 1 o vysvětlujících pasážích psaných obyčejnou kurzivou je uložena odděleně od normativního znění a zobrazuje se před přehledem změn.

## Nevyřešené body k vizuální kontrole

- Zkontrolovat změněné definice 1.11 a 1.58 a vnitřní typografické řezy v jejich těle.
- Porovnat změny označené v tabulce revizí, zejména 3.3.4 a odstranění kurzivy u 3.3.8.
- Vizuálně potvrdit oddělený kurzivní řádek za požadavkem 9.2.13 proti tabulce na straně 58.
- Projít typografii, odstavce, seznamy a poznámky na zbývajících stranách standardu.
- Všech osm originálních PDF příloh je nyní dostupných v projektu. Jejich obsah a správné přiřazení k metadatům ještě vyžadují vizuální kontrolu. Příloha 3 je v textu standardu označena jako zrušená.

Do uzavření vizuální korektury zůstává `contentStatus` vydání `čeká-na-vizuální-kontrolu`.

## Opakovatelný postup

```sh
swift -module-cache-path /tmp/nsesss-swift-cache scripts/extract-pdf-text.swift pdf/source/vestnik-85-2024/2024_85-VMV.pdf > /tmp/nsesss-85-pages.json
python3 scripts/import-edition-text.py --edition-id vestnik-85-2024 --template data/content/vestnik-62-2024.json --pages-json /tmp/nsesss-85-pages.json --source-pdf pdf/source/vestnik-85-2024/2024_85-VMV.pdf --output data/content/vestnik-85-2024.json
swift -module-cache-path /tmp/nsesss-swift-cache scripts/extract-pdf-runs.swift pdf/source/vestnik-85-2024/2024_85-VMV.pdf > /tmp/nsesss-85-runs.json
python3 scripts/apply-pdf-formatting.py data/content/vestnik-85-2024.json /tmp/nsesss-85-runs.json
python3 scripts/audit-edition.py vestnik-85-2024
```
