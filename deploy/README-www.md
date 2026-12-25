# Release pro www.nsesss.cz

## Co je připraveno

Ruční workflow **Příprava vydání pro www** vytváří větev `publish/www` ze
schváleného commitu `main`. Obsah tvoří stejný explicitní seznam veřejných
souborů jako u testu. Produkční profil přidává vlastní `.htaccess`, povoluje
indexaci a používá revalidaci cache. `SOURCE-COMMIT.txt` identifikuje zdroj.
Workflow nenasazuje web na hosting a nepoužívá hostingové přístupové údaje.

## Před spuštěním veřejného webu

- Zkontrolujte obsah manifestu a údaje vydání, příloh a právního stavu. Některé
  importy mají stav „čeká na vizuální kontrolu“ a údaje „neověřeno“. Tyto stavy
  nejsou potvrzením úplnosti nebo právní správnosti. Vyžadují redakční kontrolu.
- Připravte HTTPS a přesměrování HTTP pro www na hostingu. Zálohujte současný
  web a hostingovou konfiguraci. Ověřte podporu Apache direktiv `Header`,
  `RewriteRule` a `Require`. Nepřenášejte testovací ochranu heslem ani zákaz
  indexace na veřejný web. Zachovejte pravidla poskytovatele mimo Git deploy.
- Zajistěte PHP 8.2+ a soukromý zapisovatelný adresář pro hlášení. Nastavte
  `NSESSS_REPORT_DIR` v prostředí PHP na absolutní cestu mimo všechny veřejné
  kořeny. Nastavení musí přežít Git deploy. Podrobnosti jsou v
  [provozní dokumentaci hlášení](../docs/reporting.md). Pokud hosting proměnnou
  PHP nepředává, nejprve zajistěte její podporované nastavení u poskytovatele.
- Stanovte odpovědnou osobu, přístup k hlášením, dobu uchování a zálohování.
  Ověřte pravidla ochrany osobních údajů pro nepovinný kontaktní e-mail.

## Vytvoření publikační větve

1. Po kontrole commitujte a odešlete schválené změny do `main`. Workflow pracuje
   pouze s commitem, rozpracované soubory do vydání nevstoupí.
2. V GitHub Actions spusťte **Příprava vydání pro www** z `main` a zadejte
   plný SHA schváleného commitu. Pro prostředí `production` nastavte v GitHubu
   schvalovatele. Workflow ověří příslušnost SHA k `main`, manifest, odkazy,
   data a skutečný PHP endpoint v dočasném soukromém úložišti.
3. Po úspěchu vznikne nebo se aktualizuje `publish/www`. Zkontrolujte SHA
   v souhrnu a `SOURCE-COMMIT.txt`. Větev neupravujte ručně. Actions potřebují
   oprávnění zápisu do této větve, SSH klíč hostingu pouze čtení.

## Nasazení a kontrola

1. Samostatně nastavte Git deploy větve `publish/www` na skutečný kořen
   domény www na VEDOS. Předem ověřte, že nezasáhne testovací web ani soukromé
   úložiště. Spusťte deploy až po schválení vydání.
2. Ověřte HTTPS, načtení čtečky, přepínání vydání, vyhledávání, přílohy,
   přímé odkazy a stránku Kontakt. Zkontrolujte `robots.txt`, hlavičky cache
   a nepřístupnost skrytých souborů. Odešlete zkušební hlášení a ověřte jeho
   soukromé uložení a následné vyřízení.
3. Při problému vraťte dřívější schválený zdrojový SHA novým během workflow
   a znovu spusťte deploy. Soukromá hlášení zůstávají mimo deploy.

## Lokální kontroly

```sh
python3 scripts/publish-test.py --profile www --worktree
python3 scripts/validate-data.py
python3 scripts/test-data-model.py
python3 scripts/test-report-endpoint.py
```

Poslední příkaz vyžaduje PHP CLI 8.2+. Samotná kontrola pracovního stromu
nevytváří vydání. Pro export z čistého commitu použijte
`python3 scripts/publish-test.py --profile www --source HEAD --output /tmp/nsesss-www`.
Cílový adresář musí být prázdný a mimo pracovní kopii. PHP test exportu lze
spustit pomocí `python3 scripts/test-report-endpoint.py --root /tmp/nsesss-www`.
