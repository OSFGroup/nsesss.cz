# Kontrolní protokol importu Věstníku MV č. 42/2023

## Zdroj a rozsah

Zdrojový dokument `2023-42_VMV.pdf` má 59 stran. Originál je uložen beze změny v `pdf/source/vestnik-42-2023/2023-42_VMV.pdf`; jeho SHA-256 je `926c1fc2fd08413e2eac37315ba65ff8011916655fc476fe42331a43757c675f`. Textová vrstva standardu začíná na straně 7 a končí na straně 59. Strany 1–2 obsahují oznámení, právní informace a souhrnný úvod; strany 3–6 obsah.

Samostatný soubor `Priloha1k42VMV.pdf` (SHA-256 `80306fb42fcfc5e584b89d10bbe193dbbba32cf154114a93dc576a9bd816437`) je připojen k příloze 1. Ostatní přílohy jsou zatím doloženy metadaty z tabulky na straně 57, samostatné soubory v dodaných podkladech nebyly.

## Inventura struktury

- 10 kapitol.
- 29 podkapitol.
- 59 definic.
- 297 číslovaných záznamů požadavků; 0 nečíslovaných.
- 0 zrušených a 297 aktivních požadavků.
- 8 příloh; samostatný soubor je připojen pro přílohu 1.

Požadavky 2.4.6 a 3.2.14 z novější šablony v PDF 42/2023 nejsou; jsou proto vynechány. Naopak požadavek 6.3.10 v PDF existuje, ačkoli nebyl v použité šabloně. Byl přidán jako samostatný uzel podle textu PDF. Importní kontrola nalezla a namapovala 395 kapitol, podkapitol, definic a požadavků v pořadí zdroje.

Příloha 3 je v roce 2023 aktivní „Struktura popisných metadat pro automatizované zpracování dokumentu“; není označena jako zrušená. Její popis v datech uvádí vazby na požadavky 2.4.3, 2.4.5 a 2.8.5.

## Kontrola a nevyřešená místa

Validační skript `scripts/audit-edition.py` prošel bez chyb v číslování, stabilních ID, interních odkazech ani cestách dostupných příloh. Při automatickém mapování typografických řezů PDFKit se přesně spárovalo 354 textů; bez přesné shody zůstaly definice 1.5 a 1.52 a požadavek 6.3.10. Jejich tučné/kurzivní formátování vyžaduje vizuální kontrolu.

Automatický přepis zachoval textovou vrstvu PDF, nikoli spolehlivě vizuální členění každého seznamu a odstavce. Zejména položky seznamu v požadavcích 9.2.1, 10.1.1 a 10.1.3 jsou v extrahovaném textu místy spojeny; je nutné je zkontrolovat proti sazbě PDF. Tabulku příloh na straně 57 a celkové typografické členění je rovněž třeba vizuálně projít. Obsah ostatních samostatných souborů příloh nebyl importován, protože jejich PDF/XML nebyly dodány.

Obsah vydání zůstává označen `čeká-na-vizuální-kontrolu`. Právní účinnost začíná 1. července 2023 podle oznámení. Oficiální zveřejnění: https://mv.gov.cz/soubor/vestnik-mv-castka-c-42-2023.aspx. Číslo jednací a přechodný termín odpovídají první straně originálního PDF. Platnost do 1. září 2024 odpovídá účinnosti vydání 62/2024, které téhož dne zrušilo vydání 42/2023.
