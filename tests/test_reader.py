import tempfile
import unittest
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from examples.make_demo import make
from pvprj_mcp.reader import PROJECT, SCENE, WIRING, MAX_XML, ReportError, compare, snapshot
from pvprj_mcp.server import configure


class ProjectTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "fixture.pvprj"
        make(self.path)

    def update(self, member, payload):
        with ZipFile(self.path) as src:
            content = {n: src.read(n) for n in src.namelist()}
        if payload is None:
            del content[member]
        else:
            content[member] = payload
        with ZipFile(self.path, "w") as out:
            for n, data in content.items():
                out.writestr(n, data)

    def test_summary(self):
        data = snapshot(self.path)
        self.assertEqual(data["summary"]["declared_modules"], 3)
        self.assertEqual(data["summary"]["module_fields"][0]["tilt"], "25")
        self.assertFalse(data["files"]["simulation_file"])

    def test_nested_and_flat(self):
        data = snapshot(self.path)
        self.assertEqual(data["geometry"]["module_records"], 3)
        self.assertEqual(data["wiring"]["status"], "matched")
        self.assertEqual(data["wiring"]["string_layout"], [[1, 1, 1, 3]])

    def test_duplicate_and_missing_despite_equal_totals(self):
        bad = self.path.with_name("after.pvprj")
        make(bad, True)
        left, right = snapshot(self.path), snapshot(bad)
        self.assertEqual(left["wiring"]["string_layout"], right["wiring"]["string_layout"])
        self.assertEqual(right["wiring"]["unassigned_modules"], 1)
        self.assertEqual(right["wiring"]["duplicate_assignments"], 1)
        changes = compare(left, right)["wiring"]["changes"]
        self.assertEqual(changes["status"], {"before": "matched", "after": "review"})

    def test_unknown_reference(self):
        with ZipFile(self.path) as src:
            data = src.read(WIRING).replace(b">a<", b">x<")
        self.update(WIRING, data)
        self.assertEqual(snapshot(self.path)["wiring"]["unknown_wiring_references"], 1)

    def test_duplicate_placement_and_blank_identity(self):
        with ZipFile(self.path) as src:
            data = src.read(SCENE).replace(b">B<", b">a<").replace(b">C<", b"><")
        self.update(SCENE, data)
        audit = snapshot(self.path)["wiring"]
        self.assertEqual(audit["duplicate_placement_records"], 1)
        self.assertEqual(audit["missing_module_identities"], 1)

    def test_missing_wiring_not_zero(self):
        left = snapshot(self.path)
        self.update(WIRING, None)
        right = snapshot(self.path)
        self.assertNotIn("wiring", right)
        self.assertFalse(compare(left, right)["wiring"]["comparable"])

    def test_no_geometry(self):
        self.update(SCENE, None)
        self.assertNotIn("geometry", snapshot(self.path))

    def test_empty_scene(self):
        self.update(SCENE, "<VerschDatenGesamt><Szene/></VerschDatenGesamt>")
        self.update(WIRING, "<Modulverschaltung_PVSol/>")
        self.assertEqual(snapshot(self.path)["wiring"]["status"], "no_modules")

    def test_snapshot_is_immutable_on_disk(self):
        before = self.path.read_bytes()
        reports = configure(["demo=" + str(self.path)])
        self.assertEqual(self.path.read_bytes(), before)
        self.update(WIRING, None)
        self.assertIn("wiring", reports["demo"])

    def test_text_suppressed(self):
        self.update(PROJECT, "<PVData><PVModule><Modulfelder><Modulanzahl>PRIVATE</Modulanzahl>"
                    "</Modulfelder></PVModule></PVData>")
        self.update("PRIVATE", "PRIVATE")
        data = snapshot(self.path)
        self.assertNotIn("PRIVATE", str(data))
        self.assertIsNone(data["summary"]["declared_modules"])

    def test_bad_alias(self):
        pair = "ok=" + str(self.path)
        for args in ([], [pair, pair], ["../" + pair], [pair] * 17):
            with self.assertRaises(ReportError):
                configure(args)

    def test_unsupported(self):
        for xml in ["<Other/>", "<!DOCTYPE PVData><PVData/>", "<PVData/>".encode("utf-16"),
                    "<PVData>" * 100 + "</PVData>" * 100, b"x" * (MAX_XML + 1)]:
            with self.assertRaises(ReportError):
                self.update(PROJECT, xml)
                snapshot(self.path)

    def test_duplicate(self):
        with self.assertWarns(UserWarning), ZipFile(self.path, "a") as out:
            out.writestr(PROJECT, "<PVData/>")
        with self.assertRaises(ReportError):
            snapshot(self.path)

    def test_invalid_zip(self):
        self.path.write_bytes(b"not an archive")
        with self.assertRaises(BadZipFile):
            snapshot(self.path)

    def test_missing_project(self):
        self.update(PROJECT, None)
        with self.assertRaises(KeyError):
            snapshot(self.path)

    def test_simulation_presence_only(self):
        self.update("SimResults.xml", "unverified")
        self.assertTrue(snapshot(self.path)["files"]["simulation_file"])

    def test_empty_string(self):
        with ZipFile(self.path) as src:
            data = src.read(WIRING).replace(b"</Strang>", b"</Strang><Strang/>")
        self.update(WIRING, data)
        wiring = snapshot(self.path)["wiring"]
        self.assertEqual(wiring["status"], "review")
        self.assertEqual(wiring["empty_strings"], 1)

    def test_empty_wiring_reference(self):
        with ZipFile(self.path) as src:
            data = src.read(WIRING).replace(b">a<", b"><")
        self.update(WIRING, data)
        wiring = snapshot(self.path)["wiring"]
        self.assertEqual(wiring["missing_wiring_identities"], 1)
        self.assertEqual(wiring["unassigned_modules"], 1)

    def test_unchanged(self):
        project = snapshot(self.path)
        self.assertTrue(all(v["changes"] == {} for v in compare(project, project).values()))

    def test_field_limit(self):
        self.update(PROJECT, "<PVData><PVModule>" + "<Modulfelder/>" * 129 + "</PVModule></PVData>")
        with self.assertRaises(ReportError):
            snapshot(self.path)
