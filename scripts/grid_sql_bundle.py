"""Check the exact student ZIP, including broken queries run in isolated copies."""
from pathlib import Path
import hashlib
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "practice/grid-sql"
ZIP = ROOT / "static/practice/grid-sql.zip"
FILES = ["README.md", "hints.md", "report.md", "check.py", "audit.sql", "readings.csv"]
GOOD = """SELECT h.ts AS ts, COUNT(r.ts) AS n_rows, COUNT(r.mw) AS n_values
FROM hours AS h LEFT JOIN readings AS r ON h.ts = r.ts
GROUP BY h.ts
HAVING COUNT(r.ts) <> 1 OR COUNT(r.mw) <> 1
ORDER BY h.ts"""
payload = {name: (LAB / name).read_text(encoding="utf-8-sig").encode() for name in FILES}
assert hashlib.sha256(payload["readings.csv"]).hexdigest() == "d8af2ca0cacff9770c8797c135568b917a46312236dd560e9283f9450042b470"
if "--build" in sys.argv:
    with zipfile.ZipFile(ZIP, "w") as archive:
        for name, data in payload.items():
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
with tempfile.TemporaryDirectory(dir=ROOT) as folder, zipfile.ZipFile(ZIP) as archive:
    assert sorted(archive.namelist()) == sorted(FILES)
    assert all(archive.read(name) == data for name, data in payload.items())
    archive.extractall(folder)
    for sql, expected, code in [
        (None, "1/7", 1), (GOOD, "7/7", 0),
        (GOOD.replace("LEFT JOIN", "INNER JOIN"), "FAIL пустая таблица", 1),
        (GOOD.replace("COUNT(r.ts)", "COUNT(*)"), "FAIL края и порядок", 1),
        (GOOD.replace("COUNT(r.mw)", "COUNT(DISTINCT r.mw)"), "FAIL полный повтор", 1),
    ]:
        if sql:
            (Path(folder) / "audit.sql").write_text(sql, encoding="utf8")
        run = subprocess.run([sys.executable, "-X", "utf8", "check.py"], cwd=folder,
                             capture_output=True, encoding="utf8", timeout=15)
        assert run.returncode == code and expected in run.stdout, (run.stdout, run.stderr)
        print(expected, "OK")
