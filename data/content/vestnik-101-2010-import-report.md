# Kontrolní protokol 101/2010

Zdroj: `pdf/source/vestnik-101-2010/2010-101_VMV.pdf`. Originál má 98 stran.

## Výsledky

- Kapitoly: 12, podkapitoly: 46, definice: 83.
- Číslované požadavky: 765. Označení D: 316.
- Obrázky 1–7 a matice rolí na stranách 16–17 jsou výřezy originálu. Matice není přepsána do editovatelné tabulky.
- Dodané přílohy 1 (části I a II) a 2 jsou podle upřesnění zadavatele přiřazeny k vydání 101/2010. Původní názvy souborů obsahují označení 2009-76.
- Textová vrstva byla extrahována pomocí PyMuPDF s řazením podle polohy. Označení D je samostatný sloupec a je evidováno u požadavků.
- Automatická kontrola dat a odkazů prošla. Úplná vizuální kontrola znění a sazby dosud neproběhla.

## Opakování importu

Pro vývojový import je volitelně potřeba balíček PyMuPDF. Provoz portálu jej nevyžaduje. Po instalaci do vlastního virtuálního prostředí spusťte

```sh
python3 scripts/extract-2010-pdf.py pdf/source/vestnik-101-2010/2010-101_VMV.pdf /tmp/nsesss-2010
python3 scripts/import-2010-edition.py /tmp/nsesss-2010/pages.json /tmp/nsesss-2010/runs.json /tmp/nsesss-2010/content.json
```

Výstup porovnejte s existujícími daty a originálem před nahrazením publikovaného souboru. Obrázky jsou uložené v assets/img/vestnik-101-2010/.

## Sazba vyžadující kontrolu

Automatické přiřazení stylů nenalezlo přesnou shodu normalizovaného textu u následujících položek. Zkontrolujte i seznamy, přechody stran a pořadí textu u ostatních položek.

- Datový formát (PDF s. 4)
- Dokument (PDF s. 5)
- 2.1 (PDF s. 15)
- 3.1.6 (PDF s. 18)
- 3.1.23 (PDF s. 19)
- 3.4.5 (PDF s. 22)
- 3.4.19 (PDF s. 23)
- 4.1.23 (PDF s. 26)
- 4.3.4 (PDF s. 28)
- 5.1.18 (PDF s. 31)
- 5.1.25 (PDF s. 32)
- 5.3.10 (PDF s. 35)
- 5.3.20 (PDF s. 36)
- 6.1.7 (PDF s. 38)
- 6.1.22 (PDF s. 39)
- 6.3.5 (PDF s. 43)
- 6.3.16 (PDF s. 44)
- 6.5.18 (PDF s. 46)
- 6.6.3 (PDF s. 47)
- 6.7 (PDF s. 48)
- 6.7.5 (PDF s. 49)
- 6.7.8 (PDF s. 50)
- 6.7.16 (PDF s. 51)
- 6.7.23 (PDF s. 52)
- 7 (PDF s. 54)
- 7.1.7 (PDF s. 56)
- 7.2.1 (PDF s. 57)
- 8.1.22 (PDF s. 60)
- 8.1.35 (PDF s. 61)
- 8.2.3 (PDF s. 62)
- 9.2.2 (PDF s. 65)
- 9.2.18 (PDF s. 66)
- 9.2.30 (PDF s. 67)
- 9.3.12 (PDF s. 69)
- 10.1.4 (PDF s. 71)
- 10.3 (PDF s. 74)
- 10.3.12 (PDF s. 75)
- 10.3.27 (PDF s. 76)
- 10.4.35 (PDF s. 79)
- 10.5 (PDF s. 80)
- 10.5.7 (PDF s. 81)
- 10.6 (PDF s. 82)
- 10.7 (PDF s. 84)
- 10.7.6 (PDF s. 85)
- 10.10.15 (PDF s. 88)
- 10.11.7 (PDF s. 89)
- 10.12.4 (PDF s. 90)
- 10.13 (PDF s. 91)
- 11.1.7 (PDF s. 95)
- 12.1.14 (PDF s. 97)

## Dodané přílohy 101/2010

Příloha 1 má části I a II (24 a 68 stran), příloha 2 má 42 stran. Soubory mají původní názvy 2009-76; jejich přiřazení k 101/2010 vychází z upřesnění zadavatele.
