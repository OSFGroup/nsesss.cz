# Kontrolní protokol vydání 64/2012

## Zdroj a rozsah

Originál `pdf/source/vestnik-64-2012/2012-64_VMV.pdf` má 100 stran.
SHA-256 `14964a6c4920505f77c1e70ba1c7e78da5e82366dbdf8df304208c44d44239a4`.
Všech šest PDF bylo porovnáno s dodanými soubory po bajtech a zůstalo beze změny.

## Inventura

- 12 kapitol, 47 podkapitol, 86 rozpoznaných definic.
- 765 číslovaných požadavků, žádné nečíslované záznamy požadavků.
- 314 požadavků má ve zdroji značku D. Je uložena samostatně a zobrazena u čísla.
- 5 příloh se schématy XML v původních PDF.

Strana 1 obsahuje oznámení, strany 2–3 obsah, vlastní standard začíná na straně 4.
Tabulka příloh je na stranách 99–100. Diagramy z obrázků 1–5 jsou připojeny jako výřezy originálu.

## Kontrola a omezení

Kontrola identifikátorů, návaznosti číslování a existence souborů příloh prošla.
Při importu se rozpoznávají požadavky v pořadí příslušné podkapitoly, aby se odkazy na začátku řádku nezaměnily za nový požadavek.
Zvýraznění je převzato z fontových údajů PDFKit při shodě textu.

Úplná vizuální kontrola sazby všech stran neproběhla. PDFKit místy vyčetl značky seznamů před textem položek.
Ručně zkontrolovat zejména 3.2.7, 3.3, 3.3.4, 4.1.5, 4.2.1, 5.1.19, 5.1.23–5.1.25, 6.1.7, 6.1.32,
6.2, 6.3.3, 6.3.7, 8.1.30, 8.3.19, 9.1.2, 9.2.4, 9.2.13, 9.3.7, 10.5.7, 10.5.19,
10.13.10, 10.13.15 a 11.1.5. Matice rolí na stranách 16–17 vyžaduje kontrolu rozložení sloupců.
Text zůstává označen jako čekající na vizuální kontrolu.

## Opakování importu

Z kořene projektu vyexportujte text a fontové údaje pomocí skriptů
`scripts/extract-pdf-text.swift` a `scripts/extract-pdf-runs.swift` pro hlavní PDF.
Poté spusťte `python3 scripts/import-2012-edition.py TEXT.json data/content/vestnik-64-2012.json --runs RUNS.json`.
Kontrolu struktury spustí `python3 scripts/audit-edition.py vestnik-64-2012`.
