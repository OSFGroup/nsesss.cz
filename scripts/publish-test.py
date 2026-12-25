#!/usr/bin/env python3
"""Build a test-only static export from a Git commit. Never modifies the checkout."""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REFERENCE_KEYS = {"sourceFile", "localPdfUrl", "src", "contentUrl"}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def valid_path(name):
    if not isinstance(name, str) or not name or "\\" in name:
        return False
    path = PurePosixPath(name)
    return not path.is_absolute() and all(part not in (".", "..") and not part.startswith(".") for part in name.split("/"))


def allowed_location(name):
    p = PurePosixPath(name)
    return (name == "api/reports.php" or (len(p.parts) == 1 and p.suffix == ".html")
            or (name.startswith("assets/css/") and p.suffix == ".css")
            or (name.startswith("assets/js/") and p.suffix == ".js")
            or (name.startswith("assets/img/") and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg", ".webp"})
            or (name.startswith("data/") and p.suffix == ".json")
            or (name.startswith("pdf/source/") and p.suffix.lower() in {".pdf", ".xml", ".xsd", ".wsdl"}))


def local_path(value):
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or not parsed.path:
        return None
    return unquote(parsed.path).lstrip("/")


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        self.links.extend(value for key, value in attrs if key in {"href", "src"} and value)


def validate(out, files):
    errors = []
    def check_ref(value, origin):
        path = local_path(value)
        if path is not None and (not valid_path(path) or path not in files):
            errors.append(f"{origin}: chybí nebo není povoleno {path}")

    def walk(value, origin):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in REFERENCE_KEYS and isinstance(item, str):
                    check_ref(item, origin)
                walk(item, origin)
        elif isinstance(value, list):
            for item in value:
                walk(item, origin)

    for name in sorted(files):
        path = out / name
        raw = path.read_bytes()
        if re.search(rb"-----BEGIN (?:OPENSSH |RSA |EC |DSA )?PRIVATE KEY-----", raw):
            errors.append(f"{name}: nalezen podpis privátního klíče")
        if name.endswith(".json"):
            try:
                document = json.loads(raw)
                walk(document, name)
                publication_lists = {
                    "data/methodology/items.json": ("items", "publicationStatus"),
                    "data/requirement-groups.json": ("groups", "status"),
                    "data/testing/scenarios.json": ("scenarios", "status"),
                }
                if name in publication_lists:
                    collection, status_key = publication_lists[name]
                    for item in document.get(collection, []):
                        if item.get(status_key) != "publikovano":
                            errors.append(f"{name}: obsahuje nepublikovaný záznam {item.get('id', '?')}")
            except (ValueError, UnicodeError) as exc:
                errors.append(f"{name}: neplatný JSON: {exc}")
        elif name.endswith(".html"):
            parser = Links()
            parser.feed(raw.decode("utf-8"))
            for link in parser.links:
                check_ref(link, name)
        elif name.lower().endswith(".pdf") and not raw.startswith(b"%PDF-"):
            errors.append(f"{name}: neplatná hlavička PDF")
        elif name.lower().endswith(".png") and not raw.startswith(b"\x89PNG\r\n\x1a\n"):
            errors.append(f"{name}: neplatná hlavička PNG")
    # Static JSON dependencies of the reader, including data loaded outside HTML.
    for name in sorted(files):
        if name.endswith(".js"):
            source = (out / name).read_text(encoding="utf-8")
            for ref in re.findall(r"['\x22]((?:data|assets|pdf)/[^'\x22\s]+)['\x22]", source):
                check_ref(ref, name)
    if errors:
        raise ValueError("\n".join(errors))


def build(out, source, worktree, profile="test"):
    if profile not in {"test", "www"}:
        raise ValueError("Neznámý publikační profil.")
    manifest = json.loads((ROOT / "deploy/public-files.json").read_text())
    if not isinstance(manifest, list) or len(set(manifest)) != len(manifest):
        raise ValueError("Neplatný seznam povolených souborů.")
    for name in manifest:
        if not valid_path(name) or not allowed_location(name):
            raise ValueError(f"Nepovolená cesta: {name}")
    files = set(manifest)
    if worktree:
        commit = "WORKTREE-LOCAL-VALIDATION"
        tree = None
    else:
        commit = git("rev-parse", "--verify", f"{source}^{{commit}}").decode().strip()
        tree = {}
        for record in git("ls-tree", "-rz", commit).split(b"\0"):
            if record:
                info, name = record.split(b"\t", 1)
                mode, kind, oid = info.decode().split()
                tree[name.decode()] = (mode, kind, oid)
        # Bind the build inputs to the identified source commit.
        config_files = ("deploy/public-files.json", f"deploy/{profile}.htaccess.template",
                        f"deploy/robots-{profile}.txt", "scripts/publish-test.py")
        for config in config_files:
            if config not in tree or (ROOT / config).read_bytes() != git("show", f"{commit}:{config}"):
                raise ValueError(f"{config} neodpovídá zdrojovému commitu; použijte čistý checkout.")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("Výstupní adresář musí být prázdný.")
    for name in sorted(files):
        if worktree:
            path = ROOT / name
            if not path.is_file() or path.is_symlink() or any(p.is_symlink() for p in path.parents if p != ROOT):
                raise ValueError(f"Chybí běžný soubor: {name}")
            raw = path.read_bytes()
        else:
            entry = tree.get(name)
            if not entry or entry[0] not in {"100644", "100755"} or entry[1] != "blob":
                raise ValueError(f"Soubor není ve zdrojovém commitu: {name}")
            raw = git("cat-file", "blob", entry[2])
        dest = out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    validate(out, files)
    template = (ROOT / f"deploy/{profile}.htaccess.template").read_text()
    (out / ".htaccess").write_text(template)
    (out / "robots.txt").write_bytes((ROOT / f"deploy/robots-{profile}.txt").read_bytes())
    (out / "SOURCE-COMMIT.txt").write_text(commit + "\n")
    print(f"OK: {len(files)} souborů, zdroj {commit}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default="HEAD")
    parser.add_argument("--profile", choices=("test", "www"), default="test")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--worktree", action="store_true", help="Pouze lokální kontrola rozpracovaných souborů")
    args = parser.parse_args()
    if args.worktree and args.output:
        parser.error("--worktree je povolen pouze pro kontrolu bez --output")
    try:
        if args.output:
            output = args.output.resolve()
            if output == ROOT or ROOT in output.parents:
                raise ValueError("Výstup musí být mimo pracovní kopii.")
            build(output, args.source, False, args.profile)
        else:
            with tempfile.TemporaryDirectory(prefix="nsesss-publish-") as tmp:
                build(Path(tmp), args.source, args.worktree, args.profile)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Publikace zastavena: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
