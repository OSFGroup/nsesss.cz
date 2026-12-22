# Kontrolní protokol importu Věstníku MV č. 62/2024

## Zdroj a rozsah

Zdrojový dokument: `2024-62_VMV.pdf` (60 stran), zkopírován beze změny do `pdf/source/vestnik-62-2024/2024-62_VMV.pdf`. SHA-256 zdroje a projektové kopie: `edf32f4a3e7234784d3091594f496fb02406f3694ed5fa277cda454045b24532`.

V PDF jsou strany 1–2 oznámením Věstníku, revizemi a údaji o účinnosti. Obsah standardu je na stranách 3–6. Samotné znění standardu začíná na straně 7 kapitolou „1 ZÁKLADNÍ POJMY“ a končí na straně 60 požadavkem 10.1.3. Oznámení Věstníku se do normativního textu čtečky nezamíchává.

## Identifikovaná struktura

- 10 kapitol.
- 59 definic v kapitole 1.
- 29 podkapitol.
- 296 číslovaných požadavků v těle dokumentu. Revizní přehled na stranách 1–2 zmiňuje také zrušené požadavky 3.1.3 a 7.3.2; protože nejsou součástí normativního těla, nejsou započteny jako platné požadavky.
- 1 další požadavkový řádek na straně 58 pod záhlavím „Číslo Požadavek“, který nemá vytištěné číslo. V datech má proto stabilní interní ID, ale není mu doplněno fiktivní normativní číslování.
- 8 příloh, každá evidována samostatně výhradně u vydání 62/2024.

## Přílohy a technické podklady

| Příloha | Stran | Typ podle obsahu PDF |
|---|---:|---|
| 1 | 133 | WSDL a XML/XSD schémata otištěná v PDF |
| 2 | 91 | Textové pokyny a schémata METS, XLink a XML |
| 3 | 2 | Struktura popisných metadat a XML schéma |
| 4 | 3 | XML schéma rozhodnutí a potvrzení přejímky |
| 5 | 5 | XML schéma exportu a importu spisového plánu |
| 6 | 8 | XML schéma transakčního protokolu |
| 7 | 9 | XML schéma migrace |
| 8 | 14 | Datový model a tabulky metadat |

V dodaném adresáři nebyly nalezeny samostatné XML, XSD ani WSDL soubory. Jejich technický zápis je obsažen v osmi dodaných PDF přílohách; v navigaci přílohy 1 jsou uvedeny názvy souborů tak, jak jsou vytištěny v jejím obsahu. Originální PDF příloh jsou dostupná z každého záznamu.

## Extrakce a nutná kontrola

Text byl extrahován z textové vrstvy PDFKit. Import proto zůstává označen `čeká-na-vizuální-kontrolu`; označení netvrdí, že automatický převod již prošel úplnou ruční korekturou. Před publikací jako ověřený přepis je nutné porovnat text a pořadí s obrazem originálních stran, zejména:

- tabulku příloh 1–8 v kapitole 9.3;
- tabulkové a sloupcové části přílohy 8;
- technické bloky XML, XSD a WSDL ve všech přílohách, včetně zalomení dlouhých řádků a znaků, které mohou být zaměněny při extrakci;
- odrážky, písmena a příklady v požadavcích s víceřádkovým obsahem;
- nečíslovaný požadavkový řádek na straně 58;
- přesné názvy a hranice částí příloh 1 a 2.

Čtečka u importu a každé přílohy zobrazuje upozornění na neukončenou vizuální kontrolu. Požadavky nejsou parafrázovány. Originální PDF zůstávají dostupná pro rozhodující kontrolu.
