#!/usr/bin/env python3
"""Extract sorted text and font runs for the 101/2010 importer (requires PyMuPDF)."""
import argparse
import json
import re
from pathlib import Path
import pymupdf

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("pdf", type=Path)
parser.add_argument("output_directory", type=Path)
args = parser.parse_args()
args.output_directory.mkdir(parents=True, exist_ok=True)
pages, runs = [], []
with pymupdf.open(args.pdf) as document:
    for index, page in enumerate(document):
        text = "\n".join(re.sub(r"[^\S\n]+", " ", line).strip()
                         for line in page.get_text("text", sort=True).splitlines())
        pages.append(dict(page=index+1, text=text))
        spans = []
        for block in page.get_text("dict", sort=True)["blocks"]:
            if block["type"] != 0:
                continue
            for line in block["lines"]:
                for span in line["spans"]:
                    spans.append(dict(text=span["text"], bold=bool(span["flags"] & 16),
                                      italic=bool(span["flags"] & 2)))
                spans.append(dict(text="\n", bold=False, italic=False))
        runs.append(dict(page=index+1, runs=spans))
for name, data in [("pages.json", pages), ("runs.json", runs)]:
    (args.output_directory / name).write_text(json.dumps(dict(pages=data), ensure_ascii=False))
