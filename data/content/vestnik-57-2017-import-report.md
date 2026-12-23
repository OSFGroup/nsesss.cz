# Kontrolní protokol importu Věstníku MV č. 57/2017

## Zdroj

Originální PDF `2017-57_VMV.pdf` je uloženo beze změny v `pdf/source/vestnik-57-2017/2017-57_VMV.pdf`. Dokument má 73 stran; SHA-256: `c1be58d5a06113bb551211d627c162b4fff2cce27d804428b70cb03db698bcfc`.

## Inventura importu

- 11 kapitol a 32 podkapitol.
- 405 číslovaných záznamů požadavků, 0 nečíslovaných; 0 zrušených a 405 aktivních.
- 6 příloh evidovaných jako metadata; samostatné soubory příloh nebyly dodány.
- Definice v kapitole 1 nejsou zatím ve výstupu rozdělené do samostatných datových záznamů.

## Extrakce a nevyřešené kontroly

První pokus přes PDFPlumber chybně spojoval slova. Data byla znovu vytvořena z textové vrstvy pomocí Poppler `pdftotext -layout`, která zachovává mezery a pořadí textu lépe. Pravý sloupec tabulek obsahuje stará čísla požadavků a poznámky ke změnám; 102 osamocených útržků „no“ ze zalomeného označení „upraveno“ bylo odstraněno z těla textu. Záměrné řádkové zlomy zůstaly v textu jako odstavcové oddělovače, proto je nutná kontrola seznamů a odstavců proti originálu. Automatický převod nezachoval spolehlivě tučné a kurzívní řezy. Neproběhlo úplné vizuální porovnání všech 73 stran.

Známá automatická kontrolní odchylka: odkaz `6.6.11` v požadavku `2.4.11` nemá odpovídající požadavek v importované struktuře; je potřeba ověřit, zda jde o původní odkaz na starší číslování. Obsah požadavků zůstává označen jako čekající na vizuální kontrolu.

## Přílohy

1. Schéma XML pro výměnu dokumentů a jejich metadat.
2. Schéma XML pro zaznamenání popisných metadat uvnitř datového balíčku SIP.
3. Schéma XML pro vytvoření datového balíčku SIP.
4. Schéma XML pro zasílání údajů o rozhodnutí ve skartačním řízení a potvrzení přejímky s identifikátory digitálního archivu původci.
5. Schéma XML pro export a import spisového a skartačního plánu.
6. Schéma XML pro export a import transakčního protokolu.

Originální PDF zůstalo nezměněné. Přílohy jsou zatím pouze evidované, jejich samostatný obsah nebyl importován.
