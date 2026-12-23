from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path

with ZipFile("dre.zip", "w", ZIP_DEFLATED) as archive:
    for source in sorted(Path("dre").glob("*.py")):
        archive.write(source)
with ZipFile("dre.zip") as archive:
    assert archive.testzip() is None
    assert {"dre/__init__.py", "dre/ui.py"} <= set(archive.namelist())
    for name in archive.namelist():
        compile(archive.read(name), name, "exec")
    print(archive.namelist())
