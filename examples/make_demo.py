"""Generate two minimal, synthetic test archives. These are not simulation inputs."""
from pathlib import Path
from zipfile import ZipFile


def make(path, broken=False):
    numbers = ("a", "a" if broken else "b", "c")
    records = [f"<Modul><Zugehoerigkeit><GUID_Modul>{n}</GUID_Modul></Zugehoerigkeit></Modul>"
               for n in numbers]
    project = """<PVData><PVModule><Modulfelder>
        <Modulanzahl><Value>3</Value></Modulanzahl>
        <Modulneigung>25</Modulneigung><Modulausrichtung>180</Modulausrichtung>
        </Modulfelder></PVModule></PVData>"""
    scene = """<VerschDatenGesamt><Szene>
        <ZeichenObjekt><SpezifDaten><ModulFormation>
        <Module><SignaturXML>{A}</SignaturXML></Module>
        <Module><SignaturXML>B</SignaturXML></Module>
        </ModulFormation></SpezifDaten></ZeichenObjekt>
        <ZeichenObjekt><SpezifDaten><ModulreihenFormation>
        <ModulreiheSparVar><FormsMRF><Modul><SignaturXML>C</SignaturXML></Modul></FormsMRF>
        </ModulreiheSparVar></ModulreihenFormation></SpezifDaten></ZeichenObjekt>
        </Szene></VerschDatenGesamt>"""
    wiring = f"""<Modulverschaltung_PVSol><Verschaltung><TeilAnlage>
        <WechselRichter><MPP_Tracker><Strang>{records[0]}
        <SubStrang>{records[1]}{records[2]}</SubStrang></Strang></MPP_Tracker>
        </WechselRichter></TeilAnlage></Verschaltung></Modulverschaltung_PVSol>"""
    with ZipFile(path, "x") as archive:
        archive.writestr("Project.xml", project)
        archive.writestr("Visu3D/GeometrischeDaten.xml", scene)
        archive.writestr("Visu3D/Modul_Verschaltung.xml", wiring)


if __name__ == "__main__":
    folder = Path("demo")
    folder.mkdir(exist_ok=True)
    make(folder / "before.pvprj")
    make(folder / "after.pvprj", broken=True)
