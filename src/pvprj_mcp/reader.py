"""Produce bounded numerical reports from explicitly selected PVPRJ files."""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

PROJECT = "Project.xml"
SCENE = "Visu3D/GeometrischeDaten.xml"
WIRING = "Visu3D/Modul_Verschaltung.xml"
MAX_XML = 8 * 1024**2
MAX_ARCHIVE = 128 * 1024**2
MAX_FIELDS = 128
MAX_STRINGS = 512


class ReportError(ValueError):
    """The selected snapshot or a report is unsupported."""


class LimitedTree(ET.TreeBuilder):
    def __init__(self):
        super().__init__()
        self.depth = self.nodes = 0

    def start(self, tag, attrs):
        self.depth += 1
        self.nodes += 1
        if self.depth > 96 or self.nodes > 180_000:
            raise ReportError("XML structure exceeds limits")
        return super().start(tag, attrs)

    def end(self, tag):
        self.depth -= 1
        return super().end(tag)

    def doctype(self, name, pubid, system):
        raise ReportError("DTD not allowed")


def xml(z, member, expected):
    info = z.getinfo(member)
    if (info.file_size > MAX_XML or info.flag_bits & 1
            or info.compress_type not in (ZIP_STORED, ZIP_DEFLATED)):
        raise ReportError("Unsupported archive member")
    with z.open(info) as stream:
        raw = stream.read(MAX_XML + 1)
    if len(raw) != info.file_size or b"\0" in raw:
        raise ReportError("Invalid XML input")
    text = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in text.upper() or "<!ENTITY" in text.upper():
        raise ReportError("Declarations not allowed")
    tree = ET.fromstring(text, parser=ET.XMLParser(target=LimitedTree()))
    if tree.tag != expected:
        raise ReportError("Unsupported XML root")
    return tree


def number(field, key):
    node = field.find(key)
    if node is None:
        return None
    raw = (node.findtext("Value", node.text) or "").strip()
    if re.fullmatch(r"[+-]?[0-9]{1,9}([.,][0-9]{1,10})?", raw):
        return raw
    return None


def summary(root):
    fields = root.findall("./PVModule/Modulfelder")
    if len(fields) > MAX_FIELDS:
        raise ReportError("Too many fields")
    rows = [dict(count=number(f, "Modulanzahl"),
                 tilt=number(f, "Modulneigung"),
                 azimuth=number(f, "Modulausrichtung")) for f in fields]
    exact = rows and all((r["count"] or "").isdigit() for r in rows)
    return dict(field_count=len(rows), module_fields=rows,
                declared_modules=sum(int(r["count"]) for r in rows) if exact else None,
                load_profiles=len(root.findall(
                    "./Verbrauch/VerbrauchGruppen/Verbrauchsdefinition/*")))


def identity(value):
    return (value or "").strip().strip("{}").strip().casefold()


def geometry(root):
    scene = root.find("Szene")
    if scene is None:
        raise ReportError("Scene missing")
    objects = scene.findall("ZeichenObjekt")
    flat = scene.findall(".//ModulFormation")
    mounted = scene.findall(".//ModulreihenFormation")
    placed = Counter()
    for groups, path in [(flat, "Module"), (mounted, "ModulreiheSparVar/FormsMRF/Modul")]:
        for group in groups:
            placed.update(identity(m.findtext("SignaturXML")) for m in group.findall(path))
    report = dict(objects=len(objects), meshes=len(scene.findall(".//SpezifDaten/MeshObj")),
                  mounting_surfaces=len(scene.findall(".//SpezifDaten/BelegFL")),
                  arrays=len(flat), mounted_arrays=len(mounted), module_records=placed.total())
    return report, placed


def audit(placed, wiring):
    assigned = Counter()
    lengths = []
    inverters = wiring.findall("./Verschaltung/TeilAnlage/WechselRichter")
    trackers = 0
    for i, inverter in enumerate(inverters, 1):
        for j, tracker in enumerate(inverter.findall("MPP_Tracker"), 1):
            trackers += 1
            for k, string in enumerate(tracker.findall("Strang"), 1):
                if len(lengths) >= MAX_STRINGS:
                    raise ReportError("Too many strings")
                # Include nested optimizer groups as well as direct module records.
                records = string.findall(".//Modul")
                assigned.update(identity(m.findtext("Zugehoerigkeit/GUID_Modul")) for m in records)
                lengths.append([i, j, k, len(records)])
    a, b = placed.keys() - {""}, assigned.keys() - {""}
    issues = dict(unassigned_modules=len(a - b), unknown_wiring_references=len(b - a),
                  duplicate_placement_records=placed.total() - placed[""] - len(a),
                  duplicate_assignments=assigned.total() - assigned[""] - len(b),
                  missing_module_identities=placed[""], missing_wiring_identities=assigned[""],
                  empty_strings=sum(item[-1] == 0 for item in lengths))
    return dict(module_records=placed.total(), unique_assigned_modules=len(a & b),
                inverters=len(inverters), trackers=trackers, strings=len(lengths),
                string_layout=lengths, **issues,
                status="review" if any(issues.values()) else "matched" if a else "no_modules")


def snapshot(path: Path):
    """Read once, discard free text and identifiers, never extract or reopen."""
    if (path.suffix.lower() != ".pvprj" or path.is_symlink() or not path.is_file()
            or path.stat().st_size > MAX_ARCHIVE):
        raise ReportError("Invalid project")
    with ZipFile(path) as z:
        names = z.namelist()
        if len(names) > 2048 or len(set(names)) != len(names):
            raise ReportError("Invalid member list")
        files = dict(members=len(names), geometry=SCENE in names, wiring=WIRING in names,
                     simulation_file="SimResults.xml" in names,
                     mesh_files=sum(n.startswith("Visu3D/MeshFiles/") and not n.endswith("/")
                                    for n in names))
        reports = dict(files=files, summary=summary(xml(z, PROJECT, "PVData")))
        if SCENE in names:
            reports["geometry"], placed = geometry(xml(z, SCENE, "VerschDatenGesamt"))
            if WIRING in names:
                reports["wiring"] = audit(placed, xml(z, WIRING, "Modulverschaltung_PVSol"))
        return reports


def compare(before, after):
    """Return numerical deltas and explicit coverage without leaking project text."""
    result = {}
    for part in ("files", "summary", "geometry", "wiring"):
        left, right = before.get(part), after.get(part)
        if left is None or right is None:
            result[part] = dict(comparable=False, before=left is not None, after=right is not None)
            continue
        changes = {}
        for key, old in left.items():
            new = right[key]
            if old == new:
                continue
            if isinstance(old, list):
                changes[key] = "changed"
            else:
                changes[key] = dict(before=old, after=new)
        result[part] = dict(comparable=True, changes=changes)
    return result
