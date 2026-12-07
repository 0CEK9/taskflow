#!/usr/bin/env python3
"""Check that JSON narration, Markdown script and PowerPoint notes agree."""

from __future__ import annotations

import json
import posixpath
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def normalized(text: str) -> str:
    return " ".join(text.split())


def resolve_package_target(source: str, target: str) -> str:
    return posixpath.normpath(str(PurePosixPath(source).parent.joinpath(target)))


def rels(zip_file: zipfile.ZipFile, path: str) -> dict[str, tuple[str, str]]:
    root = ET.fromstring(zip_file.read(path))
    return {
        node.attrib["Id"]: (node.attrib["Type"], node.attrib["Target"])
        for node in root.findall("rel:Relationship", NS)
    }


def note_text(zip_file: zipfile.ZipFile, path: str) -> str:
    root = ET.fromstring(zip_file.read(path))
    for shape in root.findall(".//p:sp", NS):
        placeholder = shape.find("p:nvSpPr/p:nvPr/p:ph", NS)
        if placeholder is not None and placeholder.attrib.get("type") == "body":
            paras = []
            for paragraph in shape.findall("p:txBody/a:p", NS):
                paras.append("".join(node.text or "" for node in paragraph.findall(".//a:t", NS)))
            return "\n".join(paras)
    raise ValueError(f"No notes body placeholder in {path}")


def main() -> int:
    content = json.loads((ROOT / "doc/presentation-content.json").read_text(encoding="utf-8-sig"))
    slides = content["slides"]
    script = (ROOT / "doc/presentation-script.md").read_text(encoding="utf-8-sig")
    script_parts = re.findall(r"^## Slide (\d+): .*?\n\n(.*?)(?=\n## Slide \d+:|\Z)", script, re.M | re.S)
    script_by_number = {int(number): body for number, body in script_parts}
    errors: list[str] = []
    word_count = sum(len(str(s["notes"]).split()) for s in slides)

    if not 13_000 <= word_count <= 14_000:
        errors.append(f"Narration has {word_count} words, outside the 13,000–14,000 target")
    if len(slides) != 48 or len(script_by_number) != len(slides):
        errors.append(f"Expected 48 slides and script sections; JSON={len(slides)}, script={len(script_by_number)}")

    deck_path = ROOT / "presentation.pptx"
    with zipfile.ZipFile(deck_path) as package:
        presentation = ET.fromstring(package.read("ppt/presentation.xml"))
        presentation_rels = rels(package, "ppt/_rels/presentation.xml.rels")
        slide_ids = presentation.findall("p:sldIdLst/p:sldId", NS)
        if len(slide_ids) != len(slides):
            errors.append(f"PowerPoint has {len(slide_ids)} slides; narration JSON has {len(slides)}")
        for number, slide_id in enumerate(slide_ids, start=1):
            rid = slide_id.attrib[f"{{{NS['r']}}}id"]
            slide_target = presentation_rels[rid][1]
            slide_path = resolve_package_target("ppt/presentation.xml", slide_target)
            slide_rels_path = str(PurePosixPath(slide_path).parent / "_rels" / (PurePosixPath(slide_path).name + ".rels"))
            note_target = next(
                target for kind, target in rels(package, slide_rels_path).values() if kind.endswith("/notesSlide")
            )
            notes_path = resolve_package_target(slide_path, note_target)
            ppt_notes = note_text(package, notes_path)
            ppt_notes = re.sub(r"^Target delivery time: .*? minutes\.\s*", "", ppt_notes, count=1)
            source_notes = str(slides[number - 1]["notes"])
            script_notes = script_by_number.get(number, "")
            if normalized(ppt_notes) != normalized(source_notes):
                errors.append(f"Slide {number}: PowerPoint notes differ from presentation-content.json")
            if normalized(script_notes) != normalized(source_notes):
                errors.append(f"Slide {number}: Markdown narration differs from presentation-content.json")

    report = {
        "pptx": str(deck_path),
        "slide_count": len(slides),
        "narration_words": word_count,
        "planned_minutes": sum(float(s["minutes"]) for s in slides),
        "json_markdown_pptx_synchronized": not errors,
        "errors": errors,
    }
    report_path = ROOT / ".run/presentation-verification.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
