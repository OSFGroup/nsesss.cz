# Kontrolní protokol importu Věstníku MV č. 62/2024

## Zdroj a rozsah

Zdrojový dokument je `2024-62_VMV.pdf`, 60 stran. Projektová kopie je `pdf/source/vestnik-62-2024/2024-62_VMV.pdf`; její SHA-256 je `edf32f4a3e7234784d3091594f496fb02406f3694ed5fa277cda454045b24532`. Kopie odpovídá zdrojovému PDF.

Strany 1–2 obsahují oznámení Věstníku a přehled revizí. Obsah standardu je na stranách 3–6. Normativní text začíná na straně 7 kapitolou „1 ZÁKLADNÍ POJMY“ a končí na straně 60 požadavkem 10.1.3. Přehled revizí je uložen odděleně v `changeSummary` a nezapočítává se jako normativní text.

## Inventura struktury a metodika počítání

Požadavek se počítá jako samostatný uzel `targetType: requirement` v osnově vydání, bez ohledu na stav. Číslovaný je uzel s neprázdným `originalLabel`; nečíslovaný je uzel bez něj. Za zrušený se počítá uzel se stavem `status: zrušen` a odpovídajícím textem „požadavek zrušen“. Aktivní počet je celkový počet záznamů minus zrušené záznamy.

- 10 kapitol.
- 29 podkapitol.
- 59 definic v kapitole 1.
- **299 záznamů požadavků:** 298 číslovaných a 1 nečíslovaný.
- **2 zrušené požadavky:** 3.1.3 a 7.3.2.
- **297 aktivních požadavků:** 296 číslovaných a 1 nečíslovaný.
- 8 příloh, každá má stabilní ID, označení, pořadí, název, typ, cestu k originálnímu PDF a poznámku převzatou z tabulky na straně 58.

Požadavek 2.8.17 je aktivní. Slovo „zrušeno“ v jeho textu popisuje zrušení běhu lhůty, ne zrušení požadavku. Dřívější protokol chybně uváděl 296 jako celý počet číslovaných záznamů; jde o počet aktivních číslovaných požadavků.

## Kontrola vůči originálu

Textová vrstva PDFKit byla zpracována od strany 7. Mapování typografických úseků se nyní shoduje u všech 359 textových polí; importní skript při kontrolním běhu nehlásí žádnou nevyřešenou textovou shodu. Porovnání normalizuje zalomení řádků, ale nemění text uložený v JSON.

Ověřené opravy a strukturální kontroly:

- Všechna označení podkapitol a požadavků jsou hierarchicky konzistentní; u vnořených čísel se neopakuje prefix nadřazené kapitoly.
- Požadavky 3.1.2, 3.1.3 a 3.1.4 jsou samostatné uzly. 3.1.3 má stav „zrušen“ a text „požadavek zrušen“.
- Požadavek 2.7.1 zachovává prázdný řádek mezi položkami e) a f). Importér jej podle sousedních značek seznamu označí jako `list-group`; vykreslovač sloučí překrývající se značky skupiny a zlomu stránky, aby nevznikla dvojitá mezera.
- Požadavek 3.1.12 obsahuje položky a)–d) v původním pořadí. Zalomí-li PDFKit text mezi uvozovací značkou a pomlčkou v položce b), importní normalizace tuto extrakční mezeru používá jen při mapování formátování a ponechává zdrojový text beze změny.
- Mezery mezi odstavci a skupinami seznamů jsou zaznamenány v `textLayout.breaks` podle prázdných řádků v extrakci. Nalezeno 13 hranic skupin seznamů a 9 hranic odstavců.
- Odkazy rozpoznané vzorem „požadavek …“ mají v aktuálním vydání cílový požadavek; kontrola nenašla chybějící cíle.
- Požadavek 7.4.8 obsahuje v textové vrstvě originálního PDF doslovné „Chyba! Nenalezen zdroj odkazů.“ za odkazem na požadavek 6.3.5. Jde o obsah zdroje, nikoli nově vytvořenou chybu vykreslovače. Protože tento řetězec může být vadou sazby původního dokumentu, nebyl nahrazen odhadovaným číslem; je označen k vizuálnímu ověření proti obrazu strany 48.
- Tabulka 9.3 byla porovnána s obrazem strany 58. Poznámky všech osmi řádků jsou nyní uložené v `attachments[].description` v původním znění a zobrazené v indexu příloh i v detailu přílohy.
- Přehled změn zůstává samostatný a není započítán mezi požadavky.

## Přílohy

| Příloha | Stran originálního PDF | Typ podle obsahu |
|---|---:|---|
| 1 | 133 | WSDL a XML/XSD schémata otištěná v PDF |
| 2 | 91 | Textové pokyny a schémata METS, XLink a XML |
| 3 | 2 | Struktura popisných metadat a XML schéma |
| 4 | 3 | XML schéma rozhodnutí a potvrzení přejímky |
| 5 | 5 | XML schéma exportu a importu spisového plánu |
| 6 | 8 | XML schéma transakčního protokolu |
| 7 | 9 | XML schéma migrace |
| 8 | 14 | Datový model a tabulky metadat |

V samostatných zdrojových souborech projektu jsou jen originální PDF přílohy. Samostatné XML, XSD ani WSDL soubory dodány nebyly. PDF příloh jsou zachována beze změny. Jejich technické bloky a tabulky zůstávají dostupné v originálních PDF; nepovažují se za ověřený strojově strukturovaný přepis.

## Zbývající vizuální kontrola

Automatické porovnání textové vrstvy potvrzuje úplnost shod nalezených textových polí, nenahrazuje ale ruční korekturu obrazu všech stran. Před označením přepisu jako plně vizuálně ověřeného zbývá:

- projít sazbu všech stran standardu, především tabulky, vícesloupcové pasáže, odrážky a hranice poznámek;
- na straně 48 vizuálně ověřit, zda řetězec „Chyba! Nenalezen zdroj odkazů.“ v požadavku 7.4.8 skutečně stojí i v obrazové sazbě PDF; pokud jde o vadu zdroje, opravu lze provést až po potvrzení autoritativního znění;
- zkontrolovat typografické řezy na stránkách s hustým technickým textem, včetně přílohy 8;
- vizuálně porovnat obsah a názvy technických prvků ve všech osmi přílohách s jejich originálními PDF.

Proto `contentStatus` standardu i příloh zůstává `čeká-na-vizuální-kontrolu`. Opravy výše nemění originální PDF ani stabilní ID prvků.

## Opakovatelná kontrola

```sh
python3 scripts/audit-edition.py vestnik-62-2024
swift -module-cache-path /tmp/nsesss-swift-cache scripts/extract-pdf-runs.swift pdf/source/vestnik-62-2024/2024-62_VMV.pdf > /tmp/nsesss-62-runs.json
python3 scripts/apply-pdf-formatting.py data/content/vestnik-62-2024.json /tmp/nsesss-62-runs.json
python3 scripts/validate-data.py
```

Při dalším vydání se první strana standardu určí v `sourceReference.standardPages` nebo parametrem `--first-standard-page`. Importér používá identifikátor vydání pro filtry záhlaví a případná stabilní ID nově rozpoznaných požadavků.
