# Publikace test.nsesss.cz

`main` zůstává zdrojovou větví. `publish/test` je odvozená větev s vlastní historií, která obsahuje jen statický export. Větev ručně neupravujte. Zdrojový SHA je v `SOURCE-COMMIT.txt`, ve zprávě publikačního commitu a v souhrnu workflow.

## Lokální kontrola

Z kořene projektu spusťte `python3 scripts/publish-test.py --worktree`. Kontroluje i necommitované změny a nevytváří publikovatelný export. Běžný režim `python3 scripts/publish-test.py --source HEAD` kontroluje výhradně soubory v daném commitu. Pro export z čistého checkoutu daného commitu lze přidat `--output /tmp/nsesss-export`. Cílový adresář musí být prázdný a mimo pracovní kopii.

Seznam `deploy/public-files.json` obsahuje jednotlivé povolené soubory. Při přidání nového veřejného souboru jej výslovně doplňte a zkontrolujte jeho obsah. Všechny položky tohoto seznamu jsou veřejné pro přihlášené návštěvníky. Nezařazujte soukromé podklady. Validátor kontroluje existenci souborů, odkazy v HTML, známá pole JSON a statické datové cesty v JS, syntaxi JSON, hlavičky PDF a PNG a publikační stav metodik, skupin a scénářů. Dynamické odkazy a věcnou správnost obsahu je nutné ověřit v prohlížeči. U podpůrných dat kontrolujte také vazby a přílohy před jejich zařazením.

## Příprava hostingu před prvním nasazením

1. Aktivujte HTTPS pro test.nsesss.cz a přesměrování HTTP na HTTPS. Přihlašovací údaje posílejte pouze přes HTTPS.
2. Zálohujte existující konfiguraci a nastavte ochranu heslem **mimo adresář Git deploye**. Příklad podmíněného pravidla pro hostingem spravovaný nadřazený `www/subdom/.htaccess` je v `deploy/hosting-auth.example.txt`. Zachovejte existující pravidla VEDOS. Ověřte podporu Apache výrazů a dědění ochrany na konkrétním hostingu. Soubor s hashem hesla uložte mimo webroot a Git, například pomocí `htpasswd -B` na důvěryhodném počítači. Doplňte skutečnou absolutní cestu. Přístupová hesla ani hash nevkládejte do repozitáře.
3. Pokud už ochrana sídlí v `www/subdom/test/.htaccess`, přesuňte ji nejprve do nezávislé hostingové konfigurace a ověřte její účinnost. Exportovaný `.htaccess` v cílovém adresáři se při deployi nahrazuje a obsahuje pouze zákaz indexace, zákaz výpisu adresářů, ochranu skrytých souborů a nastavení cache. Heslovou konfiguraci ani soubor s hashem workflow nespravuje. Není-li možné ochranu nezávisle zajistit, deploy nespouštějte.
4. Bez přihlášení ověřte odpověď 401 pro testovací host i případnou alternativní adresu stejného adresáře. Ověřte také ostatní subdomény. Pravidlo v příkladu je nutné přizpůsobit skutečnému směrování VEDOS. Při chybě 500 ověřte podporu `mod_headers`, `mod_rewrite` a povolené direktivy. Viz https://kb.vedos.hosting/webhosting-htaccess/ a https://help.wedos.cz/navody/webhosting/htaccess/htaccess-zaheslovani-obsahu/ .
5. Nastavte Git deploy větve `publish/test` do `www/subdom/test` s existujícím SSH klíčem pouze pro čtení. Ověřte, že deploy nezasahuje do nadřazené konfigurace. První spuštění deploye proveďte až po vytvoření větve workflow.

## Vytvoření a aktualizace větve

1. Zkontrolujte změny v `main`, doplňte manifest a spusťte lokální kontrolu. Uložte a odešlete schválené změny do `main` běžným postupem. Zahrňte i potřebné původně rozpracované soubory.
2. V GitHub Actions otevřete **Publikace testovacího webu** a zvolte **Run workflow** z větve `main`. Volitelně zadejte plný 40znakový SHA commitu z historie `main`. Bez něj se použije commit spuštění workflow.
3. Workflow sestaví export z tohoto commitu, provede kontrolu a vytvoří nebo posune `publish/test`. Neprovádí force push. Zkontrolujte SHA v souhrnu a souboru `SOURCE-COMMIT.txt`. Pokud se obsah nezměnil, nový commit nevznikne.
4. GitHub Actions potřebuje oprávnění `contents: write` a povolení zápisu do `publish/test`. Pravidla ochrany větví musí tento zápis umožňovat. Oprávnění SSH deploy klíče na VEDOS zůstává pouze pro čtení.
5. Spusťte Git deploy na VEDOS nebo ověřte jeho automatické spuštění. Pro návrat vyberte starší zdrojový SHA s odpovídajícím publikačním mechanismem a znovu spusťte deploy. Starší commit musí obsahovat publikační skript a manifest.

## Kontrola po nasazení

- Bez přihlášení musí vracet 401 stránka, přímá URL JSON a PDF. `/.git/HEAD` a `/scripts/validate-data.py` nesmějí zpřístupnit obsah.
- Po přihlášení ověřte čtečku, přepínání vydání, vyhledávání a přílohy včetně PDF.js. PDF.js a fonty využívají externí CDN.
- Zkontrolujte `X-Robots-Tag`, `Cache-Control` a `/robots.txt`. Testovací konfigurace zakazuje ukládání odpovědí do cache podle doporučení VEDOS. Po dalším deployi ověřte `SOURCE-COMMIT.txt` a nová data. Viz https://kb.vedos.hosting/webhosting-cache/ .
- Ověřte, že přihlášení funguje i po opakovaném deployi. Před publikací na jiné doméně nahraďte testovací konfiguraci cache a indexace vhodnou produkční konfigurací.

Konfigurace hostingu a přístupové údaje nejsou součástí tohoto exportu. Skutečné chování VEDOS a GitHub Actions lze ověřit až po jejich nastavení a spuštění.
