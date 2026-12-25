# Hlášení chyb a námětů

Formulář na stránce Kontakt a kontextové vlaječky v čtečce používají stejný modul
`assets/js/reports.js`. Přijímací endpoint `api/reports.php` vyžaduje PHP 8.2+
a zapisovatelné soukromé úložiště. Souborové záznamy mají náhodné evidenční číslo,
čas v UTC, stav `new`, typ, vydání, identitu cíle a vyplněná pole. Přílohy se
v této verzi nepřijímají. Formulář neposílá e-mail a nevyžaduje účet.

## Provoz

1. Vytvořte adresář mimo **všechny** veřejné kořeny hostingu. Zajistěte, aby do
   něj mohl zapisovat pouze účet PHP a aby jej mohl číst oprávněný redaktor.
2. V prostředí PHP nastavte `NSESSS_REPORT_DIR` na jeho absolutní cestu. Nastavení
   spravujte v konfiguraci hostingu mimo publikační větev. Endpoint bez nastavení
   nebo při nedostupném úložišti vrací 503. Ověřte, že PHP skutečně proměnnou vidí.
3. Přes HTTPS odešlete z formuláře zkušební hlášení a ověřte vznik souboru
   `<evidenční číslo>.json` v úložišti. Ověřte také odmítnutí přímého GET na
   endpoint a nepřístupnost úložiště z webu.
4. Redakce čte soubory přes zabezpečený přístup k hostingu. Stanovte dobu
   uchování, postup vyřízení, mazání a zálohování. E-mail je nepovinný a slouží
   pouze k vyřízení hlášení. Soukromé soubory nepatří do Git ani veřejného deploy.

Endpoint kontroluje typ a délku polí, původ požadavku, používá honeypot a
omezuje počet přijatých hlášení na 10 za hodinu na adresu viděnou PHP. Krátkodobé
počítadlo v `rate.json` obsahuje hash adresy. Pokud hosting používá společnou
proxy, ověřte chování limitu pro návštěvníky za proxy. Nepřebírejte neověřené
hlavičky s IP adresou. Pro větší provoz doplňte limit na úrovni hostingu.

## Lokální ověření

Použijte PHP 8.2+ a soukromý adresář mimo kořen projektu, například

```sh
mkdir -p /tmp/nsesss-reports-private
chmod 700 /tmp/nsesss-reports-private
NSESSS_REPORT_DIR=/tmp/nsesss-reports-private php -S 127.0.0.1:8000 -t .
```

Otevřete `http://127.0.0.1:8000/contact.html`. Samotný Python HTTP server PHP
nevykonává a pro odesílání nestačí. Při chybě odeslání formulář zachová obsah.
Publikační seznam obsahuje pouze veřejný endpoint a klientský modul. Změny
obsahu standardu ani soukromé záznamy se publikací nevytvářejí.
